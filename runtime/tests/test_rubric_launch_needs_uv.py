"""#563: `rubric launch` and `rubric run-batches` refuse to start a goal run when uv is not on PATH.

The goal run calls rubric through `uv run`, so without uv it would stop at its first rubric call.
"""

from __future__ import annotations

from pathlib import Path
import shutil

import pytest
from test_guard_batches import goal_prompt


def _path_without_uv(tmp_path: Path) -> str:
    """A PATH holding the real git and nothing else, so `uv` cannot be found."""
    found = shutil.which("git")
    assert found, "git must be on PATH for this test"
    folder = tmp_path / "bin-without-uv"
    folder.mkdir()
    (folder / "git").symlink_to(found)
    return str(folder)


def _run(args: list[str], capsys) -> tuple[int, str, str]:
    from rubric.__main__ import main

    capsys.readouterr()
    code = main(args)
    cap = capsys.readouterr()
    return code, cap.out, cap.err


@pytest.mark.parametrize("command", ["launch", "run-batches"])
def test_a_goal_run_does_not_start_without_uv(git_repo, tmp_path, monkeypatch, capsys, command):
    goal_prompt(git_repo)
    no_session = shutil.which("false")  # stands where claude goes: a run that got this far would start nothing
    assert no_session
    monkeypatch.setenv("PATH", _path_without_uv(tmp_path))
    code, out, err = _run([command, "demo", "--claude", no_session], capsys)
    assert (code, out) == (1, "")
    assert "uv is not on PATH" in err and "https://docs.astral.sh/uv/" in err


def test_launch_with_uv_on_path_prints_the_command(git_repo, capsys):
    assert shutil.which("uv"), "uv must be on PATH for this test"
    goal_prompt(git_repo)
    code, out, err = _run(["launch", "demo"], capsys)
    from rubric.batches import CD_TOP

    assert code == 0 and out.startswith(CD_TOP + "claude \\\n") and "uv is not on PATH" not in err
