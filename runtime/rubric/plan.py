"""Read and edit the Completion Status, Execution Order and Open questions tables of an implementation plan."""

from __future__ import annotations

from collections.abc import Callable
from fnmatch import fnmatch
from pathlib import Path
import re
import shlex

from rubric import files, settings
from rubric.errors import GuardError
from rubric.gitutil import git, git_paths, top

CELL_SPLIT = re.compile(r"(?<!\\)\|")
DONE, BLOCKED, PENDING = "Done", "Blocked", "Pending"
STATUSES = (PENDING, DONE, "Already done", BLOCKED)
FINISHED = (DONE, "Already done")  # a ticket no later step works on
SETTLED = (*FINISHED, BLOCKED)
READINESS = ("Ready", "Blocked: question", "Blocked: decision", "Blocked: needs-spec", "Already done")
TYPES = ("test", "test-gap", "stand-in", "refactor")
HEADING = re.compile(r"### ([^:\s]+):")
LABEL = re.compile(r"\*\*([^*:]+):\*\*\s*(.*)")
CRITERIA = "Acceptance criteria"
REQUIRED = ["Skill", "Docs", "Depends on", "Type", "RED", "RED files"]
OWN_SKILLS = "fullstack-dev-skills:"
LISTED = re.compile(r": (.+?), in that order")
NEEDS = re.compile(r"\(needs ([^\s<>()]+) Done\)")  # an id holding < or > is the template placeholder
CHANGED_HEADING = re.compile(r"(#{2,3})\s+Changed during the run\b", re.IGNORECASE)
CHANGED_ID = re.compile(r"([^\W_][\w.-]*):R(\d+)", re.IGNORECASE)  # loose: any case, decoration around it left out
BARE_ID = re.compile(r"R\d+", re.IGNORECASE)
DECORATION = "`*_~ \t.,;:!?()[]<>\"'-+#"
FENCE = re.compile(r"[ \t]*(`{3,}|~{3,})(.*)")
ANY_HEADING = re.compile(r"(#{1,6})\s")
SEPARATOR_CELL = re.compile(r":?-+:?")
CODE_SPAN = re.compile(r"`([^`]+)`")
VERIFICATION_ROW = re.compile(r"\|\s*\*\*Verification\*\*\s*\|")
MUST_BE_EMPTY = re.compile(r"\b(nothing|empty|no match(es)?)\b", re.IGNORECASE)
EXCLUDE_PATHSPEC = re.compile(r":(?:!|\^|\(exclude[^)]*\))(.*)")
GREP_VALUE_OPTIONS = frozenset(
    {"-f", "-m", "-A", "-B", "-C", "--file", "--max-count", "--context", "--after-context", "--before-context"}
)


def cells(line: str) -> list[str]:
    return [c.strip() for c in CELL_SPLIT.split(line.strip().strip("|"))]


def fenced(lines: list[str]) -> list[bool]:
    """For each line, whether it is a code fence or inside one. The guard's one fence rule.

    A fence opens on a line whose first characters after any indentation (spaces or tabs, as in a list item) are
    three or more backticks or tildes. Only a line of the same character, at least as many of them and with nothing
    after, closes it; an unclosed fence runs to the end.
    """
    out, opened = [], ""
    for line in lines:
        mark = FENCE.match(line)
        out.append(bool(opened or mark))
        if not opened:
            opened = mark[1] if mark else ""
        elif mark and mark[1][0] == opened[0] and len(mark[1]) >= len(opened) and not mark[2].strip():
            opened = ""
    return out


COMMENT = re.compile(r"<!--.*?(?:-->|\Z)", re.DOTALL)


def uncommented(lines: list[str]) -> list[str]:
    """`lines` with each HTML comment replaced by only the newlines it held, so line numbers and the text outside
    it are kept. An unclosed `<!--` runs to the end."""
    # shortcut: a <!-- inside an inline code span opens a comment; upgrade if a real doc trips on it.
    if not lines:
        return []
    return COMMENT.sub(lambda m: "\n" * m[0].count("\n"), "\n".join(lines)).split("\n")


def _table(lines: list[str], heading: str) -> list[int]:
    """Line indexes of the data rows of the first table under `## <heading>`."""
    return _table_lines(lines, heading)[2:]  # header and separator


table_rows = _table  # for decisions.subjects, which must see two rows with one ticket id


