"""findings-evidence finds a parametrized test whose id only the JUnit report holds (ir-fix8, 2026-12-14)."""

from __future__ import annotations

from pathlib import Path

TRACKER = """# Findings

### F-004 A member edits another member's entry
- **Status:** open
- **Tests:** `tests/test_matrix.py::test_matrix_cell[OP-009-member-F-004-current]`
"""

SOURCE = """import pytest

CASES = [("OP-009", "member", "F-004")]


@pytest.mark.parametrize("op,role,fid", CASES, ids=lambda c: c)
def test_matrix_cell(op, role, fid):
    pass
"""


def _repo(tmp_path: Path, junit: str | None) -> Path:
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs/intake-findings.md").write_text(TRACKER, encoding="utf-8")
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests/test_matrix.py").write_text(SOURCE, encoding="utf-8")
    if junit is not None:
        (tmp_path / "tests/junit.xml").write_text(junit, encoding="utf-8")
    return tmp_path


REPORT = """<?xml version="1.0"?>
<testsuites><testsuite name="pytest">
<testcase classname="tests.test_matrix" name="test_matrix_cell[OP-009-member-F-004-current]"/>
</testsuite></testsuites>
"""


def test_a_parametrized_id_in_the_junit_report_is_found(tmp_path: Path) -> None:
    from rubric.intake import evidence_check

    got = evidence_check(_repo(tmp_path, REPORT))
    assert got["pass"], got["detail"]


def test_a_parametrized_id_no_report_holds_is_still_missing(tmp_path: Path) -> None:
    from rubric.intake import evidence_check

    got = evidence_check(_repo(tmp_path, REPORT.replace("OP-009", "OP-010")))
    assert not got["pass"]
    assert "F-004 names missing tests" in got["detail"]
