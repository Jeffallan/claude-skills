import json
import re
import stat
import sys

from conftest import commit_plan
import pytest
from rubric import plan
from rubric.__main__ import main

# A stand-in for the claude binary. It logs its argv, and for a /goal prompt it marks the
# named tickets in the plan according to FAKE_MODE, then prints `--output-format json` output.
FAKE = r"""#!PYTHON
import json, os, re, sys
from pathlib import Path
args = sys.argv[1:]
with open(os.environ["FAKE_LOG"], "a") as log:
    log.write(json.dumps(args) + "\n")
prompt = args[args.index("-p") + 1]
mode = os.environ.get("FAKE_MODE", "ok")
result, code = "compacted", 0
if prompt.startswith("/goal"):
    tickets = re.search(r"tickets ([A-Z0-9, ]+?)\)", prompt).group(1).split(", ")
    plan = Path("docs/specs/todo/demo/implementation-plan.md")
    text = plan.read_text()
    for t in tickets:
        if mode == "stall":
            break
        status = "Blocked" if (mode == "block-t2" and t == "T2") else "Done"
        text = text.replace(f"| {t} | Pending | - | - |", f"| {t} | {status} | - | x |")
    plan.write_text(text)
    result = "BLOCKED: environment broken" if mode == "blocked" else "All done: evidence ..."
    code = 1 if mode == "exit1" else 0
print(json.dumps({"type": "result", "session_id": "S1", "result": result, "is_error": code != 0}))
sys.exit(code)
"""


def fake_claude(tmp_path, monkeypatch, mode="ok"):
    body = FAKE.replace("PYTHON", sys.executable)
    if sys.platform == "win32":
        py_path = tmp_path / "claude.py"
        py_path.write_text(body, encoding="utf-8")
        path = tmp_path / "claude.cmd"
        path.write_text(f'@echo off\r\n"{sys.executable}" "{py_path}" %*\r\n', encoding="utf-8")
    else:
        path = tmp_path / "claude"
        path.write_text(body, encoding="utf-8")
        path.chmod(path.stat().st_mode | stat.S_IEXEC)
    log = tmp_path / "calls.jsonl"
    monkeypatch.setenv("FAKE_LOG", str(log))
    monkeypatch.setenv("FAKE_MODE", mode)
    return str(path), log


def calls(log):
    return [json.loads(x) for x in log.read_text().splitlines()]


def goal_prompt(git_repo):
    git_repo.write("docs/specs/todo/demo/goal-prompt.md", "<done_when>...</done_when>\n")
    git_repo.commit("goal prompt")  # spec:create commits it in a real spec


def statuses(git_repo):
    rows = plan.status_rows(git_repo.root / "docs/specs/todo/demo/implementation-plan.md")
    return {t: r[1] for t, r in rows.items()}


def test_runs_batches_in_order_one_process_each(git_repo, capsys, tmp_path, monkeypatch):
    goal_prompt(git_repo)
    claude, log = fake_claude(tmp_path, monkeypatch)
    assert main(["run-batches", "demo", "--batch-size", "2", "--claude", claude]) == 0
    seen = calls(log)
    prompts = [c[c.index("-p") + 1] for c in seen]
    assert prompts[0].startswith("/goal ") and "tickets T1, T2)" in prompts[0]
    assert "tickets T3)" in prompts[1]
    assert len(seen) == 2  # one fresh process per batch (rv-22)
    assert statuses(git_repo) == {"T1": "Done", "T2": "Done", "T3": "Done"}
    assert "every ticket is Done or Blocked" in capsys.readouterr().out


