"""Owner decisions: `<git-common-dir>/ticket-guard/decisions.jsonl`, the only source of owner-only statuses.

Stored in the common git directory so decisions are shared across every worktree of a repository.
`export` copies a spec's records to `<spec>/review/decisions.jsonl` for git history, or to `--out`; nothing
reads that copy back but `import`, which (attended only) is how the owner brings them into another clone's store.
"""

from __future__ import annotations

from datetime import UTC, datetime
import hashlib
import json
import os
from pathlib import Path
import re
from typing import Any

from rubric import plan, settings
from rubric.errors import GuardError
from rubric.gitutil import append_jsonl, common_guard_dir, git, guard_dir, read_jsonl, top

# answered: a PR-feedback question replied to with no code change (answer 83).
# revoke: withdraws the row's earlier decision; it is appended like any record, so the history stays.
REVOKE = "revoke"
STATUSES = ("wontfix", "rejection-accepted", "accepted", "answered", REVOKE)
# What a decision can be given for, and the statuses that clear a row of that kind.
NAMES = {
    "finding": "a finding in review/rollup.md",
    "feedback": "a PR-feedback row",
    "ticket": "a Blocked ticket",
    "changed": "a changed-assumption row",
}
TIERS = ("advisory", "warning", "blocking")
SESSION_ENV = ("CLAUDE_SESSION_ID", "CLAUDE_CODE_SESSION_ID")


def caller_sessions() -> list[str]:
    """The session ids the environment gives the calling process."""
    return [os.environ[k] for k in SESSION_ENV if os.environ.get(k)]


def now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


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


def _round(
    row: str, status: str, spec: str, rounds: dict[str, list[str]], round: str | None, tool: str = "rubric"
) -> str | None:
    """The PR-feedback round a decision on `row` is for, given the rounds that hold the id; None when none does."""
    names = sorted(rounds, key=lambda name: (len(name), name))
    where = ("rounds " if len(names) > 1 else "round ") + " and ".join(
        filter(None, [", ".join(names[:-1]), *names[-1:]])
    )
    if round is None and len(names) > 1:
        raise GuardError(
            f"{row} is a PR-feedback row in {where} of {spec}; name the round "
            f"(`{tool} decide {row} {status} --spec {spec} --round <n>`)"
        )
    if round is not None and not names:
        raise GuardError(f"--round names a PR-feedback round, and {row} is not a PR-feedback row in {spec}")
    if round is not None and round not in names:
        raise GuardError(f"{row} is not a PR-feedback row in round {round} of {spec}; it is in {where}")
    return round or next(iter(names), None)


def _ruling(
    cwd: Path, row: str, status: str, spec: str, round: str | None = None, tool: str = "rubric"
) -> dict[str, Any]:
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
    round = _round(row, status, spec, rounds, round, tool)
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
    tool: str = "rubric",
) -> dict[str, Any]:
    if status not in STATUSES:
        raise GuardError(f"status must be one of: {', '.join(STATUSES)}")
    if spec is None and is_changed_id(row) and status == "accepted":
        raise GuardError(
            f"{row} is a changed assumption: its ruling is bound to the row, so name the spec "
            f"(`{tool} decide {row} accepted --spec <spec-name>`)"
        )
    if spec is None:
        raise GuardError(
            f"{row}: a decision is bound to what the owner ruled on, so name the spec "
            f"(`{tool} decide {row} {status} --spec <spec-name>`)"
        )
    if status != REVOKE:
        ruling = _ruling(cwd, row, status, spec, round, tool)
    else:  # no lookup but the round: a revoke with no round withdraws the id's decisions of every kind
        rounds = feedback_rows(settings.spec_dir(cwd, spec)).get(row, {})
        ruling = {"round": round} if _round(row, status, spec, rounds, round, tool) and round else {}
    source = "flag"
    if session is None:
        session, source = next(iter(caller_sessions()), None), "environment"
    record = {
        "row": row,
        "status": status,
        "spec": spec,
        "session_id": session or "unknown",
        "session_source": source if session else "unknown",
        "at": now(),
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

    A record given for a PR-feedback round is left out, and a record here may be bound to nothing. A row whose most recent
    record is a revoke has no owner decision, so it is left out. So is a ruling on a changed-assumption row.
    """
    last = last_records(cwd, spec, records)
    return {row: r["status"] for row, r in last.items() if r["status"] != REVOKE and r.get("kind") != "changed"}


def legacy(record: dict[str, Any]) -> bool:
    """Whether an older guard wrote the record: it has neither a `kind` key nor a `digest` key (v0.5.4's shape)."""
    return "kind" not in record and "digest" not in record


def last_records(
    cwd: Path, spec: str, records: list[dict[str, Any]] | None = None, round: str | None = None
) -> dict[str, dict[str, Any]]:
    """Row -> its most recent record for this spec, whatever it is bound to; records given for a PR-feedback round
    other than `round` are left out (`_in_round`)."""
    source = records if records is not None else read(cwd)
    return {r["row"]: r for r in _in_round(source, spec, round)}


def export(cwd: Path, spec: str, out: Path | None = None) -> tuple[Path, int]:
    """Overwrite `out`, by default `<spec>/review/decisions.jsonl`, with every local record for this spec."""
    records = for_spec(read_jsonl(_ensure_shared_store(cwd)), spec)
    out = out or committed(cwd, spec)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in records), encoding="utf-8")
    return out, len(records)


def _key(rec: dict[str, Any]) -> tuple[Any, ...]:
    return rec.get("row"), rec.get("status"), rec.get("spec"), rec.get("at"), rec.get("round")


def import_(cwd: Path, spec: str) -> list[dict[str, Any]]:
    """Append each committed record the local store lacks; attended only, like `decide` (the goal deny set)."""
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
