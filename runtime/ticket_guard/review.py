"""`guard rollup` builds review/rollup.md from verifier verdicts; `guard gate` decides with no model."""

from __future__ import annotations

from datetime import datetime
import json
from pathlib import Path
from typing import Any

from ticket_guard import decisions, docs, evidence, plan, settings
from ticket_guard.errors import GuardError
from ticket_guard.gitutil import git, read_jsonl, top

COLUMNS = (
    "ID",
    "Tier",
    "Suggested",
    "Sources",
    "Location",
    "Claim",
    "Verdict",
    "Proof",
    "Evidence",
    "Reason",
    "Tokens",
    "Minutes",
    "Status",
)
OWNER_STATUSES = ("wontfix", "rejection-accepted")
VERIFIER_STATUSES = ("open", "fixed-verified", "reopened")
FEEDBACK_OWNER_STATUSES = (*OWNER_STATUSES, "answered")
FINISHED = ("Done", "Already done")
WARNING = "warning: "


class GateError(GuardError):
    """The gate cannot run at all (exit 2, fail closed)."""


def cost(transcript: Path) -> tuple[int, int]:
    """(tokens, minutes) from a subagent transcript: usage summed once per message id."""
    usage: dict[str, dict[str, Any]] = {}
    stamps: list[datetime] = []
    for line in transcript.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        entry = json.loads(line)
        if entry.get("timestamp"):
            stamps.append(datetime.fromisoformat(entry["timestamp"]))
        message = entry.get("message") or {}
        if entry.get("type") == "assistant" and message.get("usage"):
            usage[message.get("id") or f"line{len(usage)}"] = message["usage"]
    keys = (
        "input_tokens",
        "output_tokens",
        "cache_read_input_tokens",
        "cache_creation_input_tokens",
    )
    tokens = sum(int(u.get(k) or 0) for u in usage.values() for k in keys)
    minutes = round((max(stamps) - min(stamps)).total_seconds() / 60) if stamps else 0
    return tokens, minutes


def _transcript(finding: dict[str, Any], transcripts: list[Path]) -> Path | None:
    if finding.get("transcript"):
        return Path(finding["transcript"])
    if finding.get("agent_id"):
        for folder in transcripts:  # verifiers can span sessions, one folder each
            path = folder / f"agent-{finding['agent_id']}.jsonl"
            if path.is_file():
                return path
    return None


def _cell(value: Any) -> str:
    if isinstance(value, list):
        value = ", ".join(str(v) for v in value)
    text = str(value if value not in (None, "") else "-").replace("\n", " ")
    return text.replace("|", "\\|")


def load_verdicts(path: Path) -> list[dict[str, Any]]:
    text = path.read_text(encoding="utf-8").strip()
    found = json.loads(text) if text.startswith("[") else [json.loads(x) for x in text.splitlines() if x.strip()]
    for index, finding in enumerate(found):
        if not isinstance(finding, dict) or not finding.get("id"):
            raise GuardError(f"verdict {index + 1} in {path} has no id")
    return found


def rollup(cwd: Path, spec: str, verdicts: Path, transcripts: list[Path] | None = None) -> Path:
    owner, last = decisions.standing(cwd, spec), decisions.last_records(cwd, spec)
    rows = ["| " + " | ".join(COLUMNS) + " |", "|" + "---|" * len(COLUMNS)]
    counted: dict[Path, str] = {}  # one batch verifier covers several findings (GH9)
    for f in load_verdicts(verdicts):
        source = _transcript(f, transcripts or [])
        tokens, minutes = cost(source) if source and source.is_file() else (None, None)
        if tokens is not None and source.resolve() in counted:
            tokens = minutes = f"shared with {counted[source.resolve()]}"
        elif tokens is not None:
            counted[source.resolve()] = f["id"]
            tokens = f"{tokens:,}"
        status = f.get("status") if f.get("status") in VERIFIER_STATUSES else "open"
        values = [
            f["id"],
            f.get("tier"),
            f.get("suggested"),
            f.get("sources"),
            f.get("location"),
            f.get("claim"),
            f.get("verdict"),
            f.get("proof"),
            f.get("evidence"),
            f.get("reason"),
            tokens,
            minutes,
        ]
        line = "| " + " | ".join(_cell(v) for v in values)
        # The owner status shows only while the decision still covers the finding as this rollup writes it.
        rec = owner.get(("finding", f["id"]))
        written = decisions.finding_digest(dict(zip(COLUMNS, plan.cells(line), strict=False)))
        old = last.get(f["id"], {})
        if rec and rec["status"] in OWNER_STATUSES and rec["digest"] == written:
            status = rec["status"]
        elif not rec and old.get("status") in OWNER_STATUSES and decisions.legacy(old):
            status = old["status"]  # recorded by an older guard: shown as before, and the gate warns
        rows.append(f"{line} | {_cell(status)} |")
    path = settings.spec_dir(cwd, spec) / "review" / "rollup.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        f"# Review rollup: {spec}\n\nBuilt by `guard rollup` from the verifier verdicts. "
        "Owner statuses come from `guard decide`; edits here are not read by the gate.\n\n" + "\n".join(rows) + "\n",
        encoding="utf-8",
    )
    return path