def _table_lines(lines: list[str], heading: str) -> list[int]:
    """Line indexes of every row, header included, of the first table under `## <heading>`."""
    found, rows, seen_table = False, [], False
    for index, line in enumerate(lines):
        if line.startswith("## "):
            if found:
                break
            found = line[3:].strip().lower() == heading.lower()
            continue
        if not found:
            continue
        if line.lstrip().startswith("|"):
            seen_table = True
            rows.append(index)
        elif seen_table:
            break
    return rows


def loose_ids(line: str) -> list[str]:
    """Every token on a line that reads as a changed-assumption id, as written.

    `<something>:R<digits>` in any letter case, wherever it is on the line and whatever backticks, asterisks or
    punctuation surround it; and a bare `R<digits>` that is the whole first cell of a line with a `|`, after any
    quote or list marker.
    """
    found = [match[0] for match in CHANGED_ID.finditer(line)]
    first = next(filter(None, (cell.strip(DECORATION) for cell in cells(line))), "")
    if "|" in line and BARE_ID.fullmatch(first):
        found.append(first)
    return list(dict.fromkeys(found))


def canonical_id(found: str, spec: str) -> str:
    """One spelling for a loose id: `<spec>:R<n>` for this spec's in any case and for a bare `R<n>`."""
    match = CHANGED_ID.fullmatch(found)
    if not match:
        return f"{spec}:R{found[1:]}"
    return f"{spec if match[1].lower() == spec.lower() else match[1]}:R{match[2]}"


def recorded_ids(text: str, spec: str) -> dict[str, str]:
    """Canonical id -> line of everything one version of assumptions.md records as a changed assumption.

    A row the reader accepts counts under the ids in its first cell alone, so an id another row mentions never
    stands in for a row that is gone. Every other line counts under each loose id on it, readable or not.
    """
    rows = read_changed(text)[1]
    loose: dict[str, str] = {}
    read: dict[str, str] = {}
    for i, line in enumerate(text.splitlines()):
        in_first_cell = loose_ids(rows[i][0] + " |") if i in rows else []
        for found in in_first_cell or loose_ids(line):
            (read if in_first_cell else loose).setdefault(canonical_id(found, spec), line)
    return loose | read


def _changed_runs(lines: list[str]) -> list[list[int]]:
    """Line indexes of each run of consecutive unfenced `|` lines inside a `Changed during the run` section."""
    runs: list[list[int]] = []
    inside, level, run = fenced(lines), 0, False
    for i, line in enumerate(lines):
        heading = None if inside[i] else ANY_HEADING.match(line)
        if heading:
            changed = CHANGED_HEADING.match(line)
            if changed and not 0 < level < len(changed[1]):
                level = len(changed[1])
            elif not changed and len(heading[1]) <= level:
                level = 0
        row = bool(level) and not inside[i] and line.lstrip().startswith("|")
        if row and run:
            runs[-1].append(i)
        elif row:
            runs.append([i])
        run = row
    return runs


def _run_refusal(found: list[list[str]]) -> str | None:
    """Why the gate cannot read a run of `|` lines as a table, or None when its header and separator fit."""
    if len(found) < 2 or len(found[1]) != len(found[0]) or not all(SEPARATOR_CELL.fullmatch(c) for c in found[1]):
        return "a changed-assumption row the gate cannot read (no separator row)"
    if found[0][0].lower() != "id":
        return "a changed-assumption row the gate cannot read (the table has no header row whose first cell is ID)"
    return None


def _read_runs(
    lines: list[str], runs: list[list[int]]
) -> tuple[list[list[int]], dict[int, list[str]], list[tuple[int, str]]]:
    """(tables, rows, refusals by line index) of the runs `_changed_runs` found."""
    tables: list[list[int]] = []
    rows: dict[int, list[str]] = {}
    refusals: list[tuple[int, str]] = []
    for table in runs:
        found = [cells(lines[i]) for i in table]
        why = _run_refusal(found)
        if why:
            refusals += [(i, why) for i in table]
            continue
        tables.append(table)
        width = len(found[0])
        for i, row_cells in zip(table[2:], found[2:], strict=True):
            if len(row_cells) == width:
                rows[i] = row_cells
            else:
                why = f"a changed-assumption row the gate cannot read ({len(row_cells)} cells, the header has {width})"
                refusals.append((i, why))
    return tables, rows, refusals


