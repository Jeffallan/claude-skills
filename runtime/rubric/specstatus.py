"""Spec status: where every spec stands, read from each spec branch and the default branch.

The guard passes in its live ticket (the marker) and its review gate; without them the Live ticket column is
empty and a spec with a rollup is In review. rubric reads `review/result.md` instead, into its Gate column.
"""

from __future__ import annotations

from collections.abc import Callable
import json
from pathlib import Path
import re
import subprocess
import sys
from typing import Any

from rubric import plan, settings, specindex
from rubric.errors import GuardError
from rubric.gitutil import git, git_paths

NEXT = {
    "Triaged": "spec:create {s}",
    "Drafting": "spec:create {s}",
    "Planned": "launch the goal run spec:create printed",
    "In progress": "let the goal run finish, or relaunch it",
    "Ready for review": "spec:review {s}",
    "In review": "spec:review {s}: fix or decide the blocking rows",
    "Ready to complete": "spec:complete {s}",
    "PR open": "spec:complete {s}",
    "Completed": "none",
}
RESULT = re.compile(r"(?m)^\*\*Result:\*\* (passed|failed|flagged)$")


def review_gate(text: str | None) -> str:
    """The Gate cell from `review/result.md`: its result word, `blocked <n>` when its Blocked table has rows (up to the next `## ` heading),
    `-` with no file, `unreadable` without a whole `**Result:**` line of one of the three words."""
    if text is None:
        return "-"
    found = RESULT.search(text)
    if found is None:
        return "unreadable"
    blocked = text.split("\n## Blocked", 1)[1].split("\n## ", 1)[0] if "\n## Blocked" in text else ""
    rows = [
        line
        for line in blocked.splitlines()[1:]
        if line.strip().startswith("|") and not re.fullmatch(r"\|?[\s:|-]+", line.strip())
    ]
    return f"blocked {len(rows) - 1}" if len(rows) > 1 else found[1]


def default_branch(cwd: Path) -> str:
    remote = git(cwd, "symbolic-ref", "--short", "refs/remotes/origin/HEAD", check=False)
    if "/" in remote:
        return remote.split("/", 1)[1]
    return "main" if git(cwd, "branch", "--list", "main").strip() else git(cwd, "rev-parse", "--abbrev-ref", "HEAD")


def _show(cwd: Path, ref: str, rel: str) -> str | None:
    out = subprocess.run(["git", "show", f"{ref}:{rel}"], cwd=cwd, capture_output=True, text=True)
    return out.stdout if out.returncode == 0 else None


def _folder(cwd: Path, ref: str, root: str, spec: str) -> str | None:
    """The spec's folder on `ref`: todo/ or completed/, or None."""
    for where in ("todo", "completed"):
        if git(cwd, "ls-tree", "--name-only", ref, f"{root}/{where}/{spec}", check=False).strip():
            return f"{root}/{where}/{spec}"
    return None


def _specs_in(cwd: Path, ref: str, folder: str) -> set[str]:
    """Spec folder names under `folder` on `ref`, discovery/ excluded."""
    if _show(cwd, ref, folder) is None:
        return set()
    return {
        n.rsplit("/", 1)[-1]
        for n in git_paths(cwd, "ls-tree", "-d", "--name-only", f"{ref}:{folder}")
        if n != "discovery"
    }


def prs_enabled(cwd: Path) -> bool:
    """`status.pullRequests` when set; otherwise on for a GitHub code host (`codeHost.type`, else the origin URL)."""
    chosen = settings.get(cwd, "status.pullRequests")
    if chosen is not None:
        return bool(chosen)
    host = settings.get(cwd, "codeHost.type")
    if host is not None:
        return host == "github"
    return "github.com" in git(cwd, "remote", "get-url", "origin", check=False)


def gh_pr(cwd: Path, branch: str) -> dict[str, Any] | None:
    """The newest PR for `branch` from the code host, or None when there is none."""
    out = subprocess.run(
        ["gh", "pr", "list", "--head", branch, "--state", "all", "--json", "number,state", "--limit", "1"],
        cwd=cwd,
        capture_output=True,
        text=True,
    )
    if out.returncode != 0:
        raise GuardError(f"gh could not list PRs for {branch}: {out.stderr.strip() or out.returncode}")
    prs = json.loads(out.stdout or "[]")
    return prs[0] if prs else None


def _spec_names(cwd: Path, root: str, main: str) -> tuple[set[str], set[str]]:
    """(specs on a spec/<name> branch or the default branch, specs only committed on the current branch)."""
    names = {
        b.removeprefix("spec/")
        for b in git(cwd, "for-each-ref", "--format=%(refname:short)", "refs/heads/spec/").split()
    }
    for where in ("todo", "completed"):
        names |= _specs_in(cwd, main, f"{root}/{where}")
    # a spec committed on the current branch with no spec/<name> branch and not on the default branch
    return names, _specs_in(cwd, "HEAD", f"{root}/todo") - names


