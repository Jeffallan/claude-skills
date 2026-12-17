"""`rubric tally --decisions`: the Decision cell is checked by code, as `intake-verdicts` checks intake's verdicts."""

from rubric.__main__ import main

HEAD = "| ID | Ticket | Assumption | Verdict | Decision |\n|----|--------|------------|---------|----------|\n"
ARGS = ["--allowed", "holds,conflicts,unknown", "--sequence", "billing:A", "--decisions"]


def table(tmp_path, *rows):
    path = tmp_path / "assumptions.md"
    body = "".join(f"| billing:A{n} | T-1 | x | {v} | {d} |\n" for n, (v, d) in enumerate(rows, 1))
    path.write_text("# Assumptions: billing\n\n" + HEAD + body)
    return str(path)


def test_every_decision_form_passes(tmp_path, capsys):
    path = table(
        tmp_path,
        ("holds", "-"),
        ("conflicts", "rework: T-1 reads the id from the response"),
        ("conflicts", "accepted: T-2 wires the worker"),
        ("conflicts", "blocked: the owner decides the fine first"),
        ("conflicts", "state is wrong: spec:current"),
        ("unknown", "-"),
        ("unknown", "the owner thinks it holds"),
    )
    assert main(["tally", path, *ARGS, "--count", "7"]) == 0
    assert capsys.readouterr().out.strip() == "7 rows: 1 holds, 4 conflicts, 2 unknown"


def test_a_decision_outside_its_forms_is_refused(tmp_path, capsys):
    path = table(
        tmp_path,
        ("conflicts", "blocked (owner, 2026-12-14)"),
        ("conflicts", "blocked"),
        ("conflicts", "accepted:"),
        ("conflicts", "-"),
        ("conflicts", "Rework: T-1 changes"),
        ("holds", "accepted: T-2 wires it"),
        ("unknown", ""),
    )
    assert main(["tally", path, *ARGS, "--count", "7"]) == 1
    err = capsys.readouterr().err
    for n in range(1, 8):
        assert f"billing:A{n}: decision " in err, n
    assert "rework: <why>, accepted: <why>, blocked: <why> or state is wrong: spec:current" in err


def test_a_table_without_a_decision_column_is_refused(tmp_path, capsys):
    path = tmp_path / "assumptions.md"
    path.write_text("| ID | Verdict |\n|----|---------|\n| billing:A1 | holds |\n")
    assert main(["tally", str(path), *ARGS, "--count", "1"]) == 1
    assert "no Decision column" in capsys.readouterr().err


def test_without_the_flag_the_decision_is_not_read(tmp_path):
    path = table(tmp_path, ("conflicts", "blocked (owner, 2026-12-14)"))
    assert main(["tally", path, *ARGS[:-1], "--count", "1"]) == 0


def test_a_kind_outside_the_list_is_refused(tmp_path, capsys):
    path = tmp_path / "assumptions.md"
    path.write_text(
        "| ID | Kind | Verdict |\n|----|------|---------|\n| billing:A1 | interface | holds |\n| billing:A2 | route | holds |\n"
    )
    kinds = ["--kinds", "component,interface,flow,finding,doc,order"]
    assert main(["tally", str(path), *ARGS[:-1], "--count", "2", *kinds]) == 1
    assert "billing:A2: kind 'route' is not one of component, interface" in capsys.readouterr().err
    path.write_text(path.read_text().replace("route", "flow"))
    assert main(["tally", str(path), *ARGS[:-1], "--count", "2", *kinds]) == 0
