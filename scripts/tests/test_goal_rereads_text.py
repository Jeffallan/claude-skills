"""rv-17: a goal run re-reads less per ticket, and the Completion Status Notes cell is one line."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXECUTE = ROOT / "plugin/commands/ticket/execute.md"
COMPLETE = ROOT / "plugin/commands/ticket/complete.md"
TEMPLATE = ROOT / "plugin/references/specs/templates/goal-prompt.md"
PLAN = ROOT / "plugin/references/specs/templates/implementation-plan.md"
NOTES = "| `test` | RED `<cmd>` exit <n> (<f> of <n> failed; controls: <names or none>); GREEN `<cmd>` exit 0; <deviation> |"


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def block(text: str, tag: str) -> str:
    return text.split(f"<{tag}>")[1].split(f"</{tag}>")[0]


def test_the_template_loop_does_not_reread_the_goal_prompt_after_each_ticket() -> None:
    loop = block(read(TEMPLATE), "per_ticket_loop")
    assert "Re-read this file" not in loop
    assert "state the next ticket" in loop


def test_the_template_rereads_the_goal_prompt_only_after_a_compaction_or_resume() -> None:
    assert "After a compaction or resume, re-read this file" in block(read(TEMPLATE), "context_hygiene")


def test_execute_reads_the_overview_and_goal_prompt_once_per_goal_session() -> None:
    step = read(EXECUTE).split("## Step 1: Find the ticket\n")[1].split("\n## ")[0]
    assert "In goal mode read the overview and the goal prompt once per session" in step
    assert "not the other tickets' sections" in step


def test_both_ticket_commands_read_unattended_rules_once_per_goal_session() -> None:
    for path in (EXECUTE, COMPLETE):
        mode = read(path).split("## Mode\n")[1].split("\n## ")[0]
        assert "once per session" in mode, path.name


def test_complete_caps_the_notes_cell_at_one_line() -> None:
    step = read(COMPLETE).split("## Step 3: Update the plan\n")[1].split("\n## ")[0]
    assert NOTES in step
    assert "one line" in step


def test_the_plan_template_says_notes_are_one_line() -> None:
    assert "Notes are one line" in read(PLAN)
