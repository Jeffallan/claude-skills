"""ir-2: Phase 1 runs in five waves, every writer reports its tracker edits, and no one-writer-at-a-time rule remains."""

from __future__ import annotations

from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
INTAKE = ROOT / "plugin/commands/intake.md"
IREF = ROOT / "plugin/references/intake"
WRITERS = [ROOT / f"plugin/agents/{a}.md" for a in ("doc-writer", "test-writer", "security-prober", "architect")]
SESSION_FILES = [INTAKE, IREF / "rules.md", IREF / "findings.md", IREF / "goal-prompt.md", *WRITERS]
WAVES = {
    "W0": {"existing-docs"},
    "W1": {
        "document-codebase",
        "document-file-tree",
        "document-data-model",
        "document-integrations",
        "document-api",
        "document-glossary",
        "document-security",
        "document-user-flow",
        "document-config",
        "document-analytics",
    },
    "W2": {"document-user-model", "document-features"},
    "W3": {"document-authorization"},
    "W4": {"create-onboarding"},
}
PROCEDURE = re.compile(r"\b(?:existing-docs|document-[a-z-]+[a-z]|create-onboarding)\b")


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def test_intake_names_the_five_waves_and_their_members() -> None:
    found: dict[str, set[str]] = {}
    for line in read(INTAKE).splitlines():
        m = re.match(r"^\s*(?:- |\| )\**`?(W\d)\b", line)
        if m:
            assert m.group(1) not in found, f"{m.group(1)} is named twice: {line}"
            found[m.group(1)] = set(PROCEDURE.findall(line))
    assert found == WAVES
    assert "width cap of 5" in read(INTAKE)


def test_every_writer_reports_tracker_edits() -> None:
    rules = read(IREF / "rules.md")
    section = rules.split("## The item report")[1].split("\n## ")[0]
    template = section.split("```")[1]
    lines = [x.strip() for x in template.splitlines()]
    assert "Checks:" in lines and "Tracker edits:" in lines
    assert lines.index("Tracker edits:") > lines.index("Checks:")
    assert "Tracker edits: none" in section
    assert "Restricted:" in section
    assert "In the parallel testing batch, a `Tracker edits:` section follows" not in rules


def test_rubric_intake_file_numbers_findings_not_provisional_ids() -> None:
    text = read(INTAKE)
    assert "F-P<slot>-<n>" not in text
    assert "FP<slot>_<n>" not in text
    assert "rubric intake-file" in text
    assert "ids.json" in text
    old = re.compile(r"F-?9[0-9]{2}\b|F-\?9\[0-9\]\{2\}")
    for path in SESSION_FILES:
        assert not old.search(read(path)), f"{path.relative_to(ROOT)} still names the old provisional range"


def test_no_one_writer_at_a_time_rule() -> None:
    near = re.compile(r"(?:writer|agent).{0,40}one at a time|one at a time.{0,40}(?:writer|agent)", re.I | re.S)
    for path in SESSION_FILES:
        text = read(path)
        low = text.lower()
        rel = path.relative_to(ROOT)
        assert "one writing agent runs at a time" not in low, rel
        assert "never runs at the same time" not in low, rel
        assert not near.search(text), f"{rel}: {near.search(text).group(0)!r}"
