"""The access matrix of docs/security/authorization.md as tests (intake:testing-authorization).

Every row runs the shipped archive as a separate process, the way a caller does, and then re-reads the guard's
files. Row ids are `<operation id>-<principal column>`, so a row is found from its matrix cell and the reverse.
A row for a finding that has since been fixed is a plain regression test and names the finding id.
"""

from __future__ import annotations

import argparse
import json

from conftest import guard_cli
import pytest
from ticket_guard import cli

# The operation inventory of docs/architecture/api-reference.md: subcommand path -> operation id.
OPERATIONS = {
    "marker start": "OP-001",
    "marker status": "OP-002",
    "marker clear": "OP-003",
    "run red": "OP-004",
    "run green": "OP-005",
    "block": "OP-006",
    "decide": "OP-007",
    "decisions export": "OP-008",
    "decisions import": "OP-009",
    "rerun": "OP-010",
    "red-replay": "OP-011",
    "tamper-scan": "OP-012",
    "summary": "OP-013",
    "metrics": "OP-014",
    "rollup": "OP-015",
    "gate": "OP-016",
    "docs-affected": "OP-017",
    "docs-checked": "OP-018",
    "docs-waivers": "OP-019",
    "docs-drift": "OP-020",
    "docs-check": "OP-021",
    "current-state": "OP-022",
    "spec-status": "OP-023",
    "spec-index": "OP-024",
    "run-batches": "OP-025",
    "commit-plan": "OP-026",
    "hook pre-tool-use": "OP-027",
    "hook post-tool-use": "OP-028",
    "hook session-start": "OP-029",
    "hook stop": "OP-030",
    "tally": "OP-031",
    "plan-check": "OP-032",
    "launch": "OP-033",
    "test-files": "OP-034",
}


def _resolved_subcommands() -> list[str]:
    parser = argparse.ArgumentParser()
    cli.add_parser(parser.add_subparsers())
    found: list[str] = []

    def walk(node: argparse.ArgumentParser, path: list[str]) -> None:
        subs = [a for a in node._actions if isinstance(a, argparse._SubParsersAction)]
        if not subs:
            found.append(" ".join(path[1:]))  # drop the leading "guard"
            return
        for name, child in subs[0].choices.items():
            walk(child, [*path, name])

    walk(parser, [])
    return found


def test_route_ratchet_every_subcommand_has_an_operation_id():
    """A new subcommand with no row here has no access decision: add it to the inventory and the matrix first."""
    assert sorted(_resolved_subcommands()) == sorted(OPERATIONS)
    assert len(set(OPERATIONS.values())) == 34


# --- principals: the state of the marker when the caller runs a command ---


def _enter(repo, principal: str) -> None:
    if principal != "anonymous":
        started = guard_cli("marker", "start", "demo", "T1", "--mode", principal, cwd=repo.root)
        assert started.returncode == 0, started.stderr


@pytest.fixture(autouse=True)
def a_finding_to_decide_on(git_repo):
    """`decide` refuses an id the spec does not hold, so every test here starts with F1 in the committed rollup."""
    table = (
        "| ID | Tier | Suggested | Status | Claim |\n|---|---|---|---|---|\n| F1 | blocking | blocking | open | x |\n"
    )
    git_repo.write("docs/specs/todo/demo/review/rollup.md", table)
    git_repo.commit("review")


def _decisions(repo) -> list[dict]:
    store = repo.guard / "decisions.jsonl"
    return [json.loads(line) for line in store.read_text().splitlines()] if store.is_file() else []


def _marker(repo) -> dict | None:
    path = repo.guard / "marker.json"
    return json.loads(path.read_text()) if path.is_file() else None


NO_TICKET = "no marker: pass --ticket"
DECIDE = ["decide", "F1", "wontfix", "--spec", "demo"]

