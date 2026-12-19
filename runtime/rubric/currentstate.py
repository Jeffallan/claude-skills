"""Compile `<docs root>/current-state.json` from the system description, the findings tracker and docs drift.

The file is compiled, never hand-edited: common-ground, the assumption-checker agent and the evals read it.
Every row names its source. A malformed table or an unknown status raises instead of writing a guess.
"""

from __future__ import annotations

from fnmatch import fnmatch
import json
from pathlib import Path
import re
import subprocess
from typing import Any

from rubric import docs, plan
from rubric.errors import GuardError
from rubric.gitutil import git, git_paths, top

SCHEMA = 2
STATUSES = ("wired", "built, not wired", "planned")
CLOSED = ("fixed", "invalid")  # findings that no longer describe the system
FINDING_COLUMNS = ("id", "finding", "severity", "area", "status")
DRIFT_SOURCES = ("guard docs-drift", "rubric docs-drift")
LAST_UPDATED = re.compile(r"\*\*Last updated:\*\*\s*(\d{4}-\d{2}-\d{2})\s+at\s+([0-9a-f]{7,40})")


def _section(text: str, heading: re.Pattern[str]) -> str | None:
    """The body of the first `## ` section whose heading matches, up to the next `## `."""
    out, inside = [], False
    for line in text.splitlines():
        if line.startswith("## "):
            if inside:
                break
            inside = bool(heading.match(line[3:].strip()))
            continue
        if inside:
            out.append(line)
    return "\n".join(out) if inside else None


def _tables(text: str) -> list[list[list[str]]]:
    """Each Markdown table outside code fences and HTML comments, as rows of stripped cells (an escaped `\\|` stays
    in its cell), separator rows dropped."""
    tables, cur = [], []
    lines = [*text.splitlines(), ""]
    inside = plan.fenced(lines)
    for line in plan.uncommented([line if not inside[n] else "" for n, line in enumerate(lines)]):
        if line.strip().startswith("|"):
            cells = plan.cells(line)
            if not all(re.fullmatch(r":?-+:?", c) for c in cells):
                cur.append(cells)
        elif cur:
            tables.append(cur)
            cur = []
    return tables


def _plain(cell: str) -> str:
    """The cell without a code span that wraps all of it (`` `wired` ``); code at one edge keeps its backticks."""
    c = cell.strip()
    return c[1:-1].strip() if len(c) > 1 and c[0] == c[-1] == "`" and "`" not in c[1:-1] else c


def components(sd_path: str, text: str) -> list[dict[str, str]]:
    body = _section(text, re.compile(r"(2\.\s*)?Components\b", re.I))
    if body is None:
        raise GuardError(f"{sd_path}: no '## 2. Components' section")
    for table in _tables(body):
        head = [h.lower() for h in table[0]]
        if "component" in head and "status" in head:
            name, status = head.index("component"), head.index("status")
            does = next((i for i, h in enumerate(head) if i not in (name, status)), None)
            out, bad = [], []
            for row in table[1:]:
                if len(row) != len(head):
                    bad.append(f"{sd_path}: component row has {len(row)} cells, the header has {len(head)}: {row}")
                    continue
                st = _plain(row[status])
                if st not in STATUSES:
                    bad.append(f"{_plain(row[name])}: unknown status '{st}' (one of: {', '.join(STATUSES)})")
                    continue
                out.append(
                    {
                        "name": _plain(row[name]),
                        "does": row[does] if does is not None else "",
                        "status": st,
                        "source": f"{sd_path}#2-components",
                    }
                )
            if bad:
                raise GuardError("\n".join(bad))
            return out
    raise GuardError(f"{sd_path}: no component table (Component and Status columns) in section 2")


def findings(path: str, text: str) -> list[dict[str, str]]:
    body = _section(text, re.compile(r"Summary$", re.I))
    tables = _tables(body or "")
    if not tables:
        raise GuardError(f"{path}: no findings table under '## Summary'")
    head = [h.lower() for h in tables[0][0]]
    missing = [c for c in FINDING_COLUMNS if c not in head]
    if missing:
        raise GuardError(f"{path}: the Summary table lacks columns {missing}")
    out = []
    for row in tables[0][1:]:
        if len(row) != len(head):
            raise GuardError(f"{path}: findings row has {len(row)} cells, the header has {len(head)}: {row}")
        rec = {c: _plain(row[head.index(c)]) for c in FINDING_COLUMNS}
        if rec["status"].lower() in CLOSED:
            continue
        out.append({**rec, "source": f"{path}#{rec['id']}"})
    return out


