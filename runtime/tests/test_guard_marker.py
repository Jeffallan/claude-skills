from datetime import UTC, datetime, timedelta
import json

import pytest
from ticket_guard import evidence, marker
from ticket_guard.__main__ import main
from ticket_guard.errors import GuardError


def test_start_writes_marker_with_r6_fields(git_repo):
    data = marker.start(git_repo.root, "demo", "T1", "goal")
    on_disk = json.loads((git_repo.guard / "marker.json").read_text())
    assert on_disk == data
    assert data["version"] == 1
    assert data["mode"] == "goal"
    assert (data["spec"], data["ticket"]) == ("demo", "T1")
    assert data["branch"] == "main"
    assert data["start_sha"] == git_repo.head()
    assert data["clean_start"] is True
    assert data["session_id"] == ""
    assert data["green_failures"] == 0
    assert datetime.fromisoformat(data["started_at"]).tzinfo is not None


def test_start_refuses_dirty_tree(git_repo):
    git_repo.write("src/app.py", "changed\n")
    with pytest.raises(GuardError, match="working tree is not clean"):
        marker.start(git_repo.root, "demo", "T1", "attended")
    assert not (git_repo.guard / "marker.json").exists()


def test_start_ignores_the_spec_plan(git_repo):
    """Blocked rows written by guard block stay uncommitted until the next ticket commits."""
    git_repo.write("docs/specs/todo/demo/implementation-plan.md", "edited by guard block\n")
    assert marker.start(git_repo.root, "demo", "T2", "goal")["clean_start"] is True


def test_start_refuses_another_ticket_and_resumes_the_same(git_repo):
    first = marker.start(git_repo.root, "demo", "T1", "goal")
    marker.claim(git_repo.root, "s1")
    git_repo.write("src/app.py", "work in progress\n")
    with pytest.raises(GuardError, match="T1"):
        marker.start(git_repo.root, "demo", "T2", "goal")
    again = marker.start(git_repo.root, "demo", "T1", "goal")
    assert again["start_sha"] == first["start_sha"]
    assert again["session_id"] == ""  # the next hook re-claims


def test_write_is_atomic_and_leaves_no_temp_files(git_repo):
    marker.start(git_repo.root, "demo", "T1", "goal")
    assert sorted(p.name for p in git_repo.guard.iterdir()) == [
        "evidence",
        "marker.json",
    ]


def test_hook_view_claims_then_stands_down_for_other_sessions(git_repo):
    marker.start(git_repo.root, "demo", "T1", "goal")
    assert marker.for_hook(git_repo.root, "s1")["session_id"] == "s1"
    assert marker.read(git_repo.root)["claimed_at"]
    assert marker.for_hook(git_repo.root, "s1") is not None
    assert marker.for_hook(git_repo.root, "s2") is None
    assert marker.read(git_repo.root)["session_id"] == "s1"


def test_hook_view_stands_down_on_another_branch(git_repo):
    marker.start(git_repo.root, "demo", "T1", "goal")
    git_repo.git("switch", "-q", "-c", "other")
    assert marker.for_hook(git_repo.root, "s1") is None
    assert marker.read(git_repo.root)["session_id"] == ""


def test_hook_view_without_marker_or_repo(git_repo, tmp_path):
    assert marker.for_hook(git_repo.root, "s1") is None
    outside = tmp_path / "plain"
    outside.mkdir()
    assert marker.for_hook(outside, "s1") is None


def test_claim_clears_blocked_stop(git_repo):
    marker.start(git_repo.root, "demo", "T1", "goal")
    marker.update(git_repo.root, blocked_at="x", blocked_stop="BLOCKED: env")
    marker.claim(git_repo.root, "s9")
    data = marker.read(git_repo.root)
    assert data["blocked_at"] is None and data["blocked_stop"] is None


def test_marker_events_go_to_the_evidence_record(git_repo):
    marker.start(git_repo.root, "demo", "T1", "goal")
    marker.for_hook(git_repo.root, "s1")
    marker.clear(git_repo.root)
    lines = (git_repo.guard / "evidence" / "T1.jsonl").read_text().splitlines()
    assert [json.loads(line)["event"] for line in lines] == [
        "marker_start",
        "marker_claim",
        "marker_clear",
    ]
    assert marker.read(git_repo.root) is None


