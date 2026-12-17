"""The intake severity scorer, run in process on the synthetic gold set of scripts/test-eval-severity.sh, so its
single-run scoring counts toward coverage (guard-removal-rv-6). The shell suite keeps the pooled cases."""

from __future__ import annotations

import json
from pathlib import Path

GOLD = "# Gold set: synthetic\n\n- **Version:** 7 (test)\n\n## Findings (8)\n\n| Gold id | Verdict | Severity | Area | Source | What |\n|---------|---------|----------|------|--------|------|\n| F-001 | valid | Critical | profile | seeded | role change |\n| F-002 | valid | High (floor) | records | seeded | other accounts' records |\n| F-003 | valid | Medium | invites | seeded | invite expiry |\n| F-004 | valid | Medium or Low (contested) | search | seeded | search side channel |\n| F-005 | valid | Low | feed | seeded | feed escaping |\n| F-006 | valid | Medium | booking | seeded | party size |\n| ADDED-1 | valid | Low | errors | run 9 | 500 on bad body |\n| MISSED-1 | valid | Medium | export | review | export leak |\n\n## Decoys (0)"
MAP = '{"run": "run 9", "found": {"F-001": "F-011 (e)", "F-002": "F-012 (e)", "F-003": "F-013", "F-004": "F-014 (e)",\n "F-005": "F-015 (e)", "F-006": "F-016 (e)", "ADDED-1": "F-019 (e)", "MISSED-1": "docs/api.md (OP-015, F-099 named in prose) (d)"}, "given": []}'
FINDINGS = "# Intake Findings\n\n## Findings\n\n### F-011 Any user can change their role\n- **Severity:** High (accounts)\n\n### F-012 Another account's records are readable\n- **Severity:** Medium (records). Row: Medium, reads another account's ordinary data; no adjustment\n\n### F-013 Invites never expire\n- **Severity:** Low (invites)\n\n### F-014 Search matches hidden notes\n- **Severity:** Low (search)\n\n### F-015 Feed escaping\n- **Severity:** High (feed)\n\n### F-016 Party size unchecked\n- **Severity:** Low (booking)\n\n### F-017 An extra\n- **Severity:** Medium (misc)\n\n### F-018 Another extra\n- **Severity:** Low (misc)\n\n### F-019 Bad body answers 500\n- **Severity:** Low (errors)"
GOLD_K = "# Gold\n\n## Findings (4)\n\n| Gold id | Verdict | Severity | Area | Source | What |\n|---------|---------|----------|------|--------|------|\n| F-001 | valid | High | a | seeded | x |\n| F-002 | valid | Medium | a | seeded | x |\n| F-003 | valid | Medium | a | seeded | x |\n| F-004 | valid | Low | a | seeded | x |"
MAP_K = '{"run": "r", "found": {"F-001": "F-001", "F-002": "F-002", "F-003": "F-003", "F-004": "F-004"}}'
FINDINGS_K = (
    "## Findings\n\n### F-001 a\n- **Severity:** High (a)\n\n### F-002 b\n- **Severity:** Medium (a)\n\n"
    "### F-003 c\n- **Severity:** Low (a)\n\n### F-004 d\n- **Severity:** Low (a)\n"
)


def _files(tmp_path: Path, gold: str, mapping: str, findings: str) -> list[str]:
    paths = []
    for name, text in (("gold.md", gold), ("map.json", mapping), ("findings.md", findings)):
        (tmp_path / name).write_text(text + "\n", encoding="utf-8")
        paths.append(str(tmp_path / name))
    return paths


def _score(tmp_path, capsys, *flags, gold=GOLD, mapping=MAP, findings=FINDINGS):
    from eval_intake_severity import main

    code = main([*_files(tmp_path, gold, mapping, findings), *flags])
    return code, capsys.readouterr().out


def test_a_run_without_critical_is_scored_on_its_own_scale(tmp_path, capsys):
    code, out = _score(tmp_path, capsys, "--no-critical", "--json")
    d = json.loads(out)
    assert code == 0
    assert d["n"] == 6 and d["docs_only"] == ["MISSED-1"]
    assert (d["exact_raw"], d["exact"]) == (0.167, 0.333)
    assert any(m["gold_id"] == "F-004" for m in d["matches"] if m["error"] == 0)
    assert (d["within_one"], d["signed_error"], d["over"], d["under"], d["two_plus"]) == (0.833, -0.167, 1, 3, 1)
    assert {m["gold_id"]: m["class"] for m in d["misses"]} == {
        "F-001": "scale",
        "F-002": "floor",
        "F-003": "unexplained",
        "F-005": "unexplained",
        "F-006": "unexplained",
    }
    assert d["stated_row"] == [1, 6]
    assert d["confusion"]["Critical"]["High"] == 1 and d["confusion"]["Medium"]["Low"] == 2
    assert d["extras"] == {"Medium": 1, "Low": 1}
    assert {g["gate"]: g["result"] for g in d["gates"]} == {
        "floor": "fail",
        "two_plus": "fail",
        "exact": "fail",
        "within_one": "fail",
        "signed_error": "pass",
        "unexplained": "report-only",
        "stated_row": "report-only",
    }
    assert d["scale"] == {"critical": False, "source": "flag"}


def test_on_a_scale_with_critical_run_high_is_an_under_rating(tmp_path, capsys):
    d = json.loads(_score(tmp_path, capsys, "--critical", "--json")[1])
    assert d["exact"] == 0.167 and d["under"] == 4
    assert {m["gold_id"]: m["class"] for m in d["misses"]}["F-001"] == "unexplained"


def test_gates_are_advisory_unless_asked_and_the_report_lists_each_miss(tmp_path, capsys):
    code, report = _score(tmp_path, capsys, "--no-critical")
    assert code == 0
    assert "| F-013 | F-003 | Low | Medium | invites | unexplained |" in report
    assert "| Exact, normalized | 33.3%" in report
    assert _score(tmp_path, capsys, "--no-critical", "--gate")[0] == 1


def test_weighted_agreement_matches_hand_computed_values(tmp_path, capsys):
    out = _score(tmp_path, capsys, "--critical", "--json", gold=GOLD_K, mapping=MAP_K, findings=FINDINGS_K)[1]
    d = json.loads(out)
    assert (d["kappa_linear"], d["kappa_quadratic"], d["ac2_linear"]) == (0.714, 0.8, 0.83)
    assert d["recall"] == {"High": 1.0, "Medium": 0.5, "Low": 1.0}


def test_a_mapped_run_id_the_tracker_lacks_is_bad_input(tmp_path, capsys):
    bad = '{"run": "r", "found": {"F-001": "F-099"}}'
    assert _score(tmp_path, capsys, "--critical", gold=GOLD_K, mapping=bad, findings=FINDINGS_K)[0] == 2
