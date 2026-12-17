"""guard.pyz after v0.6.0: removed commands warn, gate stops, moved commands forward to rubric, hooks are silent."""

from __future__ import annotations

import json

import pytest

REMOVED_WARNING = "the ticket guard was removed in v0.6.0"


def _run(main, args, capsys, stdin=None, monkeypatch=None):
    capsys.readouterr()
    if stdin is not None:
        import io

        monkeypatch.setattr("sys.stdin", io.StringIO(stdin))
    try:
        code = main(args)
    except SystemExit as exc:  # argparse refusals
        code = exc.code
    cap = capsys.readouterr()
    return code, cap.out, cap.err


# v0.5.4 call forms, plus commands and flags that never shipped (allow-rewrite, test-files) and an unknown flag:
# a removed command must not parse the rest of its arguments.
REMOVED = [
    ["marker", "start", "demo", "T1", "--mode", "goal"],
    ["marker", "status"],
    ["marker", "clear"],
    ["run", "red", "--type", "test", "--", "python", "-m", "pytest", "tests/test_app.py"],
    ["run", "green", "--", "python", "-m", "pytest", "tests/test_app.py"],
    ["rerun", "--ticket", "T1", "--", "python", "-m", "pytest", "tests/test_app.py"],
    ["red-replay", "--ticket", "T1"],
    ["tamper-scan", "--ticket", "T1", "--reason", "T1=kept on purpose"],
    ["summary", "--ticket", "T1", "--accept-lost-marker"],
    ["summary", "--ticket", "T1", "--a-flag-no-version-had"],
    ["docs-affected", "--base", "HEAD", "--ticket", "T1", "--json"],
    ["docs-checked", "docs/README.md", "--reason", "no change needed", "--ticket", "T1"],
    ["docs-waivers", "demo", "--base", "HEAD"],
    ["rollup", "demo", "--verdicts", "verdicts.json", "--transcripts", "transcripts"],
    ["commit-plan", "demo"],
    ["test-files", "--json", "--set", "tests/**"],
    ["allow-rewrite", "T2", "tests/test_app.py", "--spec", "demo", "--reason", "owner said so", "--revoke"],
]


@pytest.mark.parametrize("args", REMOVED, ids=lambda a: " ".join(a))
def test_removed_commands_warn_and_exit_zero(git_repo, capsys, args):
    from ticket_guard.__main__ import main as guard

    git_repo.write("verdicts.json", "[]\n")  # rollup's v0.5.4 inputs, so the old command reaches its own output
    (git_repo.root / "transcripts").mkdir()
    code, out, err = _run(guard, args, capsys)
    assert REMOVED_WARNING in err
    assert code == 0
    assert out == ""


def test_gate_names_spec_review_and_exits_one(git_repo, capsys):
    from ticket_guard.__main__ import main as guard

    code, _out, err = _run(guard, ["gate", "demo"], capsys)
    assert REMOVED_WARNING in err
    assert "spec:review" in err
    assert code == 1


# Every moved command; the refused and usage cases keep their exit codes through the forward.
MOVED = [
    (["docs-check"], 0),
    (["docs-drift", "--json"], 0),
    (["spec-status", "--json"], 0),
    (["spec-index"], 0),
    (["spec-index", "--check"], 1),
    (["current-state", "--check"], 1),
    (["tally", "--allowed", "pass"], 2),
    (["plan-check", "demo"], 0),
    (["metrics", "demo", "--base", "HEAD"], 0),
    (["launch", "demo"], 1),
    (["run-batches", "demo"], 1),
    (["decide", "T1", "accepted", "--spec", "demo"], 1),
    (["decisions", "export", "demo", "--out", "prior.jsonl"], 0),
    (["decisions", "import", "demo"], 1),
    (["block", "T9", "why", "--spec", "demo"], 1),
]


def _clean(repo):
    repo.git("checkout", "--", ".")
    repo.git("clean", "-fdq")


@pytest.mark.parametrize(("args", "expected"), MOVED, ids=lambda a: " ".join(a) if isinstance(a, list) else str(a))
def test_moved_commands_forward_with_the_same_exit_code(git_repo, capsys, args, expected):
    from rubric.__main__ import main as rubric
    from ticket_guard.__main__ import main as guard

    r_code, r_out, _ = _run(rubric, args, capsys)
    assert r_code == expected  # the case is what the table says it is
    _clean(git_repo)
    g_code, g_out, g_err = _run(guard, args, capsys)
    assert f"moved to rubric {args[0]}" in g_err
    assert f"moved to rubric {args[0]}" not in g_out
    assert g_code == r_code
    assert g_out == r_out


HOOK_EVENTS = ["pre-tool-use", "post-tool-use", "session-start", "stop"]


@pytest.mark.parametrize("event", HOOK_EVENTS)
def test_hook_prints_nothing_and_exits_zero(git_repo, capsys, monkeypatch, event):
    from ticket_guard.__main__ import main as guard

    # A leftover, unreadable v0.5.4 marker: the old hooks answered it with a deny or a block.
    (git_repo.guard).mkdir(parents=True, exist_ok=True)
    (git_repo.guard / "marker.json").write_text("{not json", encoding="utf-8")
    payload = json.dumps(
        {
            "session_id": "s1",
            "cwd": str(git_repo.root),
            "hook_event_name": event,
            "source": "compact",
            "tool_name": "Edit",
            "tool_input": {"file_path": "tests/test_app.py", "old_string": "3", "new_string": "4"},
        }
    )
    code, out, _ = _run(guard, ["hook", event], capsys, stdin=payload, monkeypatch=monkeypatch)
    assert out == ""
    assert code == 0