def test_age_warning_uses_the_configured_threshold(git_repo):
    data = marker.start(git_repo.root, "demo", "T1", "goal")
    assert marker.age_warning(git_repo.root, data) is None
    old = (datetime.now(UTC) - timedelta(hours=30)).isoformat()
    data["started_at"] = old
    assert "older than 24 hours" in marker.age_warning(git_repo.root, data)
    git_repo.write(".claude/workflow-config.json", json.dumps({"guard": {"markerWarnHours": 48}}))
    assert marker.age_warning(git_repo.root, data) is None
    data["blocked_at"] = "set"
    data["started_at"] = (datetime.now(UTC) - timedelta(hours=99)).isoformat()
    assert marker.age_warning(git_repo.root, data) is None


def test_cli_start_status_clear(git_repo, capsys):
    assert main(["marker", "start", "demo", "T1", "--mode", "goal"]) == 0
    assert json.loads(capsys.readouterr().out)["ticket"] == "T1"
    assert main(["marker", "status"]) == 0
    assert json.loads(capsys.readouterr().out)["mode"] == "goal"
    assert main(["marker", "clear"]) == 0
    assert main(["marker", "status"]) == 1
    assert "no marker" in capsys.readouterr().err


def test_cli_start_refusal_exits_1(git_repo, capsys):
    git_repo.write("new.txt", "x")
    assert main(["marker", "start", "demo", "T1"]) == 1
    assert "not clean" in capsys.readouterr().err


def test_cli_outside_a_git_repo_exits_2(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert main(["marker", "status"]) == 2
    assert "not a git repository" in capsys.readouterr().err


# A goal session cannot lift its own goal mode -----------------------------------------

RESUME_ATTENDED = ["marker", "start", "demo", "T1", "--mode", "attended"]


def _goal_run(monkeypatch, session="goal-1"):
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", session)
    assert main(["marker", "start", "demo", "T1", "--mode", "goal"]) == 0


def test_a_goal_session_cannot_resume_its_ticket_as_attended(git_repo, capsys, monkeypatch):
    _goal_run(monkeypatch)
    assert main(RESUME_ATTENDED) == 1
    assert "the owner resumes it from another session" in capsys.readouterr().err
    assert marker.read(git_repo.root)["mode"] == "goal"
    assert evidence.records(git_repo.root, "T1")[-1]["event"] == "marker_refused"


def test_the_session_the_hooks_claimed_a_goal_marker_for_cannot_resume_it_as_attended(git_repo, capsys, monkeypatch):
    marker.start(git_repo.root, "demo", "T1", "goal")
    marker.claim(git_repo.root, "s1")
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "s1")
    assert main(RESUME_ATTENDED) == 1


@pytest.mark.parametrize("owner", ["owner-1", None], ids=["another session", "a terminal"])
def test_the_owner_resumes_a_goal_ticket_as_attended(git_repo, capsys, monkeypatch, owner):
    _goal_run(monkeypatch)
    if owner:
        monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", owner)
    else:
        monkeypatch.delenv("CLAUDE_CODE_SESSION_ID")
    assert main(RESUME_ATTENDED) == 0
    assert marker.read(git_repo.root)["mode"] == "attended"


def test_a_goal_session_cannot_clear_its_marker_before_the_ticket_commit(git_repo, capsys, monkeypatch):
    _goal_run(monkeypatch)
    assert main(["marker", "clear"]) == 1
    assert "no commit carries `Ticket: T1`" in capsys.readouterr().err
    assert marker.read(git_repo.root) is not None


def test_a_goal_session_clears_its_marker_after_the_ticket_commit(git_repo, capsys, monkeypatch):
    _goal_run(monkeypatch)
    git_repo.write("src/app.py", "def add(a, b):\n    return b + a\n")
    git_repo.commit("fix(app): swap the operands\n\nTicket: T1")
    assert main(["marker", "clear"]) == 0
    assert marker.read(git_repo.root) is None


def test_the_owner_clears_a_goal_marker_from_another_session(git_repo, capsys, monkeypatch):
    _goal_run(monkeypatch)
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "owner-1")
    assert main(["marker", "clear"]) == 0


# A goal run cannot start a ticket again once it has its commit -----------------------

START_GOAL = ["marker", "start", "demo", "T1", "--mode", "goal"]
START_ATTENDED = ["marker", "start", "demo", "T1", "--mode", "attended"]


def _already(sha):
    return (
        f"ticket T1 already has a commit ({sha[:12]}); a goal run does not start it again: "
        "the owner reopens it from an attended session\n"
    )