def read_changed(text: str) -> tuple[list[list[int]], dict[int, list[str]], list[str]]:
    """(tables, rows, refusals) of every `Changed during the run` section in one version of assumptions.md.

    The gate's own reader. A section opens at a level 2 or 3 heading that starts with those words and closes at
    the next heading of its level or higher; fenced lines are skipped. Each run of consecutive `|` lines in a
    section is one table: a header, a separator and rows with the header's cell count. `tables` holds the line
    indexes of each such table, `rows` the cells of each row by line index. A `|` line that fits no such table is
    refused, and so is a `<spec>:R<n>` id on any line outside those tables, fenced lines included.
    """
    lines = text.splitlines()
    runs = _changed_runs(lines)
    tables, rows, refusals = _read_runs(lines, runs)
    # Refused or read above: a line of a run the reader refused, and a row of a table it read.
    placed = {i for table in runs for i in table} - {i for table in tables for i in table[:2]}
    for i, line in enumerate(lines):
        if i not in placed:
            refusals += [
                (i, f"{found_id} is outside a changed-assumption table the gate can read")
                for found_id in loose_ids(line)
            ]
    return tables, rows, [f"assumptions.md:{i + 1}: {why}" for i, why in sorted(refusals)]


def changed_rows(text: str) -> dict[str, str]:
    """ID -> line of each changed-assumption row the gate's reader accepts in one version of the file."""
    lines = text.splitlines()
    return {row[0]: lines[i] for i, row in read_changed(text)[1].items()}


def planning_rows(text: str) -> dict[str, list[str]]:
    """ID -> cells of each row of the planning table: the first table outside code fences whose header has `ID` and
    `Verdict` columns (the changed-assumption table has no `Verdict`)."""
    lines = text.splitlines()
    table: list[list[str]] = []
    for line, fence in zip(lines, fenced(lines), strict=True):
        if not fence and line.lstrip().startswith("|"):
            table.append(cells(line))
            continue
        if table and "ID" in table[0] and "Verdict" in table[0]:
            break
        table = []
    if not table or "ID" not in table[0] or "Verdict" not in table[0]:
        return {}
    return {row[0]: row for row in table[2:] if row}


def keep_added_rows(start: str, work: str) -> str:
    """The start text plus the changed-assumption rows `work` added; every other edit in `work` is dropped."""
    had = changed_rows(start)
    added = [line for row_id, line in changed_rows(work).items() if row_id not in had]
    if not added:
        return start
    lines = start.splitlines()
    tables = read_changed(start)[0]
    if tables:
        at = tables[-1][-1] + 1
        lines[at:at] = added
    else:  # no table at the start: the heading and the header come from the working copy
        theirs = work.splitlines()
        table = read_changed(work)[0][0]
        heading = next(theirs[i] for i in range(table[0], -1, -1) if CHANGED_HEADING.match(theirs[i]))
        lines += ["", heading, "", theirs[table[0]], theirs[table[1]], *added]
    return "\n".join(lines) + ("\n" if start.endswith("\n") or not tables else "")


def status_rows(path: Path) -> dict[str, list[str]]:
    return status_rows_text(path.read_text(encoding="utf-8"))


def status_rows_text(text: str) -> dict[str, list[str]]:
    lines = text.splitlines()
    return {cells(lines[i])[0]: cells(lines[i]) for i in _table(lines, "Completion Status")}


def short(text: str, width: int = 60) -> str:
    return text if len(text) <= width else text[: width - 3].rstrip() + "..."


def status_problems(text: str) -> list[str]:
    """A refusal for each line under `## Completion Status` that the table reader does not read as a whole row.

    A row broken over two lines ends the table for `_table_lines`, and every ticket after it disappears. So: each
    row with no closing `|`, the line right under the table when it is not blank, and the first `|` line further
    down the section.
    """
    lines = text.splitlines()
    table = _table_lines(lines, "Completion Status")
    if not table:
        return []
    bad = [i for i in table[2:] if not re.search(r"(?<!\\)\|\s*$", lines[i])]
    after = table[-1] + 1
    end = next((i for i in range(after, len(lines)) if lines[i].startswith("## ")), len(lines))
    if after < end and lines[after].strip():
        bad.append(after)
    else:
        bad += [i for i in range(after, end) if lines[i].lstrip().startswith("|")][:1]
    return [
        f"implementation-plan.md:{i + 1}: a Completion Status row the gate cannot read ({short(lines[i].strip())})"
        for i in bad
    ]


def order_rows(path: Path, text: str | None = None) -> list[dict[str, str]]:
    """The Execution Order rows in row position, keyed by the header cells. `Ticket` is cell 1; the `#` cell is never read.
    `text`, when given, is read instead of the file (the plan as committed on a ref)."""
    lines = (path.read_text(encoding="utf-8") if text is None else text).splitlines()
    table = _table_lines(lines, "Execution Order")
    header = cells(lines[table[0]]) if table else []
    rows = []
    for index in table[2:]:
        row = cells(lines[index])
        if len(row) < 2:
            raise GuardError(f"{path}: Execution Order row has no Ticket cell: {lines[index]}")
        rows.append({"Ticket": row[1], **dict(zip(header[2:], row[2:], strict=False))})
    return rows


