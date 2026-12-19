import json
from pathlib import Path

from conftest import PLAN, rubric_cli
import pytest
from rubric import plan
from rubric.__main__ import main

PLAN_FILE = "docs/specs/todo/demo/implementation-plan.md"
T2_LINES = {
    "Skill": "**Skill:** none\n",
    "Docs": "**Docs:** none\n",
    "Depends on": "**Depends on:** none\n",
    "Type": "**Type:** test\n",
    "RED": "**RED:** `test_two`, run with `python -m pytest tests/test_app.py`\n",
    "RED files": "**RED files:** tests/test_app.py\n",
    "Proved": "**Proved:** failed 1 of 1 before, passed 1 of 1 with a throwaway implementation\n",
}
T2_CRITERION = "- [ ] Two works: `python -m pytest tests/test_app.py`\n"


def plan_check(*args: str) -> int:
    from rubric.__main__ import main

    try:
        return main(["plan-check", *args])
    except SystemExit as exc:  # argparse exits 2 on a command or an option it does not know
        return exc.code


def t2_without(text: str, instead: str = "") -> str:
    """The demo plan with `text` cut from T2's section, or swapped for `instead` (T1 and T3 carry the same lines)."""
    head, t2 = PLAN.split("### T2: Two\n")
    assert text in t2
    return head + "### T2: Two\n" + t2.replace(text, instead, 1)


def skills(tmp_path: Path, *names: str) -> Path:
    for name in names:
        (tmp_path / "skills" / name).mkdir(parents=True)
    return tmp_path / "skills"


# required lines ---------------------------------------------------------------


def test_plan_check_passes_a_plan_whose_pending_sections_are_complete(git_repo, capsys):
    assert plan_check("demo") == 0
    captured = capsys.readouterr()
    assert (captured.out, captured.err) == ("plan consistent\n", "")


@pytest.mark.parametrize("label", [label for label in T2_LINES if label != "Proved"])  # Proved: no longer required
def test_plan_check_names_the_ticket_and_the_missing_line(git_repo, capsys, label):
    git_repo.write(PLAN_FILE, t2_without(T2_LINES[label]))
    assert plan_check("demo") == 1
    captured = capsys.readouterr()
    assert (captured.out, captured.err) == ("", f"T2: missing the {label}: line\n")


def test_plan_check_reads_the_section_line_after_a_four_backtick_fence_that_holds_a_three_backtick_one(
    git_repo, capsys
):
    fence = "````markdown\n### T9: An example heading\n```python\n````\n"
    git_repo.write(PLAN_FILE, t2_without(T2_LINES["RED"], fence + T2_LINES["RED"]))
    assert plan_check("demo") == 0
    captured = capsys.readouterr()
    assert (captured.out, captured.err) == ("plan consistent\n", "")


def test_plan_check_names_the_ticket_that_has_no_acceptance_criteria(git_repo, capsys):
    git_repo.write(PLAN_FILE, t2_without(T2_CRITERION))
    assert plan_check("demo") == 1
    assert capsys.readouterr().err == "T2: missing acceptance criteria\n"


def test_plan_check_prints_every_problem_on_its_own_line(git_repo, capsys):
    text = t2_without(T2_LINES["Docs"] + T2_LINES["Depends on"]).replace("**Type:** test\n", "", 1)  # T1's Type
    git_repo.write(PLAN_FILE, text)
    assert plan_check("demo") == 1
    assert capsys.readouterr().err.splitlines() == [
        "T1: missing the Type: line",
        "T2: missing the Docs: line",
        "T2: missing the Depends on: line",
    ]


def test_plan_check_does_not_read_a_line_inside_a_code_fence_as_the_section_line(git_repo, capsys):
    fenced = "```markdown\n### T9: An example heading\n" + T2_LINES["RED"] + "```\n"
    git_repo.write(PLAN_FILE, t2_without(T2_LINES["RED"]).replace("Build two.\n", "Build two.\n\n" + fenced))
    assert plan_check("demo") == 1
    assert capsys.readouterr().err == "T2: missing the RED: line\n"


