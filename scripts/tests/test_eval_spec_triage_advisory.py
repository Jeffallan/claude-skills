"""The spec:triage advisory scorer on synthetic run folders: one that meets every check, then one fault per check."""

import eval_spec_triage_advisory_run as scorer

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
