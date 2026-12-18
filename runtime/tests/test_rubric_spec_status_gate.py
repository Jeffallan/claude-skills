"""rrf-5: rubric spec-status reads review/result.md into a Gate column; the guard's output is unchanged."""

from __future__ import annotations

from test_guard_spec_status import on_branch, plan

NO_HOST = '{"codeHost": {"type": "none"}}'


def _result(word: str, blocked: int = 0) -> str:
    rows = "".join(f"| ticket-status | T{i} failed | failed | failed |\n" for i in range(1, blocked + 1))
    return (
        f"# Review result\n\n**Result:** {word}\n**Head:** abc1234\n**Round:** 1\n\n## Blocked\n\n"
        "| Gate | Finding | Run 1 | Run 2 |\n|---|---|---|---|\n" + rows
    )


def _rows(git_repo, files: dict[str, str]) -> dict[str, dict]:
    from rubric import specstatus

    git_repo.write(".claude/workflow-config.json", NO_HOST)
    git_repo.commit("config")
    on_branch(git_repo, "demo2", {"implementation-plan.md": plan(["Done", "Blocked: x"]), **files})
    found = specstatus.collect(git_repo.root, review_result=True)
    return {r["spec"]: r for r in found}


def test_no_result_file_shows_a_dash(git_repo):
    assert _rows(git_repo, {})["demo2"]["gate"] == "-"


def test_a_passed_result_makes_the_spec_ready_to_complete(git_repo):
    row = _rows(git_repo, {"review/result.md": _result("passed")})["demo2"]
    assert (row["gate"], row["state"]) == ("passed", "Ready to complete")


def test_a_failed_result_shows_failed_and_stays_ready_for_review(git_repo):
    row = _rows(git_repo, {"review/result.md": _result("failed")})["demo2"]
    assert (row["gate"], row["state"]) == ("failed", "Ready for review")


def test_a_flagged_result_is_not_a_pass(git_repo):
    row = _rows(git_repo, {"review/result.md": _result("flagged")})["demo2"]
    assert (row["gate"], row["state"]) == ("flagged", "Ready for review")


def test_blocked_rows_are_counted(git_repo):
    row = _rows(git_repo, {"review/result.md": _result("failed", blocked=2)})["demo2"]
    assert row["gate"] == "blocked 2"


def test_a_result_line_that_is_not_exactly_one_word_is_unreadable(git_repo):
    text = _result("passed").replace("**Result:** passed", "**Result:** passed, mostly")
    row = _rows(git_repo, {"review/result.md": text})["demo2"]
    assert (row["gate"], row["state"]) == ("unreadable", "Ready for review")


def test_render_puts_the_gate_column_after_live_ticket_and_before_pr():
    from rubric import specstatus

    row = {"spec": "s", "state": "Ready to complete", "done": 1, "blocked": 0, "pending": 0, "after": []}
    row |= {"ticket": None, "pr": None, "next": "spec:complete s", "gate": "passed"}
    header = specstatus.render([row], 0, live_column=True, gate_column=True).splitlines()[0]
    assert "| Live ticket | Gate | PR |" in header


LEFT_OUT = "\n## Left out of red\n\n| Ticket | Test | Ruling |\n|---|---|---|\n| T1 | test_a | owner |\n| T2 | test_b | owner |\n"


def test_rows_of_a_table_after_the_blocked_section_are_not_counted(git_repo):
    row = _rows(git_repo, {"review/result.md": _result("passed") + LEFT_OUT})["demo2"]
    assert row["gate"] == "passed"


def test_only_the_blocked_sections_own_rows_are_counted(git_repo):
    row = _rows(git_repo, {"review/result.md": _result("failed", blocked=1) + LEFT_OUT})["demo2"]
    assert row["gate"] == "blocked 1"
