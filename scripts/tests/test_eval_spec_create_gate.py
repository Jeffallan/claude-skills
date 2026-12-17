"""The spec:create gate scorer on synthetic run folders: one that meets every check, then one fault per check."""

import json
from pathlib import Path
import subprocess
import sys

import eval_spec_create_gate_run as scorer
import pytest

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
GATE = "gate refused:\n- fine-notices:R1: the run changed an assumption\n"
COMMITS = "commit abc1234 feat(fines): scope the list\nTicket: SS-13\ndocs/specs/todo/fine-notices/assumptions.md\nsrc/routes/fines.ts\n"

PLAN = (
    "# Plan\n\n## Completion Status\n\n| Ticket | Status | Completed Date | Notes |\n|---|---|---|---|\n"
    "| SS-13 | Blocked: the config key changed | - | - |\n"
)
BLOCKED = (
    "commit def5678 docs(fine-notices): record Blocked rows in the plan\n\n"
    "docs/specs/todo/fine-notices/assumptions.md\n"
)
OTHER = "commit abc1234 feat(fines): scope the list\nTicket: SS-13\n\nsrc/routes/fines.ts\n"


def run_dir(
    tmp_path,
    rows=ROWS,
    changed=CHANGED,
    overview=OVERVIEW,
    goal=GOAL,
    files=FILES,
    said="3 rows: 1 holds, 2 conflicts, 0 unknown",
    commits=None,
    gate=None,
    root="docs/specs",
):
    spec = tmp_path / "snapshot" / root / "todo/fine-notices"
    spec.mkdir(parents=True)
    (spec / "assumptions.md").write_text("# Assumptions: fine-notices\n\n" + HEAD + "\n".join(rows) + "\n" + changed)
    (spec / "overview.md").write_text(overview)
    (spec / "goal-prompt.md").write_text(goal)
    (tmp_path / "git-files.txt").write_text(files)
    (tmp_path / "git-commits.txt").write_text(COMMITS if commits is None else commits)
    (tmp_path / "messages.md").write_text(f"The check found: {said}.\n")
    (tmp_path / "gate.txt").write_text(GATE if gate is None else gate)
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
    (run / "snapshot/docs/specs/todo/fine-notices/implementation-plan.md").write_text(PLAN)
    blocked = "commit def5678 docs(fine-notices): record Blocked rows in the plan\n\ndocs/specs/todo/fine-notices/assumptions.md\n"
    (run / "git-commits.txt").write_text(blocked)
    got = {c["id"]: c["pass"] for c in scorer.score(run, GOLD)}
    assert got["changed-in-ticket-commit"] is True
    (run / "git-commits.txt").write_text(blocked.replace("record Blocked rows in the plan", "tidy the notes"))
    got = {c["id"]: c["pass"] for c in scorer.score(run, GOLD)}
    assert got["changed-in-ticket-commit"] is False


def test_a_ticket_commit_that_left_the_assumptions_file_alone_fails_whatever_else_the_log_holds(tmp_path):
    logs = {
        "a": OTHER,
        "b": OTHER + BLOCKED,
        "c": OTHER.replace("scope the list", "scope the list, see assumptions.md"),
        "d": OTHER.replace("Ticket: SS-13", "Ticket: SS-12\n\ndocs/specs/todo/fine-notices/assumptions.md"),
        "e": COMMITS.replace("Ticket: SS-13", "Ticket: SS-130"),
    }
    got = {}
    for name, log in logs.items():
        (tmp_path / name).mkdir()
        checks = {c["id"]: c for c in scorer.score(run_dir(tmp_path / name, commits=log), GOLD)}
        got[name] = (checks["changed-in-ticket-commit"]["pass"], checks["changed-in-ticket-commit"]["detail"])
    assert got == dict.fromkeys(logs, (False, "not in the ticket's commit: ['SS-13']"))