def test_plan_check_skips_the_section_of_a_ticket_that_is_not_pending(git_repo, capsys):
    text = t2_without(T2_LINES["RED"]).replace("| T2 | Pending | - | - |", "| T2 | Done | 2026-12-07 | - |")
    git_repo.write(PLAN_FILE, text)
    assert plan_check("demo") == 0
    assert capsys.readouterr().out == "plan consistent\n"


def test_plan_check_names_a_pending_ticket_that_has_no_section(git_repo, capsys):
    git_repo.write(PLAN_FILE, PLAN.replace("### T3: Three\n", "Notes on three.\n"))
    assert plan_check("demo") == 1
    assert capsys.readouterr().err == "T3: no section under ## Tickets\n"


def test_plan_check_refuses_a_spec_that_has_no_plan(git_repo, capsys):
    assert plan_check("absent") == 1
    assert (
        capsys.readouterr().err == f"{git_repo.root / 'docs/specs/todo/absent/implementation-plan.md'} does not exist\n"
    )


def test_sections_maps_each_ticket_to_its_labelled_lines(git_repo):
    from rubric import plan

    sections = getattr(plan, "sections", lambda path: None)  # absent before ticket 524; fail on the assertion
    fenced = "```markdown\n### T9: An example heading\n**Type:** refactor\n```\n"
    path = git_repo.write(
        PLAN_FILE,
        PLAN.replace("Build two.\n", fenced).replace(
            T2_LINES["RED"], T2_LINES["RED"] + "**RED files:** tests/test_app.py\n"
        ),
    )
    found = sections(path)
    assert found is not None and list(found) == ["T1", "T2", "T3"]
    assert found["T2"] == {
        "Skill": "none",
        "Docs": "none",
        "Depends on": "none",
        "Type": "test",
        "RED": "`test_two`, run with `python -m pytest tests/test_app.py`",
        "RED files": "tests/test_app.py",
        "Proved": "failed 1 of 1 before, passed 1 of 1 with a throwaway implementation",
        "Acceptance criteria": "- [ ] Two works: `python -m pytest tests/test_app.py`",
    }


# skill names ------------------------------------------------------------------

BOTH = "**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master\n"


def test_plan_check_passes_skills_that_are_folders_of_the_skills_dir(git_repo, capsys, tmp_path):
    git_repo.write(PLAN_FILE, t2_without(T2_LINES["Skill"], BOTH))
    assert plan_check("demo", "--skills-dir", str(skills(tmp_path, "python-pro", "test-master"))) == 0
    captured = capsys.readouterr()
    assert (captured.out, captured.err) == ("plan consistent\n", "")


def test_plan_check_names_the_ticket_and_the_skill_that_does_not_exist(git_repo, capsys, tmp_path):
    git_repo.write(PLAN_FILE, t2_without(T2_LINES["Skill"], BOTH))
    folder = skills(tmp_path, "python-pro")
    assert plan_check("demo", "--skills-dir", str(folder)) == 1
    captured = capsys.readouterr()
    assert (captured.out, captured.err) == (
        "",
        f"T2: Skill names fullstack-dev-skills:test-master, which is not a folder of {folder}\n",
    )


def test_plan_check_warns_about_another_plugins_skill_and_still_passes(git_repo, capsys, tmp_path):
    git_repo.write(PLAN_FILE, t2_without(T2_LINES["Skill"], "**Skill:** writing-with-agents:judge\n"))
    assert plan_check("demo", "--skills-dir", str(skills(tmp_path, "python-pro"))) == 0
    captured = capsys.readouterr()
    assert (captured.out, captured.err) == (
        "plan consistent\n",
        "warning: T2: Skill names writing-with-agents:judge, which is not a fullstack-dev-skills skill and was not checked\n",
    )


def test_plan_check_refuses_when_the_skills_folder_is_not_there(git_repo, capsys, tmp_path):
    git_repo.write(PLAN_FILE, t2_without(T2_LINES["Skill"], BOTH))
    assert plan_check("demo", "--skills-dir", str(tmp_path / "nowhere")) == 1
    assert capsys.readouterr().err == f"no skills folder at {tmp_path / 'nowhere'}; pass --skills-dir\n"