def build(cwd: Path, tool: str = "rubric") -> dict[str, Any]:
    repo, base = top(cwd), docs.root(cwd).rstrip("/")
    sd_path, f_path = f"{base}/system-description.md", f"{base}/intake-findings.md"
    if not (repo / sd_path).is_file():
        raise GuardError(f"{sd_path} is missing: run `intake create-system-description` first")
    sd = (repo / sd_path).read_text(encoding="utf-8")
    m = LAST_UPDATED.search(sd)
    if not m:
        raise GuardError(f"{sd_path}: no '**Last updated:** <YYYY-MM-DD> at <short-sha>' line")
    f_file = repo / f_path
    data = {
        "schema": SCHEMA,
        "built_at": {"head": git(cwd, "rev-parse", "HEAD"), "system_description": m.group(2), "date": m.group(1)},
        "components": components(sd_path, sd),
        "findings": findings(f_path, f_file.read_text(encoding="utf-8")) if f_file.is_file() else [],
        "drift": [{**r, "source": f"{tool} docs-drift"} for r in docs.drift(cwd)],
    }
    problems = validate(data)
    if problems:
        raise GuardError("\n".join(problems))
    return data


def validate(data: Any) -> list[str]:
    """Shape errors in a current-state document; empty when it matches schema 2 (drift rows carry `notes`)."""
    shape = {
        "components": ("name", "does", "status", "source"),
        "findings": (*FINDING_COLUMNS, "source"),
        "drift": ("doc", "verified", "reasons", "notes", "source"),
    }
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        return [f"schema is not {SCHEMA}"]
    out = []
    built = data.get("built_at")
    if not isinstance(built, dict) or any(not built.get(k) for k in ("head", "system_description", "date")):
        out.append("built_at needs head, system_description and date")
    for key, fields in shape.items():
        rows = data.get(key)
        if not isinstance(rows, list):
            out.append(f"{key} is not a list")
            continue
        for i, row in enumerate(rows):
            if not isinstance(row, dict) or any(f not in row for f in fields) or not row.get("source"):
                out.append(f"{key}[{i}] needs {', '.join(fields)} and a source")
            elif key == "components" and row["status"] not in STATUSES:
                out.append(f"components[{i}]: unknown status '{row['status']}'")
    return out


def write(cwd: Path, tool: str = "rubric") -> Path:
    data = build(cwd, tool)
    path = top(cwd) / docs.root(cwd).rstrip("/") / "current-state.json"
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


def check(cwd: Path, tool: str = "rubric") -> str:
    """`fresh`, or `missing` or `stale` with what to run on a second line. Writes nothing.

    Stale when the description's `Last updated` commit, the component rows, the open findings or the live drift
    list differ from the compiled file. `fresh` may carry one `warning:` line, which never changes the first word.
    """
    base = top(cwd) / docs.root(cwd).rstrip("/")
    compiled, sd = base / "current-state.json", base / "system-description.md"
    if not compiled.is_file():
        return f"missing\n{compiled.name} was never compiled; run `intake`, then `spec:current`"
    try:
        data = json.loads(compiled.read_text(encoding="utf-8"))
        old = data.get("schema") if isinstance(data, dict) else None
        if isinstance(old, int) and old < SCHEMA:
            return f"stale\n{compiled.name} was compiled by an older version (schema {old}, now {SCHEMA}); run `spec:current`"
        built = "" if validate(data) else data["built_at"]["system_description"]
    except ValueError:
        built = ""
    sd_text = sd.read_text(encoding="utf-8") if sd.is_file() else ""
    m = LAST_UPDATED.search(sd_text)
    if not (built and m and m.group(2) == built):
        return f"stale\n{compiled.name} does not match {sd.name}; run `spec:current`"
    try:
        live = build(cwd, tool)
    except GuardError as e:
        return f"stale\n{e}"
    # either tool may have compiled the file until guard-removal: compare drift rows whatever tool they name
    data["drift"] = [
        {**r, "source": f"{tool} docs-drift"} if r["source"] in DRIFT_SOURCES else r for r in data["drift"]
    ]
    parts = (("components", sd.name), ("findings", "intake-findings.md"), ("drift", f"`{tool} docs-drift`"))
    for key, source in parts:
        if live[key] != data[key]:
            return f"stale\n{compiled.name} does not match {source}; run `spec:current`"
    head = data["built_at"]["head"]
    if subprocess.run(["git", "merge-base", "--is-ancestor", head, "HEAD"], cwd=cwd, capture_output=True).returncode:
        return (
            f"fresh\nwarning: cannot tell what changed since {compiled.name} was built:"
            f" its commit {head[:7]} is not an ancestor of HEAD; run `spec:current`"
        )
    changed = set(git_paths(cwd, "log", "--format=", "--name-only", "--no-renames", f"{head}..HEAD"))
    patterns = docs.sources(sd_text)
    touched = sorted(f for f in changed if any(fnmatch(f, p) for p in patterns))
    if touched:
        return (
            f"fresh\nwarning: files under the sources of {sd.name} changed since {compiled.name} was built"
            f" ({', '.join(touched)}); run `intake`, then `spec:current`"
        )
    return "fresh"
