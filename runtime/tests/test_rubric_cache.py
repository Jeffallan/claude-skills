"""Finished runs are kept under the common git dir, so a later `rubric check` reuses them; --no-cache reruns."""

from __future__ import annotations

import json
import sys

from tests.conftest import NO_SEMGREP, rubric_cli

PYTEST_CMD = f"{sys.executable} -m pytest -q -p no:cacheprovider --junitxml=junit.xml"
TRAILERS = "\n\nCo-Authored-By: Someone <s@example.com>"
SUB = "def add(a, b):\n    return a + b\n\n\ndef sub(a, b):\n    return a - b\n"
TEST_SUB = "import src.app as app\n\n\ndef test_sub():\n    assert app.sub(3, 1) == 2\n"


def test_a_second_check_reuses_the_kept_runs_and_no_cache_runs_them_again(git_repo, tmp_path):
    log = tmp_path / "runs.log"
    rubric = {"test": f"git rev-parse HEAD >> {log} && {PYTEST_CMD}", "junit": "junit.xml"}
    git_repo.write(".claude/workflow-config.json", json.dumps({"rubric": rubric}))
    base = git_repo.commit("config")
    git_repo.write("src/app.py", SUB)
    git_repo.write("tests/test_sub.py", TEST_SUB)
    head = git_repo.commit(f"feat: work\n\nTicket: T1{TRAILERS}")
    args = ["check", "--json", "--base", base, "--spec", "demo", "--test", "T1=tests/test_sub.py::test_sub"]

    def counts():
        logged = log.read_text().splitlines()
        return logged.count(head), logged.count(base)

    def red():
        proc = rubric_cli(*args, *NO_SEMGREP, cwd=git_repo.root)
        records = {r["check"]: r for r in json.loads(proc.stdout)["records"]}
        return records["red"]["status"]

    assert red() == "passed"
    assert counts() == (1, 2)  # head once; the base once for tests-removed and once as the ticket's parent
    assert list((git_repo.root / ".git" / "rubric" / "cache").glob("*.json"))
    assert red() == "passed"
    assert counts() == (1, 2)  # nothing ran again
    args.append("--no-cache")
    assert red() == "passed"
    assert counts() == (2, 4)
