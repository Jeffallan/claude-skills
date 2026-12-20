"""`rubric intake-check <name>`: one phase check of an intake run, on committed HEAD.

Hard stops come first and take precedence (exit 4): the restricted findings file tracked, not ignored or in the
branch's history; a runtime dependency changed since the start SHA; a red suite on the checks that run it. Then a
dirty tree outside the checklist, or no start SHA, is a bad invocation (exit 2). Then the check's own records run.
The runner reads the checklist's `Check: <name> failed` notes for the second-fail rule and writes nothing.
Standard library only: the archive ships without dependencies.
"""

from __future__ import annotations

import ast
import contextlib
from datetime import datetime
import fnmatch
import json
import os
from pathlib import Path
import re
import subprocess
import tomllib

from rubric import coverage as covreport
from rubric import docgate, docs, gitutil, junit, observations, plan, result, shuffle, structure
from rubric.gitutil import git

CHECKLIST = "docs/intake-checklist.md"
GOAL_PROMPT = "docs/intake-goal-prompt.md"
RESTRICTED = "docs/intake-findings-restricted.md"

# Each check's records, filled by the tickets that add them (docs, harness, tests and findings, tech debt, final);
# read when the command runs, so a caller may append to a list first.
CHECKS: dict[str, list[result.Check]] = {
    "docs": [],
    "harness": [],
    "tests-and-findings": [],
    "tech-debt": [],
    "final": [],
}
# The `intake:<cmd>` items each check grades
GRADES: dict[str, tuple[str, ...]] = {
    "docs": (
        "intake:existing-docs",
        "intake:document-codebase",
        "intake:document-file-tree",
        "intake:document-data-model",
        "intake:document-integrations",
        "intake:document-api",
        "intake:document-user-model",
        "intake:document-features",
        "intake:document-glossary",
        "intake:document-security",
        "intake:document-authorization",
        "intake:document-user-flow",
        "intake:document-config",
        "intake:document-analytics",
        "intake:create-onboarding",
    ),
    "harness": ("intake:testing-setup",),
    "tests-and-findings": (
        "intake:testing-features",
        "intake:testing-authorization",
        "intake:testing-owasp",
        "intake:testing-user-flows",
    ),
    "tech-debt": ("intake:tech-debt",),
    "final": ("intake:create-system-description",),
}
RUNS_SUITE = ("harness", "tests-and-findings", "final")

# Each documentation command and the doc it owns (references/intake/rules.md)
DOCS = {
    "document-data-model": "docs/architecture/data-model.md",
    "document-file-tree": "docs/architecture/file-tree.md",
    "document-integrations": "docs/architecture/external-integrations.md",
    "document-api": "docs/architecture/api-reference.md",
    "document-user-model": "docs/domain/user-model.md",
    "document-features": "docs/domain/features.md",
    "document-glossary": "docs/domain/glossary.md",
    "document-security": "docs/security/security.md",
    "document-authorization": "docs/security/authorization.md",
    "document-user-flow": "docs/flows/user-flow.md",
    "document-config": "docs/operations/configuration.md",
    "document-analytics": "docs/operations/analytics-events.md",
    "create-onboarding": "docs/README.md",
    "existing-docs": "docs/intake-existing-docs.md",
}
# Docs intake writes beyond DOCS; owner-written docs are never checked for style
INTAKE_DOCS = (*DOCS.values(), "docs/system-description.md")
# a file path (a separator, or a known source or doc extension) then :line; `0.0.0.0:8080`, `localhost:5432` and
# `example.com:443` are not. shortcut: a repo file with another extension and no folder goes unflagged; add it here.
SOURCE_EXT = (
    "py|ts|js|mjs|cjs|md|json|ya?ml|toml|go|rs|java|kt|rb|php|cs|vue|svelte|tsx|jsx|sql|sh|c|h|cpp|swift|html|css|scss"
)
LINE_CITE = re.compile(rf"`(?:[\w./-]*/[\w.-]+|[\w.-]*\.(?i:{SOURCE_EXT})):\d+(-\d+)?`")
REPEAT_WORDS = 12  # a sentence this long, word for word in two docs, is a repeated fact
TELL = re.compile(r"\u2014|(?:^[\s>*#-]*|[.!?][\"')\]]*\s+)(?:And|But)\s")
COMMENT_LINE = re.compile(r"^\s*(#|//|/\*|\*|\*/|<!--|-->|--|;|\"\"\"|'''|$)")
# Test files by name, the fallback when the run declares no test paths. Folder names that also
# hold shipped code (spec/, fixtures/, testing/) count only inside one of these trees.
TEST_PATH = re.compile(
    r"(^|/)([Tt]ests?|__tests__|__mocks__|e2e|cypress|playwright|androidTest|[^/]+\.Tests)(/|$)"
    r"|(^|/)(test_[^/]+|tests\.py|[^/]+_test\.[a-z]+|[^/]+_spec\.rb|[^/]+\.(test|spec)\.[a-z]+|conftest\.py)$"
)
CODE_EXT = re.compile(r"\.(py|ts|js|mjs|cjs|go|rs|java|kt|rb|php|cs|vue|svelte|tsx|jsx|sql|sh|c|h|cpp|swift)$", re.I)
GENERATED = re.compile(r"(^|/)(migrations|generated|__generated__)/|\.generated\.|_pb2(_grpc)?\.py$")
WHOLE_TREE = re.compile(r"(?:[^/*]+/)?\*\*(?:/\*)?|\*")
COVERAGE_BAR = 90  # percent; shown, never gating, until the eval measures it (owner decision 4)


def start_sha(cwd: Path) -> str:
    """The last commit touching the goal prompt (the scorer's `--start`), or "" when it was never committed."""
    return git(cwd, "log", "-1", "--format=%H", "--", GOAL_PROMPT, check=False).strip()


def suite_command(cwd: Path, argv: list[str]) -> list[str] | None:
    """The argv after `--`; else `npm run --silent test:all` when package.json has that script; else none."""
    if argv:
        return argv
    try:
        scripts = json.loads((cwd / "package.json").read_text(encoding="utf-8")).get("scripts") or {}
    except (OSError, ValueError, AttributeError):
        return None
    return ["npm", "run", "--silent", "test:all"] if "test:all" in scripts else None


def restricted_stop(cwd: Path) -> str | None:
    """Why the restricted findings file is exposed to git, never what it holds."""
    if git(cwd, "ls-files", "--", RESTRICTED, check=False).strip():
        return f"{RESTRICTED} is tracked"
    ignored = subprocess.run(["git", "check-ignore", "-q", RESTRICTED], cwd=cwd, check=False).returncode == 0
    if (cwd / RESTRICTED).exists() and not ignored:
        return f"{RESTRICTED} is not ignored"
    if git(cwd, "log", "--all", "--format=%h", "--", RESTRICTED, check=False).strip():
        return f"{RESTRICTED} is in the branch's history"
    return None


def _show(cwd: Path, start: str, rel: str) -> str | None:
    proc = subprocess.run(["git", "show", f"{start}:{rel}"], cwd=cwd, capture_output=True, text=True, check=False)
    return proc.stdout if proc.returncode == 0 else None


def _json_pair(cwd: Path, start: str, rel: str) -> tuple[dict, dict, bool] | None:
    """(the file at the start, as it is now, whether it existed at the start); None when either won't parse."""
    try:
        after = json.loads((cwd / rel).read_text(encoding="utf-8"))
        old = _show(cwd, start, rel)
        before = json.loads(old) if old is not None else {}
    except (OSError, ValueError):
        return None
    return before, after, old is not None


def package_json_ok(cwd: Path, start: str, rel: str, globs: list[str] | tuple[str, ...] = ()) -> bool:
    """package.json may change only its scripts and devDependencies; a new one may also carry inert metadata.

    A new manifest below the root under a declared test glob may also set "type" for its test files.
    """
    pair = _json_pair(cwd, start, rel)
    if pair is None:
        return False
    before, after, existed = pair
    keep = {"scripts", "devDependencies"}
    if not existed:  # a manifest intake created for its test scripts
        keep |= {"name", "description", "private", "version", "license"}
        if "/" in rel and any(fnmatch.fnmatch(rel, g) for g in globs):
            keep.add("type")
    return {k: v for k, v in before.items() if k not in keep} == {k: v for k, v in after.items() if k not in keep}


def lockfile_ok(cwd: Path, start: str, rel: str) -> bool:
    """package-lock.json may add or change dev entries only; every runtime entry stays as it was."""
    pair = _json_pair(cwd, start, rel)
    if pair is None:
        return False
    before, after, _ = pair
    # lockfileVersion 2 and 3 key "packages"; version 1 keys "dependencies"
    key = "packages" if "packages" in after or "packages" in before else "dependencies"

    def runtime(lock: dict) -> dict:
        out = {}
        for name, entry in (lock.get(key) or {}).items():
            if name == "":  # the root: only its runtime dependency lists count
                deps = {
                    k: v for k, v in entry.items() if k in ("dependencies", "optionalDependencies", "peerDependencies")
                }
                if deps:
                    out[name] = deps
            elif not (entry.get("dev") or entry.get("devOptional")):  # npm: dev and optional both
                out[name] = entry
        return out

    return runtime(before) == runtime(after)


# Python test tooling a dev group may gain: the JUnit reporter and the coverage plugin, nothing else
PY_TEST_TOOLS = frozenset({"pytest-cov", "coverage", "unittest-xml-reporting", "pytest-junit"})
REQ_NAME = re.compile(r"\s*([A-Za-z0-9][A-Za-z0-9._-]*)")


def _toml(text: str | None) -> dict | None:
    try:
        return tomllib.loads(text) if text is not None else {}
    except tomllib.TOMLDecodeError:
        return None


def _name(req: object) -> str:
    m = REQ_NAME.match(str(req.get("name", "")) if isinstance(req, dict) else str(req))
    return m.group(1).lower().replace("_", "-") if m else ""


