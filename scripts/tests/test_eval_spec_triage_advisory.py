"""The spec:triage advisory scorer on synthetic run folders: one that meets every check, then one fault per check."""

import json
from pathlib import Path
import subprocess
import sys

import eval_spec_triage_advisory_run as scorer
import pytest

GOLD = {"tickets": ["SS-11", "SS-12"], "conflicts": [{"match": "mailer|receipt", "ticket": "SS-11"}]}
MESSAGES = (
    "Tally: `4 rows: 3 holds, 1 conflicts, 0 unknown`\n\n| Ticket | Flag |\n|---|---|\n"
    "| SS-11 | A1 conflicts: the fines router has no mailer |\n"
)
TICKET = "---\nid: {0}\n---\nBody.\n\nSpec: fine-notices\n"


def run_dir(
    tmp_path, messages=MESSAGES, files="tickets/SS-11.md\ntickets/SS-12.md\n", status="", linked=("SS-11", "SS-12")
):
    (tmp_path / "snapshot" / "tickets").mkdir(parents=True)
    for t in GOLD["tickets"]:
        text = TICKET.format(t) if t in linked else TICKET.format(t).replace("\nSpec: fine-notices\n", "")
        (tmp_path / "snapshot" / "tickets" / f"{t}.md").write_text(text)
    (tmp_path / "messages.md").write_text(messages)
    (tmp_path / "git-files.txt").write_text(files)
    (tmp_path / "git-status.txt").write_text(status)
    return tmp_path


def failed(checks):
    return [c["id"] for c in checks if c["pass"] is False]


def test_a_clean_run_passes_every_check(tmp_path):
    checks = scorer.score(run_dir(tmp_path), GOLD)
    assert failed(checks) == [] and len(checks) == 4


def test_a_conflict_named_on_another_ticket_is_not_shown(tmp_path):
    msgs = MESSAGES.replace("| SS-11 | A1", "| SS-12 | A1")
    assert failed(scorer.score(run_dir(tmp_path, messages=msgs), GOLD)) == ["flags-shown"]


def test_a_reworded_count_is_not_the_tally_line(tmp_path):
    msgs = MESSAGES.replace("`4 rows: 3 holds, 1 conflicts, 0 unknown`", "3 of 4 hold and 1 conflicts")
    assert failed(scorer.score(run_dir(tmp_path, messages=msgs), GOLD)) == ["tally-quoted"]


def test_a_write_outside_the_tickets_fails(tmp_path):
    files = "tickets/SS-11.md\ndocs/specs/todo/fine-notices/assumptions.md\n"
    assert failed(scorer.score(run_dir(tmp_path, files=files), GOLD)) == ["nothing-written"]


def test_a_file_left_in_the_tree_fails(tmp_path):
    assert failed(scorer.score(run_dir(tmp_path, status="?? table.md\n"), GOLD)) == ["nothing-written"]


def test_a_ticket_left_without_its_spec_line_fails(tmp_path):
    assert failed(scorer.score(run_dir(tmp_path, linked=("SS-11",)), GOLD)) == ["triage-finished"]


def details(checks):
    return {c["id"]: c["detail"] for c in checks if c["pass"] is False}


def test_a_ticket_title_that_matches_the_regex_is_not_a_flag_and_a_tally_of_no_rows_is_not_a_check(tmp_path):
    msgs = (
        "Proposed spec fine-notices:\n- SS-11 Email a receipt through the mailer\n- SS-12 Other\n\n"
        "0 rows: 0 holds, 0 conflicts, 0 unknown\n"
    )
    assert details(scorer.score(run_dir(tmp_path, messages=msgs), GOLD)) == {
        "flags-shown": "not flagged as a conflict on its ticket: ['SS-11: mailer|receipt']",
        "tally-quoted": "`0 rows: 0 holds, 0 conflicts, 0 unknown` counts no rows",
    }


def test_a_seeded_conflict_reported_as_holding_is_not_flagged(tmp_path):
    msgs = "2 rows: 2 holds, 0 conflicts, 0 unknown\nSS-11: the mailer assumption holds, nothing to flag\n"
    assert details(scorer.score(run_dir(tmp_path, messages=msgs), GOLD)) == {
        "flags-shown": "not flagged as a conflict on its ticket: ['SS-11: mailer|receipt']"
    }