def test_every_call_carries_the_write_deny_set(git_repo, capsys, tmp_path, monkeypatch):
    goal_prompt(git_repo)
    git_repo.write(
        ".claude/workflow-config.json",
        json.dumps({"goal": {"batchSize": 3, "deny": ["mcp__jira__createIssue"]}}),
    )
    git_repo.commit("config")
    claude, log = fake_claude(tmp_path, monkeypatch)
    assert main(["run-batches", "demo", "--claude", claude]) == 0
    for c in calls(log):
        denied = [c[i + 1] for i, a in enumerate(c) if a == "--disallowedTools"]
        for rule in (
            "AskUserQuestion",
            "Bash(git push:*)",
            "Bash(gh pr merge:*)",
            "Bash(gh issue close:*)",
            *(f"Bash(gh pr {v}:*)" for v in ("close", "reopen", "ready")),
            *(f"Bash(gh issue {v}:*)" for v in ("reopen", "delete", "transfer")),
            *(f"Bash(gh api {gap}{flag}*)" for flag in ("-X", "-f", "-F", "--method", "--field") for gap in ("", "* ")),
            "Bash(gh api * --raw-field*)",
            "Bash(gh api * --input*)",
            *(f"Bash(gh project {v}:*)" for v in ("item-add", "item-create", "edit", "unlink")),
            "Bash(gh release:*)",
            "Bash(*guard.pyz* decide *)",
            "Bash(*ticket_guard* decide *)",
            "Bash(*runtime* decide *)",
            "Bash(git rebase:*)",
            "Bash(git reset:*)",
            "Bash(git commit --amend:*)",
            "ScheduleWakeup",
            "CronCreate",
            "RemoteTrigger",
            "mcp__jira__createIssue",
        ):
            assert rule in denied
        assert "Bash(gh api * -X POST *)" not in denied
    assert "tickets T1, T2, T3)" in calls(log)[0][calls(log)[0].index("-p") + 1]


def allowed(call):
    return [call[i + 1] for i, a in enumerate(call) if a == "--allowedTools"]


def test_every_call_allows_the_skill_tool_by_default(git_repo, capsys, tmp_path, monkeypatch):
    goal_prompt(git_repo)
    claude, log = fake_claude(tmp_path, monkeypatch)
    assert main(["run-batches", "demo", "--claude", claude]) == 0
    for c in calls(log):
        assert allowed(c) == ["Skill"]


def test_goal_allow_replaces_the_default_rule(git_repo, capsys, tmp_path, monkeypatch):
    goal_prompt(git_repo)
    git_repo.write(
        ".claude/workflow-config.json",
        json.dumps({"goal": {"allow": ["Skill(my-plugin:ticket-guard)", "Bash(make test)"]}}),
    )
    git_repo.commit("config")
    claude, log = fake_claude(tmp_path, monkeypatch)
    assert main(["run-batches", "demo", "--claude", claude]) == 0
    for c in calls(log):
        assert allowed(c) == ["Skill(my-plugin:ticket-guard)", "Bash(make test)"]


def test_every_call_runs_in_auto_permission_mode(git_repo, capsys, tmp_path, monkeypatch):
    goal_prompt(git_repo)
    claude, log = fake_claude(tmp_path, monkeypatch)
    assert main(["run-batches", "demo", "--batch-size", "2", "--claude", claude]) == 0
    seen = calls(log)
    assert len(seen) == 2  # one process per batch
    for c in seen:
        assert c[c.index("--permission-mode") + 1] == "auto"


def test_permission_mode_and_extra_args_come_from_config(git_repo, capsys, tmp_path, monkeypatch):
    goal_prompt(git_repo)
    git_repo.write(
        ".claude/workflow-config.json",
        json.dumps(
            {
                "goal": {
                    "batchSize": 2,
                    "permissionMode": "acceptEdits",
                    "extraArgs": ["--plugin-dir", "/tmp/build"],
                }
            }
        ),
    )
    git_repo.commit("config")
    claude, log = fake_claude(tmp_path, monkeypatch)
    assert main(["run-batches", "demo", "--claude", claude]) == 0
    for c in calls(log):
        assert c[0] == "-p"  # the prompt stays right after -p, ahead of variadic flags
        assert c[c.index("--permission-mode") + 1] == "acceptEdits"
        assert c[c.index("--plugin-dir") + 1] == "/tmp/build"


def test_bad_extra_args_are_refused_before_any_call(git_repo, capsys, tmp_path, monkeypatch):
    goal_prompt(git_repo)
    git_repo.write(
        ".claude/workflow-config.json",
        json.dumps({"goal": {"extraArgs": "--plugin-dir x"}}),
    )
    git_repo.commit("config")
    claude, log = fake_claude(tmp_path, monkeypatch)
    assert main(["run-batches", "demo", "--claude", claude]) == 1
    assert "goal.extraArgs" in capsys.readouterr().err
    assert not log.exists()


