"""The ticket-guard marker at `<git-dir>/ticket-guard/marker.json` (R6 proposal, answers 46 to 52 and 100)."""

from __future__ import annotations

from datetime import UTC, datetime
from fnmatch import fnmatch
import json
import os
from pathlib import Path
from typing import Any

from ticket_guard import evidence, files, settings
from ticket_guard.errors import CorruptGuardFile, GuardError
from ticket_guard.gitutil import (
    branch,
    git,
    git_dir,
    git_paths,
    guard_dir,
    head,
    require_path_segment,
    top,
    write_json,
)

VERSION = 1
MODES = ("attended", "goal")
# Older Claude Code versions export no session id to Bash, so a caller can be unknown.
SESSION_ENV = ("CLAUDE_SESSION_ID", "CLAUDE_CODE_SESSION_ID")


def caller_sessions() -> list[str]:
    """The session ids the environment gives the calling process."""
    return [os.environ[k] for k in SESSION_ENV if os.environ.get(k)]


def path(cwd: Path) -> Path:
    return guard_dir(cwd) / "marker.json"


def read(cwd: Path) -> dict[str, Any] | None:
    found = git_dir(cwd)
    if found is None:
        return None
    file = found / "ticket-guard" / "marker.json"
    try:
        text = file.read_text(encoding="utf-8")
    except FileNotFoundError:
        return None
    except (OSError, UnicodeDecodeError) as exc:
        raise CorruptGuardFile(f"corrupt marker file {file}: {exc}") from exc
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise CorruptGuardFile(f"corrupt marker file {file}: {exc}") from exc
    if not isinstance(data, dict):
        raise CorruptGuardFile(f"corrupt marker file {file}: the top-level value is not a JSON object")
    return data


def update(cwd: Path, **fields: Any) -> dict[str, Any]:
    data = read(cwd)
    if data is None:
        raise GuardError("no marker")
    data.update(fields)
    write_json(path(cwd), data)
    return data


def _dirty(cwd: Path, spec: str) -> list[str]:
    # The plan's Completion Status may hold uncommitted Blocked rows from guard block
    # (a ticket commits only in ticket:complete), so it never counts as dirty.
    plan = (settings.spec_dir(cwd, spec) / "implementation-plan.md").relative_to(top(cwd))
    lines = git_paths(cwd, "status", "--porcelain", "--no-renames", "--untracked-files=all")
    return [line for line in lines if line[3:] != plan.as_posix()]


def refuse_goal_session(cwd: Path, data: dict[str, Any], action: str, way_out: str) -> None:
    """Refuse a session that ran this ticket in goal mode when it tries to lift the mode itself.

    The edit hook's goal-mode denies hang on the marker, so the session they bind must not resume it as
    attended or clear it mid-ticket. The owner does either from another session or a terminal.

    shortcut: the session id comes from the caller's environment, so this stops a run that follows the
    commands, not one that hides its id; upgrade when Claude Code can attest the session to a command.
    """
    if data["mode"] != "goal":
        return
    sessions, goal = {data.get("session_id")}, False
    for rec in evidence.records(cwd, data["ticket"]):
        if rec["event"] in ("marker_start", "marker_resume"):
            goal = rec.get("mode") == "goal"
        elif rec["event"] != "marker_claim":
            continue
        if goal:
            sessions |= {rec.get("session_id"), *rec.get("caller_sessions", [])}
    mine = sorted(set(caller_sessions()) & (sessions - {None, ""}))
    if mine:
        evidence.append(cwd, data["ticket"], "marker_refused", action=action, sessions=mine)
        raise GuardError(f"{action} is refused: this session runs ticket {data['ticket']} in goal mode; {way_out}")


def _names(cwd: Path, old: str, new: str) -> set[str]:
    """The paths that differ between two commits; none when git no longer has one of them."""
    try:
        return set(git_paths(cwd, "diff", "--name-only", "--no-renames", old, new))
    except GuardError:
        return set()


def _guard_files(cwd: Path, tries: list[dict[str, Any]]) -> set[str]:
    """The files the guard rewrites for every ticket: the plan and `assumptions.md` of each spec an attempt recorded.

    The spec comes from the start record, never from the caller, and an older guard's record names none. The paths
    are built as text, so none is followed through a symlink. A path the tamper scan reads as a test or snapshot
    file (by the default convention or by the patterns an attempt started with) is not one of them.
    """
    root = Path(settings.get(cwd, "specsRoot"))
    lists = [t["test_patterns"] for t in tries if isinstance(t.get("test_patterns"), list)]
    scanned = [files.test_matcher(patterns) for patterns in (None, *lists)]
    found = {
        (root / state / t["spec"] / name).as_posix()
        for t in tries
        if t.get("spec")
        for state in ("todo", "completed")
        for name in ("implementation-plan.md", "assumptions.md")
    }
    return {
        p
        for p in found
        if not any(fnmatch(p, s) for s in files.SNAPSHOTS) and not any(is_test(p) for is_test in scanned)
    }


