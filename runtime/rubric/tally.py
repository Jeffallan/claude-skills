"""`rubric tally` counts the verdict rows of a Markdown table and refuses a table that is not complete.

A command quotes the totals it shows the owner from this output, so a dropped, repeated or reworded row is caught
here and never reaches a report as a miscount.
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path
import re

from rubric import plan
from rubric.errors import GuardError


def _lines(path: Path, fenced: bool) -> list[tuple[int, str]]:
    """Numbered lines of `path`; with `fenced` false, each line of a fenced code block or HTML comment reads as
    blank (a `<!--` inside a fence opens nothing)."""
    lines = path.read_text(encoding="utf-8").splitlines()
    if fenced:
        return list(enumerate(lines, 1))
    inside = plan.fenced(lines)
    return list(enumerate(plan.uncommented([line if not inside[n] else "" for n, line in enumerate(lines)]), 1))


def rows(path: Path, column: str, fenced: bool = True) -> list[dict[str, str]]:
    """The data rows of the first table in `path` that has an `ID` column and `column`."""
    table: list[list[str]] = []
    for _, line in _lines(path, fenced):
        if line.lstrip().startswith("|"):
            table.append(plan.cells(line))
            continue
        if table and "ID" in table[0] and column in table[0]:
            break
        table = []
    if not table or "ID" not in table[0] or column not in table[0]:
        raise GuardError(f"{path}: no table with ID and {column} columns")
    return [dict(zip(table[0], r, strict=False)) for r in table[2:]]


def unread(path: Path, found: list[dict[str, str]], sequence: str) -> list[str]:
    """What shows that `found` is not the whole table: no rows, a `<sequence><n>` row or mention beyond them."""
    problems = [] if found else ["the table has no rows"]
    lines = _lines(path, fenced=False)
    # `s:A03` and `s:a3` are `s:A3` written another way.
    numbered = re.compile(re.escape(sequence) + r"0*([1-9]\d*)", re.IGNORECASE)

    def same(written: str) -> str:
        match = numbered.fullmatch(written)
        return f"{sequence}{int(match[1])}" if match else written

    counted = Counter(same(r.get("ID", "")) for r in found)
    before, column = 0, None
    for number, line in lines:
        if not line.lstrip().startswith("|"):
            continue
        row = plan.cells(line)
        if number != before + 1:  # a table starts: read its ID column, or every cell when it has no such header
            column = row.index("ID") if "ID" in row else None
        before = number
        for written in row if column is None else row[column : column + 1]:
            if not numbered.fullmatch(written):
                continue
            if counted[same(written)]:
                counted[same(written)] -= 1
            else:
                problems.append(f"{written} on line {number} is outside the table that was counted")
    # The lookbehind keeps `xs:A3` or `old-s:A3` from reading as `s:A3`.
    mention = re.compile(r"(?<![\w:-])" + re.escape(sequence) + r"0*([1-9]\d*)(?!\w)", re.IGNORECASE)
    highest = max((int(n) for _, line in lines for n in mention.findall(line)), default=0)
    return problems + [f"{sequence}{n} is missing" for n in range(len(counted) + 1, highest + 1)]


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


# The Decision cell each verdict may carry: `-` or `<word>: <why>`, the form `spec:create` records the owner's answer in.
DECISIONS = {
    "holds": re.compile(r"-"),
    "conflicts": re.compile(r"(rework|accepted|blocked): \S.*|state is wrong: spec:current"),
    "unknown": re.compile(r".+"),
}
FORMS = {
    "holds": "-",
    "conflicts": "rework: <why>, accepted: <why>, blocked: <why> or state is wrong: spec:current",
    "unknown": "- or the owner's note",
}


def decisions(path: Path, found: list[dict[str, str]], column: str) -> list[str]:
    """Each row whose Decision cell is not a form its verdict allows."""
    if found and "Decision" not in found[0]:
        return [f"{path}: no Decision column"]
    return [
        f"{r.get('ID')}: decision '{r['Decision']}' for {r.get(column)}, want {FORMS[r[column]]}"
        for r in found
        if r.get(column) in DECISIONS and not DECISIONS[r[column]].fullmatch(r["Decision"].strip())
    ]


def kinds(path: Path, found: list[dict[str, str]], allowed: list[str]) -> list[str]:
    """Each row whose Kind cell is not one of `allowed`."""
    if found and "Kind" not in found[0]:
        return [f"{path}: no Kind column"]
    return [
        f"{r.get('ID')}: kind '{r['Kind']}' is not one of {', '.join(allowed)}"
        for r in found
        if r["Kind"].strip(" `") not in allowed
    ]
