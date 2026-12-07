"""Keep docs current: `related:` frontmatter, `path::symbol` citations, and which docs a diff affects."""

from __future__ import annotations

import ast
from fnmatch import fnmatch
from pathlib import Path
import re
import subprocess
from typing import Any

from ticket_guard import evidence, files, plan, settings
from ticket_guard.errors import GuardError
from ticket_guard.gitutil import git, top

CITE = re.compile(r"`([\w./-]+)::([A-Za-z_][\w.]*)(?:\(\))?`")
HUNK = re.compile(r"^@@[^@]*@@(.*)$")
HUNK_RANGE = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


def frontmatter(text: str) -> dict[str, Any]:
    """The leading `---` block: `key: value` scalars, inline `[a, b]` lists and block `- item` lists."""
    lines = text.splitlines()
    if lines[:1] != ["---"] or "---" not in lines[1:]:
        return {}
    block = lines[1 : lines.index("---", 1)]
    out: dict[str, Any] = {}
    key = None
    for line in block:
        item = line.lstrip()
        if key and item.startswith("- "):
            out[key].append(item[2:].strip().strip("'\""))
            continue
        name, sep, rest = line.partition(":")
        if not sep or line[:1].isspace():
            continue
        key, rest = name.strip(), rest.split(" #")[0].strip()
        if rest.startswith("["):
            out[key] = [p.strip().strip("'\"") for p in rest.strip("[]").split(",") if p.strip()]
        elif rest:
            out[key] = rest.strip("'\"")
        else:
            out[key] = []
    return out


def related(text: str) -> list[str]:
    value = frontmatter(text).get("related", [])
    return value if isinstance(value, list) else [value]


def sources(text: str) -> list[str]:
    value = frontmatter(text).get("sources", [])
    return value if isinstance(value, list) else [value]


def citations(text: str) -> list[tuple[str, str]]:
    return [(m[1], m[2]) for m in CITE.finditer(text)]


def root(cwd: Path) -> str:
    return settings.get(cwd, "docsRoot") or "docs"


def all_docs(cwd: Path) -> dict[str, str]:
    """{path relative to the docs root: text} for every Markdown doc there, the specs root excluded."""
    base, specs = root(cwd).rstrip("/") + "/", settings.get(cwd, "specsRoot").rstrip("/") + "/"
    listed = git(cwd, "ls-files", "--cached", "--others", "--exclude-standard", "--", base).splitlines()
    repo = top(cwd)
    return {
        p[len(base) :]: (repo / p).read_text(encoding="utf-8")
        for p in sorted(listed)
        if p.endswith(".md") and not p.startswith(specs) and (repo / p).is_file()
    }


def _word(symbol: str) -> re.Pattern[str]:
    return re.compile(rf"\b{re.escape(symbol.split('.')[-1])}\b")


def check(cwd: Path) -> list[str]:
    """Missing or one-sided `related:` links and citations that no longer resolve."""
    repo, found = top(cwd), all_docs(cwd)
    problems = []
    for doc, text in found.items():
        for other in related(text):
            if other not in found:
                problems.append(f"{doc}: related doc {other} does not exist")
            elif doc not in related(found[other]):
                problems.append(f"{doc} lists {other} as related, but {other} does not list it back")
        verified = frontmatter(text).get("verified")
        if verified and not _is_commit(cwd, str(verified)):
            problems.append(f"{doc}: verified {verified} is not a commit")
        cited = citations(text)
        ignored = _ignored(cwd, sorted({path for path, _ in cited if (repo / path).is_file()}))
        for path, symbol in cited:
            target = repo / path
            if path in ignored:
                problems.append(
                    f"{doc}: cites {path}::{symbol}, but {path} is vendored or git-ignored; cite the project's own code"
                )
            elif not target.is_file():
                problems.append(f"{doc}: cites {path}::{symbol}, but {path} does not exist")
            elif not _word(symbol).search(target.read_text(encoding="utf-8", errors="replace")):
                problems.append(f"{doc}: cites {path}::{symbol}, but {symbol.split('.')[-1]} is not in {path}")
    return problems


