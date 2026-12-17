"""rubric.testNamed: red runs only a ticket's named tests at the parent of its first `Ticket:` commit."""

from __future__ import annotations

import json
import sys

PYTEST_CMD = f"{sys.executable} -m pytest -q -p no:cacheprovider --junitxml=junit.xml"
TRAILERS = "\n\nCo-Authored-By: Someone <s@example.com>"
SUB = "def add(a, b):\n    return a + b\n\n\ndef sub(a, b):\n    return a - b\n"
TEST_SUB = "import src.app as app\n\n\ndef test_sub():\n    assert app.sub(3, 1) == 2\n"
# an unnamed test that logs the commit it ran at, so a run at the parent shows
LOGGED = (
    "import subprocess\n\n\ndef test_unnamed():\n"
    "    sha = subprocess.run(['git', 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout\n"
    "    open({log!r}, 'a').write(sha)\n"
)


def _setup(git_repo, log):
    rubric = {"test": PYTEST_CMD, "testNamed": f"{PYTEST_CMD} -k '{{names}}'", "junit": "junit.xml"}
    git_repo.write(".claude/workflow-config.json", json.dumps({"rubric": rubric}))
    git_repo.write("tests/test_logged.py", LOGGED.format(log=str(log)))
    base = git_repo.commit("config")
    git_repo.write("src/app.py", SUB)
    git_repo.write("tests/test_sub.py", TEST_SUB)
    git_repo.commit(f"feat: work\n\nTicket: T1{TRAILERS}")
    return base


def test_red_runs_only_the_named_tests_at_the_parent(git_repo, tmp_path):
    from rubric import red

    log = tmp_path / "ran.log"
    base = _setup(git_repo, log)
    record = red.check(git_repo.root, "T1", ["tests/test_sub.py::test_sub"], base)
    assert record.status == "passed", (record.reason, record.items)
    assert base not in log.read_text().splitlines()  # the unnamed test did not run at the parent
    assert "-k 'test_sub'" in record.command


def test_red_with_named_tests_still_fails_a_test_passing_at_the_parent(git_repo, tmp_path):
    from rubric import red

    log = tmp_path / "ran.log"
    base = _setup(git_repo, log)
    record = red.check(git_repo.root, "T1", ["tests/test_app.py::test_add"], base)
    assert record.status == "failed"
    assert record.items == ["T1: tests/test_app.py::test_add passed at the parent of its first Ticket: commit"]
    assert base not in log.read_text().splitlines()
