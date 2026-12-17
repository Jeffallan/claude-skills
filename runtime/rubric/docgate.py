"""The docs group, `rubric check --docs`: links, lint, names the diff removed, user-facing names, and two shown checks."""

from __future__ import annotations

from pathlib import Path
import re
import shlex
import subprocess
import tempfile

from rubric import currentstate, docs, files, settings
from rubric.gitutil import git, top
from rubric.result import FAILED, NOT_APPLICABLE, NOT_MEASURED, PASSED, Check, Context, Result, Tool, lookup, missing
from rubric.structure import JSCPD

LYCHEE = Tool("lychee", "a release binary from github.com/lycheeverse/lychee (0.24.2)")
MARKDOWNLINT = Tool(
    "markdownlint-cli2", "npm install -g markdownlint-cli2@0.24.2", npm="markdownlint-cli2", pin="0.24.2"
)
MMDC = Tool("mmdc", "npm install -g @mermaid-js/mermaid-cli@12.2.0", npm="@mermaid-js/mermaid-cli", pin="12.2.0")
# mmdc 12.2.0 exits 1 for a bad diagram and for a browser that will not start; only the first names one of these
MERMAID_ERROR = re.compile(r"(Parse|Syntax|Lexical) error")
# lychee 0.24.2: `[docs/a.md]:` then `[ERROR] file:///repo/docs/b.md (at 3:5) | File not found...`
LYCHEE_INPUT = re.compile(r"^\[(.+)\]:$")
LYCHEE_ERROR = re.compile(r"^\s*\[ERROR\]\s+(\S+)")
# markdownlint-cli2 0.24.2: `docs/a.md:3 error MD012/no-multiple-blanks ...`
LINT_LINE = re.compile(r"^\S+:\d+")
FLAG = re.compile(r"(?<![\w-])--[a-z][\w-]*")
ANSI = re.compile(r"\x1b\[[0-9;]*m")
USER_NAMES_HEADER = ["Name", "Where the user meets it"]
# markdownlint-cli2 reads any of these at the repository root; a project that has one keeps it
LINT_CONFIGS = tuple(
    f".markdownlint{infix}.{ext}"
    for infix, exts in (
        ("-cli2", ("jsonc", "yaml", "cjs", "mjs")),
        ("", ("jsonc", "json", "yaml", "yml", "cjs", "mjs")),
    )
    for ext in exts
)
# Without one, lint with the rules the intake templates break by design turned off: one line per paragraph (MD013),
# a heading straight above its text or list (MD022, MD032), a table straight after a line (MD058), compact table
# pipes (MD060). Every other rule stays on.
DEFAULT_LINT_CONFIG = '{"config": {"MD013": false, "MD022": false, "MD032": false, "MD058": false, "MD060": false}}\n'


def changed_docs(cwd: Path, base: str) -> list[str]:
    """Docs under the docs root (the specs root aside) and the root README.md changed since `base`, that exist."""
    root = top(cwd)
    prefix = docs.root(cwd, "HEAD").rstrip("/") + "/"
    in_docs = {prefix + rel for rel in docs.all_docs(cwd, "HEAD")}
    return [p for p in files.changed_since(cwd, base) if (p in in_docs or p == "README.md") and (root / p).is_file()]


def _all_docs(cwd: Path) -> dict[str, str]:
    """Every doc as {repo path: text}: the docs root, the specs root aside, and the root README.md."""
    prefix = docs.root(cwd, "HEAD").rstrip("/") + "/"
    found = {prefix + rel: text for rel, text in docs.all_docs(cwd, "HEAD").items()}
    readme = top(cwd) / "README.md"
    if readme.is_file():
        found["README.md"] = readme.read_text(encoding="utf-8")
    return found


