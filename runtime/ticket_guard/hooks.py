"""Hook entry points for the companion skill. With no marker, or a marker this session
did not claim, every hook prints nothing and exits 0."""

from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
from typing import Any

from ticket_guard import evidence, marker, runs, settings
from ticket_guard.errors import GuardError
from ticket_guard.gitutil import common_guard_dir, git, git_bytes, guard_dir, top
from ticket_guard.specstatus import default_branch

EDIT_TOOLS = {
    "Write": "file_path",
    "Edit": "file_path",
    "MultiEdit": "file_path",
    "NotebookEdit": "notebook_path",
}
CLEAR = "guard marker clear"


def project_dir(payload: dict[str, Any]) -> Path:
    return Path(os.environ.get("CLAUDE_PROJECT_DIR") or payload.get("cwd") or os.getcwd())


def _rel(cwd: Path, file_path: str) -> str | None:
    path = Path(file_path)
    if not path.is_absolute():
        path = Path(cwd) / path
    try:
        return path.resolve().relative_to(top(cwd).resolve()).as_posix()
    except ValueError:
        return None


def _decision(kind: str, reason: str) -> str:
    return json.dumps(
        {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": kind,
                "permissionDecisionReason": reason,
            }
        }
    )


def goal_run(payload: dict[str, Any]) -> bool:
    """Whether a hook error must block: a goal-mode marker this session holds or could claim.

    What is unknown counts: a marker that cannot be read, and a payload that names no session.
    """
    try:
        data = marker.read(project_dir(payload))
    except Exception:
        return True
    session = payload.get("session_id")
    return bool(data) and data.get("mode") == "goal" and (not session or data.get("session_id") in (None, "", session))


def corrupt_state_output(event: str, exc: Exception, cwd: Path | None = None, hook_error: bool = False) -> str:
    """Fail safe when guard state exists but cannot be read, or (`hook_error`) a hook failed in a goal run.

    PreToolUse denies the edit and Stop blocks the stop. PostToolUse cannot undo the edit
    that already ran, so it and SessionStart surface the same one-line warning instead.
    Stop blocks once per fault: a session can't repair the file, so a second block only loops it.
    """
    if hook_error:
        message = (
            f"ticket-guard: hook error: {exc!r}. A goal run is in progress, so the guard blocks this instead of "
            "letting it through unchecked. End your turn with `BLOCKED: guard could not run` and quote this message; "
            "the owner reports the error and reruns the ticket"
        )
    else:
        message = (
            f"ticket-guard: {exc}; the owner repairs the file and retries (removing marker.json discards the ticket). "
            "In a goal run, end your turn with `BLOCKED: guard state unreadable` and name this file"
        )
    message += (
        "; a goal line that rejects that stop is out of date, so the owner relaunches with the current /goal line"
    )
    if event == "pre-tool-use":
        return _decision("deny", message)
    if event == "stop":
        # shortcut: one flag file holding the last fault's text, so the same fault recurring after a repair is not blocked again
        flag = guard_dir(cwd) / "corrupt-stop" if cwd else None
        if flag is None or not (flag.is_file() and flag.read_text(encoding="utf-8") == str(exc)):
            if flag is not None:
                flag.write_text(str(exc), encoding="utf-8")
            return json.dumps({"decision": "block", "reason": message})
        message += ". The guard did not run, so GREEN was not checked"
    return json.dumps({"systemMessage": message})


def _ancestor(cwd: Path, old: str, new: str) -> bool:
    return (
        subprocess.run(["git", "merge-base", "--is-ancestor", old, new], cwd=cwd, capture_output=True).returncode == 0
    )


def _on_this_branch(cwd: Path, sha: str | None) -> bool:
    """`sha` lies between this branch's fork point from the default branch and HEAD; False when git can't tell."""
    if not sha:
        return False
    try:
        fork = git(cwd, "merge-base", "HEAD", default_branch(cwd))
    except GuardError:
        return False
    return _ancestor(cwd, fork, sha) and _ancestor(cwd, sha, "HEAD")


