"""Ticket status from the plan's Completion Status table, each Done ticket's `Ticket:` commit, and files the plan
never mentions."""

from __future__ import annotations

PLAN = "docs/specs/todo/demo/implementation-plan.md"
TRAILERS = "\n\nCo-Authored-By: Someone <s@example.com>"


def _set(git_repo, **statuses):
    path = git_repo.root / PLAN
    text = path.read_text()
    for ticket, status in statuses.items():
        text = text.replace(f"| {ticket} | Pending | - | - |", f"| {ticket} | {status} | 2026-12-08 | - |")
    path.write_text(text)


def _ticket_commit(git_repo, ticket, rel="src/app.py"):
    git_repo.write(
        rel, (git_repo.root / rel).read_text() + f"# {ticket}\n" if (git_repo.root / rel).exists() else "x\n"
    )
    return git_repo.commit(f"feat: work\n\nTicket: {ticket}{TRAILERS}")


def test_pending_tickets_are_named(git_repo):
    from rubric import tickets

    base = git_repo.head()
    record = tickets.status_check(git_repo.root, "demo", base)
    assert (record.status, record.gating) == ("failed", True)
    assert record.items == ["T1: Pending", "T2: Pending", "T3: Pending"]


def test_done_with_commits_blocked_and_already_done_pass(git_repo):
    from rubric import tickets

    base = git_repo.head()
    _ticket_commit(git_repo, "T1")
    _set(git_repo, T1="Done", T2="Blocked: needs a key", T3="Already done")
    git_repo.commit("docs: rows")
    record = tickets.status_check(git_repo.root, "demo", base)
    assert record.status == "passed", record.items


def test_done_without_a_commit_is_named(git_repo):
    from rubric import tickets

    base = git_repo.head()
    _ticket_commit(git_repo, "T1")
    _set(git_repo, T1="Done", T2="Done", T3="Blocked: x")
    git_repo.commit("docs: rows")
    record = tickets.status_check(git_repo.root, "demo", base)
    assert record.status == "failed"
    assert record.items == ["T2: Done, but no commit since the base has a `Ticket: T2` line"]


def test_a_commit_before_the_merge_base_does_not_count(git_repo):
    from rubric import tickets

    _ticket_commit(git_repo, "T1")
    base = git_repo.head()
    _set(git_repo, T1="Done", T2="Blocked: x", T3="Blocked: y")
    git_repo.commit("docs: rows")
    assert tickets.status_check(git_repo.root, "demo", base).items == [
        "T1: Done, but no commit since the base has a `Ticket: T1` line"
    ]


def test_t10_does_not_satisfy_t1(git_repo):
    from rubric import tickets

    base = git_repo.head()
    _ticket_commit(git_repo, "T10")
    git_repo.write("notes.md", "x\n")
    git_repo.commit("chore: notes\n\nSee Ticket: T1 later")
    assert tickets.ticket_commits(git_repo.root, "T1", base) == []
    assert len(tickets.ticket_commits(git_repo.root, "T10", base)) == 1


def test_ticket_commits_come_oldest_first_and_read_a_line_above_a_trailer_paragraph(git_repo):
    from rubric import tickets

    base = git_repo.head()
    first = _ticket_commit(git_repo, "T1")
    second = _ticket_commit(git_repo, "T1")
    assert tickets.ticket_commits(git_repo.root, "T1", base) == [first, second]


def test_a_broken_row_fails(git_repo):
    from rubric import tickets

    base = git_repo.head()
    path = git_repo.root / PLAN
    path.write_text(path.read_text().replace("| T2 | Pending | - | - |", "| T2 | Pending | - | -"))
    git_repo.commit("docs: broken row")
    record = tickets.status_check(git_repo.root, "demo", base)
    assert record.status == "failed"
    assert any("a Completion Status row the gate cannot read" in item for item in record.items)


