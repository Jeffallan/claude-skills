import io
import json
import sys

import pytest
from ticket_guard import evidence, marker, runs, settings
from ticket_guard.__main__ import main
from ticket_guard.errors import GuardError


def test_spec_dir_rejects_path_parts(git_repo):
    for spec in ("../outside", "one/two", "one\\two", "..", ".", "", "C:outside"):
        with pytest.raises(GuardError, match=r"spec.*single path segment"):
            settings.spec_dir(git_repo.root, spec)


def test_evidence_path_rejects_path_parts(git_repo):
    for ticket in ("../outside", "one/two", "one\\two", "..", ".", "", "C:outside"):
        with pytest.raises(GuardError, match=r"ticket.*single path segment"):
            evidence.path(git_repo.root, ticket)


@pytest.mark.parametrize("spec", ["../outside", "one/two", "one\\two", "..", "C:outside"])
def test_marker_start_rejects_a_spec_with_path_parts(git_repo, capsys, spec):
    assert main(["marker", "start", spec, "T1"]) == 1
    err = capsys.readouterr().err
    assert "spec" in err and "single path segment" in err
    assert not (git_repo.guard / "marker.json").exists()


@pytest.mark.parametrize("ticket", ["../outside", "one/two", "one\\two", "..", "C:outside"])
def test_marker_start_rejects_a_ticket_with_path_parts(git_repo, capsys, ticket):
    assert main(["marker", "start", "demo", ticket]) == 1
    err = capsys.readouterr().err
    assert "ticket" in err and "single path segment" in err
    assert not (git_repo.guard / "marker.json").exists()
    assert not (git_repo.guard / "outside.jsonl").exists()


def test_execute_rejects_a_ticket_with_path_parts_before_running(git_repo):
    with pytest.raises(GuardError, match=r"ticket.*single path segment"):
        runs.execute(git_repo.root, "../outside", "red", ["true"], echo=False)


def test_block_rejects_names_with_path_parts_before_changing_anything(git_repo, capsys):
    assert main(["block", "../outside", "stuck"]) == 1
    assert "ticket" in capsys.readouterr().err
    assert main(["block", "T1", "stuck", "--spec", "../outside"]) == 1
    assert "spec" in capsys.readouterr().err
    assert not (git_repo.guard / "blocked").exists()


def test_corrupt_marker_is_a_one_line_guard_error(git_repo, capsys):
    git_repo.guard.mkdir(parents=True)
    bad = git_repo.guard / "marker.json"
    bad.write_text("{not json", encoding="utf-8")
    assert main(["marker", "status"]) == 1
    err = capsys.readouterr().err
    assert str(bad) in err
    assert "Traceback" not in err
    assert len(err.splitlines()) == 1


def test_corrupt_evidence_line_is_a_one_line_guard_error(git_repo, capsys):
    marker.start(git_repo.root, "demo", "T1", "goal")
    bad = evidence.path(git_repo.root, "T1")
    with bad.open("a", encoding="utf-8") as handle:
        handle.write("{not json\n")
    assert main(["summary"]) == 1
    err = capsys.readouterr().err
    assert str(bad) in err and "line" in err
    assert "Traceback" not in err
    assert len(err.splitlines()) == 1


def test_pre_tool_use_denies_edits_when_the_marker_is_unreadable(git_repo, capsys, monkeypatch):
    git_repo.guard.mkdir(parents=True)
    bad = git_repo.guard / "marker.json"
    bad.write_text("{not json", encoding="utf-8")
    payload = {
        "session_id": "s1",
        "hook_event_name": "PreToolUse",
        "cwd": str(git_repo.root),
        "tool_name": "Edit",
        "tool_input": {"file_path": str(git_repo.root / "tests/test_app.py")},
    }
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(payload)))
    assert main(["hook", "pre-tool-use"]) == 0
    out = capsys.readouterr().out
    decision = json.loads(out)["hookSpecificOutput"]
    assert decision["permissionDecision"] == "deny"
    assert str(bad) in decision["permissionDecisionReason"]
    assert "BLOCKED: guard state unreadable" in decision["permissionDecisionReason"]
    assert "relaunches with the current /goal line" in decision["permissionDecisionReason"]


def test_stop_blocks_when_the_marker_is_unreadable(git_repo, capsys, monkeypatch):
    git_repo.guard.mkdir(parents=True)
    bad = git_repo.guard / "marker.json"
    bad.write_text("{not json", encoding="utf-8")
    payload = {"session_id": "s1", "hook_event_name": "Stop", "cwd": str(git_repo.root)}
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(payload)))
    assert main(["hook", "stop"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["decision"] == "block"
    assert str(bad) in out["reason"]


def test_stop_is_blocked_once_per_unreadable_state_then_let_through(git_repo, capsys, monkeypatch):
    git_repo.guard.mkdir(parents=True)
    bad = git_repo.guard / "marker.json"
    bad.write_text("{not json", encoding="utf-8")
    payload = {"session_id": "s1", "hook_event_name": "Stop", "cwd": str(git_repo.root), "stop_hook_active": True}
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(payload)))
    assert main(["hook", "stop"]) == 0
    assert json.loads(capsys.readouterr().out)["decision"] == "block"
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(payload)))
    assert main(["hook", "stop"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert "decision" not in out
    assert str(bad) in out["systemMessage"] and "GREEN was not checked" in out["systemMessage"]
    bad.write_text("[also not a marker", encoding="utf-8")  # a different fault blocks once again
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(payload)))
    assert main(["hook", "stop"]) == 0
    assert json.loads(capsys.readouterr().out)["decision"] == "block"


def test_pre_tool_use_denies_edits_when_the_workflow_config_does_not_parse(git_repo, capsys, monkeypatch):
    marker.start(git_repo.root, "demo", "T1", "goal")
    marker.claim(git_repo.root, "s1")
    git_repo.write(".claude/workflow-config.json", "{not json")
    payload = {
        "session_id": "s1",
        "cwd": str(git_repo.root),
        "tool_name": "Edit",
        "tool_input": {"file_path": str(git_repo.root / "tests/test_app.py")},
    }
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(payload)))
    assert main(["hook", "pre-tool-use"]) == 0
    decision = json.loads(capsys.readouterr().out)["hookSpecificOutput"]
    assert decision["permissionDecision"] == "deny"
    assert "workflow-config.json" in decision["permissionDecisionReason"]


def test_stop_blocks_when_green_fails_and_the_workflow_config_does_not_parse(git_repo, capsys, monkeypatch):
    marker.start(git_repo.root, "demo", "T1", "goal")
    marker.claim(git_repo.root, "s1")
    git_repo.write("tests/test_sub.py", "def test_sub():\n    assert False\n")
    failing = "import sys; print('FAILED tests/test_sub.py::test_sub'); sys.exit(1)"
    assert main(["run", "red", "--", sys.executable, "-c", failing]) == 0
    git_repo.write(".claude/workflow-config.json", "{not json")
    capsys.readouterr()
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps({"session_id": "s1", "cwd": str(git_repo.root)})))
    assert main(["hook", "stop"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["decision"] == "block" and "workflow-config.json" in out["reason"]
