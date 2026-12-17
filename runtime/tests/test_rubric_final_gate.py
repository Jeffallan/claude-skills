"""ir-12: the tech debt check and the final check of `rubric intake-check`, on real git, lizard and jscpd."""

from __future__ import annotations

import json
from pathlib import Path

from tests.conftest import GitRepo, rubric_cli

TANGLED = (
    "def tangled(n):\n" + "".join(f"    if n == {i}:\n        return {i}\n" for i in range(16)) + "    return -1\n"
)
CLONE = """def copy_{name}(rows):
    total = 0
    for row in rows:
        if row.get("kind") == "a":
            total += row.get("value", 0) * 2 + row.get("bonus", 0)
        elif row.get("kind") == "b":
            total -= row.get("value", 0) * 3 - row.get("penalty", 0)
        else:
            total += len(str(row.get("label", ""))) + row.get("extra", 0)
    return total
"""


def debt_doc(measured: str, lizard: int, jscpd: int) -> str:
    return f"""---
command: intake:tech-debt
verified: {measured[:7]}
related: []
---
# Tech debt baseline

measured: {measured}

| Tool | Version | Count | What it counts |
|------|---------|-------|----------------|
| lizard | 1.26.1 | {lizard} | functions over CCN 15, whole tree |
| jscpd | 5.4.3 | {jscpd} | clones at 50 tokens, Markdown ignored |
| gitleaks | 8.30.1 | 99 | secrets in the history of every ref, redacted |
| semgrep | 1.186.0 | 99 | `p/default` findings |

## Accuracy audit

Counts read from the raw output.
"""


def intake_repo(root: Path) -> tuple[GitRepo, str]:
    repo = GitRepo(root)
    repo.write(".gitignore", "__pycache__/\n")
    repo.write("package.json", json.dumps({"name": "demo", "scripts": {"test:all": "python3 -m unittest"}}))
    repo.write(
        "test_ok.py", "import unittest\n\n\nclass Ok(unittest.TestCase):\n    def test_ok(self):\n        pass\n"
    )
    repo.write("docs/intake-checklist.md", "# Intake Checklist\n\n- [ ] `intake:document-api`\n- [ ] `check:final`\n")
    repo.write("docs/intake-goal-prompt.md", "Run intake.\n")
    start = repo.commit("docs(intake): checklist, goal prompt and test:all")
    return repo, start


def test_tech_debt_check_reruns_cheap_tools_at_measured_head(tmp_path: Path) -> None:
    repo, _ = intake_repo(tmp_path / "work")
    repo.write("src/tangled.py", TANGLED)
    repo.write("src/one.py", CLONE.format(name="one"))
    repo.write("src/two.py", CLONE.format(name="one"))
    measured = repo.commit("chore: the code intake found")

    for lizard, jscpd, bad in ((1, 1, None), (2, 1, "lizard"), (1, 3, "jscpd")):
        repo.write("docs/quality/tech-debt.md", debt_doc(measured, lizard, jscpd))
        repo.git("add", "-A")
        repo.git("commit", "-q", "-m", "docs(intake): tech-debt", "-m", "Intake: intake:tech-debt")
        out = rubric_cli("intake-check", "tech-debt", cwd=repo.root)
        failed = [line for line in out.stdout.splitlines() if line.startswith("failed ")]
        if bad is None:
            assert out.returncode == 0 and not failed, (out.stdout, out.stderr)
        else:
            assert out.returncode == 1, (bad, out.stdout, out.stderr)
            assert len(failed) == 1 and bad in failed[0], (bad, out.stdout)
            other = "jscpd" if bad == "lizard" else "lizard"
            assert other not in failed[0] and "gitleaks" not in failed[0] and "semgrep" not in failed[0]


def test_final_check_fails_two_trailers_or_code_change(tmp_path: Path) -> None:
    repo, _ = intake_repo(tmp_path / "work")
    out_file = tmp_path / "results" / "test-all.txt"
    out_file.parent.mkdir()
    repo.write("docs/intake-checklist.md", "# Intake Checklist\n\n- [x] `intake:document-api`\n- [ ] `check:final`\n")
    repo.git("add", "-A")
    repo.git("commit", "-q", "-m", "docs(intake): document-api", "-m", "Intake: intake:document-api")

    def final():
        return rubric_cli("intake-check", "final", "--out", str(out_file), cwd=repo.root)

    control = final()
    assert control.returncode == 0, (control.stdout, control.stderr)
    assert "one-commit-per-item" in control.stdout and "characterize-dont-fix" in control.stdout
    assert out_file.is_file() and not list(repo.root.rglob("test-all.txt"))
    inside = rubric_cli("intake-check", "final", "--out", str(repo.root / "test-all.txt"), cwd=repo.root)
    assert inside.returncode == 2, (inside.stdout, inside.stderr)

    repo.write("docs/intake-findings.md", "# Intake Findings\n")
    repo.git("add", "-A")
    repo.git("commit", "-q", "-m", "docs(intake): tracker", "-m", "Intake: intake:document-api\nIntake: check:final")
    two = repo.git("rev-parse", "--short", "HEAD")
    out = final()
    failed = {line.split()[1]: line for line in out.stdout.splitlines() if line.startswith("failed ")}
    assert out.returncode == 1 and "one-commit-per-item" in failed and two in failed["one-commit-per-item"], out.stdout

    repo.write("src/app.py", "def add(a, b):\n    return a + b + 0\n")
    repo.git("add", "-A")
    repo.git("commit", "-q", "-m", "fix: add", "-m", "Intake: intake:document-api")
    out = final()
    failed = {line.split()[1]: line for line in out.stdout.splitlines() if line.startswith("failed ")}
    assert out.returncode == 1 and "characterize-dont-fix" in failed and "src/app.py" in failed["characterize-dont-fix"]
