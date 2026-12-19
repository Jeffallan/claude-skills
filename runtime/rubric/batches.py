"""`rubric run-batches`: headless next-batch goal runs, one fresh `claude -p` process per batch (rv-22)."""

from __future__ import annotations

import json
from pathlib import Path, PurePosixPath, PureWindowsPath
import posixpath
import shlex
import shutil
import subprocess
import sys
from typing import Any

from rubric import plan, settings
from rubric.errors import GuardError
from rubric.gitutil import top

# Writes-only deny set (answer 98), passed on every `claude -p` call. Provisional: the pilot
# confirms each pattern. Tracker MCP write tools differ per tracker, so they come from goal.deny.
DENY = (
    "AskUserQuestion",
    "Bash(git push:*)",
    "Bash(git tag:*)",
    # A goal run once dropped and squashed spec-branch commits (pilot F7); rubric block resets
    # through its own subprocess, not the Bash tool.
    "Bash(git rebase:*)",
    "Bash(git reset:*)",
    "Bash(git commit --amend:*)",
    "Bash(git config:*)",  # it sets branch.<name>.specBase, the review base
    *(
        f"Bash(gh pr {verb}:*)"
        for verb in (
            "create",
            "merge",
            "comment",
            "review",
            "edit",
            "close",
            "reopen",
            "ready",
        )
    ),
    *(
        f"Bash(gh issue {verb}:*)"
        for verb in (
            "create",
            "edit",
            "close",
            "comment",
            "reopen",
            "delete",
            "transfer",
        )
    ),
    # Any method or field flag, attached or not (-XPOST, -ftitle=x; -f implies POST): GH5.
    # The space before the flag keeps a path such as repos/o/my-fork from matching.
    *(
        f"Bash(gh api {gap}{flag}*)"
        for flag in ("-X", "-f", "-F", "--method", "--field", "--raw-field", "--input")
        for gap in ("", "* ")
    ),
    # A goal run has no reason to change a Project; list, view, field-list and item-list read.
    *(
        f"Bash(gh project {verb}:*)"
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
    "Bash(gh release:*)",
    # an older plugin version's guard.pyz, still on disk in the plugin cache, writes the same decision store
    "Bash(*guard.pyz* decide *)",
    "Bash(*ticket_guard* decide *)",
    "Bash(*runtime* decide *)",
    # the shell function `rubric` the commands define, and `python -m rubric`, which the runtime rules miss
    "Bash(*rubric decide *)",
    "Bash(*guard decide *)",  # a guard() shell function never contains guard.pyz
    "Bash(*guard.pyz* decisions import*)",
    "Bash(*ticket_guard* decisions import*)",
    "Bash(*runtime* decisions import*)",
    "Bash(*rubric decisions import*)",
    "Bash(*guard decisions import*)",
    # A review session once scheduled its own wakeup; a goal run's schedule would outlive the run.
    "ScheduleWakeup",
    "CronCreate",
    "RemoteTrigger",
)
SETTLED = plan.SETTLED


def _strings(cwd: Path, key: str, sha: str | None = None) -> list[str]:
    """A list-of-strings setting; a string would otherwise become one flag per character.

    An empty value of any type is an empty list, as v0.5.4 read `false`, `0`, `{}` and `""`; for goal.allow
    that drops the default rule.
    """
    return settings.strings(cwd, key, sha) if settings.get(cwd, key, sha) else []


def _batch_size(cwd: Path, flag: int | None, sha: str | None = None) -> int:
    """`--batch-size`, else goal.batchSize; a size below 1 would slice a wrong or empty batch."""
    name, size = (
        ("--batch-size", flag) if flag is not None else ("goal.batchSize", settings.get(cwd, "goal.batchSize", sha))
    )
    try:
        number = int(size)  # v0.5.4 read "2", 2.5 and true as numbers, so they still are
    except (TypeError, ValueError):
        number = 0
    if number < 1:
        raise GuardError(f"{name} must be a whole number of 1 or more, got {json.dumps(size)}")
    return number


CD_TOP = 'cd "$(git rev-parse --show-toplevel)" && '
RULE_SPECIAL = set("()*?[]")  # read as a pattern in a permission rule, so a path holding one matches nothing


def tickets_dir(cwd: Path, sha: str | None = None) -> str | None:
    """`text.ticketsDir` as a normalized repo-relative folder, or None when unset. A value a repo-relative rule can't
    hold is refused by name: not text, a pattern character, an absolute path, a `..` part, or the repo root itself."""
    tickets = settings.get(cwd, "text.ticketsDir", sha)
    if tickets is not None and not isinstance(tickets, str):
        raise GuardError("text.ticketsDir must be a folder path")
    if not tickets:
        return None
    if set(tickets) & RULE_SPECIAL:
        raise GuardError(f"text.ticketsDir holds a character a permission rule reads as a pattern: {tickets}")
    if PurePosixPath(tickets).is_absolute() or PureWindowsPath(tickets).is_absolute() or tickets.startswith("~"):
        raise GuardError(f"text.ticketsDir must be a folder inside the repository, not an absolute path: {tickets}")
    if ".." in PurePosixPath(tickets.replace("\\", "/")).parts:
        raise GuardError(f"text.ticketsDir must be a folder inside the repository, with no `..` part: {tickets}")
    folder = posixpath.normpath(tickets.replace("\\", "/"))
    if folder == ".":
        raise GuardError(f"text.ticketsDir must name a folder below the repository root, not the root: {tickets}")
    return folder


def _edit_denies(cwd: Path, sha: str | None = None) -> list[str]:
    """The Edit-tool rule for the text tracker's ticket folder, which a goal run must not write. `Edit(...)` covers
    every built-in file-editing tool; `./` resolves against the directory `claude` starts in, which `launch`'s `cd`
    prefix makes the checkout root, so the rule names no machine path.

    shortcut: a shell redirect is not covered (the guard hook these replace did not see shell writes either); upgrade
    when Claude Code can deny a Bash write by path.
    """
    folder = tickets_dir(cwd, sha)
    return [f"Edit(./{folder}/**)"] if folder else []


def claude_args(cwd: Path, sha: str | None = None, warnings: list[str] | None = None) -> list[str]:
    """Flags for every `claude -p` call; the variadic tool lists go last. Settings come from the working tree, or as
    committed at `sha`. An unusual setting is warned about on stderr, or appended to `warnings` when given."""
    mode = settings.get(cwd, "goal.permissionMode", sha)
    extra = settings.get(cwd, "goal.extraArgs", sha) or []
    if not isinstance(mode, str):
        raise GuardError("goal.permissionMode must be a string")
    if not isinstance(extra, list) or not all(isinstance(a, str) for a in extra):
        raise GuardError("goal.extraArgs must be a list of strings")
    if "--" in extra:
        raise GuardError(
            'goal.extraArgs must not contain "--": it ends the options, '
            "so the deny rules after it would be read as prompt text"
        )
    rules = [*DENY, *_strings(cwd, "goal.deny", sha), *_edit_denies(cwd, sha)]
    allow = _strings(cwd, "goal.allow", sha)
    # Both settings shipped unchecked in v0.5.4, so an unusual value is shown, not refused.
    default = settings.DEFAULTS["goal.permissionMode"]
    notes = []
    if mode != default:
        notes.append(f"goal.permissionMode is {json.dumps(mode)}, not the default {json.dumps(default)}")
    if extra:
        notes.append(f"goal.extraArgs is not empty: {json.dumps(extra)}")
    for note in notes:
        if warnings is None:
            print(f"warning: {note}", file=sys.stderr)
        else:
            warnings.append(note)
    return (
        ["--permission-mode", mode, *extra]
        + [arg for rule in rules for arg in ("--disallowedTools", rule)]
        + [arg for rule in allow for arg in ("--allowedTools", rule)]
    )


STOP_ONLY = (
    "Nothing else decides the stop: test results, the report and review findings are reported for the owner, "
    "never judged here. "
)


def kickoff(goal_prompt: str, tickets: list[str]) -> str:
    """The next-batch kickoff: the stop is the plan's table for these tickets, nothing else."""
    return (
        f"/goal The next batch in {goal_prompt} (tickets {', '.join(tickets)}) is each Done or Blocked with its "
        "reason in the Completion Status table of the plan beside it, and your latest message shows that table, "
        "or your latest message starts with BLOCKED: and names a spec-wide stop from <stops> in that file. "
        "A Blocked ticket is a normal finish: it needs no BLOCKED: line. "
        + STOP_ONLY
        + "Do only these tickets, in Execution Order, then stop. Read that file first, and again after any compaction."
    )


def whole_kickoff(goal_prompt: str) -> str:
    """The whole-spec kickoff, word for word the `**Whole spec**` line of references/specs/launch.md."""
    return (
        f"/goal Every ticket in {goal_prompt} is Done or Blocked with its reason in the Completion Status table of "
        "the plan beside it, and your latest message shows that table, or your latest message starts with BLOCKED: "
        "and names a spec-wide stop from <stops> in that file. A Blocked ticket is a normal finish: it needs no "
        "BLOCKED: line. " + STOP_ONLY + "Read that file first, and again after any compaction."
    )


def _settled(state: str) -> bool:
    return state.startswith(SETTLED)


def _state(plan_file: Path, text: str | None = None) -> dict[str, str]:
    rows = plan.status_rows(plan_file) if text is None else plan.status_rows_text(text)
    return {t: (row[1] if len(row) > 1 else "") for t, row in rows.items()}


def _claude(cwd: Path, argv: list[str]) -> dict[str, Any]:
    proc = subprocess.run(
        argv,
        cwd=top(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    try:
        data = json.loads(proc.stdout.strip().splitlines()[-1])
    except (IndexError, json.JSONDecodeError) as exc:
        raise GuardError(
            f"could not read claude's final message (exit {proc.returncode}): {proc.stderr.strip()[-500:]}"
        ) from exc
    return data if isinstance(data, dict) else {}


def report(plan_file: Path) -> str:
    state = _state(plan_file)
    groups: dict[str, list[str]] = {"Blocked": [], "Done": [], "Not done": []}
    for ticket, status in state.items():
        key = "Blocked" if status.startswith(plan.BLOCKED) else "Done" if _settled(status) else "Not done"
        note = plan.status_rows(plan_file)[ticket][3:4]
        groups[key].append(f"- {ticket}: {status}" + (f" ({note[0]})" if key == "Blocked" and note else ""))
    return "\n".join(f"{k}:\n" + "\n".join(v) for k, v in groups.items() if v)


def _spec_files(cwd: Path, spec: str, command: str) -> tuple[Path, str]:
    """The spec's plan file and its goal prompt's path from the repository root. Refuses when uv is not on PATH: the
    goal run calls rubric through `uv run`, so it would stop at its first rubric call (#563)."""
    if shutil.which("uv") is None:
        raise GuardError(
            "uv is not on PATH, and the goal run calls rubric through `uv run`; "
            "install it (https://docs.astral.sh/uv/getting-started/installation/) and run this again"
        )
    spec_dir = settings.spec_dir(cwd, spec)
    plan_file, goal_file = (
        spec_dir / "implementation-plan.md",
        spec_dir / "goal-prompt.md",
    )
    for need in (plan_file, goal_file):
        if not need.is_file():
            raise GuardError(f"{command} needs {need}")
    return plan_file, goal_file.relative_to(top(cwd)).as_posix()


def _remaining(plan_file: Path, text: str | None = None) -> list[str]:
    """Tickets in Execution Order that are neither Done nor Blocked; `text` is the plan as committed on a ref."""
    state = _state(plan_file, text)
    return [t for t in plan.execution_order(plan_file, text) if not _settled(state.get(t, ""))]


def launch(cwd: Path, spec: str, batch: bool = False, batch_size: int | None = None, claude: str = "claude") -> str:
    """The shell command that starts a goal run, with the flags `run_batches` passes, one flag per line."""
    plan_file, goal_rel = _spec_files(cwd, spec, "launch")
    prompt = whole_kickoff(goal_rel)
    if batch:
        size = _batch_size(cwd, batch_size)
        remaining = _remaining(plan_file)
        if not remaining:
            raise GuardError("every ticket is Done or Blocked; there is no next batch to launch")
        prompt = kickoff(goal_rel, remaining[:size])
    lines = [[claude]]
    for arg in claude_args(cwd):
        if arg.startswith("-"):
            lines.append([])
        lines[-1].append(arg)
    lines.append(["--", prompt])
    # the ticketsDir rule is relative to where claude starts, so it starts at the checkout root
    return CD_TOP + " \\\n  ".join(shlex.join(line) for line in lines)


def run_batches(cwd: Path, spec: str, batch_size: int | None = None, claude: str = "claude") -> int:
    plan_file, goal_rel = _spec_files(cwd, spec, "run-batches")
    size = _batch_size(cwd, batch_size)
    deny = claude_args(cwd)
    while True:
        remaining = _remaining(plan_file)
        if not remaining:
            print("every ticket is Done or Blocked\n" + report(plan_file))
            if plan.commit(cwd, spec):
                print(f"committed the plan's Blocked rows: docs({spec}): record Blocked rows in the plan")
            return 0
        # No --resume and no /compact: the goal prompt rebuilds state from the plan and git log.
        batch = remaining[:size]
        print(f"batch: {', '.join(batch)}", flush=True)
        print(
            "running: a headless Claude session is working on this batch. "
            "Nothing prints until it ends, which can take a while.",
            flush=True,
        )
        data = _claude(
            cwd,
            [
                claude,
                "-p",
                kickoff(goal_rel, batch),
                "--output-format",
                "json",
                *deny,
            ],
        )
        message = str(data.get("result") or "").strip()
        # Judge the final message, never the exit status: a -p goal run can report success with
        # the goal unmet after the Stop-hook block cap (answer 63).
        if message.startswith("BLOCKED:"):
            print(f"run stopped:\n{message}\n" + report(plan_file), file=sys.stderr)
            return 1
        after = _state(plan_file)
        if not any(_settled(after.get(t, "")) for t in batch):
            print(
                "no ticket in the batch reached Done or Blocked; stopping. Final message:\n" + message,
                file=sys.stderr,
            )
            return 1
