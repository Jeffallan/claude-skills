"""`rubric block`: save the ticket's work, prove the save applies, reset to HEAD, write the Blocked row and commit it."""

from __future__ import annotations

import tarfile

from conftest import assert_saved_patch_restores
import pytest
from test_guard_block import BYTE_EXACT

PLAN = "docs/specs/todo/demo/implementation-plan.md"
SUBJECT = "docs(demo): record Blocked rows in the plan"


def _block(*args):
    from rubric.__main__ import main

    try:
        return main(["block", *args])
    except SystemExit as exc:
        return exc.code


def _rows(git_repo):
    from rubric import plan

    return plan.status_rows(git_repo.root / PLAN)


def _plan_row(git_repo, ticket):
    return next(line for line in (git_repo.root / PLAN).read_text().splitlines() if line.startswith(f"| {ticket} |"))


def _dirty(git_repo):
    git_repo.write("src/app.py", "def add(a, b):\n    return 0\n")
    git_repo.write("src/new.py", "NEW = 1\n")


def test_block_saves_resets_writes_the_row_and_commits_it(git_repo, capsys):
    start = git_repo.head()
    _dirty(git_repo)
    assert _block("T1", "why", "--spec", "demo") == 0
    assert _plan_row(git_repo, "T1") == "| T1 | Blocked | - | why |"
    assert git_repo.git("status", "--porcelain") == ""
    assert git_repo.git("rev-parse", "HEAD~1") == start
    assert git_repo.git("log", "-1", "--format=%s") == SUBJECT
    assert git_repo.git("show", "--name-only", "--format=", "HEAD") == PLAN
    assert "return a + b" in (git_repo.root / "src/app.py").read_text()
    assert not (git_repo.root / "src/new.py").exists()
    out = capsys.readouterr().out
    assert "guard commit-plan" not in out and SUBJECT in out
    saved = git_repo.root / ".git" / "rubric" / "blocked"
    with tarfile.open(saved / "T1-untracked.tar.gz") as tar:
        assert tar.getnames() == ["src/new.py"]
    git_repo.git("apply", str(saved / "T1.patch"))
    assert "return 0" in (git_repo.root / "src/app.py").read_text()


def test_the_status_check_then_reads_the_ticket_as_blocked(git_repo):
    from rubric import tickets

    base = git_repo.head()
    _dirty(git_repo)
    assert _block("T1", "why", "--spec", "demo") == 0
    record = tickets.status_check(git_repo.root, "demo", base)
    assert record.items == ["T2: Pending", "T3: Pending"]


def test_the_spec_is_found_from_the_ticket_when_not_given(git_repo):
    _dirty(git_repo)
    assert _block("T2", "why") == 0
    assert _rows(git_repo)["T2"][1] == "Blocked"


def test_an_unknown_ticket_refuses_with_the_tree_untouched(git_repo, capsys):
    _dirty(git_repo)
    before = git_repo.git("status", "--porcelain")
    head = git_repo.head()
    assert _block("T9", "why", "--spec", "demo") == 1
    assert "T9 has no row" in capsys.readouterr().err
    assert (git_repo.git("status", "--porcelain"), git_repo.head()) == (before, head)
    assert "return 0" in (git_repo.root / "src/app.py").read_text()


def test_pipes_and_line_breaks_stay_on_one_row(git_repo):
    assert _block("T1", "a | b\nc", "--spec", "demo") == 0
    assert _plan_row(git_repo, "T1") == "| T1 | Blocked | - | a \\| b c |"
    assert _rows(git_repo)["T2"][1] == "Pending"


def test_a_question_lands_in_the_same_commit(git_repo):
    assert _block("T1", "why", "--spec", "demo", "--question", "Which key?\nThe old one?") == 0
    text = (git_repo.root / PLAN).read_text()
    assert "| 1 | T1 | Which key? The old one? | rubric block |" in text
    assert git_repo.git("show", "--name-only", "--format=", "HEAD") == PLAN
    assert git_repo.git("status", "--porcelain") == ""


