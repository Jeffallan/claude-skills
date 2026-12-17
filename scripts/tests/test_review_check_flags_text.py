"""rrf-11: spec:review passes the plan's tests and allowances to rubric check."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLUGIN = ROOT / "plugin"


def test_review_passes_tests_and_allowed_breaks() -> None:
    text = (PLUGIN / "commands/spec/review.md").read_text()
    assert "--test <ticket>=<test>" in text
    assert "--allow-break" in text


def test_plan_template_has_files_and_allow_break_lines() -> None:
    text = (PLUGIN / "references/specs/templates/implementation-plan.md").read_text()
    assert "**Files:**" in text
    assert "**Allow break:**" in text