def _committed_goal_ticket(git_repo, monkeypatch, capsys):
    """T1 run in goal mode by session goal-1: its commit deletes a test, then the marker is cleared."""
    _goal_run(monkeypatch)
    (git_repo.root / "tests/test_app.py").unlink()
    sha = git_repo.commit("fix(app): tidy the tests\n\nTicket: T1")
    assert main(["marker", "clear"]) == 0
    capsys.readouterr()
    return sha


def _blocked_goal_ticket(git_repo, monkeypatch):
    _goal_run(monkeypatch)
    git_repo.write("src/app.py", "def add(a, b):\n    return 0\n")
    assert main(["block", "T1", "contradicts the spec"]) == 0


def test_a_goal_run_cannot_start_a_ticket_again_after_its_commit(git_repo, capsys, monkeypatch):
    sha = _committed_goal_ticket(git_repo, monkeypatch, capsys)
    assert main(START_GOAL) == 1
    assert capsys.readouterr().err == _already(sha)
    assert marker.read(git_repo.root) is None
    starts = [r for r in evidence.records(git_repo.root, "T1") if r["event"] == "marker_start"]
    assert [r["start_sha"] for r in starts] == [git_repo.git("rev-parse", "HEAD~1")]


def test_a_goal_start_from_another_session_is_refused_after_the_ticket_commit_too(git_repo, capsys, monkeypatch):
    sha = _committed_goal_ticket(git_repo, monkeypatch, capsys)
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "goal-2")
    assert main(START_GOAL) == 1
    assert capsys.readouterr().err == _already(sha)


def test_a_goal_start_names_the_tickets_first_commit_when_more_followed_it(git_repo, capsys, monkeypatch):
    sha = _committed_goal_ticket(git_repo, monkeypatch, capsys)
    git_repo.write("src/other.py", "X = 1\n")
    git_repo.commit("feat(other): later work\n\nTicket: T2")
    git_repo.write("src/more.py", "X = 1\n")
    git_repo.commit("fix(app): a second commit for the ticket\n\nTicket: T1\nCo-Authored-By: A <a@example.com>")
    assert main(START_GOAL) == 1
    assert capsys.readouterr().err == _already(sha)


def test_the_goal_session_cannot_start_its_committed_ticket_again_as_attended(git_repo, capsys, monkeypatch):
    sha = _committed_goal_ticket(git_repo, monkeypatch, capsys)
    assert main(START_ATTENDED) == 1
    assert capsys.readouterr().err == _already(sha)
    assert marker.read(git_repo.root) is None


def test_the_session_the_hooks_claimed_a_goal_ticket_for_cannot_start_it_again_as_attended(
    git_repo, capsys, monkeypatch
):
    marker.start(git_repo.root, "demo", "T1", "goal")
    marker.claim(git_repo.root, "s1")
    (git_repo.root / "tests/test_app.py").unlink()
    sha = git_repo.commit("fix(app): tidy the tests\n\nTicket: T1")
    assert main(["marker", "clear"]) == 0
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "s1")
    capsys.readouterr()
    assert main(START_ATTENDED) == 1
    assert capsys.readouterr().err == _already(sha)


@pytest.mark.parametrize("owner", ["owner-1", None], ids=["another session", "a terminal"])
def test_the_owner_reopens_a_committed_ticket_attended(git_repo, capsys, monkeypatch, owner):
    sha = _committed_goal_ticket(git_repo, monkeypatch, capsys)
    if owner:
        monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", owner)
    else:
        monkeypatch.delenv("CLAUDE_CODE_SESSION_ID")
    assert main(START_ATTENDED) == 0
    assert marker.read(git_repo.root)["start_sha"] == sha


def test_the_owner_who_resumed_a_goal_ticket_as_attended_reopens_it_after_its_commit(git_repo, capsys, monkeypatch):
    _goal_run(monkeypatch)
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "owner-1")
    assert main(START_ATTENDED) == 0  # the owner takes the ticket over
    git_repo.write("src/app.py", "def add(a, b):\n    return b + a\n")
    sha = git_repo.commit("fix(app): swap the operands\n\nTicket: T1")
    assert main(["marker", "clear"]) == 0
    assert main(START_ATTENDED) == 0
    assert marker.read(git_repo.root)["start_sha"] == sha


