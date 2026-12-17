"""The duplication check skips Markdown: docs repeat text by design (owner ruling, rubric-review-flow rv-5).

Runs the pinned real jscpd 5.4.3 (scripts/install-rubric-tools.sh).
"""

from __future__ import annotations

PARAGRAPH = "".join(
    f"- Step {i}: run `rubric check --spec <name> --json` and save the output under review/check-{i}.json "
    "before the grader starts, so the grader reads the same records the owner sees.\n"
    for i in range(6)
)


def test_a_markdown_copy_is_not_a_new_clone(git_repo):
    from rubric import structure

    git_repo.write("docs/a.md", "# A\n\n" + PARAGRAPH)
    base = git_repo.commit("a doc")
    git_repo.write("docs/b.md", "# B\n\n" + PARAGRAPH)
    git_repo.commit("a copy of the doc")
    record = structure.duplication_check(git_repo.root, base)
    assert record.status == "passed", record.items
