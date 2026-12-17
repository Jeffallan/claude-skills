"""rrf-6: after the code passes, spec:review starts the doc writer, which updates the docs and runs rubric check --docs."""

from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[2] / "plugin"
REVIEW = PLUGIN / "commands/spec/review.md"
PROCEDURE = PLUGIN / "references/review/doc-writer.md"


def test_review_names_the_writer_its_procedure_and_the_docs_check() -> None:
    text = REVIEW.read_text()
    for needle in ("fullstack-dev-skills:doc-writer", "references/review/doc-writer.md", "rubric check --docs"):
        assert needle in text, needle


def test_the_writer_step_comes_after_the_pass_step() -> None:
    text = REVIEW.read_text()
    assert "## Step 3: Pass or fail" in text
    assert "fullstack-dev-skills:doc-writer" in text
    assert text.index("## Step 3: Pass or fail") < text.index("fullstack-dev-skills:doc-writer")


def test_the_procedure_reads_the_ac_table_user_facing_names_and_user_flows() -> None:
    assert PROCEDURE.is_file(), PROCEDURE
    text = PROCEDURE.read_text()
    for needle in ("AC table", "user-facing names", "user flows", "rubric check --docs", "Markdown only"):
        assert needle in text, needle
