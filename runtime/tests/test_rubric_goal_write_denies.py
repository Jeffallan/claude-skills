"""AC25: a goal run's `claude` is denied edits to the shared store and to text tickets, by permission rule."""

from __future__ import annotations

import itertools
import json
from pathlib import Path
import shlex
import subprocess

import pytest

TICKETS = "docs/tickets"


def _launch(capsys, spec: str) -> tuple[int | str | None, list[str]]:
    """Exit code of `rubric launch <spec>` and the Edit rules among its --disallowedTools flags."""
    from rubric.__main__ import main

    try:
        code = main(["launch", spec])
    except SystemExit as exc:  # argparse exits 2 on an unknown command
        code = exc.code
    argv = shlex.split(capsys.readouterr().out.replace("\\\n", " "))
    return code, _edit_denies(argv)


def _edit_denies(argv: list[str]) -> list[str]:
    return [b for a, b in itertools.pairwise(argv) if a == "--disallowedTools" and b.startswith("Edit(")]


def _abs(path: Path) -> str:
    """A Claude Code permission path: `//` then the absolute path without its leading slash."""
    return "/" + path.resolve().as_posix()


def _store_rule(cwd: Path) -> str:
    common = subprocess.run(
        ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
        cwd=cwd,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    return f"Edit({_abs(Path(common) / 'ticket-guard')}/**)"


def _tickets_rule(top: Path) -> str:
    return f"Edit({_abs(top / TICKETS)}/**)"


def test_goal_launch_denies_edits_to_the_store_and_ticket_files(git_repo, capsys, monkeypatch, tmp_path):
    from_root = git_repo.root
    git_repo.write("docs/specs/todo/demo/goal-prompt.md", "<done_when>...</done_when>\n")
    git_repo.write(".claude/workflow-config.json", json.dumps({"text": {"ticketsDir": TICKETS}}))
    git_repo.commit("goal prompt and config")

    code, rules = _launch(capsys, "demo")
    assert code == 0
    assert sorted(rules) == sorted([_store_rule(from_root), _tickets_rule(from_root)])

    from rubric.batches import claude_args

    assert sorted(_edit_denies(claude_args(from_root))) == sorted(rules)

    # A linked worktree: the store is the shared one under the common dir, not the worktree's own .git file.
    wt = tmp_path / "linked"
    git_repo.git("worktree", "add", "-q", str(wt), "-b", "linked")
    monkeypatch.chdir(wt)
    code, rules = _launch(capsys, "demo")
    assert code == 0
    assert _store_rule(wt) == _store_rule(from_root)
    assert sorted(rules) == sorted([_store_rule(from_root), _tickets_rule(wt)])
    assert not any(str(wt / ".git") in r for r in rules)
    assert sorted(_edit_denies(claude_args(wt))) == sorted(rules)

    # ticketsDir unset: only the store rule.
    monkeypatch.chdir(from_root)
    git_repo.write(".claude/workflow-config.json", "{}")
    git_repo.commit("no ticketsDir")
    code, rules = _launch(capsys, "demo")
    assert code == 0
    assert rules == [_store_rule(from_root)]
    assert _edit_denies(claude_args(from_root)) == rules


@pytest.mark.parametrize("value", [5, ["x"], "tickets(1)", "tick*", "t?ckets", "tickets[0]"])
def test_a_tickets_dir_a_rule_cannot_hold_is_refused(git_repo, capsys, value):
    """A ticketsDir that is not text, or that holds a character a permission rule reads specially, is refused by name:
    a traceback or a rule that silently matches nothing would leave the ticket files writable."""
    git_repo.write("docs/specs/todo/demo/goal-prompt.md", "<done_when>...</done_when>\n")
    git_repo.write(".claude/workflow-config.json", json.dumps({"text": {"ticketsDir": value}}))
    git_repo.commit("goal prompt and a ticketsDir a rule cannot hold")

    from rubric.__main__ import main

    code = main(["launch", "demo"])
    out = capsys.readouterr()
    assert code == 1
    assert out.out == ""
    assert len(out.err.strip().splitlines()) == 1 and "text.ticketsDir" in out.err
