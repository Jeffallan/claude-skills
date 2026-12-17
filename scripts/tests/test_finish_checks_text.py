"""rv-19: the goal prompt's <finish> runs only the checks spec:review's rubric check does not run."""

from pathlib import Path

TEMPLATE = Path(__file__).resolve().parents[2] / "plugin/references/specs/templates/goal-prompt.md"


def read() -> str:
    return TEMPLATE.read_text(encoding="utf-8")


def finish() -> str:
    return read().split("\n<finish>\n")[1].split("</finish>")[0]


def test_finish_runs_only_the_checks_rubric_check_does_not_run() -> None:
    text = finish()
    assert "the checks `rubric check` does not run" in text
    assert "the verify commands that are not the test suite" in text


def test_finish_no_longer_reruns_every_verification_command() -> None:
    assert "Run `<verification commands>` once" not in finish()


def test_the_filling_table_leaves_the_test_suite_out_of_finish() -> None:
    row = next(line for line in read().splitlines() if line.startswith("| `<verification commands>` |"))
    assert "minus the test suite" in row
