"""`guard tally`: the counts a command shows the owner come from a script, never from the model."""

from ticket_guard.__main__ import main

HEAD = "| ID | Ticket | Assumption | Verdict |\n|----|--------|------------|---------|\n"
ARGS = ["--allowed", "holds,conflicts,unknown", "--sequence", "billing:A"]


def table(tmp_path, *rows):
    path = tmp_path / "assumptions.md"
    path.write_text("# Assumptions: billing\n\nChecked.\n\n" + HEAD + "".join(f"| {' | '.join(r)} |\n" for r in rows))
    return str(path)


def test_prints_totals_for_a_complete_table(tmp_path, capsys):
    path = table(
        tmp_path,
        ("billing:A1", "T-1", "The worker is wired", "conflicts"),
        ("billing:A2", "T-1", "The route exists", "holds"),
        ("billing:A3", "T-2", "F-003 is open", "holds"),
    )
    assert main(["tally", path, *ARGS]) == 0
    assert capsys.readouterr().out.strip() == "3 rows: 2 holds, 1 conflicts, 0 unknown"


def test_a_missing_id_in_the_sequence_is_refused(tmp_path, capsys):
    path = table(tmp_path, ("billing:A1", "T-1", "x", "holds"), ("billing:A3", "T-2", "y", "holds"))
    assert main(["tally", path, *ARGS]) == 1
    assert "billing:A2 is missing" in capsys.readouterr().err


def test_a_duplicate_id_is_refused(tmp_path, capsys):
    path = table(tmp_path, ("billing:A1", "T-1", "x", "holds"), ("billing:A1", "T-2", "y", "unknown"))
    assert main(["tally", path, *ARGS]) == 1
    assert "billing:A1 appears 2 times" in capsys.readouterr().err


def test_a_verdict_outside_the_allowed_set_is_refused(tmp_path, capsys):
    path = table(tmp_path, ("billing:A1", "T-1", "x", "holds (mostly)"), ("billing:A2", "T-1", "y", "pending"))
    assert main(["tally", path, *ARGS]) == 1
    err = capsys.readouterr().err
    assert "billing:A1: verdict 'holds (mostly)'" in err and "billing:A2: verdict 'pending'" in err


def test_an_id_outside_the_sequence_is_refused(tmp_path, capsys):
    path = table(tmp_path, ("billing:A1", "T-1", "x", "holds"), ("ledger:A2", "T-1", "y", "holds"))
    assert main(["tally", path, *ARGS]) == 1
    assert "ledger:A2 is not billing:A<n>" in capsys.readouterr().err


def test_expected_ids_from_a_file_replace_the_sequence(tmp_path, capsys):
    path = table(tmp_path, ("F-1", "-", "x", "holds"), ("F-9", "-", "y", "unknown"))
    ids = tmp_path / "ids.txt"
    ids.write_text("F-1\nF-2\nF-9\n")
    assert main(["tally", path, "--allowed", "holds,unknown", "--expected", str(ids)]) == 1
    assert "F-2 is missing" in capsys.readouterr().err
    ids.write_text("F-1\nF-9\n")
    assert main(["tally", path, "--allowed", "holds,unknown", "--expected", str(ids)]) == 0
    assert capsys.readouterr().out.strip() == "2 rows: 1 holds, 1 unknown"


def test_an_empty_table_counts_zero_rows(tmp_path, capsys):
    assert main(["tally", table(tmp_path), *ARGS]) == 0
    assert capsys.readouterr().out.strip() == "0 rows: 0 holds, 0 conflicts, 0 unknown"


def test_a_file_with_no_id_and_verdict_table_is_refused(tmp_path, capsys):
    path = tmp_path / "notes.md"
    path.write_text("Not checked: no current state.\n")
    assert main(["tally", str(path), *ARGS]) == 1
    assert "no table with ID and Verdict columns" in capsys.readouterr().err


def test_escaped_pipes_stay_inside_their_cell(tmp_path, capsys):
    path = table(tmp_path, ("billing:A1", "T-1", "`a \\| b` is accepted", "holds"))
    assert main(["tally", path, *ARGS]) == 0
    assert capsys.readouterr().out.startswith("1 rows: 1 holds")
