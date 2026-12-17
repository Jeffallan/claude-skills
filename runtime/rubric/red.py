"""RED rebuilt from git: each ticket's named tests fail at the parent of its first `Ticket:` commit and pass at head.

The names come from the caller (rubric-review-flow reads them from the plan). The plan's `RED files:` lines only add
shown items: each test in them that no name covers.
"""

from __future__ import annotations

import json
from pathlib import Path
import re

from rubric import files, junit, plan, settings
from rubric.gitutil import git, git_bytes, git_paths, top
from rubric.result import FAILED, NOT_MEASURED, PASSED, Check, Context, Result
from rubric.tickets import ticket_commits

FAILING = ("failed", "error")
TEST_DEF = re.compile(r"^\s*(?:async\s+)?def (test_\w+)", re.MULTILINE)


def _changed(cwd: Path, parent: str) -> list[str]:
    """The test files changed in parent..HEAD."""
    is_test = files.test_matcher(files.gate_patterns(cwd))  # as committed: an uncommitted pattern sets the gate
    return [p for p in git_paths(cwd, "diff", "--name-only", "--no-renames", parent, "HEAD") if is_test(p)]


def _overlay(cwd: Path, parent: str):
    """Write every test file changed in parent..HEAD into the worktree as HEAD has it, the way the guard's RED
    replay did: the parent's code meets the ticket's tests."""
    changed = _changed(cwd, parent)

    def apply(wt: Path) -> None:
        for rel in changed:
            target = wt / rel
            if git(cwd, "cat-file", "-t", f"HEAD:{rel}", check=False) == "blob":
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(git_bytes(cwd, "show", f"HEAD:{rel}"))
            else:
                target.unlink(missing_ok=True)

    return apply


def _command(cwd: Path, tests: list[str]) -> str:
    """`rubric.testNamed` with `{names}` as a pytest -k expression of the tests' function names, else `rubric.test`
    (also when a name is not a plain identifier, which the shell line could not carry safely)."""
    named = settings.get(cwd, "rubric.testNamed")
    names = list(dict.fromkeys(junit._bare(t).replace("::", ".").rsplit(".", 1)[-1] for t in tests))
    if not named or not all(re.fullmatch(r"\w+", n) for n in names):
        return settings.get(cwd, "rubric.test")
    return named.replace("{names}", " or ".join(names))


def _after(cwd: Path, first: str, name: str) -> str:
    """A note when the test's file changed after the ticket's first commit: its tests changed after RED."""
    changed = git(cwd, "--literal-pathspecs", "diff", "--name-only", first, "HEAD", "--", name.split("::")[0])
    return "; its test file changed after RED" if changed else ""


def check(cwd: Path, ticket: str, tests: list[str], base: str) -> Result:
    """Gating: every named test fails or errors at the parent of the ticket's first commit and passes at head."""
    commits = ticket_commits(cwd, ticket, base)
    if not commits:
        return red.result(
            FAILED, f"no commit since the base has a `Ticket: {ticket}` line", items=[f"{ticket}: no commit"]
        )
    head_run = junit.suite_run(cwd, "HEAD", base)
    if head_run is None:
        return red.result(NOT_MEASURED, junit.runner_hint(cwd))
    parent = git(cwd, "rev-parse", f"{commits[0]}^")
    at_parent = _command(cwd, tests)
    changed = _changed(cwd, parent)
    overlaid = [changed, git(cwd, "--literal-pathspecs", "ls-tree", "HEAD", "--", *changed) if changed else ""]
    report = settings.get(cwd, "rubric.junit") or ""
    parent_run = junit.run_at(cwd, parent, at_parent, report, _overlay(cwd, parent), json.dumps(overlaid))
    command = f"{at_parent} at {parent[:12]} (tests from HEAD) and {head_run.command} at {head_run.sha[:12]}"
    for where, run in (("head", head_run), ("the parent", parent_run)):
        if run.cases is None:
            return red.result(NOT_MEASURED, f"{ticket}: at {where}: {run.problem}", command)
    assert head_run.cases is not None and parent_run.cases is not None
    items = []
    for name in tests:
        try:
            at_parent = junit.match(name, list(parent_run.cases))
            at_head = junit.match(name, list(head_run.cases))
        except junit.JUnitError as exc:
            items.append(f"{ticket}: {exc}")
            continue
        not_passing = [head_run.cases[i].outcome for i in at_head if head_run.cases[i].outcome != "passed"]
        if not at_head:
            items.append(f"{ticket}: {name} did not run at head")
        elif not_passing:
            items.append(f"{ticket}: {name} {not_passing[0]} at head")
        if not at_parent:
            items.append(f"{ticket}: {name} did not run at the parent")
        elif any(parent_run.cases[i].outcome not in FAILING for i in at_parent):
            items.append(
                f"{ticket}: {name} passed at the parent of its first Ticket: commit{_after(cwd, commits[0], name)}"
            )
    if items:
        return red.result(FAILED, f"{ticket}: RED does not hold", command, 1, items)
    return red.result(PASSED, f"{ticket}: {len(tests)} test(s) fail at {parent[:12]} and pass at head", command, 0)


def _names(test: str) -> tuple[str, str]:
    """A --test value as (path or "", function name)."""
    path, _, rest = junit._bare(test).rpartition("::")
    return path.split("::")[0], rest.rsplit(".", 1)[-1]


def _at_head(cwd: Path, rel: str) -> str:
    """The file as committed at HEAD, or "" when HEAD has no such file."""
    return git(cwd, "show", f"HEAD:{rel}") if git(cwd, "cat-file", "-t", f"HEAD:{rel}", check=False) == "blob" else ""


def _unnamed(cwd: Path, spec: str | None, named: dict[str, list[str]]) -> list[str]:
    """Each `def test_*` at HEAD in a ticket's RED files that no --test of that ticket names; nothing without a plan."""
    if not spec:
        return []
    path = plan.plan_path(cwd, spec, "HEAD")
    text = _at_head(cwd, path.relative_to(top(cwd)).as_posix())
    items = []
    for ticket, section in plan.sections(path, text).items():
        given = [_names(t) for t in named.get(ticket, [])]
        for rel in (p.strip(" `") for p in section.get("RED files", "").split(",")):
            # `none`, an empty entry or a file not at HEAD holds no test
            for name in dict.fromkeys(TEST_DEF.findall(_at_head(cwd, rel))):
                if not any(n == name and p in ("", rel) for p, n in given):
                    items.append(f"{ticket}: {rel}::{name} not named")
    return items


def _all(ctx: Context, check_: Check) -> Result:
    named: dict[str, list[str]] = ctx.options.get("tests") or {}
    if not named:
        return check_.result(NOT_MEASURED, "no --test given: pass TICKET=TEST for each ticket's named tests")
    results = [check(ctx.cwd, ticket, tests, ctx.base) for ticket, tests in named.items()]
    unnamed = _unnamed(ctx.cwd, ctx.options.get("spec"), named)  # shown only: never changes red's status
    for status in (FAILED, NOT_MEASURED):  # a failure is never hidden behind another ticket's gap
        hit = [r for r in results if r.status == status]
        if hit:
            items = [i for r in hit for i in (r.items or [r.reason])] + unnamed
            return check_.result(status, "; ".join(r.reason for r in hit), "; ".join(r.command for r in hit), 1, items)
    commands = "; ".join(r.command for r in results)
    return check_.result(PASSED, "; ".join(r.reason for r in results), commands, 0, unnamed)


red = Check("red", True, _all)
