"""gr-2: shipped text calls no `guard` command; spec:create and spec:complete lose their guard-only steps."""

from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[2]
PLUGIN = ROOT / "plugin"
CREATE = PLUGIN / "commands/spec/create.md"
PLAN = PLUGIN / "references/specs/templates/implementation-plan.md"
COMPLETE = PLUGIN / "commands/spec/complete.md"

GUARD_CALL = (
    # a `*guard decide *` permission rule names the command to deny it, not to call it
    r"(^|[^*[:alnum:]_])guard (marker|run red|run green|rerun|red-replay|tamper-scan|summary|hook|"
    r"docs-affected|docs-checked|docs-waivers|rollup|gate|commit-plan|test-files|tally|"
    r"plan-check|metrics|launch|run-batches|decide|decisions|block)\b"
)
AC9_PATHS = [
    "plugin/",
    ":(exclude)plugin/runtime",
    ":(exclude)plugin/hooks",
    ":(exclude)plugin/skills/ticket-guard",
    "README.md",
    "docs/GOAL_RUNS.md",
    "docs/WORKFLOW_COMMANDS.md",
    "docs/TRACKER_SETUP.md",
    "docs/COMMON_GROUND.md",
    "docs/workflow/",
]


def offending(path: Path, pattern: str) -> list[str]:
    lines = path.read_text(encoding="utf-8").splitlines()
    return [f"{path.relative_to(ROOT)}:{n}: {line}" for n, line in enumerate(lines, 1) if re.search(pattern, line)]


def test_no_shipped_text_calls_a_guard_command() -> None:
    result = subprocess.run(
        ["git", "grep", "-nE", GUARD_CALL, "--", *AC9_PATHS],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert result.returncode in (0, 1), f"git grep failed ({result.returncode}): {result.stderr}"
    assert result.stdout == "", "shipped text calls a guard command:\n" + result.stdout


def test_spec_create_has_no_proved_step() -> None:
    hits = []
    for path in (CREATE, PLAN):
        hits += offending(path, r"Proved:|throwaway|guard\.testPatterns")
    assert not hits, "guard-only planning steps remain:\n" + "\n".join(hits)
    assert "each must at least start" in CREATE.read_text(encoding="utf-8"), (
        "spec:create lost the rule that every check command must at least start at plan time"
    )


def test_spec_complete_has_no_rollup_path() -> None:
    hits = offending(COMPLETE, r"`review/rollup\.md`|\bNo rollup\b|rollup path|\bguard gate\b")
    assert not hits, "spec:complete keeps its rollup path:\n" + "\n".join(hits)


def test_the_guard_shim_is_gone() -> None:
    """The `guard` shims ended in the release after v0.6.0: no archive, no source, no build or check target."""
    assert not (PLUGIN / "runtime/guard.pyz").exists()
    assert not (ROOT / "runtime/ticket_guard").exists()
    makefile = (ROOT / "Makefile").read_text(encoding="utf-8")
    assert "guard.pyz" not in makefile and "ticket_guard" not in makefile and "guard-check" not in makefile