def _frozen_by(cwd: Path, ticket: str, rel: str) -> str | None:
    """The ticket whose latest valid RED froze `rel`: the current ticket first, then an earlier one
    started on this branch whose RED was not a refactor (that records the whole suite)."""
    recs = evidence.current(cwd, ticket)
    red = runs.latest(recs, "red")
    if red is not None and rel in red["test_files"]:
        return ticket
    return earlier_owner(cwd, ticket, rel)


def earlier_owner(cwd: Path, ticket: str, rel: str) -> str | None:
    """The earlier ticket that froze `rel` on this branch; of several, the one whose RED is latest."""
    found: list[tuple[str, str]] = []
    for owner in (t for t in evidence.tickets(cwd) if t != ticket):
        recs = evidence.current(cwd, owner)
        red = runs.latest(recs, "red")
        if red is None or red.get("red_type") == "refactor" or rel not in red["test_files"]:
            continue
        start = next((r.get("start_sha") for r in recs if r["event"] == "marker_start"), None)
        if _on_this_branch(cwd, start):
            found.append((red.get("at", ""), owner))
    return max(found)[1] if found else None


def lost_line(cwd: Path, start_sha: str, rel: str, text: str | None) -> tuple[int, str] | None:
    """The first line of `rel` as the ticket's start SHA holds it that `text` no longer has in order.

    The start SHA is the recorded version: a ticket starts on a clean tree, so it holds what every earlier
    ticket committed. Adding lines anywhere keeps every recorded line in order; None means only that happened.
    `text` None (a deleted file, or an edit whose result can't be worked out) keeps no line.
    """
    # Split on "\n" only, as git does: `splitlines` also breaks on a form feed, which no language reads as a new line.
    old = git_bytes(cwd, "show", f"{start_sha}:{rel}", check=False).decode("utf-8", errors="replace").split("\n")
    new = iter([line.rstrip() for line in (text or "").split("\n")])
    for number, line in enumerate(old, 1):
        # Blank lines and trailing spaces are not held. `in` consumes `new` up to the match, so order is kept.
        if line.strip() and line.rstrip() not in new:
            return number, line.strip()
    return None


def on_disk(cwd: Path, rel: str) -> str | None:
    """The working file's text, None when it is gone. Bytes, not `read_text`: that turns a lone CR into a new line."""
    path = top(cwd) / rel
    return path.read_bytes().decode("utf-8", errors="replace") if path.is_file() else None


def _result(cwd: Path, rel: str, payload: dict[str, Any]) -> str | None:
    """The file's text after the edit the payload describes, or None when it can't be worked out."""
    tool, given = payload.get("tool_name"), payload.get("tool_input") or {}
    if tool == "Write":
        return given["content"] if isinstance(given.get("content"), str) else None
    text = on_disk(cwd, rel)
    edits = given.get("edits") if tool == "MultiEdit" else [given] if tool == "Edit" else None
    if not isinstance(edits, list) or text is None:
        return None
    for item in edits:
        old, new = (item.get("old_string"), item.get("new_string")) if isinstance(item, dict) else (None, None)
        if not isinstance(old, str) or not isinstance(new, str) or not old or old not in text:
            return None
        text = text.replace(old, new) if item.get("replace_all") else text.replace(old, new, 1)
    return text


def _edit_target(payload: dict[str, Any]) -> tuple[Path, dict[str, Any], str] | None:
    """(project dir, claimed marker, repo-relative path) for an edit-tool call this session enforces."""
    cwd = project_dir(payload)
    data = marker.for_hook(cwd, payload.get("session_id", ""))
    key = EDIT_TOOLS.get(payload.get("tool_name", ""))
    if data is None or key is None:
        return None
    rel = _rel(cwd, (payload.get("tool_input") or {}).get(key, ""))
    return None if rel is None else (cwd, data, rel)


