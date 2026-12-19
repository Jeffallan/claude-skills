"""`guard tally`: the counts a command shows the owner come from a script, never from the model."""

import pytest
from rubric.__main__ import main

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
    assert main(["tally", path, *ARGS, "--count", "3"]) == 0
    assert capsys.readouterr().out.strip() == "3 rows: 2 holds, 1 conflicts, 0 unknown"


def test_a_missing_id_in_the_sequence_is_refused(tmp_path, capsys):
    path = table(tmp_path, ("billing:A1", "T-1", "x", "holds"), ("billing:A3", "T-2", "y", "holds"))
    assert main(["tally", path, *ARGS, "--count", "2"]) == 1
    assert "billing:A2 is missing" in capsys.readouterr().err


def test_a_duplicate_id_is_refused(tmp_path, capsys):
    path = table(tmp_path, ("billing:A1", "T-1", "x", "holds"), ("billing:A1", "T-2", "y", "unknown"))
    assert main(["tally", path, *ARGS, "--count", "2"]) == 1
    assert "billing:A1 appears 2 times" in capsys.readouterr().err


def test_a_verdict_outside_the_allowed_set_is_refused(tmp_path, capsys):
    path = table(tmp_path, ("billing:A1", "T-1", "x", "holds (mostly)"), ("billing:A2", "T-1", "y", "pending"))
    assert main(["tally", path, *ARGS, "--count", "2"]) == 1
    err = capsys.readouterr().err
    assert "billing:A1: verdict 'holds (mostly)'" in err and "billing:A2: verdict 'pending'" in err


def test_an_id_outside_the_sequence_is_refused(tmp_path, capsys):
    path = table(tmp_path, ("billing:A1", "T-1", "x", "holds"), ("ledger:A2", "T-1", "y", "holds"))
    assert main(["tally", path, *ARGS, "--count", "2"]) == 1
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


def test_an_empty_table_counts_zero_rows_when_no_ids_are_expected(tmp_path, capsys):
    assert main(["tally", table(tmp_path), "--allowed", "holds,conflicts,unknown"]) == 0
    assert capsys.readouterr().out.strip() == "0 rows: 0 holds, 0 conflicts, 0 unknown"


def test_a_file_with_no_id_and_verdict_table_is_refused(tmp_path, capsys):
    path = tmp_path / "notes.md"
    path.write_text("Not checked: no current state.\n")
    assert main(["tally", str(path), *ARGS, "--count", "1"]) == 1
    assert "no table with ID and Verdict columns" in capsys.readouterr().err


def test_escaped_pipes_stay_inside_their_cell(tmp_path, capsys):
    path = table(tmp_path, ("billing:A1", "T-1", "`a \\| b` is accepted", "holds"))
    assert main(["tally", path, *ARGS, "--count", "1"]) == 0
    assert capsys.readouterr().out.startswith("1 rows: 1 holds")


# --sequence builds the IDs it expects from the rows it read, so it also proves it read the whole table.

SEQ = ["--allowed", "holds,conflicts,unknown", "--sequence", "s:A"]


def row(n, verdict):
    return f"| s:A{n} | T-1 | x | {verdict} |\n"


def packet(tmp_path, text):
    path = tmp_path / "assumptions.md"
    path.write_text("# Assumptions: s\n\n" + text)
    return str(path)


def run(capsys, path, *extra):
    """(exit code, stdout, the problem lines on stderr) of `guard tally --sequence s:A` on `path`."""
    from rubric.__main__ import main

    try:
        code = main(["tally", path, *SEQ, *extra])
    except SystemExit as exc:  # argparse refusing a flag
        code = exc.code
    out = capsys.readouterr()
    return code, out.out.strip(), [line.strip() for line in out.err.splitlines()[1:]]


def refused(capsys, path, *extra):
    code, out, problems = run(capsys, path, *extra)
    assert code == 1, f"exit {code}: {out}"
    return problems


