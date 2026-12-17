"""ir-8: `rubric intake-check docs`, the docs check of an intake run, in-process with real git and the pinned tools."""

from __future__ import annotations

import json
import os
from pathlib import Path
import shutil

from tests.conftest import GitRepo

ABSENT = (
    "existing-docs",
    "document-data-model",
    "document-integrations",
    "document-api",
    "document-user-model",
    "document-features",
    "document-glossary",
    "document-security",
    "document-authorization",
    "document-user-flow",
    "document-config",
    "document-analytics",
)
DIAGRAM = "```mermaid\nflowchart TD\n  a[app] --> b[tests]\n```"
BROKEN = "```mermaid\nflowchart TD\n  a[app] --> --> b[\n```"


def file_tree(sha: str, sources: str = "src/app.py", cite: str = "`src/app.py::add`", diagram: str = DIAGRAM) -> str:
    return f"""---
command: intake:document-file-tree
verified: {sha}
sources: [{sources}]
related: []
---

# File tree

The adder lives in {cite}.

{diagram}

## Accuracy audit

Checked against the code.
"""


def readme(sha: str) -> str:
    return f"""---
command: intake:create-onboarding
verified: {sha}
sources: []
related: []
---

# Docs

- [Findings](intake-findings.md)
- [File tree](architecture/file-tree.md)

## Accuracy audit

Every link checked.
"""


def intake_repo(root: Path) -> tuple[GitRepo, str]:
    repo = GitRepo(root)
    base = repo.git("rev-parse", "--short", "HEAD")
    notes = "".join(f"- [x] `intake:{c}`\n  2026-12-11: not present.\n" for c in ABSENT)
    repo.write(
        "docs/intake-checklist.md",
        f"# Intake Checklist\n\nStarted 2026-12-11 on branch intake/demo at {base}.\n\n{notes}- [ ] `check:docs`\n",
    )
    repo.write("docs/intake-goal-prompt.md", "Run intake.\n")
    repo.commit("docs(intake): checklist and goal prompt")
    repo.write("docs/intake-findings.md", f"# Intake Findings\n\nIssues found on 2026-12-11, at intake/demo {base}.\n")
    repo.write("docs/README.md", readme(base))
    repo.write("docs/architecture/file-tree.md", file_tree(base))
    repo.commit("docs(intake): file tree and index")
    return repo, base


def run_docs(capsys) -> tuple[int, str, set[str]]:
    from rubric.__main__ import main

    code = main(["intake-check", "docs"])
    out = capsys.readouterr().out
    failed = {line.split()[1] for line in out.splitlines() if line.startswith("failed ")}
    return code, out, failed


def test_docs_check_fails_each_seeded_defect(tmp_path: Path, monkeypatch, capsys) -> None:
    repo, base = intake_repo(tmp_path / "work")
    monkeypatch.chdir(repo.root)
    code, out, failed = run_docs(capsys)
    assert code == 0 and not failed, out

    for defect, name in (
        (file_tree(base, cite="`src/app.py:1`"), "symbol-citations"),
        (file_tree(base, sources="src/**"), "glob-breadth"),
        (file_tree(base, diagram=BROKEN), "mermaid"),
    ):
        repo.write("docs/architecture/file-tree.md", defect)
        repo.commit(f"docs(intake): seed {name}")
        code, out, failed = run_docs(capsys)
        assert code == 1 and failed == {name}, (name, out)
        assert repo.git("status", "--porcelain") == "", "the check wrote to the tree"
        repo.write("docs/architecture/file-tree.md", file_tree(base))
        repo.commit("docs(intake): clean again")


def test_coverage_is_shown_never_gating(tmp_path: Path, monkeypatch, capsys) -> None:
    repo, _ = intake_repo(tmp_path / "work")
    repo.write("src/extra.py", "def extra():\n    return 1\n")
    repo.write("src/more.py", "def more():\n    return 2\n")
    repo.commit("feat: more code")
    monkeypatch.chdir(repo.root)
    code, out, _ = run_docs(capsys)
    assert code == 0, out
    lines = out.splitlines()
    assert any("doc-coverage (shown)" in line for line in lines), out
    row = next(i for i, line in enumerate(lines) if "doc-coverage (shown)" in line)
    assert "%" in lines[row], out
    listed = []
    for line in lines[row + 1 :]:
        if not line.startswith("  - "):
            break
        listed.append(line[4:])
    assert "src/extra.py" in listed and "src/more.py" in listed, out


def test_missing_tool_is_not_measured(tmp_path: Path, monkeypatch, capsys) -> None:
    repo, _ = intake_repo(tmp_path / "work")
    only_git = tmp_path / "bin"
    only_git.mkdir()
    os.symlink(shutil.which("git"), only_git / "git")
    monkeypatch.setenv("PATH", str(only_git))
    monkeypatch.chdir(repo.root)
    code, out, _ = run_docs(capsys)
    assert code == 3, out
    assert "check docs: flagged" in out, out
    for name in ("doc-links", "doc-lint", "mermaid"):
        assert any(line.startswith("not measured") and f" {name} " in line for line in out.splitlines()), (name, out)


def test_an_uncited_symbol_is_shown_and_sends_nothing_back(tmp_path: Path, monkeypatch, capsys) -> None:
    repo, base = intake_repo(tmp_path / "work")
    observation = {
        "id": "architecture__file-tree-1",
        "doc": "docs/architecture/file-tree.md",
        "where": "src/app.py::main",
        "does": "starts the app",
        "reach": None,
        "evidence": [{"kind": "code", "ref": "src/app.py", "outcome": "a main function"}],
        "intent": [],
    }
    verdict = {"id": "architecture__file-tree-1", "verdict": "intended", "reason": "the entry point"}
    repo.write("docs/intake-observations/architecture__file-tree.json", json.dumps([observation]))
    repo.write("docs/intake-observations/architecture__file-tree.verdicts.json", json.dumps([verdict]))
    repo.commit("docs(intake): observations that miss `src/app.py::add`")
    monkeypatch.chdir(repo.root)
    code, out, failed = run_docs(capsys)
    assert code == 0 and failed == {"observation-citations"}, out
    assert any(line.startswith("failed") and "observation-citations (shown)" in line for line in out.splitlines()), out
    assert "back to:" not in out, out

    repo.write("docs/README.md", readme(base).replace("- [File tree](architecture/file-tree.md)\n", ""))
    repo.commit("docs(intake): the index misses the file tree")
    code, out, failed = run_docs(capsys)
    assert code == 1 and failed == {"observation-citations", "docs-index"}, out
    sent = [line for line in out.splitlines() if line.startswith("back to:")]
    assert sent == ["back to: intake:create-onboarding"], out


def test_a_failed_shown_record_implicates_nothing() -> None:
    from rubric import intake, result

    shown = result.Check("shown", False, lambda ctx, c: None).result(result.FAILED, items=["intake:document-api"])
    gating = result.Check("gating", True, lambda ctx, c: None).result(result.FAILED, items=["intake:document-config"])
    assert intake.implicated([shown, gating]) == ["intake:document-config"]
