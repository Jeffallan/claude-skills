"""`rubric next --json`: what can run next in this repo, as the next.v1 action list.

Offline and deterministic: specs come from git refs and files only (no PR state, no network), goal settings are read
as committed at HEAD, and the output holds no absolute path and no time of the run. Prompts are fixed templates
filled with names that passed a kebab-case or ticket-id check; tracker text never reaches a prompt.
"""

from __future__ import annotations

from pathlib import Path
import re
from typing import Any

from rubric import batches, currentstate, gitutil, settings, specstatus, tracker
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
WHY = {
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
    root = settings.get(cwd, "specsRoot")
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


def build(cwd: Path) -> dict[str, Any]:
    """The next.v1 document for the repo at `cwd`."""
    warns: list[str] = []
    main = specstatus.default_branch(cwd)
    refs = {"HEAD": _sha(cwd, "HEAD"), main: _sha(cwd, main)}
    rows = specstatus.collect(cwd, include_completed=True, pr_lookup=lambda _branch: None, review_result=True)
    goal_args: list[str] | None = None
    actions: list[dict[str, Any]] = []
    if currentstate.check(cwd).split(maxsplit=1)[0] == "missing":
        actions.append(_action("intake", None, None, [], COMMAND.format(command="intake")))
    for row in rows:
        spec, state, branch = row["spec"], row["state"], row["branch"]
        if state.startswith("Unbranched"):
            continue
        if not SPEC_NAME.fullmatch(spec):
            warns.append(f"spec name {spec!r} is not kebab-case: no action")
            continue
        if branch:
            refs[branch] = _sha(cwd, branch)
        for step in STEP_OF.get(state, ()):
            if step == "goal":
                if goal_args is None:  # once per run
                    goal_args = batches.claude_args(cwd, sha="HEAD", warnings=warns)
                actions += _goal_actions(cwd, spec, branch, branch or main, goal_args, warns)
            else:
                prompt = COMMAND.format(command=f"spec:{step} {spec}")
                actions.append(_action(step, spec, branch, [], prompt))
    # repo-level actions first, then by spec name, then step order
    actions.sort(key=lambda a: (a["spec"] is not None, a["spec"] or "", STEPS.index(a["step"])))
    version: str | None = None
    try:
        version = gitutil.plugin_version()
    except BadInput as exc:
        warns.append(str(exc))
    return {
        "schema": 1,
        "rubric_version": version,
        "repo": tracker.github_repo(cwd),
        "inputs": {"default_branch": main, "refs": {k: v for k, v in refs.items() if v}, "tickets": None},
        "warnings": sorted(set(warns)),
        "actions": actions,
    }


def run(cwd: Path) -> dict[str, Any]:
    """`build`, with every refusal as `BadInput` (exit 2): `next` has no network step to fail."""
    try:
        return build(cwd)
    except BadInput:
        raise
    except GuardError as exc:
        raise BadInput(str(exc)) from None
