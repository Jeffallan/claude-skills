"""gr-9: the changelog's [Unreleased] section tells v0.5.4 users what the guard removal changes (AC24)."""

from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
CHANGELOG = ROOT / "CHANGELOG.md"

REMOVED = [
    "marker",
    "run red",
    "run green",
    "rerun",
    "red-replay",
    "tamper-scan",
    "summary",
    "docs-affected",
    "docs-checked",
    "docs-waivers",
    "rollup",
    "gate",
    "commit-plan",
    "test-files",
    "allow-rewrite",
    "hook",
]
MOVED = [
    "tally",
    "plan-check",
    "metrics",
    "launch",
    "run-batches",
    "decide",
    "decisions",
    "docs-check",
    "spec-index",
    "current-state",
    "spec-status",
    "docs-drift",
    "block",
]
DROPPED_KEYS = ["guard.markerWarnHours", "guard.greenFailLimit", "guard.verifyWarnSeconds"]


def unreleased() -> str:
    """The entry that ships the guard removal: 0.6.0 once the release names it, [Unreleased] before."""
    text = CHANGELOG.read_text(encoding="utf-8")
    head = "## [0.6.0]" if "\n## [0.6.0]" in text else "## [Unreleased]\n"
    return text.split(head, 1)[1].split("\n## [", 1)[0]


def names(section: str, name: str) -> bool:
    # A command counts only as code: `name`, `guard name ...` or `rubric name ...`.
    return re.search(rf"`(?:guard |rubric )?{re.escape(name)}[` ]", section) is not None


def test_unreleased_tells_v054_users_what_changed() -> None:
    section = unreleased()
    assert [n for n in REMOVED if not names(section, n)] == [], "removed commands missing"
    assert [n for n in MOVED if not names(section, n)] == [], "moved commands missing"
    assert "`rubric.testPatterns`" in section
    assert [k for k in DROPPED_KEYS if k not in section] == [], "dropped guard.* keys missing"
    assert re.search(r"in-flight spec", section, re.IGNORECASE), "no words on what in-flight specs lose"
    assert not re.search(r"round-bound|start refusal|RED allow-list|edited after its decision", section, re.IGNORECASE)
    removed = section.split("### Removed\n", 1)[1].split("\n### ", 1)[0] if "### Removed\n" in section else ""
    assert [n for n in REMOVED if f"`guard {n}`" not in removed] == [], "removed commands not listed as removed"
    assert [n for n in MOVED if f"`rubric {n}`" not in removed] == [], "moved commands not listed as rubric <cmd>"
