"""rrf-12: the `rubric check --docs` group runs the doc checks; the default group no longer runs docs-check."""

from __future__ import annotations

import json
from pathlib import Path
import shutil

ADDED = [
    "docs-check",
    "doc-links",
    "doc-lint",
    "doc-removed-names",
    "doc-user-names",
    "doc-links-external",
    "docs-duplication",
]


def _docs_check(name: str):
    """The docs-group check called `name`; the group missing reads as an empty one."""
    from rubric import checks

    found = [c for c in getattr(checks, "DOCS", []) if c.name == name]
    assert found, f"no {name} check in checks.DOCS"
    return found[0]


def _run(git_repo, name: str, base: str):
    from rubric import result

    check = _docs_check(name)
    return check.fn(result.Context(git_repo.root, base), check)


def _only_git_on_path(monkeypatch, tmp_path: Path) -> None:
    """A PATH holding git and nothing else, so a doc tool is found nowhere."""
    from rubric import result

    bin_dir = tmp_path / "only-git"
    bin_dir.mkdir()
    git = shutil.which("git")
    assert git is not None
    (bin_dir / "git").symlink_to(git)
    monkeypatch.setenv("PATH", str(bin_dir))
    monkeypatch.setattr(result, "_found", {})


def test_a_broken_internal_link_fails_lychee_offline(git_repo):
    base = git_repo.head()
    git_repo.write("docs/guide.md", "# Guide\n\nSee [the setup](setup-gone.md).\n")
    git_repo.commit("docs: guide")
    record = _run(git_repo, "doc-links", base)
    assert (record.status, record.gating) == ("failed", True)
    assert any(item.startswith("docs/guide.md: ") and "setup-gone.md" in item for item in record.items), record.items


def test_a_lint_error_fails_markdownlint(git_repo):
    base = git_repo.head()
    git_repo.write("docs/guide.md", "# Guide\n\n\n\nToo many blank lines above.\n")
    git_repo.commit("docs: guide")
    record = _run(git_repo, "doc-lint", base)
    assert (record.status, record.gating) == ("failed", True)
    assert any("docs/guide.md" in item and "MD012" in item for item in record.items), record.items


def _remove_helper(git_repo, doc: str) -> str:
    git_repo.write("src/app.py", "def add(a, b):\n    return a + b\n\n\ndef helper_two():\n    return 2\n")
    git_repo.write("docs/guide.md", doc)
    git_repo.commit("work: helper and guide")
    base = git_repo.head()
    git_repo.write("src/app.py", "def add(a, b):\n    return a + b\n")
    git_repo.commit("refactor: drop helper_two")
    return base


def test_a_doc_citing_a_removed_symbol_fails(git_repo):
    base = _remove_helper(git_repo, "# Guide\n\nThe helper is `src/app.py::helper_two`.\n")
    record = _run(git_repo, "doc-removed-names", base)
    assert (record.status, record.gating) == ("failed", True)
    assert record.items == ["docs/guide.md: names helper_two, which the diff since the base removed or renamed"]


def test_a_doc_naming_a_removed_symbol_bare_fails(git_repo):
    base = _remove_helper(git_repo, "# Guide\n\nCall helper_two to get two.\n")
    record = _run(git_repo, "doc-removed-names", base)
    assert record.status == "failed"
    assert record.items == ["docs/guide.md: names helper_two, which the diff since the base removed or renamed"]


def test_a_doc_naming_only_surviving_symbols_passes(git_repo):
    base = _remove_helper(git_repo, "# Guide\n\nThe sum is `src/app.py::add`.\n")
    record = _run(git_repo, "doc-removed-names", base)
    assert (record.status, record.items) == ("passed", [])


def test_a_missing_lychee_is_not_measured_with_its_install_hint(git_repo, monkeypatch, tmp_path):
    base = git_repo.head()
    git_repo.write("docs/guide.md", "# Guide\n\nText.\n")
    git_repo.commit("docs: guide")
    _only_git_on_path(monkeypatch, tmp_path)
    record = _run(git_repo, "doc-links", base)
    assert record.status == "not measured"
    assert "lychee is not installed (install: " in record.reason
    assert "0.24.2" in record.reason


