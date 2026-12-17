"""testing-setup keeps compile caches out of the full-suite run (ir-fix4's stale Jest cache, 2026-12-13)."""

from __future__ import annotations

from pathlib import Path

PROCEDURE = Path(__file__).resolve().parents[2] / "plugin/references/intake/procedures/testing-setup.md"


def test_the_full_suite_runs_without_a_compile_cache() -> None:
    text = PROCEDURE.read_text(encoding="utf-8")
    assert "**No stale compile cache.**" in text
    assert "`--no-cache`" in text


def test_ignore_entries_go_in_the_test_folder() -> None:
    # ir-fix4 and ir-fix6 failed check:harness once each on a root .gitignore edit (2026-12-13)
    text = PROCEDURE.read_text(encoding="utf-8")
    assert "**Ignore entries stay in the test folders.**" in text
    assert "never edit the repo's root `.gitignore`" in text
