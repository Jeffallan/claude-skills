"""`rubric next --json`: what can run next in this repo, as the next.v1 action list.

Offline and deterministic: specs come from git refs and files only (no PR state, no network), goal settings are read
as committed at HEAD, and the output holds no absolute path and no time of the run. Prompts are fixed templates
filled with names that passed a kebab-case or ticket-id check; tracker text never reaches a prompt.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
from typing import Any

from rubric import batches, docs, gitutil, plan, settings, specstatus, tracker
from rubric.errors import BadInput, GuardError

SPEC_NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
TICKET_ID = re.compile(r"#?[A-Za-z0-9][A-Za-z0-9_.-]*")
STEPS = ("intake", "triage", "create", "goal", "goal-batch", "review", "complete")
STEP_OF = {
    "Triaged": ("create",),
    "Drafting": ("create",),
    "Planned": ("goal",),  # with its goal-batch
    "In progress": ("goal",),
    "Ready for review": ("review",),
    "In review": ("review",),
    "Ready to complete": ("complete",),
}
MAX_SNAPSHOT = 10 * 1024 * 1024
WHY = {
    "triage": "the tracker has open tickets that belong to no active spec",
    "intake": "docs/current-state.json is missing: intake documents the codebase first",
    "create": "{spec} has no implementation plan yet",
    "goal": "{spec} has tickets that are neither Done nor Blocked: run the whole spec",
    "goal-batch": "{spec} has tickets that are neither Done nor Blocked: run the next batch",
    "review": "every ticket of {spec} is Done or Blocked and its review has not passed",
    "complete": "{spec} passed its review",
}
COMMAND = "/fullstack-dev-skills:{command}"


def _action(step: str, spec: str | None, branch: str | None, args: list[str], prompt: str) -> dict[str, Any]:
    return {
        "id": f"{spec}:{step}" if spec else step,
        "spec": spec,
        "step": step,
        "mode": "unattended" if step in ("goal", "goal-batch") else "attended",
        "branch": branch,
        "args": args,
        "prompt": prompt,
        "why": WHY[step].format(spec=spec),
    }


def _sha(cwd: Path, ref: str) -> str | None:
    return gitutil.git(cwd, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}", check=False).strip() or None


def _goal_actions(
    cwd: Path, spec: str, branch: str | None, ref: str, args: list[str], warns: list[str]
) -> list[dict[str, Any]]:
    """The whole-spec and next-batch goal actions, from the plan and goal prompt as committed on `ref`."""
    root = settings.get(cwd, "specsRoot", "HEAD")
    folder = specstatus._folder(cwd, ref, root, spec)
    goal_rel = f"{folder}/goal-prompt.md"
    if folder is None or specstatus._show(cwd, ref, goal_rel) is None:
        warns.append(f"{spec} has no goal-prompt.md on {ref}: no goal action")
        return []
    out = [_action("goal", spec, branch, args, batches.whole_kickoff(goal_rel))]
    plan_rel = f"{folder}/implementation-plan.md"
    text = specstatus._show(cwd, ref, plan_rel) or ""
    remaining = batches._remaining(Path(plan_rel), text)[: batches._batch_size(cwd, None, "HEAD")]
    if bad := [t for t in remaining if not TICKET_ID.fullmatch(t)]:
        warns.append(f"{spec} has a ticket id rubric won't put in a prompt ({bad[0]!r}): no goal-batch action")
    elif remaining:
        out.append(_action("goal-batch", spec, branch, args, batches.kickoff(goal_rel, remaining)))
    return out


def _snapshot(path: Path) -> tuple[dict[str, Any], str]:
    """A `rubric tickets --json` file and the sha256 of its bytes; refused (`BadInput`) when too big, not JSON, or
    not a tickets.v1 snapshot."""
    try:
        if path.stat().st_size > MAX_SNAPSHOT:
            raise BadInput(f"{path} is over {MAX_SNAPSHOT} bytes; a tickets snapshot is far smaller")
        raw = path.read_bytes()
    except OSError as exc:
        raise BadInput(f"cannot read the tickets snapshot {path}: {type(exc).__name__}") from None
    try:
        data = json.loads(raw)
    except ValueError:
        raise BadInput(f"{path} is not JSON; pass the file `rubric tickets --json` wrote") from None
    if problems := tracker.validate(data):
        raise BadInput(f"{path} is not a tickets.v1 snapshot: {'; '.join(problems[:3])}")
    return data, hashlib.sha256(raw).hexdigest()


def _plan(cwd: Path, ref: str, root: str, spec: str) -> tuple[str | None, str | None]:
    """(the spec's folder on `ref`, its implementation-plan.md text there)."""
    folder = specstatus._folder(cwd, ref, root, spec)
    return folder, specstatus._show(cwd, ref, f"{folder}/implementation-plan.md") if folder else None


def _plan_ids(cwd: Path, rows: list[dict[str, Any]], main: str, root: str) -> tuple[set[str], set[str], set[str]]:
    """(completed spec names, ticket ids in completed plans, ticket ids in active plans): a spec is completed when its
    folder on its ref sits under `completed/`."""
    completed: set[str] = set()
    completed_ids: set[str] = set()
    active_ids: set[str] = set()
    for row in rows:
        folder, text = _plan(cwd, row["branch"] or main, root, row["spec"])
        ids = set(plan.status_rows_text(text)) if text else set()
        if folder and folder.split("/")[-2] == "completed":
            completed.add(row["spec"])
            completed_ids |= ids
        else:
            active_ids |= ids
    return completed, completed_ids, active_ids


def _create_actions(
    cwd: Path, groups: list[dict[str, Any]], main: str, root: str, present: set[str], warns: list[str]
) -> list[dict[str, Any]]:
    """`<group>:create` for each open, kebab-case group with no plan on its branch or the default branch."""
    out = []
    for group in groups:
        name = group["name"]
        if group["state"] != "open":
            continue
        if not SPEC_NAME.fullmatch(name):
            warns.append(f"tracker group {name!r} is not a kebab-case spec name: no create action")
            continue
        branch = f"spec/{name}"
        has_branch = bool(gitutil.git(cwd, "branch", "--list", branch).strip())
        planned = any(_plan(cwd, ref, root, name)[1] for ref in ([branch] if has_branch else []) + [main])
        if planned or f"{name}:create" in present:
            continue
        prompt = COMMAND.format(command=f"spec:create {name}")
        out.append(_action("create", name, branch if has_branch else None, [], prompt))
        present.add(f"{name}:create")
    return out


def _triage_tickets(
    tickets: list[dict[str, Any]], completed: set[str], completed_ids: set[str], active_ids: set[str]
) -> list[dict[str, str]]:
    """Each open ticket of a completed spec, and each ungrouped ticket in no active plan, with its reason."""
    listed = []
    for ticket in tickets:
        if ticket["id"] in completed_ids or {ticket["spec"], ticket["group"]} & completed:
            listed.append({"id": ticket["id"], "reason": "open-in-completed-spec"})
        elif ticket["id"] not in active_ids and ticket["group"] is None:
            listed.append({"id": ticket["id"], "reason": "ungrouped"})
    return sorted(listed, key=lambda t: tracker.natural_key(t["id"]))


def _tracker_actions(
    cwd: Path, snap: dict[str, Any], rows: list[dict[str, Any]], main: str, present: set[str], warns: list[str]
) -> list[dict[str, Any]]:
    """`<group>:create` for each open group with no plan yet, and one `triage` action listing the open tickets that
    belong to no active spec. Titles never reach an action."""
    root = settings.get(cwd, "specsRoot", "HEAD")
    completed, completed_ids, active_ids = _plan_ids(cwd, rows, main, root)
    out = _create_actions(cwd, snap["groups"], main, root, present, warns)
    if listed := _triage_tickets(snap["tickets"], completed, completed_ids, active_ids):
        triage = _action("triage", None, None, [], COMMAND.format(command="spec:triage"))
        triage["tickets"] = listed
        out.append(triage)
    return out


def _kept(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The rows `next` acts on: on a spec branch or the default branch, with a kebab-case name."""
    return [r for r in rows if not r["state"].startswith("Unbranched") and SPEC_NAME.fullmatch(r["spec"])]


def _spec_actions(
    cwd: Path, rows: list[dict[str, Any]], main: str, refs: dict[str, str | None], warns: list[str]
) -> list[dict[str, Any]]:
    """The actions each spec's state gives; `claude_args` is built once, for the first goal action."""
    goal_args: list[str] | None = None
    actions: list[dict[str, Any]] = []
    for row in rows:
        if not row["state"].startswith("Unbranched") and not SPEC_NAME.fullmatch(row["spec"]):
            warns.append(f"spec name {row['spec']!r} is not kebab-case: no action")
    for row in _kept(rows):
        spec, state, branch = row["spec"], row["state"], row["branch"]
        if branch:
            refs[branch] = _sha(cwd, branch)
        for step in STEP_OF.get(state, ()):
            if step != "goal":
                actions.append(_action(step, spec, branch, [], COMMAND.format(command=f"spec:{step} {spec}")))
                continue
            if goal_args is None:  # once per run
                goal_args = batches.claude_args(cwd, sha="HEAD", warnings=warns)
            actions += _goal_actions(cwd, spec, branch, branch or main, goal_args, warns)
    return actions


def _version(warns: list[str]) -> str | None:
    try:
        return gitutil.plugin_version()
    except BadInput as exc:
        warns.append(str(exc))
        return None


def build(cwd: Path, tickets: Path | None = None) -> dict[str, Any]:
    """The next.v1 document for the repo at `cwd`; `tickets` is a `rubric tickets --json` file to add tracker work."""
    snap, digest = _snapshot(tickets) if tickets is not None else (None, None)
    warns: list[str] = []
    main = specstatus.default_branch(cwd)
    refs = {"HEAD": _sha(cwd, "HEAD"), main: _sha(cwd, main)}
    rows = specstatus.collect(
        cwd, include_completed=True, pr_lookup=lambda _branch: None, review_result=True, sha="HEAD"
    )
    actions: list[dict[str, Any]] = []
    state = f"{docs.root(cwd, 'HEAD').rstrip('/')}/current-state.json"
    if not gitutil.git(cwd, "ls-tree", "--full-tree", "HEAD", "--", state, check=False).strip():
        actions.append(_action("intake", None, None, [], COMMAND.format(command="intake")))
    actions += _spec_actions(cwd, rows, main, refs, warns)
    if snap is not None:
        actions += _tracker_actions(cwd, snap, _kept(rows), main, {a["id"] for a in actions}, warns)
    # repo-level actions first, then by spec name, then step order
    actions.sort(key=lambda a: (a["spec"] is not None, a["spec"] or "", STEPS.index(a["step"])))
    version = _version(warns)
    return {
        "schema": 1,
        "rubric_version": version,
        "repo": tracker.github_repo(cwd),
        "inputs": {"default_branch": main, "refs": {k: v for k, v in refs.items() if v}, "tickets": digest},
        "warnings": sorted(set(warns)),
        "actions": actions,
    }


def run(cwd: Path, tickets: Path | None = None) -> dict[str, Any]:
    """`build`, with every refusal as `BadInput` (exit 2): `next` has no network step to fail."""
    try:
        return build(cwd, tickets)
    except BadInput:
        raise
    except GuardError as exc:
        raise BadInput(str(exc)) from None
