"""ir-7: `rubric intake-check <name>`, the phase check runner of an intake run, on real git and the built archive."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys

from tests.conftest import RUBRIC_PYZ, GitRepo, rubric_cli

NAMES = ("docs", "harness", "tests-and-findings", "tech-debt", "final")
RESTRICTED = "docs/intake-findings-restricted.md"
# every doc but the index is excused, so the docs check passes on a clean run
ABSENT = (
    "existing-docs",
    "document-codebase",
    "document-file-tree",
    "document-data-model",
    "document-integrations",
    "document-user-model",
    "document-features",
    "document-glossary",
    "document-security",
    "document-authorization",
    "document-user-flow",
    "document-config",
    "document-analytics",
)
NOT_PRESENT = "".join(f"- [x] `intake:{c}`\n  2026-12-11: not present.\n" for c in ABSENT)
INDEX = """---
command: intake:create-onboarding
verified: {base}
sources: []
related: []
---

# Docs

- [Findings](intake-findings.md)
- [Tech debt](quality/tech-debt.md)

## Accuracy audit

Every link checked.
"""
CHECKLIST = (
    """# Intake Checklist

Started 2026-12-11 on branch intake/2026-12-11 at BASE.

## Phase 1: Document

"""
    + NOT_PRESENT
    + """- [x] `intake:document-api`
  2026-12-11: not present.
- [ ] Link the docs index from the project's `CLAUDE.md` so agents find the docs
- [ ] `check:docs`

## Phase 2: Harness

- [ ] `intake:testing-setup`
- [ ] `check:harness`
"""
)
LAUNCHER = """import sys
sys.path.insert(0, {pyz!r})
from rubric import intake, result, __main__


def always_fails(ctx, check):
    return check.result(result.FAILED, "seeded failure", items=["intake:document-api"])


