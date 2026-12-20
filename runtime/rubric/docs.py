"""Keep docs current: `related:` frontmatter, `path::symbol` citations, and which docs a diff affects."""

from __future__ import annotations

from fnmatch import fnmatch
from pathlib import Path
import re
import subprocess
import sys
from typing import Any

from rubric import files, settings
from rubric.gitutil import git, git_paths, top

CITE = re.compile(r"`([\w./-]+)::([A-Za-z_][\w.]*)(?:\(\))?`")
HUNK = re.compile(r"^@@[^@]*@@(.*)$")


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


def root(cwd: Path, sha: str | None = None) -> str:
    return settings.get(cwd, "docsRoot", sha) or "docs"


def all_docs(cwd: Path, sha: str | None = None) -> dict[str, str]:
    """{path relative to the docs root: text} for every Markdown doc there, the specs root excluded. The two roots
    come from the working tree's config, or as committed at `sha`; the doc text always comes from the tree."""
    base, specs = root(cwd, sha).rstrip("/") + "/", settings.get(cwd, "specsRoot", sha).rstrip("/") + "/"
    listed = git_paths(cwd, "ls-files", "--cached", "--others", "--exclude-standard", "--", base)
    repo = top(cwd)
    return {
        p[len(base) :]: (repo / p).read_text(encoding="utf-8")
        for p in sorted(listed)
        if p.endswith(".md") and not p.startswith(specs) and (repo / p).is_file()
    }


def _word(symbol: str) -> re.Pattern[str]:
    return re.compile(rf"\b{re.escape(symbol.split('.')[-1])}\b")


KEYWORDS = "def|class|function|func|fn|const|let|var|type|interface|struct|enum"


def _defines(symbol: str) -> re.Pattern[str]:
    """Matches a line that defines a part of `symbol`: a keyword before the name, or `name =`, `name:`, `name()`.

    Every dotted part counts (`Klass.meth`: a hunk under `class Klass:` is a match), so a changed method is
    never missed; other changes inside the class are over-reported.
    """
    names = "|".join(re.escape(part) for part in symbol.split("."))
    return re.compile(rf"(?m)\b(?:{KEYWORDS})\s+(?:{names})\b|^\s*(?:{names})\s*(?:[:=](?!=)|\(\))")


def check(cwd: Path, sha: str | None = None) -> list[str]:
    """Missing or one-sided `related:` links and citations that no longer resolve; the roots as `all_docs` reads them."""
    repo, found = top(cwd), all_docs(cwd, sha)
    problems = []
    for doc, text in found.items():
        for other in related(text):
            if other not in found:
                problems.append(f"{doc}: related doc {other} does not exist")
            elif doc not in related(found[other]):
                problems.append(f"{doc} lists {other} as related, but {other} does not list it back")
        verified = frontmatter(text).get("verified")
        if verified and not _is_commit(cwd, str(verified)):
            problems.append(f"{doc}: {_no_audit_commit(verified)}")
        examples = frontmatter(text).get("example-citations", [])
        examples = examples if isinstance(examples, list) else [examples]
        found_cites = {f"{path}::{symbol}" for path, symbol in citations(text)}
        problems += [
            f"{doc}: example-citations lists {e}, but the doc does not cite it"
            for e in examples
            if e not in found_cites
        ]
        cited = [(path, symbol) for path, symbol in citations(text) if f"{path}::{symbol}" not in examples]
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


def _on_branch(cwd: Path, rev: str) -> bool:
    return (
        subprocess.run(["git", "merge-base", "--is-ancestor", rev, "HEAD"], cwd=cwd, capture_output=True).returncode
        == 0
    )


