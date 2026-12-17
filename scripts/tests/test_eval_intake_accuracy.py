"""The accuracy tally counts a gold row only when the run filed a finding for it (owner rule, 2026-12-12)."""

from __future__ import annotations

import json

GOLD = """# Gold set: synthetic

- **Version:** 7 (test)

## Findings (3)

| Gold id | Verdict | Severity | Area | Source | What |
|---------|---------|----------|------|--------|------|
| F-001 | valid | Medium | auth | seeded | one |
| F-002 | valid | Low | data | seeded | two |
| F-003 | valid | Low | ui | seeded | three |
"""


def _tally(tmp_path, capsys, found: dict) -> tuple[int, dict]:
    from eval_intake_accuracy import main

    (tmp_path / "gold.md").write_text(GOLD, encoding="utf-8")
    (tmp_path / "map.json").write_text(json.dumps({"run": "r", "found": found, "given": []}), encoding="utf-8")
    code = main([str(tmp_path / "gold.md"), str(tmp_path / "map.json")])
    return code, json.loads(capsys.readouterr().out)


def test_a_defect_stated_only_in_the_docs_is_missed(tmp_path, capsys):
    code, out = _tally(
        tmp_path,
        capsys,
        {"F-001": "F-010 (e)", "F-002": "docs/architecture/data-model.md (Ordering) (d)", "F-003": "F-012 (p)"},
    )
    assert code == 0
    assert (out["found"], out["total"]) == (2, 3)
    assert out["missed"] == ["F-002"]
    assert out["docs_only"] == ["F-002"]


def test_filed_findings_exact_or_partial_count_as_found(tmp_path, capsys):
    code, out = _tally(tmp_path, capsys, {"F-001": "F-010 (e)", "F-002": "F-011", "F-003": "F-012 (p)"})
    assert (code, out["found"], out["missed"], out["docs_only"]) == (0, 3, [], [])
