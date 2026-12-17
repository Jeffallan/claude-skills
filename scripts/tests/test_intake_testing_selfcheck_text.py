"""Testing writers check the gate's mechanical rules before reporting and test new behaviour in the same pass (ir-fix7, 2026-12-14)."""

from __future__ import annotations

from pathlib import Path

import pytest

PROC = Path(__file__).resolve().parents[2] / "plugin/references/intake/procedures"


@pytest.mark.parametrize("item", ["testing-features", "testing-authorization", "testing-owasp", "testing-user-flows"])
def test_each_testing_procedure_checks_before_reporting(item: str) -> None:
    text = (PROC / f"{item}.md").read_text(encoding="utf-8")
    assert "**Before you report.**" in text
    assert "as the runner prints it" in text
    assert "in the same pass" in text