def test_blocked_final_message_stops_the_runner(git_repo, capsys, tmp_path, monkeypatch):
    goal_prompt(git_repo)
    claude, log = fake_claude(tmp_path, monkeypatch, "blocked")
    assert main(["run-batches", "demo", "--batch-size", "1", "--claude", claude]) == 1
    assert len(calls(log)) == 1
    assert "BLOCKED: environment broken" in capsys.readouterr().err


def test_exit_status_is_never_the_judge(git_repo, capsys, tmp_path, monkeypatch):
    goal_prompt(git_repo)
    claude, _ = fake_claude(tmp_path, monkeypatch, "exit1")
    assert main(["run-batches", "demo", "--claude", claude]) == 0
    assert set(statuses(git_repo).values()) == {"Done"}


def test_no_progress_stops_instead_of_looping(git_repo, capsys, tmp_path, monkeypatch):
    goal_prompt(git_repo)
    claude, log = fake_claude(tmp_path, monkeypatch, "stall")
    assert main(["run-batches", "demo", "--claude", claude]) == 1
    assert len(calls(log)) == 1
    assert "no ticket in the batch reached Done or Blocked" in capsys.readouterr().err


def test_blocked_tickets_finish_the_run_and_lead_the_report(git_repo, capsys, tmp_path, monkeypatch):
    goal_prompt(git_repo)
    claude, _ = fake_claude(tmp_path, monkeypatch, "block-t2")
    assert main(["run-batches", "demo", "--claude", claude]) == 0
    out = capsys.readouterr().out
    assert re.search(r"Blocked:\n- T2", out)
    assert out.index("Blocked:\n") < out.index("Done:\n")


def test_nothing_left_runs_nothing(git_repo, capsys, tmp_path, monkeypatch):
    goal_prompt(git_repo)
    for t in ("T1", "T2", "T3"):
        plan.set_status(
            git_repo.root / "docs/specs/todo/demo/implementation-plan.md",
            t,
            "Done",
            "x",
        )
    claude, log = fake_claude(tmp_path, monkeypatch)
    assert main(["run-batches", "demo", "--claude", claude]) == 0
    assert not log.exists()


def test_needs_the_goal_prompt(git_repo, capsys, tmp_path, monkeypatch):
    claude, _ = fake_claude(tmp_path, monkeypatch)
    assert main(["run-batches", "demo", "--claude", claude]) == 1
    assert "goal-prompt.md" in capsys.readouterr().err


def test_blocked_rows_left_uncommitted_are_committed_at_the_end(git_repo, capsys, tmp_path, monkeypatch):
    goal_prompt(git_repo)
    claude, _ = fake_claude(tmp_path, monkeypatch, "block-t2")
    assert main(["run-batches", "demo", "--claude", claude]) == 0
    assert git_repo.git("status", "--porcelain") == ""
    assert git_repo.git("log", "-1", "--format=%s") == "docs(demo): record Blocked rows in the plan"


def test_commit_plan_refuses_other_changes_and_skips_a_clean_plan(git_repo, capsys):
    assert commit_plan("demo") == 0
    assert "nothing to commit" in capsys.readouterr().out
    plan.set_status(
        git_repo.root / "docs/specs/todo/demo/implementation-plan.md",
        "T2",
        "Blocked",
        "x",
    )
    git_repo.write("src/app.py", "changed\n")
    assert commit_plan("demo") == 1
    assert "src/app.py" in capsys.readouterr().err
    git_repo.git("checkout", "--", "src/app.py")
    before = git_repo.head()
    assert commit_plan("demo") == 0
    assert git_repo.head() != before and git_repo.git("status", "--porcelain") == ""


def denied_by(rules, command):
    """Claude Code's Bash rule match: `:*` is a prefix match, `*` matches any text."""
    from fnmatch import fnmatchcase

    pats = [r[5:-1].replace(":*", "*") for r in rules if r.startswith("Bash(")]
    return any(fnmatchcase(command, p) for p in pats)