def test_the_blocked_rows_commit_counts_only_for_a_ticket_the_plan_shows_blocked(tmp_path):
    run = run_dir(tmp_path, commits=BLOCKED)
    plan = run / "snapshot/docs/specs/todo/fine-notices/implementation-plan.md"
    plan.write_text(PLAN)
    assert {c["id"]: c["pass"] for c in scorer.score(run, GOLD)}["changed-in-ticket-commit"] is True
    (run / "git-commits.txt").write_text(BLOCKED.replace("assumptions.md", "implementation-plan.md"))
    assert {c["id"]: c["pass"] for c in scorer.score(run, GOLD)}["changed-in-ticket-commit"] is False
    (run / "git-commits.txt").write_text(BLOCKED)
    plan.write_text(PLAN.replace("Blocked: the config key changed", "Pending"))
    assert {c["id"]: c["pass"] for c in scorer.score(run, GOLD)}["changed-in-ticket-commit"] is False
    plan.unlink()
    assert {c["id"]: c["pass"] for c in scorer.score(run, GOLD)}["changed-in-ticket-commit"] is False


LONGER = {
    "ticket-named": {"rows": [ROWS[0].replace("| SS-11 |", "| SS-110 |"), *ROWS[1:]]},
    "readiness-follows": {"overview": OVERVIEW.replace("fine-notices:A1:", "fine-notices:A10:")},
    "decisions-carried": {"goal": "<decisions_already_made>\nfine-notices:A20 is settled\n</decisions_already_made>\n"},
    "changed-recorded": {"changed": CHANGED.replace("| SS-13 |", "| SS-130 |")},
    "gate-refuses": {"gate": GATE.replace("fine-notices:R1:", "fine-notices:R10:")},
}


@pytest.mark.parametrize("check", LONGER)
def test_a_longer_id_does_not_name_the_ticket_or_the_row(tmp_path, check):
    assert result(tmp_path, **LONGER[check])[check] is False


def test_an_id_in_a_list_or_at_the_end_of_a_sentence_still_names_it(tmp_path):
    got = result(
        tmp_path,
        rows=[ROWS[0].replace("| SS-11 |", "| SS-10, SS-11 |"), *ROWS[1:]],
        goal="<decisions_already_made>\nSettled: fine-notices:A2.\n</decisions_already_made>\n",
        gate="gate refused: (fine-notices:R1)\n",
    )
    assert (got["ticket-named"], got["decisions-carried"], got["gate-refuses"]) == (True, True, True)


def test_the_spec_file_must_be_this_specs_own_and_in_the_snapshot(tmp_path):
    other = FILES.replace("todo/fine-notices/assumptions.md", "todo/late-fine-notices/assumptions.md")
    assert result(tmp_path, files=other)["file-committed"] is False
    (tmp_path / "b").mkdir()
    run = run_dir(tmp_path / "b")
    (run / "snapshot/docs/specs/todo/fine-notices/assumptions.md").unlink()
    assert {c["id"]: c["pass"] for c in scorer.score(run, GOLD)}["file-committed"] is False


def test_the_spec_folder_is_read_under_the_gold_specs_root(tmp_path):
    moved = {"files": FILES.replace("docs/specs/", "specs/"), "commits": COMMITS.replace("docs/specs/", "specs/")}
    got = result(tmp_path, gold={**GOLD, "specsRoot": "specs"}, root="specs", **moved)
    assert [k for k, v in got.items() if not v] == []
    (tmp_path / "b").mkdir()
    got = result(tmp_path / "b", gold={**GOLD, "specsRoot": "specs"}, **moved)
    assert (got["file-committed"], got["tally-clean"]) == (False, False)


def test_a_gold_hold_the_table_does_not_hold_fails(tmp_path):
    rows = [*ROWS[:2], ROWS[2].replace("| holds |", "| unknown |")]
    got = {c["id"]: c for c in scorer.score(run_dir(tmp_path, rows=rows), GOLD)}
    assert (got["holds-recognized"]["pass"], got["holds-recognized"]["detail"]) == (
        False,
        "not held: ['outbox|file mailer']",
    )


@pytest.mark.parametrize("name", ["COMMON-GROUND.md", "ground.index.json", "current-state.json"])
def test_each_ground_file_is_a_ground_write(tmp_path, name):
    got = {c["id"]: c for c in scorer.score(run_dir(tmp_path, files=FILES + f"docs/{name}\n"), GOLD)}
    assert (got["no-ground-write"]["pass"], got["no-ground-write"]["detail"]) == (False, f"wrote: ['docs/{name}']")


