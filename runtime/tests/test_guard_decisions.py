"""Owner decisions are recorded only by a session that never held a goal-mode marker in this clone."""

import json
import os
from unittest import mock

import pytest
from ticket_guard import evidence, marker
from ticket_guard.__main__ import main

DECIDE = ["decide", "F1", "wontfix", "--spec", "demo"]
# Each way a goal-mode marker stops applying.
ENDINGS = {
    "resumed attended": ["marker", "start", "demo", "T1", "--mode", "attended"],
    "cleared": ["marker", "clear"],
    "own ticket blocked": ["block", "T1", "cannot finish"],
}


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


def _end(ending: str) -> None:
    """The owner ends the marker from their own session: a goal session may not lift its own goal mode."""
    with mock.patch.dict(os.environ, {"CLAUDE_CODE_SESSION_ID": "owner-ending"}):
        assert main(ENDINGS[ending]) == 0


def _goal_marker_then(ending: str) -> None:
    assert main(["marker", "start", "demo", "T1", "--mode", "goal"]) == 0
    _end(ending)


@pytest.mark.parametrize("ending", ENDINGS)
@pytest.mark.parametrize("session", ["goal-1", None], ids=["same session", "session unknown"])
def test_decide_stays_refused_after_a_goal_marker_ends(git_repo, capsys, monkeypatch, ending, session):
    if session:
        monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", session)
    _goal_marker_then(ending)
    assert main(DECIDE) == 1
    assert "attended only" in capsys.readouterr().err
    assert _decisions(git_repo) == []


def test_decide_from_another_session_is_recorded_after_a_goal_run(git_repo, capsys, monkeypatch):
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "goal-1")
    _goal_marker_then("cleared")
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "owner-1")
    assert main(DECIDE) == 0
    assert [(d["row"], d["session_id"], d["session_source"]) for d in _decisions(git_repo)] == [
        ("F1", "owner-1", "environment")
    ]


def test_the_session_the_hooks_claimed_a_goal_marker_for_cannot_decide(git_repo, capsys, monkeypatch):
    marker.start(git_repo.root, "demo", "T1", "goal")
    marker.claim(git_repo.root, "s1")
    marker.clear(git_repo.root)
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "s1")
    assert main(DECIDE) == 1
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "s2")
    assert main(DECIDE) == 0


def test_a_session_flag_does_not_replace_the_session_of_the_caller(git_repo, capsys, monkeypatch):
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "goal-1")
    _goal_marker_then("cleared")
    assert main([*DECIDE, "--session", "someone-else"]) == 1
    assert _decisions(git_repo) == []


def test_the_owner_names_the_session_when_the_environment_has_none(git_repo, capsys):
    _goal_marker_then("cleared")
    assert main([*DECIDE, "--session", "owner at the terminal"]) == 0
    assert [d["session_source"] for d in _decisions(git_repo)] == ["flag"]


def test_decisions_import_stays_refused_after_a_goal_marker_ends(git_repo, capsys, monkeypatch):
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "owner-1")
    assert main(DECIDE) == 0
    assert main(["decisions", "export", "demo"]) == 0
    git_repo.commit("export the decisions")
    (git_repo.guard / "decisions.jsonl").unlink()
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "goal-1")
    _goal_marker_then("cleared")
    assert main(["decisions", "import", "demo"]) == 1
    assert "attended only" in capsys.readouterr().err
    assert _decisions(git_repo) == []
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "owner-1")
    assert main(["decisions", "import", "demo"]) == 0


def test_a_clone_with_no_goal_run_needs_no_session(git_repo, capsys):
    assert main(DECIDE) == 0
    assert [d["session_id"] for d in _decisions(git_repo)] == ["unknown"]


def _refusals(repo) -> list[dict]:
    return [r for r in evidence.records(repo.root, "T1") if r["event"] == "decision_refused"]


def test_a_decision_refused_during_a_goal_run_is_recorded_in_the_tickets_evidence(git_repo, capsys):
    assert main(["marker", "start", "demo", "T1", "--mode", "goal"]) == 0
    assert main(DECIDE) == 1
    (rec,) = _refusals(git_repo)
    assert (rec["command"], rec["row"], rec["status"], rec["spec"]) == ("guard decide", "F1", "wontfix", "demo")
    assert rec["reason"] in capsys.readouterr().err
    assert _decisions(git_repo) == []


def test_a_decision_refused_after_the_goal_marker_ended_is_recorded_with_the_session(git_repo, capsys, monkeypatch):
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "goal-1")
    _goal_marker_then("cleared")
    assert main(["decide", "T2", "accepted"]) == 1
    (rec,) = _refusals(git_repo)
    assert (rec["row"], rec["status"], rec["sessions"]) == ("T2", "accepted", ["goal-1"])


def test_a_refused_import_is_recorded(git_repo, capsys):
    assert main(["marker", "start", "demo", "T1", "--mode", "goal"]) == 0
    assert main(["decisions", "import", "demo"]) == 1
    (rec,) = _refusals(git_repo)
    assert (rec["command"], rec["spec"]) == ("guard decisions import", "demo")


