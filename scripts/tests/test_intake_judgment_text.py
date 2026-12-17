"""ir-13: one grader per intake check, flag-only anchors J1 to J15, and no blind second pass."""

from __future__ import annotations

from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
INTAKE = ROOT / "plugin/commands/intake.md"
IREF = ROOT / "plugin/references/intake"


def test_one_grader_per_check_and_no_second_pass() -> None:
    text = INTAKE.read_text(encoding="utf-8")
    assert re.search(r"one grader[^.]*per check[^.]*not the writer", text, re.I)
    for n in range(1, 16):
        anchor = IREF / "judgment" / f"j{n:02d}.md"
        assert anchor.is_file(), anchor.name
        assert "**Status:** flag-only" in anchor.read_text(encoding="utf-8").splitlines(), anchor.name
    for path in [INTAKE, *sorted(IREF.rglob("*.md"))]:
        for line in path.read_text(encoding="utf-8").splitlines():
            assert "second pass" not in line.lower(), f"{path.relative_to(ROOT)}: {line}"