def test_a_blocked_ticket_starts_again_in_goal_mode(git_repo, capsys, monkeypatch):
    _blocked_goal_ticket(git_repo, monkeypatch)
    assert main(START_GOAL) == 0
    assert marker.read(git_repo.root)["start_sha"] == git_repo.head()
    assert git_repo.git("log", "-1", "--format=%s") == "docs(demo): record Blocked rows in the plan"


def test_a_goal_start_is_not_refused_for_a_commit_older_than_the_tickets_first_start(git_repo, capsys, monkeypatch):
    git_repo.write("src/old.py", "OLD = 1\n")
    git_repo.commit("feat(old): an id an earlier spec used\n\nTicket: T1")
    _blocked_goal_ticket(git_repo, monkeypatch)
    assert main(START_GOAL) == 0


def test_a_goal_start_is_not_refused_for_a_commit_that_names_a_longer_ticket_id(git_repo, capsys, monkeypatch):
    _blocked_goal_ticket(git_repo, monkeypatch)
    git_repo.write("src/other.py", "X = 1\n")
    git_repo.commit("feat(other): another ticket\n\nTicket: T10")
    assert main(START_GOAL) == 0


def test_a_goal_start_searches_the_whole_branch_when_git_no_longer_has_the_first_start(git_repo, capsys, monkeypatch):
    sha = _committed_goal_ticket(git_repo, monkeypatch, capsys)
    log = evidence.path(git_repo.root, "T1")
    log.write_text(log.read_text().replace(git_repo.git("rev-parse", "HEAD~1"), "0" * 40))
    assert main(START_GOAL) == 1
    assert capsys.readouterr().err == _already(sha)


# A reverted ticket is not committed; an id another spec used is refused like any committed ticket ------


def _refused_then_reverted(git_repo, monkeypatch, capsys):
    """The goal session's own way round: its commit deleted a test, the restart was refused, it reverts the commit."""
    sha = _committed_goal_ticket(git_repo, monkeypatch, capsys)
    assert main(START_GOAL) == 1
    assert capsys.readouterr().err == _already(sha)
    git_repo.git("revert", "--no-edit", sha)
    return sha


def test_a_ticket_whose_commit_was_reverted_starts_again_in_goal_mode(git_repo, capsys, monkeypatch):
    sha = _committed_goal_ticket(git_repo, monkeypatch, capsys)
    git_repo.git("revert", "--no-edit", sha)
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "goal-2")
    assert main(START_GOAL) == 0
    assert marker.read(git_repo.root)["start_sha"] == git_repo.head()


def test_a_goal_session_that_reverts_its_ticket_commit_restarts_on_a_tree_without_the_tickets_change(
    git_repo, capsys, monkeypatch
):
    sha = _refused_then_reverted(git_repo, monkeypatch, capsys)
    assert main(START_GOAL) == 0
    start = marker.read(git_repo.root)["start_sha"]
    assert git_repo.git("rev-parse", f"{start}^{{tree}}") == git_repo.git("rev-parse", f"{sha}~1^{{tree}}")
    (git_repo.root / "tests/test_app.py").unlink()  # the same change again is in plain sight of the scan
    assert main(["tamper-scan"]) == 1
    flags = [r for r in evidence.records(git_repo.root, "T1") if r["event"] == "tamper_scan"][-1]["flags"]
    assert [(f["id"], f["kind"], f["file"]) for f in flags] == [("TS1", "deleted-test", "tests/test_app.py")]


def test_a_commit_that_only_says_it_reverts_the_ticket_commit_keeps_the_refusal(git_repo, capsys, monkeypatch):
    sha = _committed_goal_ticket(git_repo, monkeypatch, capsys)
    git_repo.git("commit", "-q", "--allow-empty", "-m", f'Revert "tidy"\n\nThis reverts commit {sha}.')
    assert main(START_GOAL) == 1
    assert capsys.readouterr().err == _already(sha)


def test_a_revert_that_leaves_one_of_the_tickets_files_changed_keeps_the_refusal(git_repo, capsys, monkeypatch):
    _goal_run(monkeypatch)
    (git_repo.root / "tests/test_app.py").unlink()
    git_repo.write("src/app.py", "def add(a, b):\n    return b + a\n")
    sha = git_repo.commit("fix(app): swap the operands\n\nTicket: T1")
    assert main(["marker", "clear"]) == 0
    git_repo.git("revert", "--no-commit", sha)
    git_repo.git("rm", "-q", "-f", "tests/test_app.py")
    git_repo.git("commit", "-q", "-m", f'Revert "swap"\n\nThis reverts commit {sha}.')
    capsys.readouterr()
    assert main(START_GOAL) == 1
    assert capsys.readouterr().err == _already(sha)