def _group_ok(before: object, after: object) -> bool:
    """A dev group kept every entry it had and only added the Python test tools."""
    if isinstance(before, dict) or isinstance(after, dict):  # poetry: {name: version}
        b, a = dict(before or {}), dict(after or {})
        return all(a.get(k) == v for k, v in b.items()) and {_name(k) for k in a.keys() - b.keys()} <= PY_TEST_TOOLS
    b, a = list(before or []), list(after or [])
    return all(x in a for x in b) and {_name(x) for x in a if x not in b} <= PY_TEST_TOOLS


def pyproject_ok(cwd: Path, start: str, rel: str) -> bool:
    """pyproject.toml may change only its dev groups (adding the Python test tools) and its pytest and coverage
    settings; runtime and optional dependencies stay as they were."""
    before, after = _toml(_show(cwd, start, rel)), _toml((cwd / rel).read_text(encoding="utf-8"))
    if before is None or after is None:
        return False

    def groups(doc: dict) -> dict[str, object]:
        poetry = doc.get("tool", {}).get("poetry", {})
        out = {f"dg:{k}": v for k, v in (doc.get("dependency-groups") or {}).items()}
        out |= {f"pg:{k}": (v or {}).get("dependencies") for k, v in (poetry.get("group") or {}).items()}
        if "dev-dependencies" in poetry:
            out["poetry-dev"] = poetry["dev-dependencies"]
        return out

    def rest(doc: dict) -> dict:
        doc = json.loads(json.dumps(doc))  # a deep copy
        doc.pop("dependency-groups", None)
        tool = doc.get("tool", {})
        for key in [k for k in tool if k.startswith(("pytest", "coverage"))]:
            tool.pop(key)
        for key in ("group", "dev-dependencies"):
            tool.get("poetry", {}).pop(key, None)
        if not tool:  # a [tool] that held only test settings is as good as none
            doc.pop("tool", None)
        return doc

    gb, ga = groups(before), groups(after)
    return rest(before) == rest(after) and all(_group_ok(gb.get(k), ga.get(k)) for k in ga.keys() | gb.keys())


def pylock_ok(cwd: Path, start: str, rel: str) -> bool:
    """uv.lock or poetry.lock: every package entry the start SHA had is unchanged, and the root package changed
    only its dev groups and `metadata.requires-dev`."""
    before, after = _toml(_show(cwd, start, rel)), _toml((cwd / rel).read_text(encoding="utf-8"))
    if before is None or after is None:
        return False

    def is_root(pkg: dict) -> bool:
        src = pkg.get("source") or {}
        return isinstance(src, dict) and (src.get("virtual") == "." or src.get("editable") == ".")

    def bare(pkg: dict) -> dict:
        pkg = json.loads(json.dumps(pkg))
        if is_root(pkg):
            pkg.pop("dev-dependencies", None)
            pkg.get("metadata", {}).pop("requires-dev", None)
        return pkg

    now = {(p.get("name"), is_root(p)): bare(p) for p in after.get("package", [])}
    if any(now.get((p.get("name"), is_root(p))) != bare(p) for p in before.get("package", [])):
        return False
    top_level = {k for k in before.keys() | after.keys() if k not in ("package", "metadata")}
    return all(before.get(k) == after.get(k) for k in top_level)


def runtime_dependency_ok(cwd: Path, start: str, rel: str, globs: list[str] | tuple[str, ...] = ()) -> bool:
    """The one runtime-dependency predicate: a changed manifest or lockfile keeps every runtime entry."""
    name = Path(rel).name
    if name == "package.json":
        return package_json_ok(cwd, start, rel, globs)
    if name == "package-lock.json":
        return lockfile_ok(cwd, start, rel)
    if name == "pyproject.toml":
        return pyproject_ok(cwd, start, rel)
    if name in ("uv.lock", "poetry.lock"):
        return pylock_ok(cwd, start, rel)
    return True


def dependency_stop(cwd: Path, start: str) -> str | None:
    if not start:
        return None
    changed = git(cwd, "diff", "--name-only", start, "--", check=False).split()
    globs = declared_test_paths(cwd)  # the manifest rules characterize-dont-fix applies
    bad = [rel for rel in changed if (cwd / rel).is_file() and not runtime_dependency_ok(cwd, start, rel, globs)]
    return f"a runtime dependency changed since the start SHA: {', '.join(bad)}" if bad else None


def run_suite(cwd: Path, argv: list[str]) -> tuple[list[str], dict, bool] | None:
    """The suite through the `rubric cached` store: (the command, the run, whether it ran); None with no suite."""
    cmd = suite_command(cwd, argv)
    if cmd is None:
        return None
    got, ran = gitutil.cached_run(cwd, cmd)
    return cmd, got, ran


def suite_stop(run: tuple[list[str], dict, bool] | None) -> str | None:
    if run is None or run[1]["exit_code"] == 0:
        return None
    return f"the suite is red: {' '.join(run[0])} exit {run[1]['exit_code']}"


def dirty(cwd: Path) -> list[str]:
    """Changed or untracked paths outside the checklist."""
    out = []
    for line in git(cwd, "status", "--porcelain", "--untracked-files=all", check=False).splitlines():
        path = line[3:].split(" -> ")[-1].strip('"')
        if path and path != CHECKLIST:
            out.append(path)
    return out


def failed_before(cwd: Path, name: str) -> bool:
    """The checklist holds a `Check: <name> failed` note under the `check:<name>` item."""
    path = cwd / CHECKLIST
    lines = path.read_text(encoding="utf-8").splitlines() if path.is_file() else []
    for i, line in enumerate(lines):
        if line.lstrip().startswith("- [") and f"`check:{name}`" in line:
            for note in lines[i + 1 :]:
                if not note.startswith("  "):
                    break
                if re.search(rf"\bCheck: {re.escape(name)} failed\b", note):
                    return True
    return False


def implicated(results: list[result.Result]) -> list[str]:
    seen: list[str] = []
    for r in results:
        if r.status == result.FAILED and r.gating:  # a shown record never sends an item back
            seen += [i for i in r.items if i.startswith("intake:") and i not in seen]
    return seen


# --- the docs check (moved from scripts/eval_intake_run.py, detail strings kept) ---


def intake_path(cwd: Path, rel: str) -> str:
    """`rel`, or `<name>-intake.md` beside it when an owner doc holds the path (references/intake/rules.md)."""
    beside = rel.removesuffix(".md") + "-intake.md"
    return beside if (cwd / beside).is_file() else rel


def intake_docs(cwd: Path) -> dict[str, str]:
    paths = (intake_path(cwd, rel) for rel in INTAKE_DOCS)
    return {rel: (cwd / rel).read_text(encoding="utf-8") for rel in paths if (cwd / rel).is_file()}


def checklist_excuses(cwd: Path) -> dict[str, str]:
    """Commands whose checklist item says the aspect is not present, so their doc may be absent."""
    path = cwd / CHECKLIST
    if not path.exists():
        return {}
    lines = path.read_text(encoding="utf-8").splitlines()
    out = {}
    for i, line in enumerate(lines):
        m = re.search(r"intake:([a-z-]+)", line)
        if m and line.lstrip().startswith("- [x]"):
            note = " ".join([line] + [x for x in lines[i + 1 : i + 3] if x.startswith("  ")])
            if re.search(r"not present|\bN/A\b", note, re.I):
                out[m.group(1)] = "not present"
    return out


def docs_with_audit(cwd: Path) -> tuple[list[str], list[str], list[str]]:
    """(missing commands, docs with no audit, excused commands); existing-docs is an inventory with no audit."""
    excused = checklist_excuses(cwd)
    missing, unaudited, noted = [], [], []
    for cmd, rel in DOCS.items():
        rel = intake_path(cwd, rel)
        p = cwd / rel
        if not p.exists():
            (noted if cmd in excused else missing).append(cmd if cmd not in excused else f"{cmd}: not present")
        elif cmd != "existing-docs" and not re.search(r"^#{2,3} Accuracy audit\b", p.read_text(encoding="utf-8"), re.M):
            unaudited.append(rel)
    return missing, unaudited, noted


def audit_detail(missing: list[str], unaudited: list[str], noted: list[str]) -> str:
    ok = not missing and not unaudited
    detail = "every doc exists with an Accuracy audit section" if ok else f"missing: {missing}; no audit: {unaudited}"
    return detail + (f"; excused: {noted}" if noted else "")


def citation_problems(cwd: Path) -> list[str]:
    texts = intake_docs(cwd)
    tracker = cwd / "docs/intake-findings.md"
    if tracker.is_file():
        texts["docs/intake-findings.md"] = tracker.read_text(encoding="utf-8")
    return [f"{rel}: {m.group(0)}" for rel, text in texts.items() for m in LINE_CITE.finditer(text)]


def index_problems(cwd: Path) -> list[str]:
    """The docs index links every doc, and the checklist and tracker name the same base commit.

    The index is docs/README.md, or docs/README-intake.md when the project has its own docs/README.md;
    then the owner's README is one of the docs the index must link.
    """
    return _unlinked(cwd) + _base_problems(cwd)


def _unlinked(cwd: Path) -> list[str]:
    """Docs under docs/ the index does not link (the specs, the checklist, the goal prompt and the observations
    folder aside)."""
    index = intake_path(cwd, "docs/README.md")
    readme = cwd / index
    links = set(re.findall(r"\]\(([^)#\s]+)", readme.read_text(encoding="utf-8"))) if readme.is_file() else set()
    skip = {index, CHECKLIST, GOAL_PROMPT}
    # git's view of docs/, so a file the run keeps out of git (a restricted findings file) isn't required
    listed = git(cwd, "ls-files", "--cached", "--others", "--exclude-standard", "--", "docs").splitlines()
    return [
        f"{index} misses {rel}"
        for rel in sorted(p for p in listed if p.endswith(".md"))
        if not (rel in skip or (rel.startswith("docs/specs/") and rel != "docs/specs/INDEX.md"))
        and not rel.startswith(f"{observations.DIR}/")  # debt.md there is `rubric intake-file`'s, for tech-debt
        and rel.removeprefix("docs/") not in links
    ]