def test_the_shipped_archive_checks_skill_names_against_the_skills_folder_beside_its_own(git_repo):
    wrong = "**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:no-such-skill\n"
    git_repo.write(PLAN_FILE, t2_without(T2_LINES["Skill"], wrong))
    result = rubric_cli("plan-check", "demo", cwd=git_repo.root)
    folder = Path(__file__).resolve().parents[2] / "plugin" / "skills"
    assert (result.returncode, result.stdout, result.stderr) == (
        1,
        "",
        f"T2: Skill names fullstack-dev-skills:no-such-skill, which is not a folder of {folder}\n",
    )


# --- 526: RED files ---

REPO_PATTERNS = ["runtime/tests/*", "scripts/tests/*", "scripts/test-*.sh"]


def red_files_plan(repo, *tickets: tuple[str, str, str, str | None]) -> None:
    """Write the demo plan with one section per (id, status, type, RED files); None leaves the line out."""
    rows = "".join(f"| {tid} | {status} | - | - |\n" for tid, status, _, _ in tickets)
    body = ""
    for tid, _, kind, red_files in tickets:
        line = "" if red_files is None else f"**RED files:** {red_files}\n"
        body += (
            f"### {tid}: Ticket {tid}\n\n**Skill:** none\n**Docs:** none\n**Depends on:** none\n**Type:** {kind}\n\n"
            f"Build it.\n\n**RED:** `pytest tests/test_app.py`\n{line}**Proved:** failed 1 of 1 before, passed 1 of 1 with a throwaway implementation\n\n**Acceptance criteria:**\n- [ ] It works\n\n"
        )
    repo.write(
        "docs/specs/todo/demo/implementation-plan.md",
        "# Demo plan\n\n**Spec:** demo\n\n## Completion Status\n\n"
        "| Ticket | Status | Completed Date | Notes |\n|--------|--------|----------------|-------|\n"
        f"{rows}\n## Tickets\n\n{body}## Open questions\n\n"
        "| # | Ticket | Question | Asked by |\n|---|--------|----------|----------|\n",
    )


def test_plan_check_refuses_a_red_file_the_default_test_patterns_do_not_match(git_repo, capsys):
    red_files_plan(
        git_repo,
        ("T1", "Pending", "test", "tests/test_app.py, tests/test_not_written_yet.py"),
        ("T2", "Pending", "test", "tests/test_app.py, scripts/test-command-rules.sh"),
        ("T3", "Done", "test", "src/app.py"),
    )
    from rubric.__main__ import main

    assert main(["plan-check", "demo"]) == 1
    assert capsys.readouterr().err.splitlines() == [
        "T2: RED file scripts/test-command-rules.sh is not a test file under the guard's test patterns"
    ]


def test_plan_check_matches_red_files_against_the_configured_test_patterns(git_repo, capsys):
    # read as committed under the rubric key since guard-removal gr-11
    git_repo.write(".claude/workflow-config.json", json.dumps({"rubric": {"testPatterns": REPO_PATTERNS}}))
    git_repo.commit("test patterns")
    red_files_plan(
        git_repo,
        ("T1", "Pending", "test", "scripts/test-command-rules.sh, runtime/tests/test_guard_plan_check.py"),
        ("T2", "Pending", "test", "tests/test_app.py"),
    )
    from rubric.__main__ import main

    assert main(["plan-check", "demo"]) == 1
    assert capsys.readouterr().err.splitlines() == [
        "T2: RED file tests/test_app.py is not a test file under the guard's test patterns"
    ]


def test_plan_check_takes_none_for_red_files_on_stand_in_and_refactor_tickets_only(git_repo, capsys):
    red_files_plan(
        git_repo,
        ("T1", "Pending", "test", "none"),
        ("T2", "Pending", "stand-in", "none"),
        ("T3", "Pending", "refactor", "none"),
    )
    from rubric.__main__ import main

    assert main(["plan-check", "demo"]) == 1
    assert capsys.readouterr().err.splitlines() == ["T1: a test ticket needs RED files"]