def _rollup_rows(path: Path) -> list[dict[str, str]]:
    first = next((x for x in path.read_text(encoding="utf-8").splitlines() if x.lstrip().startswith("|")), "")
    if plan.cells(first)[0] != "ID":
        raise GateError(f"the gate cannot read {path}: no table with an ID column")
    return decisions.table(path)


def readiness_blocked(spec_dir: Path) -> list[str]:
    overview = spec_dir / "overview.md"
    if not overview.is_file():
        return []
    out = []
    for line in overview.read_text(encoding="utf-8").splitlines():
        row = plan.cells(line) if line.lstrip().startswith("|") else []
        if len(row) > 1 and row[1].startswith("Blocked"):
            out.append(" ".join(c for c in row if c and c != "-"))
    return out


def gate(
    cwd: Path, spec: str, spec_dir: Path | None = None, branch: tuple[str, str] | None = None
) -> tuple[list[str], list[str]]:
    """(refusals, notes). No refusals means spec:complete may continue past its step 1.

    `spec_dir` defaults to the checked-out spec folder; `guard spec-status` passes a copy taken from a branch,
    with `branch`, the (ref, folder) whose history holds the spec's assumptions.md.
    """
    if spec_dir is None:
        spec_dir = settings.spec_dir(cwd, spec)
        branch = branch or ("HEAD", spec_dir.relative_to(top(cwd)).as_posix())
    rollup_md, plan_md = (
        spec_dir / "review" / "rollup.md",
        spec_dir / "implementation-plan.md",
    )
    for need, what in (
        (rollup_md, "build it with `guard rollup`"),
        (plan_md, "the plan is needed"),
    ):
        if not need.is_file():
            raise GateError(f"the gate cannot run: {need} is absent ({what}); refusing")
    if git(cwd, "rev-parse", "--is-shallow-repository", check=False) == "true":
        raise GateError(
            "the gate cannot run: this is a shallow clone, so the gate cannot see a changed-assumption row an earlier "
            "commit removed; run it on a full clone (`git fetch --unshallow`); refusing"
        )
    removed = decisions.removed_rows(cwd, spec, spec_dir, branch[0], f"{branch[1]}/assumptions.md") if branch else {}
    warnings: list[str] = []
    refusals = _refusals(cwd, spec_dir, spec, decisions.read(cwd), removed, warnings)
    exported = spec_dir / "review" / "decisions.jsonl"
    if refusals and exported.is_file() and _export_would_help(cwd, spec, spec_dir, exported, removed, len(refusals)):
        refusals.append(
            f"{exported} holds owner decisions this clone lacks; "
            f"the owner runs `guard decisions import {spec}` (attended), then reruns the gate"
        )
    # A ticket with a marker_start entered a run, so its Blocked row is the run's, not Readiness's.
    entered = {t for t in evidence.tickets(cwd) if any(r["event"] == "marker_start" for r in evidence.records(cwd, t))}
    notes = [
        f"Blocked during a run: {t} ({cells[3] if len(cells) > 3 else ''})"
        for t, cells in plan.status_rows(plan_md).items()
        if t in entered and len(cells) > 1 and cells[1].startswith(plan.BLOCKED)
    ]
    notes += [
        f"Readiness-blocked, never entered the run: {r}"
        for r in readiness_blocked(spec_dir)
        if r.split()[0] not in entered
    ]
    notes += list(dict.fromkeys(warnings))  # one line per id; `guard gate` prints these on stderr
    return refusals, notes