def post_tool_use(payload: dict[str, Any]) -> str | None:
    """A write to a frozen file ran, so the owner approved the ask: record it as an applied amendment."""
    target = _edit_target(payload)
    if target is None:
        return None
    cwd, data, rel = target
    ticket = data["ticket"]
    owner = _frozen_by(cwd, ticket, rel)
    if owner is None:
        return None
    if owner != ticket and lost_line(cwd, data["start_sha"], rel, on_disk(cwd, rel)) is None:
        return None  # a later ticket only added lines: no amendment
    tool = payload.get("tool_name")
    evidence.append(cwd, ticket, "amendment_applied", file=rel, tool=tool, owner_ticket=owner)
    if owner != ticket:
        evidence.append(cwd, owner, "amendment_applied", file=rel, tool=tool, from_ticket=ticket)
    return None


def _guard_file(cwd: Path, file_path: str) -> bool:
    """Whether an edit targets the guard's own state: this worktree's folder or the shared one."""
    path = (Path(cwd) / file_path).resolve()  # an absolute file_path replaces cwd
    return any(path.is_relative_to(d.resolve()) for d in (guard_dir(cwd), common_guard_dir(cwd)))


def pre_tool_use(payload: dict[str, Any]) -> str | None:
    cwd = project_dir(payload)
    data = marker.for_hook(cwd, payload.get("session_id", ""))
    key = EDIT_TOOLS.get(payload.get("tool_name", ""))
    # Checked before the repo-relative path: a linked worktree's guard folders lie outside its tree.
    # shortcut: edit tools only, a shell write is not seen here and no launch rule names these files; upgrade when Bash targets can be judged.
    if data and key and data["mode"] == "goal" and _guard_file(cwd, (payload.get("tool_input") or {}).get(key, "")):
        return _decision(
            "deny",
            f"goal mode: the guard's files are written only by guard commands (ticket {data['ticket']}). "
            "If the guard's state is wrong, end your turn with a BLOCKED: line that says so.",
        )
    target = _edit_target(payload)
    if target is None:
        return None
    cwd, data, rel = target
    ticket, goal = data["ticket"], data["mode"] == "goal"
    tickets_dir = settings.get(cwd, "text.ticketsDir")  # provisional key (answer 98)
    if goal and tickets_dir and (rel + "/").startswith(tickets_dir.rstrip("/") + "/"):
        return _decision(
            "deny",
            f"goal mode: text tickets under {tickets_dir} are written only by spec:complete "
            f"(ticket {ticket}). Add proposed changes to the plan's Proposed tracker changes.",
        )
    owner = _frozen_by(cwd, ticket, rel)
    if owner is None:
        return None
    where = f"marker {marker.path(cwd)}; if it is stale, clear it with `{CLEAR}`"
    if owner != ticket:
        lost = lost_line(cwd, data["start_sha"], rel, _result(cwd, rel, payload))
        if lost is None:
            return None
        what = (
            f"{rel} is frozen after RED for earlier ticket {owner}: this edit changes or removes "
            f"line {lost[0]} of its recorded tests (`{lost[1]}`)."
        )
        if goal:
            return _decision(
                "deny",
                f"{what} A later ticket may only add lines. Never weaken a test to get a pass; "
                f"if it contradicts the spec, block ticket {ticket} with `guard block`. ({where})",
            )
        tool = payload.get("tool_name")
        evidence.append(cwd, ticket, "amendment_requested", file=rel, tool=tool, owner_ticket=owner)
        evidence.append(cwd, owner, "amendment_requested", file=rel, tool=tool, from_ticket=ticket)
        return _decision("ask", f"{what} Approve only as a deliberate test amendment. ({where})")
    if goal:
        return _decision(
            "deny",
            f"{rel} is frozen after RED for ticket {ticket}. Never weaken a test to get a pass; "
            f"if the test contradicts the spec, block the ticket with `guard block`. ({where})",
        )
    evidence.append(cwd, ticket, "amendment_requested", file=rel, tool=payload.get("tool_name"))
    return _decision(
        "ask",
        f"{rel} is frozen after RED for ticket {ticket}. Approve only as a deliberate test amendment. ({where})",
    )


