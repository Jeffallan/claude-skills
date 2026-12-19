"""#592: spec:triage closes a landed ticket of a completed spec on the owner's OK."""

from pathlib import Path
import re

PLUGIN = Path(__file__).resolve().parents[2] / "plugin"


def read(rel: str) -> str:
    return (PLUGIN / rel).read_text(encoding="utf-8")


def step_2() -> str:
    return read("commands/spec/triage.md").split("\n## Step 2")[1].split("\n## Step 3")[0]


def completed_spec_row() -> str:
    rows = [line for line in step_2().splitlines() if line.startswith("|") and "completed/" in line]
    assert len(rows) == 1, rows
    return rows[0]


def test_step_2_proposes_closing_a_landed_ticket_and_releasing_the_rest() -> None:
    row = completed_spec_row()
    assert re.search(r"\blanded\b", row), row
    assert re.search(r"\b[Cc]los(e|ing)\b", row), row
    assert re.search(r"\breleas(e|ing)\b", row), row
    # The unlanded case is named, so release is what the rest get.
    assert re.search(r"(not landed|unlanded|hasn't landed|has not landed|did not land|didn't land)", row), row


def test_the_landed_check_needs_the_plan_row_and_a_closing_pr_or_trailer() -> None:
    text = step_2()
    assert "Already done" in text
    assert re.search(r"\bDone\b", text)
    assert "exact" in text
    assert "Closes #" in text
    assert re.search(r"\bmerged\b", text)
    assert "Ticket:" in text
    assert re.search(r"default[- ]branch", text)
    # A Spec: line by itself is never landing evidence.
    assert re.search(r"Spec:.{0,80}\b(never|alone|not enough)\b", text)


def test_operations_rules_name_triage_as_a_closer_with_the_owners_ok() -> None:
    rules = read("references/adapters/operations.md").split("### Rules for every adapter")[1].split("\n## ")[0]
    closers = [line for line in rules.splitlines() if "spec:complete" in line and "close" in line]
    assert closers, rules
    assert any("spec:triage" in line and re.search(r"\bowner", line) for line in closers), closers

    ops = read("commands/spec/triage.yaml").split("adapter-operations:")[1]
    listed = re.findall(r"^\s+-\s+(\S+)\s*$", ops, flags=re.M)
    assert "close" in listed, listed
