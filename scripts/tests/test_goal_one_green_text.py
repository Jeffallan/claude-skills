"""rv-16: in goal mode a ticket runs GREEN once and prints one summary; attended keeps both."""

from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
EXECUTE = ROOT / "plugin/commands/ticket/execute.md"
COMPLETE = ROOT / "plugin/commands/ticket/complete.md"


def section(path: Path, start: str) -> str:
    # a "## <ticket>" line inside a fenced template is not a section heading
    return re.split(r"\n## (?!<)", path.read_text(encoding="utf-8").split(start)[1])[0]


def test_execute_skips_its_summary_in_goal_mode() -> None:
    step = section(EXECUTE, "## Step 7: Hand off\n")
    assert "Goal mode: skip this summary and run `ticket:complete <ticket>` at once" in step


def test_execute_keeps_its_summary_attended() -> None:
    step = section(EXECUTE, "## Step 7: Hand off\n")
    assert "Attended: show this summary" in step
    assert "| RED | <command> | <non-zero> |" in step


def test_complete_runs_only_the_verify_commands_in_goal_mode() -> None:
    step = section(COMPLETE, "## Step 2: Checks\n")
    assert "Goal mode: run only the `verify` commands" in step
    assert "GREEN is part of the full suite" in step


def test_complete_keeps_both_checks_attended() -> None:
    step = section(COMPLETE, "## Step 2: Checks\n")
    assert "Attended: run each" in step
    assert "with the GREEN command `ticket:execute` showed" in step