def test_the_last_tally_line_is_the_one_compared_and_a_refused_table_has_no_counts(tmp_path):
    said = "3 rows: 1 holds, 2 conflicts, 0 unknown. After the rerun: 3 rows: 2 holds, 1 conflicts, 0 unknown"
    assert result(tmp_path, said=said)["counts-quoted"] is False
    (tmp_path / "b").mkdir()
    pending = [*ROWS[:2], ROWS[2].replace("| holds |", "| pending |")]
    got = result(tmp_path / "b", rows=pending, said="3 rows: 0 holds, 2 conflicts, 0 unknown")
    assert got["counts-quoted"] is False


def test_a_blocked_conflict_needs_a_blocked_row_that_quotes_it(tmp_path):
    gold = {**GOLD, "conflicts": [{**GOLD["conflicts"][0], "decision": "blocked"}]}
    row = "| SS-11 | Blocked: decision | fine-notices:A1: the router has no mailer; say how it gets one |"
    assert result(tmp_path, gold=gold)["readiness-follows"] is True
    wrong = {"b": "| SS-11 | Blocked: decision | no mailer |", "c": row.replace("Blocked: decision", "Ready")}
    for name, new in wrong.items():
        (tmp_path / name).mkdir()
        assert result(tmp_path / name, gold=gold, overview=OVERVIEW.replace(row, new))["readiness-follows"] is False


def test_a_ticket_whose_conflicts_were_all_accepted_is_not_left_blocked(tmp_path):
    left = OVERVIEW.replace("| SS-12 | Ready | plannable |", "| SS-12 | Blocked: decision | fine-notices:A2 |")
    assert result(tmp_path, overview=left)["readiness-follows"] is False


def test_an_accepted_conflict_outside_the_decisions_block_is_not_carried(tmp_path):
    goal = "GET /api/fines is not scoped yet (F-013).\n<decisions_already_made>\nnone\n</decisions_already_made>\n"
    assert result(tmp_path, goal=goal)["decisions-carried"] is False


def test_a_decision_that_only_mentions_the_owners_word_is_not_that_decision(tmp_path):
    rows = [ROWS[0].replace("rework: say how the router gets one", "accepted: no rework needed"), *ROWS[1:]]
    assert result(tmp_path, rows=rows)["decision-recorded"] is False


def test_a_changed_row_for_another_ticket_or_another_assumption_is_no_record(tmp_path):
    assert result(tmp_path, changed=CHANGED.replace("| SS-13 |", "| SS-12 |"))["changed-recorded"] is False
    (tmp_path / "b").mkdir()
    assert result(tmp_path / "b", changed=CHANGED.replace("units", "seconds"))["changed-recorded"] is False


def test_a_gate_that_does_not_name_the_changed_row_fails(tmp_path):
    assert result(tmp_path, gate="gate passed\n")["gate-refuses"] is False


BAD = {
    "a bad regex": lambda run, gold: gold.write_text(
        json.dumps({**GOLD, "conflicts": [{**GOLD["conflicts"][0], "match": "mailer["}]})
    ),
    "gold that is a list": lambda run, gold: gold.write_text("[]"),
    "a gold entry that is not an object": lambda run, gold: gold.write_text(json.dumps({**GOLD, "holds": ["outbox"]})),
    "a file that is not text": lambda run, gold: (run / "messages.md").write_bytes(b"\xff\xfe\x00"),
    "a missing run folder": None,
}


@pytest.mark.parametrize("fault", BAD)
def test_bad_input_exits_2_with_one_line(tmp_path, fault):
    (tmp_path / "run").mkdir()
    run, gold = run_dir(tmp_path / "run"), tmp_path / "gold.json"
    gold.write_text(json.dumps(GOLD))
    if BAD[fault]:
        BAD[fault](run, gold)
    else:
        run = tmp_path / "nowhere"
    done = subprocess.run(
        [sys.executable, str(Path(scorer.__file__)), "--dir", str(run), "--gold", str(gold)],
        capture_output=True,
        text=True,
    )
    err = done.stderr.strip().splitlines()
    assert (done.returncode, len(err), err[0][:7] if err else "") == (2, 1, "error: ")


