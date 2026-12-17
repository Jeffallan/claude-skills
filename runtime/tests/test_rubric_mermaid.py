"""rrf-8: the docs group's mermaid check renders each changed doc's diagrams with mmdc."""

from __future__ import annotations

from pathlib import Path

from test_rubric_docs_group import _only_git_on_path

GOOD = "# Flow\n\n```mermaid\nflowchart LR\n  a[Start] --> b[End]\n```\n"
BROKEN = "# Flow\n\n```mermaid\nflowchart LR\n  a[Start --> b[End\n```\n"


def _mermaid():
    from rubric import checks

    found = [c for c in getattr(checks, "DOCS", []) if c.name == "mermaid"]
    assert found, "no mermaid check in checks.DOCS"
    return found[0]


def _run(git_repo, base: str):
    from rubric import result

    check = _mermaid()
    return check.fn(result.Context(git_repo.root, base), check)


def _change(git_repo, text: str) -> str:
    base = git_repo.head()
    git_repo.write("docs/flow.md", text)
    git_repo.commit("docs: flow")
    return base


def test_a_valid_diagram_passes(git_repo):
    record = _run(git_repo, _change(git_repo, GOOD))
    assert (record.status, record.gating) == ("passed", True), record.reason


def test_a_diagram_with_a_syntax_error_fails_naming_the_doc(git_repo):
    record = _run(git_repo, _change(git_repo, BROKEN))
    assert (record.status, record.gating) == ("failed", True), record.reason
    assert record.items == ["docs/flow.md"]


def test_no_changed_doc_with_a_diagram_is_not_applicable(git_repo):
    record = _run(git_repo, _change(git_repo, "# Flow\n\nNo diagram here.\n"))
    assert record.status == "not applicable"


def test_a_missing_mmdc_is_not_measured_with_its_install_hint(git_repo, monkeypatch, tmp_path: Path):
    base = _change(git_repo, GOOD)
    _only_git_on_path(monkeypatch, tmp_path)
    record = _run(git_repo, base)
    assert record.status == "not measured"
    assert "mmdc is not installed (install: " in record.reason
    assert "12.2.0" in record.reason


def test_a_browser_that_will_not_start_is_not_measured(git_repo, monkeypatch, tmp_path):
    from rubric import checks, result

    base = git_repo.head()
    git_repo.write("docs/flow.md", "# Flow\n\n```mermaid\nflowchart LR\n  a[Start] --> b[End]\n```\n")
    git_repo.commit("docs: flow")
    monkeypatch.setenv("PUPPETEER_EXECUTABLE_PATH", str(tmp_path / "no-browser-here"))
    found = [c for c in getattr(checks, "DOCS", []) if c.name == "mermaid"]
    assert found, "no mermaid check in checks.DOCS"
    record = found[0].fn(result.Context(git_repo.root, base), found[0])
    assert record.status == "not measured", (record.status, record.reason)
    assert "docs/flow.md" in record.reason
