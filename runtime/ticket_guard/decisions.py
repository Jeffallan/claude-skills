"""Owner decisions: `<git-common-dir>/ticket-guard/decisions.jsonl`, the only source of owner-only statuses.

Stored in the common git directory so decisions are shared across every worktree of a repository,
while markers and test evidence remain per worktree. `export` copies a spec's records to
`<spec>/review/decisions.jsonl` for git history; the gate never reads that copy. `import`
(attended only) is how the owner brings them into another repository clone's store.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
from typing import Any

from ticket_guard import evidence, marker, plan, settings
from ticket_guard.errors import GuardError
from ticket_guard.gitutil import append_jsonl, common_guard_dir, git, guard_dir, read_jsonl, top, worktrees

# answered: a PR-feedback question replied to with no code change (answer 83).
# revoke: withdraws the row's earlier decision; it is appended like any record, so the history stays.
REVOKE = "revoke"
STATUSES = ("wontfix", "rejection-accepted", "accepted", "answered", REVOKE)
# What a decision can be given for, and the statuses that clear a row of that kind.
KINDS = {
    "finding": ("wontfix", "rejection-accepted"),
    "feedback": ("wontfix", "rejection-accepted", "answered"),
    "ticket": ("accepted",),
    "changed": ("accepted",),
}
NAMES = {
    "finding": "a finding in review/rollup.md",
    "feedback": "a PR-feedback row",
    "ticket": "a Blocked ticket",
    "changed": "a changed-assumption row",
}
TIERS = ("advisory", "warning", "blocking")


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


def changed_rows(spec_dir: Path) -> tuple[list[list[str]], list[str], list[list[str]]]:
    """(rows, refusals, headers) of every `Changed during the run` section in the spec's assumptions.md.

    `headers` holds, for each row, the cells of the header of the table the row is in (`plan.read_changed`).
    """
    path = spec_dir / "assumptions.md"
    if not path.is_file():
        return [], [], []
    text = path.read_text(encoding="utf-8")
    tables, rows, refusals = plan.read_changed(text)
    lines = text.splitlines()
    header = {i: plan.cells(lines[table[0]]) for table in tables for i in table}
    return list(rows.values()), refusals, [header[i] for i in rows]


def table(path: Path) -> list[dict[str, str]]:
    """The rows of a file in the rollup row format, each as column name -> cell."""
    rows = [plan.cells(x) for x in path.read_text(encoding="utf-8").splitlines() if x.lstrip().startswith("|")]
    return [dict(zip(rows[0], r, strict=False)) for r in rows[2:]] if rows else []


def digest(kind: str, *cells: list[str]) -> str:
    """What a decision is bound to: the kind and the cells ruled on, whatever the spacing inside and around them."""
    parts = [[" ".join(c.split()) for c in part] for part in cells]
    return hashlib.sha256(json.dumps([kind, *parts]).encode()).hexdigest()


def finding_digest(row: dict[str, str]) -> str:
    """A rollup row's id, the higher of its two tiers, its location and its claim; never its status or its cost."""
    tiers = [t for t in (row.get("Tier", "").lower(), row.get("Suggested", "").lower()) if t in TIERS]
    tier = max(tiers, key=TIERS.index, default="")
    return digest("finding", [row.get("ID", ""), tier, row.get("Location", ""), row.get("Claim", "")])


def feedback_round(path: Path) -> str:
    """The round a PR-feedback file holds: what its name carries after `pr-feedback-`."""
    return path.stem.removeprefix("pr-feedback-")


def feedback_rows(spec_dir: Path) -> dict[str, dict[str, list[str]]]:
    """Id -> round -> the digest of each PR-feedback row with that id in that round's file.

    A PR-feedback row is identified by its round and its id: two digests under one round are a duplicate id.
    """
    found: dict[str, dict[str, list[str]]] = {}
    for path in sorted((spec_dir / "review").glob("pr-feedback-*.md")):
        for row in table(path):
            cells = [row.get("ID", ""), row.get("Location", ""), row.get("Claim", "")]
            found.setdefault(cells[0], {}).setdefault(feedback_round(path), []).append(digest("feedback", cells))
    return found