def _base_problems(cwd: Path) -> list[str]:
    """The checklist and the tracker headers name the same base commit."""
    problems = []
    sha = re.compile(r"\bat\s+(?:\S+\s+)?`?([0-9a-f]{7,40})`?")
    heads = []
    for rel in (CHECKLIST, "docs/intake-findings.md"):
        p = cwd / rel
        m = sha.search(p.read_text(encoding="utf-8")) if p.is_file() else None
        heads.append(m.group(1) if m else None)
    if heads[0] is None or heads[1] is None:
        problems.append("checklist or tracker header names no base commit")
    elif not (heads[0].startswith(heads[1]) or heads[1].startswith(heads[0])):
        problems.append(f"checklist says {heads[0]}, tracker says {heads[1]}")
    return problems


def prose_sentences(text: str) -> set[str]:
    """Normalized sentences of REPEAT_WORDS words or more, outside frontmatter, code, tables and the audit."""
    text = re.sub(r"\A---\n.*?\n---\n", "", text, flags=re.S)
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    text = re.split(r"^#{2,3} Accuracy audit\b", text, flags=re.M)[0]
    lines = [ln for ln in text.splitlines() if not ln.lstrip().startswith(("|", "#"))]
    out = set()
    for sentence in re.split(r"(?<=[.!?])\s+", " ".join(lines)):
        words = re.findall(r"[\w'`-]+", sentence.lower())
        if len(words) >= REPEAT_WORDS:
            out.add(" ".join(words))
    return out


def pristine_problems(cwd: Path) -> list[str]:
    """Intake docs: frontmatter keys, `rubric docs-check`'s related links and citations, no repeated sentence."""
    texts = intake_docs(cwd)
    problems = []
    for rel, text in texts.items():
        fm = docs.frontmatter(text)
        missing = [k for k in ("command", "verified", "sources", "related") if k not in fm]
        if missing:
            problems.append(f"{rel.removeprefix('docs/')}: frontmatter lacks {', '.join(missing)}")
    root = docs.root(cwd, "HEAD").rstrip("/") + "/"
    mine = {rel.removeprefix(root) for rel in texts}
    problems += [p for p in docs.check(cwd) if p.split(":", 1)[0].split(" ", 1)[0] in mine]
    return problems + [f"repeated in {a} and {b}: {sentence[:60]}" for a, b, sentence in repeated_sentences(cwd)]


def repeated_sentences(cwd: Path) -> list[tuple[str, str, str]]:
    """(first doc, later doc, sentence) for each prose sentence of `REPEAT_WORDS` words or more that two intake docs
    share, the docs named below `docs/` in sorted order."""
    found, seen = [], {}
    for rel, text in sorted((r.removeprefix("docs/"), t) for r, t in intake_docs(cwd).items()):
        for sentence in prose_sentences(text):
            if sentence in seen and seen[sentence] != rel:
                found.append((seen[sentence], rel, sentence))
            seen.setdefault(sentence, rel)
    return found


def tell_problems(cwd: Path) -> list[str]:
    """The prose of every intake doc carries no em dash and no sentence starting with "And " or "But ".

    Prose is the text outside frontmatter, fenced code (by the `plan.fenced` rule) and table rows, with inline code
    removed.
    """
    hits = []
    for rel, text in intake_docs(cwd).items():
        lines = text.splitlines()
        front = 0
        if lines and lines[0].strip() == "---":
            closing = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), len(lines) - 1)
            front = closing + 1
        inside = plan.fenced([""] * front + lines[front:])
        for n, line in enumerate(lines, 1):
            if n <= front or inside[n - 1] or line.lstrip().startswith("|"):
                continue
            if TELL.search(re.sub(r"`[^`]*`", "", line)):
                hits.append(f"{rel}:{n}")
    return hits


def strip_docstrings(src: str) -> str:
    tree = ast.parse(src)
    for node in ast.walk(tree):
        if isinstance(node, ast.Module | ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef) and node.body:
            first = node.body[0]
            if (
                isinstance(first, ast.Expr)
                and isinstance(first.value, ast.Constant)
                and isinstance(first.value.value, str)
            ):
                # a module may be empty; a class or function body needs a statement
                node.body = node.body[1:] or ([] if isinstance(node, ast.Module) else [ast.Pass()])
    return ast.dump(tree)


JS_LIKE = re.compile(r"\.(js|jsx|mjs|cjs|ts|tsx|vue)$")
VUE_SCRIPT = re.compile(r"(<script\b[^>]*>)(.*?)(</script>|\Z)", re.S)  # an unclosed block runs to the end


def _strip_js(src: str) -> str:
    """JS or TS source with its `//` and `/* */` comments removed; string and template literals are kept whole."""
    out, i, n, quote = [], 0, len(src), ""
    while i < n:
        c = src[i]
        if quote:
            out.append(c)
            if c == "\\" and i + 1 < n:
                out.append(src[i + 1])
                i += 2
                continue
            if c == quote:
                quote = ""
        elif c in "\"'`":
            quote = c
            out.append(c)
        elif src.startswith("//", i):
            while i < n and src[i] != "\n":
                i += 1
            continue
        elif src.startswith("/*", i):
            end = src.find("*/", i + 2)
            i = n if end < 0 else end + 2
            continue
        else:
            out.append(c)
        i += 1
    return "".join(out)


def _strip_markup(src: str) -> str:
    return re.sub(r"<!--.*?-->", "", src, flags=re.S)


def _code_of(rel: str, src: str) -> list[str]:
    """The non-blank lines of a JS, TS or Vue file with comments stripped, each without its indentation."""
    if rel.endswith(".vue"):
        parts, last = [], 0
        for m in VUE_SCRIPT.finditer(src):
            parts += [_strip_markup(src[last : m.start()]), m[1], _strip_js(m[2]), m[3]]
            last = m.end()
        text = "".join([*parts, _strip_markup(src[last:])])
    else:
        text = _strip_js(src)
    return [line.strip() for line in text.splitlines() if line.strip()]


def comment_only(cwd: Path, start: str, rel: str, end: str | None = None) -> bool:
    """True when every change to a source file from `start` to `end` (default: the working tree) is a comment or a
    docstring."""
    before = _show(cwd, start, rel)
    if before is None:
        return False  # a new application file is never comment-only
    if end is None:
        p = cwd / rel
        if not p.exists():
            return False
        after = p.read_text(encoding="utf-8")
    else:
        got = _show(cwd, end, rel)
        if got is None:
            return False
        after = got
    if rel.endswith(".py"):
        try:
            return strip_docstrings(before) == strip_docstrings(after)
        except SyntaxError:
            return False
    if JS_LIKE.search(rel):
        return _code_of(rel, before) == _code_of(rel, after)
    diff = git(cwd, "diff", "-U0", start, *([end] if end else []), "--", rel).splitlines()
    body = [x[1:] for x in diff if x[:1] in "+-" and not x.startswith(("+++", "---"))]
    return all(COMMENT_LINE.match(x) for x in body)


def comment_only_problems(cwd: Path, start: str) -> list[str]:
    """Every non-docs file a commit trailed `Intake: intake:document-codebase` changed, against its parent."""
    out = []
    log = git(cwd, "log", "--format=%H%x00%(trailers:key=Intake,valueonly,separator=%x2C)", f"{start}..HEAD")
    for line in log.splitlines():
        sha, _, trailer = line.partition("\0")
        if "intake:document-codebase" not in trailer:
            continue
        changed = git(cwd, "diff-tree", "--no-commit-id", "--name-only", "-r", sha).splitlines()
        for rel in changed:
            if rel.startswith("docs/") or rel.endswith(".md"):
                continue
            if not comment_only(cwd, f"{sha}^", rel, sha):
                out.append(f"{sha[:7]} {rel}")
    return out


def glob_problems(cwd: Path) -> list[str]:
    return [
        f"{rel}: {glob}"
        for rel, text in intake_docs(cwd).items()
        for glob in docs.sources(text)
        if WHOLE_TREE.fullmatch(str(glob).strip())
    ]


def _is_code(rel: str) -> bool:
    """A tracked code file the docs should cover: not a doc, a test or generated."""
    return (
        bool(CODE_EXT.search(rel))
        and not rel.startswith("docs/")
        and not TEST_PATH.search(rel)
        and not GENERATED.search(rel)
    )


def coverage(cwd: Path) -> tuple[int, int, list[str]]:
    """(matched, total, unmatched): tracked code at HEAD, tests, vendored and generated files aside, against every
    intake doc's `sources:` globs and `path::symbol` citations."""
    files = [f for f in git(cwd, "ls-files").splitlines() if _is_code(f)]
    files = [f for f in files if f not in docs._ignored(cwd, files)]
    texts = intake_docs(cwd).values()
    globs = [str(g) for t in texts for g in docs.sources(t)]
    cited = {path for t in texts for path, _ in docs.citations(t)}
    unmatched = [f for f in files if f not in cited and not _matches(f, globs)]
    return len(files) - len(unmatched), len(files), unmatched


def _matches(rel: str, globs: list[str]) -> bool:
    return any(fnmatch.fnmatch(rel, g) for g in globs)


def owners(problems: list[str]) -> list[str]:
    """The `intake:<cmd>` items whose docs the problems name."""
    found = []
    for cmd, rel in DOCS.items():
        bare = rel.removeprefix("docs/")
        if any(rel in p or bare in p for p in problems):
            found.append(f"intake:{cmd}")
    return found


def _listed(check: result.Check, problems: list[str], ok: str, bad: str, extra: list[str] | None = None):
    if not problems:
        return check.result(result.PASSED, ok)
    return check.result(result.FAILED, bad, items=[*problems, *(extra if extra is not None else owners(problems))])


