"""doc-lint without a project markdownlint config uses rubric's default, which allows what the intake templates write."""

from __future__ import annotations

# The intake templates' style: one line per paragraph, a heading straight above its text or list, a table straight
# after a line, compact table pipes.
TEMPLATE_STYLE = (
    "# Guide\n\n"
    "## OP-001 List accounts\n"
    "REST: `GET /api/v1/users/` "
    + ("with a long description that runs well past eighty characters " * 3).rstrip()
    + "\n\n"
    "## F-001 A finding\n"
    "- **Severity:** Low (docs)\n"
    "- **Status:** open\n\n"
    "Rows follow.\n"
    "|a|b|\n|-|-|\n|1|2|\n"
)


def _lint(git_repo, base: str):
    from rubric import checks, result

    check = next(c for c in checks.DOCS if c.name == "doc-lint")
    return check.fn(result.Context(git_repo.root, base), check)


def test_without_a_project_config_the_template_style_passes(git_repo):
    base = git_repo.head()
    git_repo.write("docs/guide.md", TEMPLATE_STYLE)
    git_repo.commit("docs: guide in the template style")
    record = _lint(git_repo, base)
    assert record.status == "passed", record.items


def test_without_a_project_config_a_real_slip_still_fails(git_repo):
    base = git_repo.head()
    git_repo.write("docs/guide.md", TEMPLATE_STYLE + "\n```\nplain fence, no language\n```\n")
    git_repo.commit("docs: a fence with no language")
    record = _lint(git_repo, base)
    assert record.status == "failed"
    assert [i for i in record.items if "MD040" in i] and not [i for i in record.items if "MD013" in i], record.items


def test_a_project_config_wins_over_the_default(git_repo):
    git_repo.write(".markdownlint-cli2.jsonc", '{ "config": { "MD013": { "line_length": 40 } } }\n')
    git_repo.commit("lint config")
    base = git_repo.head()
    git_repo.write("docs/guide.md", "# Guide\n\n" + "word " * 20 + "\n")
    git_repo.commit("docs: a long line")
    record = _lint(git_repo, base)
    assert record.status == "failed"
    assert any("MD013" in i for i in record.items), record.items
