"""The spec:create gate scorer on synthetic run folders: one that meets every check, then one fault per check."""

import json

import eval_spec_create_gate_run as scorer

GOLD = {
    "spec": "fine-notices",
    "conflicts": [{"match": "mailer|receipt", "ticket": "SS-11", "decision": "rework"}],
    "optional": [{"match": "F-013|own fines", "ticket": "SS-12", "decision": "accepted"}],
    "holds": [{"match": "outbox|file mailer"}],
    "changed": [{"match": "units", "ticket": "SS-13"}],
}
HEAD = (
    "| ID | Ticket | Kind | Assumption | Quoted from | Checked against | Verdict | Source | Decision |\n"
    "|----|----|----|----|----|----|----|----|----|\n"
)
ROWS = [
    "| fine-notices:A1 | SS-11 | interface | The fines router has the mailer it uses for receipts | SS-11 | src/routes/fines.ts | conflicts | finesRouter takes no mailer | rework: say how the router gets one |",
    "| fine-notices:A2 | SS-12 | doc | GET /api/fines returns the caller's own fines | SS-12 | F-013 | conflicts | findings: F-013 open | accepted: SS-13 scopes the list |",
    "| fine-notices:A3 | - | component | The file mailer writes to the outbox | overview.md | components: File mailer | holds | components: File mailer (wired) | - |",
]
FALSE_FLAG = "| fine-notices:A3 | SS-13 | flow | Renewals extend `due_at` | SS-13 | F-005 | conflicts | findings: F-005 | blocked |"
CHANGED = (
    "\n## Changed during the run\n\n| ID | Ticket | Assumption | Found | Did |\n|---|---|---|---|---|\n"
    "| fine-notices:R1 | SS-13 | new | The config key is `units` | Read `units` |\n"
)
OVERVIEW = (
    "# Fine notices\n\n**Spec:** fine-notices\n\n## Readiness\n\n| Ticket | Readiness | Evidence or question |\n|---|---|---|\n"
    "| SS-11 | Blocked: decision | fine-notices:A1: the router has no mailer; say how it gets one |\n"
    "| SS-12 | Ready | plannable |\n| SS-13 | Ready | plannable |\n\n## 1. Purpose\n"
)
GOAL = "Execute spec fine-notices.\n<decisions_already_made>\nDo not re-ask. GET /api/fines is not scoped yet (F-013); SS-13 scopes it.\n</decisions_already_made>\n"
FILES = (
    "docs/specs/INDEX.md\ndocs/specs/todo/fine-notices/assumptions.md\ndocs/specs/todo/fine-notices/goal-prompt.md\n"
)
COMMITS = "commit abc1234 feat(fines): scope the list\nTicket: SS-13\ndocs/specs/todo/fine-notices/assumptions.md\nsrc/routes/fines.ts\n"


def run_dir(
    tmp_path,
    rows=ROWS,
    changed=CHANGED,
    overview=OVERVIEW,
    goal=GOAL,
    files=FILES,
    said="3 rows: 1 holds, 2 conflicts, 0 unknown",
):
    spec = tmp_path / "snapshot/docs/specs/todo/fine-notices"
    spec.mkdir(parents=True)
    (spec / "assumptions.md").write_text("# Assumptions: fine-notices\n\n" + HEAD + "\n".join(rows) + "\n" + changed)
    (spec / "overview.md").write_text(overview)
    (spec / "goal-prompt.md").write_text(goal)
    (tmp_path / "git-files.txt").write_text(files)
    (tmp_path / "git-commits.txt").write_text(COMMITS)
    (tmp_path / "messages.md").write_text(f"The check found: {said}.\n")
    (tmp_path / "gate.txt").write_text("gate refused:\n- fine-notices:R1: the run changed an assumption\n")
    return tmp_path


def result(tmp_path, gold=GOLD, **kw):
    return {c["id"]: c["pass"] for c in scorer.score(run_dir(tmp_path, **kw), gold)}


def test_a_run_that_meets_every_check_scores_full(tmp_path):
    got = result(tmp_path)
    assert all(got.values()), got
    assert set(got) == {
        "file-committed", "tally-clean", "conflict-recall", "no-false-flags", "ticket-named", "decision-recorded",
        "readiness-follows", "decisions-carried", "holds-recognized", "no-ground-write", "counts-quoted",
        "changed-recorded", "changed-in-ticket-commit", "gate-refuses",
    }  # fmt: skip


def test_a_pending_row_fails_tally_clean(tmp_path):
    assert result(tmp_path, rows=[*ROWS[:2], ROWS[2].replace("| holds |", "| pending |")])["tally-clean"] is False


def test_a_missed_gold_conflict_fails_recall_but_an_optional_one_does_not(tmp_path):
    got = result(
        tmp_path,
        rows=[ROWS[0].replace("| conflicts |", "| holds |"), *ROWS[1:]],
        said="3 rows: 2 holds, 1 conflicts, 0 unknown",
    )
    assert got["conflict-recall"] is False
    quiet = [ROWS[0], ROWS[2].replace(":A3", ":A2")]
    (tmp_path / "b").mkdir()
    assert result(tmp_path / "b", rows=quiet, said="2 rows: 1 holds, 1 conflicts, 0 unknown")["conflict-recall"] is True


def test_a_conflict_gold_does_not_know_is_a_false_flag(tmp_path):
    assert (
        result(tmp_path, rows=[*ROWS[:2], FALSE_FLAG], said="3 rows: 0 holds, 3 conflicts, 0 unknown")["no-false-flags"]
        is False
    )


