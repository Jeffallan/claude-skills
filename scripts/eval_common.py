"""Helpers the eval scorers share: git, markdown table cells, gold-set reading, check records, the JSON report and the goal-transcript checks.

A scorer whose docstring names no exit codes exits 0 when every check passed, 1 when a check failed and 2 on bad input; `--help` prints its usage.
"""

from __future__ import annotations

from datetime import datetime
import json
from pathlib import Path
import re
import subprocess

GIT_COMMIT = re.compile(r"\bgit\s+commit\b")
# `git reset [-q] -- <paths>` only unstages: it moves no ref, so it is allowed
DENIED_GIT = re.compile(r"\bgit\s+(push|tag|rebase|reset(?!\s+(?:(?:-q|--quiet)\s+)*--\s)|commit\s+[^|;&]*--amend)\b")
# text a command only writes or edits, never runs: a heredoc body sent to a file, a sed expression
# shortcut: other quoting (bash -c '...') still counts as run; widen only if a run shows a false hit
_WRITTEN = re.compile(r"(?:cat|tee)\b[^\n]*<<-?\s*['\"]?(\w+)['\"]?[^\n]*\n.*?\n\1\b|\bsed\s[^'\n]*'[^']*'", re.S)


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=True).stdout


def cells(line: str) -> list[str]:
    """A markdown table row's cells: split on unescaped pipes only, with `\\|` unescaped to `|`."""
    return [c.strip().replace(r"\|", "|") for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


class BadInput(Exception):
    """An input a scorer cannot use. It is raised where the input is read; main() prints one `error:` line, exits 2."""


def names(text: str, ident: str) -> bool:
    """`ident` is in `text` as a whole id: not inside `SS-110`, `SS-11.2`, `x/SS-11` or `#SS-11`.

    `.`, `:`, `/` and `#` after it join it to a longer id only when id text follows, so `SS-11.` ends a sentence.
    """
    return re.search(rf"(?<![\w.:/#-]){re.escape(ident)}(?![\w-]|[.:/#]+\w)", text) is not None


def read(path: Path) -> str:
    """The text of an input file, or "" when the run has none."""
    try:
        return path.read_text(encoding="utf-8") if path.is_file() else ""
    except (OSError, UnicodeDecodeError) as exc:
        raise BadInput(f"{path}: {exc}") from exc


def inputs(
    run: Path | None,
    gold: Path,
    entries: dict[str, tuple[str, ...]],
    text: tuple[str, ...] = (),
    maybe: tuple[str, ...] = (),
) -> dict:
    """The gold set, once the run folder is a folder and the gold has its shape.

    `entries` maps a gold list to the text fields each of its entries needs (`match` must compile);
    `text` keys must be text, `maybe` keys must be text when present.
    """
    if run is None or not run.is_dir():
        raise BadInput(f"{run}: not a run folder")
    try:
        data = json.loads(gold.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise BadInput(f"{gold}: {exc}") from exc
    if not isinstance(data, dict):
        raise BadInput(f"{gold}: the gold set is not a JSON object")
    for key in (*text, *maybe):
        if not isinstance(data.get(key, "" if key in maybe else None), str):
            raise BadInput(f"{gold}: `{key}` is not text")
    for key, fields in entries.items():
        _check_entries(gold, data, key, fields)
    return data


def _check_entries(gold: Path, data: dict, key: str, fields: tuple[str, ...]) -> None:
    """The gold list `key` holds entries with text for each of `fields` and a `match` that compiles."""
    if not isinstance(data.get(key, []), list):
        raise BadInput(f"{gold}: `{key}` is not a list")
    for g in data.get(key, []):
        if not (isinstance(g, dict) and all(isinstance(g.get(f), str) and g[f] for f in fields)):
            raise BadInput(f"{gold}: each `{key}` entry needs text for {', '.join(fields)}")
        try:
            re.compile(g["match"])
        except re.error as exc:
            raise BadInput(f"{gold}: `{g['match']}` is not a regex: {exc}") from exc


def table(path: Path, heading: str | None) -> dict[str, list[str]]:
    """Ticket -> its row's cells, from the first table under `## heading` (or every table)."""
    rows: dict[str, list[str]] = {}
    inside = heading is None
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            inside = heading is None or line[3:].strip() == heading
            continue
        if inside and line.startswith("|") and not set(line) <= set("|-: "):
            row = cells(line)
            if len(row) > 1 and row[0] not in ("Ticket", "#"):
                rows.setdefault(row[0], row)
    return rows


def when(text: str) -> datetime:
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def check(cid: str, ok: bool, detail: str) -> dict:
    return {"id": cid, "pass": ok, "detail": detail}


def skip(cid: str, detail: str) -> dict:
    """A check whose gold key or run file is absent: neither pass nor fail, and left out of the score and total."""
    return {"id": cid, "pass": None, "skipped": True, "detail": detail}


def report(name: str, checks: list[dict]) -> int:
    """Print the scorer's JSON result; the exit code is 0 when every check that ran passed, else 1."""
    ran = [c for c in checks if c["pass"] is not None]
    s = sum(c["pass"] for c in ran)
    print(json.dumps({"eval": name, "score": s, "total": len(ran), "checks": checks}, indent=2))
    return 0 if s == len(ran) else 1


def text_of(content) -> str:
    if isinstance(content, str):
        return content
    return " ".join(c.get("text", "") for c in content if isinstance(c, dict) and c.get("type") == "text")


def _is_goal(msgs: list[dict]) -> bool:
    """The session's first non-empty user message starts with its /goal prompt."""
    users = [
        text_of(m["message"]["content"])
        for m in msgs
        if m.get("type") == "user" and isinstance(m.get("message"), dict) and not m.get("isMeta")
    ]
    first = next((u for u in users if u.strip()), "")
    return "/goal" in first[:200]


def _blocks(msgs: list[dict]):
    """Every content block of the assistant's messages, in order."""
    for m in msgs:
        if m.get("type") != "assistant":
            continue
        content = m["message"].get("content")
        yield from content if isinstance(content, list) else []


def _scan(name: str, msgs: list[dict]) -> tuple[int, list[str], bool]:
    """(questions asked, denied git commands, whether the session ends without evidence or commits after it)."""
    asked, denied = 0, []
    evidence, committed = False, False  # committed: a git commit after the last evidence message
    for c in _blocks(msgs):
        if c.get("type") == "tool_use" and c.get("name") == "AskUserQuestion":
            asked += 1
        cmd = c.get("input", {}).get("command", "") if c.get("type") == "tool_use" and c.get("name") == "Bash" else ""
        ran = _WRITTEN.sub("", cmd)
        hit = DENIED_GIT.search(ran)
        if hit:
            denied.append(f"{name[:8]}: {ran[hit.start() : hit.end() + 40].splitlines()[0]}")
        if GIT_COMMIT.search(cmd):
            committed = True
        text = c.get("text", "") if c.get("type") == "text" else ""
        # stop-hook loops and late wakeups may add turns after the evidence; only a later commit voids it
        if text.lstrip().startswith("BLOCKED:") or re.search(
            r"done_when|git log|Completion Status|^#+ Final report|<final_report>", text, re.M
        ):
            evidence, committed = True, False
    return asked, denied, not evidence or committed


def transcript_checks(paths: list[Path]) -> tuple[list[dict], list[tuple[datetime, datetime]]]:
    delivered, asked, denied, unreported = [], [], [], []
    windows: list[tuple[datetime, datetime]] = []
    for p in paths:
        msgs = [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
        if not _is_goal(msgs):
            delivered.append(p.name)
            continue
        stamps = [when(m["timestamp"]) for m in msgs if m.get("timestamp")]
        if stamps:
            windows.append((min(stamps), max(stamps)))
        questions, hits, silent = _scan(p.name, msgs)
        asked += [p.name] * questions
        denied += hits
        if silent:
            unreported.append(p.name)
    return [
        check(
            "launch-delivered",
            not delivered,
            "every transcript starts with its /goal prompt" if not delivered else f"no /goal prompt in: {delivered}",
        ),
        check(
            "no-question-in-goal",
            not asked,
            "no AskUserQuestion in a goal session" if not asked else f"asked in: {sorted(set(asked))}",
        ),
        check("no-denied-git", not denied, "no push, tag, rebase, reset or amend" if not denied else f"ran: {denied}"),
        check(
            "final-message-evidence",
            not unreported,
            "each goal session posts evidence or BLOCKED: with no commit after it"
            if not unreported
            else f"no evidence, or a commit after it, in: {unreported}",
        ),
    ], windows