def _read_row(
    cwd: Path, ref: str, folder: str | None, spec: str, branch: str | None, live: dict[str, Any], review_result: bool
) -> tuple[dict[str, Any], str | None, str | None]:
    """(the spec's row with its ticket counts, its overview, its plan), read from `folder` on `ref`."""
    row: dict[str, Any] = {
        "spec": spec,
        "branch": branch,
        "done": 0,
        "blocked": 0,
        "pending": 0,
        "after": [],
        "ticket": live.get("ticket") if live.get("spec") == spec else None,
        "pr": None,
    }
    if review_result:
        row["gate"] = review_gate(_show(cwd, ref, f"{folder}/review/result.md") if folder else None)
    overview = _show(cwd, ref, f"{folder}/overview.md") if folder else None
    plan_text = _show(cwd, ref, f"{folder}/implementation-plan.md") if folder else None
    if overview:
        row["after"] = specindex._headers(overview).get("After", [])
    if plan_text:
        states = [cells[1] if len(cells) > 1 else "" for cells in plan.status_rows_text(plan_text).values()]
        row["done"] = sum(s in plan.FINISHED for s in states)
        row["blocked"] = sum(s.startswith(plan.BLOCKED) for s in states)
        row["pending"] = len(states) - row["done"] - row["blocked"]
    return row, overview, plan_text


def _file_state(
    cwd: Path,
    ref: str,
    folder: str | None,
    row: dict[str, Any],
    texts: list[str | None],
    gate: Callable[[Path, str, str, str], bool] | None,
    completed: bool,
) -> str:
    """The state the spec's files on `ref` give, before any PR: `texts` is [overview, plan]; `completed` when the
    spec is merged into the default branch as completed and has no branch left."""
    overview, plan_text = texts
    if completed:
        return "Completed"
    if not folder or not (overview or plan_text):
        return "Triaged"
    if not plan_text:
        return "Drafting"
    if row["done"] + row["blocked"] == 0:
        return "Planned"
    if row["pending"]:
        return "In progress"
    if _show(cwd, ref, f"{folder}/review/rollup.md") is None:
        return "Ready to complete" if row.get("gate") == "passed" else "Ready for review"
    return "Ready to complete" if gate and gate(cwd, ref, folder, row["spec"]) else "In review"


def _pr_state(lookup: Callable[[str], dict[str, Any] | None], branch: str, row: dict[str, Any], state: str) -> str:
    """The state once the branch's newest PR is known; sets the row's PR cell."""
    try:
        pr = lookup(branch)
    except GuardError as exc:  # the PR column degrades; the rest of the status still stands
        print(f"warning: {exc}", file=sys.stderr)
        row["pr"] = "unknown"
        return state
    if not pr:
        return state
    row["pr"] = f"#{pr['number']} {pr['state'].lower()}"
    return {"OPEN": "PR open", "MERGED": "Completed"}.get(pr["state"], state)


def _lookup(
    cwd: Path, pr_lookup: Callable[[str], dict[str, Any] | None] | None
) -> Callable[[str], dict[str, Any] | None] | None:
    """The PR lookup to use, `gh` by default, or None when PRs are off for this repo."""
    if not prs_enabled(cwd):
        return None
    return pr_lookup or (lambda branch: gh_pr(cwd, branch))


def collect(
    cwd: Path,
    include_completed: bool = False,
    pr_lookup: Callable[[str], dict[str, Any] | None] | None = None,
    live: dict[str, Any] | None = None,
    gate: Callable[[Path, str, str, str], bool] | None = None,
    review_result: bool = False,
    sha: str | None = None,
) -> list[dict[str, Any]]:
    """The status rows; `specsRoot` comes from the working tree, or as committed at `sha`."""
    root = settings.get(cwd, "specsRoot", sha)
    main = default_branch(cwd)
    lookup = _lookup(cwd, pr_lookup)
    names, local = _spec_names(cwd, root, main)
    current = git(cwd, "rev-parse", "--abbrev-ref", "HEAD")
    out = []
    for spec in sorted(names | local):
        branch = f"spec/{spec}"
        has_branch = bool(git(cwd, "branch", "--list", branch).strip())
        ref = "HEAD" if spec in local else branch if has_branch else main
        folder = _folder(cwd, ref, root, spec)
        row, *texts = _read_row(cwd, ref, folder, spec, branch if has_branch else None, live or {}, review_result)
        if spec in local:  # only where it lives: no tracker state without a spec branch
            row["state"] = f"Unbranched (on {current})"
            row["next"] = f"no spec/{spec} branch: put it on one (spec:triage), or merge it into {main}"
            out.append(row)
            continue
        merged = (_folder(cwd, main, root, spec) or "").split("/")[-2:-1] == ["completed"]
        state = _file_state(cwd, ref, folder, row, texts, gate, merged and not has_branch)
        if lookup and has_branch and state not in ("Triaged", "Drafting"):
            state = _pr_state(lookup, branch, row, state)
        if state == "Completed" and not include_completed:
            continue
        row["state"] = state
        row["next"] = NEXT[state].format(s=spec)
        out.append(row)
    return out


def render(rows: list[dict[str, Any]], hidden: int, live_column: bool = True, gate_column: bool = False) -> str:
    """The status table; rubric leaves out the Live ticket column, since it has no marker, and adds its Gate."""
    live = ["Live ticket"] if live_column else []
    gate = ["Gate"] if gate_column else []
    head = ["Spec", "State", "Done / Blocked / Pending", "After", *live, *gate, "PR", "Next"]
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for r in rows:
        counts = f"{r['done']} / {r['blocked']} / {r['pending']}"
        ticket = [r["ticket"] or "-"] if live_column else []
        result = [r.get("gate") or "-"] if gate_column else []
        cells = [
            r["spec"],
            r["state"],
            counts,
            ", ".join(r["after"]) or "-",
            *ticket,
            *result,
            r["pr"] or "-",
            r["next"],
        ]
        lines.append("| " + " | ".join(cells) + " |")
    if hidden:
        lines.append(f"\n{hidden} completed spec(s) hidden; `--all` shows them.")
    return "\n".join(lines)
