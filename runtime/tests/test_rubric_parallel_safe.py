"""The harness check shows whether testing-setup made the harness parallel-safe; the record never gates."""

from __future__ import annotations

NOTE = "- [x] `intake:testing-setup`\n  - 2026-12-12: harness at abc. {line} Test paths: backend/tests/*\n"


def _parallel_safe(git_repo, start: str):
    from rubric import intake, result

    check = next(c for c in intake.CHECKS["harness"] if c.name == "parallel-safe")
    return check, check.fn(result.Context(git_repo.root, start, {}), check)


def test_a_declared_and_wired_run_suffix_passes(git_repo):
    start = git_repo.head()
    git_repo.write(
        "docs/intake-checklist.md",
        NOTE.format(line="Parallel-safe: yes (test database and e2e ports per INTAKE_TEST_RUN)."),
    )
    git_repo.write("backend/tests/conftest.py", 'import os\nRUN = os.environ.get("INTAKE_TEST_RUN", "")\n')
    git_repo.commit("test(intake): testing-setup")
    check, record = _parallel_safe(git_repo, start)
    assert check.gating is False
    assert record.status == "passed", record.items


def test_a_missing_declaration_is_shown_as_failed_but_never_gates(git_repo):
    start = git_repo.head()
    git_repo.write("docs/intake-checklist.md", NOTE.format(line="Not run, to avoid the shared test database."))
    git_repo.commit("test(intake): testing-setup")
    check, record = _parallel_safe(git_repo, start)
    assert (check.gating, record.status) == (False, "failed")
    assert any("Parallel-safe:" in i for i in record.items), record.items


def test_a_declaration_with_no_wiring_in_the_test_config_fails(git_repo):
    start = git_repo.head()
    git_repo.write("docs/intake-checklist.md", NOTE.format(line="Parallel-safe: yes (per-run database)."))
    git_repo.commit("test(intake): testing-setup")
    _, record = _parallel_safe(git_repo, start)
    assert record.status == "failed"
    assert any("INTAKE_TEST_RUN" in i for i in record.items), record.items
