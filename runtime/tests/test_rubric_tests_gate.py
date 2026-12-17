"""ir-10: `rubric intake-check tests-and-findings`, on real git and the built archive, with a pytest suite."""

from __future__ import annotations

from pathlib import Path
import sys

from tests.conftest import GitRepo, rubric_cli

RESTRICTED = "docs/intake-findings-restricted.md"
SUITE = ("--", sys.executable, "-m", "pytest", "tests", "-q", "-p", "no:cacheprovider")
POINTER = "Reproduction: restricted file."


def tracker(base: str, what2: str = f"Any member reads another account's invoice. {POINTER}") -> str:
    return f"""# Intake Findings

Issues found while running intake on 2026-12-11, at intake/demo {base}.

## Summary

| ID | Finding | Severity | Area | Status | Surfaced by |
|----|---------|----------|------|--------|-------------|
| F-001 | add rounds | Low | correctness | open | intake:testing-features |
| F-002 | invoices leak | High | authorization | open | intake:testing-authorization |

## Findings

### F-001 add rounds
- **Severity:** Low (correctness)
- **Status:** open
- **Location:** `src/app.py::add`
- **What:** add returns an int for floats.
- **Tests:** `tests/test_findings.py::test_F001_add_current`, `tests/test_findings.py::test_F001_add_intended`

### F-002 invoices leak
- **Severity:** High (authorization)
- **Status:** open
- **Location:** `src/app.py::add`
- **What:** {what2}
- **Tests:** `tests/test_findings.py::test_F002_invoice_current`, `tests/test_findings.py::test_F002_invoice_intended`

## Test coverage

| ID | Characterization test | Intended-behavior test |
|----|-----------------------|------------------------|
"""


TWINS = """import pytest

from src.app import add


def test_F001_add_current():
    assert add(1, 2) == 3


@pytest.mark.xfail(strict=True, reason="F-001")
def test_F001_add_intended():
    assert add(1, 2) == 4


def test_F002_invoice_current():
    assert add(0, 0) == 0


@pytest.mark.xfail(strict=True, reason="F-002")
def test_F002_invoice_intended():
    assert add(0, 0) == 1
"""
API = """# API

## Operations

| Id | Method | Path |
|----|--------|------|
| OP-001 | GET | /invoices |
"""


def authz(cell: str = "deny [t]") -> str:
    return f"""# Authorization

## Access matrix

| Op | anonymous | member |
|----|-----------|--------|
| OP-001 | {cell} | allow [t] |
"""


def findings_repo(root: Path) -> GitRepo:
    repo = GitRepo(root)
    repo.write(".gitignore", "__pycache__/\n")
    repo.commit("gitignore")
    base = repo.git("rev-parse", "--short", "HEAD")
    repo.write("docs/intake-checklist.md", f"# Intake Checklist\n\nStarted 2026-12-11 on intake/demo at {base}.\n")
    repo.write("docs/intake-goal-prompt.md", "Run intake.\n")
    repo.commit("docs(intake): checklist and goal prompt")
    (repo.root / ".git/info/exclude").write_text(RESTRICTED + "\n", encoding="utf-8")
    repo.write(RESTRICTED, "### F-002 invoices leak\n\nThe detail.\n")
    repo.write("docs/intake-findings.md", tracker(base))
    repo.write("docs/architecture/api-reference.md", API)
    repo.write("docs/security/authorization.md", authz())
    repo.write("tests/test_findings.py", TWINS)
    repo.commit("test(intake): findings and twins")
    return repo


def run(repo: GitRepo):
    return rubric_cli("intake-check", "tests-and-findings", *SUITE, cwd=repo.root)


def failed(out: str) -> dict[str, str]:
    return {line.split()[1]: line for line in out.splitlines() if line.startswith("failed ")}


def test_unnamed_skip_and_unexamined_cell_fail(tmp_path: Path) -> None:
    repo = findings_repo(tmp_path / "work")
    clean = run(repo)
    assert clean.returncode == 0, (clean.stdout, clean.stderr)

    repo.write(
        "tests/test_slow.py",
        'import pytest\n\n\n@pytest.mark.skip(reason="too slow on CI")\ndef test_slow():\n    assert True\n',
    )
    repo.commit("test(intake): slow")
    out = run(repo)
    bad = failed(out.stdout)
    assert out.returncode == 1 and "bug-tests-cite-findings" in bad, (out.stdout, out.stderr)
    assert "tests/test_slow.py:4" in bad["bug-tests-cite-findings"], out.stdout
    assert repo.git("status", "--porcelain") == ""
    repo.git("rm", "-q", "tests/test_slow.py")
    repo.commit("test(intake): drop slow")

    repo.write("docs/security/authorization.md", authz("[x]"))
    repo.commit("docs(intake): unexamined cell")
    out = run(repo)
    bad = failed(out.stdout)
    assert out.returncode == 1 and "access-matrix" in bad and "OP-001" in bad["access-matrix"], out.stdout
    assert repo.git("status", "--porcelain") == ""


def test_security_finding_must_point_to_restricted_file(tmp_path: Path) -> None:
    repo = findings_repo(tmp_path / "work")
    base = repo.git("rev-parse", "--short", "HEAD~2")
    for what in ("Any member reads another account's invoice.", f"{POINTER} Any member reads another invoice."):
        repo.write("docs/intake-findings.md", tracker(base, what))
        repo.commit("docs(intake): what")
        out = run(repo)
        bad = failed(out.stdout)
        assert out.returncode == 1 and "security-what" in bad, (out.stdout, out.stderr)
        assert "F-002" in bad["security-what"] and "F-001" not in bad["security-what"], out.stdout