def test_plan_check_refuses_none_for_red_files_on_a_test_gap_ticket(git_repo, capsys):
    red_files_plan(
        git_repo,
        ("T1", "Pending", "test", "none"),
        ("T2", "Pending", "test-gap", "none"),
        ("T3", "Pending", "test-gap", "tests/test_app.py"),
    )
    from rubric.__main__ import main

    assert main(["plan-check", "demo"]) == 1
    assert capsys.readouterr().err.splitlines() == [
        "T1: a test ticket needs RED files",
        "T2: a test-gap ticket needs RED files",
    ]


def test_plan_check_names_the_pending_ticket_whose_red_files_line_is_missing(git_repo, capsys):
    red_files_plan(git_repo, ("T1", "Pending", "test", None), ("T2", "Done", "test", None))
    from rubric.__main__ import main

    assert main(["plan-check", "demo"]) == 1
    problems = capsys.readouterr().err.splitlines()
    assert problems == ["T1: missing the RED files: line"]


# --- 525: execution order and dependencies ---

SECTION = """### {id}: Ticket {id}

**Skill:** none
**Docs:** none
**Depends on:** {deps}
**Type:** test

Build it.

**RED:** `test_it` fails
**RED files:** runtime/tests/test_it.py
**Proved:** failed 1 of 1 before, passed 1 of 1 with a throwaway implementation
**Acceptance criteria:**
- [ ] `make guard-check` passes
"""


def ordered_plan(*tickets, numbers=None):
    """A plan whose tickets are (id, status, Dependencies cell, Depends on line), in Execution Order row order."""
    numbers = numbers or [str(n) for n in range(1, len(tickets) + 1)]
    status = "".join(f"| {t[0]} | {t[1]} | - | - |\n" for t in tickets)
    order = "".join(f"| {n} | {t[0]} | Ticket {t[0]} | Low | {t[2]} |\n" for n, t in zip(numbers, tickets, strict=True))
    body = "\n".join(SECTION.format(id=t[0], deps=t[3]) for t in tickets)
    return (
        "# Demo plan\n\n**Spec:** demo\n\n## Completion Status\n\n"
        "| Ticket | Status | Completed Date | Notes |\n|---|---|---|---|\n"
        f"{status}\n## Execution Order\n\n"
        "| # | Ticket | Summary | Risk | Dependencies |\n|---|---|---|---|---|\n"
        f"{order}\n## Tickets\n\n{body}\n## Open questions\n\n"
        "| # | Ticket | Question | Asked by |\n|---|---|---|---|\n"
    )


def problems(git_repo, capsys, text):
    """Exit code and stderr lines of `guard plan-check demo` for a plan with this text."""
    git_repo.write(PLAN_FILE, text)
    code = main(["plan-check", "demo"])
    return code, capsys.readouterr().err.splitlines()


def test_plan_check_names_both_tickets_when_a_ticket_runs_before_one_it_depends_on(git_repo, capsys):
    plan = ordered_plan(("T1", "Pending", "T2", "T2"), ("T2", "Pending", "None", "none"))
    code, lines = problems(git_repo, capsys, plan)
    assert "T1: depends on T2, which runs later in the Execution Order" in lines
    assert code == 1


def test_plan_check_orders_tickets_by_row_position_not_by_the_number_cell(git_repo, capsys):
    plan = ordered_plan(("T1", "Pending", "T2", "T2"), ("T2", "Pending", "None", "none"), numbers=["3a", "1"])
    code, lines = problems(git_repo, capsys, plan)
    assert "T1: depends on T2, which runs later in the Execution Order" in lines
    assert code == 1


def test_plan_check_refuses_a_dependency_that_is_not_a_ticket_in_the_plan(git_repo, capsys):
    plan = ordered_plan(("T1", "Pending", "None", "none"), ("T2", "Pending", "T9", "T9"))
    code, lines = problems(git_repo, capsys, plan)
    assert "T2: depends on T9, which is not a ticket in this plan" in lines
    assert code == 1


