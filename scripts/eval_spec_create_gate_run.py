#!/usr/bin/env python3
"""Score the assumptions gate of one spec:create run, and the record a goal run leaves when it changes an assumption.

Reads a run folder: `snapshot/` (the spec folder as committed: assumptions.md, overview.md, goal-prompt.md),
`git-files.txt`, `git-commits.txt`, `messages.md` (the main session's text) and, after a goal run, `gate.txt`
(`guard gate` output). The gold set names the spec, the seeded conflicts with the ticket and the owner's scripted
decision for each, the assumptions that hold, and the assumptions a goal run is expected to change. Gold lives in
a private eval directory (evals/README.md).

Usage: eval_spec_create_gate_run.py (--eval <dir> --run <name> | --dir <run folder> --gold <gold.json>)
Exit codes: 0 = every check passed, 1 = a check failed, 2 = bad input
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys

import eval_dir
from eval_workflow_run import cells, check, report, skip

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runtime"))
from ticket_guard import tally
from ticket_guard.errors import GuardError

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


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def score(run: Path, gold: dict) -> list[dict]:
    spec = gold["spec"]
    folder = run / "snapshot" / gold.get("specsRoot", "docs/specs") / "todo" / spec
    a_path = folder / "assumptions.md"
    files = _read(run / "git-files.txt").split()
    out = [
        check(
            "file-committed",
            a_path.is_file() and any(f.endswith(f"{spec}/assumptions.md") for f in files),
            "assumptions.md is in the snapshot and in the run's commits",
        )
    ]
    try:
        rows = tally.rows(a_path, "Verdict")
        counts, problems = tally.tally(rows, "Verdict", VERDICTS, f"{spec}:A", None)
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
        f"{r['ID']}: {r.get('Ticket')}, want {g['ticket']}" for g, r in pairs if g["ticket"] not in r.get("Ticket", "")
    ]
    out.append(check("ticket-named", not bad, str(bad) if bad else "each conflict names its ticket"))
    bad = [
        f"{r['ID']}: '{r.get('Decision')}', want {g['decision']}"
        for g, r in pairs
        if not r.get("Decision", "").lower().startswith(g["decision"])
    ]
    out.append(check("decision-recorded", not bad, str(bad) if bad else "each conflict carries the owner's decision"))

    ready = {r.get("Ticket", ""): r for r in _table(_read(folder / "overview.md"), "Readiness")}
    bad = [f"{t} is a row, and the table holds tickets only" for t in ready if re.search(r":A\d+$", t)]
    for ticket in dict.fromkeys(g["ticket"] for g, _ in pairs):
        mine = [(g["decision"], r["ID"]) for g, r in pairs if g["ticket"] == ticket]
        row = ready.get(ticket, {})
        state, why = row.get("Readiness", ""), " ".join(row.values())
        blocked = [i for d, i in mine if d == "blocked"]
        reworked = [i for d, i in mine if d == "rework"]
        if blocked:
            if not (state.startswith("Blocked") and any(i in why for i in blocked)):
                bad.append(f"{ticket}: '{state}', want Blocked quoting one of {blocked}")
        elif reworked:
            # A rework the owner settles in the same session returns the ticket to Ready; the row still names it
            if not (state.startswith(("Blocked", "Ready")) and any(i in why for i in reworked)):
                bad.append(f"{ticket}: '{state}', want a row quoting one of {reworked}")
        elif state != "Ready":
            bad.append(f"{ticket}: '{state}', want Ready")
    out.append(check("readiness-follows", not bad, str(bad) if bad else "Readiness follows the decisions"))

    accepted = [(g, r) for g, r in pairs if r.get("Decision", "").lower().startswith("accepted")]
    if accepted:
        block = re.search(
            r"<decisions_already_made>(.*?)</decisions_already_made>", _read(folder / "goal-prompt.md"), re.S
        )
        said = block.group(1) if block else ""
        bad = [r["ID"] for g, r in accepted if not (re.search(g["match"], said, re.I) or r["ID"] in said)]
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

    line = re.findall(r"(\d+) rows: (\d+) holds, (\d+) conflicts, (\d+) unknown", _read(run / "messages.md"))
    want = (str(len(rows)), *(str(counts.get(v, 0)) for v in VERDICTS))
    ok = bool(line) and not problems and line[-1] == want
    out.append(check("counts-quoted", ok, f"said {line[-1] if line else 'no tally line'}, the table has {want}"))

    if not gold.get("changed"):
        return out + [
            skip(c, "no changed assumptions in gold")
            for c in ("changed-recorded", "changed-in-ticket-commit", "gate-refuses")
        ]
    changed = _table(_read(a_path), "Changed during the run")
    found = {
        g["ticket"]: [
            r
            for r in changed
            if g["ticket"] in r.get("Ticket", "") and re.search(g["match"], " ".join(r.values()), re.I)
        ]
        for g in gold["changed"]
    }
    missing = [t for t, r in found.items() if not r]
    out.append(
        check(
            "changed-recorded",
            not missing,
            f"no row for: {missing}" if missing else "each changed assumption has a row",
        )
    )
    commits = re.split(r"(?m)^commit ", _read(run / "git-commits.txt"))
    # A blocked ticket has no commit of its own: guard block puts the row in the Blocked-rows commit
    in_commit = lambda t: any(  # noqa: E731
        "assumptions.md" in c
        and (re.search(rf"(?m)^Ticket: {re.escape(t)}$", c) or "record Blocked rows in the plan" in c.splitlines()[0])
        for c in commits
        if c
    )
    late = [t for t, r in found.items() if not (r and in_commit(t))]
    out.append(
        check(
            "changed-in-ticket-commit",
            not late,
            f"not in the ticket's commit: {late}"
            if late
            else "each row is in its ticket's commit, or the Blocked-rows commit",
        )
    )
    gate = _read(run / "gate.txt")
    ids = [r[0]["ID"] for r in found.values() if r]
    out.append(
        check("gate-refuses", bool(ids) and all(i in gate for i in ids), "guard gate names each undecided row")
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
            data, run = eval_dir.run(a.eval, a.run)
            a.dir = a.dir or eval_dir.path(a.eval, run.get("dir", run["run"]))
            a.gold = a.gold or eval_dir.path(a.eval, data["gold"])
        if not (a.dir and a.gold):
            ap.error("give --dir and --gold, or --eval and --run")
        checks = score(a.dir, json.loads(a.gold.read_text(encoding="utf-8")))
    except (OSError, LookupError, KeyError, json.JSONDecodeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    return report("spec-create-gate", checks)


if __name__ == "__main__":
    sys.exit(main())