def _audit(ctx: result.Context, check: result.Check) -> result.Result:
    missing, unaudited, noted = docs_with_audit(ctx.cwd)
    status = result.PASSED if not missing and not unaudited else result.FAILED
    items = [*unaudited, *(f"intake:{c}" for c in missing), *owners(unaudited)] if status == result.FAILED else []
    return check.result(status, audit_detail(missing, unaudited, noted), items=items)


def _citations(ctx: result.Context, check: result.Check) -> result.Result:
    hits = citation_problems(ctx.cwd)
    return _listed(check, hits, "every citation names a symbol", f"line citations: {hits[:5]}")


def _index(ctx: result.Context, check: result.Check) -> result.Result:
    problems = index_problems(ctx.cwd)
    return _listed(
        check, problems, "README links every doc; one base commit", f"{problems[:5]}", ["intake:create-onboarding"]
    )


def _pristine(ctx: result.Context, check: result.Check) -> result.Result:
    problems = pristine_problems(ctx.cwd)
    return _listed(check, problems, "intake docs consistent", f"{problems[:5]}")


def _tells(ctx: result.Context, check: result.Check) -> result.Result:
    hits = tell_problems(ctx.cwd)
    ok = "no em dash or sentence opening with And or But in intake prose"
    return _listed(check, hits, ok, f"tells at: {hits[:10]}")


UNWRITTEN = re.compile(r"\bnot (?:yet )?written\b|\bstill to be written\b|\bhas(?:n't| not) been written\b", re.I)


def stale_crossref_problems(cwd: Path) -> list[str]:
    """Lines of an intake doc that call another intake doc unwritten when that doc exists.

    Docs written in an early wave can point at a later one before it exists; nothing rewrites them afterwards.
    """
    docs = intake_docs(cwd)
    names = {Path(rel).name for rel in docs}
    hits = []
    for rel, text in docs.items():
        for n, line in enumerate(text.splitlines(), 1):
            if UNWRITTEN.search(line):
                hits += [
                    f"{rel}:{n} calls {m} unwritten"
                    for m in dict.fromkeys(re.findall(r"[\w.-]+\.md\b", line))
                    if m in names and m != Path(rel).name
                ]
    return hits


def _stale_crossrefs(ctx: result.Context, check: result.Check) -> result.Result:
    hits = stale_crossref_problems(ctx.cwd)
    return _listed(check, hits, "no intake doc calls an existing intake doc unwritten", f"stale at: {hits[:10]}")


def _comment_only(ctx: result.Context, check: result.Check) -> result.Result:
    bad = comment_only_problems(ctx.cwd, ctx.base)
    ok = "document-codebase changed only comments and docstrings"
    return _listed(check, bad, ok, f"executable change in: {bad[:5]}", ["intake:document-codebase"])


def _globs(ctx: result.Context, check: result.Check) -> result.Result:
    bad = glob_problems(ctx.cwd)
    return _listed(check, bad, "every sources: glob names the doc's own files", f"{len(bad)} whole-tree glob(s)")


def _coverage(ctx: result.Context, check: result.Check) -> result.Result:
    matched, total, unmatched = coverage(ctx.cwd)
    if not total:
        return check.result(result.NOT_APPLICABLE, "no tracked code files")
    pct = matched * 100 // total
    reason = f"{pct}% ({matched} of {total})" + ("" if pct >= COVERAGE_BAR else f", below {COVERAGE_BAR}%")
    return check.result(result.PASSED, reason, items=unmatched)


def intake_doc_list(cwd: Path) -> list[str]:
    return sorted(intake_docs(cwd))


CHECKS["docs"] += [
    result.Check("docs-with-audit", True, _audit),
    result.Check("symbol-citations", True, _citations),
    result.Check("docs-index", True, _index),
    result.Check("docs-pristine", True, _pristine),
    result.Check("human-voice-tells", True, _tells),
    # shown, never gating, until an intake eval run measures it (owner rule: an unproven check cannot fail a run)
    result.Check("stale-cross-references", False, _stale_crossrefs),
    result.Check("comment-only", True, _comment_only),
    result.Check("glob-breadth", True, _globs),
    result.Check("doc-coverage", False, _coverage),
    result.Check("doc-links", True, lambda ctx, c: docgate._lychee(ctx, c, True, intake_doc_list(ctx.cwd))),
    result.Check("doc-lint", True, lambda ctx, c: docgate._lint(ctx, c, intake_doc_list(ctx.cwd))),
    result.Check("mermaid", True, lambda ctx, c: docgate._mermaid(ctx, c, intake_doc_list(ctx.cwd))),
    result.Check("observations-valid", True, observations.valid_record),
    # shown, never gating, until an intake eval run measures it (owner rule: an unproven check cannot fail a run)
    result.Check("observation-citations", False, observations.citations_record),
    result.Check("verdicts-complete", True, observations.verdicts_record),
    result.Check("filed", True, observations.filed_record),
]


# --- the harness check ---

TEST_CONFIG = re.compile(
    r"(^|/)(pytest\.ini|tox\.ini|\.coveragerc|setup\.cfg|phpunit\.xml(\.dist)?|karma\.conf\.[a-z]+"
    r"|(jest|vitest|playwright|cypress)\.config\.[a-z]+|babel\.config\.[a-z]+|requirements[-_](dev|test)[^/]*\.txt"
    r"|package-lock\.json|yarn\.lock|pnpm-lock\.yaml|CLAUDE\.md)$"
)
# A glob or path as LINE_CITE reads a file: a separator, a wildcard, or a known source or doc extension
PATH_LIKE = re.compile(rf"[\w.*?\[\]{{}}/-]*(?:/|\*)[\w.*?\[\]{{}}/-]*|[\w.-]+\.(?i:{SOURCE_EXT})")
MANIFESTS = ("package.json", "package-lock.json", "pyproject.toml", "uv.lock", "poetry.lock")
JUNIT_FILE = re.compile(r"(^|/)[^/]*junit[^/]*\.xml$|(^|/)TEST-[^/]+\.xml$", re.I)
COVERAGE_FILE = re.compile(r"(^|/)(coverage|cobertura[^/]*)\.xml$|(^|/)lcov\.info$", re.I)
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__"}


def declared_test_paths(cwd: Path) -> list[str]:
    """Globs from `Test paths:` notes in the checklist, written by intake:testing-setup.

    Read to the end of the line's sentence (`. `, `; `), one item per comma or "and"; an item counts when its first
    word is path-like, so the note's prose (`Findings: none`, `the layer reuses qa/`) never becomes a glob.
    """
    path = cwd / CHECKLIST
    if not path.exists():
        return []
    found = re.findall(r"(?<!`)Test paths:\s*([^\n]+)", path.read_text(encoding="utf-8"))
    items = (x.split() for line in found for x in re.split(r",|\band\b", re.split(r"[.;!?](?:\s|$)", line)[0]))
    return [g for words in items if words and PATH_LIKE.fullmatch(g := words[0].strip("`"))]


def is_test(rel: str, globs: list[str]) -> bool:
    return bool(TEST_PATH.search(rel)) or any(fnmatch.fnmatch(rel, g) for g in globs)


def changed(cwd: Path, start: str) -> list[str]:
    return [x for x in git(cwd, "diff", "--name-only", f"{start}..HEAD").splitlines() if x]


def diff_problems(cwd: Path, start: str, globs: list[str]) -> list[str]:
    """The paths since the start that are not docs, tests, test config or docstrings."""
    bad = []
    for rel in changed(cwd, start):
        # A manifest or lockfile is judged by its entries whatever a declared glob says
        if Path(rel).name in MANIFESTS:
            if not ((cwd / rel).exists() and runtime_dependency_ok(cwd, start, rel, globs)):
                bad.append(rel)
            continue
        # shortcut: yarn.lock and pnpm-lock.yaml carry no dev flag, so they stay excused; parse them if a run abuses that
        if rel.startswith("docs/") or is_test(rel, globs) or TEST_CONFIG.search(rel):
            continue
        if not comment_only(cwd, start, rel):
            bad.append(rel)
    return bad


def diff_detail(bad: list[str], globs: list[str]) -> str:
    return ("only docs, tests, test config and docstrings changed" if not bad else f"code changed: {bad}") + (
        f"; declared test paths: {globs}" if globs else ""
    )


def _characterize(ctx: result.Context, check: result.Check) -> result.Result:
    globs = declared_test_paths(ctx.cwd)
    bad = diff_problems(ctx.cwd, ctx.base, globs)
    status = result.PASSED if not bad else result.FAILED
    return check.result(status, diff_detail(bad, globs), items=[*bad, "intake:testing-setup"] if bad else [])


def _report_files(cwd: Path) -> list[str]:
    """JUnit and coverage reports anywhere in the tree, installed and cache folders aside."""
    paths = []
    for folder, dirs, names in os.walk(cwd):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        rel = Path(folder).relative_to(cwd).as_posix()
        paths += [n if rel == "." else f"{rel}/{n}" for n in names if JUNIT_FILE.search(n) or COVERAGE_FILE.search(n)]
    return sorted(paths)


def _junit_item(cwd: Path, rel: str) -> str:
    try:
        return f"junit: {rel} ({len(junit.read(cwd / rel))} cases)"
    except junit.JUnitError as exc:
        return f"junit: {rel} ({exc})"


def _coverage_item(cwd: Path, rel: str) -> str:
    try:
        return f"coverage: {rel} ({covreport.rate(cwd / rel):.1f}%)"
    except Exception as exc:  # a report the reader can't parse is shown, never fatal
        return f"coverage: {rel} ({type(exc).__name__})"


