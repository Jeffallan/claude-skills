"""spec:triage's assumption flags carry their verdict word in a column of its own."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TRIAGE = ROOT / "plugin/commands/spec/triage.md"


def test_report_flags_table_has_a_verdict_column() -> None:
    assert "| Ticket | ID | Verdict | What the code shows |" in TRIAGE.read_text()


def test_assumptions_check_names_the_verdict_cell() -> None:
    text = TRIAGE.read_text()
    step = next(line for line in text.splitlines() if line.startswith("4. Carry every `conflicts`"))
    assert "Verdict" in step


def test_proposal_lists_flags_in_the_same_table() -> None:
    text = TRIAGE.read_text()
    line = next(line for line in text.splitlines() if "the assumption flags" in line)
    assert "Verdict" in line