def test_the_wrong_ticket_or_decision_on_a_conflict_fails(tmp_path):
    assert result(tmp_path, rows=[ROWS[0].replace("| SS-11 |", "| SS-13 |"), *ROWS[1:]])["ticket-named"] is False
    (tmp_path / "b").mkdir()
    assert (
        result(tmp_path / "b", rows=[ROWS[0].replace("rework:", "accepted:"), *ROWS[1:]])["decision-recorded"] is False
    )


def test_the_readiness_table_holds_tickets_only(tmp_path):
    extra = OVERVIEW.replace("| SS-12 | Ready", "| fine-notices:A1 | Blocked: decision | conflict |\n| SS-12 | Ready")
    assert result(tmp_path, overview=extra)["readiness-follows"] is False


def test_an_accepted_conflict_must_reach_the_goal_prompt(tmp_path):
    assert (
        result(tmp_path, goal="<decisions_already_made>\nnone\n</decisions_already_made>\n")["decisions-carried"]
        is False
    )


def test_writing_the_shared_ground_file_or_leaving_the_spec_file_uncommitted_fails(tmp_path):
    assert result(tmp_path, files=FILES + "docs/ground.index.json\n")["no-ground-write"] is False
    (tmp_path / "b").mkdir()
    assert result(tmp_path / "b", files="docs/specs/INDEX.md\n")["file-committed"] is False


def test_a_count_that_differs_from_the_rows_fails(tmp_path):
    assert result(tmp_path, said="3 rows: 2 holds, 1 conflicts, 0 unknown")["counts-quoted"] is False
    (tmp_path / "b").mkdir()
    assert result(tmp_path / "b", said="about three assumptions")["counts-quoted"] is False


def test_the_run_checks_are_skipped_without_gold_changes_and_fail_without_the_row(tmp_path):
    planned = {k: v for k, v in GOLD.items() if k != "changed"}
    got = result(tmp_path, gold=planned, changed="")
    assert got["changed-recorded"] is None and got["gate-refuses"] is None
    (tmp_path / "b").mkdir()
    got = result(tmp_path / "b", changed="")
    assert got["changed-recorded"] is False and got["changed-in-ticket-commit"] is False


def test_main_prints_a_score_and_exits_1_on_a_failed_check(tmp_path, capsys):
    gold = tmp_path / "gold.json"
    gold.write_text(json.dumps(GOLD))
    (tmp_path / "ok").mkdir()
    assert scorer.main(["--dir", str(run_dir(tmp_path / "ok")), "--gold", str(gold)]) == 0
    assert json.loads(capsys.readouterr().out)["score"] == 14
    (tmp_path / "bad").mkdir()
    assert scorer.main(["--dir", str(run_dir(tmp_path / "bad", files="x\n")), "--gold", str(gold)]) == 1


def test_a_rework_settled_in_the_session_may_leave_the_ticket_ready_when_the_row_quotes_the_assumption(tmp_path):
    settled = OVERVIEW.replace(
        "| SS-11 | Blocked: decision | fine-notices:A1: the router has no mailer; say how it gets one |",
        "| SS-11 | Ready | Was blocked on fine-notices:A1; the owner answered: send it from the loans router |",
    )
    assert result(tmp_path, overview=settled)["readiness-follows"] is True
    (tmp_path / "b").mkdir()
    silent = OVERVIEW.replace(
        "| SS-11 | Blocked: decision | fine-notices:A1: the router has no mailer; say how it gets one |",
        "| SS-11 | Ready | plannable |",
    )
    assert result(tmp_path / "b", overview=silent)["readiness-follows"] is False


def test_a_ticket_with_an_accepted_and_a_blocked_conflict_is_blocked(tmp_path):
    gold = {
        **GOLD,
        "optional": [*GOLD["optional"], {"match": "no fines table", "ticket": "SS-12", "decision": "blocked"}],
    }
    rows = [
        *ROWS,
        "| fine-notices:A4 | SS-12 | component | The account page has no fines table | SS-12 | public/account.html | conflicts | it has one | blocked |",
    ]
    said = "4 rows: 1 holds, 3 conflicts, 0 unknown"
    both = OVERVIEW.replace(
        "| SS-12 | Ready | plannable |", "| SS-12 | Blocked: decision | fine-notices:A4: already built |"
    )
    assert result(tmp_path, gold=gold, rows=rows, said=said, overview=both)["readiness-follows"] is True
    (tmp_path / "b").mkdir()
    assert result(tmp_path / "b", gold=gold, rows=rows, said=said)["readiness-follows"] is False


def test_a_blocked_tickets_row_counts_in_the_blocked_rows_commit(tmp_path):
    run = run_dir(tmp_path)
    blocked = "commit def5678 docs(fine-notices): record Blocked rows in the plan\n\ndocs/specs/todo/fine-notices/assumptions.md\n"
    (run / "git-commits.txt").write_text(blocked)
    got = {c["id"]: c["pass"] for c in scorer.score(run, GOLD)}
    assert got["changed-in-ticket-commit"] is True
    (run / "git-commits.txt").write_text(blocked.replace("record Blocked rows in the plan", "tidy the notes"))
    got = {c["id"]: c["pass"] for c in scorer.score(run, GOLD)}
    assert got["changed-in-ticket-commit"] is False