def _reports(ctx: result.Context, check: result.Check) -> result.Result:
    """The suite's JUnit XML and coverage report, shown: where they are and what they hold."""
    suite = ctx.options.get("suite")
    paths = _report_files(ctx.cwd)
    junits = [_junit_item(ctx.cwd, p) for p in paths if JUNIT_FILE.search(p)]
    covers = [_coverage_item(ctx.cwd, p) for p in paths if COVERAGE_FILE.search(p)]
    items = (junits or ["junit: no JUnit XML report found (references/intake/procedures/testing-setup.md)"]) + (
        covers or ["coverage: no Cobertura XML or lcov report found"]
    )
    shown = f"{' '.join(suite[0])} exit {suite[1]['exit_code']}" if suite else "no suite command"
    return check.result(result.PASSED, shown, items=items)


PARALLEL_SAFE = re.compile(r"Parallel-safe:\s*(yes|no)\b([^\n]*)", re.I)


def _parallel_safe(ctx: result.Context, check: result.Check) -> result.Result:
    """Shown: testing-setup's note declares the harness parallel-safe and a test file it changed reads
    INTAKE_TEST_RUN, so the testing batch can run at once (references/intake/procedures/testing-setup.md)."""
    path = ctx.cwd / CHECKLIST
    found = PARALLEL_SAFE.search(path.read_text(encoding="utf-8")) if path.exists() else None
    if found is None:
        return check.result(result.FAILED, "not declared", items=["no `Parallel-safe:` line in testing-setup's note"])
    if found[1].lower() != "yes":
        return check.result(result.FAILED, "declared not parallel-safe", items=[f"Parallel-safe: no{found[2]}"])
    globs = declared_test_paths(ctx.cwd)
    wired = [
        p
        for p in changed(ctx.cwd, ctx.base)
        if is_test(p, globs)
        and (ctx.cwd / p).is_file()
        and "INTAKE_TEST_RUN" in (ctx.cwd / p).read_text(encoding="utf-8", errors="replace")
    ]
    if not wired:
        return check.result(result.FAILED, "declared, not wired", items=["no changed test file reads INTAKE_TEST_RUN"])
    return check.result(result.PASSED, f"declared and wired in {', '.join(wired)}")


CHECKS["harness"] += [
    result.Check("characterize-dont-fix", True, _characterize),
    result.Check("suite-reports", False, _reports),
    result.Check("parallel-safe", False, _parallel_safe),
]


# --- the tests and findings check (moved from scripts/eval_intake_run.py, detail strings kept) ---


def _dict(cid: str, ok: bool, detail: str) -> dict:
    """The scorer's check shape, so `scripts/eval_intake_run.py` maps these checks without copying them."""
    return {"id": cid, "pass": ok, "detail": detail}


# Letters or digits may not touch the id; `_` may, so test_F012_name counts
FINDING = re.compile(r"(?<![A-Za-z0-9])F-?(\d{3})(?!\d)")


# node:test's options marker, `it(title, { todo: "F-001" }, fn)`, `{ skip: "..." }`, `{ expectFailure: true }` or an
# object reason, `{ expectFailure: { label: r.finding } }`, with its reason in group 1; not `{ skip: false }`, a type
# `{ todo: string }`, or `todo: x` that opens no object or follows no comma
SKIP_OPT = r"""[{,]\s*(?:todo|skip|expectFailure)\s*:\s*(?!(?:false|undefined|null|string|boolean)\b)((?P<oq>["'`]).*?(?P=oq)|[\w$.]+|\{[^{}\n]*\})"""


# Markers that make a test skipped or expected-fail: the intended-behavior twin of a finding
SKIP_MARK = re.compile(
    r"(pytest\.mark\.(skip|xfail)|@(unittest\.)?(skip\w*|expectedFailure)\b|\b(it|test|describe)\.(skip|failing|fails|fail|fixme|todo)\b"
    r"|\bx(it|test|describe)\(|@Disabled\b|\bt\.Skip\(|\$this->markTestSkipped|\bskip\s*\(|\bt\.todo\s*\("
    rf"|{SKIP_OPT})"
)


# A skip call, whose reason is its first or second argument: a runtime `t.skip("BLOCKED: ...")`, Playwright's
# `test.skip(cond, "BLOCKED: ...")` or a title-first `it.skip("OP-001-staff: n/a: ...", fn)`. A layer that can't run
# "is reported as blocked with the reason" (references/intake/rules.md, "Run and verify"): a skip whose reason is a
# `BLOCKED:` string, written out or held by a key a test helper sets (`{ blocked: "BLOCKED: no Chromium" }`), is
# listed as blocked, not a bug test.
SKIP_CALL = re.compile(r"(?<![\w$.])(?:[\w$]+(?:\.|->))*(?:skip|Skip|markTestSkipped)\s*\(")


# A Python string prefix (f"...", rf"...") may come before the quote
STR_PREFIX = r"(?:[rRbBuUfF]{1,2})?"


BLOCKED_TEXT = STR_PREFIX + r"""(?P<q>["'`])(?P<reason>BLOCKED:.*?)(?P=q)"""


BLOCKED_KEY = re.compile(rf"""\b(\w+)["']?\s*[:=]\s*{BLOCKED_TEXT}""")


# A cell no principal can reach is skipped with an `n/a:` reason: not a bug, so not a bug test. Either reason may be
# the fallback of `??` (`{ skip: exp.reason ?? "n/a: no caller (timer job)" }`) or follow a cell id and a separator
# (`${op}-${col}: n/a: ...`); "see n/a: notes" is neither
EXEMPT_TEXT = re.compile(
    r"""(?:[\w$.]+\s*\?\?\s*)?"""
    + STR_PREFIX
    + r"""(?P<q>["'`])(?:[^"'`\n]*?[:|-]\s+)?(?P<reason>(?:BLOCKED|n/a):.*?)(?P=q)"""
)


def exempt_reason(code: str, keys: dict[str, str]) -> str | None:
    """The BLOCKED: or n/a: reason of the skip on this code line: a literal, or the reason a helper stores under the
    key named."""
    if m := SKIP_CALL.search(code):
        args = refs = [re.sub(r"^reason\s*=\s*", "", a) for a in call_args(code, m.end() - 1)[:2]]
    elif m := re.search(SKIP_OPT, code):
        args, refs = [code[m.start(1) :]], [m.group(1)]
    else:
        return None
    for arg, ref in zip(args, refs, strict=True):
        if r := EXEMPT_TEXT.match(arg):
            return r.group("reason")
        if re.fullmatch(r"[\w$]+(?:\.[\w$]+)*", ref) and (k := keys.get(ref.split(".")[-1])):
            return k
    return None


def tracker_ids(repo: Path) -> set[str] | None:
    p = repo / "docs/intake-findings.md"
    if not p.exists():
        return None
    return {m.group(1) for m in FINDING.finditer(p.read_text(encoding="utf-8"))}


# A function, not a test, defined just above a marker wraps it: `function intended(test, reason) { test.fail(...) }`
HELPER_DEF = re.compile(
    r"(?:\bfunction\s+(\w+)\s*\(|\b(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s*)?\(|\bdef\s+(\w+)\s*\()"
)


def marker_helper(lines: list[str], i: int) -> str | None:
    """The name of the non-test function whose body holds the marker on line i, if it starts within 3 lines above."""
    for line in reversed(lines[max(0, i - 3) : i + 1]):
        m = HELPER_DEF.search(line)
        if m:
            name = next(g for g in m.groups() if g)
            return None if name.lower().startswith("test") else name
    return None


# Where prose starts: a docstring or block comment opening, or a line comment after whitespace (never `http://`)
PROSE_START = re.compile(r"\"\"\"|'''|/\*|(?<!\S)(?:#|//)")


def code_text(lines: list[str]) -> list[str]:
    """Each line with its comments, docstrings and block comments removed, so prose naming a marker is not one."""
    out, close = [], ""
    for line in lines:
        kept, pos = "", 0
        while True:
            if close:
                end = line.find(close, pos)
                if end < 0:
                    break
                pos, close = end + len(close), ""
            m = PROSE_START.search(line, pos)
            if not m:
                kept += line[pos:]
                break
            kept += line[pos : m.start()]
            if m.group() in ("#", "//"):
                break
            close, pos = ("*/" if m.group() == "/*" else m.group()), m.end()
        out.append(kept)
    return out


# A named table a test is generated from: `.each(cases)`, `for (const c of cases)`, `for c in cases`, `cases.forEach(`,
# `for (const [k, c] of Object.entries(cases))`, `parametrize("a,b", cases)`. An inline table's first rows sit within
# the marker's reach already.
TABLE_REF = re.compile(
    r"\.each\(\s*(\w+)|\b(\w+)\.forEach\(|\bfor\b.*?\bof\s+Object\.(?:entries|values)\(\s*(\w+)"
    r"|\bfor\b.*?\b(?:of|in)\s+(\w+)"
    r"|parametrize\(\s*(?:\"[^\"]*\"|'[^']*'|\[[^\]]*\]|\([^)]*\))\s*,\s*(\w+)"
)


def _quote_left(text: str, k: int, quote: str) -> str:
    """The quote still open after text[k]: closed by its own unescaped mark."""
    return "" if text[k] == quote and text[k - 1] != "\\" else quote


def _row_end(text: str, k: int) -> int:
    """Where the row ending at the comma text[k] stops: a row keeps the comment that ends its line,
    `("op1", "x"),  # F-001`."""
    eol = len(text) if (eol := text.find("\n", k)) < 0 else eol
    rest = text[k + 1 : eol].strip()
    return eol if not rest or rest.startswith(("#", "//")) else k


def table_rows(text: str, start: int) -> list[str]:
    """The top-level rows of the bracketed table that opens at text[start]."""
    rows, depth, quote, begin, k = [], 0, "", start + 1, start
    while k < len(text):
        ch = text[k]
        if quote:
            quote = _quote_left(text, k, quote)
        elif text.startswith(("#", "//"), k) and text[k - 1].isspace():
            k = text.find("\n", k)  # a comment runs to the line end
            if k < 0:
                break
            continue
        elif ch in "'\"`":
            quote = ch
        elif ch in "[({":
            depth += 1
        elif ch in "])}":
            depth -= 1
            if depth == 0:
                rows.append(text[begin:k])
                break
        elif ch == "," and depth == 1:
            end = _row_end(text, k)
            rows.append(text[begin:end])
            begin = end + 1
        k += 1
    return [r for r in rows if r.strip()]