def execution_order(path: Path, text: str | None = None) -> list[str]:
    rows = status_rows(path) if text is None else status_rows_text(text)
    return [row["Ticket"] for row in order_rows(path, text)] or list(rows)


def set_status(path: Path, ticket: str, status: str, notes: str, date: str = "-") -> None:
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    for index in _table(lines, "Completion Status"):
        row = cells(lines[index])
        if row[0] == ticket:
            # one line: a line break in the notes would end the table and hide every later row
            row[1:4] = [status, date, " ".join(notes.replace("|", "\\|").split())]
            lines[index] = "| " + " | ".join(row) + " |"
            path.write_text(
                "\n".join(lines) + ("\n" if text.endswith("\n") else ""),
                encoding="utf-8",
            )
            return
    raise GuardError(f"ticket {ticket} has no row in the Completion Status table of {path}")


def question_rows(lines: list[str]) -> list[list[str]]:
    return [cells(lines[i]) for i in _table(lines, "Open questions")]


def questions_table(path: Path, lines: list[str] | None = None) -> list[int]:
    """Row indexes of the Open questions table, header included; refuses a plan without one."""
    table = _table_lines(lines or path.read_text(encoding="utf-8").splitlines(), "Open questions")
    if len(table) < 2:
        raise GuardError(f"{path} has no Open questions table; add one from the plan template")
    return table


def add_question(path: Path, ticket: str, question: str, asked_by: str) -> None:
    """Append a row to the plan's Open questions table, numbered one past its largest number."""
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    table = questions_table(path, lines)
    numbers = [int(row[0]) for row in question_rows(lines) if row and row[0].isdigit()]
    row = [str(max(numbers, default=0) + 1), ticket, question.replace("|", "\\|"), asked_by]
    lines.insert(table[-1] + 1, "| " + " | ".join(row) + " |")
    path.write_text("\n".join(lines) + ("\n" if text.endswith("\n") else ""), encoding="utf-8")


def plan_path(cwd: Path, spec: str, sha: str | None = None) -> Path:
    return settings.spec_dir(cwd, spec, sha) / "implementation-plan.md"


def sections(plan_file: Path, text: str | None = None) -> dict[str, dict[str, str]]:
    """Each `### <id>: <title>` section under `## Tickets`, as its `**Label:** value` lines. Fenced lines are skipped.
    `text`, when given, is read instead of the file (the plan as committed)."""
    found: dict[str, dict[str, str]] = {}
    current: dict[str, str] | None = None
    in_tickets = False
    lines = (plan_file.read_text(encoding="utf-8") if text is None else text).splitlines()
    for line, fence in zip(lines, fenced(lines), strict=True):
        if fence:
            continue
        if line.startswith("## "):
            in_tickets, current = line[3:].strip() == "Tickets", None
        elif not in_tickets:
            continue
        elif heading := HEADING.match(line):
            current = found.setdefault(heading[1], {})
        elif current is None:
            continue
        elif label := LABEL.match(line):
            current.setdefault(label[1], label[2].strip())
        elif line.startswith("- [") and CRITERIA in current:
            current[CRITERIA] = "\n".join(filter(None, [current[CRITERIA], line]))
    return found


def _settled(state: str) -> bool:
    """A ticket no batch will run again: finished or Blocked."""
    return state.startswith(SETTLED)


def _type(section: dict[str, str]) -> str:
    return section.get("Type", "").strip(" `").lower()


def _pending(cwd: Path, spec: str) -> list[tuple[str, dict[str, str] | None]]:
    """Each ticket of the spec's plan the batch runner would still run, with its section, or None when it has none."""
    path = plan_path(cwd, spec)
    if not path.is_file():
        raise GuardError(f"{path} does not exist")
    found = sections(path)
    return [(ticket, found.get(ticket)) for ticket, row in status_rows(path).items() if not _settled(row[1])]


def _skills(section: dict[str, str]) -> list[str]:
    names = [name.strip(" `") for name in section.get("Skill", "").split(",")]
    return [name for name in names if name and name.lower() != "none"]


