"""rrf-8: spec:complete updates the system description through the architect, checks the docs, and drops docs:verify."""

from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
PLUGIN = ROOT / "plugin"
COMPLETE = PLUGIN / "commands/spec/complete.md"


def _step2() -> str:
    found = re.search(r"(?ms)^## Step 2: Completion commit\n(.*?)(?=^## Step 3)", COMPLETE.read_text())
    assert found, "complete.md has no Step 2"
    return found[1]


def _item(step: str, n: int) -> str:
    found = re.search(rf"(?ms)^{n}\. (.*?)(?=^\d+\. |\Z)", step)
    assert found, f"Step 2 has no item {n}"
    return found[1]


def test_step2_updates_the_description_through_the_architect() -> None:
    step = _step2()
    for needle in (
        "fullstack-dev-skills:architect",
        "rubric check --docs",
        "rubric current-state --check",
        "Intake: intake:create-system-description",
    ):
        assert needle in step, needle


def test_the_description_item_asks_the_owner_nothing() -> None:
    item = _item(_step2(), 6)
    assert "fullstack-dev-skills:architect" in item
    assert "AskUserQuestion" not in item


def test_docs_verify_is_gone() -> None:
    for path in (
        COMPLETE,
        PLUGIN / "commands/spec/complete.yaml",
        PLUGIN / "references/specs/layout.md",
    ):
        text = path.read_text()
        assert "docs:verify" not in text, path
        assert "docs-verify" not in text, path


def test_the_pr_body_holds_a_description_checklist() -> None:
    text = (PLUGIN / "references/adapters/code-host-github.md").read_text()
    body = text.split("## PR body", 1)[1].split("\n## ", 1)[0]
    assert "- [ ]" in body
    assert "citation" in body


def test_spec_current_still_asks_the_owner_which_changes_to_apply() -> None:
    text = (PLUGIN / "commands/spec/current.md").read_text()
    assert "ask the owner which to apply" in text
