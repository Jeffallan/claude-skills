"""rrf-7: after the doc writer, two reviewer agents grade the docs: D1 from the docs alone, D2 to D5 against the code."""

from pathlib import Path
import re

PLUGIN = Path(__file__).resolve().parents[2] / "plugin"
REVIEW = PLUGIN / "commands/spec/review.md"


def _docs_review_step() -> str:
    text = REVIEW.read_text()
    found = re.search(r"(?ms)^### Docs graders\n(.*?)(?=^##)", text)
    assert found, "review.md has no '### Docs graders' step"
    return found[1]


def test_the_docs_review_step_names_the_graders_and_their_file() -> None:
    step = _docs_review_step()
    for needle in ("fullstack-dev-skills:reviewer", "review/judgment-docs.md", "from the docs alone"):
        assert needle in step, needle


def test_the_writer_is_not_a_docs_grader() -> None:
    assert "doc-writer" not in _docs_review_step()


def test_the_docs_graders_start_in_one_message_with_no_fallback() -> None:
    text = REVIEW.read_text()
    assert "in one message" in text
    assert text.count("never schedule a fallback") >= 2
