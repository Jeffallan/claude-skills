"""Review text the rewrite left stale, and the docs graders' gaps after review round 5 (rubric-review-flow rv-7)."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def test_the_goal_prompt_finish_steps_describe_the_rewritten_review():
    finish = read("plugin/references/specs/templates/goal-prompt.md").split("\n<finish>\n")[1].split("</finish>")[0]
    for stale in ("the panel", "verifiers", "rollup", "triage", "blocking findings"):
        assert stale not in finish, stale
    assert "review/result.md" in finish


def test_spec_status_names_no_ticket_in_progress_column():
    intro = read("plugin/commands/spec/status.md").split("# Spec Status\n")[1].split("\n\n`rubric")[0]
    assert "ticket in progress" not in intro
    assert "review gate" in intro


def test_review_description_and_outputs_name_the_docs_step_and_the_result():
    description = read("plugin/commands/spec/review.md").split("description: ")[1].split("\n")[0]
    assert "docs" in description
    assert "Use when" in description
    outputs = read("plugin/commands/spec/review.yaml").split("outputs:")[1].split("requires:")[0]
    assert "docs" in outputs and "result.md" in outputs


def test_spec_review_doc_says_who_runs_an_attended_fix_round_and_when_a_missing_tool_flags():
    text = read("docs/workflow/spec-review.md")
    assert "`spec:review` runs them itself" in text
    assert "a shown-only record flags nothing" in text


def test_spec_status_doc_says_what_to_do_about_an_unreadable_result():
    para = next(p for p in read("docs/workflow/spec-status.md").split("\n\n") if "`unreadable`" in p)
    assert "rerun `spec:review`" in para


def test_spec_complete_doc_says_what_a_refused_gate_does():
    text = read("docs/workflow/spec-complete.md")
    para = next(
        p for p in text.split("\n\n") if p.startswith("`review/result.md` must hold a whole")
    )  # the one gate path left
    assert "stops and names" in para


def test_the_network_sentence_names_pre_commit_and_uv():
    for rel in ("plugin/README.md", "docs/architecture/external-integrations.md", "docs/intake-existing-docs.md"):
        line = next(ln for ln in read(rel).splitlines() if "reaches the network only through" in ln)
        assert "pre-commit" in line and "uv" in line, rel
