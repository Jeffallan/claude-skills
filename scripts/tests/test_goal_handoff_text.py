"""The goal run stops on the plan's table, hands off through the review and a notification, and the owner accepts or refines."""

from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[2] / "plugin"


def read(rel: str) -> str:
    return (PLUGIN / rel).read_text(encoding="utf-8")


def test_the_goal_prompt_template_has_finish_steps_and_no_stop_conditions():
    text = read("references/specs/templates/goal-prompt.md")
    assert "<done_when>" not in text
    assert "<finish>" in text and "</finish>" in text
    finish = text.split("\n<finish>\n")[1].split("</finish>")[0]
    assert "spec:review <spec-name>" in finish
    assert "PushNotification" in finish


def test_the_launch_reference_names_no_done_when():
    assert "<done_when>" not in read("references/specs/launch.md")


def test_review_opens_triage_with_accept_or_refine():
    text = read("commands/spec/review.md")
    step = text.split("## Step 5: Owner's call\n")[1].split("\n## ")[0]
    assert "accept or refine" in step
    assert "feature-forge" in step
    assert "discovery:create" in step


def test_review_skips_to_the_owners_call_when_the_goal_run_already_reviewed_head():
    step0 = read("commands/spec/review.md").split("## Step 0: Start clean\n")[1].split("\n## ")[0]
    assert "go straight to Step 5" in step0


def test_complete_does_not_ask_again_for_a_ticket_the_owner_accepted_in_review():
    assert "already accepted in `spec:review`" in read("commands/spec/complete.md")


def section(text: str, start: str) -> str:
    return text.split(start)[1].split("\n## ")[0]


def test_a_ticket_runs_the_full_verify_commands_once_in_ticket_complete():
    execute = section(read("commands/ticket/execute.md"), "## Step 6: GREEN\n")
    complete = section(read("commands/ticket/complete.md"), "## Step 2: Checks\n")
    loop = (
        read("references/specs/templates/goal-prompt.md").split("<per_ticket_loop>")[1].split("</per_ticket_loop>")[0]
    )
    assert "`verify` command" not in execute
    assert "`verify` command" in complete
    assert "verification commands" not in loop


def test_review_skips_to_the_owners_call_when_only_the_spec_folder_changed_since_the_result():
    step0 = section(read("commands/spec/review.md"), "## Step 0: Start clean\n")
    assert "touches nothing outside the spec's folder" in step0


def test_the_template_final_report_names_the_review_result_not_a_rollup():
    report = (
        read("references/specs/templates/goal-prompt.md").split("\n<final_report>\n")[1].split("</final_report>")[0]
    )
    assert "rollup" not in report
    assert "review result" in report
