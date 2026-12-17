"""rrf-11: the outside-plan check reads each ticket's Files: lines, and the ticket checks read the spec as committed."""

from __future__ import annotations

import json

PLAN = "docs/specs/todo/demo/implementation-plan.md"


def _files_line(git_repo, value: str) -> None:
    """Give T1 a Files: line after its Type: line."""
    path = git_repo.root / PLAN
    text = path.read_text()
    head, sep, rest = text.partition("### T1: One")
    rest = rest.replace("**Type:** test\n", f"**Type:** test\n**Files:** {value}\n", 1)
    path.write_text(head + sep + rest)


def test_outside_plan_reads_the_files_lines_not_the_plan_text(git_repo):
    from rubric import tickets

    _files_line(git_repo, "`src/*.py`")
    path = git_repo.root / PLAN
    path.write_text(path.read_text() + "\nThe old notes.txt file is mentioned here in prose.\n")
    git_repo.commit("plan with a Files line")
    base = git_repo.head()
    git_repo.write("notes.txt", "scratch\n")
    git_repo.write("src/app.py", "def add(a, b):\n    return b + a\n")
    git_repo.commit("work")
    record = tickets.outside_plan(git_repo.root, "demo", base)
    assert record.items == ["notes.txt"]


def test_outside_plan_passes_when_every_change_is_on_a_files_line(git_repo):
    from rubric import tickets

    _files_line(git_repo, "src/*, docs/guide.md")
    git_repo.commit("plan with a Files line")
    base = git_repo.head()
    git_repo.write("src/deep/inner/mod.py", "x = 1\n")
    git_repo.write("docs/guide.md", "# Guide\n")
    git_repo.write("tests/test_app.py", "def test_add():\n    assert True\n")
    git_repo.commit("work")
    record = tickets.outside_plan(git_repo.root, "demo", base)
    assert (record.status, record.items) == ("passed", [])


def test_ticket_status_reads_the_plan_as_committed(git_repo):
    from rubric import tickets

    base = git_repo.head()
    path = git_repo.root / PLAN
    text = path.read_text()
    for ticket in ("T1", "T2", "T3"):
        text = text.replace(f"| {ticket} | Pending | - | - |", f"| {ticket} | Blocked: not committed | - | - |")
    path.write_text(text)
    record = tickets.status_check(git_repo.root, "demo", base)
    assert record.items == ["T1: Pending", "T2: Pending", "T3: Pending"]


def test_both_checks_read_specs_root_as_committed(git_repo):
    from rubric import tickets

    base = git_repo.head()
    git_repo.write("notes.txt", "scratch\n")
    git_repo.commit("work")
    git_repo.write(".claude/workflow-config.json", json.dumps({"specsRoot": "elsewhere"}))
    status = tickets.status_check(git_repo.root, "demo", base)
    outside = tickets.outside_plan(git_repo.root, "demo", base)
    assert status.items == ["T1: Pending", "T2: Pending", "T3: Pending"]
    assert outside.items == ["notes.txt"]
