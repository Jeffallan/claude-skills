"""rrf-2: the ticket commands and the goal prompt run no guard, docs or waiver step."""

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PLUGIN = ROOT / "plugin"
EXECUTE = PLUGIN / "commands/ticket/execute.md"
COMPLETE = PLUGIN / "commands/ticket/complete.md"
TEMPLATE = PLUGIN / "references/specs/templates/goal-prompt.md"
GONE = (
    "guard marker",
    "guard run ",
    "guard rerun",
    "guard red-replay",
    "guard tamper-scan",
    "guard summary",
    "guard docs-affected",
    "guard docs-checked",
    "docs-check",
    "ticket-guard",
    "human-voice",
)


@pytest.mark.parametrize("path", [EXECUTE, COMPLETE, TEMPLATE], ids=lambda p: p.name)
def test_no_guard_docs_or_waiver_step(path: Path) -> None:
    text = path.read_text()
    assert [word for word in GONE if word in text] == []


def test_complete_keeps_the_ticket_trailer() -> None:
    assert "Ticket: <id>" in COMPLETE.read_text()


def test_the_goal_prompt_keeps_the_reread_line() -> None:
    assert "re-read this file" in TEMPLATE.read_text()


def test_launch_no_longer_allows_the_guard_skill() -> None:
    assert "Skill(fullstack-dev-skills:ticket-guard)" not in (PLUGIN / "references/specs/launch.md").read_text()


def test_unattended_rules_drop_the_companion_hooks() -> None:
    assert "companion skill's hooks" not in (PLUGIN / "references/specs/unattended.md").read_text()