intake.CHECKS["docs"].append(result.Check("seeded", True, always_fails))
sys.exit(__main__.main(sys.argv[1:]))
"""


def package(deps: dict[str, str], dev: dict[str, str]) -> str:
    return json.dumps(
        {"name": "demo", "scripts": {"test:all": "python3 -m unittest"}, "dependencies": deps, "devDependencies": dev},
        indent=2,
    )


def intake_repo(tmp: Path) -> GitRepo:
    """An npm-style project on an intake branch: its goal-prompt commit is the start SHA; the restricted file is ignored."""
    repo = GitRepo(tmp / "work")
    repo.write("package.json", package({"left-pad": "1.3.0"}, {}))
    repo.write(".gitignore", "__pycache__/\n")
    repo.write(
        "test_ok.py", "import unittest\n\n\nclass Ok(unittest.TestCase):\n    def test_ok(self):\n        pass\n"
    )
    repo.commit("app")
    repo.git("checkout", "-q", "-b", "intake/2026-12-11")
    base = repo.git("rev-parse", "--short", "HEAD")
    repo.write("docs/intake-checklist.md", CHECKLIST.replace("BASE", base))
    repo.write("docs/intake-goal-prompt.md", "Run intake.\n")
    repo.write(
        "docs/intake-findings.md",
        f"# Intake Findings\n\nIssues found on 2026-12-11, at intake/demo {base}.\n\n## Findings\n\n"
        "### F-001 old pin\n- **Status:** open\n- **What:** a token never expires. Reproduction: restricted file.\n- **Tests:** none: a version pin; evidence: `git show HEAD`\n",
    )
    repo.write("docs/README.md", INDEX.format(base=base))
    measured = repo.git("rev-parse", "HEAD")
    repo.write(
        "docs/quality/tech-debt.md",
        f"# Tech debt\n\nmeasured: {measured}\n\n| Tool | Version | Count | What it counts |\n"
        "|------|---------|-------|----------------|\n| lizard | 1.26.1 | 0 | over CCN 15 |\n| jscpd | 5.4.3 | 0 | clones |\n",
    )
    repo.commit("docs(intake): checklist and goal prompt")
    (repo.root / ".git/info/exclude").write_text(RESTRICTED + "\n", encoding="utf-8")
    repo.write(RESTRICTED, "### F-001 detail\n")
    return repo


def seeded(repo: GitRepo, name: str = "docs") -> subprocess.CompletedProcess[str]:
    launcher = repo.root.parent / "launcher.py"
    launcher.write_text(LAUNCHER.format(pyz=str(RUBRIC_PYZ)), encoding="utf-8")
    return subprocess.run(
        [sys.executable, str(launcher), "intake-check", name], cwd=repo.root, capture_output=True, text=True
    )


def test_a_failed_check_sends_the_item_back(tmp_path: Path) -> None:
    repo = intake_repo(tmp_path)
    out = seeded(repo)
    assert out.returncode == 1, out
    short = repo.git("rev-parse", "--short", "HEAD")
    assert f"check docs: failed at {short}" in out.stdout, out.stdout
    assert "back to: intake:document-api" in out.stdout
    assert "blocked:" not in out.stdout


def test_a_second_fail_blocks_the_implicated_item(tmp_path: Path) -> None:
    repo = intake_repo(tmp_path)
    committed = (repo.root / "docs/intake-checklist.md").read_text(encoding="utf-8")
    text = committed.replace("- [ ] `check:harness`", "- [ ] `check:harness`\n  Check: harness failed at 1234567")
    repo.write("docs/intake-checklist.md", text)
    out = seeded(repo)
    assert out.returncode == 1 and "back to: intake:document-api" in out.stdout, out.stdout  # another check's note

    text = committed.replace("- [ ] `check:docs`", "- [ ] `check:docs`\n  Check: docs failed at 1234567")
    repo.write("docs/intake-checklist.md", text)
    out = seeded(repo)
    assert out.returncode == 1, out
    assert "blocked: intake:document-api" in out.stdout, out.stdout
    assert "back to:" not in out.stdout


def test_hard_stops_exit_four(tmp_path: Path) -> None:
    repo = intake_repo(tmp_path)
    for name in NAMES:
        out = rubric_cli("intake-check", name, cwd=repo.root)
        assert out.returncode == 0, (name, out.stdout, out.stderr)

    repo.write("package.json", package({"left-pad": "1.3.0"}, {"vitest": "1.0.0"}))
    repo.commit("test(intake): dev dependency")
    assert rubric_cli("intake-check", "harness", cwd=repo.root).returncode == 0

    repo.write(
        "test_red.py",
        "import unittest\n\n\nclass Red(unittest.TestCase):\n    def test_red(self):\n        self.fail()\n",
    )
    repo.commit("test(intake): red")
    out = rubric_cli("intake-check", "harness", cwd=repo.root)
    assert out.returncode == 4 and "hard stop:" in out.stdout, out
    repo.git("rm", "-q", "test_red.py")
    repo.commit("test(intake): green again")

    def all_stop(why: str) -> None:
        for name in NAMES:
            out = rubric_cli("intake-check", name, cwd=repo.root)
            assert out.returncode == 4, (why, name, out.stdout, out.stderr)
            assert "hard stop:" in out.stdout and "F-001 detail" not in out.stdout + out.stderr, (why, name)

    (repo.root / ".git/info/exclude").write_text("", encoding="utf-8")
    all_stop("not ignored")
    repo.git("add", RESTRICTED)
    repo.git("commit", "-q", "-m", "oops")
    all_stop("tracked")
    repo.git("rm", "-q", "--cached", RESTRICTED)
    repo.git("commit", "-q", "-m", "untrack")
    (repo.root / ".git/info/exclude").write_text(RESTRICTED + "\n", encoding="utf-8")
    all_stop("in history")

    repo = intake_repo(tmp_path / "dep")
    repo.write("package.json", package({"left-pad": "1.3.1"}, {}))
    repo.commit("test(intake): bump")
    all_stop("runtime dependency")


def test_a_dirty_tree_is_refused(tmp_path: Path) -> None:
    repo = intake_repo(tmp_path)
    committed = (repo.root / "docs/intake-checklist.md").read_text(encoding="utf-8")
    repo.write("docs/intake-checklist.md", committed + "  note\n")
    assert rubric_cli("intake-check", "docs", cwd=repo.root).returncode == 0
    repo.write("src/extra.py", "x = 1\n")
    out = rubric_cli("intake-check", "docs", cwd=repo.root)
    assert out.returncode == 2, (out.stdout, out.stderr)
