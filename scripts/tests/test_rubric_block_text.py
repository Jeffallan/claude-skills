"""rrf-3: blocked tickets go through rubric block."""

from pathlib import Path
import re

import pytest

ROOT = Path(__file__).resolve().parents[2]
PLUGIN = ROOT / "plugin"
EXECUTE = PLUGIN / "commands/ticket/execute.md"
COMPLETE = PLUGIN / "commands/ticket/complete.md"
TEMPLATE = PLUGIN / "references/specs/templates/goal-prompt.md"
UNATTENDED = PLUGIN / "references/specs/unattended.md"


@pytest.mark.parametrize("path", [TEMPLATE, EXECUTE, COMPLETE, UNATTENDED], ids=lambda p: p.name)
def test_no_guard_block_or_commit_plan(path: Path) -> None:
    text = path.read_text()
    assert "guard block" not in text
    assert "guard commit-plan" not in text


@pytest.mark.parametrize("path", [EXECUTE, COMPLETE, TEMPLATE], ids=lambda p: p.name)
def test_no_guard_word_outside_the_ticket_guard(path: Path) -> None:
    text = path.read_text().replace("the ticket guard", "")
    assert re.findall(r".{0,40}\bguard\b.{0,40}", text) == []


def test_the_goal_prompt_blocks_through_rubric() -> None:
    assert 'rubric block <ticket> "<reason>"' in TEMPLATE.read_text()


@pytest.mark.parametrize("path", [EXECUTE, COMPLETE], ids=lambda p: p.name)
def test_the_ticket_commands_define_rubric(path: Path) -> None:
    assert "runtime/rubric.pyz" in path.read_text()