def _red_files(ticket: str, section: dict[str, str], is_test: Callable[[str], bool]) -> list[str]:
    """A RED file the guard would not freeze, or `none` on a ticket that has to write a test (`test` or `test-gap`).
    No path has to exist yet."""
    paths = [path.strip(" `") for path in section.get("RED files", "").split(",")]
    paths = [path for path in paths if path]
    if [path.lower() for path in paths] == ["none"]:
        kind = _type(section)
        return [f"{ticket}: a {kind} ticket needs RED files"] if kind in ("test", "test-gap") else []
    return [
        f"{ticket}: RED file {path} is not a test file under the guard's test patterns"
        for path in paths
        if not is_test(path)
    ]


def _deps(text: str) -> list[str]:
    return [part.strip() for part in text.split(",") if part.strip().lower() not in ("", "none", "-")]


def _cycle(start: str, deps: dict[str, list[str]]) -> list[str] | None:
    """The tickets on a dependency path from `start` back to itself, `start` first, or None."""
    stack, seen = [[start]], set()
    while stack:
        trail = stack.pop()
        for dep in deps.get(trail[-1], []):
            if dep == start:
                return trail
            if dep not in seen:
                seen.add(dep)
                stack.append([*trail, dep])
    return None


def _late_or_unknown(
    deps: dict[str, list[str]], known: set[str], position: dict[str, int], status: dict[str, list[str]], last: int
) -> list[str]:
    """A dependency that is not a ticket in the plan, or runs later in the Execution Order and is not Done."""
    problems = []
    for ticket, wanted in deps.items():
        for dep in wanted:
            if dep not in known:
                problems.append(f"{ticket}: depends on {dep}, which is not a ticket in this plan")
            elif position.get(dep, -1) > position.get(ticket, last) and status.get(dep, ["", ""])[1] != DONE:
                problems.append(f"{ticket}: depends on {dep}, which runs later in the Execution Order")
    return problems


def _cycles(deps: dict[str, list[str]], position: dict[str, int], last: int) -> list[str]:
    """Each dependency cycle once, named from its first ticket in the Execution Order."""
    problems = []
    reported: set[frozenset[str]] = set()
    for ticket in sorted(deps, key=lambda t: position.get(t, last)):
        cycle = _cycle(ticket, deps)
        if cycle and frozenset(cycle) not in reported:
            reported.add(frozenset(cycle))
            problems.append(f"{ticket}: dependency cycle with {', '.join(cycle[1:] or cycle)}")
    return problems


def _table_differences(rows: list[dict[str, str]], deps: dict[str, list[str]]) -> list[str]:
    """An Execution Order Dependencies cell that names other tickets than the section's `Depends on:` line."""
    problems = []
    for row in rows:
        ticket = row["Ticket"]
        if ticket in deps and "Dependencies" in row and set(_deps(row["Dependencies"])) != set(deps[ticket]):
            said, wanted = _deps(row["Dependencies"]), deps[ticket]
            problems.append(
                f"{ticket}: Execution Order says {', '.join(said) or 'none'}, its section says {', '.join(wanted) or 'none'}"
            )
    return problems


def dependency_problems(path: Path, sections: dict[str, dict[str, str]]) -> list[str]:
    """Where the Execution Order breaks the `Depends on:` lines: a late or unknown dependency, a cycle, a table cell that differs."""
    status, rows = status_rows(path), order_rows(path)
    position = {row["Ticket"]: index for index, row in enumerate(rows)}
    deps = {ticket: _deps(section["Depends on"]) for ticket, section in sections.items() if "Depends on" in section}
    known = set(position) | set(status) | set(sections)
    return (
        _late_or_unknown(deps, known, position, status, len(rows))
        + _cycles(deps, position, len(rows))
        + _table_differences(rows, deps)
    )


def table_problems(path: Path) -> list[str]:
    """A status word the workflow does not write, and a ticket only one of the two tables has.

    The row checks apply only when the Execution Order table has rows: with none, the batch runner takes its
    order from the Completion Status rows and skips nothing.
    """
    status = status_rows(path)
    ordered = [row["Ticket"] for row in order_rows(path)]
    problems = [
        f"{ticket}: status {row[1]} is not one of {', '.join(STATUSES)}"
        for ticket, row in status.items()
        if row[1] not in STATUSES
    ]
    if ordered:
        problems += [
            f"{ticket}: has no Execution Order row" + ("" if _settled(row[1]) else ", so no batch would run it")
            for ticket, row in status.items()
            if ticket not in ordered
        ]
        problems += [
            f"{ticket}: has an Execution Order row and no Completion Status row"
            for ticket in ordered
            if ticket not in status
        ]
    return problems


