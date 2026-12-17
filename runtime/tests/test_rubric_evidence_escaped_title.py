"""findings-evidence finds a JS test whose title escapes its quote, with no suite output to fall back on."""

from __future__ import annotations

from pathlib import Path


def test_a_title_with_an_escaped_apostrophe_is_found(tmp_path: Path) -> None:
    from rubric.intake import test_exists

    spec = tmp_path / "orders.spec.js"
    spec.write_text("test('F-007 a guest\\'s cart survives sign-in (intended)', async () => {})\n", encoding="utf-8")
    assert test_exists(spec, "orders.spec.js::F-007 a guest's cart survives sign-in (intended)")


def test_a_title_with_an_escaped_double_quote_is_found(tmp_path: Path) -> None:
    from rubric.intake import test_exists

    spec = tmp_path / "orders.spec.js"
    spec.write_text('test("F-008 the \\"Pay\\" button stays disabled", () => {})\n', encoding="utf-8")
    assert test_exists(spec, 'orders.spec.js::F-008 the "Pay" button stays disabled')
