"""rrf-4: spec:review runs rubric check, then one grader scores the code items against the anchors."""

from pathlib import Path

REVIEW = Path(__file__).resolve().parents[2] / "plugin/commands/spec/review.md"


def test_review_names_the_check_the_grader_and_its_files() -> None:
    text = REVIEW.read_text()
    for needle in (
        "rubric check",
        "references/review/judgment.md",
        "review/judgment-code.md",
        "fullstack-dev-skills:reviewer",
        "flag-only",
        "decisions.jsonl",
        "--test <ticket>=<test>",
    ):
        assert needle in text, needle


def test_the_check_runs_before_the_grader() -> None:
    text = REVIEW.read_text()
    assert "rubric check" in text and "review/judgment-code.md" in text
    assert text.index("rubric check") < text.index("review/judgment-code.md")


def test_no_verifiers_and_no_rollup() -> None:
    text = REVIEW.read_text()
    assert "fullstack-dev-skills:verifier" not in text
    assert "guard rollup" not in text
