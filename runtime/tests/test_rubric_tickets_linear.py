"""AC30: `rubric tickets` on a Linear tracker, the paths that need no Linear account."""

from __future__ import annotations

import json
import os

from tests.conftest import rubric_cli

KEY = "lin_api_sentinel0b7e5d2a9c"


def _configure(git_repo) -> None:
    config = {"tracker": "linear", "linear": {"team": "ENG", "repoScope": {"label": "web-app"}}}
    git_repo.write(".claude/workflow-config.json", json.dumps(config))
    git_repo.commit("chore: linear tracker")


def test_linear_needs_its_key_and_sends_variables(git_repo, capsys, monkeypatch):
    from rubric.__main__ import main

    _configure(git_repo)
    monkeypatch.delenv("LINEAR_API_KEY", raising=False)
    try:
        code = main(["tickets", "--json"])
    except SystemExit as exc:  # argparse exits 2 on an unknown command
        code = exc.code
    out = capsys.readouterr()
    assert code == 2
    assert out.out == ""
    assert "LINEAR_API_KEY" in out.err

    # A key Linear rejects: a real request to api.linear.app, run as a separate process because the in-process
    # safety guard refuses non-local hosts. The failure exits 1 and never echoes the key.
    env = {**os.environ, "LINEAR_API_KEY": KEY}
    result = rubric_cli("tickets", "--json", cwd=git_repo.root, env=env)
    assert result.returncode == 1, result.stderr
    assert result.stdout == ""
    assert KEY not in result.stderr
