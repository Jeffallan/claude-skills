"""ir-3: intake agents read a bounded amount of shared reference text, and W1 shares one fact pass."""

from __future__ import annotations

from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
INTAKE = ROOT / "plugin/commands/intake.md"
IREF = ROOT / "plugin/references/intake"
BUDGET = 55_296  # owner decision 12: the measured maximum, rounded up to the next 1,024 bytes (2026-12-12: raised for the severity clauses and gotcha verdicts, measured about 54,310)
W1 = (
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
)


def section(text: str, heading: str) -> str:
    return text.split(heading, 1)[1].split("\n## ", 1)[0].split("\n### ", 1)[0]


def writer_brief() -> str:
    return section(INTAKE.read_text(encoding="utf-8"), "### The brief").split("```")[1]


def shared_bytes(text: str) -> dict[str, int]:
    """Shared intake references `text` names, by path relative to references/intake/, with their sizes."""
    out = {}
    for f in IREF.glob("*.md"):
        if re.search(rf"(?<![\w-]){re.escape(f.name)}", text):
            out[f.name] = f.stat().st_size
    return out


def test_shared_agent_context_fits_the_budget() -> None:
    assert BUDGET <= 55_296  # a raise needs the owner (decision 12; raised 2026-12-12)
    brief = writer_brief()
    sums = {}
    for proc in sorted((IREF / "procedures").glob("*.md")):
        named = shared_bytes(brief + proc.read_text(encoding="utf-8"))
        sums[proc.stem] = (sum(named.values()), sorted(named))
    worst = max(sums.items(), key=lambda kv: kv[1][0])
    assert worst[1][0] <= BUDGET, f"largest: {worst}"


def test_w1_fact_pass_brief_exists() -> None:
    text = INTAKE.read_text(encoding="utf-8")
    assert "### The W1 fact-pass brief" in text
    body = section(text, "### The W1 fact-pass brief")
    assert "code-reader" in body
    assert "path::symbol" in body
    assert "procedures/" not in body
    for member in W1:
        assert member in body, member
    facts = next(x for x in writer_brief().splitlines() if x.startswith("Facts already gathered:"))
    assert "fact pass" in facts
