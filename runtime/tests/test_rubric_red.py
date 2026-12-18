"""RED rebuilt from git: a ticket's named tests fail at the parent of its first `Ticket:` commit and pass at head."""

from __future__ import annotations

import json
import sys

PYTEST_CMD = f"{sys.executable} -m pytest -q -p no:cacheprovider --junitxml=junit.xml"
TRAILERS = "\n\nCo-Authored-By: Someone <s@example.com>"
SUB = "def add(a, b):\n    return a + b\n\n\ndef sub(a, b):\n    return a - b\n"
# imported inside the test, so at the parent it runs and fails instead of breaking collection
TEST_SUB = "import src.app as app\n\n\ndef test_sub():\n    assert app.sub(3, 1) == 2\n"


def _configure(git_repo, test=PYTEST_CMD, junit="junit.xml"):
    git_repo.write(".claude/workflow-config.json", json.dumps({"rubric": {"test": test, "junit": junit}}))
    git_repo.commit("config")
    return git_repo.head()


def _ticket(git_repo, files, ticket="T1", trailers=TRAILERS):
    for rel, text in files.items():
        git_repo.write(rel, text)
    return git_repo.commit(f"feat: work\n\nTicket: {ticket}{trailers}")


def _state(git_repo):
    return git_repo.head(), git_repo.git("status", "--porcelain"), git_repo.git("worktree", "list")


def test_a_test_that_fails_at_the_parent_and_passes_at_head_passes(git_repo):
    from rubric import red

    base = _configure(git_repo)
    _ticket(git_repo, {"src/app.py": SUB, "tests/test_sub.py": TEST_SUB})
    before = _state(git_repo)
    record = red.check(git_repo.root, "T1", ["tests/test_sub.py::test_sub"], base)
    assert (record.status, record.gating) == ("passed", True), record.items
    assert _state(git_repo) == before


def test_a_named_test_already_passing_at_the_parent_fails_and_is_named(git_repo):
    from rubric import red

    base = _configure(git_repo)
    _ticket(git_repo, {"src/app.py": SUB, "tests/test_sub.py": TEST_SUB})
    record = red.check(git_repo.root, "T1", ["test_add"], base)
    assert record.status == "failed"
    assert record.items == ["T1: test_add passed at the parent of its first Ticket: commit"]


def test_a_test_failing_at_head_fails(git_repo):
    from rubric import red

    base = _configure(git_repo)
    _ticket(git_repo, {"tests/test_sub.py": TEST_SUB})
    record = red.check(git_repo.root, "T1", ["test_sub"], base)
    assert record.status == "failed"
    assert record.items == ["T1: test_sub failed at head"]


def test_no_ticket_commit_fails(git_repo):
    from rubric import red

    base = _configure(git_repo)
    record = red.check(git_repo.root, "T1", ["test_add"], base)
    assert record.status == "failed"
    assert "Ticket: T1" in record.reason


def test_two_ticket_commits_use_the_first_ones_parent(git_repo):
    from rubric import red

    base = _configure(git_repo)
    _ticket(git_repo, {"src/app.py": SUB, "tests/test_sub.py": TEST_SUB})
    # a fix round: at the second commit's parent test_sub already passes, at the first's it fails
    _ticket(git_repo, {"README.md": "fix round\n"})
    assert red.check(git_repo.root, "T1", ["test_sub"], base).status == "passed"


def test_a_ticket_line_above_a_trailer_paragraph_counts_and_t10_is_not_t1(git_repo):
    from rubric import red

    base = _configure(git_repo)
    _ticket(git_repo, {"src/app.py": SUB, "tests/test_sub.py": TEST_SUB}, ticket="T10")
    record = red.check(git_repo.root, "T1", ["test_sub"], base)
    assert record.status == "failed" and "Ticket: T1" in record.reason
    assert red.check(git_repo.root, "T10", ["test_sub"], base).status == "passed"


def test_a_test_that_cannot_be_collected_at_the_parent_did_not_run_there(git_repo):
    from rubric import red

    base = _configure(git_repo)
    collect_error = "from src.app import sub\n\n\ndef test_sub():\n    assert sub(3, 1) == 2\n"
    _ticket(git_repo, {"src/app.py": SUB, "tests/test_sub.py": collect_error})
    record = red.check(git_repo.root, "T1", ["test_sub"], base)
    assert record.status == "failed"
    assert record.items == ["T1: test_sub did not run at the parent"]


def test_no_report_is_not_measured_and_flags(git_repo):
    from rubric import red, result

    base = _configure(git_repo, test=f"{sys.executable} -c 'pass'")
    _ticket(git_repo, {"src/app.py": SUB, "tests/test_sub.py": TEST_SUB})
    record = red.check(git_repo.root, "T1", ["test_sub"], base)
    assert record.status == "not measured"
    assert result.overall([record]) == "flagged"


def test_rubric_check_takes_test_names_per_ticket(git_repo, capsys):
    from rubric.__main__ import main

    base = _configure(git_repo)
    _ticket(git_repo, {"src/app.py": SUB, "tests/test_sub.py": TEST_SUB})
    main(["check", "--json", "--base", base, "--spec", "demo", "--test", "T1=tests/test_sub.py::test_sub"])
    records = {r["check"]: r for r in json.loads(capsys.readouterr().out)["records"]}
    assert records["red"]["status"] == "passed", records["red"]


def test_rubric_check_without_test_names_leaves_red_not_measured(git_repo, capsys):
    from rubric.__main__ import main

    base = _configure(git_repo)
    main(["check", "--json", "--base", base, "--spec", "demo"])
    records = {r["check"]: r for r in json.loads(capsys.readouterr().out)["records"]}
    assert records["red"]["status"] == "not measured" and "--test" in records["red"]["reason"]


# a failure outranks another ticket's not measured (review F25) ------------------------------------------


def test_a_failed_ticket_outranks_another_tickets_not_measured(git_repo):
    from rubric import red, result

    base = git_repo.head()  # no rubric.test: T1's suite cannot run, so T1 is not measured
    _ticket(git_repo, {"src/app.py": SUB, "tests/test_sub.py": TEST_SUB}, ticket="T1")
    ctx = result.Context(git_repo.root, base, {"tests": {"T1": ["test_sub"], "T2": ["test_add"]}})
    record = red.red.fn(ctx, red.red)
    assert record.status == "failed"
    assert "T2: no commit" in record.items
    assert result.overall([record]) == "failed"


# rubric.testPatterns is read as committed at HEAD, never from the working tree (review F89) -------------------------


def test_an_uncommitted_test_pattern_does_not_widen_the_red_overlay(git_repo, tmp_path):
    from rubric import red

    git_repo.write(".claude/workflow-config.json", "{}\n")
    parent = git_repo.commit("config")
    _ticket(git_repo, {"src/app.py": SUB, "tests/test_sub.py": TEST_SUB})
    git_repo.write(".claude/workflow-config.json", json.dumps({"rubric": {"testPatterns": ["*"]}}))  # uncommitted
    wt = tmp_path / "overlay"
    wt.mkdir()
    red._overlay(git_repo.root, parent)(wt)
    assert sorted(p.relative_to(wt).as_posix() for p in wt.rglob("*") if p.is_file()) == ["tests/test_sub.py"]
