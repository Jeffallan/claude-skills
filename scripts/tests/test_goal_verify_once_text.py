"""rv-15: a goal prompt runs the verify commands once per ticket, inside ticket:complete."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPEC_PROMPT = next(  # the spec moves from todo/ to completed/ when it completes
    p
    for p in (ROOT / f"docs/specs/{where}/rubric-review-flow/goal-prompt.md" for where in ("todo", "completed"))
    if p.exists()
)
TEMPLATE = ROOT / "plugin/references/specs/templates/goal-prompt.md"


def loop(path: Path) -> str:
    return path.read_text(encoding="utf-8").split("<per_ticket_loop>")[1].split("</per_ticket_loop>")[0]


def test_the_spec_goal_prompt_loop_has_no_verify_step() -> None:
    text = loop(SPEC_PROMPT)
    assert "verification commands" not in text
    assert "verify" not in text


def test_the_spec_goal_prompt_loop_says_ticket_complete_runs_the_suite_once() -> None:
    assert "It runs the full suite once for the ticket." in loop(SPEC_PROMPT)


def test_the_template_loop_has_no_verify_step() -> None:
    text = loop(TEMPLATE)
    assert "verification commands" not in text
    assert "verify" not in text