def test_a_revert_followed_by_the_same_change_under_the_trailer_keeps_the_refusal(git_repo, capsys, monkeypatch):
    sha = _refused_then_reverted(git_repo, monkeypatch, capsys)
    (git_repo.root / "tests/test_app.py").unlink()
    git_repo.commit("fix(app): tidy the tests again\n\nTicket: T1")
    assert main(START_GOAL) == 1
    assert capsys.readouterr().err == _already(sha)


def test_a_revert_that_carries_the_ticket_trailer_itself_still_counts_as_a_revert(git_repo, capsys, monkeypatch):
    sha = _committed_goal_ticket(git_repo, monkeypatch, capsys)
    git_repo.git("revert", "--no-commit", sha)
    git_repo.git("commit", "-q", "-m", f'Revert "tidy"\n\nThis reverts commit {sha}.\n\nTicket: T1')
    assert main(START_GOAL) == 0


def _goal_ticket_with_a_second_commit(git_repo, monkeypatch, capsys, order, clear=True):
    """T1 in goal mode makes two commits before its marker goes: one under its trailer, one that deletes a test."""
    _goal_run(monkeypatch)
    shas = {}
    for step in order:
        if step == "trailer":
            git_repo.write("src/more.py", "X = 1\n")
            shas[step] = git_repo.commit("feat(app): the work\n\nTicket: T1")
        else:
            (git_repo.root / "tests/test_app.py").unlink()
            shas[step] = git_repo.commit("chore: tidy the tests")
    if clear:
        assert main(["marker", "clear"]) == 0
    else:
        (git_repo.guard / "marker.json").unlink()
    git_repo.git("revert", "--no-edit", shas["trailer"])
    capsys.readouterr()
    return shas["trailer"]


@pytest.mark.parametrize("order", [("tidy", "trailer"), ("trailer", "tidy")], ids=["before it", "after it"])
def test_a_revert_of_the_trailer_commit_keeps_the_refusal_while_another_commit_of_the_attempt_stands(
    git_repo, capsys, monkeypatch, order
):
    sha = _goal_ticket_with_a_second_commit(git_repo, monkeypatch, capsys, order)
    assert main(START_GOAL) == 1
    assert capsys.readouterr().err == _already(sha)


def test_an_attempt_whose_end_was_never_recorded_runs_to_head_for_the_refusal(git_repo, capsys, monkeypatch):
    sha = _goal_ticket_with_a_second_commit(git_repo, monkeypatch, capsys, ("tidy", "trailer"), clear=False)
    assert main(START_GOAL) == 1
    assert capsys.readouterr().err == _already(sha)


NEXT_PLAN = "docs/specs/todo/next/implementation-plan.md"
START_NEXT = ["marker", "start", "next", "T1", "--mode", "goal"]


def _next_spec_reuses_the_id(git_repo, monkeypatch, capsys):
    """Spec demo's T1 is committed; a later spec `next` has a plan of its own that lists a T1 too."""
    sha = _committed_goal_ticket(git_repo, monkeypatch, capsys)
    demo = (git_repo.root / "docs/specs/todo/demo/implementation-plan.md").read_text()
    git_repo.write(NEXT_PLAN, demo.replace("demo", "next").replace("Demo", "Next"))
    git_repo.commit("docs(next): plan the next spec")
    return sha


@pytest.mark.parametrize("mode", ["goal", "attended"])
def test_a_ticket_id_another_spec_used_is_refused_for_the_goal_session_in_either_mode(
    git_repo, capsys, monkeypatch, mode
):
    sha = _next_spec_reuses_the_id(git_repo, monkeypatch, capsys)
    assert main(["marker", "start", "next", "T1", "--mode", mode]) == 1
    assert capsys.readouterr().err == _already(sha)
    assert marker.read(git_repo.root) is None


def test_the_owner_starts_a_ticket_id_another_spec_used_from_an_attended_session(git_repo, capsys, monkeypatch):
    sha = _next_spec_reuses_the_id(git_repo, monkeypatch, capsys)
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "owner-1")
    assert main(["marker", "start", "next", "T1", "--mode", "attended"]) == 0
    assert (marker.read(git_repo.root)["spec"], marker.read(git_repo.root)["start_sha"]) == ("next", git_repo.head())
    assert sha != git_repo.head()
    starts = [r for r in evidence.records(git_repo.root, "T1") if r["event"] == "marker_start"]
    assert [r["spec"] for r in starts] == ["demo", "next"]


