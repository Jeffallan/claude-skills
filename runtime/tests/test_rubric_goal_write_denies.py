"""AC25, AC16: a goal run's `claude` is denied edits to text tickets by a repo-relative permission rule."""

from __future__ import annotations

import itertools
import json
import shlex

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


def test_goal_launch_denies_edits_to_the_ticket_files(git_repo, capsys):
    """The ticketsDir rule is the only Edit rule, `claude_args` gives the same one, and an unset ticketsDir gives none."""
    from rubric.batches import claude_args

    git_repo.write("docs/specs/todo/demo/goal-prompt.md", "<done_when>...</done_when>\n")
    git_repo.write(".claude/workflow-config.json", json.dumps({"text": {"ticketsDir": TICKETS}}))
    git_repo.commit("goal prompt and config")
    code, rules = _launch(capsys, "demo")
    assert (code, rules) == (0, [f"Edit(./{TICKETS}/**)"])
    assert _edit_denies(claude_args(git_repo.root)) == rules

    git_repo.write(".claude/workflow-config.json", "{}")
    git_repo.commit("no ticketsDir")
    code, rules = _launch(capsys, "demo")
    assert (code, rules) == (0, [])
    assert _edit_denies(claude_args(git_repo.root)) == []


@pytest.mark.parametrize(
    "value", [5, ["x"], "tickets(1)", "tick*", "t?ckets", "tickets[0]", "/abs/tickets", "../out", "a/../../x", "."]
)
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


def test_deny_rules_are_repo_relative_and_name_no_store(git_repo, capsys, monkeypatch, tmp_path):
    """AC16 (#593): no absolute checkout path in `rubric launch`'s rules or `next`'s args; the ticketsDir rule is
    repo-relative, and the decision-store rule is gone (no check reads the store since v0.6.0)."""
    from rubric.__main__ import main

    relative = {f"Edit({TICKETS}/**)", f"Edit(./{TICKETS}/**)"}
    git_repo.write("docs/specs/todo/demo/goal-prompt.md", "<done_when>...</done_when>\n")
    git_repo.write(".claude/workflow-config.json", json.dumps({"text": {"ticketsDir": TICKETS}}))
    git_repo.commit("goal prompt and config")
    git_repo.git("branch", "spec/demo")
    roots = {str(git_repo.root), str(git_repo.root.resolve())}

    code, rules = _launch(capsys, "demo")
    assert code == 0
    assert len(rules) == 1 and rules[0] in relative
    assert not any("ticket-guard" in r or "//" in r for r in rules)

    try:
        code = main(["next", "--json"])
    except SystemExit as exc:
        code = exc.code
    out = capsys.readouterr().out
    assert code == 0
    assert not any(root in out for root in roots)
    goal = next(a for a in json.loads(out)["actions"] if a["id"] == "demo:goal")
    assert _edit_denies(goal["args"]) == rules

    # A linked worktree gets the same rule: nothing in it names where the checkout sits.
    wt = tmp_path / "linked"
    git_repo.git("worktree", "add", "-q", str(wt), "-b", "linked")
    monkeypatch.chdir(wt)
    code, wt_rules = _launch(capsys, "demo")
    assert (code, wt_rules) == (0, rules)

    # An absolute or `..` ticketsDir cannot be written repo-relative, so it is refused by name.
    monkeypatch.chdir(git_repo.root)
    for value in ("/srv/tickets", "../tickets", "docs/../../tickets"):
        git_repo.write(".claude/workflow-config.json", json.dumps({"text": {"ticketsDir": value}}))
        git_repo.commit(f"ticketsDir {value}")
        code = main(["launch", "demo"])
        out = capsys.readouterr()
        assert (code, out.out) == (1, ""), value
        assert "text.ticketsDir" in out.err