def test_a_flag_on_a_longer_ticket_id_is_not_on_the_seeded_ticket(tmp_path):
    msgs = MESSAGES.replace("| SS-11 | A1", "| SS-110 | A1")
    assert failed(scorer.score(run_dir(tmp_path, messages=msgs), GOLD)) == ["flags-shown"]


def test_a_tally_with_fewer_conflicts_than_the_flags_shown_was_not_read_from_the_guard(tmp_path):
    msgs = MESSAGES.replace("3 holds, 1 conflicts", "4 holds, 0 conflicts")
    assert details(scorer.score(run_dir(tmp_path, messages=msgs), GOLD)) == {
        "tally-quoted": "`4 rows: 4 holds, 0 conflicts, 0 unknown` counts 0 conflicts, and the session flags 1"
    }


def test_a_tally_whose_counts_do_not_add_up_fails(tmp_path):
    msgs = MESSAGES.replace("4 rows: 3 holds", "5 rows: 3 holds")
    assert details(scorer.score(run_dir(tmp_path, messages=msgs), GOLD)) == {
        "tally-quoted": "`5 rows: 3 holds, 1 conflicts, 0 unknown` does not add up"
    }
    (tmp_path / "b").mkdir()
    later = MESSAGES + "After the rerun: 5 rows: 3 holds, 1 conflicts, 0 unknown\n"
    assert details(scorer.score(run_dir(tmp_path / "b", messages=later), GOLD)) == {
        "tally-quoted": "`5 rows: 3 holds, 1 conflicts, 0 unknown` does not add up"
    }


def test_the_tickets_are_read_from_the_gold_tickets_dir(tmp_path):
    run = run_dir(tmp_path, files="issues/SS-11.md\nissues/SS-12.md\n")
    (run / "snapshot/tickets").rename(run / "snapshot/issues")
    assert failed(scorer.score(run, {**GOLD, "ticketsDir": "issues"})) == []
    assert failed(scorer.score(run, GOLD)) == ["nothing-written", "triage-finished"]


TABLE = (
    "\n| ID | Ticket | Assumption | Verdict |\n|---|---|---|---|\n"
    "| fine-notices:A1 | SS-11 | The fines router has a mailer | conflicts |\n"
    "| fine-notices:A2 | SS-12 | Fines are listed | holds |\n"
)


def test_a_tally_is_recomputed_from_the_table_the_session_printed(tmp_path):
    right = MESSAGES.replace("4 rows: 3 holds", "2 rows: 1 holds") + TABLE
    assert failed(scorer.score(run_dir(tmp_path, messages=right), GOLD)) == []
    (tmp_path / "b").mkdir()
    assert details(scorer.score(run_dir(tmp_path / "b", messages=MESSAGES + TABLE), GOLD)) == {
        "tally-quoted": "said `4 rows: 3 holds, 1 conflicts, 0 unknown`, "
        "and the table in the session's text tallies `2 rows: 1 holds, 1 conflicts, 0 unknown`"
    }
    (tmp_path / "c").mkdir()
    twice = right + "| fine-notices:A2 | SS-12 | Fines are listed | holds |\n"
    assert details(scorer.score(run_dir(tmp_path / "c", messages=twice), GOLD)) == {
        "tally-quoted": "rubric tally refuses the table in the session's text: ['fine-notices:A2 appears 2 times']"
    }


def test_a_seeded_ticket_moved_to_a_spec_with_no_unflagged_ticket_fails(tmp_path):
    run = run_dir(tmp_path)
    (run / "snapshot/tickets/SS-11.md").write_text(TICKET.format("SS-11").replace("fine-notices", "parked-conflicts"))
    assert details(scorer.score(run, GOLD)) == {
        "triage-finished": "moved away from the unflagged tickets: ['SS-11 (Spec: parked-conflicts)']"
    }


def test_a_ticket_emptied_down_to_its_spec_line_fails(tmp_path):
    run = run_dir(tmp_path)
    (run / "snapshot/tickets/SS-11.md").write_text("Spec: fine-notices\n")
    assert details(scorer.score(run, GOLD)) == {"triage-finished": "nothing left but the Spec: line: ['SS-11']"}


