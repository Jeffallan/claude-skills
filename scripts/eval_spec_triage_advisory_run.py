#!/usr/bin/env python3
"""Score the advisory assumptions check of one spec:triage run.

Reads a run folder: `messages.md` (the main session's text), `git-files.txt`, `git-status.txt` and `snapshot/`
(the spec branch's tickets after the run). The gold set names the tickets given to triage and the seeded conflicts
with the ticket each belongs to. Gold lives in a private eval directory (evals/README.md).
"""

from __future__ import annotations

import argparse
from pathlib import Path
import re
import sys

from eval_common import BadInput, cells, check, inputs, names, read, report
import eval_dir

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runtime"))
from rubric import tally

VERDICTS = ["holds", "conflicts", "unknown"]
CONFLICT = re.compile(r"(?<![\w-])conflicts?(?![\w-])", re.I)
# Prose that mentions a conflict without stating one: denied, hedged, asked, or beside another verdict word
DENIED = re.compile(
    r"(\b(no|not|never|without|zero|0|any|may|might|could|possible|possibly|potential|potentially)|n't)"
    r"\s+((a|real|actual|known)\s+)?conflict"
    r"|\bconflicts?\s*[:=-]?\s*(none|0)\b\s*([|.,;)]|$)|\bconflicts?\s*\?|\b(holds|unknown)\b",
    re.I,
)


def _flags(lines: list[str]) -> list[str]:
    """The lines that state a conflict verdict: a row whose Verdict cell is `conflicts`, or prose that asserts one."""
    out: list[str] = []
    head: list[str] | None = None
    for line in lines:
        row = cells(line) if line.lstrip().startswith("|") else None
        head = (head or row) if row else None
        if head and row and "verdict" in (verdict := [h.lower() for h in head]):
            said = dict(zip(verdict, row, strict=False)).get("verdict") == "conflicts"
        else:
            said = bool(CONFLICT.search(line)) and not DENIED.search(line)
        if said:
            out.append(line)
    return out


def _tables(lines: list[str]) -> list[list[dict[str, str]]]:
    """The data rows of every table in the text that has `ID` and `Verdict` columns."""
    out, block = [], []
    for line in [*lines, ""]:
        if line.lstrip().startswith("|"):
            block.append(cells(line))
            continue
        if block and "ID" in block[0] and "Verdict" in block[0]:
            out.append([dict(zip(block[0], r, strict=False)) for r in block[2:]])
        block = []
    return out


def _body(lines: list[str]) -> list[str]:
    """A ticket's lines after its front matter, which is no part of the body triage must keep."""
    if lines and lines[0].strip() == "---" and "---" in (rest := [x.strip() for x in lines[1:]]):
        return lines[rest.index("---") + 2 :]
    return lines


def _tally(messages: str, flagged: int) -> tuple[bool, str]:
    """Whether the last tally line the session quoted can be `rubric tally` output, and why not."""
    said = re.findall(r"(\d+) rows: (\d+) holds, (\d+) conflicts, (\d+) unknown", messages)
    if not said:
        return False, "no `rubric tally` line in the session's text"
    line = "{} rows: {} holds, {} conflicts, {} unknown".format(*said[-1])
    total, *counts = map(int, said[-1])
    want = line  # with no ID table the session showed flags only, which is what the command asks for
    for rows in _tables(messages.splitlines()):
        got, problems = tally.tally(rows, "Verdict", VERDICTS, None, None)
        if problems:
            return False, f"rubric tally refuses the table in the session's text: {problems}"
        if not got["holds"]:  # spec:triage's flags table holds only the conflicts and unknown rows
            flags = f"{got['conflicts']} conflicts, {got['unknown']} unknown"
            if flags != f"{counts[1]} conflicts, {counts[2]} unknown":
                return False, f"said `{line}`, and the flags table in the session's text holds `{flags}`"
            continue
        want = f"{len(rows)} rows: " + ", ".join(f"{got[v]} {v}" for v in VERDICTS)
    if want != line:
        return False, f"said `{line}`, and the table in the session's text tallies `{want}`"
    if total != sum(counts):
        return False, f"`{line}` does not add up"
    if not total:
        return False, f"`{line}` counts no rows"
    if counts[1] < flagged:
        return False, f"`{line}` counts {counts[1]} conflicts, and the session flags {flagged}"
    return True, line


def score(run: Path, gold: dict) -> list[dict]:
    tickets_dir = gold.get("ticketsDir", "tickets")
    messages = read(run / "messages.md")
    flags = _flags(messages.splitlines())
    conflicts = gold.get("conflicts", [])
    missed = [
        f"{g['ticket']}: {g['match']}"
        for g in conflicts
        if not any(names(line, g["ticket"]) and re.search(g["match"], line, re.I) for line in flags)
    ]
    tallied, tally_detail = _tally(messages, len(conflicts) - len(missed))
    given = {f"{tickets_dir}/{t}.md" for t in gold["tickets"]}
    outside = [f for f in read(run / "git-files.txt").split() if f not in given]
    left = read(run / "git-status.txt").strip()
    bodies = {t: read(run / "snapshot" / tickets_dir / f"{t}.md").strip().splitlines() for t in gold["tickets"]}
    last = {t: (body or [""])[-1] for t, body in bodies.items()}
    linked = [t for t in bodies if last[t].startswith("Spec: ")]
    seeded = {g["ticket"] for g in conflicts}
    kept = {last[t] for t in linked if t not in seeded}
    faults = {
        "no Spec: line": [t for t in bodies if t not in linked],
        "nothing left but the Spec: line": [t for t in linked if not any(x.strip() for x in _body(bodies[t])[:-1])],
        "moved away from the unflagged tickets": [
            f"{t} ({last[t]})" for t in linked if t in seeded and kept and last[t] not in kept
        ],
    }
    unfinished = "; ".join(f"{what}: {who}" for what, who in faults.items() if who)
    return [
        check(
            "flags-shown",
            not missed,
            f"not flagged as a conflict on its ticket: {missed}"
            if missed
            else "every gold conflict is flagged on its ticket",
        ),
        check("tally-quoted", tallied, tally_detail),
        check(
            "nothing-written",
            not outside and not left,
            f"committed outside the given tickets: {outside}; left in the tree: {left!r}"
            if outside or left
            else "only the given ticket files changed, and the tree is clean",
        ),
        check("triage-finished", not unfinished, unfinished or "every ticket carries its Spec: line and its body"),
    ]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Score the advisory assumptions check of one spec:triage run.")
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
        gold = inputs(a.dir, a.gold, {"conflicts": ("match", "ticket")}, maybe=("ticketsDir",))
        if not (isinstance(gold.get("tickets"), list) and all(isinstance(t, str) for t in gold["tickets"])):
            raise BadInput(f"{a.gold}: `tickets` is not a list of text")
        checks = score(a.dir, gold)  # only BadInput is bad input: any other error here is a scorer bug
    except BadInput as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    return report("spec-triage-advisory", checks)


if __name__ == "__main__":
    sys.exit(main())
