"""red lists every test in a ticket's RED files (from the plan) that no --test names, without changing its status."""

from __future__ import annotations

import json
import sys

PYTEST_CMD = f"{sys.executable} -m pytest -q -p no:cacheprovider --junitxml=junit.xml"
TRAILERS = "\n\nCo-Authored-By: Someone <s@example.com>"
SUB = "def add(a, b):\n    return a + b\n\n\ndef sub(a, b):\n    return a - b\n"
# test_sub fails at the parent; test_control already passes there and is left out of --test
TEST_SUB = (
    "import src.app as app\n\n\ndef test_sub():\n    assert app.sub(3, 1) == 2\n\n\n"
    "def test_control():\n    assert 1 + 1 == 2\n"
)
PLAN = """# Plan

## Tickets

### T1: subtract

**Type:** test
**RED files:** tests/test_sub.py

### T2: stand-in

**Type:** stand-in
**RED files:** none
"""


def _setup(git_repo):
    git_repo.write(".claude/workflow-config.json", json.dumps({"rubric": {"test": PYTEST_CMD, "junit": "junit.xml"}}))
    git_repo.write("docs/specs/todo/s1/implementation-plan.md", PLAN)
    base = git_repo.commit("config")
    git_repo.write("src/app.py", SUB)
    git_repo.write("tests/test_sub.py", TEST_SUB)
    git_repo.commit(f"feat: work\n\nTicket: T1{TRAILERS}")
    return base


def _red(git_repo, base, tests):
    from rubric import red
    from rubric.result import Context

    return red.red.fn(Context(git_repo.root, base, {"spec": "s1", "tests": tests}), red.red)


def test_a_red_file_test_no_test_names_is_listed_and_red_still_passes(git_repo):
    base = _setup(git_repo)
    record = _red(git_repo, base, {"T1": ["tests/test_sub.py::test_sub"]})
    assert record.status == "passed", (record.reason, record.items)
    assert record.items == ["T1: tests/test_sub.py::test_control not named"]


def test_every_red_file_test_named_lists_nothing(git_repo):
    base = _setup(git_repo)
    record = _red(git_repo, base, {"T1": ["tests/test_sub.py::test_sub", "test_control"]})
    assert record.status == "failed"  # test_control passes at the parent: naming it fails red, for the owner to rule
    assert not any(item.endswith("not named") for item in record.items)
