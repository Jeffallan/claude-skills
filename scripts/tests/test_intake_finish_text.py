"""ir-12: intake's goal prompt finishes on the checklist alone, through `<finish>`."""

from __future__ import annotations

from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
GOAL = ROOT / "plugin/references/intake/goal-prompt.md"


def test_intake_goal_prompt_finishes_on_the_checklist() -> None:
    text = GOAL.read_text(encoding="utf-8")
    template = text.split("## Template", 1)[1].split("## Filling it", 1)[0]
    assert "<finish>" in template and "</finish>" in template
    assert "<done_when>" not in text

    kickoffs = [x for x in text.splitlines() if re.search(r"[\"']/goal ", x)]
    assert len(kickoffs) == 1, kickoffs
    kickoff = kickoffs[0]
    for part in ("docs/intake-checklist.md", "check:final", "Nothing else decides the stop"):
        assert part in kickoff, part
    sentences = re.split(r"(?<=[.!?])\s+", kickoff)
    checklist = next(s for s in sentences if "docs/intake-checklist.md" in s)
    assert "condition" not in checklist and "evidence" not in checklist, checklist
    assert "A blocked item is a normal finish: it needs no BLOCKED: line." in kickoff
    assert "`human-voice: no changes`" in kickoff


def test_intake_goal_condition_reads_the_finish_from_the_transcript() -> None:
    """The evaluator sees only the transcript, so the condition settles each point it misread."""
    text = GOAL.read_text(encoding="utf-8")
    kickoff = next(x for x in text.splitlines() if re.search(r"[\"']/goal ", x))
    # Phase 4 after `check:final` is outside the run, said outright.
    assert "Phase 4 items after `check:final` are outside this run" in kickoff
    # An item's BLOCKED: note is not a run-wide stop.
    assert "A BLOCKED: note on an item needs no stop from <stops>." in kickoff
    # The latest message carries the checklist state the evaluator would otherwise guess.
    quote = "each unchecked item through `check:final` quoted with its BLOCKED: note"
    assert quote in kickoff
    # The report's wording is the owner's to judge, never the evaluator's.
    assert "Nothing else decides the stop: the rest of the report" in kickoff
    assert len(kickoff) < 1000, len(kickoff)
    # The condition is a single-quoted shell argument: an apostrophe inside it ends the argument.
    goal = kickoff.split("'/goal ", 1)[1].rsplit("'", 1)[0]
    assert "'" not in goal, goal

    report = text.split("<final_report>", 1)[1].split("</final_report>", 1)[0]
    assert "each unchecked item through `check:final` quoted with its BLOCKED: note" in report
