"""`rubric plan-check` reads the overview's Readiness column, as `intake-verdicts` reads intake's verdicts."""

from rubric.__main__ import main

OVERVIEW = "docs/specs/todo/demo/overview.md"
HEAD = "## Readiness\n\n| Ticket | Readiness | Evidence or question |\n|--------|-----------|----------------------|\n"


def overview(git_repo, *rows):
    git_repo.write(OVERVIEW, "# Demo\n\n" + HEAD + "".join(f"| {t} | {r} | x |\n" for t, r in rows) + "\n## Purpose\n")


def test_every_readiness_form_passes(git_repo, capsys):
    overview(
        git_repo,
        ("T1", "Ready"),
        ("T2", "Ready"),
        ("T3", "Ready"),
        ("T4", "Blocked: question"),
        ("T5", "Blocked: decision"),
        ("T6", "Blocked: needs-spec"),
        ("T7", "Already done"),
    )
    assert main(["plan-check", "demo"]) == 0, capsys.readouterr().err


def test_a_readiness_outside_its_forms_is_refused(git_repo, capsys):
    overview(
        git_repo, ("T1", "Ready"), ("T2", "Ready"), ("T3", "Ready"), ("T4", "Blocked"), ("T5", "blocked: question")
    )
    assert main(["plan-check", "demo"]) == 1
    err = capsys.readouterr().err
    assert "T4: Readiness 'Blocked' is not one of Ready, Blocked: question" in err
    assert "T5: Readiness 'blocked: question'" in err


def test_a_ready_ticket_with_no_plan_row_is_refused(git_repo, capsys):
    overview(git_repo, ("T1", "Ready"), ("T2", "Ready"), ("T3", "Ready"), ("T9", "Ready"))
    assert main(["plan-check", "demo"]) == 1
    assert "T9: Ready in the overview, and the plan has no Completion Status row for it" in capsys.readouterr().err


def test_a_spec_without_an_overview_is_not_read(git_repo, capsys):
    assert main(["plan-check", "demo"]) == 0
