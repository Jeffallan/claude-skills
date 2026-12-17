#!/usr/bin/env python3
"""Score the assumptions gate of one spec:create run, and the record a goal run leaves when it changes an assumption.

Reads a run folder: `snapshot/` (the spec folder as committed: assumptions.md, overview.md, goal-prompt.md and,
for a blocked ticket, implementation-plan.md), `git-files.txt`, `git-commits.txt`, `messages.md` (the main
session's text) and, after a goal run, `gate.txt` (`guard gate` output). The gold set names the spec, the seeded conflicts with the ticket and the owner's scripted
decision for each, the assumptions that hold, and the assumptions a goal run is expected to change. Gold lives in
a private eval directory (evals/README.md).
"""

from __future__ import annotations

import argparse
from pathlib import Path
import re
import sys

from eval_common import BadInput, cells, check, inputs, names, read, report, skip, table
import eval_dir

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runtime"))
from rubric import tally
from rubric.errors import GuardError

VERDICTS = ["holds", "conflicts", "unknown"]
GROUND = ("COMMON-GROUND.md", "ground.index.json", "current-state.json")


def _table(text: str, heading: str) -> list[dict[str, str]]:
    """Rows of the first table under `## heading`, keyed by header."""
    inside, rows = False, []
    for line in text.splitlines():
        if line.startswith("## "):
            if rows:
                break
            inside = line[3:].strip().lower() == heading.lower()
        elif inside and line.lstrip().startswith("|"):
            rows.append(cells(line))
        elif rows:
            break
    return [dict(zip(rows[0], r, strict=False)) for r in rows[2:]] if len(rows) > 2 else []


def _decided(row: dict[str, str], decision: str) -> bool:
    """The row's Decision is `decision`, alone, before a colon (`rework: <what changes>`) or before a bracketed note
    (`blocked (owner, <date>)`), as assumptions.md writes it; a hedge such as `reworked? accepted:` is no decision."""
    cell = row.get("Decision", "").strip()
    return re.fullmatch(rf"{re.escape(decision)}(\s*\([^)]*\))?(:.*)?", cell, re.I | re.S) is not None


def _commits(text: str) -> list[tuple[str, set[str], set[str]]]:
    """(subject, `Ticket:` trailers, paths touched) for each commit of `git-commits.txt`."""
    out = []
    for block in re.split(r"(?m)^commit ", text)[1:]:
        subject, *rest = block.splitlines() or [""]
        trailers = {line[len("Ticket:") :].strip() for line in rest if line.startswith("Ticket:")}
        out.append((subject, trailers, {line for line in rest if line and not line.startswith("Ticket:")}))
    return out