def test_rows_after_a_blank_line_are_refused_by_id_and_line(tmp_path, capsys):
    path = packet(tmp_path, HEAD + row(1, "holds") + row(2, "holds") + "\n" + row(3, "pending") + row(4, "conflicts"))
    problems = refused(capsys, path, "--count", "4")
    assert "s:A3 on line 8 is outside the table that was counted" in problems
    assert "s:A4 on line 9 is outside the table that was counted" in problems


def test_a_row_after_a_line_break_inside_a_cell_is_refused(tmp_path, capsys):
    broken = "| s:A2 | T-1 | x | holds | src one\ncontinued |\n"
    path = packet(tmp_path, HEAD + row(1, "holds") + broken + row(3, "conflicts"))
    assert "s:A3 on line 8 is outside the table that was counted" in refused(capsys, path, "--count", "3")


def test_a_repeated_id_after_a_blank_line_is_refused(tmp_path, capsys):
    path = packet(tmp_path, HEAD + row(1, "holds") + "\n" + row(1, "conflicts"))
    assert refused(capsys, path, "--count", "1") == ["s:A1 on line 7 is outside the table that was counted"]


def test_a_table_with_no_separator_row_is_refused(tmp_path, capsys):
    path = packet(tmp_path, "| ID | Ticket | Assumption | Verdict |\n" + row(1, "conflicts"))
    assert set(refused(capsys, path, "--count", "1")) == {
        "0 rows were counted, --count says 1",
        "the table has no rows",
        "s:A1 on line 4 is outside the table that was counted",
        "s:A1 is missing",
    }


def test_an_example_table_inside_an_html_comment_is_never_the_table_counted(tmp_path, capsys):
    example = "<!--\n" + HEAD + row(1, "holds") + row(2, "holds") + "-->\n\n"
    assert refused(capsys, packet(tmp_path, example + HEAD), "--count", "2") == [
        "the table has no rows",
        "0 rows were counted, --count says 2",
    ]
    inline = "Intro <!-- an example:\n\n" + HEAD + row(1, "holds") + row(2, "holds") + "\nend -->\nText.\n\n"
    code, out, problems = run(capsys, packet(tmp_path, inline + HEAD + row(1, "conflicts")), "--count", "1")
    assert (code, out, problems) == (0, "1 rows: 0 holds, 1 conflicts, 0 unknown", [])


def test_a_table_with_no_rows_is_refused_under_sequence(tmp_path, capsys):
    assert refused(capsys, packet(tmp_path, HEAD), "--count", "0") == ["the table has no rows"]
    head_only = packet(tmp_path, "| ID | Ticket | Assumption | Verdict |\n")
    assert refused(capsys, head_only, "--count", "0") == ["the table has no rows"]


def test_an_empty_allowed_list_does_not_pass_an_empty_table(tmp_path, capsys):
    from rubric.__main__ import main

    assert main(["tally", packet(tmp_path, HEAD), "--allowed", ",", "--sequence", "s:A", "--count", "0"]) == 1
    assert "the table has no rows" in capsys.readouterr().err


def test_a_dropped_last_row_is_refused_when_the_file_still_mentions_it(tmp_path, capsys):
    text = HEAD + row(1, "holds") + row(2, "conflicts") + "\nSettled with the owner: s:A2 and s:A4.\n"
    assert refused(capsys, packet(tmp_path, text), "--count", "2") == ["s:A3 is missing", "s:A4 is missing"]


def test_a_dropped_last_row_is_refused_by_count(tmp_path, capsys):
    path = packet(tmp_path, HEAD + row(1, "holds") + row(2, "conflicts"))
    assert refused(capsys, path, "--count", "3") == ["2 rows were counted, --count says 3"]


def test_a_matching_count_prints_the_totals(tmp_path, capsys):
    path = packet(tmp_path, HEAD + row(1, "holds") + row(2, "conflicts") + row(3, "unknown"))
    assert run(capsys, path, "--count", "3") == (0, "3 rows: 1 holds, 1 conflicts, 1 unknown", [])


