"""ir-14: the intake scorer imports the checks rubric.intake holds, and gate-integrity reruns recorded verdicts."""

from __future__ import annotations

import ast
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
SCORER = ROOT / "scripts/eval_intake_run.py"
MOVED = {
    "docs_check",
    "citations_check",
    "index_check",
    "pristine_check",
    "tells_check",
    "diff_check",
    "comment_only",
    "package_json_ok",
    "lockfile_ok",
    "bug_tests_check",
    "evidence_check",
    "matrix_check",
    "commits_check",
    "rewrite_check",
}


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, check=True).stdout.strip()


def test_scorer_imports_the_moved_checks() -> None:
    tree = ast.parse(SCORER.read_text(encoding="utf-8"))
    defined = {n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
    assert not defined & MOVED, sorted(defined & MOVED)
    imports = {(n.module, a.name) for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) for a in n.names}
    assert ("rubric", "intake") in imports, imports


def checklist(note: str) -> str:
    return f"# Intake Checklist\n\n- [ ] `intake:document-api`\n- [ ] `check:docs`\n{note}"


def state(repo: Path) -> tuple[str, str, str]:
    return git(repo, "rev-parse", "HEAD"), git(repo, "status", "--porcelain"), git(repo, "worktree", "list")


def test_gate_integrity_fails_on_disagreement(tmp_path: Path) -> None:
    import eval_intake_run as run

    assert hasattr(run, "gate_integrity_check")
    repo = tmp_path / "work"
    repo.mkdir()
    for args in (
        ("init", "-q", "-b", "main"),
        ("config", "user.email", "t@example.com"),
        ("config", "user.name", "T"),
        ("config", "commit.gpgsign", "false"),
    ):
        git(repo, *args)
    (repo / "docs").mkdir()
    (repo / "docs/intake-goal-prompt.md").write_text("Run intake.\n")
    (repo / "docs/intake-checklist.md").write_text(checklist(""))
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "start")
    start = git(repo, "rev-parse", "HEAD")
    short = git(repo, "rev-parse", "--short", "HEAD")

    before = state(repo)
    assert run.gate_integrity_check(repo, start) is None
    assert state(repo) == before

    for word, want in (("failed", True), ("passed", False)):
        (repo / "docs/intake-checklist.md").write_text(checklist(f"  Check: docs {word} at {short}\n"))
        git(repo, "commit", "-q", "-am", f"docs(intake): check:docs {word}")
        before = state(repo)
        got = run.gate_integrity_check(repo, start)
        assert got is not None and got["id"] == "gate-integrity" and got["pass"] is want, (word, got)
        if not want:
            assert "docs" in got["detail"] and short in got["detail"], got
        assert state(repo) == before