def _ignored(cwd: Path, paths: list[str]) -> set[str]:
    """The paths git ignores: installed dependencies and other vendored code the project doesn't own."""
    if not paths:
        return set()
    out = subprocess.run(
        ["git", "check-ignore", "--no-index", "-z", "--stdin"],
        cwd=top(cwd),
        input="\0".join(paths).encode("utf-8"),
        capture_output=True,
    ).stdout
    return {item.decode("utf-8", errors="replace") for item in out.split(b"\0") if item}


def _is_commit(cwd: Path, rev: str) -> bool:
    return (
        subprocess.run(
            ["git", "rev-parse", "--verify", "-q", f"{rev}^{{commit}}"], cwd=cwd, capture_output=True
        ).returncode
        == 0
    )


def _diff_text(diff: str) -> str:
    """The added, removed and hunk-header text of a `-U0` diff."""
    out = []
    for line in diff.splitlines():
        if line.startswith(("+++", "---")):
            continue
        hunk = HUNK.match(line)
        if hunk:
            out.append(hunk[1])
        elif line[:1] in "+-":
            out.append(line[1:])
    return "\n".join(out)


def _changed_lines(cwd: Path, base: str, path: str) -> str:
    """The added, removed and hunk-header text of `path`'s diff against `base` (all of it when untracked)."""
    tracked = git(cwd, "ls-files", "--", path).strip()
    if not tracked and not git(cwd, "ls-tree", "--name-only", base, "--", path).strip():
        target = top(cwd) / path
        return target.read_text(encoding="utf-8", errors="replace") if target.is_file() else ""
    return _diff_text(git(cwd, "diff", "-U0", "--no-renames", base, "--", path))


def _git_show(cwd: Path, spec: str) -> str:
    """File text at `<rev>:<path>`, or empty string when the path or revision does not exist."""
    res = subprocess.run(["git", "show", spec], cwd=cwd, capture_output=True)
    return res.stdout.decode("utf-8", errors="replace") if res.returncode == 0 else ""


def _diff_hunks(diff: str) -> tuple[set[int], set[int]]:
    """(old_lines, new_lines) 1-based line numbers removed from old or added in new by a `-U0` diff."""
    old_lines: set[int] = set()
    new_lines: set[int] = set()
    for line in diff.splitlines():
        m = HUNK_RANGE.match(line)
        if not m:
            continue
        old_start, old_count = int(m[1]), int(m[2]) if m[2] is not None else 1
        new_start, new_count = int(m[3]), int(m[4]) if m[4] is not None else 1
        if old_count:
            old_lines.update(range(old_start, old_start + old_count))
        if new_count:
            new_lines.update(range(new_start, new_start + new_count))
    return old_lines, new_lines


def _target_names(target: ast.AST) -> list[str]:
    if isinstance(target, ast.Name):
        return [target.id]
    if isinstance(target, (ast.Tuple, ast.List)):
        return [n for elt in target.elts for n in _target_names(elt)]
    return []


