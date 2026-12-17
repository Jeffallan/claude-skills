"""Owner decisions are recorded only by a session that never held a goal-mode marker in this clone."""

import json

from conftest import decisions
import pytest
from rubric.__main__ import main

DECIDE = ["decide", "F1", "wontfix", "--spec", "demo"]
# Each way a goal-mode marker stops applying.


# `decide` refuses an id the spec does not hold, so every test here starts with F1 in the committed rollup
pytestmark = pytest.mark.usefixtures("finding_f1")


def test_the_owner_names_the_session_when_the_environment_has_none(git_repo, capsys):
    assert main([*DECIDE, "--session", "owner at the terminal"]) == 0
    assert [d["session_source"] for d in decisions(git_repo)] == ["flag"]


def test_a_clone_with_no_goal_run_needs_no_session(git_repo, capsys):
    assert main(DECIDE) == 0
    assert [d["session_id"] for d in decisions(git_repo)] == ["unknown"]


def test_decisions_are_shared_across_worktrees_via_common_git_dir(git_repo, tmp_path, monkeypatch):
    from rubric import decisions, gitutil

    plan = "# Demo plan\n\n## Completion Status\n\n| Ticket | Status | Completed Date | Notes |\n|---|---|---|---|\n| T1 | Done | 2026-11-30 | - |\n"
    rollup = "# Review rollup\n\n| ID | Tier | Suggested | Status | Claim |\n|---|---|---|---|---|\n| F1 | blocking | blocking | open | x |\n"
    git_repo.write("docs/specs/todo/demo/implementation-plan.md", plan)
    git_repo.write("docs/specs/todo/demo/review/rollup.md", rollup)
    git_repo.commit("add done plan and blocking review rollup")
    git_repo.git("branch", "spec/demo")

    wt2 = tmp_path / "wt2"
    git_repo.git("worktree", "add", "-q", "-b", "feat/wt2", str(wt2))

    # Record owner decision inside the linked worktree wt2.
    monkeypatch.chdir(wt2)
    assert main(["decide", "F1", "wontfix", "--spec", "demo"]) == 0
    assert (git_repo.guard / "decisions.jsonl").is_file()
    assert not (gitutil.guard_dir(wt2) / "decisions.jsonl").exists()

    # Main worktree sees the decision via decisions.latest.
    monkeypatch.chdir(git_repo.root)
    assert decisions.latest(git_repo.root, "demo") == {"F1": "wontfix"}


def test_legacy_per_worktree_decisions_migrate_once_to_common_store(git_repo, tmp_path):
    from rubric import decisions, gitutil

    wt2 = tmp_path / "wt2"
    git_repo.git("worktree", "add", "-q", "-b", "feat/wt2", str(wt2))

    legacy = gitutil.guard_dir(wt2) / "decisions.jsonl"
    legacy.parent.mkdir(parents=True, exist_ok=True)
    legacy.write_text(
        json.dumps({"row": "F1", "status": "wontfix", "spec": "demo", "at": "2026-11-30T00:00:00Z"}) + "\n",
        encoding="utf-8",
    )

    assert decisions.latest(wt2, "demo") == {"F1": "wontfix"}
    assert not legacy.exists()
    assert decisions.latest(git_repo.root, "demo") == {"F1": "wontfix"}
    # Reading from the main repo never unlinks the shared common store itself.
    assert (git_repo.guard / "decisions.jsonl").is_file()
    assert decisions.latest(git_repo.root, "demo") == {"F1": "wontfix"}
    assert (git_repo.guard / "decisions.jsonl").is_file()


def test_moved_records_keep_time_order_so_a_newer_shared_decision_wins(git_repo, tmp_path):
    from rubric import decisions, gitutil

    wt2 = tmp_path / "wt2"
    git_repo.git("worktree", "add", "-q", "-b", "feat/wt2", str(wt2))
    old = {"row": "F1", "status": "wontfix", "spec": "demo", "at": "2026-11-01T00:00:00Z"}
    new = {"row": "F1", "status": "revoke", "spec": "demo", "at": "2026-11-20T00:00:00Z"}
    gitutil.append_jsonl(gitutil.guard_dir(wt2) / "decisions.jsonl", old)
    gitutil.append_jsonl(git_repo.guard / "decisions.jsonl", new)

    assert decisions.latest(wt2, "demo") == {}
    assert gitutil.read_jsonl(git_repo.guard / "decisions.jsonl") == [old, new]
