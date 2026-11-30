"""Owner decisions: `<git-common-dir>/ticket-guard/decisions.jsonl`, the only source of owner-only statuses.

Stored in the common git directory so decisions are shared across every worktree of a repository,
while markers and test evidence remain per worktree. `export` copies a spec's records to
`<spec>/review/decisions.jsonl` for git history; the gate never reads that copy. `import`
(attended only) is how the owner brings them into another repository clone's store.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from ticket_guard import evidence, marker, settings
from ticket_guard.errors import GuardError
from ticket_guard.gitutil import append_jsonl, common_guard_dir, guard_dir, read_jsonl, worktrees

# answered: a PR-feedback question replied to with no code change (answer 83).
# revoke: withdraws the row's earlier decision; it is appended like any record, so the history stays.
REVOKE = "revoke"
STATUSES = ("wontfix", "rejection-accepted", "accepted", "answered", REVOKE)


def path(cwd: Path) -> Path:
    return common_guard_dir(cwd) / "decisions.jsonl"


def _legacy_path(cwd: Path) -> Path:
    return guard_dir(cwd) / "decisions.jsonl"


def _same_path(a: Path, b: Path) -> bool:
    return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))


def _ensure_shared_store(cwd: Path) -> Path:
    shared = path(cwd)
    legacy = _legacy_path(cwd)
    if not _same_path(legacy, shared) and legacy.is_file():
        merged = read_jsonl(shared)
        have = {_key(r) for r in merged}
        for rec in read_jsonl(legacy):
            if _key(rec) not in have:
                merged.append(rec)
                have.add(_key(rec))
        # The last record for a row wins, so moved records go in by time, not at the end.
        merged.sort(key=lambda r: str(r.get("at", "")))
        shared.parent.mkdir(parents=True, exist_ok=True)
        tmp = shared.with_suffix(".tmp")
        tmp.write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in merged), encoding="utf-8")
        tmp.replace(shared)
        legacy.unlink()
    return shared


def committed(cwd: Path, spec: str) -> Path:
    return settings.spec_dir(cwd, spec) / "review" / "decisions.jsonl"


def _goal_history(cwd: Path) -> tuple[set[str], str, Path] | None:
    """(sessions that held a goal-mode marker, the latest one's ticket, its worktree), by the evidence.

    None when no goal-mode marker was ever started. A session counts when it started or resumed a marker
    in goal mode, or the hooks claimed one for it. Every worktree of the repository is read, since the
    decisions store is shared: a goal session must not record a decision by changing folder.
    """
    sessions: set[str] = set()
    latest = ("", "", "")
    for tree in worktrees(cwd):
        for ticket in evidence.tickets(tree):
            goal = False
            for rec in evidence.records(tree, ticket):
                if rec["event"] in ("marker_start", "marker_resume"):
                    goal = rec.get("mode") == "goal"
                elif rec["event"] != "marker_claim":
                    continue
                if goal:
                    sessions |= {s for s in (rec.get("session_id"), *rec.get("caller_sessions", [])) if s}
                    latest = max(latest, (rec.get("at", ""), ticket, str(tree)))
    return (sessions, latest[1], Path(latest[2])) if latest[1] else None


def _refuse_goal(cwd: Path, command: str, session: str | None = None, **asked: Any) -> dict[str, Any] | None:
    """Refuse a goal run, and any session that cannot be told apart from one, however its marker ended.

    A refusal is appended to the evidence of the goal ticket, with what was asked for (`asked`).

    shortcut: the session ids come from the caller's environment and from files the caller can write, so
    this stops a run that follows the commands, not one that forges them; upgrade when Claude Code can
    attest the session to a command.
    """
    data = marker.read(cwd)
    mine = {s for s in (session, *marker.caller_sessions(), (data or {}).get("session_id")) if s}
    history = _goal_history(cwd)
    reason, where = None, cwd
    if data is not None and data["mode"] == "goal":
        ticket, reason = data["ticket"], "a goal run is active (marker mode goal)"
    elif history is not None and mine & history[0]:
        ticket, where = history[1], history[2]
        reason = "this session ran in goal mode. The owner records decisions from another session"
    elif history is not None and not mine:
        ticket, where = history[1], history[2]
        reason = (
            "this clone has run in goal mode and the caller's session is unknown. "
            "The owner runs it from an attended Claude Code session"
        ) + (", or names the session with --session" if command == "guard decide" else "")
    if reason is not None:
        evidence.append(
            where, ticket, "decision_refused", command=command, reason=reason, sessions=sorted(mine), **asked
        )
        raise GuardError(f"{command} is attended only; {reason}")
    return data


def decide(
    cwd: Path,
    row: str,
    status: str,
    spec: str | None = None,
    session: str | None = None,
) -> dict[str, Any]:
    if status not in STATUSES:
        raise GuardError(f"status must be one of: {', '.join(STATUSES)}")
    data = _refuse_goal(cwd, "guard decide", session, row=row, status=status, spec=spec)
    source = "flag"
    if session is None:
        session, source = next(iter(marker.caller_sessions()), None), "environment"
    if session is None:
        session, source = (data or {}).get("session_id") or None, "marker"
    record = {
        "row": row,
        "status": status,
        "spec": spec or (data or {}).get("spec"),
        "session_id": session or "unknown",
        "session_source": source if session else "unknown",
        "at": evidence.now(),
    }
    append_jsonl(_ensure_shared_store(cwd), record)
    return record


def for_spec(records: list[dict[str, Any]], spec: str) -> list[dict[str, Any]]:
    """The records that apply to this spec (records without a spec apply to every spec), oldest first.

    Sorted by `at` (stable for ties) so an imported older record never overrides a newer local one.
    """
    return sorted((r for r in records if r.get("spec") in (None, spec)), key=lambda r: r.get("at", ""))


def latest(cwd: Path, spec: str, records: list[dict[str, Any]] | None = None) -> dict[str, str]:
    """Row -> its most recent status for this spec, from the local store unless `records` is given.

    A row whose most recent record is a revoke has no owner decision, so it is left out.
    """
    source = records if records is not None else read_jsonl(_ensure_shared_store(cwd))
    rows = {r["row"]: r["status"] for r in for_spec(source, spec)}
    return {row: status for row, status in rows.items() if status != REVOKE}


def export(cwd: Path, spec: str) -> tuple[Path, int]:
    """Overwrite `<spec>/review/decisions.jsonl` with every local record the gate reads for this spec."""
    records = for_spec(read_jsonl(_ensure_shared_store(cwd)), spec)
    out = committed(cwd, spec)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in records), encoding="utf-8")
    return out, len(records)


def _key(rec: dict[str, Any]) -> tuple[Any, ...]:
    return rec.get("row"), rec.get("status"), rec.get("spec"), rec.get("at")


def import_(cwd: Path, spec: str) -> list[dict[str, Any]]:
    """Append each committed record the local store lacks; attended only, like `decide`."""
    _refuse_goal(cwd, "guard decisions import", spec=spec)
    source = committed(cwd, spec)
    if not source.is_file():
        raise GuardError(f"no exported decisions at {source}")
    incoming = read_jsonl(source)
    for rec in incoming:  # check every record before appending any
        if rec.get("status") not in STATUSES or not rec.get("row"):
            raise GuardError(f"{source} holds a record that is not an owner decision: {rec}")
    shared = _ensure_shared_store(cwd)
    have = {_key(r) for r in read_jsonl(shared)}
    added = []
    for rec in incoming:
        if _key(rec) in have:
            continue
        rec = {**rec, "imported_from": str(source)}
        append_jsonl(shared, rec)
        have.add(_key(rec))
        added.append(rec)
    return added
