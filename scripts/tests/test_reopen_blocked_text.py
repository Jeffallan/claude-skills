"""#578: the guide and spec:create say how to reopen a blocked ticket."""

from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]


def test_goal_runs_says_how_a_blocked_row_returns_to_pending() -> None:
    text = (ROOT / "docs/GOAL_RUNS.md").read_text(encoding="utf-8")
    section = text.split("\n## When something goes wrong\n")[1].split("\n## ")[0]
    assert "Pending" in section
    assert "git apply -3" in section
    assert "spec:create" in section


def test_spec_create_names_the_rerun_of_a_blocked_ticket() -> None:
    lines = (ROOT / "plugin/commands/spec/create.md").read_text(encoding="utf-8").splitlines()
    assert any("Blocked" in line and "Pending" in line and re.search(r"\b[Rr]erun", line) for line in lines)
