"""`guard tally` counts the verdict rows of a Markdown table and refuses a table that is not complete.

A command quotes the totals it shows the owner from this output, so a dropped, repeated or reworded row is caught
here and never reaches a report as a miscount.
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path
import re

from ticket_guard import plan
from ticket_guard.errors import GuardError


def rows(path: Path, column: str) -> list[dict[str, str]]:
    """The data rows of the first table in `path` that has an `ID` column and `column`."""
    table: list[list[str]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.lstrip().startswith("|"):
            table.append(plan.cells(line))
            continue
        if table and "ID" in table[0] and column in table[0]:
            break
        table = []
    if not table or "ID" not in table[0] or column not in table[0]:
        raise GuardError(f"{path}: no table with ID and {column} columns")
    return [dict(zip(table[0], r, strict=False)) for r in table[2:]]


def tally(
    found: list[dict[str, str]], column: str, allowed: list[str], sequence: str | None, expected: list[str] | None
) -> tuple[Counter[str], list[str]]:
    """(count per allowed verdict, problems). No problems means every expected ID has exactly one allowed verdict."""
    ids = [r.get("ID", "") for r in found]
    problems = [f"{i} appears {n} times" for i, n in Counter(ids).items() if n > 1]
    if expected is None and sequence is not None:
        numbered = re.compile(re.escape(sequence) + r"[1-9]\d*")
        problems += [f"{i} is not {sequence}<n>" for i in dict.fromkeys(ids) if not numbered.fullmatch(i)]
        expected = [f"{sequence}{n}" for n in range(1, len(set(ids)) + 1)]
    for want in expected or []:
        if want not in ids:
            problems.append(f"{want} is missing")
    if expected is not None and sequence is None:
        problems += [f"{i} is not an expected ID" for i in dict.fromkeys(ids) if i not in expected]
    counts: Counter[str] = Counter({a: 0 for a in allowed})
    for r in found:
        if r.get(column) in allowed:
            counts[r[column]] += 1
        else:
            problems.append(f"{r.get('ID')}: verdict '{r.get(column, '')}' is not one of {', '.join(allowed)}")
    return counts, problems