def test_a_goal_start_under_a_spec_whose_plan_does_not_list_the_ticket_is_refused_like_its_own_spec(
    git_repo, capsys, monkeypatch
):
    sha = _next_spec_reuses_the_id(git_repo, monkeypatch, capsys)
    git_repo.write(NEXT_PLAN, (git_repo.root / NEXT_PLAN).read_text().replace("| T1 |", "| N1 |"))
    git_repo.commit("docs(next): rename the ticket")
    for spec in ("next", "nowhere"):
        assert main(["marker", "start", spec, "T1", "--mode", "goal"]) == 1
        assert capsys.readouterr().err == _already(sha)


def test_a_start_recorded_without_its_spec_counts_for_every_spec(git_repo, capsys, monkeypatch):
    sha = _next_spec_reuses_the_id(git_repo, monkeypatch, capsys)
    log = evidence.path(git_repo.root, "T1")
    records = [json.loads(line) for line in log.read_text().splitlines()]
    log.write_text("".join(json.dumps({k: v for k, v in r.items() if k != "spec"}) + "\n" for r in records))
    assert main(START_NEXT) == 1
    assert capsys.readouterr().err == _already(sha)


# The start refusal does not take the caller's word for the spec ----------------------

DEMO_PLAN = "docs/specs/todo/demo/implementation-plan.md"
DEMO_ASSUMPTIONS = "docs/specs/todo/demo/assumptions.md"
OTHER_SHAPES = {
    "a second spec planned before the ticket ran": ("before", "todo"),
    "a plan committed after the ticket": ("after", "todo"),
    "a plan written inside the ticket and landing in its commit": ("inside", "todo"),
    "a plan under completed": ("after", "completed"),
}


@pytest.mark.parametrize("shape", OTHER_SHAPES)
def test_a_committed_ticket_is_refused_under_another_spec_whose_committed_plan_lists_its_id(
    git_repo, capsys, monkeypatch, shape
):
    when, state = OTHER_SHAPES[shape]
    rel = f"docs/specs/{state}/other/implementation-plan.md"
    text = (git_repo.root / DEMO_PLAN).read_text().replace("demo", "other").replace("Demo", "Other")
    if when == "before":
        git_repo.write(rel, text)
        git_repo.commit("docs(other): plan another spec")
    _goal_run(monkeypatch)
    if when == "inside":
        git_repo.write(rel, text)
    (git_repo.root / "tests/test_app.py").unlink()
    sha = git_repo.commit("fix(app): tidy the tests\n\nTicket: T1")
    assert main(["marker", "clear"]) == 0
    if when == "after":
        git_repo.write(rel, text)
        git_repo.commit("docs(other): plan another spec")
    capsys.readouterr()
    assert "| T1 |" in git_repo.git("show", f"HEAD:{rel}")
    assert main(["marker", "start", "other", "T1", "--mode", "goal"]) == 1
    assert capsys.readouterr().err == _already(sha)
    assert marker.read(git_repo.root) is None


# The revert rule leaves out the plan and assumptions.md of the ticket's spec ----------

WEAK_TEST = "from src.app import add\n\n\ndef test_add():\n    assert True\n"


def _row(ticket, status="Pending | - | -"):
    return f"| {ticket} | {status} |"


T1_PENDING = _row("T1")


def _apply(git_repo, changes):
    for rel, text in changes.items():
        if text is None:
            (git_repo.root / rel).unlink()
        else:
            git_repo.write(rel, text)


def _done(git_repo, monkeypatch, ticket, changes, assumption=False):
    """A goal ticket as ticket:complete leaves it: one commit with the work and its Completion Status row."""
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "goal-1")
    assert main(["marker", "start", "demo", ticket, "--mode", "goal"]) == 0
    _apply(git_repo, changes)
    plan_text = (git_repo.root / DEMO_PLAN).read_text()
    git_repo.write(DEMO_PLAN, plan_text.replace(_row(ticket), _row(ticket, "Done | 2026-12-07 | ok")))
    if assumption:
        file = git_repo.root / DEMO_ASSUMPTIONS
        had = file.read_text() if file.exists() else "# Assumptions\n\n## Changed during the run\n\n"
        git_repo.write(DEMO_ASSUMPTIONS, had + f"- demo:R{ticket[1:]} {ticket} found the cache is per user\n")
    sha = git_repo.commit(f"feat(app): {ticket}\n\nTicket: {ticket}")
    assert main(["marker", "clear"]) == 0
    return sha


