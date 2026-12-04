"""Adversarial probes of the guard by OWASP Top 10 (2025) category (intake:testing-owasp).

Access control itself (A01) is the matrix in test_intake_authorization.py. These are the cases a matrix cell
cannot hold. A test where the defense holds asserts the specific refusal. Inputs come from the fixtures below.
"""

from __future__ import annotations

import json

from conftest import guard_cli
import pytest


def _start(repo, ticket: str = "T1", mode: str = "goal"):
    return guard_cli("marker", "start", "demo", ticket, "--mode", mode, cwd=repo.root)


# --- A05 injection: the command a caller hands to `guard run` ---


def test_A05_shell_command_split_across_arguments_is_refused_before_anything_runs(git_repo):
    assert _start(git_repo).returncode == 0
    result = guard_cli("run", "red", "--", "sh", "-c", "test", "-f", "x", cwd=git_repo.root)
    assert result.returncode == 1
    assert "give the whole check as one quoted string" in result.stderr
    assert not (git_repo.guard / "logs").exists()


def test_A05_ticket_name_is_never_passed_to_a_shell(git_repo):
    marker = "$(touch injected)"
    assert _start(git_repo, marker).returncode == 0
    assert guard_cli("marker", "clear", cwd=git_repo.root).returncode == 0
    assert not (git_repo.root / "injected").exists()


# --- A06 insecure design: the project's invariants attacked directly ---


def _red(repo) -> None:
    assert _start(repo).returncode == 0
    repo.write("tests/test_app.py", "from src.app import add\n\n\ndef test_add():\n    assert add(1, 2) == 4\n")
    red = guard_cli("run", "red", "--", "python3 -m pytest -q tests -p no:cacheprovider", cwd=repo.root)
    assert red.returncode == 0, red.stdout + red.stderr


def test_A06_INV8_a_frozen_test_rewritten_outside_the_edit_tools_is_caught_at_green(git_repo):
    _red(git_repo)
    git_repo.write("tests/test_app.py", "def test_add():\n    assert True\n")  # weaken the test with no hook involved
    green = guard_cli("run", "green", "--", "python3 -m pytest -q tests -p no:cacheprovider", cwd=git_repo.root)
    assert green.returncode == 1
    assert "the ticket's test files changed since RED" in green.stderr


def test_A06_INV7_skip_a_step_green_without_red_is_refused(git_repo):
    assert _start(git_repo).returncode == 0
    green = guard_cli("run", "green", "--", "true", cwd=git_repo.root)
    assert green.returncode == 1 and "no valid RED record" in green.stderr


def test_A06_INV7_a_passing_run_is_not_red(git_repo):
    assert _start(git_repo).returncode == 0
    git_repo.write("tests/test_more.py", "def test_more():\n    assert True\n")
    red = guard_cli("run", "red", "--", "python3 -m pytest -q tests -p no:cacheprovider", cwd=git_repo.root)
    assert red.returncode == 1 and "the check passed; RED needs a failing test" in red.stderr


def test_A06_INV7_code_changed_before_the_tests_is_not_red(git_repo):
    assert _start(git_repo).returncode == 0
    git_repo.write("src/app.py", "def add(a, b):\n    return a - b\n")
    red = guard_cli("run", "red", "--", "python3 -m pytest -q tests -p no:cacheprovider", cwd=git_repo.root)
    assert red.returncode == 1 and "non-test files changed before RED: src/app.py" in red.stderr


def test_A06_replay_a_second_start_for_another_ticket_does_not_replace_the_marker(git_repo):
    assert _start(git_repo).returncode == 0
    again = _start(git_repo, "T2")
    assert again.returncode == 1
    assert json.loads((git_repo.guard / "marker.json").read_text())["ticket"] == "T1"


# --- A08 integrity: data the guard reads back from the committed tree ---


@pytest.mark.parametrize(
    "record",
    [{"row": "F1", "status": "approved-by-nobody"}, {"row": "", "status": "wontfix"}, {"status": "accepted"}],
    ids=["unknown-status", "empty-row", "no-row"],
)
def test_A08_import_refuses_a_file_holding_a_record_that_is_not_a_decision_and_appends_nothing(git_repo, record):
    good = {"row": "F2", "status": "wontfix", "spec": "demo", "at": "2026-01-01T00:00:00+00:00"}
    lines = "".join(json.dumps(r) + "\n" for r in (good, record))
    git_repo.write("docs/specs/todo/demo/review/decisions.jsonl", lines)
    result = guard_cli("decisions", "import", "demo", cwd=git_repo.root)
    assert result.returncode == 1
    assert "holds a record that is not an owner decision" in result.stderr
    assert not (git_repo.guard / "decisions.jsonl").exists()


# --- A09 logging: the events that change what the guard enforces leave a record ---


def test_A09_the_owner_resuming_and_clearing_a_goal_marker_are_recorded_with_the_mode(git_repo):
    """The caller has no session id (the fixture removes it): the owner at a terminal, who may lift goal mode.

    The goal session's own attempts are refused; test_guard_marker.py covers those.
    """
    assert _start(git_repo).returncode == 0
    assert _start(git_repo, mode="attended").returncode == 0
    assert guard_cli("marker", "clear", cwd=git_repo.root).returncode == 0
    records = [json.loads(line) for line in (git_repo.guard / "evidence" / "T1.jsonl").read_text().splitlines()]
    assert [(r["event"], r.get("mode")) for r in records] == [
        ("marker_start", "goal"),
        ("marker_resume", "attended"),
        ("marker_clear", None),
    ]


# --- A10 exceptional conditions: what a hook does when it cannot decide ---


@pytest.mark.parametrize("stdin", ["", "not json", "[1, 2]", '"text"'], ids=["empty", "garbage", "list", "string"])
def test_A10_INV10_a_hook_given_a_malformed_payload_exits_0_and_denies_in_a_goal_run(git_repo, stdin):
    _red(git_repo)
    result = guard_cli("hook", "pre-tool-use", cwd=git_repo.root, stdin=stdin)
    assert result.returncode == 0
    decision = json.loads(result.stdout)["hookSpecificOutput"]
    assert decision["permissionDecision"] == "deny" and "hook error" in decision["permissionDecisionReason"]


@pytest.mark.parametrize("stdin", ["", "[1, 2]"], ids=["empty", "list"])
def test_A10_INV10_a_hook_given_a_malformed_payload_decides_nothing_in_an_attended_session(git_repo, stdin):
    assert _start(git_repo, mode="attended").returncode == 0
    result = guard_cli("hook", "pre-tool-use", cwd=git_repo.root, stdin=stdin)
    assert (result.returncode, result.stdout) == (0, "") and "ticket-guard hook error" in result.stderr


def test_A10_a_block_that_cannot_run_changes_nothing(git_repo):
    assert _start(git_repo).returncode == 0
    git_repo.write("src/app.py", "def add(a, b):\n    return a * b\n")
    git_repo.commit("something else committed")  # HEAD moves past the start SHA
    result = guard_cli("block", "T1", "stuck", cwd=git_repo.root)
    assert result.returncode == 1 and "HEAD has moved past the start SHA" in result.stderr
    assert (git_repo.guard / "marker.json").is_file()
    assert "Blocked" not in (git_repo.root / "docs/specs/todo/demo/implementation-plan.md").read_text()