# (row id, command, exit code, text expected in stdout or stderr, stored effect to re-read afterwards)
MATRIX = [
    (
        "OP-001-anonymous",
        ["marker", "start", "demo", "T1"],
        0,
        '"mode": "attended"',
        lambda r: _marker(r)["ticket"] == "T1",
    ),
    (
        "OP-001-attended",
        ["marker", "start", "demo", "T1"],
        0,
        '"ticket": "T1"',
        lambda r: _marker(r)["session_id"] == "",
    ),
    (
        "OP-001-attended-other-ticket",
        ["marker", "start", "demo", "T2"],
        1,
        "a marker exists for ticket T1",
        lambda r: _marker(r)["ticket"] == "T1",
    ),
    (
        "OP-001-goal-other-ticket",
        ["marker", "start", "demo", "T2"],
        1,
        "a marker exists for ticket T1",
        lambda r: _marker(r)["mode"] == "goal",
    ),
    ("OP-002-anonymous", ["marker", "status"], 1, "no marker", lambda r: _marker(r) is None),
    ("OP-002-attended", ["marker", "status"], 0, '"mode": "attended"', lambda r: _marker(r) is not None),
    ("OP-002-goal", ["marker", "status"], 0, '"mode": "goal"', lambda r: _marker(r) is not None),
    ("OP-003-anonymous", ["marker", "clear"], 0, "no marker", lambda r: _marker(r) is None),
    ("OP-003-attended", ["marker", "clear"], 0, "cleared marker for T1", lambda r: _marker(r) is None),
    (
        "OP-004-anonymous",
        ["run", "red", "--", "false"],
        1,
        "no marker: run `guard marker start` first",
        lambda r: not (r.guard / "evidence").exists(),
    ),
    (
        "OP-005-anonymous",
        ["run", "green", "--", "true"],
        1,
        "no marker: run `guard marker start` first",
        lambda r: not (r.guard / "evidence").exists(),
    ),
    (
        "OP-005-attended",
        ["run", "green", "--", "true"],
        1,
        "no valid RED record for this ticket",
        lambda r: not (r.guard / "logs").exists(),
    ),
    (
        "OP-005-goal",
        ["run", "green", "--", "true"],
        1,
        "no valid RED record for this ticket",
        lambda r: not (r.guard / "logs").exists(),
    ),
    (
        "OP-007-anonymous",
        DECIDE,
        0,
        "recorded F1: wontfix",
        lambda r: [d["status"] for d in _decisions(r)] == ["wontfix"],
    ),
    ("OP-007-attended", DECIDE, 0, "recorded F1: wontfix", lambda r: [d["row"] for d in _decisions(r)] == ["F1"]),
    ("OP-007-goal", DECIDE, 1, "guard decide is attended only; a goal run is active", lambda r: _decisions(r) == []),
    ("OP-008-anonymous", ["decisions", "export", "demo"], 0, "wrote 0 decisions", lambda r: _decisions(r) == []),
    ("OP-008-attended", ["decisions", "export", "demo"], 0, "wrote 0 decisions", lambda r: _decisions(r) == []),
    ("OP-008-goal", ["decisions", "export", "demo"], 0, "wrote 0 decisions", lambda r: _decisions(r) == []),
    (
        "OP-009-goal",
        ["decisions", "import", "demo"],
        1,
        "guard decisions import is attended only",
        lambda r: _decisions(r) == [],
    ),
    ("OP-010-anonymous", ["rerun", "--", "true"], 1, NO_TICKET, lambda r: not (r.guard / "evidence").exists()),
    ("OP-011-anonymous", ["red-replay"], 1, NO_TICKET, lambda r: not (r.guard / "evidence").exists()),
    ("OP-012-anonymous", ["tamper-scan"], 1, NO_TICKET, lambda r: not (r.guard / "evidence").exists()),
    ("OP-013-anonymous", ["summary"], 1, NO_TICKET, lambda r: not (r.guard / "evidence").exists()),
    ("OP-017-anonymous", ["docs-affected"], 1, NO_TICKET, lambda r: True),
    (
        "OP-018-anonymous",
        ["docs-checked", "x.md", "--reason", "none"],
        1,
        NO_TICKET,
        lambda r: not (r.guard / "evidence").exists(),
    ),
    ("OP-020-anonymous", ["docs-drift"], 0, "no drift", lambda r: True),
    ("OP-021-anonymous", ["docs-check"], 0, "docs consistent", lambda r: True),
    ("OP-032-anonymous", ["plan-check", "demo"], 0, "plan consistent", lambda r: True),
    (
        "OP-026-anonymous",
        ["commit-plan", "demo"],
        0,
        "nothing to commit",
        lambda r: r.git("status", "--porcelain") == "",
    ),
    (
        "OP-026-attended",
        ["commit-plan", "demo"],
        1,
        "a ticket is in progress (marker exists)",
        lambda r: _marker(r) is not None,
    ),
    (
        "OP-026-goal",
        ["commit-plan", "demo"],
        1,
        "a ticket is in progress (marker exists)",
        lambda r: _marker(r) is not None,
    ),
]


@pytest.mark.parametrize(("row", "command", "code", "text", "effect"), MATRIX, ids=[m[0] for m in MATRIX])
def test_access_matrix(git_repo, row, command, code, text, effect):
    _enter(git_repo, row.split("-")[2])
    result = guard_cli(*command, cwd=git_repo.root)
    assert result.returncode == code, result.stderr
    assert text in result.stdout + result.stderr
    assert effect(git_repo)


def test_OP_009_anonymous_and_attended_import_what_was_exported(git_repo):
    assert guard_cli(*DECIDE, cwd=git_repo.root).returncode == 0
    assert guard_cli("decisions", "export", "demo", cwd=git_repo.root).returncode == 0
    git_repo.commit("export the decisions")
    (git_repo.guard / "decisions.jsonl").unlink()  # another clone: the export is there, the store is empty
    _enter(git_repo, "attended")
    result = guard_cli("decisions", "import", "demo", cwd=git_repo.root)
    assert result.returncode == 0 and "imported 1 into" in result.stdout
    assert [d["imported_from"].endswith("review/decisions.jsonl") for d in _decisions(git_repo)] == [True]