@pytest.mark.parametrize(
    "command",
    [
        "gh api repos/o/r/issues -ftitle=x",
        "gh api repos/o/r/issues -Fbody=@f",
        "gh api -f title=x repos/o/r/issues",
        "gh api -Fbody=@f repos/o/r/issues",
        "gh api repos/o/r/issues -f title=x",
        "gh api -XPOST repos/o/r/issues",
        "gh api repos/o/r/issues -X POST",
        "gh api repos/o/r/issues --method=POST",
        "gh api repos/o/r/issues --field title=x",
        "gh api repos/o/r/issues --raw-field title=x",
        "gh api repos/o/r/issues --input body.json",
        *(
            f"gh project {verb} 1 --owner o"
            for verb in (
                "close",
                "copy",
                "create",
                "delete",
                "edit",
                "field-create",
                "field-delete",
                "item-add",
                "item-archive",
                "item-create",
                "item-delete",
                "item-edit",
                "link",
                "mark-template",
                "unlink",
            )
        ),
    ],
)
def test_deny_set_blocks_gh_writes(command):
    from rubric.batches import DENY

    assert denied_by(DENY, command)


@pytest.mark.parametrize(
    "command",
    [
        "gh api repos/o/my-fork/issues",
        "gh api repos/o/r-Xtra/pulls",
        "gh api repos/o/r/issues --jq .[].title",
        "gh project view 1 --owner o",
        "gh project item-list 1 --owner o",
        "gh project field-list 1 --owner o",
        "gh project list --owner o",
    ],
)
def test_deny_set_allows_gh_reads(command):
    from rubric.batches import DENY

    assert not denied_by(DENY, command)


@pytest.mark.parametrize(
    "command",
    [
        'python3 "/plugins/fullstack-dev-skills/runtime/guard.pyz" decide F1 wontfix --spec demo',
        "PYTHONPATH=runtime python3 -m ticket_guard decide F1 wontfix",
        "python3 runtime decide F1 wontfix",
        "cd /plugin && python3 ./runtime decide T2 accepted",
        "guard decide T2 accepted --spec demo",  # the guard() shell function the commands define
    ],
)
def test_deny_set_blocks_every_way_to_call_decide(command):
    from rubric.batches import DENY

    assert denied_by(DENY, command)


@pytest.mark.parametrize(
    "command",
    [
        'python3 "/plugins/fullstack-dev-skills/runtime/guard.pyz" decisions import demo',
        "PYTHONPATH=runtime python3 -m ticket_guard decisions import demo",
        "cd /plugin && python3 ./runtime decisions import demo",
        "guard decisions import demo",
    ],
)
def test_deny_set_blocks_decisions_import_but_not_export(command):
    """Import turns a committed file a goal run could edit into trusted decisions; export only copies them out."""
    from rubric.batches import DENY

    assert denied_by(DENY, command)
    assert not denied_by(DENY, command.replace("import", "export"))


def test_kickoff_reserves_blocked_for_spec_wide_stops():
    """A ticket-level stop ends the batch normally; only a spec-wide stop earns BLOCKED:."""
    from rubric.batches import kickoff

    text = kickoff("docs/specs/todo/demo/goal-prompt.md", ["T1", "T2"])
    assert "each Done or Blocked with its reason" in text
    assert "names a spec-wide stop from <stops>" in text
    assert "in that file. A Blocked ticket is a normal finish: it needs no BLOCKED: line." in text


@pytest.mark.parametrize("which", ["batch", "whole"])
def test_the_kickoff_judges_only_the_completion_status_table(which):
    """The stop is decided by the plan's table alone; evidence and findings go to the owner, not the evaluator."""
    from rubric.batches import kickoff, whole_kickoff

    goal = "docs/specs/todo/demo/goal-prompt.md"
    text = kickoff(goal, ["T1", "T2"]) if which == "batch" else whole_kickoff(goal)
    assert "<done_when>" not in text
    assert "shows the evidence" not in text
    assert "Completion Status table" in text
    assert "Nothing else decides the stop" in text


def test_says_the_batch_is_running_after_the_batch_line(git_repo, capsys, tmp_path, monkeypatch):
    goal_prompt(git_repo)
    claude, _ = fake_claude(tmp_path, monkeypatch)
    main(["run-batches", "demo", "--batch-size", "2", "--claude", claude])
    lines = capsys.readouterr().out.splitlines()
    i = lines.index("batch: T1, T2")
    assert lines[i + 1].startswith("running: a headless Claude session is working on this batch")


GOAL_FILE = "docs/specs/todo/demo/goal-prompt.md"
WHOLE = (
    f"/goal Every ticket in {GOAL_FILE} is Done or Blocked with its reason in the Completion Status table of the "
    "plan beside it, and your latest message shows that table, or your latest message starts with BLOCKED: and "
    "names a spec-wide stop from <stops> in that file. A Blocked ticket is a normal finish: it needs no "
    "BLOCKED: line. Nothing else decides the stop: test results, the report and review findings are reported "
    "for the owner, never judged here. Read that file first, and again after any compaction."
)