def next_step(cwd: Path, data: dict[str, Any]) -> str:
    ticket = data["ticket"]
    recs = evidence.current(cwd, ticket)
    green = runs.latest(recs, "green", valid_only=False)
    if runs.latest(recs, "red") is None:
        return "write the failing tests, then record RED with `guard run red -- <test command>`"
    if green is None or green["exit_code"] != 0 or green.get("tests_changed"):
        return "implement until the tests pass, then record GREEN with `guard run green -- <command>`"
    return f"run ticket:complete {ticket}"


def session_start(payload: dict[str, Any]) -> str | None:
    if payload.get("source") != "compact":
        return None
    cwd = project_dir(payload)
    data = marker.for_hook(cwd, payload.get("session_id", ""))
    if data is None:
        return None
    spec_dir = settings.spec_dir(cwd, data["spec"]).relative_to(top(cwd)).as_posix()
    return (
        f"ticket-guard: ticket {data['ticket']} of spec {data['spec']} is in progress in "
        f"{data['mode']} mode on branch {data['branch']} (start SHA {data['start_sha'][:12]}).\n"
        f"Next step: {next_step(cwd, data)}.\n"
        f"Re-read {spec_dir}/goal-prompt.md and rebuild state from the Completion Status "
        f"table and `git log`, never from memory."
    )


def _rerun_command(cwd: Path, ticket: str) -> list[str] | None:
    recs = evidence.current(cwd, ticket)
    if runs.latest(recs, "red") is None:
        return None
    last = runs.latest(recs, "green", valid_only=False) or runs.latest(recs, "red")
    return last.get("argv") or [last["command"]]


def stop(payload: dict[str, Any]) -> str | None:
    """Goal mode: re-run GREEN and block while it fails, up to guard.greenFailLimit times.

    Ignores stop_hook_active on purpose: inside /goal it is true on nearly every stop
    (answer 84). A final message starting with BLOCKED: always passes.
    """
    cwd = project_dir(payload)
    data = marker.for_hook(cwd, payload.get("session_id", ""))
    if data is None:
        return None
    ticket = data["ticket"]
    message = (payload.get("last_assistant_message") or "").lstrip()
    if message.startswith("BLOCKED:"):
        first = message.splitlines()[0][:500]
        marker.update(cwd, blocked_at=evidence.now(), blocked_stop=first)
        evidence.append(cwd, ticket, "blocked_stop", message=first)
        return None
    if data["mode"] != "goal":
        return None
    command = _rerun_command(cwd, ticket)
    if command is None:
        return None
    rec = runs.green(cwd, command, source="stop-hook", echo=False)
    if rec["exit_code"] == 0 and not rec["tests_changed"]:
        marker.update(cwd, green_failures=0, green_failed_at=None)
        return None
    count = data.get("green_failures", 0) + 1
    limit = int(settings.get(cwd, "guard.greenFailLimit"))
    if count > limit:
        fields: dict[str, Any] = {"green_failures": count}
        if not data.get("green_failed_at"):
            fields["green_failed_at"] = evidence.now()
            evidence.append(cwd, ticket, "green_failure", count=count, command=rec["command"])
        marker.update(cwd, **fields)
        return None
    marker.update(cwd, green_failures=count)
    problem = (
        "the ticket's test files changed since RED (they are frozen)"
        if rec["tests_changed"]
        else f"`{rec['command']}` exits {rec['exit_code']}"
    )
    log_tail = Path(rec["log_path"]).read_text(encoding="utf-8")[-1500:]
    reason = (
        f"ticket-guard: GREEN is failing for ticket {ticket} ({count} of {limit}): {problem}. "
        f"Fix the implementation, not the tests, until it passes. If you can't, run "
        f'`guard block {ticket} "<reason>"` and continue with the next ticket.\n'
        f"Log {rec['log_path']}, last lines:\n{log_tail}"
    )
    return json.dumps({"decision": "block", "reason": reason})