def subjects(spec_dir: Path) -> dict[tuple[str, str], list[str]]:
    """(kind, id) -> the digest of each row of that kind with that id, as the spec reads now.

    Two digests under one key are a duplicate id, except for a PR-feedback id, whose rows `feedback_rows`
    tells apart by round. A ticket is listed only while it is Blocked.
    """
    found: dict[tuple[str, str], list[str]] = {}
    review = spec_dir / "review"
    for row in table(review / "rollup.md") if (review / "rollup.md").is_file() else []:
        found.setdefault(("finding", row.get("ID", "")), []).append(finding_digest(row))
    for row_id, rounds in feedback_rows(spec_dir).items():
        found[("feedback", row_id)] = [d for digests in rounds.values() for d in digests]
    plan_md = spec_dir / "implementation-plan.md"
    lines = plan_md.read_text(encoding="utf-8").splitlines() if plan_md.is_file() else []
    for cells in (plan.cells(lines[i]) for i in plan.table_rows(lines, "Completion Status")):
        if len(cells) > 1 and cells[1].startswith(plan.BLOCKED):
            reason = cells[3] if len(cells) > 3 else ""
            found.setdefault(("ticket", cells[0]), []).append(digest("ticket", [cells[0], reason]))
    rows, _, headers = changed_rows(spec_dir)
    for cells, header in zip(rows, headers, strict=True):
        found.setdefault(("changed", cells[0]), []).append(digest("changed", header, cells))
    return found


def is_changed_id(row: str, spec: str | None = None) -> bool:
    """`<spec>:R<n>`, the id of a changed-assumption row; any spec's when none is named."""
    return bool(re.fullmatch((re.escape(spec) if spec else r"\S+") + r":R\d+", row))


def row_digest(cells: list[str]) -> str:
    """What a ruling on a removed changed-assumption row is bound to: its cells as they last read in history."""
    return digest("removed", cells)


def removed_rows(cwd: Path, spec: str, spec_dir: Path, ref: str, rel: str) -> dict[str, tuple[str, list[str]]]:
    """`<spec>:R<n>` rows the history of `rel` on `ref` holds and the current file lacks.

    Each id maps to where it was removed (the 12-character SHA of the commit that dropped it, or `the working
    tree`) and the row's cells as they last read in history.
    """

    def rows(text: str) -> dict[str, list[str]]:
        return {i: plan.cells(line) for i, line in plan.recorded_ids(text, spec).items()}

    specs = settings.get(cwd, "specsRoot")
    names = {rel} | {f"{specs}/{state}/{spec}/assumptions.md" for state in ("todo", "completed")}
    for name in sorted(names):  # and every name git says the file had
        log = git(cwd, "log", "--follow", "--format=", "--name-only", ref, "--", name, check=False)
        names |= {line for line in log.splitlines() if line}
    paths = sorted(names)
    removed: dict[str, tuple[str, list[str]]] = {}
    last: dict[str, list[str]] = {}
    for sha in git(cwd, "log", "--full-history", "--reverse", "--format=%H", ref, "--", *paths, check=False).split():
        here: dict[str, list[str]] = {}  # empty: the commit deleted the file
        for name in paths:
            here |= rows(git(cwd, "show", f"{sha}:{name}", check=False))
        removed |= {i: (sha[:12], cells) for i, cells in last.items() if i not in here}
        last = here
    path = spec_dir / "assumptions.md"
    now = rows(path.read_text(encoding="utf-8")) if path.is_file() else {}
    removed |= {i: ("the working tree", cells) for i, cells in last.items()}
    return {i: found for i, found in removed.items() if i not in now}


def _round(row: str, status: str, spec: str, rounds: dict[str, list[str]], round: str | None) -> str | None:
    """The PR-feedback round a decision on `row` is for, given the rounds that hold the id; None when none does."""
    names = sorted(rounds, key=lambda name: (len(name), name))
    where = ("rounds " if len(names) > 1 else "round ") + " and ".join(
        filter(None, [", ".join(names[:-1]), *names[-1:]])
    )
    if round is None and len(names) > 1:
        raise GuardError(
            f"{row} is a PR-feedback row in {where} of {spec}; name the round "
            f"(`guard decide {row} {status} --spec {spec} --round <n>`)"
        )
    if round is not None and not names:
        raise GuardError(f"--round names a PR-feedback round, and {row} is not a PR-feedback row in {spec}")
    if round is not None and round not in names:
        raise GuardError(f"{row} is not a PR-feedback row in round {round} of {spec}; it is in {where}")
    return round or next(iter(names), None)