def test_a_fenced_example_table_is_never_the_table_counted(tmp_path, capsys):
    from rubric.__main__ import main

    path = packet(tmp_path, "```\n| ID | Verdict |\n```\n\n" + HEAD + row(1, "conflicts"))
    assert main(["tally", path, *SEQ, "--count", "1"]) == 0
    assert capsys.readouterr().out.strip() == "1 rows: 0 holds, 1 conflicts, 0 unknown"


def test_a_fenced_example_row_does_not_hide_the_real_rows(tmp_path, capsys):
    real = HEAD + row(1, "conflicts") + row(2, "pending")
    path = packet(tmp_path, "```\n" + HEAD + row(1, "holds") + "```\n\n" + real)
    assert refused(capsys, path, "--count", "2") == ["s:A2: verdict 'pending' is not one of holds, conflicts, unknown"]


def test_an_id_mentioned_only_inside_a_fence_or_in_another_table_is_not_a_row(tmp_path, capsys):
    from rubric.__main__ import main

    changed = "\n## Changed during the run\n\n| ID | Ticket | Assumption |\n|--|--|--|\n| s:R1 | T-1 | s:A2 |\n"
    path = packet(tmp_path, HEAD + row(1, "holds") + row(2, "holds") + changed + "\n```\n" + row(9, "holds") + "```\n")
    assert main(["tally", path, *SEQ, "--count", "2"]) == 0
    assert capsys.readouterr().out.strip() == "2 rows: 2 holds, 0 conflicts, 0 unknown"


def test_a_table_indented_four_spaces_is_still_counted(tmp_path, capsys):
    from rubric.__main__ import main

    text = "".join("    " + line + "\n" for line in (HEAD + row(1, "conflicts")).splitlines())
    assert main(["tally", packet(tmp_path, text), *SEQ, "--count", "1"]) == 0
    assert capsys.readouterr().out.strip() == "1 rows: 0 holds, 1 conflicts, 0 unknown"


def test_expected_mode_reads_the_table_as_before(tmp_path, capsys):
    from rubric.__main__ import main

    ids = tmp_path / "ids.txt"
    ids.write_text("s:A1\ns:A2\n")
    args = ["--allowed", "holds,conflicts,unknown", "--expected", str(ids)]
    assert main(["tally", packet(tmp_path, HEAD + row(1, "holds") + row(2, "conflicts")), *args]) == 0
    assert capsys.readouterr().out.strip() == "2 rows: 1 holds, 1 conflicts, 0 unknown"
    assert main(["tally", packet(tmp_path, HEAD + row(1, "holds") + "\n" + row(2, "conflicts")), *args]) == 1
    assert capsys.readouterr().err.splitlines()[1:] == ["  s:A2 is missing"]


# One fence rule: three or more backticks or tildes open a fence; only a line of the same character, at least as
# many of them and nothing after, closes it; a fence that never closes runs to the end of the file. A fence line may
# be indented by any run of spaces or tabs, as it is inside a list item.

EXAMPLE = HEAD + row(1, "holds") + row(2, "holds")
FENCED_EXAMPLES = {
    "tildes": "~~~\n" + EXAMPLE + "~~~\n",
    "three backticks nested in four": "````\n```\n" + EXAMPLE + "```\n````\n",
    "four tildes are not closed by three": "~~~~\n~~~\n" + EXAMPLE + "~~~~\n",
    "a longer run of tildes closes": "~~~\n" + EXAMPLE + "~~~~~\n",
    "backticks with text after them do not close": "```\n```text\n" + EXAMPLE + "```\n",
    "tildes with text after them do not close": "~~~\n~~~ text\n" + EXAMPLE + "~~~\n",
    "an info string on the opening line": "~~~markdown\n" + EXAMPLE + "~~~\n",
    "an indented fence": "  ~~~\n" + EXAMPLE + "  ~~~\n",
    "a fence indented four spaces": "    ```\n" + EXAMPLE + "    ```\n",
    "a tab-indented fence": "\t```\n" + EXAMPLE + "\t```\n",
    "a fence in a list item": "1.  Example:\n\n    ```\n" + EXAMPLE + "    ```\n",
    "a closer indented four spaces": "~~~\n" + EXAMPLE + "    ~~~\n",
    "backticks inside tildes are content": "~~~\n```\n~~~\n",
}
NEVER_CLOSED = {
    "tildes": "~~~\n",
    "a second fence after a closed one": "~~~\n" + EXAMPLE + "~~~~~\n\n```\n",
    "four backticks, then three": "````\n" + EXAMPLE + "```\n",
    "tildes, then backticks": "~~~\n" + EXAMPLE + "```\n",
}


