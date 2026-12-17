"""rrf-9: the judgment scorer's manifest check and command line (tests added after RED)."""

from __future__ import annotations

from pathlib import Path

from test_eval_judgment import _manifest, _scorer


def test_manifest_errors_names_repeats_missing_anchors_and_thin_items(tmp_path):
    scorer = _scorer()
    anchors = tmp_path / "anchors"
    anchors.mkdir()
    (anchors / "c01.md").write_text("# C1: x\n")
    manifest = _manifest(defects=10, controls=9)
    manifest["cases"].append({"id": "C1-d0", "item": "C1", "label": "defect"})
    manifest["cases"].append({"id": "z", "item": "C2", "label": "defect"})
    assert scorer.manifest_errors(manifest, anchors) == [
        "case id C1-d0 repeats",
        "case z: item C2 has no anchor file",
        "item C1 has 9 controls, fewer than 10",
    ]
    assert scorer.manifest_errors(_manifest(), scorer.ANCHORS) == []


def _eval_dir(tmp_path, scorer, flag_controls: int) -> Path:
    import json

    manifest = _manifest()
    manifest["runs"] = [{"run": f"run-{n}", "path": f"run-{n}"} for n in (1, 2, 3)]
    tmp_path.mkdir(parents=True, exist_ok=True)
    (tmp_path / "eval.json").write_text(json.dumps(manifest))
    controls = [c["id"] for c in manifest["cases"] if c["label"] == "control"][:flag_controls]
    for n in (1, 2, 3):
        for case in manifest["cases"]:
            folder = tmp_path / f"run-{n}" / case["id"]
            folder.mkdir(parents=True)
            score = 0 if case["label"] == "defect" or case["id"] in controls else 2
            (folder / "judgment-code.md").write_text(
                "| Item | Score | Anchor | Evidence | Status |\n|---|---|---|---|---|\n"
                f"| C1 | {score} | {score} | `src/a.py::f` | flag-only |\n"
            )
    return tmp_path


def test_main_exits_0_when_every_item_meets_both_bars_and_1_when_one_does_not(tmp_path, capsys):
    import json

    scorer = _scorer()
    assert scorer.main([str(_eval_dir(tmp_path / "good", scorer, 0))]) == 0
    assert json.loads(capsys.readouterr().out)["items"]["C1"]["catch"] == 1.0
    assert scorer.main([str(_eval_dir(tmp_path / "bad", scorer, 3))]) == 1


def test_main_exits_2_on_a_case_missing_from_a_run(tmp_path, capsys):
    import shutil

    scorer = _scorer()
    folder = _eval_dir(tmp_path, scorer, 0)
    shutil.rmtree(folder / "run-2" / "C1-c4")
    assert scorer.main([str(folder)]) == 2
    assert "run 2 has no score for C1-c4" in capsys.readouterr().err


def test_main_exits_2_on_a_manifest_with_no_runs(tmp_path, capsys):
    import json

    scorer = _scorer()
    folder = _eval_dir(tmp_path, scorer, 0)
    manifest = json.loads((folder / "eval.json").read_text())
    manifest["runs"] = []
    (folder / "eval.json").write_text(json.dumps(manifest))
    assert scorer.main([str(folder)]) == 2
    err = capsys.readouterr().err
    assert err.startswith("error:") and "no runs" in err


def test_main_exits_2_on_a_manifest_with_no_cases(tmp_path, capsys):
    import json

    scorer = _scorer()
    folder = _eval_dir(tmp_path, scorer, 0)
    manifest = json.loads((folder / "eval.json").read_text())
    manifest["cases"] = []
    (folder / "eval.json").write_text(json.dumps(manifest))
    assert scorer.main([str(folder)]) == 2
    err = capsys.readouterr().err
    assert err.startswith("error:") and "no cases" in err