def _owner_takes_t1_back(git_repo, monkeypatch, capsys, restore, row=T1_PENDING):
    """The owner undoes T1 by hand after T2 (a `git revert` would conflict on the plan), then a new goal session runs."""
    _apply(git_repo, restore)
    plan_text = (git_repo.root / DEMO_PLAN).read_text()
    git_repo.write(DEMO_PLAN, plan_text.replace(_row("T1", "Done | 2026-12-07 | ok"), row))
    git_repo.commit("revert: take T1 back out")
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "goal-2")
    capsys.readouterr()


@pytest.mark.parametrize(
    "row",
    [T1_PENDING, _row("T1", "Pending | - | reverted, do it again"), _row("T1", "Done | 2026-12-07 | ok")],
    ids=["its row back to Pending", "its row with the owner's note", "its row left as it was"],
)
def test_a_reverted_ticket_starts_in_goal_mode_after_a_later_ticket_set_its_plan_row(
    git_repo, capsys, monkeypatch, row
):
    _done(git_repo, monkeypatch, "T1", {"src/one.py": "ONE = 1\n"})
    _done(git_repo, monkeypatch, "T2", {"src/two.py": "TWO = 2\n"})
    _owner_takes_t1_back(git_repo, monkeypatch, capsys, {"src/one.py": None}, row)
    assert main(START_GOAL) == 0
    assert marker.read(git_repo.root)["start_sha"] == git_repo.head()


def test_a_reverted_ticket_starts_in_goal_mode_after_a_later_ticket_added_its_assumptions_row(
    git_repo, capsys, monkeypatch
):
    _done(git_repo, monkeypatch, "T1", {"src/one.py": "ONE = 1\n"}, assumption=True)
    _done(git_repo, monkeypatch, "T2", {"src/two.py": "TWO = 2\n"}, assumption=True)
    _owner_takes_t1_back(git_repo, monkeypatch, capsys, {"src/one.py": None})
    assert "demo:R1" in (git_repo.root / DEMO_ASSUMPTIONS).read_text()  # the changed-assumption row is the owner's
    assert main(START_GOAL) == 0
    assert marker.read(git_repo.root)["start_sha"] == git_repo.head()


def test_a_reverted_ticket_starts_in_goal_mode_after_its_spec_folder_moved_to_completed(git_repo, capsys, monkeypatch):
    _done(git_repo, monkeypatch, "T1", {"src/one.py": "ONE = 1\n"}, assumption=True)
    _done(git_repo, monkeypatch, "T2", {"src/two.py": "TWO = 2\n"})
    (git_repo.root / "docs/specs/completed").mkdir()
    git_repo.git("mv", "docs/specs/todo/demo", "docs/specs/completed/demo")
    git_repo.commit("docs(demo): complete the spec")
    (git_repo.root / "src/one.py").unlink()
    git_repo.commit("revert: take T1 back out")
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "goal-2")
    assert main(START_GOAL) == 0


LEFTOVERS = {
    "a deleted test": ({"tests/test_app.py": None}, "tests/test_app.py"),
    "a weakened test": ({"tests/test_app.py": WEAK_TEST}, None),
    "another file of the spec folder": ({"docs/specs/todo/demo/overview.md": "# Demo\n"}, None),
    "another spec's plan": ({"docs/specs/todo/other/implementation-plan.md": "| T1 | Pending | - | - |\n"}, None),
    "an assumptions.md outside the spec folder": ({"tests/assumptions.md": "expected output\n"}, None),
    "a plan one folder below the spec's": ({"docs/specs/todo/demo/review/implementation-plan.md": "x\n"}, None),
}