def _no_audit_commit(verified: object) -> str:
    return (
        f"audit commit {verified} is missing from this clone: fetch it (git fetch --unshallow), "
        "or set verified: to a commit this branch holds"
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


def _code_reasons(
    text: str, changed: set[str], lines_of, exists, new: set[str] | None = None, match=_word
) -> tuple[list[str], list[str]]:
    """Why a doc is affected, as (reasons, notes): cited symbols the changed files touch, and `sources:` globs
    a file matches. `match` builds the pattern a cited symbol is searched with (`_defines` for drift).

    `new` limits the glob match to added files (the per-ticket check: an edit to an existing file is covered
    by the citations, so broad globs don't flag a doc on every ticket); None matches every changed file (drift).
    """
    reasons, notes = [], []
    for path, symbol in dict.fromkeys(citations(text)):  # a symbol cited twice is one reason
        if path in changed and (not exists(path) or match(symbol).search(lines_of(path))):
            reasons.append(f"cites {path}::{symbol}")
    for glob in sources(text):
        notes.extend(
            f"matches sources {glob}: {f}" for f in sorted(changed if new is None else new) if fnmatch(f, glob)
        )
    return reasons, notes


def affected(cwd: Path, base: str) -> dict[str, list[str]]:
    """{doc: reasons}: docs the diff adds or changes, docs citing a symbol it touches, and their `related:` docs."""
    found, changed = all_docs(cwd), set(files.changed_since(cwd, base))
    prefix = root(cwd).rstrip("/") + "/"
    diffs: dict[str, str] = {}
    out: dict[str, list[str]] = {}
    code = {f for f in changed if not f.startswith(prefix)}
    added = set(git_paths(cwd, "diff", "--name-only", "--no-renames", "--diff-filter=A", base))
    added |= set(git_paths(cwd, "ls-files", "--others", "--exclude-standard"))
    new = {f for f in code if f in added}

    def lines_of(path: str) -> str:
        return diffs.setdefault(path, _changed_lines(cwd, base, path))

    for doc, text in found.items():
        reasons, notes = _code_reasons(text, code, lines_of, lambda path: (top(cwd) / path).is_file(), new)
        if reasons or notes:
            out.setdefault(doc, []).extend(reasons + notes)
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


def _name(doc: str) -> str:
    """A doc path as the notes hold it: every character outside `[\\w./-]` as its %XX bytes, so none ends a list."""
    return re.sub(r"[^\w./-]", lambda m: "".join(f"%{b:02X}" for b in m[0].encode("utf-8", "surrogateescape")), doc)


def drift(cwd: Path, all_rows: bool = False) -> list[dict[str, Any]]:
    """Docs with a `verified:` commit that code changed since, outside the commits that also updated the doc.

    A row's `reasons` are cited symbols whose definition changed; its `notes` are `sources:` pattern matches.
    A doc with notes and no reasons is not drift: its row is returned only with `all_rows`.

    A commit that changes the doc counts as its update (the ticket workflow edits code and docs together); one
    without an `Intake:`, `Ticket:` or `Review:` line (the review's docs commit carries `Review: <spec-name>`) is
    a hand edit, reported so a rerun keeps it.

    When `verified:` is not an ancestor of HEAD (its audit branch was squash-merged), the code reasons come from
    the audited tree against HEAD, the commit that lands the audited copy is no hand edit, and a warning is printed.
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
                    "reasons": [_no_audit_commit(verified)],
                    "notes": [],
                }
            )
            continue
        reasons: list[str] = []
        notes: list[str] = []
        on_branch, landed = _on_branch(cwd, str(verified)), False
        if not on_branch:
            print(
                f"warning: {doc}: audit commit {verified} is not on this branch; comparing its tree with HEAD",
                file=sys.stderr,
            )
            reasons, notes = _code_reasons(
                text,
                {
                    f
                    for f in git_paths(cwd, "diff", "--name-only", "--no-renames", str(verified), "HEAD")
                    if not f.startswith(prefix)
                },
                lambda path, rev=str(verified): _diff_text(
                    git(cwd, "diff", "-U0", "--no-renames", rev, "HEAD", "--", path)
                ),
                lambda path: bool(git(cwd, "ls-tree", "--name-only", "HEAD", "--", path).strip()),
                match=_defines,
            )
        # The commit that added the doc (a squash merge of its audit branch) is not a hand edit.
        added = git(cwd, "log", "-1", "--diff-filter=A", "--format=%H", "--", prefix + doc)
        for sha in git(cwd, "rev-list", "--reverse", "--no-merges", f"{verified}..HEAD").split():
            files = set(git_paths(cwd, "show", "--name-only", "--format=", "--no-renames", sha))
            if prefix + doc in files:
                if not on_branch and not landed:
                    copy = frontmatter(git(cwd, "show", f"{sha}:{prefix}{doc}", check=False))
                    if copy.get("verified") == verified:  # the commit that lands the audited copy
                        landed = True
                        continue
                # A line match, not git's trailer parser: Claude Code's Co-Authored-By paragraph, added after
                # a blank line, makes git stop reading an earlier Ticket: line as a trailer.
                body = git(cwd, "log", "-1", "--format=%B", sha)
                marked = re.search(r"^(Intake|Ticket|Review): \S", body, re.M)
                if not marked and sha != added and "edited outside the workflow since its audit" not in reasons:
                    reasons.append("edited outside the workflow since its audit")
                continue
            if not on_branch:  # the tree diff above already holds this commit's code
                continue
            code = {f for f in files if not f.startswith(prefix)}

            def lines_of(path: str, sha: str = sha) -> str:
                return _diff_text(git(cwd, "show", "-U0", "--format=", "--no-renames", sha, "--", path))

            def exists(path: str, sha: str = sha) -> bool:
                return bool(git(cwd, "ls-tree", "--name-only", sha, "--", path).strip())

            cited, matched = _code_reasons(text, code, lines_of, exists, match=_defines)
            reasons += [r for r in cited if r not in reasons]
            notes += [n for n in matched if n not in notes]
        if reasons or (all_rows and notes):
            rows.append(
                {"doc": doc, "command": fm.get("command"), "verified": verified, "reasons": reasons, "notes": notes}
            )
    return rows