def goal_prompt_problems(plan_file: Path) -> list[str]:
    """Where the goal prompt beside the plan names a ticket or a `(needs <id> Done)` mark the plan cannot meet. True before a run only."""
    prompt = plan_file.with_name("goal-prompt.md")
    if not prompt.is_file():
        return []
    text = prompt.read_text(encoding="utf-8")
    status = {ticket: row[1] for ticket, row in status_rows(plan_file).items()}
    listed = LISTED.search(text.split("\n", 1)[0])
    if not listed:
        problems = ["goal-prompt: cannot read the ticket list on its first line"]
    else:
        tickets = listed[1].split(", ")
        problems = [
            f"goal-prompt: lists {ticket}, which the plan has as {status.get(ticket, 'absent')}"
            for ticket in tickets
            if status.get(ticket, DONE).startswith((DONE, BLOCKED))
        ]
        problems += [
            f"goal-prompt: omits {ticket}, which the plan has as {state}"
            for ticket, state in status.items()
            if not _settled(state) and ticket not in tickets
        ]
    return problems + [
        f"goal-prompt: a check needs {ticket} Done, and {ticket} is not a ticket in this plan"
        for ticket in dict.fromkeys(NEEDS.findall(text))
        if ticket not in status
    ]


def readiness_problems(plan_file: Path) -> list[str]:
    """A Readiness word the overview beside the plan must not carry, and a Ready ticket the plan has no row for."""
    overview = plan_file.with_name("overview.md")
    if not overview.is_file():
        return []
    lines = overview.read_text(encoding="utf-8").splitlines()
    rows = [cells(lines[i]) for i in _table(lines, "Readiness")]
    status = status_rows(plan_file)
    problems = [
        f"{row[0]}: Readiness '{row[1]}' is not one of {', '.join(READINESS)}"
        for row in rows
        if row[1] not in READINESS
    ]
    return problems + [
        f"{row[0]}: Ready in the overview, and the plan has no Completion Status row for it"
        for row in rows
        if row[1] == "Ready" and row[0] not in status
    ]


def check(cwd: Path, spec: str, skills_dir: Path | None = None) -> list[str]:
    """What would stop a run of the spec's plan before it starts, one line per problem. Unsettled tickets only."""
    folder = skills_dir or Path(__file__).resolve().parents[3] / "skills"  # the archive sits in <plugin>/runtime
    is_test = files.test_matcher(files.gate_patterns(cwd))
    pending = _pending(cwd, spec)
    problems = table_problems(plan_path(cwd, spec))
    for ticket, section in pending:
        if section is None:
            problems.append(f"{ticket}: no section under ## Tickets")
            continue
        problems += [f"{ticket}: missing the {label}: line" for label in REQUIRED if not section.get(label)]
        if _type(section) and _type(section) not in TYPES:
            problems.append(f"{ticket}: Type {section['Type'].strip(' `')} is not one of {', '.join(TYPES)}")
        if not section.get(CRITERIA):
            problems.append(f"{ticket}: missing acceptance criteria")
        problems += _red_files(ticket, section, is_test)
        for name in _skills(section):
            if not name.startswith(OWN_SKILLS):
                continue
            if not folder.is_dir():
                # a problem line, not a refusal, so the checks that need no skills folder still report
                no_folder = f"no skills folder at {folder}; pass --skills-dir"
                problems += [] if no_folder in problems else [no_folder]
            elif not (folder / name.removeprefix(OWN_SKILLS)).is_dir():
                problems.append(f"{ticket}: Skill names {name}, which is not a folder of {folder}")
    path = plan_path(cwd, spec)
    return problems + readiness_problems(path) + dependency_problems(path, sections(path)) + goal_prompt_problems(path)


def warnings(cwd: Path, spec: str) -> list[str]:
    """Skill names of unsettled tickets that the guard cannot look up, because another plugin owns them, and greps
    that can never pass (`grep_warnings`)."""
    pending = _pending(cwd, spec)
    return [
        f"{ticket}: Skill names {name}, which is not a fullstack-dev-skills skill and was not checked"
        for ticket, section in pending
        for name in _skills(section or {})
        if not name.startswith(OWN_SKILLS)
    ] + grep_warnings(cwd, plan_path(cwd, spec), {ticket for ticket, _ in pending})