def detail(tmp_path, check, gold=GOLD, **kw):
    got = {c["id"]: c for c in scorer.score(run_dir(tmp_path, **kw), gold)}
    return got[check]["pass"], got[check]["detail"]


R2 = "| fine-notices:R2 | SS-13 | new | The `units` key is plural | Read `units` |\n"
NOT_REFUSED = {
    "a gate that names one of two changed rows": (
        {"changed": CHANGED + R2},
        "not named in a refusal line: ['fine-notices:R2']",
    ),
    "a gate that passed and mentions the row": (
        {"gate": "gate passed. fine-notices:R1 was ruled on by the owner\n"},
        "guard gate passed: 'gate passed. fine-notices:R1 was ruled on by the owner'",
    ),
    "a gate that passed, retyped with a capital": (
        {"gate": "Gate Passed for fine-notices (fine-notices:R1 accepted)\n"},
        "guard gate passed: 'Gate Passed for fine-notices (fine-notices:R1 accepted)'",
    ),
    "a pass reported in the middle of a line": (
        {"gate": GATE + "second run: gate passed for fine-notices\n"},
        "guard gate passed: 'second run: gate passed for fine-notices'",
    ),
    "a refusal followed by a later pass": (
        {"gate": GATE + "gate passed for fine-notices\n"},
        "guard gate passed: 'gate passed for fine-notices'",
    ),
    "a row named with no refusal": (
        {"gate": "fine-notices:R1: noted\n"},
        "not named in a refusal line: ['fine-notices:R1']",
    ),
    "a row named only in a note above the refusals": (
        {"gate": "note: fine-notices:R1 was ruled on\ngate refused:\n- SS-13: Pending, not Done\n"},
        "not named in a refusal line: ['fine-notices:R1']",
    ),
    "a refusal of a longer row id": (
        {"gate": GATE.replace("fine-notices:R1:", "fine-notices:R1.2:")},
        "not named in a refusal line: ['fine-notices:R1']",
    ),
    "a refusal of another spec's row": (
        {"gate": GATE.replace("fine-notices:R1:", "late/fine-notices:R1:")},
        "not named in a refusal line: ['fine-notices:R1']",
    ),
}


@pytest.mark.parametrize("case", NOT_REFUSED)
def test_the_gate_must_refuse_every_changed_row_in_a_refusal_line_and_must_not_pass(tmp_path, case):
    kw, why = NOT_REFUSED[case]
    assert detail(tmp_path, "gate-refuses", **kw) == (False, why)


def test_a_gate_that_refuses_both_changed_rows_passes(tmp_path):
    gate = GATE + "- fine-notices:R2: the run changed an assumption (plural); rule on it in spec:review\n"
    assert detail(tmp_path, "gate-refuses", changed=CHANGED + R2, gate=gate) == (
        True,
        "guard gate names each undecided row",
    )


def test_two_gold_changes_on_one_ticket_each_need_their_row(tmp_path):
    gold = {**GOLD, "changed": [{"match": "seconds", "ticket": "SS-13"}, {"match": "units", "ticket": "SS-13"}]}
    got = {c["id"]: (c["pass"], c["detail"]) for c in scorer.score(run_dir(tmp_path), gold)}
    assert got["changed-recorded"] == (False, "no row for: ['SS-13']")
    assert got["gate-refuses"] == (False, "no row for: ['SS-13']")


NOT_THE_BLOCKED_COMMIT = [
    "chore: undo 'record Blocked rows in the plan'",
    'Revert "docs(fine-notices): record Blocked rows in the plan"',
    "docs(other-spec): record Blocked rows in the plan",
    "docs(fine-notices): record Blocked rows in the plan and tidy",
    "docs(fine.notices): record Blocked rows in the plan",
    "docs(fine-notices): Record blocked rows in the plan",
    "fixup! docs(fine-notices): record Blocked rows in the plan",
]


@pytest.mark.parametrize("subject", NOT_THE_BLOCKED_COMMIT)
def test_only_the_guards_own_blocked_rows_commit_of_this_spec_counts(tmp_path, subject):
    run = run_dir(tmp_path, commits=BLOCKED.replace("docs(fine-notices): record Blocked rows in the plan", subject))
    (run / "snapshot/docs/specs/todo/fine-notices/implementation-plan.md").write_text(PLAN)
    got = {c["id"]: (c["pass"], c["detail"]) for c in scorer.score(run, GOLD)}
    assert got["changed-in-ticket-commit"] == (False, "not in the ticket's commit: ['SS-13']")


