"""The reviewer and verifier agents describe the callers v0.6.0 gives them: spec:review starts reviewers as graders,
never a reviewer panel, and only intake's judgment item J10 starts the verifier."""

from __future__ import annotations

from pathlib import Path

AGENTS = Path(__file__).resolve().parents[2] / "plugin/agents"


def _parts(name: str) -> tuple[str, str]:
    text = (AGENTS / f"{name}.md").read_text(encoding="utf-8")
    front, body = text.split("\n---\n", 1)
    description = next(line for line in front.splitlines() if line.startswith("description:"))
    return description, body


def test_the_reviewer_is_a_grader_for_spec_review() -> None:
    description, body = _parts("reviewer")
    assert "panel" not in description
    assert "spec:review" in description and "grader" in description
    assert "review/<reviewer>.md" not in body
    assert "blocking, warning, advisory" not in body
    assert "references/review/judgment.md" in body


def test_the_verifier_serves_intakes_j10_not_spec_review() -> None:
    description, body = _parts("verifier")
    assert "spec:review" not in description
    assert "J10" in description and "intake" in description
    assert "references/review/verifier.md" not in body
