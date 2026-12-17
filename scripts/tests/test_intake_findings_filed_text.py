"""Doc writers record observations and never file; adjudicators judge and `rubric intake-file` files (owner design, 2026-12-13)."""

from __future__ import annotations

from pathlib import Path

INTAKE = Path(__file__).resolve().parents[2] / "plugin/references/intake"


def _text(rel: str) -> str:
    return (INTAKE / rel).read_text(encoding="utf-8")


DOC_PROCS = sorted((INTAKE / "procedures").glob("document-*.md"))


def test_writers_observe_adjudicators_judge_and_rubric_files() -> None:
    rules = _text("findings.md")
    assert "Writers observe, adjudicators judge, `rubric intake-file` files." in rules
    assert "Every defect a doc states is a finding" not in rules
    assert "Each gotcha bullet ends" not in rules


def test_an_unknown_deployment_value_is_filed_and_asked() -> None:
    rules = _text("findings.md")
    assert "An Open question never stands in for a finding" not in rules
    assert "filed as a suspected defect, and the Open question is asked as well" in rules
    assert "re-rate" in rules


def test_a_security_setting_set_on_purpose_is_still_observed() -> None:
    security = _text("procedures/document-security.md")
    assert "set on purpose is still an observation" in security


def test_every_doc_writer_observes_before_prose_and_files_nothing() -> None:
    assert len(DOC_PROCS) == 13
    for proc in DOC_PROCS:
        text = proc.read_text(encoding="utf-8")
        assert "references/intake/observations.md" in text, proc.name
        assert "Tracker edits" not in text, proc.name
        assert "Not a defect:" not in text, proc.name
        assert "F-P<slot>" not in text, proc.name


def test_every_gotchas_template_is_left_to_rubric() -> None:
    procs = [p for p in DOC_PROCS if "## Gotchas for implementers" in p.read_text()]
    assert len(procs) == 11
    for proc in procs:
        text = proc.read_text(encoding="utf-8")
        assert "## Gotchas for implementers\n<!-- gotchas:begin -->\n<!-- gotchas:end -->\n" in text, proc.name
        assert "Finding: F-P" not in text, proc.name


def test_backed_by_names_an_observation() -> None:
    security = _text("procedures/document-security.md")
    header = next(line for line in security.splitlines() if line.startswith("| Layer |"))
    assert header.rstrip(" |").endswith("Backed by"), header
    assert "UX-only gates (each with its `Backed by`)" in security
    for rel in ("procedures/document-security.md", "procedures/document-user-model.md"):
        assert "the observation id" in _text(rel), rel
        assert "or the finding id" not in _text(rel), rel


def test_doc_items_report_observations() -> None:
    rules = _text("rules.md")
    section = rules.split("## The item report")[1].split("\n## ")[0]
    assert "Observations: <" in section.split("```")[1]


def test_a_matrix_cell_that_breaks_an_invariant_is_an_observation() -> None:
    access = _text("access-control.md")
    assert "is an observation with the invariant as its hint" in access
    assert "A cell that breaks an invariant is a finding" not in access


def test_the_coordinator_leaves_gotchas_to_rubric_intake_file() -> None:
    command = (INTAKE.parents[1] / "commands/intake.md").read_text(encoding="utf-8")
    assert "Every Gotchas bullet in the item's docs ends with a verdict" not in command
    assert "holds only its empty `<!-- gotchas:begin -->` and `<!-- gotchas:end -->` markers" in command
