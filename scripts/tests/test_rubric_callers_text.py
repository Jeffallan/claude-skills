"""rrf-10: the plugin calls rubric for the commands that moved out of the guard."""

from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
PLUGIN = ROOT / "plugin"
MOVED = "docs-check|current-state|spec-index|spec-status|docs-drift"
GUARD_CALL = re.compile(rf'guard ({MOVED})\b|guard\.pyz"? ({MOVED})\b')
RUBRIC_CALL = re.compile(rf"rubric ({MOVED})\b")


def _files() -> list[Path]:
    return sorted(p for folder in ("commands", "references", "agents") for p in (PLUGIN / folder).rglob("*.md"))


def test_no_plugin_file_calls_the_guard_for_a_moved_command() -> None:
    hits = [
        f"{p.relative_to(ROOT)}:{n}"
        for p in _files()
        for n, line in enumerate(p.read_text().splitlines(), 1)
        if GUARD_CALL.search(line)
    ]
    assert hits == []


def test_every_command_calling_rubric_defines_it() -> None:
    missing = [
        str(p.relative_to(ROOT))
        for p in sorted((PLUGIN / "commands").rglob("*.md"))
        if RUBRIC_CALL.search(p.read_text()) and "runtime/rubric.pyz" not in p.read_text()
    ]
    assert missing == []


def test_launch_reference_names_the_rubric_archive() -> None:
    assert "runtime/rubric.pyz" in (PLUGIN / "references/specs/launch.md").read_text()
