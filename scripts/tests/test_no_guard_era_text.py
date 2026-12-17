"""rv-18: plans and goal prompts carry no guard-era steps a goal run must reconcile."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLUGIN = ROOT / "plugin"
PLAN = PLUGIN / "references/specs/templates/implementation-plan.md"
TEMPLATE = PLUGIN / "references/specs/templates/goal-prompt.md"
CREATE = PLUGIN / "commands/spec/create.md"


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def frontmatter(text: str) -> str:
    return text.split("---\n")[1]


def test_the_goal_prompt_template_keeps_guard_hook_stops_out() -> None:
    never = read(TEMPLATE).split("## What never goes in\n")[1]
    assert "Stops for the ticket guard's hooks" in never


def test_the_goal_prompt_template_names_no_guard_hook_stop() -> None:
    stops = read(TEMPLATE).split("<stops>")[1].split("</stops>")[0]
    assert "guard hook" not in stops
    assert "BLOCKED: guard" not in stops
