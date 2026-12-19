"""launcher-interface-rv-7: `rubric next` reads `specsRoot` and whether the current state exists as committed at
HEAD, so its `inputs` cover every byte that shapes its output."""

from __future__ import annotations

import json

CONFIG = ".claude/workflow-config.json"


def _next(capsys) -> str:
    from rubric.__main__ import main

    code = main(["next", "--json"])
    out = capsys.readouterr()
    assert code == 0, out.err
    return out.out


def test_an_uncommitted_specs_root_leaves_next_unchanged(git_repo, capsys):
    from test_guard_batches import goal_prompt

    goal_prompt(git_repo)
    git_repo.git("branch", "spec/demo")
    before = _next(capsys)
    assert '"step": "goal"' in before

    git_repo.write(CONFIG, json.dumps({"specsRoot": "elsewhere/specs"}))
    assert _next(capsys) == before


def test_intake_follows_the_committed_current_state(git_repo, capsys):
    state = git_repo.write("docs/current-state.json", "{}\n")
    git_repo.commit("docs: current state")
    assert '"intake"' not in _next(capsys)

    state.unlink()  # deleted in the working tree only
    assert '"step": "intake"' not in _next(capsys)

    git_repo.commit("docs: drop the current state")
    assert '"step": "intake"' in _next(capsys)
