"""rv-25: every RED test is counted and named, and a test left out of the review's red check needs the owner's ruling."""

from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[2] / "plugin"
EXECUTE = PLUGIN / "commands/ticket/execute.md"
COMPLETE = PLUGIN / "commands/ticket/complete.md"
REVIEW = PLUGIN / "commands/spec/review.md"
PLAN = PLUGIN / "references/specs/templates/implementation-plan.md"


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def section(text: str, heading: str) -> str:
    start = text.index(heading)
    end = text.find("\n## Step", start + len(heading))  # the result template holds `## ` headings of its own
    return text[start : end if end != -1 else len(text)]


def test_execute_red_reports_the_count_and_names_each_control() -> None:
    step = section(read(EXECUTE), "## Step 4: RED")
    assert "RED: <n> tests, <f> failed, <p> passed" in step
    line = next(line for line in step.splitlines() if "RED: <n> tests" in line)
    assert "control" in line and "name" in line


def test_complete_notes_carry_the_count_and_the_controls_on_one_line() -> None:
    text = read(COMPLETE)
    notes = next(line for line in text.splitlines() if line.startswith("| `test` |"))
    assert "(<f> of <n> failed; controls: <names or none>)" in notes
    assert "One line" in next(line for line in text.splitlines() if line.startswith("| Notes |"))


def test_plan_template_notes_rule_keeps_one_line_with_the_count() -> None:
    text = read(PLAN)
    assert "Notes are one line" in text
    rule = next(line for line in text.splitlines() if "Notes are one line" in line)
    assert "controls" in rule


def test_review_names_every_test_in_the_red_files() -> None:
    step = section(read(REVIEW), "## Step 1: Checks")
    rule = next(line for line in step.splitlines() if line.startswith("- One quoted `--test"))
    assert "every test in" in rule and "RED files" in rule
    assert "red: <N> tests in RED files, <M> named, <K> left out" in step


def test_review_left_out_test_needs_the_owners_ruling() -> None:
    step = section(read(REVIEW), "## Step 1: Checks")
    rule = next(line for line in step.splitlines() if "left out only with the owner's ruling" in line)
    assert "AskUserQuestion" in rule
    assert "goal" in rule and "nothing" in rule


def test_review_result_has_a_left_out_of_red_table() -> None:
    step = section(read(REVIEW), "## Step 4: Result")
    assert "## Left out of red" in step
    assert "| Ticket | Test | Reason | Ruling |" in step