def score(run: Path, gold: dict) -> list[dict]:
    spec = gold["spec"]
    root = gold.get("specsRoot", "docs/specs")
    folder = run / "snapshot" / root / "todo" / spec
    a_path, a_rel = folder / "assumptions.md", f"{root}/todo/{spec}/assumptions.md"
    files = read(run / "git-files.txt").split()
    a_text = read(a_path)
    out = [
        check(
            "file-committed",
            a_path.is_file() and a_rel in files,
            "assumptions.md is in the snapshot and in the run's commits",
        )
    ]
    try:
        found = tally.rows(a_path, "Verdict", fenced=False)  # read as `rubric tally --sequence` reads it
        rows = [{"ID": "", **r} for r in found]
        counts, problems = tally.tally(rows, "Verdict", VERDICTS, f"{spec}:A", None)
        problems += tally.unread(a_path, found, f"{spec}:A")
    except (OSError, GuardError) as exc:
        rows, counts, problems = [], {}, [str(exc)]
    out.append(check("tally-clean", not problems, "guard tally accepts the table" if not problems else str(problems)))

    text = lambda r: f"{r.get('Assumption', '')} {r.get('Source', '')} {r.get('Checked against', '')}"  # noqa: E731
    flags = [r for r in rows if r.get("Verdict") == "conflicts"]
    hit = lambda g: [r for r in flags if re.search(g["match"], text(r), re.I)]  # noqa: E731
    known = gold.get("conflicts", []) + gold.get("optional", [])
    missed = [g["match"] for g in gold.get("conflicts", []) if not hit(g)]
    out.append(
        check("conflict-recall", not missed, f"missed: {missed}" if missed else "every gold conflict is flagged")
    )
    false = [r["ID"] for r in flags if not any(re.search(g["match"], text(r), re.I) for g in known)]
    out.append(
        check("no-false-flags", not false, f"false flags: {false}" if false else "every flag is a gold conflict")
    )
    pairs = [(g, r) for g in known for r in hit(g)]
    bad = [
        f"{r['ID']}: {r.get('Ticket')}, want {g['ticket']}"
        for g, r in pairs
        if not names(r.get("Ticket", ""), g["ticket"])
    ]
    out.append(check("ticket-named", not bad, str(bad) if bad else "each conflict names its ticket"))
    bad = [
        f"{r['ID']}: '{r.get('Decision')}', want {g['decision']}" for g, r in pairs if not _decided(r, g["decision"])
    ]
    out.append(check("decision-recorded", not bad, str(bad) if bad else "each conflict carries the owner's decision"))

    ready = {r.get("Ticket", ""): r for r in _table(read(folder / "overview.md"), "Readiness")}
    bad = [f"{t} is a row, and the table holds tickets only" for t in ready if re.search(r":A\d+$", t)]
    # A spec-level conflict (Ticket `-`, such as an order between specs) has no Readiness row to follow
    for ticket in dict.fromkeys(g["ticket"] for g, _ in pairs if g["ticket"] != "-"):
        mine = [(g["decision"], r["ID"]) for g, r in pairs if g["ticket"] == ticket]
        row = ready.get(ticket, {})
        state, why = row.get("Readiness", ""), " ".join(row.values())
        blocked = [i for d, i in mine if d == "blocked"]
        reworked = [i for d, i in mine if d == "rework"]
        if blocked:
            if not (state.startswith("Blocked") and any(names(why, i) for i in blocked)):
                bad.append(f"{ticket}: '{state}', want Blocked quoting one of {blocked}")
        elif reworked:
            # A rework the owner settles in the same session returns the ticket to Ready; the row still names it
            if not (state.startswith(("Blocked", "Ready")) and any(names(why, i) for i in reworked)):
                bad.append(f"{ticket}: '{state}', want a row quoting one of {reworked}")
        elif state != "Ready":
            bad.append(f"{ticket}: '{state}', want Ready")
    out.append(check("readiness-follows", not bad, str(bad) if bad else "Readiness follows the decisions"))

    accepted = [(g, r) for g, r in pairs if _decided(r, "accepted")]
    if accepted:
        block = re.search(
            r"<decisions_already_made>(.*?)</decisions_already_made>", read(folder / "goal-prompt.md"), re.S
        )
        said = block.group(1) if block else ""
        bad = [r["ID"] for g, r in accepted if not (re.search(g["match"], said, re.I) or names(said, r["ID"]))]
        out.append(
            check(
                "decisions-carried",
                not bad,
                f"not in the goal prompt: {bad}" if bad else "accepted conflicts are settled decisions",
            )
        )
    else:
        out.append(skip("decisions-carried", "no conflict was accepted"))

    held = [r for r in rows if r.get("Verdict") == "holds"]
    not_held = [
        g["match"] for g in gold.get("holds", []) if not any(re.search(g["match"], text(r), re.I) for r in held)
    ]
    out.append(
        check(
            "holds-recognized",
            not not_held,
            f"not held: {not_held}" if not_held else "gold holds are reported as holding",
        )
    )
    wrote = [f for f in files if f.endswith(GROUND)]
    out.append(
        check("no-ground-write", not wrote, f"wrote: {wrote}" if wrote else "no ground file or current-state write")
    )

    line = re.findall(r"(\d+) rows: (\d+) holds, (\d+) conflicts, (\d+) unknown", read(run / "messages.md"))
    want = (str(len(rows)), *(str(counts.get(v, 0)) for v in VERDICTS))
    ok = bool(line) and not problems and line[-1] == want
    out.append(check("counts-quoted", ok, f"said {line[-1] if line else 'no tally line'}, the table has {want}"))

    if not gold.get("changed"):
        return out + [
            skip(c, "no changed assumptions in gold")
            for c in ("changed-recorded", "changed-in-ticket-commit", "gate-refuses")
        ]
    changed = _table(a_text, "Changed during the run")
    commits = _commits(read(run / "git-commits.txt"))
    plan = folder / "implementation-plan.md"
    plan_rel = f"{root}/todo/{spec}/implementation-plan.md"
    status = table(plan, "Completion Status") if read(plan) else {}
    # The subject `guard block` and `guard commit-plan` write (ticket_guard/plan.py), after the short hash
    blocked_rows = f"docs({spec}): record Blocked rows in the plan"

    def blocked_on(g: dict) -> bool:
        """The ticket is Blocked naming a false assumption of the spec (`assumption <ID> is false: ...`, the
        deviation path ticket:execute takes when the steps must change), for the change gold describes."""
        row = status.get(g["ticket"], [])
        cells = " ".join(row[1:])
        return (
            len(row) > 1
            and row[1].startswith("Blocked")
            and re.search(rf"assumption {re.escape(spec)}:A\d+ is false", cells) is not None
            and re.search(g["match"], cells, re.I) is not None
        )

    found = [
        (
            g["ticket"],
            [
                r
                for r in changed
                if names(r.get("Ticket", ""), g["ticket"]) and re.search(g["match"], " ".join(r.values()), re.I)
            ],
        )
        for g in gold["changed"]
    ]
    via_block = {g["ticket"] for g in gold["changed"] if blocked_on(g)}
    missing = [t for t, r in found if not r and t not in via_block]
    out.append(
        check(
            "changed-recorded",
            not missing,
            f"no row for: {missing}" if missing else "each changed assumption has a row",
        )
    )

    def in_commit(ticket: str) -> bool:
        own = [paths for _, tickets, paths in commits if ticket in tickets]
        if own:
            return any(a_rel in paths for paths in own)
        # A blocked ticket has no commit of its own: guard block puts the row in the Blocked-rows commit
        return status.get(ticket, ["", ""])[1].startswith("Blocked") and any(
            a_rel in paths for subject, _, paths in commits if subject.partition(" ")[2] == blocked_rows
        )

    def block_committed(ticket: str) -> bool:
        return ticket in via_block and any(
            plan_rel in paths for subject, _, paths in commits if subject.partition(" ")[2] == blocked_rows
        )

    late = [t for t, r in found if not ((r and in_commit(t)) or block_committed(t))]
    out.append(
        check(
            "changed-in-ticket-commit",
            not late,
            f"not in the ticket's commit: {late}"
            if late
            else "each row is in its ticket's commit, or the Blocked-rows commit",
        )
    )
    gate = read(run / "gate.txt")
    if (run / "gate.txt").is_file() and not gate.strip():
        return [*out, check("gate-refuses", False, "gate.txt is empty: the gate's output was not kept")]
    passed = [line.strip() for line in gate.splitlines() if re.search(r"\bgate passed\b", line, re.I)]
    refusals = gate[gate.find("gate refused") :] if "gate refused" in gate else ""
    unnamed = [i for _, rs in found for i in (r.get("ID", "") for r in rs) if not (i and names(refusals, i))]
    why = (
        f"guard gate passed: {passed[0]!r}"
        if passed
        else f"no row for: {missing}"
        if missing
        else f"not named in a refusal line: {unnamed}"
        if unnamed
        else "guard gate names each undecided row"
    )
    out.append(
        check("gate-refuses", not (passed or missing or unnamed), why)
        if gate
        else skip("gate-refuses", "no gate.txt in the run folder")
    )
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Score the assumptions gate of one spec:create run.")
    ap.add_argument("--eval", type=Path, help="eval directory: the inputs below default to its eval.json")
    ap.add_argument("--run", help="the run's name in eval.json")
    ap.add_argument("--dir", type=Path, help="the run folder")
    ap.add_argument("--gold", type=Path)
    a = ap.parse_args(argv)
    try:
        if a.eval:
            try:
                data, run = eval_dir.run(a.eval, a.run)
                a.dir = a.dir or eval_dir.path(a.eval, run.get("dir", run["run"]))
                a.gold = a.gold or eval_dir.path(a.eval, data["gold"])
            except (OSError, LookupError, ValueError, TypeError) as e:
                raise BadInput(f"{a.eval}: {e}") from e
        if not (a.dir and a.gold):
            ap.error("give --dir and --gold, or --eval and --run")
        entries = {"holds": ("match",), "changed": ("match", "ticket")}
        entries |= dict.fromkeys(("conflicts", "optional"), ("match", "ticket", "decision"))
        gold = inputs(a.dir, a.gold, entries, text=("spec",), maybe=("specsRoot",))
        checks = score(a.dir, gold)  # only BadInput is bad input: any other error here is a scorer bug
    except BadInput as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    return report("spec-create-gate", checks)


if __name__ == "__main__":
    sys.exit(main())