@pytest.mark.parametrize("fence", FENCED_EXAMPLES.values(), ids=FENCED_EXAMPLES.keys())
def test_only_the_table_after_a_fenced_example_is_counted(tmp_path, capsys, fence):
    path = packet(tmp_path, fence + "\n" + HEAD + row(1, "conflicts"))
    assert run(capsys, path, "--count", "1") == (0, "1 rows: 0 holds, 1 conflicts, 0 unknown", [])


@pytest.mark.parametrize("fence", list(FENCED_EXAMPLES.values())[:8], ids=list(FENCED_EXAMPLES)[:8])
def test_a_fenced_example_does_not_stand_in_for_a_table_with_no_rows(tmp_path, capsys, fence):
    path = packet(tmp_path, fence + "\n" + HEAD)
    assert refused(capsys, path, "--count", "2") == ["the table has no rows", "0 rows were counted, --count says 2"]


@pytest.mark.parametrize("opening", NEVER_CLOSED.values(), ids=NEVER_CLOSED.keys())
def test_a_table_inside_a_fence_that_never_closes_is_not_counted(tmp_path, capsys, opening):
    from rubric.__main__ import main

    path = packet(tmp_path, opening + HEAD + row(1, "holds") + row(2, "holds"))
    assert main(["tally", path, *SEQ, "--count", "2"]) == 1
    assert capsys.readouterr().err.strip() == f"{path}: no table with ID and Verdict columns"


def test_a_tilde_fenced_example_row_does_not_hide_the_real_rows(tmp_path, capsys):
    real = HEAD + row(1, "conflicts") + row(2, "pending")
    path = packet(tmp_path, "~~~\n" + HEAD + row(1, "holds") + "~~~\n\n" + real)
    assert refused(capsys, path, "--count", "2") == ["s:A2: verdict 'pending' is not one of holds, conflicts, unknown"]


def test_a_row_after_a_fence_that_never_closes_is_refused_by_count(tmp_path, capsys):
    path = packet(tmp_path, HEAD + row(1, "holds") + row(2, "conflicts") + "\n~~~\n" + row(3, "conflicts"))
    assert refused(capsys, path, "--count", "3") == ["2 rows were counted, --count says 3"]


def test_a_row_straight_after_a_fenced_block_is_not_part_of_the_table(tmp_path, capsys):
    path = packet(tmp_path, HEAD + row(1, "holds") + row(2, "conflicts") + "```\nexample\n```\n" + row(3, "holds"))
    assert "s:A3 on line 10 is outside the table that was counted" in refused(capsys, path, "--count", "3")


def test_sequence_without_count_is_a_usage_error_that_says_what_is_missing(tmp_path, capsys):
    from rubric.__main__ import main

    code = None
    try:
        code = main(["tally", packet(tmp_path, HEAD + row(1, "holds") + row(2, "conflicts")), *SEQ])
    except SystemExit as exc:
        code = exc.code
    captured = capsys.readouterr()
    assert (code, captured.out) == (2, "")
    assert captured.err.splitlines()[-1] == "rubric tally: error: --sequence requires --count <n>"


@pytest.mark.parametrize("written", ["s:A03", "s:a3", "S:A3", "s:a003"])
def test_a_tail_row_whose_id_differs_only_in_case_or_zeros_is_refused(tmp_path, capsys, written):
    tail = f"| {written} | T-1 | x | conflicts |\n"
    path = packet(tmp_path, HEAD + row(1, "holds") + row(2, "conflicts") + "\n" + tail)
    assert f"{written} on line 8 is outside the table that was counted" in refused(capsys, path, "--count", "2")


