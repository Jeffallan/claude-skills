"""Backend flow tests from intake:testing-user-flows: a ticket's journey through the guard, end to end.

The guard has no screens, so these journeys run through the shipped archive only. The docs site's journeys need a
browser; their scaffold is in scripts/tests/test_intake_user_flows.py.
"""

from __future__ import annotations

import json

from conftest import guard_cli

PYTEST = "python3 -m pytest -q tests -p no:cacheprovider"
FAILING = "from src.app import add\n\n\ndef test_add():\n    assert add(1, 2) == 3\n\n\ndef test_sub():\n    from src.app import sub\n\n    assert sub(3, 1) == 2\n"


def _events(repo, ticket: str = "T1") -> list[str]:
    path = repo.guard / "evidence" / f"{ticket}.jsonl"
    return [json.loads(line)["event"] for line in path.read_text().splitlines()]


def _ok(repo, *args: str) -> str:
    result = guard_cli(*args, cwd=repo.root)
    assert result.returncode == 0, result.stdout + result.stderr
    return result.stdout


def test_journey_a_ticket_built_test_first_from_start_to_cleared_marker(git_repo):
    _ok(git_repo, "marker", "start", "demo", "T1", "--mode", "attended")
    git_repo.write("tests/test_app.py", FAILING)
    assert "RED recorded for tests/test_app.py" in _ok(git_repo, "run", "red", "--", PYTEST)
    git_repo.write("src/app.py", "def add(a, b):\n    return a + b\n\n\ndef sub(a, b):\n    return a - b\n")
    _ok(git_repo, "run", "green", "--", PYTEST)
    assert "cleared marker for T1" in _ok(git_repo, "marker", "clear")

    assert _events(git_repo) == ["marker_start", "run", "run", "marker_clear"]
    runs = [json.loads(line) for line in (git_repo.guard / "evidence" / "T1.jsonl").read_text().splitlines()][1:3]
    assert [(r["phase"], r["exit_code"] == 0) for r in runs] == [("red", False), ("green", True)]
    assert runs[0]["valid"] is True and runs[1]["tests_changed"] is False
    assert len(list((git_repo.guard / "logs").glob("T1-*.log"))) == 2
    assert not (git_repo.guard / "marker.json").exists()


def test_journey_negative_green_is_refused_when_the_frozen_test_was_weakened_on_the_way(git_repo):
    _ok(git_repo, "marker", "start", "demo", "T1", "--mode", "attended")
    git_repo.write("tests/test_app.py", FAILING)
    _ok(git_repo, "run", "red", "--", PYTEST)
    git_repo.write("tests/test_app.py", "def test_add():\n    assert True\n")
    green = guard_cli("run", "green", "--", PYTEST, cwd=git_repo.root)
    assert green.returncode == 1 and "test files changed since RED" in green.stderr
    assert (git_repo.guard / "marker.json").is_file()  # the ticket is still in progress


def test_journey_a_stuck_ticket_is_blocked_and_the_tree_goes_back_to_the_start(git_repo):
    start = git_repo.head()
    _ok(git_repo, "marker", "start", "demo", "T2", "--mode", "goal")
    git_repo.write("src/app.py", "def add(a, b):\n    return a - b\n")
    git_repo.write("src/new_module.py", "X = 1\n")
    out = _ok(git_repo, "block", "T2", "the spec contradicts itself")
    assert "T2 Blocked in demo: the spec contradicts itself" in out

    assert (git_repo.root / "src/app.py").read_text() == "def add(a, b):\n    return a + b\n"
    assert not (git_repo.root / "src/new_module.py").exists()
    assert "return a - b" in (git_repo.guard / "blocked" / "T2.patch").read_text()
    assert (git_repo.guard / "blocked" / "T2-untracked.tar.gz").is_file()
    plan = (git_repo.root / "docs/specs/todo/demo/implementation-plan.md").read_text()
    row = next(line for line in plan.splitlines() if line.startswith("| T2 "))
    assert "Blocked" in row and "the spec contradicts itself" in row
    assert not (git_repo.guard / "marker.json").exists()
    assert _events(git_repo, "T2") == ["marker_start", "blocked", "marker_clear"]
    assert git_repo.git("log", "-1", "--format=%s") == "docs(demo): record Blocked rows in the plan"
    assert git_repo.git("rev-parse", "HEAD~1") == start


def test_journey_negative_another_ticket_cannot_start_while_one_is_in_progress(git_repo):
    _ok(git_repo, "marker", "start", "demo", "T1", "--mode", "attended")
    other = guard_cli("marker", "start", "demo", "T3", cwd=git_repo.root)
    assert other.returncode == 1 and "a marker exists for ticket T1" in other.stderr
    assert not (git_repo.guard / "evidence" / "T3.jsonl").exists()