def _ruling(cwd: Path, row: str, status: str, spec: str, round: str | None = None) -> dict[str, Any]:
    """The kind and digest that bind a decision to what the id names in the spec as it reads now.

    A PR-feedback row is also bound to its round.

    A changed-assumption row the branch's history holds and the file lacks is ruled on as it last read, with
    `removed` set.
    """
    spec_dir = settings.spec_dir(cwd, spec)
    found = {kind: digests for (kind, row_id), digests in subjects(spec_dir).items() if row_id == row}
    if len(found) > 1:
        both = " and ".join(NAMES[k] for k in found)
        raise GuardError(f"{row} is {both} in {spec}; give each its own id before the owner rules on one")
    rounds = feedback_rows(spec_dir).get(row, {})
    round = _round(row, status, spec, rounds, round)
    if "feedback" in found:
        if len(rounds[round]) > 1:
            raise GuardError(
                f"{row} is the id of {len(rounds[round])} rows of review/pr-feedback-{round}.md; "
                "give each row its own id"
            )
        return {"kind": "feedback", "digest": rounds[round][0], "round": round}
    for kind, digests in found.items():
        if len(digests) > 1 and kind == "changed":
            raise GuardError(
                f'{row} is on {len(digests)} rows under "## Changed during the run"; give each row its own id'
            )
        if len(digests) > 1:
            raise GuardError(f"{row} is the id of {len(digests)} rows ({NAMES[kind]}); give each row its own id")
        return {"kind": kind, "digest": digests[0]}
    path = spec_dir / "assumptions.md"
    if not is_changed_id(row):
        raise GuardError(
            f"{row} is not in {spec}: no finding in review/rollup.md, PR-feedback row, Blocked ticket "
            "or changed-assumption row has that id"
        )
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    for line in text.splitlines():
        if line.lstrip().startswith("|") and plan.cells(line)[0] == row:
            # On a table line the gate cannot read: bound to the line, so it never counts once the row is readable.
            return {"kind": "changed", "digest": digest("unreadable", plan.cells(line))}
    rel = path.relative_to(top(cwd)).as_posix()
    gone = removed_rows(cwd, spec, spec_dir, "HEAD", rel).get(row)
    if gone is None:
        raise GuardError(f'{row} is not a row under "## Changed during the run" in {path}')
    return {"kind": "changed", "digest": row_digest(gone[1]), "removed": True}


def decide(
    cwd: Path,
    row: str,
    status: str,
    spec: str | None = None,
    session: str | None = None,
    round: str | None = None,
) -> dict[str, Any]:
    if status not in STATUSES:
        raise GuardError(f"status must be one of: {', '.join(STATUSES)}")
    data = _refuse_goal(cwd, "guard decide", session, row=row, status=status, spec=spec)
    spec = spec or (data or {}).get("spec")
    if spec is None and is_changed_id(row) and status == "accepted":
        raise GuardError(
            f"{row} is a changed assumption: its ruling is bound to the row, so name the spec "
            f"(`guard decide {row} accepted --spec <spec-name>`)"
        )
    if spec is None:
        raise GuardError(
            f"{row}: a decision is bound to what the owner ruled on, so name the spec "
            f"(`guard decide {row} {status} --spec <spec-name>`)"
        )
    if status != REVOKE:
        ruling = _ruling(cwd, row, status, spec, round)
    else:  # no lookup but the round: a revoke with no round withdraws the id's decisions of every kind
        rounds = feedback_rows(settings.spec_dir(cwd, spec)).get(row, {})
        ruling = {"round": round} if _round(row, status, spec, rounds, round) and round else {}
    source = "flag"
    if session is None:
        session, source = next(iter(marker.caller_sessions()), None), "environment"
    if session is None:
        session, source = (data or {}).get("session_id") or None, "marker"
    record = {
        "row": row,
        "status": status,
        "spec": spec,
        "session_id": session or "unknown",
        "session_source": source if session else "unknown",
        "at": evidence.now(),
    } | ruling
    append_jsonl(_ensure_shared_store(cwd), record)
    return record


