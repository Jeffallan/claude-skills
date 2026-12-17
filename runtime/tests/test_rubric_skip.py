"""rv-11: `rubric check --skip <check>` leaves a check out, and a run with a problem is not kept on disk."""

from __future__ import annotations

import json
import sys

from tests.conftest import NO_SEMGREP, rubric_cli

PYTEST_CMD = f"{sys.executable} -m pytest -q -p no:cacheprovider --junitxml=junit.xml"
FAILING = "def test_fails():\n    assert False\n"


def test_skip_red_leaves_no_red_record_and_overall_stands_without_it(git_repo):
    from rubric.result import Result, overall

    git_repo.write("README.md", "demo\n")
    base = git_repo.commit("start")
    git_repo.write("src/app.py", "X = 1\n")
    git_repo.commit("feat: no ticket trailer, so red fails")
    args = ["check", "--json", "--base", base, "--spec", "demo", "--test", "T1=tests/test_x.py::test_x", *NO_SEMGREP]

    full = json.loads(rubric_cli(*args, cwd=git_repo.root).stdout)
    assert {r["check"]: r["status"] for r in full["records"]}["red"] == "failed"

    proc = rubric_cli(*args, "--skip", "red", cwd=git_repo.root)
    assert proc.returncode != 2, proc.stderr
    skipped = json.loads(proc.stdout)
    assert "red" not in [r["check"] for r in skipped["records"]]
    assert skipped["overall"] == overall([Result(**r) for r in skipped["records"]])


def test_an_unknown_skip_name_is_a_bad_invocation(git_repo):
    git_repo.write("README.md", "demo\n")
    git_repo.commit("start")
    proc = rubric_cli("check", "--skip", "nope", cwd=git_repo.root)
    assert proc.returncode == 2
    assert "shuffled" in proc.stderr  # the refusal names the checks it knows


def test_a_run_with_a_problem_is_not_kept_and_runs_again(git_repo, tmp_path):
    log = tmp_path / "runs.log"
    rubric = {"test": f"git rev-parse HEAD >> {log}", "junit": "junit.xml"}  # writes no report: a problem
    git_repo.write(".claude/workflow-config.json", json.dumps({"rubric": rubric}))
    base = git_repo.commit("config")
    git_repo.write("src/app.py", "X = 1\n")
    git_repo.commit("feat: work")
    args = ["check", "--json", "--base", base, "--spec", "demo", *NO_SEMGREP]

    rubric_cli(*args, cwd=git_repo.root)
    first = len(log.read_text().splitlines())
    assert first
    assert not list((git_repo.root / ".git" / "rubric" / "cache").glob("*.json"))
    rubric_cli(*args, cwd=git_repo.root)
    assert len(log.read_text().splitlines()) == 2 * first


def test_a_completed_run_with_failing_tests_is_still_kept(git_repo):
    git_repo.write(".claude/workflow-config.json", json.dumps({"rubric": {"test": PYTEST_CMD, "junit": "junit.xml"}}))
    base = git_repo.commit("config")
    git_repo.write("tests/test_fails.py", FAILING)
    git_repo.commit("test: a failing test")

    rubric_cli("check", "--json", "--base", base, "--spec", "demo", *NO_SEMGREP, cwd=git_repo.root)
    assert list((git_repo.root / ".git" / "rubric" / "cache").glob("*.json"))