def _refuse_committed(cwd: Path, ticket: str, mode: str) -> None:
    """Refuse a goal run a fresh start of a ticket that has its commit: the new start SHA would hide that commit
    from the tamper scan. The owner reopens it attended; a session that ran it in goal mode cannot pose as one.

    The search runs from the ticket's first recorded start, which the guard itself wrote and which always precedes
    the ticket's commit. A fork point needs the default branch's name and is empty on that branch, and older
    history may hold the same id from an earlier spec.

    Every recorded attempt of the id counts, whichever spec it was started under: the spec is the caller's word,
    so an id a later spec uses again is the owner's to start, attended.

    A reverted ticket is not committed. Git's `This reverts commit` line is only a message, so the trees decide:
    the ticket's change is every path its attempts changed between their start and their `marker_clear` (HEAD for
    an attempt with no end recorded: a lost marker, or an older guard's clear), with the paths of each commit that
    carries its trailer. It is gone when HEAD holds each of them as the first start did, and the new start SHA then
    hides nothing. The plan and `assumptions.md` of the specs the attempts were recorded under are left out
    (`_guard_files`): every later ticket rewrites them.
    """
    tries = evidence.attempts(cwd, ticket)
    ran_goal = {s for t in tries for s in t["goal_sessions"]}
    if not tries or (mode != "goal" and not ran_goal & set(caller_sessions())):
        return
    first = git(cwd, "rev-parse", "-q", "--verify", f"{tries[0]['start_sha']}^{{commit}}", check=False)
    revs = f"{first}..HEAD" if first else "HEAD"  # a start SHA git no longer has: search the whole branch
    done = git(cwd, "log", "--reverse", "--format=%H", "--grep", f"^Ticket: {ticket}$", revs).splitlines()
    if not done:
        return
    changed = {p for t in tries for p in _names(cwd, t["start_sha"], t.get("end") or "HEAD")}
    for sha in done:
        changed |= set(git_paths(cwd, "diff-tree", "--no-commit-id", "--name-only", "-r", "-m", "--no-renames", sha))
    changed -= _guard_files(cwd, tries)
    if first and not changed & _names(cwd, first, "HEAD"):
        return
    raise GuardError(
        f"ticket {ticket} already has a commit ({done[0][:12]}); a goal run does not start it again: "
        "the owner reopens it from an attended session"
    )


def start(cwd: Path, spec: str, ticket: str, mode: str) -> dict[str, Any]:
    """Write the marker for a clean start, or resume the same ticket on the same branch."""
    require_path_segment(spec, "spec")
    require_path_segment(ticket, "ticket")
    if mode not in MODES:
        raise GuardError(f"mode must be one of: {', '.join(MODES)}")
    current = read(cwd)
    if current is not None:
        if current["ticket"] == ticket and current["branch"] == branch(cwd):
            if mode != "goal":
                refuse_goal_session(
                    cwd, current, f"a resume in {mode} mode", "the owner resumes it from another session"
                )
            data = update(cwd, session_id="", claimed_at=None, mode=mode)
            evidence.append(cwd, ticket, "marker_resume", mode=mode, caller_sessions=caller_sessions())
            return data
        raise GuardError(
            f"a marker exists for ticket {current['ticket']} on branch {current['branch']} "
            f"(started {current['started_at']}); finish or block it, or clear it with "
            f"`guard marker clear`: {path(cwd)}"
        )
    _refuse_committed(cwd, ticket, mode)
    dirty = _dirty(cwd, spec)
    if dirty:
        raise GuardError("working tree is not clean; commit or stash first:\n" + "\n".join(dirty))
    data = {
        "version": VERSION,
        "mode": mode,
        "spec": spec,
        "ticket": ticket,
        "branch": branch(cwd),
        "clean_start": True,
        "start_sha": head(cwd),
        "started_at": evidence.now(),
        "session_id": "",
        "claimed_at": None,
        "blocked_at": None,
        "blocked_stop": None,
        "green_failures": 0,
        "green_failed_at": None,
        # Fixed for the whole ticket: RED, the freeze and the tamper scan read these, never the config again.
        "test_patterns": files.test_patterns(cwd) or "default",
    }
    write_json(path(cwd), data)
    evidence.append(
        cwd,
        ticket,
        "marker_start",
        spec=spec,
        mode=mode,
        start_sha=data["start_sha"],
        test_patterns=data["test_patterns"],
        caller_sessions=caller_sessions(),
    )
    return data


def claim(cwd: Path, session_id: str) -> dict[str, Any]:
    data = update(
        cwd,
        session_id=session_id,
        claimed_at=evidence.now(),
        blocked_at=None,
        blocked_stop=None,
    )
    evidence.append(cwd, data["ticket"], "marker_claim", session_id=session_id)
    return data


def for_hook(cwd: Path, session_id: str) -> dict[str, Any] | None:
    """The marker if this hook call should enforce it; None means stand down (exit 0).

    Claims an unclaimed marker for the calling session. Never deletes a marker.
    """
    data = read(cwd)
    if data is None or data.get("branch") != branch(cwd):
        return None
    if not data.get("session_id"):
        return claim(cwd, session_id)
    return data if data["session_id"] == session_id else None


def clear(cwd: Path, by_command: bool = False) -> dict[str, Any] | None:
    """Remove the marker. `by_command` is the bare `guard marker clear`, which ticket:complete runs after the commit."""
    data = read(cwd)
    if data is None:
        return None
    if by_command and not git(
        cwd, "log", "--format=%H", "--grep", f"^Ticket: {data['ticket']}$", f"{data['start_sha']}..HEAD"
    ):
        refuse_goal_session(
            cwd,
            data,
            "guard marker clear",
            f"no commit carries `Ticket: {data['ticket']}` since the ticket started. "
            "Finish it with ticket:complete or run `guard block`; the owner clears a stale marker from another session",
        )
    evidence.append(cwd, data["ticket"], "marker_clear", head=head(cwd))  # where the ticket ended
    path(cwd).unlink()
    return data


def age_warning(cwd: Path, data: dict[str, Any]) -> str | None:
    if data.get("blocked_at"):
        return None
    hours = float(settings.get(cwd, "guard.markerWarnHours"))
    started = datetime.fromisoformat(data["started_at"])
    age = (datetime.now(UTC) - started).total_seconds() / 3600
    if age <= hours:
        return None
    return f"warning: the marker for ticket {data['ticket']} is older than {hours:g} hours ({age:.0f} h): {path(cwd)}"
