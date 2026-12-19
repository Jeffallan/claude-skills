"""AC6, AC7, AC8 (#606): the default base follows the spec base spec:triage recorded, and goal runs may not change it."""

from __future__ import annotations

import itertools
import shlex


def _stack(git_repo) -> None:
    """main, then spec/pred cut from main, then spec/x cut from spec/pred, each with its own commit; ends on spec/x."""
    git_repo.write("main.txt", "main\n")
    git_repo.commit("on main")
    git_repo.git("checkout", "-q", "-b", "spec/pred")
    git_repo.write("pred.txt", "pred\n")
    git_repo.commit("on spec/pred")
    git_repo.git("checkout", "-q", "-b", "spec/x")
    git_repo.write("x.txt", "x\n")
    git_repo.commit("on spec/x")


def test_the_default_base_follows_the_recorded_spec_base(git_repo):
    from rubric import metrics

    _stack(git_repo)
    git_repo.git("config", "branch.spec/x.specBase", "spec/pred")
    expected = git_repo.git("merge-base", "HEAD", "spec/pred")
    assert expected != git_repo.git("merge-base", "HEAD", "main")
    assert metrics.default_base(git_repo.root) == expected


def test_an_unknown_spec_base_falls_back_with_a_note(git_repo, capsys):
    from rubric import metrics

    _stack(git_repo)
    git_repo.git("config", "branch.spec/x.specBase", "spec/gone")
    assert metrics.default_base(git_repo.root) == git_repo.git("merge-base", "HEAD", "main")
    assert "specBase" in capsys.readouterr().err


def test_goal_runs_are_denied_git_config(git_repo, capsys):
    from rubric import batches
    from rubric.__main__ import main

    git_repo.write("docs/specs/todo/demo/goal-prompt.md", "<done_when>...</done_when>\n")
    git_repo.commit("goal prompt")
    code = main(["launch", "demo"])
    argv = shlex.split(capsys.readouterr().out.replace("\\\n", " "))
    denies = [b for a, b in itertools.pairwise(argv) if a == "--disallowedTools"]
    assert code == 0
    assert "Bash(git config:*)" in denies
    assert "Bash(git config:*)" in batches.DENY
