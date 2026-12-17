"""Observe then judge: writers record observations, adjudicators judge them, rubric files the verdicts (owner, 2026-12-13)."""

from __future__ import annotations

from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[2] / "plugin"
INTAKE = PLUGIN / "commands/intake.md"
IREF = PLUGIN / "references/intake"
TESTING = ("testing-features", "testing-authorization", "testing-owasp", "testing-user-flows")


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def test_intake_runs_the_five_rubric_commands() -> None:
    text = _read(INTAKE)
    for command in (
        "rubric intake-observations <slug>",
        "rubric intake-verdicts <slug>",
        "rubric intake-file",
        "rubric intake-route-tests",
        "rubric intake-test-results",
    ):
        assert command in text, command


def test_an_adjudicator_judges_each_observations_file_in_the_background() -> None:
    text = _read(INTAKE)
    assert "| `fullstack-dev-skills:adjudicator` | `adjudicate`" in text
    assert "### Judging observations" in text
    assert "### The adjudicator brief" in text
    assert "procedures/adjudicate.md" in text
    assert "in the background" in text.split("### Judging observations", 1)[1]


def test_each_wave_is_filed_in_its_own_commit() -> None:
    text = _read(INTAKE)
    assert "`docs(intake): file <wave>`" in text
    assert "`Intake: intake:file-<wave>`" in text
    assert "`Intake: intake:file-testing`" in text
    assert "Open questions with the adjudicator's best guess" in text


def test_writers_file_nothing() -> None:
    text = _read(INTAKE)
    brief = text.split("### The brief", 1)[1].split("```")[1]
    assert "file nothing" in brief
    assert "Provisional finding ids" not in brief
    assert "Tracker edits" not in brief


def test_testing_writers_get_their_routed_defects() -> None:
    batch = _read(INTAKE).split("### Parallel testing writers", 1)[1].split("### The brief", 1)[0]
    assert "Routed defects:" in batch
    assert "test_needed" in batch
    assert "readjudicate.json" in batch
    for item in TESTING:
        proc = _read(IREF / f"procedures/{item}.md")
        assert f"docs/intake-observations/results/{item}.json" in proc, item
        assert f"docs/intake-observations/{item}.json" in proc, item
        assert "Tracker edits" not in proc, item


def test_tech_debt_folds_in_the_debt_verdicts() -> None:
    assert "docs/intake-observations/debt.md" in _read(IREF / "procedures/tech-debt.md")


def test_review_dismissals_is_gone() -> None:
    assert not (IREF / "procedures/review-dismissals.md").exists()
    for path in (INTAKE, IREF / "checklist.md", PLUGIN.parent / "docs/workflow/intake-phase.md"):
        text = _read(path)
        assert "review-dismissals" not in text, path.name
        assert "Dismissals reviewed" not in text, path.name


def test_debt_is_a_code_quality_measure_only() -> None:
    """ir-fix6 (owner, 2026-12-13): every behaviour a severity.md row covers is a defect, Low included."""
    adj = _read(IREF / "procedures/adjudicate.md")
    assert "a code-quality measure (complexity, duplication, a lint count) with no behaviour attached" in adj
    assert "no wrong behaviour today, only a gap" not in adj
    assert "still its own defect when the mechanism differs" in adj
    assert "cyclomatic complexity of 40" in adj
    assert '"verdict": "debt", "reason": "unused field' not in adj
    td = _read(IREF / "procedures/tech-debt.md")
    assert "hardening gaps, dead code, unused fields and missing practices" not in td


def test_intended_needs_an_intent_item_that_states_the_behaviour_is_wanted() -> None:
    """fix 27 (owner, 2026-12-13): a TODO, a template, a story line, a library default or the code itself is not intent."""
    adj = _read(IREF / "procedures/adjudicate.md")
    assert "states the behaviour is wanted" in adj
    assert "a comment that says why" in adj
    for weak in (
        "a TODO, FIXME or",
        "a template or example file",
        "a user story or checklist line, ticked or not",
        "a library default",
        "the code merely being written that way",
    ):
        assert weak in adj, weak
    assert "With no valid intent item, a behaviour any `severity.md` row covers is a `defect`" in adj
    assert "TODO-marked dev setting" in adj
    assert (
        '"The library does it by default" is not intent, and neither is the code being written on purpose.' not in adj
    )


def test_each_defect_at_one_symbol_keeps_its_own_title() -> None:
    adj = _read(IREF / "procedures/adjudicate.md")
    assert "reuse that title word for word" not in adj
    assert "its own `title`, even at the same `where`" in adj
    for text in (_read(INTAKE), _read(IREF / "findings.md")):
        assert "one issue per distinct defect" in text
        assert "`(1) ... (2) ...`" in text  # one numbered item per issue on each field line, as intake-file writes it


def test_unrouted_contradictions_go_back_to_the_adjudicator() -> None:
    for item in TESTING:
        proc = _read(IREF / f"procedures/{item}.md")
        assert "even one not routed to you" in proc, item
    assert "`contradicts`, routed or not," in _read(INTAKE)