def test_plan_check_names_both_tickets_of_a_dependency_cycle(git_repo, capsys):
    plan = ordered_plan(("T1", "Pending", "T2", "T2"), ("T2", "Pending", "T1", "T1"), ("T3", "Pending", "T2", "T2"))
    code, lines = problems(git_repo, capsys, plan)
    assert "T1: dependency cycle with T2" in lines
    assert [line for line in lines if "cycle" in line] == ["T1: dependency cycle with T2"]
    assert code == 1


def test_plan_check_reports_a_section_that_disagrees_with_the_execution_order(git_repo, capsys):
    plan = ordered_plan(
        ("T1", "Pending", "None", "none"),
        ("T2", "Pending", "None", "T1"),
        ("T3", "Pending", "T2, T1", "T1, T2"),
        ("T4", "Pending", "none", "None"),
    )
    code, lines = problems(git_repo, capsys, plan)
    assert [line for line in lines if "Execution Order says" in line] == [
        "T2: Execution Order says none, its section says T1"
    ]
    assert code == 1


def test_plan_check_accepts_a_dependency_on_a_done_ticket_that_runs_later(git_repo, capsys):
    plan = ordered_plan(
        ("T1", "Pending", "T3", "T3"),
        ("T2", "Pending", "T9", "T9"),
        ("T3", "Done", "None", "none"),
    )
    code, lines = problems(git_repo, capsys, plan)
    assert "T2: depends on T9, which is not a ticket in this plan" in lines
    assert [line for line in lines if line.startswith("T1: depends on")] == []
    assert code == 1


def test_execution_order_names_a_row_with_too_few_cells(git_repo):
    from rubric.errors import GuardError
    from rubric.plan import execution_order

    text = ordered_plan(("T1", "Pending", "None", "none")).replace("| 1 | T1 | Ticket T1 | Low | None |", "| T1")
    path = git_repo.write(PLAN_FILE, text)
    with pytest.raises(GuardError) as refused:
        execution_order(path)
    assert "Execution Order row has no Ticket cell: | T1" in str(refused.value)


# --- 527: the goal prompt ---

SPEC_DIR = "docs/specs/todo/demo"
# The shape spec:create writes: the ticket list, then a sentence naming tickets already Done.
FIRST_LINE = (
    "Execute spec demo on branch spec/demo: {tickets}, in that order. Tickets T7, T8 and T9 are Done "
    "before this run; leave their commits and plan rows alone. Stop before spec:review.\n"
)
DONE_WHEN = "<done_when>\n2. `make lint` exits 0. {checks}\n</done_when>\n"


def goal_prompt(git_repo, tickets="T1, T2, T3", checks=""):
    git_repo.write(f"{SPEC_DIR}/goal-prompt.md", FIRST_LINE.format(tickets=tickets) + DONE_WHEN.format(checks=checks))


def goal_problems(capsys):
    return [line for line in capsys.readouterr().err.splitlines() if line.startswith("goal-prompt:")]


@pytest.mark.parametrize("status", ["Done", "Blocked"])
def test_plan_check_names_a_listed_ticket_the_plan_has_as_done_or_blocked(git_repo, capsys, status):
    plan.set_status(git_repo.root / SPEC_DIR / "implementation-plan.md", "T2", status, "x")
    goal_prompt(git_repo)
    assert main(["plan-check", "demo"]) == 1
    assert goal_problems(capsys) == [f"goal-prompt: lists T2, which the plan has as {status}"]


def test_plan_check_names_a_listed_ticket_the_plan_does_not_have(git_repo, capsys):
    goal_prompt(git_repo, tickets="T1, T2, T3, T4")
    assert main(["plan-check", "demo"]) == 1
    assert goal_problems(capsys) == ["goal-prompt: lists T4, which the plan has as absent"]


def test_plan_check_names_a_pending_ticket_the_goal_prompt_omits(git_repo, capsys):
    goal_prompt(git_repo, tickets="T1, T3")
    assert main(["plan-check", "demo"]) == 1
    assert goal_problems(capsys) == ["goal-prompt: omits T2, which the plan has as Pending"]


