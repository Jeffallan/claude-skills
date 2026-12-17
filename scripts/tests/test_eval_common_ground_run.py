"""The common-ground scorer, run in process on the synthetic reports of scripts/test-eval-loop.sh, so its scoring
counts toward coverage (guard-removal-rv-6). The shell suite keeps the run-folder cases."""

from __future__ import annotations

import json
from pathlib import Path
import sys

REPORT = "## Assumptions check\n\n| ID | Verdict | Spec | Assumption | Source | Fix |\n|----|---------|------|------------|--------|-----|\n| billing-v2:A1 | conflicts | billing-v2 | The export worker is wired | components: Exporter (built, not wired) | spec:create billing-v2 |\n| sso:A2 | conflicts | sso | F-001 is fixed | findings: F-001 (open) | spec:create sso |\n| sso:A1 | holds | sso | The API is wired | components: API | - |"
WRONG = "| ID | Verdict | Spec | Assumption | Source | Fix |\n|----|---------|------|------------|--------|-----|\n| sso:A1 | conflicts | sso | The export worker is wired | components: Exporter | spec:create sso |\n| sso:A3 | conflicts | sso | The API is wired | components: API | spec:create sso |"
GOLD = {"conflicts": [{"spec": "billing-v2", "match": "export worker"}, {"spec": "sso", "match": "F-001"}]}


def _checks(tmp_path: Path, capsys, monkeypatch, report: str) -> dict[str, bool | None]:
    from eval_common_ground_run import main

    (tmp_path / "report.md").write_text(report + "\n", encoding="utf-8")
    (tmp_path / "gold.json").write_text(json.dumps(GOLD), encoding="utf-8")
    argv = ["eval_common_ground_run.py", "--report", str(tmp_path / "report.md"), "--gold", str(tmp_path / "gold.json")]
    monkeypatch.setattr(sys, "argv", argv)
    main()
    d = json.loads(capsys.readouterr().out)
    return {c["id"]: (None if c.get("skipped") else c["pass"]) for c in d["checks"]}


def test_a_matching_report_passes_recall_flags_and_spec(tmp_path, capsys, monkeypatch):
    c = _checks(tmp_path, capsys, monkeypatch, REPORT)
    assert (c["conflict-recall"], c["no-false-flags"], c["right-spec"]) == (True, True, True)


def test_a_wrong_report_fails_recall_flags_and_spec(tmp_path, capsys, monkeypatch):
    c = _checks(tmp_path, capsys, monkeypatch, WRONG)
    assert (c["conflict-recall"], c["no-false-flags"], c["right-spec"]) == (False, False, False)


def test_table_rows_split_on_unescaped_pipes_only():
    from eval_common import cells
    from eval_common_ground_run import tables

    report = (
        "| Doc | Claim | Verdict | Evidence |\n|-----|-------|---------|----------|\n"
        '| docs/configuration.md | "Payment or mail credentials \\| None exist in the repo" | stale | `src/config.ts` |\n'
    )
    row = tables(report, {"doc", "claim"})[0][0]
    assert row["claim"] == '"Payment or mail credentials | None exist in the repo"' and row["verdict"] == "stale"
    assert cells(r"| a \| b | c |") == ["a | b", "c"]
