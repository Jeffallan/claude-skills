"""#569: the goal prompt's <finish> compiles a stale current state in its own commit."""

from pathlib import Path

TEMPLATE = Path(__file__).resolve().parents[2] / "plugin/references/specs/templates/goal-prompt.md"


def finish() -> str:
    return TEMPLATE.read_text(encoding="utf-8").split("\n<finish>\n")[1].split("</finish>")[0]


def test_finish_compiles_the_current_state_in_its_own_commit() -> None:
    text = finish()
    assert "rubric current-state" in text
    assert "docs(system): compile current state" in text