def _lychee(ctx: Context, check: Check, offline: bool, docs_list: list[str] | None = None) -> Result:
    changed = changed_docs(ctx.cwd, ctx.base) if docs_list is None else docs_list
    if not changed:
        return check.result(NOT_APPLICABLE, "no doc changed since the base")
    prefix = lookup(LYCHEE)
    if prefix is None:
        return missing(check, LYCHEE)
    argv = [*prefix, *(["--offline"] if offline else []), "--no-progress", *changed]
    proc = subprocess.run(argv, cwd=ctx.cwd, capture_output=True, text=True, check=False)
    command = shlex.join(argv)
    if proc.returncode == 0:
        return check.result(PASSED, f"{len(changed)} doc(s), every link resolves", command, 0)
    if proc.returncode != 2:
        return check.result(NOT_MEASURED, f"lychee exited {proc.returncode}", command, proc.returncode)
    root = top(ctx.cwd).as_posix().rstrip("/") + "/"
    items, doc = [], "?"
    for line in proc.stdout.splitlines():
        if heading := LYCHEE_INPUT.match(line.strip()):
            doc = heading[1]
        elif error := LYCHEE_ERROR.match(line):
            items.append(f"{doc}: {error[1].removeprefix('file://').removeprefix(root)}")
    return check.result(FAILED, f"{len(items)} broken link(s)", command, 2, items)


def _lint(ctx: Context, check: Check, docs_list: list[str] | None = None) -> Result:
    changed = changed_docs(ctx.cwd, ctx.base) if docs_list is None else docs_list
    if not changed:
        return check.result(NOT_APPLICABLE, "no doc changed since the base")
    prefix = lookup(MARKDOWNLINT)
    if prefix is None:
        return missing(check, MARKDOWNLINT)
    root = top(ctx.cwd)
    own = any((root / name).is_file() for name in LINT_CONFIGS) or '"markdownlint-cli2"' in _read(root / "package.json")
    with tempfile.TemporaryDirectory() as tmp:
        config = [] if own else ["--config", str(Path(tmp) / ".markdownlint-cli2.jsonc")]
        if config:
            Path(config[1]).write_text(DEFAULT_LINT_CONFIG, encoding="utf-8")
        argv = [*prefix, *changed, *config]
        proc = subprocess.run(argv, cwd=ctx.cwd, capture_output=True, text=True, check=False)
    command = shlex.join([*prefix, *changed] + (["--config", "<rubric default>"] if config else []))
    if proc.returncode == 0:
        return check.result(PASSED, f"{len(changed)} doc(s) lint clean", command, 0)
    if proc.returncode != 1:
        return check.result(NOT_MEASURED, f"markdownlint-cli2 exited {proc.returncode}", command, proc.returncode)
    items = [line for line in (proc.stdout + proc.stderr).splitlines() if LINT_LINE.match(line)]
    return check.result(FAILED, f"{len(items)} lint error(s)", command, 1, items)


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def _removed_names(cwd: Path, base: str) -> list[str]:
    """Old paths of deleted and renamed files, names defined on removed lines, and `--flag`s on removed lines,
    kept when nothing outside the docs (the docs root and the root README.md) names them at HEAD."""
    candidates: set[str] = set()
    for line in git(cwd, "diff", "--name-status", "-M", base, "HEAD").splitlines():
        parts = line.split("\t")
        if parts[0].startswith(("D", "R")):
            candidates.add(parts[1])
    # shortcut: only names a keyword defines (docs.KEYWORDS) or a --flag; a removal without one is missed
    define = re.compile(rf"^-\s*(?:export\s+|async\s+|pub\s+)*(?:{docs.KEYWORDS})\s+([A-Za-z_]\w*)")
    removed = git(cwd, "diff", "-U0", base, "HEAD", "--", ".", ":(exclude)*.md").splitlines()
    for line in removed:
        if line.startswith("-") and not line.startswith("---"):
            if found := define.match(line):
                candidates.add(found[1])
            candidates.update(FLAG.findall(line[1:]))
    outside = [":(exclude)" + docs.root(cwd, "HEAD").rstrip("/"), ":(top,exclude)README.md"]
    return sorted(
        name
        for name in candidates
        if not git(cwd, "grep", "-l", "-w", "-F", "-e", name, "HEAD", "--", ".", *outside, check=False)
    )


def _removed(ctx: Context, check: Check) -> Result:
    names = _removed_names(ctx.cwd, ctx.base)
    command = f"git diff -U0 {ctx.base[:12]} HEAD; git grep -wF <name> HEAD"
    if not names:
        return check.result(PASSED, "the diff removed or renamed no name a doc could still use", command, 0)
    items = [
        f"{doc}: names {name}, which the diff since the base removed or renamed"
        for doc, text in sorted(_all_docs(ctx.cwd).items())
        for name in names
        if re.search(rf"(?<![\w-]){re.escape(name)}(?![\w-])", text)
    ]
    if items:
        return check.result(FAILED, f"{len(items)} doc mention(s) of a removed name", command, 1, items)
    return check.result(PASSED, f"no doc names the {len(names)} removed name(s)", command, 0)