def test_decisions_are_shared_across_worktrees_via_common_git_dir(git_repo, tmp_path, monkeypatch):
    from ticket_guard import decisions, gitutil, review, specstatus

    plan = "# Demo plan\n\n## Completion Status\n\n| Ticket | Status | Completed Date | Notes |\n|---|---|---|---|\n| T1 | Done | 2026-11-30 | - |\n"
    rollup = "# Review rollup\n\n| ID | Tier | Suggested | Status | Claim |\n|---|---|---|---|---|\n| F1 | blocking | blocking | open | x |\n"
    git_repo.write("docs/specs/todo/demo/implementation-plan.md", plan)
    git_repo.write("docs/specs/todo/demo/review/rollup.md", rollup)
    git_repo.commit("add done plan and blocking review rollup")
    git_repo.git("branch", "spec/demo")

    wt2 = tmp_path / "wt2"
    git_repo.git("worktree", "add", "-q", "-b", "feat/wt2", str(wt2))

    # Record owner decision inside the linked worktree wt2.
    monkeypatch.chdir(wt2)
    assert main(["decide", "F1", "wontfix", "--spec", "demo"]) == 0
    assert (git_repo.guard / "decisions.jsonl").is_file()
    assert not (gitutil.guard_dir(wt2) / "decisions.jsonl").exists()

    # Main worktree sees the decision via decisions.latest, gate, and spec-status.
    monkeypatch.chdir(git_repo.root)
    assert decisions.latest(git_repo.root, "demo") == {"F1": "wontfix"}
    refusals, _ = review.gate(git_repo.root, "demo")
    assert refusals == []
    by_spec = {r["spec"]: r for r in specstatus.collect(git_repo.root, pr_lookup=lambda _b: None)}
    assert by_spec["demo"]["state"] == "Ready to complete"


def test_marker_and_evidence_stay_isolated_per_worktree(git_repo, tmp_path, monkeypatch):
    wt2 = tmp_path / "wt2"
    git_repo.git("worktree", "add", "-q", "-b", "feat/wt2", str(wt2))

    monkeypatch.chdir(wt2)
    assert main(["marker", "start", "demo", "T1", "--mode", "attended"]) == 0
    evidence.append(wt2, "T1", "red", command="pytest", exit_code=1)

    assert marker.read(wt2) is not None
    assert evidence.tickets(wt2) == ["T1"]
    assert marker.read(git_repo.root) is None
    assert evidence.tickets(git_repo.root) == []

    monkeypatch.chdir(git_repo.root)
    assert main(["marker", "start", "demo", "T2", "--mode", "attended"]) == 0
    assert marker.read(git_repo.root)["ticket"] == "T2"
    assert marker.read(wt2)["ticket"] == "T1"


def test_legacy_per_worktree_decisions_migrate_once_to_common_store(git_repo, tmp_path):
    from ticket_guard import decisions, gitutil

    wt2 = tmp_path / "wt2"
    git_repo.git("worktree", "add", "-q", "-b", "feat/wt2", str(wt2))

    legacy = gitutil.guard_dir(wt2) / "decisions.jsonl"
    legacy.parent.mkdir(parents=True, exist_ok=True)
    legacy.write_text(
        json.dumps({"row": "F1", "status": "wontfix", "spec": "demo", "at": "2026-11-30T00:00:00Z"}) + "\n",
        encoding="utf-8",
    )

    assert decisions.latest(wt2, "demo") == {"F1": "wontfix"}
    assert not legacy.exists()
    assert decisions.latest(git_repo.root, "demo") == {"F1": "wontfix"}
    # Reading from the main repo never unlinks the shared common store itself.
    assert (git_repo.guard / "decisions.jsonl").is_file()
    assert decisions.latest(git_repo.root, "demo") == {"F1": "wontfix"}
    assert (git_repo.guard / "decisions.jsonl").is_file()


def test_moved_records_keep_time_order_so_a_newer_shared_decision_wins(git_repo, tmp_path):
    from ticket_guard import decisions, gitutil

    wt2 = tmp_path / "wt2"
    git_repo.git("worktree", "add", "-q", "-b", "feat/wt2", str(wt2))
    old = {"row": "F1", "status": "wontfix", "spec": "demo", "at": "2026-11-01T00:00:00Z"}
    new = {"row": "F1", "status": "revoke", "spec": "demo", "at": "2026-11-20T00:00:00Z"}
    gitutil.append_jsonl(gitutil.guard_dir(wt2) / "decisions.jsonl", old)
    gitutil.append_jsonl(git_repo.guard / "decisions.jsonl", new)

    assert decisions.latest(wt2, "demo") == {}
    assert gitutil.read_jsonl(git_repo.guard / "decisions.jsonl") == [old, new]


@pytest.mark.parametrize("ending", [None, "cleared"], ids=["goal run active", "goal marker cleared"])
@pytest.mark.parametrize("session", ["goal-1", None], ids=["same session", "session unknown"])
def test_a_goal_session_cannot_decide_from_another_worktree(git_repo, tmp_path, capsys, monkeypatch, ending, session):
    """Decisions are shared across worktrees, so the refusal reads every worktree's goal history."""
    wt2 = tmp_path / "wt2"
    git_repo.git("worktree", "add", "-q", "-b", "feat/wt2", str(wt2))
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "goal-1")
    assert main(["marker", "start", "demo", "T1", "--mode", "goal"]) == 0
    if ending:
        _end(ending)
    if session is None:
        monkeypatch.delenv("CLAUDE_CODE_SESSION_ID")

    monkeypatch.chdir(wt2)
    assert main(DECIDE) == 1
    assert "attended only" in capsys.readouterr().err
    assert _decisions(git_repo) == []
    (rec,) = _refusals(git_repo)  # recorded with the goal ticket, in the worktree that ran it
    assert rec["row"] == "F1"


def test_the_owner_decides_in_another_worktree_while_a_goal_run_is_active(git_repo, tmp_path, monkeypatch):
    wt2 = tmp_path / "wt2"
    git_repo.git("worktree", "add", "-q", "-b", "feat/wt2", str(wt2))
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "goal-1")
    assert main(["marker", "start", "demo", "T1", "--mode", "goal"]) == 0

    monkeypatch.chdir(wt2)
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "owner-1")
    assert main(DECIDE) == 0
    assert [d["session_id"] for d in _decisions(git_repo)] == ["owner-1"]