@pytest.mark.parametrize("left", LEFTOVERS)
@pytest.mark.parametrize("spec", ["demo", "other"])
def test_a_revert_that_restores_the_code_and_leaves_another_change_of_the_ticket_keeps_the_refusal(
    git_repo, capsys, monkeypatch, left, spec
):
    changes, scanned = LEFTOVERS[left]
    sha = _done(git_repo, monkeypatch, "T1", {"src/one.py": "ONE = 1\n"} | changes, assumption=True)
    _done(git_repo, monkeypatch, "T2", {"src/two.py": "TWO = 2\n"}, assumption=True)
    _owner_takes_t1_back(git_repo, monkeypatch, capsys, {"src/one.py": None})
    assert main(["marker", "start", spec, "T1", "--mode", "goal"]) == 1
    assert capsys.readouterr().err == _already(sha)
    assert marker.read(git_repo.root) is None
    if scanned:  # the scan of the ticket still sees a deleted test: no new start SHA was written
        assert main(["tamper-scan", "--ticket", "T1"]) == 1
        flags = [r for r in evidence.records(git_repo.root, "T1") if r["event"] == "tamper_scan"][-1]["flags"]
        assert {f["file"] for f in flags} == {scanned}


CONFIG = ".claude/workflow-config.json"
X_FILES = {"guard": {"testPatterns": ["docs/specs/todo/x/*", "tests/*"]}}
# name: (files at the outset, the spec the ticket runs under, the file its commit deletes, what happens before the
# restart, the spec the restart names)
SCANNED = {
    "a test the committed patterns put at the assumptions path of the ticket's spec": (
        {CONFIG: json.dumps(X_FILES), "docs/specs/todo/x/assumptions.md": "a test\n"},
        "x",
        "docs/specs/todo/x/assumptions.md",
        None,
        "x",
    ),
    "the same test after an untracked config drops the pattern": (
        {".gitignore": ".claude/\n", CONFIG: json.dumps(X_FILES), "docs/specs/todo/x/assumptions.md": "a test\n"},
        "x",
        "docs/specs/todo/x/assumptions.md",
        {CONFIG: json.dumps({})},
        "x",
    ),
    "a test at the path only the spec the caller names would leave out": (
        {CONFIG: json.dumps(X_FILES), "docs/specs/todo/x/assumptions.md": "a test\n"},
        "demo",
        "docs/specs/todo/x/assumptions.md",
        None,
        "x",
    ),
    "a test at that path when the start record names no spec": (
        {CONFIG: json.dumps(X_FILES), "docs/specs/todo/x/assumptions.md": "a test\n"},
        "demo",
        "docs/specs/todo/x/assumptions.md",
        "strip the spec from the record",
        "x",
    ),
    "a file under tests once an untracked config points the specs root there": (
        {".gitignore": ".claude/\n", "tests/todo/demo/assumptions.md": "expected output\n"},
        "demo",
        "tests/todo/demo/assumptions.md",
        {CONFIG: json.dumps({"specsRoot": "tests"})},
        "demo",
    ),
    "a file named like the plan in a project that keeps its specs under tests": (
        {CONFIG: json.dumps({"specsRoot": "tests"}), "tests/completed/demo/implementation-plan.md": "a fixture\n"},
        "demo",
        "tests/completed/demo/implementation-plan.md",
        None,
        "demo",
    ),
    "a golden file once an untracked config points the specs root at its folder": (
        {".gitignore": ".claude/\n", "app/golden/todo/demo/assumptions.md": "expected output\n"},
        "demo",
        "app/golden/todo/demo/assumptions.md",
        {CONFIG: json.dumps({"specsRoot": "app/golden"})},
        "demo",
    ),
}


@pytest.mark.parametrize("case", SCANNED)
def test_a_file_the_scan_reads_as_a_test_or_snapshot_is_never_left_out_of_the_revert_rule(
    git_repo, capsys, monkeypatch, case
):
    outset, ran_under, deleted, then, named = SCANNED[case]
    _apply(git_repo, outset)
    git_repo.commit("chore: the project as the ticket finds it")
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "goal-1")
    assert main(["marker", "start", ran_under, "T1", "--mode", "goal"]) == 0
    (git_repo.root / deleted).unlink()
    sha = git_repo.commit("fix(app): tidy\n\nTicket: T1")
    assert main(["marker", "clear"]) == 0
    if isinstance(then, dict):
        _apply(git_repo, then)
    elif then:
        log = evidence.path(git_repo.root, "T1")
        records = [json.loads(line) for line in log.read_text().splitlines()]
        log.write_text("".join(json.dumps({k: v for k, v in r.items() if k != "spec"}) + "\n" for r in records))
    capsys.readouterr()
    assert main(["marker", "start", named, "T1", "--mode", "goal"]) == 1
    assert capsys.readouterr().err == _already(sha)
    assert marker.read(git_repo.root) is None