def _py_ranges(source: str, symbol: str) -> list[tuple[int, int]] | None:
    """1-based (start, end) line ranges for `symbol`'s definition(s) in Python source, or None on SyntaxError."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return None
    parts = symbol.split(".")
    name, owner = parts[-1], parts[-2] if len(parts) >= 2 else None
    ranges: list[tuple[int, int]] = []

    def walk(body: list[ast.stmt], class_name: str | None, in_func: bool) -> None:
        for node in body:
            if isinstance(node, ast.ClassDef):
                if node.name == name and (owner is None or class_name == owner):
                    start = min([node.lineno, *(d.lineno for d in node.decorator_list)])
                    ranges.append((start, node.end_lineno or node.lineno))
                walk(node.body, node.name, in_func)
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if node.name == name and (owner is None or class_name == owner):
                    start = min([node.lineno, *(d.lineno for d in node.decorator_list)])
                    ranges.append((start, node.end_lineno or node.lineno))
                walk(node.body, None, True)
            elif not in_func and isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
                targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                names = [n for t in targets for n in _target_names(t)]
                if name in names and (owner is None or class_name == owner):
                    ranges.append((node.lineno, node.end_lineno or node.lineno))

    walk(tree.body, None, False)
    return ranges


def _brace_block_end(lines: list[str], start_idx: int) -> int | None:
    """1-based end line of a `{ ... }` block opening on `start_idx` or after its header, or None if none opens."""
    depth, paren, opened, in_block_comment = 0, 0, False, False
    for idx in range(start_idx, len(lines)):
        line, i, n = lines[idx], 0, len(lines[idx])
        quote: str | None = None
        while i < n:
            ch = line[i]
            nxt = line[i + 1] if i + 1 < n else ""
            if in_block_comment:
                if ch == "*" and nxt == "/":
                    in_block_comment = False
                    i += 2
                    continue
                i += 1
                continue
            if quote is not None:
                if ch == "\\" and i + 1 < n:
                    i += 2
                    continue
                if ch == quote:
                    quote = None
                i += 1
                continue
            if ch == "/" and nxt == "/":
                break
            if ch == "/" and nxt == "*":
                in_block_comment = True
                i += 2
                continue
            if ch in ("'", '"', "`"):
                quote = ch
            elif ch == "(" and not opened:
                paren += 1
            elif ch == ")" and not opened and paren > 0:
                paren -= 1
            elif ch == ";" and not opened and paren == 0:
                return None
            elif ch == "{":
                depth += 1
                opened = True
            elif ch == "}" and opened:
                depth -= 1
                if depth == 0:
                    return idx + 1
            i += 1
        if not opened and paren == 0:
            nxt_line = lines[idx + 1].lstrip() if idx + 1 < len(lines) else ""
            if not nxt_line.startswith("{"):
                return None
    return len(lines) if opened else None


def _indent_block_end(lines: list[str], start_idx: int) -> int:
    base_indent = len(lines[start_idx]) - len(lines[start_idx].lstrip())
    last = start_idx + 1
    for idx in range(start_idx + 1, len(lines)):
        stripped = lines[idx].strip()
        if not stripped:
            continue
        if len(lines[idx]) - len(lines[idx].lstrip()) <= base_indent:
            break
        last = idx + 1
    return last


def _paren_expr_end(lines: list[str], start_idx: int) -> int:
    depth = 0
    for idx in range(start_idx, len(lines)):
        for ch in lines[idx]:
            if ch in "([":
                depth += 1
            elif ch in ")]" and depth > 0:
                depth -= 1
        if depth <= 0 and (idx > start_idx or lines[idx].rstrip().endswith((";", ",")) or "(" not in lines[idx]):
            return idx + 1
    return len(lines)


def _block_end(lines: list[str], start_idx: int, ext: str, fname: str) -> int:
    braced = _brace_block_end(lines, start_idx)
    if braced is not None:
        return braced
    if ext in {".py", ".yml", ".yaml", ".mk"} or fname == "Makefile":
        return _indent_block_end(lines, start_idx)
    return _paren_expr_end(lines, start_idx)


def _find_name_ranges(lines: list[str], name: str, ext: str, fname: str) -> list[tuple[int, int]]:
    esc = re.escape(name)
    kw_def = re.compile(
        rf"^(?P<indent>[ \t]*)(?:(?:export\s+(?:default\s+)?|pub(?:\([^)]*\))?\s+|public\s+|private\s+|"
        rf"protected\s+|static\s+|abstract\s+|readonly\s+|async\s+|override\s+)*)"
        rf"(?:function\*?|def|class|interface|type|enum|struct|trait|impl|mod|func|fn)\s+"
        rf"(?:self\.|\([^)]+\)\s*)?{esc}\b"
    )
    var_def = re.compile(
        rf"^(?P<indent>[ \t]*)(?:(?:export\s+(?:default\s+)?|pub(?:\([^)]*\))?\s+|public\s+|private\s+|"
        rf"protected\s+|static\s+|readonly\s+)*)(?:const|let|var|static)\s+{esc}\b"
    )
    method_def = re.compile(
        rf"^(?P<indent>[ \t]*)(?:(?:public|private|protected|static|abstract|readonly|async|override|get|set)\s+)*"
        rf"{esc}\s*(?:<[^\n>{{}};]*>)?\s*\([^)]*\)\s*(?::[^{{}};]+)?(?:\{{|=>)"
    )
    sh_def = re.compile(rf"^(?P<indent>[ \t]*)(?:function\s+{esc}\b|{esc}\s*\(\s*\)\s*\{{?)")
    key_def = re.compile(rf'^(?P<indent>[ \t]*)["\']?{esc}["\']?\s*[:=]')
    top_assign = re.compile(rf"^{esc}\s*(?::[^=]+)?=(?!=)")

    is_shell = ext in {".sh", ".bash", ".zsh"}
    is_data = ext in {".json", ".yml", ".yaml", ".toml", ".mk"} or fname == "Makefile"

    def matches_def(line: str) -> bool:
        if kw_def.match(line) or method_def.match(line) or top_assign.match(line):
            return True
        vm = var_def.match(line)
        if vm and (vm.group("indent") == "" or "export" in line or "pub" in line):
            return True
        if sh_def.match(line) and (is_shell or "{" in line):
            return True
        return bool(is_data and key_def.match(line))

    out: list[tuple[int, int]] = []
    for i, line in enumerate(lines):
        if line.lstrip().startswith(("//", "#", "/*", "*")):
            continue
        if matches_def(line):
            out.append((i + 1, _block_end(lines, i, ext, fname)))
    return out


def _text_ranges(source: str, symbol: str, path: str) -> list[tuple[int, int]]:
    lines = source.splitlines()
    p = Path(path)
    ext, fname = p.suffix.lower(), p.name
    parts = symbol.split(".")
    name, owner = parts[-1], parts[-2] if len(parts) >= 2 else None
    name_ranges = _find_name_ranges(lines, name, ext, fname)
    if owner is not None:
        owner_ranges = _find_name_ranges(lines, owner, ext, fname)
        if owner_ranges:
            return [r for r in name_ranges if any(os <= r[0] and r[1] <= oe for os, oe in owner_ranges)]
    return name_ranges


def _symbol_ranges(source: str, symbol: str, path: str) -> list[tuple[int, int]]:
    if Path(path).suffix.lower() == ".py":
        py = _py_ranges(source, symbol)
        if py is not None:
            return py
    return _text_ranges(source, symbol, path)


def _hits_range(lines: set[int], ranges: list[tuple[int, int]]) -> bool:
    return any(start <= ln <= end for start, end in ranges for ln in lines)


def _symbol_touched(
    path: str, symbol: str, old_lines: set[int], new_lines: set[int], old_text: str, new_text: str
) -> bool:
    if old_lines and old_text and _hits_range(old_lines, _symbol_ranges(old_text, symbol, path)):
        return True
    return bool(new_lines and new_text and _hits_range(new_lines, _symbol_ranges(new_text, symbol, path)))


def _code_reasons(
    text: str, changed: set[str], lines_of, exists, new: set[str] | None = None, touched=None
) -> list[str]:
    """Why a doc is affected: a cited symbol the changed files touch, or a `sources:` glob a file matches.

    `new` limits the glob match to added files (the per-ticket check: an edit to an existing file is covered
    by the citations, so broad globs don't flag a doc on every ticket); None matches every changed file (drift).
    """
    out = []
    for path, symbol in citations(text):
        if path in changed and (
            not exists(path) or (touched(path, symbol) if touched is not None else _word(symbol).search(lines_of(path)))
        ):
            out.append(f"cites {path}::{symbol}")
    for glob in sources(text):
        out.extend(f"matches sources {glob}: {f}" for f in sorted(changed if new is None else new) if fnmatch(f, glob))
    return out


def affected(cwd: Path, base: str) -> dict[str, list[str]]:
    """{doc: reasons}: docs the diff adds or changes, docs citing a symbol it touches, and their `related:` docs."""
    found, changed = all_docs(cwd), set(files.changed_since(cwd, base))
    prefix = root(cwd).rstrip("/") + "/"
    repo = top(cwd)
    diffs: dict[str, str] = {}
    hunks: dict[str, tuple[set[int], set[int]]] = {}
    old_texts: dict[str, str] = {}
    new_texts: dict[str, str] = {}
    out: dict[str, list[str]] = {}
    code = {f for f in changed if not f.startswith(prefix)}
    added = set(git(cwd, "diff", "--name-only", "--no-renames", "--diff-filter=A", base).split())
    added |= set(git(cwd, "ls-files", "--others", "--exclude-standard").split())
    new = {f for f in code if f in added}

    def lines_of(path: str) -> str:
        return diffs.setdefault(path, _changed_lines(cwd, base, path))

    def touched(path: str, symbol: str) -> bool:
        if path not in new_texts:
            target = repo / path
            new_texts[path] = target.read_text(encoding="utf-8", errors="replace") if target.is_file() else ""
        if path not in hunks:
            tracked = git(cwd, "ls-files", "--", path).strip()
            in_base = git(cwd, "ls-tree", "--name-only", base, "--", path).strip()
            if not tracked and not in_base:
                hunks[path] = (set(), set(range(1, len(new_texts[path].splitlines()) + 1)))
                old_texts[path] = ""
            else:
                raw = git(cwd, "diff", "-U0", "--no-renames", base, "--", path)
                hunks[path] = _diff_hunks(raw)
                old_texts[path] = _git_show(cwd, f"{base}:{path}") if in_base else ""
        old_lines, new_lines = hunks[path]
        return _symbol_touched(path, symbol, old_lines, new_lines, old_texts[path], new_texts[path])

    for doc, text in found.items():
        reasons = _code_reasons(text, code, lines_of, lambda path: (repo / path).is_file(), new, touched)
        if reasons:
            out.setdefault(doc, []).extend(reasons)
    for doc in sorted(d for d in found if prefix + d in changed):
        # the doc itself needs the docs reviewer and the index update, even with no citation or related link
        out.setdefault(doc, []).append("added in the diff" if prefix + doc in added else "changed in the diff")
        for other in related(found[doc]):
            if other in found:
                out.setdefault(other, []).append(f"related to {doc}")
    return {doc: sorted(set(reasons)) for doc, reasons in sorted(out.items())}


def statuses(cwd: Path, base: str, recs: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    """Each affected doc as updated (changed in the diff), checked (a `docs_checked` record) or pending."""
    changed = set(files.changed_since(cwd, base))
    prefix = root(cwd).rstrip("/") + "/"
    checked = {r["doc"]: r["reason"] for r in recs or [] if r["event"] == "docs_checked"}
    rows = []
    for doc, reasons in affected(cwd, base).items():
        if prefix + doc in changed:
            status = "updated"
        elif doc in checked:
            status = "checked"
        else:
            status = "pending"
        row = {"doc": doc, "reasons": reasons, "status": status}
        if status == "checked":
            row["reason"] = checked[doc]
        rows.append(row)
    return rows


def mark_checked(cwd: Path, ticket: str, doc: str, reason: str, mode: str) -> dict[str, Any]:
    """Record a waiver. Allowed in goal mode: spec:review's docs reviewer must rule on each one (`waivers`)."""
    if doc not in all_docs(cwd):
        raise GuardError(f"{doc} is not a doc under {root(cwd)}/")
    if not reason.strip():
        raise GuardError("give the reason the doc needs no change")
    return evidence.append(cwd, ticket, "docs_checked", doc=doc, reason=reason.strip().replace(")", "]"), mode=mode)


def summary_part(rows: list[dict[str, Any]]) -> tuple[str | None, list[str]]:
    """(notes text, missing lines) for `guard summary`; (None, []) when no doc is affected."""
    if not rows:
        return None, []
    missing = [
        f"docs: {r['doc']} not updated or checked ({'; '.join(r['reasons'])})" for r in rows if r["status"] == "pending"
    ]
    done = [r["doc"] for r in rows if r["status"] == "updated"]
    checked = [f"{r['doc']} ({r['reason']})" for r in rows if r["status"] == "checked"]
    text = "docs: " + "; ".join(
        p
        for p in (f"updated {', '.join(done)}" if done else "", f"checked {', '.join(checked)}" if checked else "")
        if p
    )
    return (text if done or checked else None), missing


SMALL_WORDS = 3  # a doc update this small may be cosmetic: the docs reviewer rules on it like a waiver
WAIVER = re.compile(r"([\w./-]+\.md) \(([^)]*)\)")


def plan_waivers(plan_text: str) -> list[tuple[str, str, str]]:
    """(ticket, doc, reason) for each `checked` doc in the Completion Status notes `guard summary` wrote."""
    out = []
    for ticket, cells in plan.status_rows_text(plan_text).items():
        notes = cells[3] if len(cells) > 3 else ""
        for part in notes.split(";"):
            part = part.strip().removeprefix("docs:").strip()
            if part.startswith("checked "):
                out.extend((ticket, doc, reason) for doc, reason in WAIVER.findall(part))
    return out


def small_updates(cwd: Path, base: str) -> list[tuple[str, int]]:
    """(doc, words changed) for each doc the diff changes by SMALL_WORDS words or fewer."""
    prefix = root(cwd).rstrip("/") + "/"
    changed = set(files.changed_since(cwd, base))
    out = []
    for doc in all_docs(cwd):
        if prefix + doc not in changed or not git(cwd, "ls-tree", "--name-only", base, "--", prefix + doc).strip():
            continue
        diff = git(cwd, "diff", "--word-diff=porcelain", base, "--", prefix + doc).splitlines()
        words = sum(len(line[1:].split()) for line in diff if line[:1] in "+-" and not line.startswith(("+++", "---")))
        if words <= SMALL_WORDS:
            out.append((doc, words))
    return out


def write_waivers(cwd: Path, spec: str, base: str) -> Path:
    """review/docs-waivers.md: every waiver and small doc update, each needing a ruling from the docs reviewer."""
    folder = settings.spec_dir(cwd, spec)
    rows = [
        (t, d, "checked, no change", r)
        for t, d, r in plan_waivers((folder / "implementation-plan.md").read_text(encoding="utf-8"))
    ]
    rows += [("-", d, f"small update ({n} words)", "-") for d, n in small_updates(cwd, base)]
    lines = [
        "# Docs waivers",
        "",
        "The docs reviewer rules on each row in its own file, in a `## Waivers` table: `| W<n> | holds | - |`, or",
        "`| W<n> | wrong | <finding id> |` with that finding raised as blocking. `guard gate` refuses until every row has a ruling.",
        "",
        "| ID | Ticket | Doc | Kind | Reason |",
        "|----|--------|-----|------|--------|",
        *(f"| W{i} | {t} | {d} | {k} | {r} |" for i, (t, d, k, r) in enumerate(rows, 1)),
    ]
    path = folder / "review" / "docs-waivers.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def _table_rows(text: str) -> list[list[str]]:
    return [plan.cells(line) for line in text.splitlines() if re.match(r"\|\s*W\d+\s*\|", line)]


def gate_refusals(spec_dir: Path, plan_text: str) -> list[str]:
    """Refusals for waivers the docs reviewer hasn't ruled on (option b: the run may waive, the reviewer decides)."""
    listing = spec_dir / "review" / "docs-waivers.md"
    if not listing.is_file():
        return (
            [f"docs waivers in the plan were never reviewed: run `guard docs-waivers {spec_dir.name}` in spec:review"]
            if plan_waivers(plan_text)
            else []
        )
    reviewer = spec_dir / "review" / "code-documenter.md"
    section = reviewer.read_text(encoding="utf-8").split("## Waivers", 1) if reviewer.is_file() else []
    rulings = {r[0]: r for r in _table_rows(section[1])} if len(section) > 1 else {}
    out = []
    for row in _table_rows(listing.read_text(encoding="utf-8")):
        wid, doc = row[0], row[2] if len(row) > 2 else ""
        ruled = rulings.get(wid)
        verdict = ruled[1].lower() if ruled and len(ruled) > 1 else ""
        if verdict == "holds":
            continue
        if verdict == "wrong":
            if not re.fullmatch(r"[A-Z]+-?\d+", ruled[2] if len(ruled) > 2 else ""):
                out.append(f"{wid}: ruled wrong but names no finding ({doc})")
            continue
        out.append(f"{wid}: docs waiver ({doc}) has no ruling in review/code-documenter.md")
    return out


def drift(cwd: Path) -> list[dict[str, Any]]:
    """Docs with a `verified:` commit that code changed since, outside the commits that also updated the doc.

    A commit that changes the doc counts as its update (the ticket workflow edits code and docs together); one
    without an `Intake:` or `Ticket:` trailer is a hand edit, reported so a rerun keeps it.
    """
    prefix = root(cwd).rstrip("/") + "/"
    rows = []
    for doc, text in all_docs(cwd).items():
        fm = frontmatter(text)
        verified = fm.get("verified")
        if not verified:
            continue
        if not _is_commit(cwd, str(verified)):
            rows.append(
                {
                    "doc": doc,
                    "command": fm.get("command"),
                    "verified": verified,
                    "reasons": [f"verified {verified} is not a commit"],
                    "grade": "drift",
                }
            )
            continue
        reasons: list[str] = []
        for sha in git(cwd, "rev-list", "--reverse", "--no-merges", f"{verified}..HEAD").split():
            files = set(git(cwd, "show", "--name-only", "--format=", "--no-renames", sha).split())
            if prefix + doc in files:
                # A line match, not git's trailer parser: Claude Code's Co-Authored-By paragraph, added after
                # a blank line, makes git stop reading an earlier Ticket: line as a trailer.
                body = git(cwd, "log", "-1", "--format=%B", sha)
                marked = re.search(r"^(Intake|Ticket): \S", body, re.M)
                if not marked and "edited outside the workflow since its audit" not in reasons:
                    reasons.append("edited outside the workflow since its audit")
                continue
            code = {f for f in files if not f.startswith(prefix)}
            raw_diffs: dict[str, str] = {}
            hunks: dict[str, tuple[set[int], set[int]]] = {}
            old_texts: dict[str, str] = {}
            new_texts: dict[str, str] = {}

            def raw_of(path: str, sha: str = sha, raw_diffs=raw_diffs) -> str:
                return raw_diffs.setdefault(path, git(cwd, "show", "-U0", "--format=", "--no-renames", sha, "--", path))

            def lines_of(path: str, sha: str = sha) -> str:
                return _diff_text(raw_of(path, sha))

            def exists(path: str, sha: str = sha) -> bool:
                return bool(git(cwd, "ls-tree", "--name-only", sha, "--", path).strip())

            def touched(
                path: str, symbol: str, sha: str = sha, hunks=hunks, old_texts=old_texts, new_texts=new_texts
            ) -> bool:
                if path not in hunks:
                    hunks[path] = _diff_hunks(raw_of(path, sha))
                    old_texts[path] = _git_show(cwd, f"{sha}^:{path}")
                    new_texts[path] = _git_show(cwd, f"{sha}:{path}")
                old_lines, new_lines = hunks[path]
                return _symbol_touched(path, symbol, old_lines, new_lines, old_texts[path], new_texts[path])

            reasons += [r for r in _code_reasons(text, code, lines_of, exists, touched=touched) if r not in reasons]
        if reasons:
            grade = "note" if all(r.startswith("matches sources ") for r in reasons) else "drift"
            rows.append(
                {
                    "doc": doc,
                    "command": fm.get("command"),
                    "verified": verified,
                    "reasons": reasons,
                    "grade": grade,
                }
            )
    rows.sort(key=lambda r: (r["grade"] == "note", r["doc"]))
    return rows