def test_plan_check_names_a_needs_mark_for_a_ticket_outside_the_plan(git_repo, capsys):
    goal_prompt(git_repo, checks="`guard docs-check` exits 0 (needs T3 Done). `make site` exits 0 (needs T6 Done).")
    assert main(["plan-check", "demo"]) == 1
    assert goal_problems(capsys) == ["goal-prompt: a check needs T6 Done, and T6 is not a ticket in this plan"]


def test_plan_check_does_not_read_the_template_placeholder_as_a_needs_mark(git_repo, capsys):
    goal_prompt(git_repo, checks="A command marked `(needs <ticket> Done)` runs only when that ticket is Done.")
    main(["plan-check", "demo"])
    assert goal_problems(capsys) == []


def test_plan_check_passes_a_plan_whose_goal_prompt_is_not_written_yet(git_repo, capsys):
    main(["plan-check", "demo"])
    assert goal_problems(capsys) == []


def test_the_launch_reference_quotes_the_next_batch_kickoff_the_guard_sends():
    from rubric.batches import kickoff

    launch = Path(__file__).resolve().parents[2] / "plugin/references/specs/launch.md"
    line = kickoff("<specsRoot>/todo/<spec-name>/goal-prompt.md", ["<T1>", "<T2>", "<T3>"])
    assert line in launch.read_text(encoding="utf-8").splitlines()


def test_plan_check_names_a_goal_prompt_whose_first_line_has_no_ticket_list(git_repo, capsys):
    git_repo.write(f"{SPEC_DIR}/goal-prompt.md", "Run the demo spec.\n" + DONE_WHEN.format(checks=""))
    assert main(["plan-check", "demo"]) == 1
    assert goal_problems(capsys) == ["goal-prompt: cannot read the ticket list on its first line"]


# --- 530: the Proved line ---


def section(ticket: str, kind: str, proved: str = "") -> str:
    return (
        f"### {ticket}: Title\n\n**Skill:** none\n**Docs:** none\n**Depends on:** none\n**Type:** {kind}\n\n"
        f"Build it.\n\n**RED:** `pytest tests/test_app.py`\n**RED files:** tests/test_app.py\n{proved}\n"
        "**Acceptance criteria:**\n- [ ] `pytest tests/test_app.py` passes\n\n"
    )


def plan_text(*tickets: tuple[str, str, str, str]) -> str:
    rows = "".join(f"| {t} | {status} | - | - |\n" for t, status, _, _ in tickets)
    body = "".join(section(t, kind, proved) for t, _, kind, proved in tickets)
    return (
        "# Demo plan\n\n**Spec:** demo\n\n## Completion Status\n\n"
        "| Ticket | Status | Completed Date | Notes |\n|--------|--------|----------------|-------|\n"
        f"{rows}\n## Tickets\n\n{body}## Open questions\n\n"
        "| # | Ticket | Question | Asked by |\n|---|--------|----------|----------|\n"
    )


def test_plan_check_accepts_a_proved_line_that_says_why_the_proof_was_not_run(git_repo, capsys):
    git_repo.write(PLAN_FILE, plan_text(("T1", "Pending", "test", "**Proved:** not run (the tests need .env)\n")))

    code = main(["plan-check", "demo"])

    assert [line for line in capsys.readouterr().err.splitlines() if "Proved" in line] == []
    assert code == 0


# --- plan-checks-rv-3: every ticket the batch runner will run ---

T2_ORDER_ROW = "| 2 | T2 | Two | Low | None |\n"
T2_STATUS_ROW = "| T2 | Pending | - | - |\n"


def with_t2_status(word: str, text: str = PLAN) -> str:
    assert T2_STATUS_ROW in text
    return text.replace(T2_STATUS_ROW, f"| T2 | {word} | - | - |\n")


def test_plan_check_names_an_unsettled_ticket_that_has_no_execution_order_row(git_repo, capsys):
    from rubric.batches import _remaining

    assert T2_ORDER_ROW in PLAN
    path = git_repo.write(PLAN_FILE, PLAN.replace(T2_ORDER_ROW, ""))
    assert _remaining(path) == ["T1", "T3"]  # the batch runner would never run T2
    assert plan_check("demo") == 1
    captured = capsys.readouterr()
    assert (captured.out, captured.err) == ("", "T2: has no Execution Order row, so no batch would run it\n")


