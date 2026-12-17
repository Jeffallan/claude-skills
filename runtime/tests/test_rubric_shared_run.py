"""One run per commit: the suite checks read the JUnit report the coverage command wrote."""

from __future__ import annotations

import json
import sys

PYTEST_CMD = f"{sys.executable} -m pytest -q -p no:cacheprovider --junitxml=junit.xml"
COPY = (
    f'{sys.executable} -c "import os, pathlib, sys; pathlib.Path(sys.argv[2]).write_text('
    "pathlib.Path(sys.argv[1]).read_text().replace('{cwd}', os.getcwd()))\" cov/coverage.xml coverage.xml"
)
REPORT = (
    '<?xml version="1.0" ?>\n<coverage version="7.6.0" line-rate="1.0" lines-valid="2">\n'
    "<sources><source>{cwd}</source></sources>\n"
    '<packages><package name="src" line-rate="1.0"><classes>'
    '<class name="app.py" filename="src/app.py" line-rate="1.0"><lines><line number="1" hits="1"/>'
    '<line number="2" hits="1"/></lines></class></classes></package></packages></coverage>\n'
)


def test_the_suite_checks_reuse_the_coverage_runs_junit(git_repo, tmp_path):
    from rubric import coverage, junit, result

    marker = tmp_path / "rubric-test-ran"
    rubric = {
        "test": f"touch {marker} && {PYTEST_CMD}",
        "junit": "junit.xml",
        "coverageCommand": f"{PYTEST_CMD} && {COPY}",
        "coverageReport": "coverage.xml",
    }
    git_repo.write(".claude/workflow-config.json", json.dumps({"rubric": rubric}))
    git_repo.write("cov/coverage.xml", REPORT)
    base = git_repo.commit("config")
    git_repo.write("README.md", "head\n")
    git_repo.commit("head")
    checks = [junit.suite, junit.removed, coverage.overall]
    records = result.run_all(result.Context(git_repo.root, base), checks)
    assert [r.status for r in records] == ["passed"] * 3, [(r.check, r.reason) for r in records]
    assert "tests" in records[1].reason  # the removed check read the cases
    assert not marker.exists()  # rubric.test never ran: both commits' cases came from the coverage runs
