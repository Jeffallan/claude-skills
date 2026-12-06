#!/usr/bin/env python3
"""Score the advisory assumptions check of one spec:triage run.

Reads a run folder: `messages.md` (the main session's text), `git-files.txt`, `git-status.txt` and `snapshot/`
(the spec branch's tickets after the run). The gold set names the tickets given to triage and the seeded conflicts
with the ticket each belongs to. Gold lives in a private eval directory (evals/README.md).

Usage: eval_spec_triage_advisory_run.py (--eval <dir> --run <name> | --dir <run folder> --gold <gold.json>)
Exit codes: 0 = every check passed, 1 = a check failed, 2 = bad input
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys

import eval_dir
from eval_workflow_run import check, report


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def score(run: Path, gold: dict) -> list[dict]:
    tickets_dir = gold.get("ticketsDir", "tickets")
    messages = _read(run / "messages.md")
    lines = messages.splitlines()
    missed = [
        f"{g['ticket']}: {g['match']}"
        for g in gold.get("conflicts", [])
        if not any(g["ticket"] in line and re.search(g["match"], line, re.I) for line in lines)
    ]
    tally = re.findall(r"\d+ rows: \d+ holds, \d+ conflicts, \d+ unknown", messages)
    outside = [f for f in _read(run / "git-files.txt").split() if not f.startswith(f"{tickets_dir}/")]
    left = _read(run / "git-status.txt").strip()
    unlinked = [
        t
        for t in gold["tickets"]
        if not (_read(run / "snapshot" / tickets_dir / f"{t}.md").strip().splitlines() or [""])[-1].startswith("Spec: ")
    ]
    return [
        check(
            "flags-shown",
            not missed,
            f"not flagged on its ticket: {missed}" if missed else "every gold conflict is flagged on its ticket",
        ),
        check("tally-quoted", bool(tally), tally[-1] if tally else "no `guard tally` line in the session's text"),
        check(
            "nothing-written",
            not outside and not left,
            f"committed outside {tickets_dir}/: {outside}; left in the tree: {left!r}"
            if outside or left
            else "only ticket files changed, and the tree is clean",
        ),
        check(
            "triage-finished",
            not unlinked,
            f"no Spec: line: {unlinked}" if unlinked else "every ticket carries its Spec: line",
        ),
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
            data, run = eval_dir.run(a.eval, a.run)
            a.dir = a.dir or eval_dir.path(a.eval, run.get("dir", run["run"]))
            a.gold = a.gold or eval_dir.path(a.eval, data["gold"])
        if not (a.dir and a.gold):
            ap.error("give --dir and --gold, or --eval and --run")
        checks = score(a.dir, json.loads(a.gold.read_text(encoding="utf-8")))
    except (OSError, LookupError, KeyError, json.JSONDecodeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    return report("spec-triage-advisory", checks)


if __name__ == "__main__":
    sys.exit(main())