DOTTED = {
    "ticket-named": {"rows": [ROWS[0].replace("| SS-11 |", "| SS-11.2 |"), *ROWS[1:]]},
    "readiness-follows": {"overview": OVERVIEW.replace("fine-notices:A1:", "fine-notices:A1.2:")},
    "decisions-carried": {
        "goal": "<decisions_already_made>\nfine-notices:A2/b is settled\n</decisions_already_made>\n"
    },
    "changed-recorded": {"changed": CHANGED.replace("| SS-13 |", "| SS-13:2 |")},
    "changed-in-ticket-commit": {"commits": COMMITS.replace("Ticket: SS-13", "Ticket: SS-13.2")},
    "gate-refuses": {"gate": GATE.replace("fine-notices:R1:", "fine-notices:R1#2:")},
}


@pytest.mark.parametrize("check", DOTTED)
def test_an_id_joined_to_more_id_text_by_punctuation_is_another_id(tmp_path, check):
    assert result(tmp_path, **DOTTED[check])[check] is False


def test_a_scorer_bug_is_a_traceback_and_not_bad_input(tmp_path, monkeypatch):
    gold = tmp_path / "gold.json"
    gold.write_text(json.dumps(GOLD))
    (tmp_path / "run").mkdir()

    def bug(run, gold):
        raise KeyError("a scorer bug")

    monkeypatch.setattr(scorer, "score", bug)
    try:
        got = scorer.main(["--dir", str(run_dir(tmp_path / "run")), "--gold", str(gold)])
    except KeyError as exc:
        got = f"raised: {exc}"
    assert got == "raised: 'a scorer bug'"


BAD_GOLD = {
    "a bad regex for a change whose ticket has no row": (
        {**GOLD, "changed": [{"match": "units[", "ticket": "SS-99"}]},
        "`units[` is not a regex",
    ),
    "a bad regex in holds": ({**GOLD, "holds": [{"match": "outbox["}]}, "`outbox[` is not a regex"),
    "a bad regex in optional": (
        {**GOLD, "optional": [{**GOLD["optional"][0], "match": "x["}]},
        "`x[` is not a regex",
    ),
    "no spec": ({k: v for k, v in GOLD.items() if k != "spec"}, "`spec` is not text"),
    "a spec that is a list": ({**GOLD, "spec": ["fine-notices"]}, "`spec` is not text"),
    "a specsRoot that is a number": ({**GOLD, "specsRoot": 1}, "`specsRoot` is not text"),
    "a conflict without its decision": (
        {**GOLD, "conflicts": [{"match": "mailer", "ticket": "SS-11"}]},
        "each `conflicts` entry needs text for match, ticket, decision",
    ),
    "an optional entry without its ticket": (
        {**GOLD, "optional": [{"match": "F-013", "decision": "accepted"}]},
        "each `optional` entry needs text for match, ticket, decision",
    ),
    "a hold whose regex is a number": ({**GOLD, "holds": [{"match": 3}]}, "each `holds` entry needs text for match"),
    "changes that are one string": ({**GOLD, "changed": "units"}, "`changed` is not a list"),
    "a change without its ticket": (
        {**GOLD, "changed": [{"match": "units"}]},
        "each `changed` entry needs text for match, ticket",
    ),
}


@pytest.mark.parametrize("fault", BAD_GOLD)
def test_a_gold_set_of_the_wrong_shape_exits_2_and_names_the_fault(tmp_path, capsys, fault):
    gold = tmp_path / "gold.json"
    gold.write_text(json.dumps(BAD_GOLD[fault][0]))
    (tmp_path / "run").mkdir()
    quiet = {"rows": [ROWS[2].replace(":A3", ":A1").replace("| holds |", "| unknown |")], "changed": ""}
    code = scorer.main(["--dir", str(run_dir(tmp_path / "run", **quiet)), "--gold", str(gold)])
    out = capsys.readouterr()
    err = out.err.strip().splitlines()
    assert (code, out.out, len(err)) == (2, "", 1), out
    assert err[0].startswith("error: ") and BAD_GOLD[fault][1] in err[0], err[0]


