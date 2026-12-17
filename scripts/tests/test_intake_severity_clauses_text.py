"""severity.md gives broken features and broken build paths a Medium row and settles four rule conflicts (owner, 2026-12-12)."""

from __future__ import annotations

from pathlib import Path

SEVERITY = Path(__file__).resolve().parents[2] / "plugin/references/intake/severity.md"


def _text() -> str:
    return SEVERITY.read_text(encoding="utf-8")


def _row(level: str) -> str:
    return next(line for line in _text().splitlines() if line.startswith(f"| {level} |"))


def test_medium_covers_a_feature_that_never_works_and_a_broken_build_path() -> None:
    medium = _row("Medium")
    assert "a feature the app offers its lowest role never works" in medium
    assert "the build, the test suite or the deploy path is broken" in medium


def test_the_rules_settle_which_row_wins() -> None:
    text = _text()
    assert "**A feature that never works.**" in text
    assert "**A missing check that only crashes.**" in text
    assert "**Public depends on the actor.**" in text
    assert "**Tokens that outlive their end.**" in text
    assert "**An open endpoint is the path.**" in text
    assert "**Powers the top role already holds.**" in text
