"""ir-6: checkpoints batched per wave, no skill-redo loop, existing-docs as an inventory, capped procedure samples."""

from __future__ import annotations

from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
INTAKE = ROOT / "plugin/commands/intake.md"
IREF = ROOT / "plugin/references/intake"
PROC = IREF / "procedures"
AGENTS = sorted((ROOT / "plugin/agents").glob("*.md"))
NO_CHECKPOINT = (
    "existing-docs",
    "document-file-tree",
    "document-glossary",
    "document-integrations",
    "document-analytics",
    "document-user-flow",
    "create-onboarding",
)
SKILL_LINE = "For a skill you did not load, say `<skill> not loaded: <reason>`; the command decides what follows."


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def sentences(text: str) -> list[str]:
    return [s for s in re.split(r"(?<=[.!?])\s+|\n\s*\n|\n- ", text) if s.strip()]


def test_seven_procedures_have_no_checkpoint() -> None:
    for name in NO_CHECKPOINT:
        text = read(PROC / f"{name}.md")
        assert "MANDATORY CHECKPOINT" not in text, name
        assert "until the user confirms" not in text, name
    assert "MANDATORY CHECKPOINT" in read(PROC / "document-data-model.md")
    for path in (INTAKE, IREF / "rules.md"):
        assert any("checkpoint" in x.lower() and "once per wave" in x for x in read(path).splitlines()), path.name


def test_no_skill_redo_loop() -> None:
    paths = [INTAKE, *sorted(IREF.rglob("*.md")), *AGENTS]
    redo = re.compile(r"\b(?:resume|resumes|resumed|rerun|reruns|rerunning)\b", re.I)
    for path in paths:
        for s in sentences(read(path)):
            assert not (redo.search(s) and re.search(r"\bskill\b", s, re.I)), f"{path.relative_to(ROOT)}: {s}"
    with_line = [a for a in AGENTS if SKILL_LINE in read(a)]
    assert len(with_line) == len(AGENTS) >= 8


def audit(run, repo: Path) -> dict:
    """The scorer's docs-with-audit verdict, computed by rubric.intake (ir-14 moved it there)."""
    missing, unaudited, noted = run.intake.docs_with_audit(repo)
    return {"pass": not missing and not unaudited, "detail": run.intake.audit_detail(missing, unaudited, noted)}


def test_existing_docs_is_inventory_only(tmp_path: Path) -> None:
    import eval_intake_run as run

    text = read(PROC / "existing-docs.md")
    assert "## Inventory" in text and "topic map" in text
    assert "Check the claims" not in text and "Accuracy audit" not in text
    line = next(x for x in read(IREF / "checklist.md").splitlines() if "`intake:existing-docs`" in x)
    assert "inventory and topic map" in line and "checked against the code" not in line

    for cmd, rel in run.DOCS.items():
        doc = tmp_path / rel
        doc.parent.mkdir(parents=True, exist_ok=True)
        body = "## Inventory\n" if cmd == "existing-docs" else "## Accuracy audit\nChecked.\n"
        doc.write_text(f"# {cmd}\n\n{body}", encoding="utf-8")
    assert audit(run, tmp_path)["pass"] is True, audit(run, tmp_path)

    (tmp_path / run.DOCS["document-glossary"]).write_text("# Glossary\n", encoding="utf-8")
    result = audit(run, tmp_path)
    assert result["pass"] is False and run.DOCS["document-glossary"] in result["detail"], result


def test_procedure_trims() -> None:
    features = read(PROC / "testing-features.md").split("### Phase 4")[1].split("\n### ")[0]
    assert "sample" in features and "at least five" in features
    assert "Confirm each test would fail" not in features

    owasp = read(PROC / "testing-owasp.md").split("### Phase 4")[1].split("\n### ")[0]
    assert any(all(w in s for w in ("only", "lockfile", "config")) for s in sentences(owasp)), owasp

    intake = read(INTAKE)
    batch = next(x for x in intake.splitlines() if "Parallel batch:" in x)
    assert "testing-user-flows" in batch
    serial = [s for s in sentences(intake) if re.search(r"\bstays? serial", s)]
    assert serial and not any("testing-user-flows" in s for s in serial), serial
    assert "Parallel testing writers" in read(PROC / "testing-user-flows.md")
