"""rv-26: the command files rrf-10 moved to rubric call it for a moved command and define it."""

from pathlib import Path
import re

import pytest

ROOT = Path(__file__).resolve().parents[2]
RUBRIC_CALL = re.compile(r"rubric (docs-check|current-state|spec-index|spec-status|docs-drift)\b")
# From rrf-10's diff (12410c6). ticket/execute.md is left out: later tickets dropped its moved-command call.
MOVED_TO_RUBRIC = [
    "plugin/commands/common-ground.md",
    "plugin/commands/discovery/approve.md",
    "plugin/commands/intake.md",
    "plugin/commands/spec/complete.md",
    "plugin/commands/spec/create.md",
    "plugin/commands/spec/current.md",
    "plugin/commands/spec/diff.md",
    "plugin/commands/spec/review.md",
    "plugin/commands/spec/status.md",
    "plugin/commands/spec/triage.md",
]


@pytest.mark.parametrize("command", MOVED_TO_RUBRIC)
def test_rrf10_command_calls_and_defines_rubric(command: str) -> None:
    text = (ROOT / command).read_text()
    call = next(RUBRIC_CALL.finditer(text), None)
    assert call is not None, f"{command} calls no moved command through rubric"
    assert "runtime/rubric.pyz" in text, f"{command} does not define rubric"