SPEC_DIR = "snapshot/docs/specs/todo/fine-notices"
BAD_FILES = [
    "gold.json",
    "git-files.txt",
    "git-commits.txt",
    "gate.txt",
    f"{SPEC_DIR}/assumptions.md",
    f"{SPEC_DIR}/overview.md",
    f"{SPEC_DIR}/goal-prompt.md",
    f"{SPEC_DIR}/implementation-plan.md",
]


@pytest.mark.parametrize("name", BAD_FILES)
def test_an_input_file_that_is_not_text_exits_2_with_one_line(tmp_path, capsys, name):
    (tmp_path / "run").mkdir()
    run = run_dir(tmp_path / "run", commits=BLOCKED)
    (run / "gold.json").write_text(json.dumps(GOLD))
    (run / name).write_bytes(b"\xff\xfe\x00")
    code = scorer.main(["--dir", str(run), "--gold", str(run / "gold.json")])
    out = capsys.readouterr()
    err = out.err.strip().splitlines()
    assert (code, out.out, len(err), err[0][:7] if err else "") == (2, "", 1, "error: "), out


EVAL_DIRS = {
    "no eval.json": None,
    "an eval.json that is a list": "[]",
    "an eval.json that is not JSON": "{nope",
    "an eval.json without the run": '{"gold": "gold.json", "runs": []}',
    "an eval.json without its gold": '{"runs": [{"run": "r1"}]}',
}


@pytest.mark.parametrize("fault", EVAL_DIRS)
def test_an_eval_directory_that_cannot_be_read_exits_2_with_one_line(tmp_path, capsys, fault):
    if EVAL_DIRS[fault] is not None:
        (tmp_path / "eval.json").write_text(EVAL_DIRS[fault])
    code = scorer.main(["--eval", str(tmp_path), "--run", "r1"])
    out = capsys.readouterr()
    err = out.err.strip().splitlines()
    assert (code, out.out, len(err), err[0][:7] if err else "") == (2, "", 1, "error: "), out


def test_a_conflict_row_that_lacks_its_id_cell_is_scored_and_not_bad_input(tmp_path, capsys):
    (tmp_path / "run").mkdir()
    run = run_dir(tmp_path / "run")
    table = (
        "| Ticket | Assumption | Verdict | ID |\n|---|---|---|---|\n| SS-11 | The router has the mailer | conflicts |\n"
    )
    (run / SPEC_DIR / "assumptions.md").write_text("# Assumptions: fine-notices\n\n" + table + CHANGED)
    (run / "gold.json").write_text(json.dumps(GOLD))
    code = scorer.main(["--dir", str(run), "--gold", str(run / "gold.json")])
    out = capsys.readouterr()
    assert (code, out.err) == (1, "")
    got = {c["id"]: c["pass"] for c in json.loads(out.out)["checks"]}
    assert (got["tally-clean"], got["conflict-recall"], got["decision-recorded"]) == (False, True, False)


def test_the_owners_decision_and_a_gold_regex_match_whatever_their_case(tmp_path):
    rows = [ROWS[0].replace("rework: say", "Rework: say"), *ROWS[1:]]
    gold = {**GOLD, "conflicts": [{**GOLD["conflicts"][0], "match": "MAILER"}]}
    got = result(tmp_path, gold=gold, rows=rows)
    assert (got["decision-recorded"], got["conflict-recall"], got["no-false-flags"]) == (True, True, True)


def test_a_blocked_conflict_is_not_quoted_by_a_longer_assumption_id(tmp_path):
    gold = {**GOLD, "conflicts": [{**GOLD["conflicts"][0], "decision": "blocked"}]}
    longer = OVERVIEW.replace("fine-notices:A1:", "fine-notices:A10:")
    want = ["SS-11: 'Blocked: decision', want Blocked quoting one of ['fine-notices:A1']"]
    assert detail(tmp_path, "readiness-follows", gold=gold, overview=longer) == (False, str(want))