def test_a_question_numbers_from_the_largest_number_cell(git_repo):
    path = git_repo.root / PLAN
    text = path.read_text()
    table = "| # | Ticket | Question | Asked by |\n|---|--------|----------|----------|\n"
    assert table in text
    git_repo.write(PLAN, text.replace(table, table + "| 3 | T2 | Old? | owner |\n| 4 | T2 | Older? | owner |\n"))
    git_repo.commit("plan: earlier questions")
    assert _block("T1", "why", "--spec", "demo", "--question", "Which unit?") == 0
    assert "| 5 | T1 | Which unit? | rubric block |" in path.read_text()


def test_a_question_without_an_open_questions_table_refuses_first(git_repo, capsys):
    path = git_repo.root / PLAN
    path.write_text(path.read_text().split("## Open questions")[0])
    git_repo.commit("no questions table")
    _dirty(git_repo)
    assert _block("T1", "why", "--spec", "demo", "--question", "q") == 1
    assert "Open questions" in capsys.readouterr().err
    assert "return 0" in (git_repo.root / "src/app.py").read_text()
    assert _rows(git_repo)["T1"][1] == "Pending"


@pytest.mark.parametrize("case", list(BYTE_EXACT))
def test_block_saves_a_patch_that_restores_the_exact_bytes_of(git_repo, case):
    before, work = BYTE_EXACT[case]
    git_repo.git("config", "core.autocrlf", "false")
    path = git_repo.root / "zz/data.txt"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(before)
    git_repo.commit("the file as the ticket finds it")
    path.write_bytes(work)
    assert _block("T1", "stuck", "--spec", "demo") == 0
    assert path.read_bytes() == before
    assert git_repo.git("status", "--porcelain") == ""
    assert_saved_patch_restores(git_repo, path, work)


def test_a_patch_that_will_not_apply_refuses_and_resets_nothing(git_repo, monkeypatch, capsys):
    from rubric import block, gitutil

    git_repo.git("config", "core.autocrlf", "false")
    path = git_repo.root / "zz/data.txt"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"one\r\ntwo\r\n")
    git_repo.commit("crlf")
    path.write_bytes(b"one\r\nTWO\r\n")
    real = gitutil.git_bytes
    monkeypatch.setattr(block, "git_bytes", lambda *a, **k: real(*a, **k).replace(b"\r\n", b"\n"))
    assert _block("T1", "stuck", "--spec", "demo") == 1
    assert "nothing was reset" in capsys.readouterr().err
    assert path.read_bytes() == b"one\r\nTWO\r\n"
    assert _rows(git_repo)["T1"][1] == "Pending"


def test_a_start_that_is_not_head_refuses(git_repo, capsys):
    start = git_repo.head()
    git_repo.write("x.txt", "x\n")
    git_repo.commit("later")
    assert _block("T1", "why", "--spec", "demo", "--start", start) == 1
    assert "HEAD has moved past" in capsys.readouterr().err
    assert (git_repo.root / "x.txt").exists()


# retry and a failed commit (review F2, F4) ----------------------------------------------------------


def test_a_second_block_keeps_the_saved_patch(git_repo):
    _dirty(git_repo)
    assert _block("T1", "why", "--spec", "demo") == 0
    patch = git_repo.root / ".git" / "rubric" / "blocked" / "T1.patch"
    first = patch.read_bytes()
    assert first
    assert _block("T1", "why", "--spec", "demo") == 0
    assert patch.read_bytes() == first


def test_a_failed_commit_after_the_reset_names_the_patch_and_the_reset(git_repo, capsys):
    _dirty(git_repo)
    hook = git_repo.root / ".git" / "hooks" / "pre-commit"
    hook.parent.mkdir(parents=True, exist_ok=True)
    hook.write_text("#!/bin/sh\nexit 1\n")
    hook.chmod(0o755)
    assert _block("T1", "why", "--spec", "demo") == 1
    err = capsys.readouterr().err
    patch = git_repo.root / ".git" / "rubric" / "blocked" / "T1.patch"
    assert str(patch) in err
    assert "T1-untracked.tar.gz" in err
    assert "reset" in err
    assert "staged" in err
    assert "return a + b" in (git_repo.root / "src/app.py").read_text()
