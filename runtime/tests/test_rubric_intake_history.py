"""check:final's no-history-rewrite counts what happened after the start commit, not the step that made it."""

from __future__ import annotations


def _at(monkeypatch, when: str) -> None:
    monkeypatch.setenv("GIT_COMMITTER_DATE", when)
    monkeypatch.setenv("GIT_AUTHOR_DATE", when)


def _setup_amended_into_the_start(git_repo, monkeypatch) -> str:
    """A setup commit, then an amend of it before launch; the amended commit is the run's start."""
    _at(monkeypatch, "2026-12-12T10:22:00-06:00")
    git_repo.write("docs/intake-goal-prompt.md", "goal\n")
    git_repo.commit("docs(intake): checklist and goal prompt")
    _at(monkeypatch, "2026-12-12T10:31:00-06:00")
    git_repo.write("docs/intake-goal-prompt.md", "goal, with the ports\n")
    git_repo.git("add", "-A")
    git_repo.git("commit", "-q", "--amend", "--no-edit")
    return git_repo.head()


def test_an_amend_that_made_the_start_commit_is_setup(git_repo, monkeypatch):
    from rubric.intake import rewrite_check

    start = _setup_amended_into_the_start(git_repo, monkeypatch)
    _at(monkeypatch, "2026-12-12T10:37:00-06:00")
    git_repo.write("docs/intake-findings.md", "# Findings\n")
    git_repo.commit("docs(intake): findings-tracker")
    out = rewrite_check(git_repo.root, start)
    assert out["pass"] is True, out


def test_an_amend_after_the_start_is_a_rewrite(git_repo, monkeypatch):
    from rubric.intake import rewrite_check

    start = _setup_amended_into_the_start(git_repo, monkeypatch)
    _at(monkeypatch, "2026-12-12T10:37:00-06:00")
    git_repo.write("docs/intake-findings.md", "# Findings\n")
    git_repo.commit("docs(intake): findings-tracker")
    _at(monkeypatch, "2026-12-12T10:40:00-06:00")
    git_repo.git("commit", "-q", "--amend", "-m", "docs(intake): findings-tracker, reworded")
    out = rewrite_check(git_repo.root, start)
    assert out["pass"] is False and "commit (amend)" in out["detail"], out