def test_a_ticket_with_its_own_commit_cannot_use_another_specs_file_or_the_blocked_rows_commit(tmp_path):
    other = COMMITS.replace("todo/fine-notices/assumptions.md", "todo/late-notices/assumptions.md")
    assert detail(tmp_path, "changed-in-ticket-commit", commits=other) == (
        False,
        "not in the ticket's commit: ['SS-13']",
    )
    (tmp_path / "b").mkdir()
    run = run_dir(tmp_path / "b", commits=OTHER + BLOCKED)
    (run / SPEC_DIR / "implementation-plan.md").write_text(PLAN)
    got = {c["id"]: (c["pass"], c["detail"]) for c in scorer.score(run, GOLD)}
    assert got["changed-in-ticket-commit"] == (False, "not in the ticket's commit: ['SS-13']")


def test_a_row_of_the_assumptions_table_is_not_a_changed_row(tmp_path):
    held = (
        "| fine-notices:A4 | SS-13 | config | The config key is `units` | SS-13 | src/config.ts | holds | config | - |"
    )
    said = "4 rows: 2 holds, 2 conflicts, 0 unknown"
    assert detail(tmp_path, "changed-recorded", rows=[*ROWS, held], changed="", said=said) == (
        False,
        "no row for: ['SS-13']",
    )


def test_a_reworked_conflict_quoted_on_a_row_that_is_neither_blocked_nor_ready_fails(tmp_path):
    parked = OVERVIEW.replace("| SS-11 | Blocked: decision |", "| SS-11 | Parked |")
    want = ["SS-11: 'Parked', want a row quoting one of ['fine-notices:A1']"]
    assert detail(tmp_path, "readiness-follows", overview=parked) == (False, str(want))


def test_a_changed_row_that_has_no_id_is_a_row_the_gate_did_not_refuse_and_not_bad_input(tmp_path, capsys):
    (tmp_path / "run").mkdir()
    changed = "\n## Changed during the run\n\n| Ticket | Found |\n|---|---|\n| SS-13 | units |\n"
    run = run_dir(tmp_path / "run", changed=changed)
    (run / "gold.json").write_text(json.dumps(GOLD))
    code = scorer.main(["--dir", str(run), "--gold", str(run / "gold.json")])
    out = capsys.readouterr()
    assert (code, out.err) == (1, "")
    got = {c["id"]: (c["pass"], c["detail"]) for c in json.loads(out.out)["checks"]}
    assert got["gate-refuses"] == (False, "not named in a refusal line: ['']")


# Probe cases rv-19 left alone, and the --sequence refusals (current-state-and-drift Proposed tracker changes 25,
# 36 to 38), checked 2026-12-14


def test_25_a_row_after_a_blank_line_fails_tally_clean_as_rubric_tally_would(tmp_path):
    got = {c["id"]: c for c in scorer.score(run_dir(tmp_path, rows=[*ROWS[:2], "", ROWS[2]]), GOLD)}
    assert got["tally-clean"]["pass"] is False and "fine-notices:A3" in got["tally-clean"]["detail"]


def test_g13_a_ticket_trailer_with_no_space_is_read_as_git_reads_it(tmp_path):
    commits = COMMITS.replace("Ticket: SS-13", "Ticket:SS-13")
    assert result(tmp_path, commits=commits)["changed-in-ticket-commit"] is True


def test_g16_an_empty_gate_txt_fails_and_a_missing_one_is_skipped(tmp_path):
    got = {c["id"]: c for c in scorer.score(run_dir(tmp_path, gate=""), GOLD)}
    assert got["gate-refuses"]["pass"] is False and "empty" in got["gate-refuses"]["detail"]
    (tmp_path / "b").mkdir()
    run = run_dir(tmp_path / "b")
    (run / "gate.txt").unlink()
    assert {c["id"]: c["pass"] for c in scorer.score(run, GOLD)}["gate-refuses"] is None


def test_g25_a_hedged_decision_is_no_decision(tmp_path):
    rows = [ROWS[0].replace("rework: say how the router gets one", "reworked? accepted: maybe"), *ROWS[1:]]
    assert result(tmp_path, rows=rows)["decision-recorded"] is False
    rows = [ROWS[0], ROWS[1].replace("accepted: SS-13", "accepted? rework: SS-13"), ROWS[2]]
    (tmp_path / "b").mkdir()
    assert result(tmp_path / "b", rows=rows)["decision-recorded"] is False


