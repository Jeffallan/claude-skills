"""Owner decisions are recorded only by a session that never held a goal-mode marker in this clone."""

import json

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


def _decisions(repo) -> list[dict]:
    store = repo.guard / "decisions.jsonl"
    return [json.loads(line) for line in store.read_text().splitlines()] if store.is_file() else []


def _goal_marker_then(ending: str) -> None:
    assert main(["marker", "start", "demo", "T1", "--mode", "goal"]) == 0
    assert main(ENDINGS[ending]) == 0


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
