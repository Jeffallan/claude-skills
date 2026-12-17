"""ir-13: scripts/eval_judgment_run.py scores intake items J1 to J15 when given that item set."""

from __future__ import annotations

import pytest
from tests.test_eval_judgment import _manifest, _run, _scorer
from tests.test_eval_judgment_main import _eval_dir


def test_intake_item_set_is_scored(tmp_path) -> None:
    scorer = _scorer()
    assert hasattr(scorer, "INTAKE_ITEMS") and hasattr(scorer, "INTAKE_ANCHORS")
    assert [f"J{i}" for i in range(1, 16)] == scorer.INTAKE_ITEMS
    assert scorer.INTAKE_ANCHORS.name == "judgment" and scorer.INTAKE_ANCHORS.is_dir()
    assert [f"C{i}" for i in range(1, 13)] + [f"D{i}" for i in range(1, 6)] == scorer.ITEMS

    j = {"cases": _manifest(item="J1")["cases"] + _manifest(item="J15")["cases"]}
    defects = {c["id"] for c in j["cases"] if c["label"] == "defect"}
    result = scorer.score(j, [_run(j, defects)] * 3, items=scorer.INTAKE_ITEMS)
    assert list(result["items"]) == ["J1", "J15"] and result["pass"] is True
    assert scorer.manifest_errors(j, scorer.INTAKE_ANCHORS, items=scorer.INTAKE_ITEMS) == []

    with pytest.raises(ValueError, match="unknown item J1"):
        scorer.score(j, [_run(j, defects)] * 3)
    assert any("has no anchor file" in e for e in scorer.manifest_errors(j))
    assert scorer.manifest_errors(_manifest()) == []

    c = _manifest()
    with pytest.raises(ValueError, match="unknown item C1"):
        scorer.score(c, [_run(c, set())], items=scorer.INTAKE_ITEMS)
    with pytest.raises(ValueError, match="has no label"):
        scorer.score({"cases": [{"id": "x", "item": "J1"}]}, [], items=scorer.INTAKE_ITEMS)

    folder = _eval_dir(tmp_path / "eval", scorer, 0)
    assert scorer.main([str(folder)]) == 0