def test_a_second_table_that_repeats_an_id_in_a_later_column_is_refused(tmp_path, capsys):
    second = "\n## More\n\n| # | ID | Verdict |\n|--|--|--|\n| 1 | s:A2 | conflicts |\n"
    path = packet(tmp_path, HEAD + row(1, "holds") + row(2, "conflicts") + second)
    assert refused(capsys, path, "--count", "2") == ["s:A2 on line 12 is outside the table that was counted"]


def test_a_second_table_with_a_new_id_in_a_later_column_is_refused(tmp_path, capsys):
    second = "\n## More\n\n| # | ID | Verdict |\n|--|--|--|\n| 1 | s:A3 | conflicts |\n"
    path = packet(tmp_path, HEAD + row(1, "holds") + row(2, "conflicts") + second)
    assert "s:A3 on line 12 is outside the table that was counted" in refused(capsys, path, "--count", "2")


def test_every_usage_line_names_the_command_once(capsys):
    import argparse

    from rubric import cli
    from rubric.__main__ import main

    parser = argparse.ArgumentParser(prog="rubric")
    cli.add_parser(parser.add_subparsers(dest="command", required=True))

    def progs(node, path):
        yield node.prog, " ".join(path)
        for action in node._actions:
            if isinstance(action, argparse._SubParsersAction):
                for name, child in action.choices.items():
                    yield from progs(child, [*path, name])

    named = list(progs(parser, ["rubric"]))
    assert len(named) > 15
    assert [prog for prog, want in named if prog != want] == []
    with pytest.raises(SystemExit):
        main(["tally", "--help"])
    assert capsys.readouterr().out.startswith("usage: rubric tally [-h]")


# The same rule in the guard's two other Markdown readers.

FENCES_THE_OLD_READERS_GOT_WRONG = [
    "~~~~\n~~~\n{}~~~~\n",
    "````\n```\n{}```\n````\n",
    "```\n```text\n{}```\n",
    "    ````\n    ```\n{}    ```\n    ````\n",
    "\t````\n\t```\n{}\t```\n\t````\n",
]


@pytest.mark.parametrize("fence", FENCES_THE_OLD_READERS_GOT_WRONG)
def test_a_fenced_changed_assumption_table_is_not_read_by_the_gate(fence):
    from rubric import plan

    example = "| ID | Ticket | Assumption |\n|--|--|--|\n| s:R1 | T-1 | x |\n"
    tables, rows, refusals = plan.read_changed("## Changed during the run\n\n" + fence.format(example))
    assert (tables, rows) == ([], {})
    assert refusals == ["assumptions.md:7: s:R1 is outside a changed-assumption table the gate can read"]


@pytest.mark.parametrize("fence", ["~~~\n{}~~~\n", *FENCES_THE_OLD_READERS_GOT_WRONG])
def test_a_fenced_component_table_is_not_compiled_into_the_current_state(fence):
    from rubric import currentstate

    head = "| Component | Does | Status |\n|--|--|--|\n"
    text = (
        "## 2. Components\n\n"
        + fence.format(head + "| Example | x | wired |\n")
        + "\n"
        + head
        + "| Real | y | wired |\n"
    )
    assert [c["name"] for c in currentstate.components("sd.md", text)] == ["Real"]


def test_a_same_level_heading_closes_the_changed_section():
    from rubric import plan

    head = "| ID | Ticket | Assumption |\n|--|--|--|\n"
    text = f"## Changed during the run\n\n{head}| s:R1 | T-1 | x |\n\n## Notes\n\n{head}| s:R2 | T-1 | y |\n"
    tables, rows, refusals = plan.read_changed(text)
    assert tables == [[2, 3, 4]] and list(rows) == [4]
    assert refusals == ["assumptions.md:11: s:R2 is outside a changed-assumption table the gate can read"]