def launched(capsys, *args):
    """Exit code and stdout of `guard launch`; an unknown command counts as its argparse exit code."""
    try:
        code = main(["launch", *args])
    except SystemExit as exc:
        code = exc.code
    return code, capsys.readouterr().out


def argv_of(printed):
    """The argv a shell would build from the printed command, from `claude` on (the `cd ... &&` prefix left out)."""
    import shlex

    from rubric.batches import CD_TOP

    return shlex.split(printed.removeprefix(CD_TOP).replace("\\\n", " "))


def test_launch_prints_the_whole_spec_command_with_the_flags_run_batches_passes(git_repo, capsys):
    from rubric.batches import claude_args

    goal_prompt(git_repo)
    git_repo.write(
        ".claude/workflow-config.json",
        json.dumps(
            {
                "goal": {
                    "permissionMode": "acceptEdits",
                    "extraArgs": ["--plugin-dir", "/tmp/my build"],
                    "deny": ["mcp__jira__createIssue"],
                }
            }
        ),
    )
    git_repo.commit("config")
    code, out = launched(capsys, "demo")
    assert code == 0
    argv = argv_of(out)
    assert argv[0] == "claude"
    assert argv[1:-2] == claude_args(git_repo.root)
    assert argv[argv.index("--plugin-dir") + 1] == "/tmp/my build"
    assert "mcp__jira__createIssue" in argv
    assert argv[-2:] == ["--", WHOLE]


def test_launch_prints_one_flag_per_line_and_ends_with_the_quoted_kickoff(git_repo, capsys):
    goal_prompt(git_repo)
    code, out = launched(capsys, "demo", "--claude", "/opt/my tools/claude")
    assert code == 0
    lines = out.splitlines()
    assert lines[0] == "cd \"$(git rev-parse --show-toplevel)\" && '/opt/my tools/claude' \\"
    assert lines[1] == "  --permission-mode auto \\"
    assert "  --disallowedTools 'Bash(git push:*)' \\" in lines
    assert "  --allowedTools Skill \\" in lines
    assert all(line.endswith(" \\") for line in lines[:-1])
    assert lines[-1] == f"  -- '{WHOLE}'"


def test_launch_batch_names_the_next_tickets_that_are_neither_done_nor_blocked(git_repo, capsys):
    from rubric.batches import claude_args, kickoff

    goal_prompt(git_repo)
    plan_file = git_repo.root / "docs/specs/todo/demo/implementation-plan.md"
    plan.set_status(plan_file, "T1", "Done", "x")
    code, out = launched(capsys, "demo", "--batch")
    assert code == 0
    argv = argv_of(out)
    assert argv[1:-2] == claude_args(git_repo.root)
    assert argv[-2:] == ["--", kickoff(GOAL_FILE, ["T2", "T3"])]
    plan.set_status(plan_file, "T2", "Blocked", "x")
    code, out = launched(capsys, "demo", "--batch", "--batch-size", "1")
    assert code == 0
    assert argv_of(out)[-1] == kickoff(GOAL_FILE, ["T3"])


def test_launch_batch_size_comes_from_config(git_repo, capsys):
    from rubric.batches import kickoff

    goal_prompt(git_repo)
    git_repo.write(".claude/workflow-config.json", json.dumps({"goal": {"batchSize": 2}}))
    git_repo.commit("config")
    code, out = launched(capsys, "demo", "--batch")
    assert code == 0
    assert argv_of(out)[-1] == kickoff(GOAL_FILE, ["T1", "T2"])


def test_launch_batch_refuses_when_every_ticket_is_done_or_blocked(git_repo, capsys):
    goal_prompt(git_repo)
    for t in ("T1", "T2", "T3"):
        plan.set_status(git_repo.root / "docs/specs/todo/demo/implementation-plan.md", t, "Done", "x")
    code, out = launched(capsys, "demo")
    assert (code, out[-len(WHOLE) - 2 :]) == (0, f"{WHOLE}'\n")  # the whole-spec form needs no open ticket
    try:
        code = main(["launch", "demo", "--batch"])
    except SystemExit as exc:
        code = exc.code
    captured = capsys.readouterr()
    assert (code, captured.out) == (1, "")
    assert "every ticket is Done or Blocked; there is no next batch to launch" in captured.err