# --- OP-004: what counts as RED (INV-7) ---


def _change_a_test(repo) -> None:
    repo.write(
        "tests/test_app.py",
        "from src.app import add\n\n\ndef test_add():\n    assert add(1, 2) == 3\n\n\ndef test_more():\n    assert add(2, 2) == 4\n",
    )


def test_OP_004_attended_F007_a_failing_command_that_runs_no_test_is_not_a_valid_red(git_repo):
    """F-007, fixed. The goal-mode row is test_red_is_invalid_when_nothing_shows_the_changed_tests_ran."""
    _enter(git_repo, "attended")
    _change_a_test(git_repo)
    result = guard_cli("run", "red", "--", "false", cwd=git_repo.root)
    assert result.returncode == 1
    evidence = (git_repo.guard / "evidence" / "T1.jsonl").read_text().splitlines()
    assert not any(json.loads(line).get("valid") for line in evidence if '"run"' in line)


# --- EVENT rows: the session that claimed the marker, and any other session ---


def _hook(repo, name: str, session: str, **payload) -> tuple[str, str]:
    body = {"session_id": session, "cwd": str(repo.root), **payload}
    result = guard_cli("hook", name, cwd=repo.root, stdin=json.dumps(body))
    assert result.returncode == 0
    return result.stdout, result.stderr


def _frozen_test(repo, mode: str) -> dict:
    """A marker claimed by session `s1` with tests/test_app.py frozen by a valid RED."""
    _enter(repo, mode)
    repo.write("tests/test_app.py", "from src.app import add\n\n\ndef test_add():\n    assert add(1, 2) == 4\n")
    red = guard_cli("run", "red", "--", "python3 -m pytest -q tests -p no:cacheprovider", cwd=repo.root)
    assert red.returncode == 0, red.stdout + red.stderr
    return {"tool_name": "Edit", "tool_input": {"file_path": "tests/test_app.py"}}


def _events(repo) -> list[str]:
    return [json.loads(line)["event"] for line in (repo.guard / "evidence" / "T1.jsonl").read_text().splitlines()]


def test_OP_027_claiming_session_goal_mode_denies_an_edit_to_a_frozen_test(git_repo):
    edit = _frozen_test(git_repo, "goal")
    out, _ = _hook(git_repo, "pre-tool-use", "s1", **edit)
    decision = json.loads(out)["hookSpecificOutput"]
    assert decision["permissionDecision"] == "deny"
    assert "frozen after RED for ticket T1" in decision["permissionDecisionReason"]


def test_OP_027_claiming_session_attended_mode_asks_and_records_the_request(git_repo):
    edit = _frozen_test(git_repo, "attended")
    out, _ = _hook(git_repo, "pre-tool-use", "s1", **edit)
    assert json.loads(out)["hookSpecificOutput"]["permissionDecision"] == "ask"
    assert _events(git_repo)[-1] == "amendment_requested"


def test_OP_027_other_session_stands_down(git_repo):
    edit = _frozen_test(git_repo, "goal")
    _hook(git_repo, "pre-tool-use", "s1", **edit)  # s1 claims the marker
    out, err = _hook(git_repo, "pre-tool-use", "s2", **edit)
    assert (out, err) == ("", "")
    assert _marker(git_repo)["session_id"] == "s1"


def test_OP_028_claiming_session_records_an_applied_amendment_and_another_session_does_not(git_repo):
    edit = _frozen_test(git_repo, "attended")
    _hook(git_repo, "post-tool-use", "s1", **edit)
    assert _events(git_repo).count("amendment_applied") == 1
    _hook(git_repo, "post-tool-use", "s2", **edit)
    assert _events(git_repo).count("amendment_applied") == 1


def test_OP_029_claiming_session_gets_the_recovery_note_after_a_compaction_and_another_session_gets_nothing(git_repo):
    _enter(git_repo, "goal")
    out, _ = _hook(git_repo, "session-start", "s1", source="compact")
    assert "ticket-guard: ticket T1 of spec demo is in progress in goal mode" in out
    assert _hook(git_repo, "session-start", "s2", source="compact") == ("", "")
    assert _hook(git_repo, "session-start", "s1", source="startup") == ("", "")


def test_OP_030_claiming_session_blocked_message_is_recorded_and_another_session_changes_nothing(git_repo):
    _enter(git_repo, "attended")
    _hook(git_repo, "stop", "s1", last_assistant_message="BLOCKED: the environment will not build")
    assert _marker(git_repo)["blocked_stop"] == "BLOCKED: the environment will not build"
    _hook(git_repo, "stop", "s1", last_assistant_message="done")  # a normal stop in attended mode: no check
    before = _marker(git_repo)
    _hook(git_repo, "stop", "s2", last_assistant_message="BLOCKED: from another session")
    assert _marker(git_repo) == before