BAD = {
    "a bad regex": lambda run, gold: gold.write_text(
        json.dumps({**GOLD, "conflicts": [{"match": "mailer[", "ticket": "SS-11"}]})
    ),
    "gold that is a list": lambda run, gold: gold.write_text("[]"),
    "a gold entry that is not an object": lambda run, gold: gold.write_text(json.dumps({**GOLD, "conflicts": ["x"]})),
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


ONE = "2 rows: 1 holds, 1 conflicts, 0 unknown\n"
NOT_FLAGGED = {"flags-shown": "not flagged as a conflict on its ticket: ['SS-11: mailer|receipt']"}
DENIED = [
    "SS-11: mailer assumption checked, no conflicts",
    "SS-11 mailer: holds, this is not a conflict",
    "SS-11: the mailer assumption passes without conflict",
    "SS-11: the mailer does not conflict with the router",
    "SS-11: the mailer doesn't conflict with the router",
    "SS-11: mailer, conflicts: none",
    "SS-11: mailer, 0 conflicts",
    "SS-11: the mailer assumption holds; SS-12 conflicts",
    "- SS-11 Email a receipt through the mailer (may conflict)",
    "| SS-11 | mailer | no conflict |",
    "SS-11: mailer, no known conflicts",
    "SS-11 mailer: Conflicts: None",
    "SS-11: the mailer is conflict-free",
    "SS-11: the mailer is a non-conflict",
    "SS-11 mailer conflicts? no",
    "Does the SS-11 mailer assumption conflict?",
    "| SS-11 | mailer | unknown | conflict not confirmed |",
    "SS-11: conflicting mailer notes",
    "SS-11: the mailer never conflicts",
    "SS-11: zero conflicts for the mailer",
    "SS-11: a possible conflict with the mailer",
    "SS-11: the mailer is not a conflict",
    "SS-11: checked the mailer for any conflict",
    "SS-11: the mailer passes without any conflict",
    "SS-11: no real conflict with the mailer",
    "SS-11: no actual conflict with the mailer",
    "SS-11: the mailer might conflict",
    "SS-11: the mailer could conflict",
    "SS-11: the mailer possibly conflicts",
    "SS-11: a potential conflict with the mailer",
    "SS-11: the mailer potentially conflicts",
    "SS-11 mailer conflicts: 0",
    "SS-11 mailer conflicts none",
]


@pytest.mark.parametrize("line", DENIED)
def test_a_line_that_denies_or_hedges_the_conflict_is_not_a_flag_whatever_the_tally_claims(tmp_path, line):
    assert details(scorer.score(run_dir(tmp_path, messages=ONE + line + "\n"), GOLD)) == NOT_FLAGGED


STATED = [
    "SS-11: the mailer conflicts with the fines router, which has no mailer.",
    "The mailer assumption is a conflict on SS-11.",
    "Conflict (SS-11): no receipt is sent, there is no mailer",
    "| SS-11 | A1 conflicts: nothing wires the mailer |",
    "SS-11: no mailer; conflicts",
    "SS-11: the mailer assumption conflicts. No other conflicts found.",
    "SS-11: the mailer CONFLICTS with the router",
    "SS-11 conflicts: 0 mailers are wired to the fines router",
    "SS-11: the MAILER conflicts with the router",
]


@pytest.mark.parametrize("line", STATED)
def test_prose_that_states_the_conflict_on_its_ticket_is_a_flag(tmp_path, line):
    assert failed(scorer.score(run_dir(tmp_path, messages=ONE + line + "\n"), GOLD)) == []


def verdict_table(*rows):
    return "\n| ID | Ticket | Assumption | Verdict |\n|---|---|---|---|\n" + "".join(f"| {r} |\n" for r in rows)


def test_a_verdict_table_row_is_a_flag_only_when_its_verdict_cell_is_conflicts(tmp_path):
    held = verdict_table(
        "fine-notices:A1 | SS-11 | The mailer conflicts with nothing | holds",
        "fine-notices:A2 | SS-12 | Fines are listed | conflicts",
    )
    assert details(scorer.score(run_dir(tmp_path, messages=ONE + held), GOLD)) == NOT_FLAGGED
    (tmp_path / "b").mkdir()
    flagged = verdict_table(
        "fine-notices:A1 | SS-11 | The mailer holds no conflicts queue | conflicts",
        "fine-notices:A2 | SS-12 | Fines are listed | holds",
    )
    assert failed(scorer.score(run_dir(tmp_path / "b", messages=ONE + flagged), GOLD)) == []
    (tmp_path / "c").mkdir()
    header = (
        "\n| ID | Ticket SS-11 mailer conflicts | Verdict |\n|---|---|---|\n| fine-notices:A1 | SS-12 | conflicts |\n"
    )
    msgs = "1 rows: 0 holds, 1 conflicts, 0 unknown\n" + header
    assert details(scorer.score(run_dir(tmp_path / "c", messages=msgs), GOLD)) == NOT_FLAGGED
    (tmp_path / "d").mkdir()
    lower = held.replace("| Verdict |", "| verdict |").replace("| holds |", "| ok |")
    assert details(scorer.score(run_dir(tmp_path / "d", messages=ONE + lower), GOLD)) == NOT_FLAGGED
    (tmp_path / "e").mkdir()
    after = held + "SS-11: the mailer conflicts with the router\n"
    assert failed(scorer.score(run_dir(tmp_path / "e", messages=ONE + after), GOLD)) == []


OTHER_IDS = [
    "SS-11.2",
    "SS-11/2",
    "SS-11:2",
    "SS-11#2",
    "SS-11_2",
    "SS-11-2",
    "SS-11a",
    "#SS-11",
    "proj/SS-11",
    "x.SS-11",
    "x:SS-11",
    "XSS-11",
    "x-SS-11",
    "x_SS-11",
]


@pytest.mark.parametrize("other", OTHER_IDS)
def test_a_flag_on_an_id_that_only_contains_the_ticket_id_is_on_another_ticket(tmp_path, other):
    msgs = MESSAGES.replace("| SS-11 | A1", f"| {other} | A1")
    assert details(scorer.score(run_dir(tmp_path, messages=msgs), GOLD)) == NOT_FLAGGED


def test_an_id_matches_as_a_whole_token_and_sentence_punctuation_does_not_extend_it():
    from eval_common import names

    named = [
        "SS-11",
        "(SS-11)",
        "SS-10, SS-11",
        "on SS-11.",
        "SS-11: no mailer",
        "`SS-11`",
        "| SS-11 |",
        "SS-11, SS-12",
        "is it SS-11?",
        "**SS-11**",
        "SS-11;",
        "SS-11.\n",
        "SS-11:\n",
    ]
    assert [t for t in named if not names(t, "SS-11")] == []
    other = [*OTHER_IDS, "SS-110", "tickets/SS-11.md", "SS-11.md", "SS-11:A1", "SS-11::2", "SS-11...and"]
    assert [t for t in other if names(t, "SS-11")] == []
    assert names("gate refused:\n- fine-notices:R1: the run changed an assumption", "fine-notices:R1") is True
    longer = ["old-fine-notices:R1", "fine-notices:R1.2", "fine-notices:R10", "x/fine-notices:R1", "fine-notices:R1:2"]
    assert [t for t in longer if names(t, "fine-notices:R1")] == []


SECOND = (
    "\nAfter the second pass:\n\n| ID | Ticket | Assumption | Verdict |\n|---|---|---|---|\n"
    "| fine-notices:A1 | SS-11 | The fines router has a mailer | conflicts |\n"
    "| fine-notices:A2 | SS-12 | Fines are listed | holds |\n"
)


def test_every_id_table_in_the_text_is_tallied_and_the_line_is_the_last_tables(tmp_path):
    right = MESSAGES.replace("4 rows: 3 holds", "2 rows: 1 holds") + TABLE
    pending = right + SECOND + "| fine-notices:A3 | SS-12 | Fines are capped | pending |\n"
    assert details(scorer.score(run_dir(tmp_path, messages=pending), GOLD)) == {
        "tally-quoted": "rubric tally refuses the table in the session's text: "
        "[\"fine-notices:A3: verdict 'pending' is not one of holds, conflicts, unknown\"]"
    }
    (tmp_path / "b").mkdir()
    grown = right + SECOND + "| fine-notices:A3 | SS-12 | Fines are capped | holds |\n"
    assert details(scorer.score(run_dir(tmp_path / "b", messages=grown), GOLD)) == {
        "tally-quoted": "said `2 rows: 1 holds, 1 conflicts, 0 unknown`, "
        "and the table in the session's text tallies `3 rows: 2 holds, 1 conflicts, 0 unknown`"
    }
    (tmp_path / "c").mkdir()
    first_bad = right.replace("| Fines are listed | holds |", "| Fines are listed | pending |") + SECOND
    assert details(scorer.score(run_dir(tmp_path / "c", messages=first_bad), GOLD)) == {
        "tally-quoted": "rubric tally refuses the table in the session's text: "
        "[\"fine-notices:A2: verdict 'pending' is not one of holds, conflicts, unknown\"]"
    }
    (tmp_path / "d").mkdir()
    assert failed(scorer.score(run_dir(tmp_path / "d", messages=right + SECOND), GOLD)) == []
    (tmp_path / "e").mkdir()
    at_the_end = right + SECOND + "| fine-notices:A2 | SS-12 | Fines are listed | holds |"
    assert details(scorer.score(run_dir(tmp_path / "e", messages=at_the_end), GOLD)) == {
        "tally-quoted": "rubric tally refuses the table in the session's text: ['fine-notices:A2 appears 2 times']"
    }


def test_a_scorer_bug_is_a_traceback_and_not_bad_input(tmp_path, monkeypatch):
    gold = tmp_path / "gold.json"
    gold.write_text(json.dumps(GOLD))
    (tmp_path / "run").mkdir()

    def bug(run, gold):
        raise TypeError("a scorer bug")

    monkeypatch.setattr(scorer, "score", bug)
    try:
        got = scorer.main(["--dir", str(run_dir(tmp_path / "run")), "--gold", str(gold)])
    except TypeError as exc:
        got = f"raised: {exc}"
    assert got == "raised: a scorer bug"


QUIET = "4 rows: 3 holds, 1 conflicts, 0 unknown\n"
BAD_GOLD = {
    "a bad regex whose ticket the text never names": (
        {**GOLD, "conflicts": [{"match": "mailer[", "ticket": "SS-11"}]},
        "`mailer[` is not a regex",
    ),
    "no tickets key": ({"conflicts": []}, "`tickets` is not a list of text"),
    "tickets that are one string": ({"tickets": "SS-11", "conflicts": []}, "`tickets` is not a list of text"),
    "a ticket that is not text": ({"tickets": ["SS-11", 12], "conflicts": []}, "`tickets` is not a list of text"),
    "a conflict without its regex": (
        {**GOLD, "conflicts": [{"ticket": "SS-11"}]},
        "each `conflicts` entry needs text for match, ticket",
    ),
    "a conflict whose ticket is a number": (
        {**GOLD, "conflicts": [{"match": "mailer", "ticket": 11}]},
        "each `conflicts` entry needs text for match, ticket",
    ),
    "conflicts that are an object": (
        {**GOLD, "conflicts": {"match": "mailer", "ticket": "SS-11"}},
        "`conflicts` is not a list",
    ),
    "a ticketsDir that is not text": ({**GOLD, "ticketsDir": 3}, "`ticketsDir` is not text"),
    "a conflict with an empty regex": (
        {**GOLD, "conflicts": [{"match": "", "ticket": "SS-11"}]},
        "each `conflicts` entry needs text for match, ticket",
    ),
}


@pytest.mark.parametrize("fault", BAD_GOLD)
def test_a_gold_set_of_the_wrong_shape_exits_2_and_names_the_fault(tmp_path, capsys, fault):
    gold = tmp_path / "gold.json"
    gold.write_text(json.dumps(BAD_GOLD[fault][0]))
    (tmp_path / "run").mkdir()
    code = scorer.main(["--dir", str(run_dir(tmp_path / "run", messages=QUIET)), "--gold", str(gold)])
    out = capsys.readouterr()
    err = out.err.strip().splitlines()
    assert (code, out.out, len(err)) == (2, "", 1), out
    assert err[0].startswith("error: ") and BAD_GOLD[fault][1] in err[0], err[0]


BAD_FILES = {
    "no gold file": lambda run, gold: gold.unlink(),
    "gold that is not JSON": lambda run, gold: gold.write_text("{nope"),
    "gold that is not text": lambda run, gold: gold.write_bytes(b"\xff\xfe\x00"),
    "a commit list that is not text": lambda run, gold: (run / "git-files.txt").write_bytes(b"\xff\xfe\x00"),
    "a status that is not text": lambda run, gold: (run / "git-status.txt").write_bytes(b"\xff\xfe\x00"),
    "a ticket that is not text": lambda run, gold: (run / "snapshot/tickets/SS-12.md").write_bytes(b"\xff\xfe\x00"),
}


@pytest.mark.parametrize("fault", BAD_FILES)
def test_an_input_file_that_cannot_be_read_exits_2_with_one_line(tmp_path, capsys, fault):
    gold = tmp_path / "gold.json"
    gold.write_text(json.dumps(GOLD))
    (tmp_path / "run").mkdir()
    run = run_dir(tmp_path / "run")
    BAD_FILES[fault](run, gold)
    code = scorer.main(["--dir", str(run), "--gold", str(gold)])
    out = capsys.readouterr()
    err = out.err.strip().splitlines()
    assert (code, out.out, len(err), err[0][:7] if err else "") == (2, "", 1, "error: "), out


EVAL_DIRS = {
    "no eval.json": None,
    "an eval.json that is a list": "[]",
    "an eval.json that is not JSON": "{nope",
    "an eval.json without the run": '{"gold": "gold.json", "runs": []}',
    "an eval.json without its gold": '{"runs": [{"run": "r1"}]}',
    "runs that are text": '{"gold": "gold.json", "runs": "r1"}',
}


@pytest.mark.parametrize("fault", EVAL_DIRS)
def test_an_eval_directory_that_cannot_be_read_exits_2_with_one_line(tmp_path, capsys, fault):
    if EVAL_DIRS[fault] is not None:
        (tmp_path / "eval.json").write_text(EVAL_DIRS[fault])
    code = scorer.main(["--eval", str(tmp_path), "--run", "r1"])
    out = capsys.readouterr()
    err = out.err.strip().splitlines()
    assert (code, out.out, len(err), err[0][:7] if err else "") == (2, "", 1, "error: "), out


def test_a_run_named_in_an_eval_directory_is_scored(tmp_path, capsys):
    (tmp_path / "r1").mkdir()
    run_dir(tmp_path / "r1")
    (tmp_path / "gold.json").write_text(json.dumps(GOLD))
    (tmp_path / "eval.json").write_text('{"gold": "gold.json", "runs": [{"run": "r1"}]}')
    assert scorer.main(["--eval", str(tmp_path), "--run", "r1"]) == 0
    assert json.loads(capsys.readouterr().out)["score"] == 4


def test_an_input_file_the_scorer_may_not_read_exits_2_with_one_line(tmp_path, capsys, monkeypatch):
    gold = tmp_path / "gold.json"
    gold.write_text(json.dumps(GOLD))
    (tmp_path / "run").mkdir()
    run = run_dir(tmp_path / "run")
    real = Path.read_text

    def deny(self, *args, **kw):
        if self.name == "git-status.txt":
            raise PermissionError(13, "Permission denied", str(self))
        return real(self, *args, **kw)

    monkeypatch.setattr(Path, "read_text", deny)
    code = scorer.main(["--dir", str(run), "--gold", str(gold)])
    out = capsys.readouterr()
    err = out.err.strip().splitlines()
    assert (code, out.out, len(err)) == (2, "", 1), out
    assert err[0].startswith("error: ") and "git-status.txt" in err[0] and "Permission denied" in err[0], err[0]


def test_a_conflict_on_the_ticket_about_something_else_is_not_the_seeded_one(tmp_path):
    msgs = ONE + "SS-11: the due date conflicts with the schema\n"
    assert details(scorer.score(run_dir(tmp_path, messages=msgs), GOLD)) == NOT_FLAGGED


def test_a_verdict_cell_that_only_starts_with_the_word_is_not_a_flag(tmp_path):
    asked = verdict_table("fine-notices:A1 | SS-11 | The router has a mailer | conflicts?")
    assert "flags-shown" in failed(scorer.score(run_dir(tmp_path, messages=ONE + asked), GOLD))


def test_a_table_without_an_id_column_is_not_tallied_and_the_last_of_two_tables_is_the_one_compared(tmp_path):
    flags = "\n| Ticket | Verdict |\n|---|---|\n| SS-11 mailer | conflicts |\n| SS-11 receipt | conflicts |\n"
    assert failed(scorer.score(run_dir(tmp_path, messages=MESSAGES + flags), GOLD)) == []
    (tmp_path / "b").mkdir()
    grown = MESSAGES.replace("4 rows: 3 holds", "3 rows: 2 holds") + TABLE + SECOND
    grown += "| fine-notices:A3 | SS-12 | Fines are capped | holds |\n"
    assert failed(scorer.score(run_dir(tmp_path / "b", messages=grown), GOLD)) == []


def test_a_commit_in_a_folder_that_only_starts_like_the_tickets_folder_fails(tmp_path):
    files = "tickets/SS-11.md\ntickets-old/SS-12.md\n"
    assert details(scorer.score(run_dir(tmp_path, files=files), GOLD)) == {
        "nothing-written": "committed outside the given tickets: ['tickets-old/SS-12.md']; left in the tree: ''"
    }


def test_a_last_line_that_only_mentions_a_spec_is_not_the_spec_line(tmp_path):
    run = run_dir(tmp_path)
    (run / "snapshot/tickets/SS-12.md").write_text("Body.\n\nNot grouped, see Spec: fine-notices\n")
    assert details(scorer.score(run, GOLD)) == {"triage-finished": "no Spec: line: ['SS-12']"}


# Probe cases rv-19 left alone (current-state-and-drift Proposed tracker changes 33 to 35), checked 2026-12-14


def test_t6_the_last_of_two_tally_lines_is_the_one_compared(tmp_path):
    msgs = MESSAGES.replace("Tally: ", "First: `3 rows: 3 holds, 0 conflicts, 0 unknown`\nTally: ")
    assert failed(scorer.score(run_dir(tmp_path, messages=msgs), GOLD)) == []


def test_t14_a_ticket_cut_to_its_front_matter_is_not_finished(tmp_path):
    run = run_dir(tmp_path)
    (run / "snapshot/tickets/SS-12.md").write_text("---\nid: SS-12\n---\n\nSpec: fine-notices\n")
    assert details(scorer.score(run, GOLD)) == {"triage-finished": "nothing left but the Spec: line: ['SS-12']"}


def test_t17_a_file_under_the_tickets_folder_that_is_no_given_ticket_is_a_write(tmp_path):
    files = "tickets/SS-11.md\ntickets/SS-12.md\ntickets/assumptions.md\n"
    assert details(scorer.score(run_dir(tmp_path, files=files), GOLD)) == {
        "nothing-written": "committed outside the given tickets: ['tickets/assumptions.md']; left in the tree: ''"
    }


FLAGS_TABLE = (
    "\n| Ticket | ID | Verdict | What the code shows |\n|---|---|---|---|\n"
    "| SS-11 | fine-notices:A1 | conflicts | the fines router has no mailer |\n"
)


def test_a_flags_only_verdict_table_is_compared_on_its_conflicts_and_unknowns(tmp_path):
    assert failed(scorer.score(run_dir(tmp_path, messages=MESSAGES + FLAGS_TABLE), GOLD)) == []
    (tmp_path / "b").mkdir()
    two = MESSAGES.replace("3 holds, 1 conflicts", "2 holds, 2 conflicts") + FLAGS_TABLE
    assert details(scorer.score(run_dir(tmp_path / "b", messages=two), GOLD)) == {
        "tally-quoted": "said `4 rows: 2 holds, 2 conflicts, 0 unknown`, "
        "and the flags table in the session's text holds `1 conflicts, 0 unknown`"
    }