def _commands(lines: list[str], where: str | None, pending: set[str]) -> list[tuple[str, str, str]]:
    """(where, command, line) for each inline code span and fenced line: of a pending ticket's section, of the
    Verification row, or of every line when `where` is given (the goal prompt)."""
    found: list[tuple[str, str, str]] = []
    current, in_tickets = where, False
    for line, fence in zip(lines, fenced(lines), strict=True):
        if where is None and not fence:
            if line.startswith("## "):
                in_tickets, current = line[3:].strip() == "Tickets", None
                continue
            if in_tickets and (heading := HEADING.match(line)):
                current = heading[1] if heading[1] in pending else None
                continue
            if VERIFICATION_ROW.match(line):
                found += [("Verification", span, line) for span in CODE_SPAN.findall(line)]
                continue
        if current:
            spans = ([] if FENCE.match(line) else [line.strip()]) if fence else CODE_SPAN.findall(line)
            found += [(current, span, line) for span in spans]
    return found


def _grep_calls(command: str) -> list[tuple[bool, bool, list[str]]]:
    """Each `grep` or `git grep` in a shell command: whether `!` negates it, whether it is `git grep`, its arguments."""
    lexer = shlex.shlex(command, posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    try:
        tokens = list(lexer)
    except ValueError:  # an unclosed quote: not a command this check can read
        return []
    found, segment = [], []
    for token in [*tokens, ";"]:
        if not set(token) <= set("();<>|&"):
            segment.append(token)
            continue
        negated = segment[:1] == ["!"]
        words = segment[negated:]
        if words[:2] == ["git", "grep"]:
            found.append((negated, True, words[2:]))
        elif words[:1] == ["grep"]:
            found.append((negated, False, words[1:]))
        segment = []
    return found


def _grep_args(args: list[str]) -> tuple[list[str], list[str], str, bool, bool]:
    """A grep's patterns, paths, dialect (`F` fixed, `E` extended or Perl, `G` basic), and whether it is case-blind
    and recursive."""
    patterns: list[str] = []
    paths: list[str] = []
    dialect = "G"
    icase = recursive = only_paths = False
    rest = iter(args)
    for arg in rest:
        if only_paths or not arg.startswith("-") or arg == "-":
            paths.append(arg)
        elif arg == "--":
            only_paths = True
        elif arg in ("-e", "--regexp") or arg.startswith("--regexp="):
            patterns.append(arg.partition("=")[2] if "=" in arg else next(rest, ""))
        elif arg in GREP_VALUE_OPTIONS:
            next(rest, None)
        elif arg.startswith("--"):
            dialect = {"--fixed-strings": "F", "--extended-regexp": "E", "--perl-regexp": "E"}.get(arg, dialect)
            icase |= arg == "--ignore-case"
            recursive |= arg in ("--recursive", "--dereference-recursive")
        else:
            for index, flag in enumerate(arg[1:], 1):
                if flag in "efmABC":  # takes a value, attached or next
                    value = arg[index + 1 :] or next(rest, "")
                    patterns += [value] if flag == "e" else []
                    break
                dialect = {"F": "F", "E": "E", "P": "E"}.get(flag, dialect)
                icase |= flag == "i"
                recursive |= flag in "rR"
    if not patterns and paths:
        patterns.append(paths.pop(0))
    return patterns, paths, dialect, icase, recursive


def _regex(pattern: str, dialect: str, icase: bool) -> re.Pattern[str]:
    """A grep pattern as a Python regex. A basic one swaps the meaning of escaped and bare `( ) { } | + ?`."""
    if dialect == "G":
        out, rest = [], iter(pattern)
        for char in rest:
            if char == "\\":
                after = next(rest, "")
                out.append(after if after in "(){}|+?" else char + after)
            else:
                out.append("\\" + char if char in "(){}|+?" else char)
        pattern = "".join(out)
    flags = re.IGNORECASE if icase else 0
    try:
        return re.compile(re.escape(pattern) if dialect == "F" else pattern, flags)
    except re.error:
        return re.compile(re.escape(pattern), flags)


def _covers(path: str, target: str) -> bool:
    path = path.strip().removeprefix("./").rstrip("/")
    return path in ("", ".", "*") or target == path or target.startswith(path + "/") or fnmatch(target, path)


def _reaches(paths: list[str], whole_repo: bool, target: str) -> bool:
    """Whether a grep over `paths`, run from the repo top, reads the folder `target`."""
    excludes = [m[1] for p in paths if (m := EXCLUDE_PATHSPEC.match(p))]
    includes = [p for p in paths if not EXCLUDE_PATHSPEC.match(p)]
    if any(_covers(path, target) for path in excludes):
        return False
    return any(_covers(path, target) for path in includes) if includes else whole_repo


def grep_warnings(cwd: Path, plan_file: Path, pending: set[str]) -> list[str]:
    """A grep that must find nothing, in a pending ticket, the Verification row or the goal prompt, whose pattern a
    file in the spec's own folder matches: the spec's docs quote it, so the check can never pass (#562).

    shortcut: Python's re stands in for grep's regex dialects (`_regex`), and "must find nothing" is a `!` or a word such as
    "nothing" on the line; good enough for a flag-only warning, upgrade if it is ever made to fail a plan.
    """
    folder = plan_file.parent
    target = folder.relative_to(top(cwd)).as_posix()
    prompt = folder / "goal-prompt.md"
    checks = _commands(plan_file.read_text(encoding="utf-8").splitlines(), None, pending)
    if prompt.is_file():
        checks += _commands(prompt.read_text(encoding="utf-8").splitlines(), "goal-prompt", pending)
    texts = {
        path.relative_to(top(cwd)).as_posix(): path.read_text(encoding="utf-8", errors="replace")
        for path in sorted(folder.rglob("*"))
        if path.is_file()
    }
    root = settings.get(cwd, "specsRoot")
    found: list[str] = []
    for where, command, line in checks:
        for negated, git_grep, args in _grep_calls(command):
            if not (negated or MUST_BE_EMPTY.search(line)):
                continue
            patterns, paths, dialect, icase, recursive = _grep_args(args)
            if not patterns or not _reaches(paths, git_grep or recursive, target):
                continue
            regexes = [_regex(pattern, dialect, icase) for pattern in patterns]
            quoting = next((rel for rel, text in texts.items() if any(r.search(text) for r in regexes)), None)
            warning = (
                f"{where}: `{command}` must find nothing, and {quoting} in the spec's own folder matches it, so the "
                f"check can never pass; scope it to the code paths (`-- src/`) or exclude the specs root (`':!{root}'`)"
            )
            if quoting and warning not in found:
                found.append(warning)
    return found


def find_spec(cwd: Path, ticket: str) -> str:
    """The one spec under todo/ whose plan lists `ticket`."""
    todo = top(cwd) / settings.get(cwd, "specsRoot") / "todo"
    hits = [p.parent.name for p in sorted(todo.glob("*/implementation-plan.md")) if ticket in status_rows(p)]
    if len(hits) != 1:
        where = ", ".join(hits) if hits else "no plan under " + str(todo)
        raise GuardError(f"cannot tell which spec ticket {ticket} belongs to ({where}); pass --spec")
    return hits[0]


def _refuse_assumptions_edits(cwd: Path, changed: Path, rel: str) -> None:
    """Refuse a deleted assumptions.md, one that lacks a changed-assumption row HEAD has, or one whose planning table
    differs from HEAD's."""
    if not changed.is_file():
        raise GuardError(f"{rel} is deleted; nothing was committed")
    work, head = changed.read_text(encoding="utf-8"), git(cwd, "show", f"HEAD:{rel}", check=False)
    kept = changed_rows(work)
    lost = [i for i in changed_rows(head) if i not in kept]
    if lost:
        raise GuardError(f"{rel} lacks changed-assumption row {', '.join(lost)} that HEAD has; nothing was committed")
    # The planning table is the check's record: edited, deleted or added rows are the owner's to rule on.
    was, now = planning_rows(head), planning_rows(work)
    moved = [i for i in was if was[i] != now.get(i)] + [i for i in now if i not in was]
    if moved:
        raise GuardError(f"{rel} changes planning row {', '.join(moved)} that HEAD has; nothing was committed")


def commit(cwd: Path, spec: str) -> bool:
    """Commit Blocked rows that guard block left uncommitted, with the spec's assumptions.md. Nothing else may be dirty."""
    path = plan_path(cwd, spec)
    rels = [p.relative_to(top(cwd)).as_posix() for p in (path, path.with_name("assumptions.md"))]
    lines = git_paths(cwd, "status", "--porcelain", "--no-renames", "--untracked-files=all")
    others = [line for line in lines if line[3:] not in rels]
    if others:
        raise GuardError("only the plan and assumptions.md may be uncommitted; also changed:\n" + "\n".join(others))
    if not lines:
        return False
    dirty = [line[3:] for line in lines]
    if rels[1] in dirty:  # a changed-assumption row is the owner's to rule on: it never leaves through this commit
        _refuse_assumptions_edits(cwd, path.with_name("assumptions.md"), rels[1])
    git(cwd, "add", "--", *dirty)
    git(cwd, "commit", "-q", "-m", f"docs({spec}): record Blocked rows in the plan", "--", *dirty)
    return True
