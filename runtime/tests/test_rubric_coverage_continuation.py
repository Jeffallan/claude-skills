"""A file the coverage report names is measured, even when diff-cover lists none of its added lines (rv-6).

coverage.py counts a statement on its first line, so a change to a later line of a multi-line statement has no
coverable line: diff-cover 12.0.0 then leaves the file out of its console report, though the report measured it.
"""

from __future__ import annotations

import json

from test_rubric_coverage import COPY

CONFIG = "SETTINGS = {\n    'a': 1,\n    'b': %d,\n}\n"


def _report(source: str, filename: str) -> str:
    """Cobertura measuring `filename` below `source`: line 1, the statement's first line, hit."""
    return (
        '<?xml version="1.0" ?>\n<coverage version="7.6.0" line-rate="1.0" lines-valid="1">\n'
        f"<sources><source>{source}</source></sources>\n"
        '<packages><package name="src" line-rate="1.0"><classes>'
        f'<class name="x" filename="{filename}" line-rate="1.0"><lines><line number="1" hits="1"/></lines></class>'
        "</classes></package></packages></coverage>\n"
    )


def _continuation_change(git_repo, report: str):
    config = {"rubric": {"coverageCommand": COPY.format(name="coverage.xml"), "coverageReport": "coverage.xml"}}
    git_repo.write(".claude/workflow-config.json", json.dumps(config))
    git_repo.write("cov/coverage.xml", report)
    git_repo.write("src/config.py", CONFIG % 2)
    base = git_repo.commit("base")
    git_repo.write("src/config.py", CONFIG % 3)  # line 3 continues the statement on line 1
    git_repo.commit("a continuation line changes")
    return base


def test_a_changed_continuation_line_in_a_measured_file_passes(git_repo):
    from rubric import coverage

    base = _continuation_change(git_repo, _report("{cwd}", "src/config.py"))
    record = coverage.changed_lines_check(git_repo.root, base)
    assert record.status == "passed", (record.reason, record.items)


def test_a_measured_file_below_the_coverage_source_passes(git_repo):
    from rubric import coverage

    base = _continuation_change(git_repo, _report("{cwd}/src", "config.py"))
    record = coverage.changed_lines_check(git_repo.root, base)
    assert record.status == "passed", (record.reason, record.items)