def _user_names(ctx: Context, check: Check) -> Result:
    spec = ctx.options.get("spec")
    if not spec:
        return check.result(NOT_MEASURED, "no spec: pass --spec, or run on its spec/<name> branch")
    overview = settings.spec_dir(ctx.cwd, spec, "HEAD") / "overview.md"
    rel = overview.relative_to(top(ctx.cwd)).as_posix()
    text = git(ctx.cwd, "show", f"HEAD:{rel}", check=False)
    tables = [t for t in currentstate._tables(text) if t and t[0][:2] == USER_NAMES_HEADER]
    if not tables:
        return check.result(NOT_APPLICABLE, f"{rel} has no user-facing names table")
    names = [row[0].strip("` ") for row in tables[0][1:] if row and row[0].strip("` ")]
    corpus = "\n".join(_all_docs(ctx.cwd).values())
    items = [f"{name}: no doc mentions it" for name in names if name not in corpus]
    command = f"the user-facing names in {rel}"
    if items:
        return check.result(FAILED, f"{len(items)} user-facing name(s) no doc mentions", command, 1, items)
    return check.result(PASSED, f"every one of {len(names)} user-facing name(s) is in a doc", command, 0)


def _duplication(ctx: Context, check: Check) -> Result:
    prefix = lookup(JSCPD)
    if prefix is None:
        return missing(check, JSCPD)
    folder = docs.root(ctx.cwd, "HEAD")
    if not (top(ctx.cwd) / folder).is_dir():
        return check.result(NOT_APPLICABLE, f"no {folder} folder")
    argv = [*prefix, "--format", "markdown", "--reporters", "console", "--silent", folder]
    proc = subprocess.run(argv, cwd=ctx.cwd, capture_output=True, text=True, check=False)
    command = shlex.join(argv)
    lines = ANSI.sub("", proc.stdout).splitlines()
    if proc.returncode == 0:
        return check.result(PASSED, "jscpd ran on the docs", command, 0, lines[-5:])
    return check.result(FAILED, f"jscpd exited {proc.returncode}", command, proc.returncode, lines)


def _mermaid(ctx: Context, check: Check, docs_list: list[str] | None = None) -> Result:
    root = top(ctx.cwd)
    diagrams = [
        p
        for p in (changed_docs(ctx.cwd, ctx.base) if docs_list is None else docs_list)
        if "```mermaid" in (root / p).read_text(encoding="utf-8").splitlines()
    ]
    if not diagrams:
        return check.result(NOT_APPLICABLE, "no changed doc holds a mermaid diagram")
    prefix = lookup(MMDC)
    if prefix is None:
        return missing(check, MMDC)
    items = []
    with tempfile.TemporaryDirectory() as out:
        for doc in diagrams:
            argv = [*prefix, "-i", str(root / doc), "-o", str(Path(out) / "out.md")]
            proc = subprocess.run(argv, cwd=out, capture_output=True, text=True, check=False)
            if proc.returncode == 0:
                continue
            if proc.returncode == 1 and MERMAID_ERROR.search(proc.stdout + proc.stderr):
                items.append(doc)
                continue
            first = next((line for line in (proc.stderr + proc.stdout).splitlines() if line.strip()), "")
            return check.result(
                NOT_MEASURED, f"mmdc could not render {doc}: {first}", shlex.join(argv), proc.returncode
            )
    command = f"mmdc -i <doc> -o <temp folder>/out.md, for {len(diagrams)} doc(s)"
    if items:
        return check.result(FAILED, f"{len(items)} doc(s) with a diagram mermaid cannot parse", command, 1, items)
    return check.result(PASSED, f"every diagram in {len(diagrams)} doc(s) renders", command, 0)


links = Check("doc-links", True, lambda ctx, c: _lychee(ctx, c, offline=True))
lint = Check("doc-lint", True, _lint)
removed = Check("doc-removed-names", True, _removed)
user_names = Check("doc-user-names", True, _user_names)
external = Check("doc-links-external", False, lambda ctx, c: _lychee(ctx, c, offline=False))
duplication = Check("docs-duplication", False, _duplication)
mermaid = Check("mermaid", True, _mermaid)
