"""rrf-9: the judgment eval scorer, checked on a synthetic fixture (gold data stays in the private repo)."""

from __future__ import annotations

from pathlib import Path
import sys
from types import ModuleType

import pytest

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))


def _scorer() -> ModuleType:
    assert (SCRIPTS / "eval_judgment_run.py").is_file(), "scripts/eval_judgment_run.py does not exist"
    import eval_judgment_run

    return eval_judgment_run


def _manifest(defects: int = 10, controls: int = 10, item: str = "C1") -> dict:
    cases = [{"id": f"{item}-d{i}", "item": item, "label": "defect"} for i in range(defects)]
    cases += [{"id": f"{item}-c{i}", "item": item, "label": "control"} for i in range(controls)]
    return {"cases": cases}


def _run(manifest: dict, flagged: set[str]) -> dict[str, int]:
    """A grader run: score 0 (a flag) on the flagged cases, 2 elsewhere."""
    return {case["id"]: 0 if case["id"] in flagged else 2 for case in manifest["cases"]}


def test_a_grader_that_flags_every_defect_and_no_control_passes():
    scorer = _scorer()
    manifest = _manifest()
    defects = {c["id"] for c in manifest["cases"] if c["label"] == "defect"}
    result = scorer.score(manifest, [_run(manifest, defects)] * 3)
    item = result["items"]["C1"]
    assert (item["catch"], item["false_flag"], item["kappa"], item["pass"]) == (1.0, 0.0, 1.0, True)
    assert result["pass"] is True


def test_only_a_score_of_zero_is_a_flag():
    scorer = _scorer()
    manifest = _manifest()
    runs = [{c["id"]: 1 for c in manifest["cases"]}] * 3
    item = scorer.score(manifest, runs)["items"]["C1"]
    assert (item["catch"], item["false_flag"]) == (0.0, 0.0)


def test_rates_are_pooled_over_the_runs():
    scorer = _scorer()
    manifest = _manifest()
    defects = [c["id"] for c in manifest["cases"] if c["label"] == "defect"]
    runs = [_run(manifest, set(defects)), _run(manifest, set(defects)), _run(manifest, set(defects[:4]))]
    item = scorer.score(manifest, runs)["items"]["C1"]
    assert item["catch"] == pytest.approx(24 / 30)
    assert item["pass"] is False  # 0.8 is under the 0.90 catch bar


def test_a_false_flag_rate_over_the_bar_fails():
    scorer = _scorer()
    manifest = _manifest()
    defects = {c["id"] for c in manifest["cases"] if c["label"] == "defect"}
    controls = [c["id"] for c in manifest["cases"] if c["label"] == "control"]
    item = scorer.score(manifest, [_run(manifest, defects | set(controls[:2]))] * 3)["items"]["C1"]
    assert item["false_flag"] == pytest.approx(0.2)
    assert item["pass"] is False


def test_kappa_is_binary_cohen_over_every_scored_case():
    scorer = _scorer()
    manifest = _manifest(defects=10, controls=10)
    defects = [c["id"] for c in manifest["cases"] if c["label"] == "defect"]
    controls = [c["id"] for c in manifest["cases"] if c["label"] == "control"]
    # 8 of 10 defects and 2 of 10 controls flagged: po = 0.8, pe = 0.5, kappa = 0.6
    item = scorer.score(manifest, [_run(manifest, set(defects[:8]) | set(controls[:2]))])["items"]["C1"]
    assert item["kappa"] == pytest.approx(0.6)


def test_a_case_with_no_label_or_an_unknown_item_is_refused():
    scorer = _scorer()
    no_label = {"cases": [{"id": "x", "item": "C1"}]}
    with pytest.raises(ValueError, match="x has no label"):
        scorer.score(no_label, [{"x": 0}])
    unknown = {"cases": [{"id": "y", "item": "C99", "label": "defect"}]}
    with pytest.raises(ValueError, match="unknown item C99"):
        scorer.score(unknown, [{"y": 0}])


def test_a_case_missing_from_a_run_is_refused():
    scorer = _scorer()
    manifest = _manifest()
    run = _run(manifest, set())
    del run["C1-d3"]
    with pytest.raises(ValueError, match="run 2 has no score for C1-d3"):
        scorer.score(manifest, [_run(manifest, set()), run])
