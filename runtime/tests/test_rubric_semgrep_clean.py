"""The nine semgrep ERROR findings in rubric's own code (Proposed tracker change 6 of rubric-review-flow)."""

from __future__ import annotations

from pathlib import Path
import re

import pytest

RUBRIC = Path(__file__).resolve().parents[1] / "rubric"

REPORT = """<?xml version="1.0"?>
<!DOCTYPE testsuite [<!ENTITY who "expanded">]>
<testsuite name="s"><testcase classname="t" name="test_&who;"/></testsuite>
"""


def test_a_junit_report_with_a_doctype_is_refused(tmp_path):
    from rubric import junit

    (tmp_path / "report.xml").write_text(REPORT, encoding="utf-8")
    with pytest.raises(junit.JUnitError, match=r"report\.xml.*DOCTYPE"):
        junit.read(tmp_path / "report.xml")


def test_rubric_runs_configured_commands_without_shell_true():
    hits = [
        f"{path.name}:{n}"
        for path in sorted(RUBRIC.glob("*.py"))
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1)
        if re.search(r"shell\s*=\s*True", line)
    ]
    assert hits == []


def test_rubric_never_parses_xml_from_a_path():
    hits = [
        f"{path.name}:{n}"
        for path in sorted(RUBRIC.glob("*.py"))
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1)
        if re.search(r"\bET\.parse\(", line)
    ]
    assert hits == []
