"""#562: `rubric plan-check` flags a grep that must find nothing when the spec's own docs match its pattern.

Flag-only: the check is a heuristic, so it warns on stderr and never changes the exit code.
"""

from __future__ import annotations

import pytest
from test_guard_plan_check import PLAN_FILE, T2_CRITERION, plan_check, t2_without

OVERVIEW = "docs/specs/todo/demo/overview.md"


def _plan_with(criterion: str) -> str:
    return t2_without(T2_CRITERION, T2_CRITERION + criterion)


def _warnings(capsys) -> list[str]:
    return [line for line in capsys.readouterr().err.splitlines() if line.startswith("warning:")]


def _one_warning(capsys) -> str:
    found = _warnings(capsys)
    assert len(found) == 1, found
    return found[0]


@pytest.mark.parametrize(
    "command",
    [
        '! git grep -q "def old_handler"',
        "! grep -rn 'def old_handler' .",
        '! git grep -n "def old_handler" -- docs',
    ],
)
def test_a_grep_that_must_find_nothing_and_the_specs_docs_quote_is_flagged(git_repo, capsys, command):
    git_repo.write(OVERVIEW, "# Demo\n\nRemove `def old_handler` from the app.\n")
    git_repo.write(PLAN_FILE, _plan_with(f"- [ ] The old handler is gone: `{command}`\n"))
    assert plan_check("demo") == 0
    warning = _one_warning(capsys)
    assert warning.startswith("warning: T2: ")
    assert f"`{command}`" in warning
    assert "docs/specs/todo/demo/" in warning
    assert "':!docs/specs'" in warning


def test_a_command_in_a_fenced_block_that_must_print_nothing_is_flagged(git_repo, capsys):
    fenced = '```bash\ngit grep -n "def old_handler"   # must print nothing\n```\n'
    git_repo.write(PLAN_FILE, t2_without("Build two.\n", "Build two.\n\n" + fenced))
    assert plan_check("demo") == 0
    warning = _one_warning(capsys)
    assert warning.startswith("warning: T2: ") and "docs/specs/todo/demo/implementation-plan.md" in warning


@pytest.mark.parametrize(
    "command",
    [
        '! git grep -q "def old_handler" -- src/',
        "! git grep -q \"def old_handler\" -- . ':!docs/specs'",
        "! git grep -q \"def old_handler\" -- ':(exclude)docs/specs/todo'",
        "! grep -rq 'def old_handler' src",
    ],
)
def test_the_same_command_scoped_away_from_the_specs_root_is_not_flagged(git_repo, capsys, command):
    git_repo.write(PLAN_FILE, _plan_with(f"- [ ] The old handler is gone: `{command}`\n"))
    assert plan_check("demo") == 0
    assert _warnings(capsys) == []


def test_a_grep_that_must_find_a_match_is_not_flagged(git_repo, capsys):
    git_repo.write(PLAN_FILE, _plan_with('- [ ] The new handler exists: `git grep -q "def new_handler"`\n'))
    assert plan_check("demo") == 0
    assert _warnings(capsys) == []


def test_the_verification_row_is_read_too(git_repo, capsys):
    summary = '| **Verification** | `! git grep -q "TODO(old)"` |\n'
    git_repo.write(PLAN_FILE, _plan_with("").replace("## Completion Status", summary + "\n## Completion Status", 1))
    assert plan_check("demo") == 0
    warning = _one_warning(capsys)
    assert warning.startswith("warning: Verification: ")


def test_the_goal_prompt_is_read_too(git_repo, capsys):
    prompt = (
        "Execute spec demo on branch spec/demo: T1, T2, T3, in that order. Stop before spec:review triage.\n"
        '2. Run only the checks `rubric check` does not run: `! git grep -q "TODO(old)"`.\n'
    )
    git_repo.write("docs/specs/todo/demo/goal-prompt.md", prompt)
    assert plan_check("demo") == 0
    warning = _one_warning(capsys)
    assert warning.startswith("warning: goal-prompt: ")


@pytest.mark.parametrize(
    ("pattern", "dialect", "line", "matches"),
    [
        ("TODO(old)", "G", "a TODO(old) b", True),  # bare parentheses are literal in a basic regex
        (r"a\(b\|c\)", "G", "ac", True),
        ("a+b", "G", "aab", False),
        ("a+b", "E", "aab", True),
        ("x.y", "F", "xzy", False),
    ],
)
def test_a_grep_pattern_reads_in_its_dialect(pattern, dialect, line, matches):
    from rubric.plan import _regex

    assert bool(_regex(pattern, dialect, False).search(line)) is matches