def _export_would_help(
    cwd: Path, spec: str, spec_dir: Path, exported: Path, removed: dict[str, tuple[str, list[str]]], count: int
) -> bool:
    """Only for the hint: the committed export is never trusted, so a broken one just gives no hint."""
    try:
        both = read_jsonl(decisions.path(cwd)) + read_jsonl(exported)
        return len(_refusals(cwd, spec_dir, spec, both, removed)) < count
    except (ValueError, KeyError, TypeError, AttributeError):
        return False


def _refusals(
    cwd: Path,
    spec_dir: Path,
    spec: str,
    records: list[dict[str, Any]],
    removed: dict[str, tuple[str, list[str]]],
    warnings: list[str] | None = None,
) -> list[str]:
    rollup_md, plan_md = spec_dir / "review" / "rollup.md", spec_dir / "implementation-plan.md"
    now, rounds = decisions.subjects(spec_dir), decisions.feedback_rows(spec_dir)
    View = tuple[dict[tuple[str, str], dict[str, Any]], dict[str, str], dict[str, str]]
    views: dict[str | None, View] = {}

    def view(round: str | None = None) -> View:
        """(standing, loose, old) as the records read for a PR-feedback round, or for every other kind of row."""
        if round not in views:
            last = decisions.last_records(cwd, spec, records, round)
            views[round] = (
                decisions.standing(cwd, spec, records, round),
                # Row -> the status of its most recent record, when that record is bound to nothing the gate can check.
                {i: r["status"] for i, r in last.items() if not decisions.bound(r, spec) and not decisions.legacy(r)},
                {i: r["status"] for i, r in last.items() if decisions.legacy(r)},
            )
        return views[round]

    standing, loose, old = view()
    refusals = []

    def settled(kind: str, row_id: str, what: str, round: str | None = None) -> bool:
        """True when the owner's decision covers the row as it reads now, or the reason it does not was added.

        A PR-feedback row is looked up in its `round`, and named with its file when another round holds the id.
        """
        standing, loose, old = view(round)
        rec, digests = standing.get((kind, row_id)), now.get((kind, row_id), [])
        name = again = ""
        if kind == "feedback":
            others = {d for r, found in rounds[row_id].items() if r != round for d in found}
            digests = rounds[row_id][round]
            if len(rounds[row_id]) > 1:
                name, again = f" (pr-feedback-{round}.md)", f" --round {round}"
            # Bound by a guard that stored no round: it is for the row it matches, in whichever round that is.
            if rec is not None and "round" not in rec and rec["digest"] not in digests and rec["digest"] in others:
                rec = None
        name = row_id + name
        said = rec is not None and rec["status"] in decisions.KINDS[kind]
        if len(digests) > 1:
            refusals.append(f"{row_id}: the id is on {len(digests)} {what}; give each its own id")
        elif said and digests and rec["digest"] == digests[0]:
            pass
        elif said:
            refusals.append(f"{name}: changed after the owner ruled on it; rule on it again")
        elif rec is None and old.get(row_id) in decisions.KINDS[kind]:
            if warnings is not None:
                warnings.append(
                    f"{WARNING}{name}: the owner's decision was recorded by an older guard and is not bound to "
                    f"what it was given for; record it again with `guard decide {row_id} {old[row_id]} --spec {spec}"
                    f"{again}` to bind it"
                )
        elif rec is None and loose.get(row_id) in decisions.KINDS[kind]:
            refusals.append(
                f"{name}: the owner's decision was recorded without the content it was given for, so it no longer "
                f"counts; record it again with `guard decide {row_id} {loose[row_id]} --spec {spec}{again}`"
            )
        else:
            return False
        return True

    for row in _rollup_rows(rollup_md):
        tiers = {row.get("Tier", "").lower(), row.get("Suggested", "").lower()}
        if "blocking" not in tiers:
            continue
        status = row.get("Status", "").lower()
        if status == "fixed-verified" or settled("finding", row["ID"], "rollup rows"):
            continue
        refusals.append(f"{row['ID']}: blocking finding is {status or 'open'} ({row.get('Claim', '')})")
    # PR feedback rows use the rollup row format; every row counts, whatever its tier.
    for feedback in sorted((spec_dir / "review").glob("pr-feedback-*.md")):
        round = decisions.feedback_round(feedback)
        for row in _rollup_rows(feedback):
            if row.get("Status", "").lower() == "fixed-verified":
                continue
            if settled("feedback", row["ID"], f"rows of {feedback.name}", round):
                continue
            line = (
                f"{row['ID']} ({feedback.name}): PR feedback is {row.get('Status') or 'open'} ({row.get('Claim', '')})"
            )
            mine = [r for r in decisions.for_spec(records, spec) if r.get("row") == row["ID"]]
            elsewhere = {r["round"] for r in mine if isinstance(r.get("round"), str)}
            given = [
                rec
                for other in sorted(elsewhere - {round})
                if (rec := view(other)[0].get(("feedback", row["ID"]))) is not None
                if rec.get("round") == other and rec["digest"] in rounds[row["ID"]][round]
                if rec["status"] in decisions.KINDS["feedback"]
            ]
            if given:  # the row was moved or copied from another round's file, where the owner ruled on it
                line += (
                    f"; the owner's {given[-1]['status']} was recorded for this row in round {given[-1]['round']}, "
                    f"so record it for this round with `guard decide {row['ID']} {given[-1]['status']} --spec {spec} "
                    f"--round {round}`"
                )
            refusals.append(line)
    lines = plan_md.read_text(encoding="utf-8").splitlines()
    listed = [plan.cells(lines[i])[0] for i in plan.table_rows(lines, "Completion Status")]
    for ticket, cells in plan.status_rows(plan_md).items():
        state = cells[1] if len(cells) > 1 else ""
        if listed.count(ticket) > 1:  # only the last row would be read, so an earlier Blocked one would hide
            refusals.append(
                f"{ticket}: the id is on {listed.count(ticket)} rows of the Completion Status table; give each its own id"
            )
        elif state.startswith(plan.BLOCKED):
            if not settled("ticket", ticket, "Blocked rows"):
                refusals.append(
                    f"{ticket}: Blocked ({cells[3] if len(cells) > 3 else ''}); move it out or accept it with `guard decide {ticket} accepted --spec {spec}`"
                )
        elif state not in FINISHED:
            refusals.append(f"{ticket}: {state or 'no status'}, not Done")
    refusals = list(dict.fromkeys(refusals))  # a duplicate id is reported once, not once per row
    rulings = {row: r for (kind, row), r in standing.items() if kind == "changed" and r["status"] == "accepted"}
    current = {row: d for (kind, row), d in now.items() if kind == "changed"}
    changed, unreadable, _ = decisions.changed_rows(spec_dir)
    by_id: dict[str, list[list[str]]] = {}
    for row in changed:
        by_id.setdefault(row[0], []).append(row)
    for row_id, rows in by_id.items():  # one refusal per id
        found = rows[0][3] if len(rows[0]) > 3 else ""
        again = f"`guard decide {row_id} accepted --spec {spec}`"
        ruling = rulings.get(row_id)
        if not decisions.is_changed_id(row_id, spec):
            refusals.append(f"{row_id}: a changed-assumption id must be {spec}:R<n> ({found}); renumber the row")
        elif len(rows) > 1:
            refusals.append(
                f'{row_id}: the id is on {len(rows)} rows under "Changed during the run"; give each row its own id'
            )
        elif ruling and ruling["digest"] != current[row_id][0]:
            refusals.append(
                f"{row_id}: the row changed after the owner ruled on it ({found}); "
                f"rule on it again in spec:review, then {again}"
            )
        elif not ruling and (loose | old).get(row_id) == "accepted":
            refusals.append(
                f"{row_id}: the owner's ruling was recorded without the row's content, so it no longer counts "
                f"({found}); record it again with {again}"
            )
        elif not ruling:
            refusals.append(
                f"{row_id}: the run changed an assumption ({found}); rule on it in spec:review, then {again}"
            )
    refusals += unreadable
    for row_id, (where, cells) in removed.items():
        ruling = rulings.get(row_id)
        # Only a ruling given on the removed row, as it last read in history, accepts the removal.
        if not (ruling and ruling.get("removed") and ruling["digest"] == decisions.row_digest(cells)):
            refusals.append(
                f"{row_id}: a changed-assumption row was removed from assumptions.md in {where}; restore it, "
                f"or the owner accepts the removal with `guard decide {row_id} accepted --spec {spec}`"
            )
    plan_text = plan_md.read_text(encoding="utf-8")
    refusals += plan.status_problems(plan_text)
    refusals += docs.gate_refusals(spec_dir, plan_text)
    return refusals