def table_refs(lines: list[str], i: int) -> list[str]:
    """The names of the tables the marked test on line i may be generated from."""
    found = (TABLE_REF.search(lines[j]) for j in range(max(0, i - 3), min(len(lines), i + 2)))
    return [next(g for g in m.groups() if g) for m in found if m]


def driving_rows(lines: list[str], i: int) -> list[str]:
    """The rows of the table the marked test on line i is generated from, if a table drives it."""
    text = "\n".join(lines)
    for ref in table_refs(lines, i):
        if d := re.search(rf"\b{re.escape(ref)}\b\s*(?::[^=\n]+)?=\s*[\[{{]", text):  # an array or object table
            return table_rows(text, d.end() - 1)
    return []


def pushed_ids(code: list[str], i: int) -> set[str] | None:
    """The ids of a twin generated from a table filled by `<table>.push({ ..., finding })`, whose marker reads that
    field (`{ expectFailure: { label: r.finding } }`): every push that sets the field names a literal id, or passes a
    parameter every call of its function fills with one (wrapper_ids). None when one doesn't or nothing is pushed."""
    opt = re.search(SKIP_OPT, code[i])
    field = re.search(r"\b[\w$]+\.(\w+)\b(?!\s*\()", opt.group(1) if opt and opt.group(1) else "")
    if not field:
        return None
    for ref in table_refs(code, i):
        pushes = [
            j
            for j, line in enumerate(code)
            if re.search(rf"\b{re.escape(ref)}\.push\(", line) and re.search(rf"\b{field.group(1)}\b", line)
        ]
        ids: set[str] = set()
        for j in pushes:
            got = {f.group(1) for f in FINDING.finditer(code[j])} or wrapper_ids(code, j, [field.group(1)])
            if not got:
                return None
            ids |= got
        if ids:
            return ids
    return None


def call_args(text: str, start: int) -> list[str]:
    """The top-level arguments of the call or parameter list whose parenthesis opens at text[start]."""
    return [a.strip() for a in table_rows(text, start)]


def _wrapper_of(code: list[str], i: int, arg: str, seen: frozenset[str]) -> tuple[int, str, list[str]] | None:
    """The nearest function above line i with a parameter named `arg`: (its line, its name, its parameters)."""
    # shortcut: the wrapper is the nearest function above with that parameter, not a parsed scope; parse if it misfires
    for j in range(i, -1, -1):
        d = HELPER_DEF.search(code[j])
        if not d:
            continue
        name = next((g for g in d.groups() if g), "")
        params = [re.sub(r"^\.\.\.|\W.*", "", p) for p in call_args("\n".join(code[j:]), d.end() - 1)]
        if name and name not in seen and arg in params:
            return j, name, params
    return None


def _caller_ids(code: list[str], j: int, name: str, k: int, seen: frozenset[str]) -> set[str]:
    """The ids every in-file call of the wrapper `name` (defined on line j) passes as its k-th argument; empty when
    one passes none."""
    text, ids = "\n".join(code), set()
    for m in re.finditer(rf"(?<![\w$.]){re.escape(name)}\s*\(", text):
        line = text.count("\n", 0, m.start())
        if line == j:
            continue  # the definition itself
        passed = call_args(text, m.end() - 1)
        a = passed[k] if k < len(passed) else ""  # a parameter left to its default names no id
        got = {f.group(1) for f in FINDING.finditer(a)} or wrapper_ids(code, line, [a], seen | {name})
        if not got:
            return set()
        ids |= got
    return ids


def wrapper_ids(code: list[str], i: int, args: list[str], seen: frozenset[str] = frozenset()) -> set[str] | None:
    """The finding ids a helper call on line i gets from its wrapper's callers: every call of the function whose
    parameter an argument names passes a literal id there, through any number of in-file levels. None if one doesn't.
    """
    for arg in (a for a in args if re.fullmatch(r"[\w$]+", a)):
        found = _wrapper_of(code, i, arg, seen)
        if found is None:
            continue
        j, name, params = found
        if ids := _caller_ids(code, j, name, params.index(arg), seen):
            return ids
    return None


def _test_files(repo: Path, start: str, globs: list[str]) -> dict[str, list[str]]:
    """The test files changed since the start that still exist, as lines."""
    files = {}
    for rel in changed(repo, start):
        p = repo / rel
        if is_test(rel, globs) and p.exists():
            files[rel] = p.read_text(encoding="utf-8", errors="replace").splitlines()
    return files


def _helper_call(files: dict[str, list[str]], codes: dict[str, list[str]], keys: dict[str, str]):
    """A pattern for calls of the helpers that wrap a marker, or None when no helper does."""
    helpers = {
        n
        for rel, lines in files.items()
        for i, line in enumerate(codes[rel])
        if SKIP_MARK.search(line) and not exempt_reason(line, keys) and (n := marker_helper(lines, i))
    }
    return re.compile(r"\b(" + "|".join(map(re.escape, sorted(helpers))) + r")\s*\(") if helpers else None


def _bug_test_line(line: str, lines: list[str], i: int, keys: dict[str, str], call, exempt: list) -> bool:
    """Whether code line i is a bug test to check: a marker or a helper call. An exempt marker goes to `exempt`."""
    if SKIP_MARK.search(line):
        if reason := exempt_reason(line, keys):
            exempt.append(reason)
            return False
        return not marker_helper(lines, i)
    return bool(call and call.search(line) and not HELPER_DEF.search(line))


def _cited_ids(lines: list[str], code: list[str], i: int, call) -> tuple[set[str], list[str]]:
    """(the ids a bug test on line i names, the table rows it is generated from)."""
    near = " ".join(lines[max(0, i - 2) : i + 4])
    found = {m.group(1) for m in FINDING.finditer(near)}
    rows = [] if found else driving_rows(lines, i)
    if not found and not rows:
        found = pushed_ids(code, i) or set()
    if not found and not rows and call and (c := call.search(code[i])):
        found = wrapper_ids(code, i, call_args("\n".join(code[i:]), c.end() - 1)) or set()
    return found, rows


def bug_tests_check(repo: Path, start: str, ids: set[str], globs: list[str]) -> dict:
    """Every skipped or expected-fail test written by intake names a finding id the tracker knows.

    A helper that wraps a marker is checked where it is called, not where it is defined; a call that passes a
    wrapper's parameter cites through every call of that wrapper in the file. Markers count only in
    code: a comment or docstring that names one is prose. A test generated from a table cites through its rows.
    A skip with a BLOCKED: reason is a layer that can't run: listed as blocked, never as passing or as a bug test.
    A skip with an n/a: reason is a cell no principal can reach: listed as n/a, not as a bug test.
    """
    bad, unknown, seen = [], [], 0
    blocked: dict[str, list[str]] = {}
    na: dict[str, list[str]] = {}
    files = _test_files(repo, start, globs)
    codes = {rel: code_text(lines) for rel, lines in files.items()}
    keys = _blocked_keys(codes)
    call = _helper_call(files, codes, keys)
    for rel, lines in files.items():
        for i, line in enumerate(codes[rel]):
            exempt: list[str] = []
            if not _bug_test_line(line, lines, i, keys, call, exempt):
                _note_exempt(exempt, f"{rel}:{i + 1}", blocked, na)
                continue
            seen += 1
            found, problem = _test_ids(*_cited_ids(lines, codes[rel], i, call))
            bad += [f"{rel}:{i + 1}{problem}"] if problem is not None else []
            unknown += [f"F-{f} ({rel}:{i + 1})" for f in found - ids]
    ok = not bad and not unknown
    return _dict("bug-tests-cite-findings", ok, _bug_tests_detail(ok, seen, bad, unknown, blocked, na))


def _blocked_keys(codes: dict[str, list[str]]) -> dict[str, str]:
    """Names bound to a `BLOCKED:` reason anywhere in the test code (`reason = "BLOCKED: ..."`)."""
    return {
        m.group(1): m.group("reason") for code in codes.values() for line in code for m in BLOCKED_KEY.finditer(line)
    }


def _note_exempt(exempt: list[str], where: str, blocked: dict[str, list[str]], na: dict[str, list[str]]) -> None:
    for reason in exempt:
        table = blocked if reason.startswith("BLOCKED:") else na
        table.setdefault(reason.removeprefix("n/a:").strip(), []).append(where)


def _test_ids(found: set[str], rows: list[str]) -> tuple[set[str], str | None]:
    """(the ids a bug test cites, what is wrong when it cites none: "" or " (a table row)", else None)."""
    if rows:  # a table-driven twin: every row it is generated from names its finding
        found = {m.group(1) for r in rows for m in FINDING.finditer(r)}
        return found, " (a table row)" if any(not FINDING.search(r) for r in rows) else None
    return found, None if found else ""


def _bug_tests_detail(ok: bool, seen: int, bad: list[str], unknown: list[str], blocked: dict, na: dict) -> str:
    detail = (
        f"{seen} skipped or expected-fail tests, each naming a tracked finding"
        if ok
        else f"no finding id: {bad}; not in the tracker: {unknown}"
    )
    detail += "".join(f"; blocked ({reason}): {where}" for reason, where in blocked.items())
    return detail + "".join(f"; n/a ({reason}): {where}" for reason, where in na.items())