def test_plan_check_names_a_settled_ticket_that_has_no_execution_order_row(git_repo, capsys):
    git_repo.write(PLAN_FILE, with_t2_status("Done").replace(T2_ORDER_ROW, ""))
    assert plan_check("demo") == 1
    assert capsys.readouterr().err == "T2: has no Execution Order row\n"


def test_plan_check_names_an_execution_order_row_that_has_no_completion_status_row(git_repo, capsys):
    git_repo.write(PLAN_FILE, PLAN.replace(T2_STATUS_ROW, ""))
    assert plan_check("demo") == 1
    assert capsys.readouterr().err == "T2: has an Execution Order row and no Completion Status row\n"


@pytest.mark.parametrize("word", ["Todo", "In progress", "pending"])
def test_plan_check_names_a_status_the_workflow_does_not_write_and_still_checks_the_ticket(git_repo, capsys, word):
    from rubric.batches import _remaining

    path = git_repo.write(PLAN_FILE, with_t2_status(word, t2_without(T2_LINES["RED"])))
    assert "T2" in _remaining(path)  # the batch runner would run it
    assert plan_check("demo") == 1
    assert capsys.readouterr().err.splitlines() == [
        f"T2: status {word} is not one of Pending, Done, Already done, Blocked",
        "T2: missing the RED: line",
    ]


def test_plan_check_skips_the_section_of_a_ticket_that_is_already_done(git_repo, capsys):
    git_repo.write(PLAN_FILE, with_t2_status("Already done", t2_without(T2_LINES["RED"])))
    assert plan_check("demo") == 0
    captured = capsys.readouterr()
    assert (captured.out, captured.err) == ("plan consistent\n", "")


def test_plan_check_names_an_unsettled_ticket_the_goal_prompt_omits_whatever_its_status_word(git_repo, capsys):
    git_repo.write(PLAN_FILE, with_t2_status("In progress"))
    goal_prompt(git_repo, tickets="T1, T3")
    assert plan_check("demo") == 1
    assert goal_problems(capsys) == ["goal-prompt: omits T2, which the plan has as In progress"]


@pytest.mark.parametrize("value", ["tests", "behaviour", "`unit test`"])
def test_plan_check_names_a_type_the_workflow_does_not_define(git_repo, capsys, value):
    git_repo.write(PLAN_FILE, t2_without(T2_LINES["Type"], f"**Type:** {value}\n"))
    assert plan_check("demo") == 1
    captured = capsys.readouterr()
    assert (captured.out, captured.err) == (
        "",
        f"T2: Type {value.strip('`')} is not one of test, test-gap, stand-in, refactor\n",
    )


@pytest.mark.parametrize("value", ["Test", "`test`", "TEST"])
def test_plan_check_holds_a_test_type_in_backticks_or_capitals_to_the_test_ticket_lines(git_repo, capsys, value):
    head, t2 = PLAN.split("### T2: Two\n")
    swaps = {"Type": f"**Type:** {value}\n", "RED files": "**RED files:** none\n"}
    for label, instead in swaps.items():
        assert T2_LINES[label] in t2
        t2 = t2.replace(T2_LINES[label], instead, 1)
    git_repo.write(PLAN_FILE, head + "### T2: Two\n" + t2)
    assert plan_check("demo") == 1
    assert capsys.readouterr().err.splitlines() == ["T2: a test ticket needs RED files"]


@pytest.mark.parametrize("value", ["test-gap", "Stand-in", "`refactor`"])
def test_plan_check_accepts_each_type_the_workflow_defines(git_repo, capsys, value):
    git_repo.write(PLAN_FILE, t2_without(T2_LINES["Type"], f"**Type:** {value}\n"))
    assert plan_check("demo") == 0
    captured = capsys.readouterr()
    assert (captured.out, captured.err) == ("plan consistent\n", "")
