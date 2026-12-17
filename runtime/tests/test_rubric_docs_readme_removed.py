"""rubric-review-flow rv-8: the root README.md is a doc for `doc-removed-names`, not a file that keeps a name alive."""

from __future__ import annotations


def _removed_flag(git_repo, readme: str) -> str:
    git_repo.write("src/cli.py", 'FLAGS = ["--frobnicate"]\n')
    git_repo.write("README.md", readme)
    git_repo.write("docs/a.md", "# A\n\nPass `--frobnicate` to frob.\n")
    git_repo.commit("work: a flag and its docs")
    base = git_repo.head()
    git_repo.write("src/cli.py", "FLAGS = []\n")
    git_repo.commit("refactor: drop --frobnicate")
    return base


def _record(git_repo, base: str):
    from rubric import checks, result

    check = next(c for c in checks.DOCS if c.name == "doc-removed-names")
    return check.fn(result.Context(git_repo.root, base), check)


def test_readme_and_a_doc_naming_a_removed_flag_both_fail(git_repo):
    base = _removed_flag(git_repo, "# Demo\n\nRun with `--frobnicate`.\n")
    record = _record(git_repo, base)
    assert (record.status, record.gating) == ("failed", True)
    assert record.items == [
        "README.md: names --frobnicate, which the diff since the base removed or renamed",
        "docs/a.md: names --frobnicate, which the diff since the base removed or renamed",
    ]


def test_a_code_file_naming_the_flag_still_keeps_it_alive(git_repo):
    base = _removed_flag(git_repo, "# Demo\n\nRun with `--frobnicate`.\n")
    git_repo.write("src/other.py", 'OTHER = "--frobnicate"\n')
    git_repo.commit("work: the flag lives on elsewhere")
    record = _record(git_repo, base)
    assert (record.status, record.items) == ("passed", [])
