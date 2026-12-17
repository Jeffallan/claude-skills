"""ir-4: one fresh-output rule, session and check suite runs through `rubric cached`, no `test:all` rerun at the end."""

from __future__ import annotations

from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
INTAKE = ROOT / "plugin/commands/intake.md"
IREF = ROOT / "plugin/references/intake"
RULES = IREF / "rules.md"
GOAL = IREF / "goal-prompt.md"
SESSION = [INTAKE, RULES, IREF / "checklist.md", GOAL]
PROCEDURES = sorted((IREF / "procedures").glob("*.md"))
AGENTS = sorted((ROOT / "plugin/agents").glob("*.md"))
FRESH = re.compile(r"fresh (?:output|counts|run)|capture fresh|must be fresh", re.I)
RESERVED = ("<test:all command>", "full test command", "project's test command", "full suite")
CACHED_RUN = re.compile(r"rubric cached (?:--no-cache )?-- <test:all command>[^`]*2>&1")


def lines(path: Path) -> list[str]:
    return path.read_text(encoding="utf-8").splitlines()


def test_fresh_rule_is_stated_once() -> None:
    stated = [x for x in lines(RULES) if FRESH.search(x)]
    assert len(stated) == 1, stated
    rule = stated[0]
    for part in ("rubric cached", "committed HEAD", "2>&1", "reused a run from", "--no-cache"):
        assert part in rule, part
    for path in [INTAKE, IREF / "checklist.md", GOAL, *PROCEDURES, *AGENTS]:
        for x in lines(path):
            if FRESH.search(x):
                assert "rules.md" in x, f"{path.relative_to(ROOT)} restates the fresh rule: {x}"


def test_session_suite_runs_go_through_rubric_cached() -> None:
    in_intake = 0
    for path in SESSION:
        for x in lines(path):
            if any(w in x for w in RESERVED):
                assert CACHED_RUN.search(x), f"{path.relative_to(ROOT)}: {x}"
                in_intake += path == INTAKE
    assert in_intake >= 1
    for path in [*PROCEDURES, *AGENTS]:
        assert "rubric cached" not in path.read_text(encoding="utf-8"), path.relative_to(ROOT)


def test_goal_prompt_never_reruns_test_all() -> None:
    text = lines(GOAL)
    assert not [x for x in text if "test:all" in x]
    assert [x for x in text if "test-all.txt" in x and "check:final" in x]