def test_a_missing_markdownlint_is_not_measured_with_its_install_hint(git_repo, monkeypatch, tmp_path):
    base = git_repo.head()
    git_repo.write("docs/guide.md", "# Guide\n\nText.\n")
    git_repo.commit("docs: guide")
    _only_git_on_path(monkeypatch, tmp_path)
    record = _run(git_repo, "doc-lint", base)
    assert record.status == "not measured"
    assert "markdownlint-cli2 is not installed (install: " in record.reason
    assert "0.24.2" in record.reason


def test_the_default_group_has_no_docs_check():
    from rubric import checks, result

    assert [c.name for c in getattr(checks, "DOCS", [])][: len(ADDED)] == ADDED
    assert "docs-check" not in [c.name for c in result.CHECKS]


def test_check_docs_runs_only_the_docs_group(git_repo, capsys):
    from rubric import checks
    from rubric.__main__ import main

    base = git_repo.head()
    git_repo.write("docs/guide.md", "# Guide\n\nText.\n")
    git_repo.commit("docs: guide")
    try:
        main(["check", "--docs", "--json", "--base", base])
    except SystemExit as exc:  # argparse refuses an unknown flag
        assert exc.code == 0, "rubric check has no --docs flag"
    records = json.loads(capsys.readouterr().out)["records"]
    assert [r["check"] for r in records] == [c.name for c in checks.DOCS]


def _user_names(git_repo, options):
    from rubric import checks, result

    check = next(c for c in checks.DOCS if c.name == "doc-user-names")
    return check.fn(result.Context(git_repo.root, git_repo.head(), options), check)


def test_user_names_with_no_spec_is_not_measured(git_repo):
    record = _user_names(git_repo, {})
    assert record.status == "not measured"
    assert "no spec" in record.reason


def test_user_names_with_no_names_table_is_not_applicable(git_repo):
    git_repo.write("docs/specs/todo/demo/overview.md", "# Demo\n\n## 1. Purpose\n\nNo names table here.\n")
    git_repo.commit("docs: overview without a names table")
    record = _user_names(git_repo, {"spec": "demo"})
    assert record.status == "not applicable"
    assert "no user-facing names table" in record.reason


def test_a_user_facing_name_no_doc_mentions_fails(git_repo):
    from rubric import checks, result

    git_repo.write(
        "docs/specs/todo/demo/overview.md",
        "# Demo\n\n## 4. Acceptance and flows\n\n| Name | Where the user meets it |\n|------|------|\n"
        "| `--dry-run` | rubric check |\n| `goal.allow` | the config |\n",
    )
    git_repo.write("docs/guide.md", "# Guide\n\nSet `goal.allow` in the config.\n")
    git_repo.commit("docs: overview and guide")
    found = [c for c in getattr(checks, "DOCS", []) if c.name == "doc-user-names"]
    assert found, "no doc-user-names check in checks.DOCS"
    record = found[0].fn(result.Context(git_repo.root, git_repo.head(), {"spec": "demo"}), found[0])
    assert (record.status, record.gating) == ("failed", True)
    assert record.items == ["--dry-run: no doc mentions it"]


def test_a_commented_names_table_is_skipped(git_repo):
    git_repo.write(
        "docs/specs/todo/demo/overview.md",
        "# Demo\n\n## 4. Acceptance and flows\n\n<!-- An example:\n\n"
        "| Name | Where the user meets it |\n|------|------|\n| `--example-flag` | rubric check |\n-->\n\n"
        "| Name | Where the user meets it |\n|------|------|\n| `goal.allow` | the config |\n",
    )
    git_repo.write("docs/guide.md", "# Guide\n\nSet `goal.allow` in the config.\n")
    git_repo.commit("docs: overview with a commented example and guide")
    record = _user_names(git_repo, {"spec": "demo"})
    assert (record.status, record.items) == ("passed", [])


def test_probe_finds_a_tool_whose_help_exits_nonzero(tmp_path: Path):
    from rubric import result

    tool = tmp_path / "markdownlint-cli2"
    tool.write_text('#!/bin/sh\necho "markdownlint-cli2 v0.24.2 (markdownlint v0.40.0)"\necho "Syntax: ..."\nexit 2\n')
    tool.chmod(0o755)
    assert result._probe([str(tool)])