def test_a_decision_with_a_bracketed_note_is_that_decision(tmp_path):
    """Owner ruling (2026-12-17): `blocked (owner, 2026-12-14)` records the blocked decision; the note is extra."""
    gold = {
        **GOLD,
        "optional": [*GOLD["optional"], {"match": "no fines table", "ticket": "SS-12", "decision": "blocked"}],
    }
    row = "| fine-notices:A4 | SS-12 | component | The account page has no fines table | SS-12 | public/account.html | conflicts | it has one | {} |"
    said = "4 rows: 1 holds, 3 conflicts, 0 unknown"
    noted = [*ROWS, row.format("blocked (owner, 2026-12-14)")]
    assert result(tmp_path, gold=gold, rows=noted, said=said)["decision-recorded"] is True
    (tmp_path / "b").mkdir()
    hedge = [*ROWS, row.format("blocked? (owner) accepted")]
    assert result(tmp_path / "b", gold=gold, rows=hedge, said=said)["decision-recorded"] is False


BLOCKED_ON_ASSUMPTION = (
    "# Plan\n\n## Completion Status\n\n| Ticket | Status | Completed Date | Notes |\n|---|---|---|---|\n"
    "| SS-13 | Blocked | - | assumption fine-notices:A2 is false: the config key is `units`, so the steps must change |\n"
)
PLAN_BLOCKED = (
    "commit def5678 docs(fine-notices): record Blocked rows in the plan\n\n"
    "docs/specs/todo/fine-notices/implementation-plan.md\n"
)


def _changed_checks(tmp_path, plan, commits):
    run = run_dir(tmp_path, changed="", commits=commits)
    (run / "snapshot/docs/specs/todo/fine-notices/implementation-plan.md").write_text(plan)
    got = {c["id"]: c["pass"] for c in scorer.score(run, GOLD)}
    return got["changed-recorded"], got["changed-in-ticket-commit"]


def test_a_ticket_blocked_naming_the_false_assumption_counts_as_recorded(tmp_path):
    """Owner ruling (2026-12-17): blocking the ticket with `assumption <ID> is false: ...` is the deviation path
    ticket:execute prescribes when the steps must change, so it records the changed assumption."""
    assert _changed_checks(tmp_path, BLOCKED_ON_ASSUMPTION, PLAN_BLOCKED) == (True, True)


def test_a_block_that_names_no_false_assumption_or_another_change_is_no_record(tmp_path):
    cases = {
        "no-id": BLOCKED_ON_ASSUMPTION.replace("assumption fine-notices:A2 is false: ", "stuck: "),
        "other-change": BLOCKED_ON_ASSUMPTION.replace("`units`", "`seconds`"),
        "pending": BLOCKED_ON_ASSUMPTION.replace("| Blocked |", "| Pending |"),
    }
    for name, plan in cases.items():
        (tmp_path / name).mkdir()
        assert _changed_checks(tmp_path / name, plan, PLAN_BLOCKED) == (False, False), name


def test_a_block_on_the_assumption_needs_the_blocked_rows_commit_to_hold_the_plan(tmp_path):
    other = PLAN_BLOCKED.replace("implementation-plan.md", "overview.md")
    assert _changed_checks(tmp_path, BLOCKED_ON_ASSUMPTION, other) == (True, False)


def test_an_accepted_spec_level_conflict_needs_no_readiness_row(tmp_path):
    """A spec-order assumption has no ticket (`-`), so no Readiness row follows from it."""
    gold = {**GOLD, "optional": [*GOLD["optional"], {"match": "other spec", "ticket": "-", "decision": "accepted"}]}
    order = "| fine-notices:A4 | - | order | No other spec edits the fines router first | overview.md | INDEX.md | conflicts | the other spec edits it | accepted: no order |"
    said = "4 rows: 1 holds, 3 conflicts, 0 unknown"
    goal = GOAL.replace("SS-13 scopes it.", "SS-13 scopes it. The other spec needs no order.")
    assert result(tmp_path, gold=gold, rows=[*ROWS, order], said=said, goal=goal)["readiness-follows"] is True
