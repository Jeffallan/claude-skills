"""rrf-1: spec:create writes an "Acceptance and flows" section."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OVERVIEW = ROOT / "plugin/references/specs/templates/overview.md"
PLAN = ROOT / "plugin/references/specs/templates/implementation-plan.md"
CREATE = ROOT / "plugin/commands/spec/create.md"


def test_overview_template_has_the_acceptance_and_flows_section() -> None:
    text = OVERVIEW.read_text()
    for needle in (
        "## 4. Acceptance and flows",
        "| AC | Criterion | Test |",
        "| Name | Where the user meets it |",
        "| Flow | Steps | AC |",
        "stand-in: <command>",
        "## 5. Design",
        "## 9. Linked tickets",
    ):
        assert needle in text, needle
    assert "## 4. Design" not in text


def test_plan_template_criteria_cite_ac_ids() -> None:
    assert "- [ ] <AC ID>:" in PLAN.read_text()


def test_create_names_acceptance_and_flows_and_the_test_form() -> None:
    text = CREATE.read_text()
    assert "acceptance and flows" in text
    assert "rubric check --test" in text