def test_a_file_the_plan_never_mentions_is_shown_not_gating(git_repo):
    from rubric import result, tickets

    base = git_repo.head()
    git_repo.write("notes.txt", "scratch\n")
    git_repo.write("tests/test_app.py", "from src.app import add\n\n\ndef test_add():\n    assert add(2, 2) == 4\n")
    git_repo.write("docs/specs/todo/demo/review/x.md", "spec folder\n")
    git_repo.commit("work")
    record = tickets.outside_plan(git_repo.root, "demo", base)
    assert record.gating is False
    assert record.items == [
        "notes.txt"
    ]  # tests/test_app.py is named in the plan's RED lines; the spec folder is the plan's
    assert result.overall([record]) == "passed"


def test_rubric_check_runs_both_with_the_spec_from_the_branch(git_repo, capsys):
    import json

    from rubric.__main__ import main

    base = git_repo.head()
    git_repo.git("switch", "-q", "-c", "spec/demo")
    _ticket_commit(git_repo, "T1")
    assert main(["check", "--json", "--base", base]) == 1
    records = {r["check"]: r for r in json.loads(capsys.readouterr().out)["records"]}
    assert records["ticket-status"]["status"] == "failed"
    assert records["ticket-status"]["items"] == ["T1: Pending", "T2: Pending", "T3: Pending"]
    assert records["outside-plan"]["gating"] is False


def test_rubric_check_without_a_spec_is_not_measured(git_repo, capsys):
    import json

    from rubric.__main__ import main

    assert main(["check", "--json", "--base", git_repo.head()]) == 3
    records = {r["check"]: r for r in json.loads(capsys.readouterr().out)["records"]}
    assert records["ticket-status"]["status"] == "not measured"
    assert "--spec" in records["ticket-status"]["reason"]


def _done(git_repo, ticket, notes, kind="test"):
    import re

    path = git_repo.root / PLAN
    text = path.read_text().replace(f"| {ticket} | Pending | - | - |", f"| {ticket} | Done | 2026-12-15 | {notes} |")
    section = re.compile(rf"(### {ticket}:.*?\*\*Type:\*\* )test", re.S)
    path.write_text(section.sub(rf"\g<1>{kind}", text, count=1))


def test_done_notes_in_each_types_form_pass(git_repo):
    from rubric import tickets

    _done(git_repo, "T1", "RED `pytest a` exit 1 (2 of 3 failed; controls: test_x); GREEN `pytest a` exit 0; none")
    _done(git_repo, "T2", "RED (stand-in) `grep -c x f`: 0; GREEN 2; none", "stand-in")
    _done(git_repo, "T3", "refactor: `make test` green before and after; lizard CCN 14 to 6; none", "refactor")
    git_repo.commit("docs: done")
    record = tickets.notes_check(git_repo.root, "demo")
    assert (record.status, record.gating, record.items) == ("passed", False, [])


def test_delivered_by_passes_for_any_type(git_repo):
    from rubric import tickets

    _done(git_repo, "T2", "delivered by demo-fb1-1", "refactor")
    git_repo.commit("docs: done")
    assert tickets.notes_check(git_repo.root, "demo").items == []


def test_done_notes_out_of_form_are_shown_not_gating(git_repo):
    from rubric import result, tickets

    _done(git_repo, "T1", "RED `pytest a` exit 1; GREEN `pytest a` exit 0; none")  # no count or controls
    _done(git_repo, "T2", "moved the helper, suite green", "refactor")
    _done(git_repo, "T3", "RED `pytest a` exit 1 (1 of 1 failed; controls: none); GREEN `pytest a` exit 0; none")
    git_repo.commit("docs: done")
    record = tickets.notes_check(git_repo.root, "demo")
    assert (record.status, record.gating) == ("failed", False)
    assert [item.split(":")[0] for item in record.items] == ["T1", "T2"]
    assert "refactor" in record.items[1]
    assert result.overall([record]) == "passed"


def test_rubric_check_shows_done_notes(git_repo, capsys):
    import json

    from rubric.__main__ import main

    base = git_repo.head()
    git_repo.git("switch", "-q", "-c", "spec/demo")
    _ticket_commit(git_repo, "T1")
    main(["check", "--json", "--base", base])
    records = {r["check"]: r for r in json.loads(capsys.readouterr().out)["records"]}
    assert records["done-notes"]["gating"] is False
