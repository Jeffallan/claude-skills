"""A folder the branch puts at .coveragerc keeps the base's coverage settings out, so both coverage checks fail
(review F106, added after rv-39's RED)."""

from __future__ import annotations

from test_rubric_coverage import _real


def test_a_folder_the_branch_puts_at_coveragerc_fails_both_coverage_checks(git_repo):
    from rubric import coverage

    base = _real(git_repo, {})
    git_repo.write(".coveragerc/keep.txt", "k\n")  # where the base's coverage settings go
    git_repo.commit("a folder at .coveragerc")
    for check in (coverage.overall_check, coverage.changed_lines_check):
        record = check(git_repo.root, base)
        assert (record.status, record.items) == ("failed", [".coveragerc"]), (check.__name__, record.reason)
    assert record.reason.endswith("the branch put a folder at .coveragerc, where the base's coverage settings go")


def test_a_symlink_the_branch_puts_at_coveragerc_is_replaced_with_the_bases_settings(git_repo):
    from rubric import coverage
    from test_rubric_coverage import NEW, OMIT, UNTESTED

    base = _real(git_repo, {})
    git_repo.write("ci.rc", OMIT)  # the branch's own omit, reached through a symlink at .coveragerc
    (git_repo.root / ".coveragerc").symlink_to("ci.rc")
    git_repo.write("src/new.py", NEW + UNTESTED)  # real coverage falls
    git_repo.commit("untested code, old code omitted through a symlink")
    record = coverage.overall_check(git_repo.root, base)
    assert record.status == "failed", (record.reason, record.items)
    assert record.items == [], record.items  # measured under the base's settings, not refused
