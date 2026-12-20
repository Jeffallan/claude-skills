"""#616: a given --base must be on the default comparison point (the recorded spec base, else the default branch),
so a caller cannot pick a branch commit whose suppressions and exclusions then apply."""

from __future__ import annotations


def _spec_branch(git_repo, name: str = "spec/x") -> None:
    """A spec branch cut from main with two commits of its own."""
    git_repo.git("checkout", "-q", "-b", name)
    for n in (1, 2):
        git_repo.write(f"{name.replace('/', '-')}-{n}.txt", f"{n}\n")
        git_repo.commit(f"on {name} {n}")


def test_a_base_on_the_branch_is_refused(git_repo, capsys):
    from rubric.__main__ import main

    _spec_branch(git_repo)
    assert main(["check", "--base", "HEAD~1"]) == 2
    err = capsys.readouterr().err
    assert "--base HEAD~1" in err
    assert "must be on the default branch or the recorded spec base" in err
    assert main(["metrics", "x", "--base", "HEAD~1"]) == 2
    assert "must be on the default branch or the recorded spec base" in capsys.readouterr().err


def test_the_merge_base_is_accepted(git_repo):
    from rubric.cli import _base

    _spec_branch(git_repo)
    merge_base = git_repo.git("merge-base", "HEAD", "main")
    assert _base(git_repo.root, merge_base) == merge_base


def test_a_base_on_the_recorded_spec_base_is_accepted(git_repo):
    from rubric.cli import _base

    _spec_branch(git_repo, "spec/pred")
    _spec_branch(git_repo, "spec/y")
    git_repo.git("config", "branch.spec/y.specBase", "spec/pred")
    pred_commit = git_repo.git("rev-parse", "spec/pred~1")
    assert _base(git_repo.root, pred_commit) == pred_commit