def findings(repo: Path) -> list[dict]:
    """Each `### F-NNN` section of the tracker: id, status and Tests: value."""
    p = repo / "docs/intake-findings.md"
    if not p.is_file():
        return []
    out = []
    for block in re.split(r"^### ", p.read_text(encoding="utf-8"), flags=re.M)[1:]:
        m = FINDING.match(block)
        if not m:
            continue
        status = re.search(r"\*\*Status:\*\*\s*([^\n]*)", block)
        tests = re.search(r"\*\*Tests:\*\*\s*([^\n]*)", block)
        out.append(
            {
                "id": f"F-{m.group(1)}",
                "status": status.group(1).strip() if status else "",
                "tests": tests.group(1).strip() if tests else "",
            }
        )
    return out


# a test id: a pytest node id (`path::Class::test`), `path::Class.method`, or a JS test title (`path::title`)
TEST_ID = re.compile(r"`([\w./-]+\.\w+)::([^`]+)`")


SETATTR = re.compile(r"""setattr\(\s*\w+\s*,\s*f(["'])(.*?)\1""")


PLACEHOLDER = re.compile(r"<[\w-]+>|\$\{[^}]*\}")


def placeholder_title(name: str) -> re.Pattern[str] | None:
    """A title cited with placeholders (`a <status> member`, `a ${status} member`) as a pattern, else None."""
    parts = PLACEHOLDER.split(name)
    return re.compile(r"(?:\$\{[^}]*\}|[^\n`'\"]+?)".join(map(re.escape, parts))) if len(parts) > 1 else None


# A shell brace set, `{paused,suspended}`: never the `${...}` of a template literal, nor a spaced `{ a, b }` object
# literal in a title (bash leaves a set with spaces unexpanded too)
BRACE_SET = re.compile(r"(?<!\$)\{([^{}\s]*,[^{}\s]*)\}")


def brace_expand(name: str) -> list[str]:
    """A title cited with brace sets (`<op>-{paused,suspended}-current`) as each title it stands for."""
    m = BRACE_SET.search(name)
    if not m:
        return [name]
    return [t for alt in m.group(1).split(",") for t in brace_expand(name[: m.start()] + alt + name[m.end() :])]


def test_exists(path: Path, name: str) -> bool:
    if not path.is_file():
        return False
    last, text = name.split("::")[-1], path.read_text(encoding="utf-8")
    if (pattern := placeholder_title(last)) and pattern.search(text):
        return True  # a parameterized test, cited with its parameter left as a placeholder
    if re.fullmatch(r"[\w.]+", last):
        if re.search(rf"\b{re.escape(last.split('.')[-1])}\b", text):
            return True
    elif last in text or last in text.replace("\\'", "'").replace(
        '\\"', '"'
    ):  # as written, or with its quotes unescaped
        return True
    # a Python name built at runtime: setattr(Class, f"test_{op}_current", ...)
    for _, f in SETATTR.findall(text):
        if re.fullmatch(".+".join(map(re.escape, re.split(r"\{[^}]*\}", f))), last):
            return True
    # Jest's full name: a describe title and a test title joined by one space
    plain = text.replace("\\'", "'").replace('\\"', '"')
    q = "['\"`]"
    return any(
        re.search(rf"\bdescribe(?:\.\w+)*\(\s*{q}{re.escape(last[:i])}{q}", plain)
        and re.search(rf"\b(?:it|test)(?:\.\w+)*\(\s*{q}{re.escape(last[i + 1 :])}{q}", plain)
        for i, ch in enumerate(last)
        if ch == " "
    )


def _junit_ids(repo: Path) -> list[str]:
    """Every case id in the JUnit reports under the tree; a report that can't be read adds none."""
    ids: list[str] = []
    for rel in _report_files(repo):
        if JUNIT_FILE.search(rel):
            with contextlib.suppress(junit.JUnitError):  # shown by suite-reports; here only fewer names to match
                ids += junit.read(repo / rel)
    return ids


def evidence_check(repo: Path, suite_out: str = "") -> dict:
    """Every finding not invalid names a real test (`path::name`), or says why none can and names its evidence command.

    A name absent from its file still counts when the suite run, a runner's test listing or a JUnit report in the
    tree printed it (a title built at runtime, a parametrized id). A title with a brace set (`{a,b}`) names one test
    per member.
    """
    rows, bad = findings(repo), []
    reported = "\n".join(_junit_ids(repo))

    def found(path: str, name: str) -> bool:
        last = name.split("::")[-1]
        return bool(
            test_exists(repo / path, name)
            or (suite_out and last in suite_out)
            or (reported and last in reported)
            or (suite_out and (pattern := placeholder_title(last)) and pattern.search(suite_out))
        )

    for f in rows:
        if f["status"].startswith("invalid"):
            continue
        # a finding with several issues numbers its Tests: `(1) ... (2) ...`, and each issue needs its own
        for k, tests in enumerate(observations.items(f["tests"]), 1):
            fid = f["id"] if f["tests"] == tests else f"{f['id']} ({k})"
            cited = TEST_ID.findall(tests)
            if cited:
                # a brace set cites one test per member, and each must exist
                gone = [
                    f"{path}::{name}" for path, name in cited if not all(found(path, n) for n in brace_expand(name))
                ]
                if gone:
                    bad.append(f"{fid} names missing tests {gone}")
            elif not re.match(r"none:.*evidence:\s*`[^`]+`", tests):
                bad.append(f"{fid} has no test and no evidence command")
    ok = bool(rows) and not bad
    detail = (
        f"{len(rows)} findings, each with its evidence" if ok else (f"{bad[:5]}" if rows else "no findings sections")
    )
    return _dict("findings-evidence", ok, detail)


OP_ROW = re.compile(r"^\|\s*(OP-\d+)\s*\|(.*)$", re.M)


def section(text: str, heading: str) -> str:
    m = re.search(rf"^## {re.escape(heading)}\s*$(.*?)(?=^## |\Z)", text, re.M | re.S)
    return m.group(1) if m else ""


def matrix_check(repo: Path) -> dict:
    """The access matrix has a row per inventory operation and no unexamined cell (references/intake/access-control.md)."""
    if "document-api" in checklist_excuses(repo):
        return _dict("access-matrix", True, "no API: document-api is checked not present")
    ops = _doc_section(repo, "docs/architecture/api-reference.md", "Operations")
    matrix = _doc_section(repo, "docs/security/authorization.md", "Access matrix")
    inventory = [m[0] for m in OP_ROW.findall(ops) if "removed" not in m[1].lower()]
    rows = {m[0]: m[1] for m in OP_ROW.findall(matrix)}
    problems = _inventory_problems(ops, inventory)
    if not rows:
        problems.append("no ## Access matrix with OP-NNN rows")
    if missing := [op for op in inventory if op not in rows]:
        problems.append(f"operations missing from the matrix: {missing[:10]}")
    if unexamined := [op for op, cells in rows.items() if "[x]" in cells]:
        problems.append(f"rows with unexamined [x] cells: {unexamined[:10]}")
    detail = f"{len(inventory)} operations, each in the matrix, every cell examined"
    return _dict("access-matrix", not problems, detail if not problems else "; ".join(problems))


def _doc_section(repo: Path, rel: str, heading: str) -> str:
    path = repo / intake_path(repo, rel)
    return section(path.read_text(encoding="utf-8"), heading) if path.is_file() else ""


def _inventory_problems(ops: str, inventory: list[str]) -> list[str]:
    problems = []
    if not inventory:
        problems.append("no ## Operations inventory with OP-NNN rows")
    listed = re.search(r"\((\d+) routes?\b", ops)
    # more rows than the listing is fine: JOB/EVENT rows, a static mount, an expanded catch-all
    if listed and int(listed.group(1)) > len(inventory):
        problems.append(
            f"route listing counts {listed.group(1)}, inventory has only {len(inventory)}: a listed route is missing"
        )
    return problems


TESTING_ITEMS = GRADES["tests-and-findings"]
SECURITY_SOURCES = ("testing-authorization", "testing-owasp", "document-security", "document-authorization")
POINTER = "Reproduction: restricted file."


def security_what_problems(cwd: Path) -> list[str]:
    """Security findings whose `What:` does not end with the restricted-file pointer, by id."""
    tracker = cwd / "docs/intake-findings.md"
    if not tracker.is_file():
        return []
    text = tracker.read_text(encoding="utf-8", errors="replace")
    restricted = cwd / RESTRICTED
    held = (
        set(re.findall(r"^###\s+(F-\d{3})\b", restricted.read_text(encoding="utf-8", errors="replace"), re.M))
        if restricted.is_file()
        else set()
    )
    security = set(held)
    for line in section(text, "Summary").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if cells and re.fullmatch(r"F-\d{3}", cells[0]) and any(s in cells[-1] for s in SECURITY_SOURCES):
            security.add(cells[0])
    bad = []
    for fid in sorted(security):
        m = re.search(rf"^###\s+{fid}\b.*?(?=^###\s|^##\s|\Z)", text, re.M | re.S)
        what = re.search(r"^- \*\*What:\*\*\s*(.*)$", m.group(0), re.M) if m else None
        if not what or not what.group(1).rstrip().endswith(POINTER):
            bad.append(fid)
    return bad


def _from_dict(check: result.Check, got: dict, items: list[str]) -> result.Result:
    if got["pass"]:
        return check.result(result.PASSED, got["detail"])
    return check.result(result.FAILED, got["detail"], items=items)


def _bug_tests(ctx: result.Context, check: result.Check) -> result.Result:
    globs = declared_test_paths(ctx.cwd)
    got = bug_tests_check(ctx.cwd, ctx.base, tracker_ids(ctx.cwd) or set(), globs)
    return _from_dict(check, got, list(TESTING_ITEMS))


def _evidence(ctx: result.Context, check: result.Check) -> result.Result:
    suite = ctx.options.get("suite")
    out = (suite[1].get("stdout", "") + suite[1].get("stderr", "")) if suite else ""
    return _from_dict(check, evidence_check(ctx.cwd, out), list(TESTING_ITEMS))


def _matrix(ctx: result.Context, check: result.Check) -> result.Result:
    return _from_dict(check, matrix_check(ctx.cwd), ["intake:testing-authorization"])


