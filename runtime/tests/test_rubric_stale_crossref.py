"""stale-cross-references: an intake doc written in an early wave that still calls a later doc unwritten (2026-12-13)."""

from __future__ import annotations

from tests.conftest import GitRepo

SEC = "docs/security/security.md"
AUTH = "docs/security/authorization.md"


def test_a_doc_calling_an_existing_doc_unwritten_is_listed(git_repo: GitRepo) -> None:
    from rubric import intake

    git_repo.write(SEC, "# Security\n\nRole checks are covered in authorization.md (not yet written).\n")
    git_repo.write(AUTH, "# Authorization\n\nThe matrix.\n")
    assert intake.stale_crossref_problems(git_repo.root) == [f"{SEC}:3 calls authorization.md unwritten"]


def test_a_doc_that_really_is_missing_is_not_listed(git_repo: GitRepo) -> None:
    from rubric import intake

    git_repo.write(SEC, "# Security\n\nRole checks will be in authorization.md, not yet written.\n")
    assert intake.stale_crossref_problems(git_repo.root) == []


def test_the_record_is_flag_only() -> None:
    from rubric import intake

    rec = next(c for c in intake.CHECKS["docs"] if c.name == "stale-cross-references")
    assert rec.gating is False