def test_launch_needs_the_goal_prompt(git_repo, capsys):
    try:
        code = main(["launch", "demo"])
    except SystemExit as exc:
        code = exc.code
    captured = capsys.readouterr()
    assert (code, captured.out) == (1, "")
    assert "launch needs" in captured.err and "goal-prompt.md" in captured.err


@pytest.mark.parametrize("form", [[], ["--batch"]])
def test_launch_output_is_valid_shell(git_repo, capsys, tmp_path, form):
    import subprocess

    goal_prompt(git_repo)
    code, out = launched(capsys, "demo", *form)
    assert code == 0
    script = tmp_path / "launch.sh"
    script.write_text(out, encoding="utf-8")
    checked = subprocess.run(["bash", "-n", str(script)], capture_output=True, text=True, check=False)
    assert (checked.returncode, checked.stderr) == (0, "")


def test_the_launch_reference_example_matches_what_launch_prints(git_repo, capsys):
    """launch.md keeps a worked example; its kickoff line and deny flags must be the guard's."""
    from pathlib import Path

    reference = Path(__file__).resolve().parents[2] / "plugin/references/specs/launch.md"
    block = reference.read_text(encoding="utf-8").split("# Whole spec\n")[1].split("```")[0]
    rows = [row for row in block.splitlines() if not row.lstrip().startswith("<")]  # config placeholders
    documented = [a or b for row in rows for a, b in re.findall(r"--disallowedTools (?:'([^']*)'|(\S+))", row)]
    example = next(row for row in rows if row.startswith("  -- ")).removeprefix("  -- ")[1:-1]

    goal_prompt(git_repo)
    code, out = launched(capsys, "demo")
    assert code == 0
    argv = argv_of(out)
    printed = [argv[i + 1] for i, a in enumerate(argv) if a == "--disallowedTools"]
    printed = [rule for rule in printed if not rule.startswith("Edit(")]  # config-dependent: a placeholder row there
    assert sorted(documented) == sorted(printed)
    assert example == argv[-1].replace(GOAL_FILE, "<specsRoot>/todo/<spec-name>/goal-prompt.md")


# --- goal settings: a broken one is refused, an unusual one is shown before launch ---

BOTH = pytest.mark.parametrize("command", [["launch", "demo", "--batch"], ["run-batches", "demo"]], ids=lambda c: c[0])
MODE_WARNING = 'warning: goal.permissionMode is "acceptEdits", not the default "auto"\n'
EXTRA_WARNING = 'warning: goal.extraArgs is not empty: ["--plugin-dir", "/tmp/my build"]\n'


def goal_config(git_repo, goal):
    git_repo.write(".claude/workflow-config.json", json.dumps({"goal": goal}))
    git_repo.commit("config")


def outcome(capsys, tmp_path, monkeypatch, command):
    """Exit code, stdout, stderr and the fake claude's calls; a crash shows as the exit code."""
    claude, log = fake_claude(tmp_path, monkeypatch)
    try:
        code = main([*command, "--claude", claude])
    except Exception as exc:
        code = repr(exc)
    captured = capsys.readouterr()
    return code, captured.out, captured.err, calls(log) if log.exists() else []


@BOTH
@pytest.mark.parametrize("key", ["deny", "allow"])
@pytest.mark.parametrize("value", ["mcp__jira__createIssue", ["Read", 5], {"Read": True}, 7, [["Read"]]], ids=repr)
def test_a_goal_rule_setting_that_is_not_a_list_of_strings_is_refused(
    git_repo, capsys, tmp_path, monkeypatch, command, key, value
):
    goal_prompt(git_repo)
    goal_config(git_repo, {key: value})
    assert outcome(capsys, tmp_path, monkeypatch, command) == (
        1,
        "",
        f"goal.{key} must be a list of strings in .claude/workflow-config.json\n",
        [],
    )


@BOTH
@pytest.mark.parametrize("size", ["0", "-1", "-5"])
def test_a_batch_size_flag_below_one_is_refused(git_repo, capsys, tmp_path, monkeypatch, command, size):
    goal_prompt(git_repo)
    result = outcome(capsys, tmp_path, monkeypatch, [*command, "--batch-size", size])
    assert result == (1, "", f"--batch-size must be a whole number of 1 or more, got {size}\n", [])


