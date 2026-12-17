"""The intake scorer's adapters over rubric.intake, and the judgment scorer's `--items` flag (intake-rubric-rv-3)."""

from __future__ import annotations

import json
from pathlib import Path


def test_results_and_problem_lists_map_to_check_dicts() -> None:
    import eval_intake_run as run

    r = run.intake.result
    check = r.Check("doc-links", True, lambda ctx, c: None)
    assert run.from_result(check.result(r.PASSED, "ok")) == {"id": "doc-links", "pass": True, "detail": "ok"}
    assert run.from_result(check.result(r.FAILED, "bad"))["pass"] is False
    skipped = run.from_result(check.result(r.NOT_MEASURED, "lychee is not installed"))
    assert skipped["pass"] is None and skipped.get("skipped") is True
    assert run.from_result(check.result(r.NOT_APPLICABLE, "no docs"))["pass"] is None
    assert run.listed("x", [], "fine", "broken")["detail"] == "fine"
    assert run.listed("x", ["p"], "fine", "broken") == {"id": "x", "pass": False, "detail": "broken"}


def test_gate_integrity_names_an_unknown_check(tmp_path: Path) -> None:
    import subprocess

    import eval_intake_run as run

    repo = tmp_path / "work"
    (repo / "docs").mkdir(parents=True)
    (repo / "docs/intake-checklist.md").write_text("- [ ] `check:nope`\n  Check: nope passed at 1234567\n")
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    got = run.gate_integrity_check(repo, "HEAD")
    assert got is not None and got["pass"] is False and "no such check" in got["detail"]


def test_gate_integrity_fails_a_sha_that_does_not_resolve(tmp_path: Path) -> None:
    import subprocess

    import eval_intake_run as run

    repo = tmp_path / "work"
    (repo / "docs").mkdir(parents=True)
    (repo / "docs/intake-checklist.md").write_text("- [ ] `check:docs`\n  Check: docs passed at deadbee\n")
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    got = run.gate_integrity_check(repo, "HEAD")
    assert got is not None and got["pass"] is False and "deadbee" in got["detail"], got


def test_judgment_main_takes_the_intake_item_set(tmp_path: Path, capsys) -> None:
    import eval_judgment_run as scorer

    cases = [
        {"id": f"J1-{k}{i}", "item": "J1", "label": label}
        for k, label in (("d", "defect"), ("c", "control"))
        for i in range(10)
    ]
    (tmp_path / "eval.json").write_text(json.dumps({"cases": cases, "runs": [{"run": "r1", "path": "r1"}]}))
    for case in cases:
        folder = tmp_path / "r1" / case["id"]
        folder.mkdir(parents=True)
        score = 0 if case["label"] == "defect" else 2
        (folder / "judgment-intake.md").write_text(
            f"| Item | Score | Anchor | Evidence | Status |\n|---|---|---|---|---|\n| J1 | {score} | {score} | x | flag-only |\n"
        )
    assert scorer.main(["--items", "intake", str(tmp_path)]) == 0
    assert json.loads(capsys.readouterr().out)["items"]["J1"]["pass"] is True
    assert scorer.main(["--items", "nope", str(tmp_path)]) == 2