def for_spec(records: list[dict[str, Any]], spec: str) -> list[dict[str, Any]]:
    """The records that apply to this spec (records without a spec apply to every spec), oldest first.

    Sorted by `at` (stable for ties) so an imported older record never overrides a newer local one.
    """
    return sorted((r for r in records if r.get("spec") in (None, spec)), key=lambda r: r.get("at", ""))


def read(cwd: Path) -> list[dict[str, Any]]:
    """Every record in the store all worktrees share."""
    return read_jsonl(_ensure_shared_store(cwd))


def _in_round(records: list[dict[str, Any]], spec: str, round: str | None) -> list[dict[str, Any]]:
    """`for_spec`, less the records given for another PR-feedback round. A record that names no round stays."""
    return [r for r in for_spec(records, spec) if r.get("round") in (None, round)]


def latest(cwd: Path, spec: str, records: list[dict[str, Any]] | None = None) -> dict[str, str]:
    """Row -> the status of its most recent record for this spec, from the local store unless `records` is given.

    A record given for a PR-feedback round is left out. Not what the gate accepts (`standing` is): a record here may be bound to nothing. A row whose most recent
    record is a revoke has no owner decision, so it is left out. So is a ruling on a changed-assumption row.
    """
    last = last_records(cwd, spec, records)
    return {row: r["status"] for row, r in last.items() if r["status"] != REVOKE and r.get("kind") != "changed"}


def standing(
    cwd: Path, spec: str, records: list[dict[str, Any]] | None = None, round: str | None = None
) -> dict[tuple[str, str], dict[str, Any]]:
    """(kind, row) -> the most recent record given for this spec that names a kind and carries a digest.

    A record with no spec, no kind or no digest is never here. A revoke withdraws the row's records of every kind.
    A record that names a PR-feedback round counts only when `round` is that round.
    """
    source = records if records is not None else read(cwd)
    out: dict[tuple[str, str], dict[str, Any]] = {}
    for r in _in_round(source, spec, round):
        if r["status"] == REVOKE:
            out = {key: rec for key, rec in out.items() if key[1] != r["row"]}
        elif bound(r, spec):
            out[(r["kind"], r["row"])] = r
    return out


def bound(record: dict[str, Any], spec: str) -> bool:
    """Whether a record can count at all: it names this spec and a kind, and carries a digest."""
    return record.get("spec") == spec and record.get("kind") in KINDS and bool(record.get("digest"))


def legacy(record: dict[str, Any]) -> bool:
    """Whether an older guard wrote the record: it has neither a `kind` key nor a `digest` key (v0.5.4's shape)."""
    return "kind" not in record and "digest" not in record


def last_records(
    cwd: Path, spec: str, records: list[dict[str, Any]] | None = None, round: str | None = None
) -> dict[str, dict[str, Any]]:
    """Row -> its most recent record for this spec, whatever it is bound to; `round` as in `standing`."""
    source = records if records is not None else read(cwd)
    return {r["row"]: r for r in _in_round(source, spec, round)}


def export(cwd: Path, spec: str) -> tuple[Path, int]:
    """Overwrite `<spec>/review/decisions.jsonl` with every local record the gate reads for this spec."""
    records = for_spec(read_jsonl(_ensure_shared_store(cwd)), spec)
    out = committed(cwd, spec)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in records), encoding="utf-8")
    return out, len(records)


def _key(rec: dict[str, Any]) -> tuple[Any, ...]:
    return rec.get("row"), rec.get("status"), rec.get("spec"), rec.get("at"), rec.get("round")


def import_(cwd: Path, spec: str) -> list[dict[str, Any]]:
    """Append each committed record the local store lacks; attended only, like `decide`."""
    _refuse_goal(cwd, "guard decisions import", spec=spec)
    source = committed(cwd, spec)
    if not source.is_file():
        raise GuardError(f"no exported decisions at {source}")
    incoming = read_jsonl(source)
    for rec in incoming:  # check every record before appending any
        if rec.get("status") not in STATUSES or not rec.get("row") or not isinstance(rec.get("round", ""), str):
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
