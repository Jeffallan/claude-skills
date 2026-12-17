"""ir-11: the intake:tech-debt procedure and testing-owasp's redacted gitleaks example."""

from __future__ import annotations

from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
IREF = ROOT / "plugin/references/intake"
PROC = IREF / "procedures/tech-debt.md"
PINS = ("lizard 1.26.1", "jscpd 5.4.3", "semgrep 1.186.0", "gitleaks 8.30.1")


def test_tech_debt_procedure_rules() -> None:
    assert PROC.is_file()
    text = PROC.read_text(encoding="utf-8")
    assert text.startswith("# intake:tech-debt")
    for pin in PINS:
        assert pin in text, pin
    for phrase in ("outside the repo", "committed HEAD", "counts only for security tools", "measured:"):
        assert phrase in text, phrase
    assert "sources:" not in text
    assert "gitleaks detect" not in text
    assert "MANDATORY CHECKPOINT" not in text
    assert "| Tool | Version | Count | What it counts |" in text
    for path in re.findall(r"--report-path[ =]\"?([^\s\"]+)", text):
        assert path.startswith(("$", "/")), path

    # the next intake item; ir-12's `check:tech-debt` sits between them
    items = [x for x in (IREF / "checklist.md").read_text(encoding="utf-8").splitlines() if "`intake:" in x]
    i = next(n for n, x in enumerate(items) if "`intake:tech-debt`" in x)
    assert "`intake:create-system-description`" in items[i + 1]

    rules = (IREF / "rules.md").read_text(encoding="utf-8")
    assert "├── quality/" in rules and "tech-debt.md" in rules and "# intake:tech-debt" in rules
    line = next(x for x in rules.splitlines() if "categories are" in x)
    assert "six categories" in line and "`docs/quality/`" in line


def test_gitleaks_example_redacts() -> None:
    owasp = (IREF / "procedures/testing-owasp.md").read_text(encoding="utf-8")
    assert "gitleaks detect" not in owasp
    start = owasp.index("**Secrets in git history**")
    bullet = owasp[start : owasp.index("\n- [", start)]
    assert "gitleaks git" in bullet and "--redact" in bullet
    paths = re.findall(r"--report-path[ =]\"?([^\s\"]+)", bullet)
    assert paths and all(p.startswith(("$", "/")) for p in paths), paths
