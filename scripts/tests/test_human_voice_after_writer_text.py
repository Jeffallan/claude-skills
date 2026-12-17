"""rv-20: the human-voice pass runs in spec:review's docs step, after the doc writer and before the docs commit."""

from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[2] / "plugin"
REVIEW = PLUGIN / "commands/spec/review.md"
WRITER = PLUGIN / "references/review/doc-writer.md"
TEMPLATE = PLUGIN / "references/specs/templates/goal-prompt.md"
COMPLETE = PLUGIN / "commands/spec/complete.md"


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def docs_step() -> str:
    return read(REVIEW).split("### Docs, after a pass\n")[1].split("\n### ")[0]


def test_review_runs_human_voice_after_the_writer_and_before_the_docs_commit() -> None:
    step = docs_step()
    assert "writing-with-agents:human-voice" in step
    writer = step.index("fullstack-dev-skills:doc-writer")
    voice = step.index("writing-with-agents:human-voice")
    commit = step.index("docs(<spec-name>): update the docs for the spec")
    assert writer < voice < commit


def test_the_human_voice_pass_changes_wording_only() -> None:
    assert "Change wording only, never a claim, citation, link or `related:` list" in docs_step()


def test_the_doc_writer_leaves_the_human_voice_pass_to_the_session() -> None:
    assert "human-voice pass" in read(WRITER)


def test_the_goal_prompt_finish_has_no_human_voice_pass() -> None:
    assert "human-voice" not in read(TEMPLATE).split("\n<finish>\n")[1].split("</finish>")[0]


def test_spec_complete_names_the_review_pass_not_a_goal_run_pass() -> None:
    text = read(COMPLETE)
    assert "the human-voice pass the goal run made" not in text
    assert "the human-voice pass `spec:review` made" in text