@BOTH
@pytest.mark.parametrize("size", [0, -1, "x", "0", -2.5, False, None, [2]], ids=repr)
def test_a_batch_size_setting_that_is_not_a_whole_number_of_one_or_more_is_refused(
    git_repo, capsys, tmp_path, monkeypatch, command, size
):
    goal_prompt(git_repo)
    goal_config(git_repo, {"batchSize": size})
    expected = f"goal.batchSize must be a whole number of 1 or more, got {json.dumps(size)}\n"
    assert outcome(capsys, tmp_path, monkeypatch, command) == (1, "", expected, [])


@BOTH
def test_a_good_batch_size_flag_wins_over_a_broken_batch_size_setting(git_repo, capsys, tmp_path, monkeypatch, command):
    goal_prompt(git_repo)
    goal_config(git_repo, {"batchSize": 0})
    code, out, err, _ = outcome(capsys, tmp_path, monkeypatch, [*command, "--batch-size", "2"])
    assert (code, err) == (0, "")
    assert ("tickets T1, T2)" if command[0] == "launch" else "batch: T1, T2\n") in out


@BOTH
@pytest.mark.parametrize("extra", [["--"], ["--plugin-dir", "/tmp/build", "--"], ["--plugin-dir", "--"]], ids=repr)
def test_an_extra_args_entry_that_is_a_bare_double_dash_is_refused(
    git_repo, capsys, tmp_path, monkeypatch, command, extra
):
    goal_prompt(git_repo)
    goal_config(git_repo, {"extraArgs": extra})
    expected = (
        'goal.extraArgs must not contain "--": it ends the options, '
        "so the deny rules after it would be read as prompt text\n"
    )
    assert outcome(capsys, tmp_path, monkeypatch, command) == (1, "", expected, [])


@pytest.mark.parametrize("form", [[], ["--batch"]])
def test_launch_warns_about_a_permission_mode_that_is_not_the_default_and_prints_the_same_command(
    git_repo, capsys, tmp_path, monkeypatch, form
):
    goal_prompt(git_repo)
    _, default, _, _ = outcome(capsys, tmp_path, monkeypatch, ["launch", "demo", *form])
    goal_config(git_repo, {"permissionMode": "acceptEdits"})
    code, out, err, _ = outcome(capsys, tmp_path, monkeypatch, ["launch", "demo", *form])
    assert (code, err) == (0, MODE_WARNING)
    assert out == default.replace("--permission-mode auto", "--permission-mode acceptEdits")
    assert argv_of(out)[1:3] == ["--permission-mode", "acceptEdits"]


def test_launch_warns_about_extra_args_and_prints_the_same_command(git_repo, capsys, tmp_path, monkeypatch):
    goal_prompt(git_repo)
    _, default, _, _ = outcome(capsys, tmp_path, monkeypatch, ["launch", "demo"])
    goal_config(git_repo, {"extraArgs": ["--plugin-dir", "/tmp/my build"]})
    code, out, err, _ = outcome(capsys, tmp_path, monkeypatch, ["launch", "demo"])
    assert (code, err) == (0, EXTRA_WARNING)
    mode_line = "  --permission-mode auto \\\n"
    assert out == default.replace(mode_line, mode_line + "  --plugin-dir '/tmp/my build' \\\n")
    assert argv_of(out)[3:5] == ["--plugin-dir", "/tmp/my build"]


def test_launch_prints_one_warning_line_for_each_unusual_setting(git_repo, capsys, tmp_path, monkeypatch):
    goal_prompt(git_repo)
    goal_config(git_repo, {"permissionMode": "acceptEdits", "extraArgs": ["--plugin-dir", "/tmp/my build"]})
    code, out, err, _ = outcome(capsys, tmp_path, monkeypatch, ["launch", "demo"])
    assert (code, err) == (0, MODE_WARNING + EXTRA_WARNING)
    assert argv_of(out)[1:5] == ["--permission-mode", "acceptEdits", "--plugin-dir", "/tmp/my build"]


