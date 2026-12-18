"""check:final fails a sentence the system description copies from another intake doc.

check:docs runs before `intake:create-system-description` writes the description, so its docs-pristine record never
sees it; the final check's description-repeats record does.
"""

from __future__ import annotations

from tests.conftest import GitRepo

SENTENCE = "The decision store keeps every owner ruling with the session that made it and the time it was made."


def _record(root, base: str):
    from rubric import intake, result

    found = [c for c in intake.CHECKS["final"] if c.name == "description-repeats"]
    assert [c.gating for c in found] == [True], "check:final has no gating description-repeats record"
    check = found[0]
    (record,) = result.run_all(result.Context(root, base), [check])
    return record


def _repo(tmp_path, description: str) -> tuple[GitRepo, str]:
    repo = GitRepo(tmp_path / "work")
    repo.write("docs/architecture/data-model.md", f"# Data model\n\n{SENTENCE}\n")
    base = repo.commit("docs(intake): data model")
    repo.write("docs/system-description.md", f"# System Description\n\n{description}\n")
    repo.commit("docs(intake): system description")
    return repo, base


def test_a_sentence_the_description_copies_from_another_doc_fails_and_sends_it_back(tmp_path):
    repo, base = _repo(tmp_path, f"Owner rulings are kept locally. {SENTENCE}")
    record = _record(repo.root, base)
    assert record.status == "failed", record.reason
    assert any("architecture/data-model.md" in i and "system-description.md" in i for i in record.items)
    assert "intake:create-system-description" in record.items


def test_a_description_in_its_own_words_passes(tmp_path):
    repo, base = _repo(tmp_path, "Owner rulings sit in a local store, each with its session and time.")
    assert _record(repo.root, base).status == "passed"