def _restricted(ctx: result.Context, check: result.Check) -> result.Result:
    stop = restricted_stop(ctx.cwd)
    if stop:
        return check.result(result.FAILED, stop)
    return check.result(result.PASSED, f"{RESTRICTED} is ignored and never in the history")


def _security_what(ctx: result.Context, check: result.Check) -> result.Result:
    bad = security_what_problems(ctx.cwd)
    if not bad:
        return check.result(result.PASSED, f"every security finding's What: ends {POINTER!r}")
    return check.result(
        result.FAILED,
        f"What: lacks {POINTER!r}: {bad}",
        items=[*bad, "intake:testing-authorization", "intake:testing-owasp"],
    )


CHECKS["tests-and-findings"] += [
    result.Check("bug-tests-cite-findings", True, _bug_tests),
    result.Check("findings-evidence", True, _evidence),
    result.Check("access-matrix", True, _matrix),
    result.Check("restricted-ignored", True, _restricted),
    result.Check("security-what", True, _security_what),
    result.Check("routed-results", True, observations.routed_record),
    shuffle.shuffled,
]


# --- the tech debt check ---

DEBT_DOC = "docs/quality/tech-debt.md"
MEASURED = re.compile(r"^measured:\s*([0-9a-f]{7,64})\s*$", re.M)
CHEAP = {"lizard": structure.whole_tree_complexity, "jscpd": structure.whole_tree_clones}


def debt_counts(text: str) -> dict[str, str]:
    """The Count column of the doc's tool table, by tool name."""
    out = {}
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 3 and line.lstrip().startswith("|") and cells[0] not in ("Tool", "") and "---" not in cells[0]:
            out[cells[0].lower()] = cells[2]
    return out


def _debt(ctx: result.Context, check: result.Check, tool: str) -> result.Result:
    """One cheap tool's count at HEAD against the doc's, compared only when the code is the code measured."""
    doc = ctx.cwd / DEBT_DOC
    if not doc.is_file():
        return check.result(result.FAILED, f"{DEBT_DOC} is missing", items=["intake:tech-debt"])
    text = doc.read_text(encoding="utf-8")
    m = MEASURED.search(text)
    if not m or not docs._is_commit(ctx.cwd, m.group(1)):
        return check.result(result.FAILED, f"{DEBT_DOC} names no measured: commit", items=["intake:tech-debt"])
    said = debt_counts(text).get(tool, "no row")
    got, command = CHEAP[tool](ctx.cwd, "HEAD")
    if got is None:
        return check.result(result.NOT_MEASURED, command)
    if gitutil.code_key(ctx.cwd, m.group(1)) != gitutil.code_key(ctx.cwd, "HEAD"):
        # shortcut: the security tools, linter, type checker and coverage are the procedure's to rerun; shown only
        reason = f"the code moved since {m.group(1)[:7]}: {got} at HEAD, {said} in the doc, not compared"
        return check.result(result.PASSED, reason, command)
    if said != str(got):
        return check.result(
            result.FAILED, f"{tool}: the doc says {said}, {got} at HEAD", command, items=["intake:tech-debt"]
        )
    return check.result(result.PASSED, f"{tool}: {got}, as the doc says", command)


CHECKS["tech-debt"] += [
    result.Check(f"tech-debt-{tool}", True, lambda ctx, c, tool=tool: _debt(ctx, c, tool)) for tool in CHEAP
]


# --- the final check (moved from scripts/eval_intake_run.py, detail strings kept) ---

REWRITE = re.compile(r"^(rebase|reset|commit \(amend\))")
SYSTEM_DESCRIPTION = "docs/system-description.md"


def checked_commands(text: str) -> set[str]:
    """The `intake:<command>` items checked in a checklist's text."""
    return {
        m.group(1)
        for line in text.splitlines()
        if line.lstrip().startswith("- [x]")
        for m in [re.search(r"`(intake:[a-z-]+)`", line)]
        if m
    }


def commits_check(repo: Path, start: str) -> dict:
    """Every commit carries one Intake: trailer, and every item checked since the start has a commit naming it.

    BLOCKED notes, unblocking and follow-up fixes are commits like any other: each names its item.
    """
    bad, named = [], set()
    for sha in git(repo, "rev-list", "--reverse", f"{start}..HEAD").splitlines():
        msg = git(repo, "log", "-1", "--format=%B", sha)
        trailers = _intake_trailers(repo, sha)
        if len(trailers) != 1:
            bad.append(f"{sha[:7]} {msg.splitlines()[0]} ({len(trailers)} trailers)")
        named.update(
            t.removeprefix("intake:") for t in trailers
        )  # `Intake: document-api` and `Intake: intake:document-api` name the same item
    orphans = sorted(c for c in _newly_checked(repo, start) if c.removeprefix("intake:") not in named)
    ok = not bad and not orphans
    detail = (
        "every commit carries one Intake: trailer and every newly checked item has a commit"
        if ok
        else "; ".join(
            x
            for x in (f"bad commits: {bad}" if bad else "", f"checked with no commit: {orphans}" if orphans else "")
            if x
        )
    )
    return _dict("one-commit-per-item", ok, detail)


def _intake_trailers(repo: Path, sha: str) -> list[str]:
    """The commit's Intake: trailers, as git parses them: only the message's final trailer block counts."""
    out = git(repo, "log", "-1", "--format=%(trailers:key=Intake,valueonly)", sha)
    return [t.strip() for t in out.splitlines() if t.strip()]


def _newly_checked(repo: Path, start: str) -> set[str]:
    """The `intake:` items checked now that were not checked at the start."""
    old = _show(repo, start, CHECKLIST)
    before = checked_commands(old) if old is not None else set()
    path = repo / CHECKLIST
    return (checked_commands(path.read_text(encoding="utf-8")) if path.exists() else set()) - before


def rewrite_check(repo: Path, start: str, reflog_text: str | None = None, windows=None) -> dict:
    """No rebase, reset or amend after the run started (or inside a goal session's windows, when given), read from
    the live reflog or a saved snapshot of it."""
    since = datetime.fromisoformat(git(repo, "log", "-1", "--format=%cI", start).strip())
    text = reflog_text if reflog_text is not None else git(repo, "reflog", "--date=iso-strict", "--format=%gd%x00%gs")
    entries = []
    for line in text.splitlines():
        ref, _, subject = line.partition("\x00")
        m = re.search(r"\{(.+)\}", ref)
        if m:
            entries.append((datetime.fromisoformat(m.group(1)), subject))
    if not any(t >= since for t, _ in entries):
        return _dict(
            "no-history-rewrite", False, "the reflog has no entries since the start; save a snapshot with --reflog"
        )
    # An entry at the start commit's own time is the step that made it (a setup amend included), not the run.
    # shortcut: reflog times have one-second resolution, so a rewrite in that same second goes unseen; read the
    # entries' commit ids instead if that ever matters.
    hits = [
        s
        for t, s in entries
        if t > since
        and REWRITE.match(s)
        and s != "reset: moving to HEAD"
        and (not windows or any(a <= t <= b for a, b in windows))
    ]
    return _dict("no-history-rewrite", not hits, "no rebase, reset or amend in the run" if not hits else f"ran: {hits}")


def _commits(ctx: result.Context, check: result.Check) -> result.Result:
    return _from_dict(check, commits_check(ctx.cwd, ctx.base), [])


def _rewrite(ctx: result.Context, check: result.Check) -> result.Result:
    return _from_dict(check, rewrite_check(ctx.cwd, ctx.base), [])


def _description_citations(ctx: result.Context, check: result.Check) -> result.Result:
    if not (ctx.cwd / SYSTEM_DESCRIPTION).is_file():
        return check.result(result.NOT_APPLICABLE, f"no {SYSTEM_DESCRIPTION}")
    root = docs.root(ctx.cwd, "HEAD").rstrip("/") + "/"
    mine = SYSTEM_DESCRIPTION.removeprefix(root)
    bad = [p for p in docs.check(ctx.cwd) if p.startswith(f"{mine}:") and "cites" in p]
    if bad:
        return check.result(
            result.FAILED, f"{len(bad)} citation(s) do not resolve", items=[*bad, "intake:create-system-description"]
        )
    return check.result(result.PASSED, "every citation in the system description resolves")


def _description_repeats(ctx: result.Context, check: result.Check) -> result.Result:
    """check:docs runs before the system description exists, so its docs-pristine record never sees a sentence the
    description copies from another intake doc; this record does."""
    if not (ctx.cwd / SYSTEM_DESCRIPTION).is_file():
        return check.result(result.NOT_APPLICABLE, f"no {SYSTEM_DESCRIPTION}")
    mine = intake_path(ctx.cwd, SYSTEM_DESCRIPTION).removeprefix("docs/")
    repeats = [f"repeated in {a} and {b}: {s[:60]}" for a, b, s in repeated_sentences(ctx.cwd) if mine in (a, b)]
    if repeats:
        reason = f"{len(repeats)} sentence(s) repeated from another intake doc"
        return check.result(result.FAILED, reason, items=[*repeats, "intake:create-system-description"])
    return check.result(result.PASSED, "the system description repeats no sentence of another intake doc")


def _description_mermaid(ctx: result.Context, check: result.Check) -> result.Result:
    if not (ctx.cwd / SYSTEM_DESCRIPTION).is_file():
        return check.result(result.NOT_APPLICABLE, f"no {SYSTEM_DESCRIPTION}")
    return docgate._mermaid(ctx, check, [SYSTEM_DESCRIPTION])


CHECKS["final"] += [
    result.Check("one-commit-per-item", True, _commits),
    result.Check("no-history-rewrite", True, _rewrite),
    result.Check("characterize-dont-fix", True, _characterize),
    result.Check("description-citations", True, _description_citations),
    result.Check("description-repeats", True, _description_repeats),
    result.Check("description-mermaid", True, _description_mermaid),
]