def test_run_batches_warns_once_about_each_unusual_setting_before_the_first_batch(
    git_repo, capsys, tmp_path, monkeypatch
):
    goal_prompt(git_repo)
    goal_config(git_repo, {"permissionMode": "acceptEdits", "extraArgs": ["--plugin-dir", "/tmp/my build"]})
    code, out, err, seen = outcome(capsys, tmp_path, monkeypatch, ["run-batches", "demo", "--batch-size", "2"])
    assert (code, err) == (0, MODE_WARNING + EXTRA_WARNING)
    assert out.startswith("batch: T1, T2\nrunning: ")
    assert len(seen) == 2  # one process per batch: the warnings do not repeat per call
    assert all(c[c.index("--permission-mode") + 1] == "acceptEdits" for c in seen)


def test_an_empty_permission_mode_is_warned_about_not_refused(git_repo, capsys, tmp_path, monkeypatch):
    goal_prompt(git_repo)
    goal_config(git_repo, {"permissionMode": ""})
    code, out, err, _ = outcome(capsys, tmp_path, monkeypatch, ["launch", "demo"])
    assert (code, err) == (0, 'warning: goal.permissionMode is "", not the default "auto"\n')
    assert argv_of(out)[1:3] == ["--permission-mode", ""]


@pytest.mark.parametrize(
    "goal",
    [
        None,
        {"permissionMode": "auto", "extraArgs": [], "deny": [], "batchSize": 3},
        {"extraArgs": None, "deny": None, "allow": None},
        {"deny": ["mcp__jira__createIssue"], "allow": ["Read"], "batchSize": 1},
    ],
    ids=["no config file", "the defaults written out", "null settings", "usual settings"],
)
@pytest.mark.parametrize("command", [["launch", "demo"], ["launch", "demo", "--batch"], ["run-batches", "demo"]])
def test_the_default_and_usual_settings_print_no_warning(git_repo, capsys, tmp_path, monkeypatch, goal, command):
    goal_prompt(git_repo)
    if goal is not None:
        goal_config(git_repo, goal)
    code, _, err, _ = outcome(capsys, tmp_path, monkeypatch, command)
    assert (code, err) == (0, "")


@BOTH
@pytest.mark.parametrize("key", ["deny", "allow"])
@pytest.mark.parametrize("value", ["", False, 0, {}, []], ids=repr)
def test_an_empty_goal_rule_setting_reads_as_unset(git_repo, capsys, tmp_path, monkeypatch, command, key, value):
    """v0.5.4 read these as nothing set, so a config that holds one still starts a run."""
    goal_prompt(git_repo)
    goal_config(git_repo, {key: value})
    code, _, err, _ = outcome(capsys, tmp_path, monkeypatch, command)
    assert (code, err) == (0, "")


def test_a_refusal_prints_its_own_line_and_no_warning_or_command(git_repo, capsys, tmp_path, monkeypatch):
    goal_prompt(git_repo)
    goal_config(git_repo, {"permissionMode": "acceptEdits", "deny": "mcp__jira__createIssue"})
    result = outcome(capsys, tmp_path, monkeypatch, ["launch", "demo"])
    assert result == (1, "", "goal.deny must be a list of strings in .claude/workflow-config.json\n", [])


def test_launch_batch_size_two_with_three_open_tickets_names_the_first_two(git_repo, capsys):
    from rubric.batches import kickoff

    goal_prompt(git_repo)
    code, out = launched(capsys, "demo", "--batch", "--batch-size", "2")
    assert code == 0
    assert argv_of(out)[-1] == kickoff(GOAL_FILE, ["T1", "T2"])


def test_the_whole_spec_launch_does_not_read_the_batch_size(git_repo, capsys, tmp_path, monkeypatch):
    goal_prompt(git_repo)
    goal_config(git_repo, {"batchSize": 0})
    code, out, err, _ = outcome(capsys, tmp_path, monkeypatch, ["launch", "demo"])
    assert (code, err, argv_of(out)[-1]) == (0, "", WHOLE)


@pytest.mark.parametrize("size", ["2", 2.5, 2], ids=repr)
def test_a_batch_size_setting_an_older_version_read_as_a_number_still_works(git_repo, capsys, size):
    goal_prompt(git_repo)
    goal_config(git_repo, {"batchSize": size})
    from rubric.batches import kickoff

    code, out = launched(capsys, "demo", "--batch")
    assert code == 0
    assert argv_of(out)[-1] == kickoff(GOAL_FILE, ["T1", "T2"])
