"""API breaking changes: each schema file, found by its usual name or listed in `rubric.apiSchemas`, against its copy
at the merge base. Breaks pass only where the caller allows them (`--allow-break`, from the plan)."""

from __future__ import annotations

import json
import os
from pathlib import Path, PurePosixPath
import re
import shlex
import subprocess
import tempfile

from rubric import settings
from rubric.errors import GuardError
from rubric.gitutil import at_base, git, git_bytes, git_paths, prepared_head, put, top
from rubric.result import FAILED, NOT_APPLICABLE, NOT_MEASURED, PASSED, Check, Result, Tool, lookup, missing

OASDIFF = Tool("oasdiff", "go install github.com/oasdiff/oasdiff@v1.42.0, or brew install oasdiff")
BUF = Tool("buf", "npm i -g @bufbuild/buf@1.76.0", npm="@bufbuild/buf", pin="1.76.0")
INSPECTOR = Tool(
    "graphql-inspector", "npm i -g @graphql-inspector/cli@8.0.0", npm="@graphql-inspector/cli", pin="8.0.0"
)
OPENAPI_NAME = re.compile(r"^(openapi|swagger)[^/]*\.(ya?ml|json)$", re.IGNORECASE)
GRAPHQL = (".graphql", ".graphqls")
# oasdiff 1.42.0 text: `error\t[api-path-removed-without-deprecation] at base.yaml\n\tin API GET /pets\n\t\tAPI path ...`
# GraphQL text with block strings, strings and comments taken out, so a description or comment never counts
NOISE = re.compile(r'"""(?:\\"""|[^"]|"(?!""))*"""|"(?:\\.|[^"\\\n])*"|#[^\n]*')
EXECUTABLE = {"query", "mutation", "subscription", "fragment"}
TYPE_SYSTEM = {"schema", "scalar", "type", "interface", "union", "enum", "input", "directive", "extend"}
OASDIFF_BREAK = re.compile(r"(?m)^error\t\[[^\]]+\][^\n]*\n\tin API ([^\n]+)\n\t\t([^\n]+)$")


def _kind(path: str) -> str:
    if path.endswith(GRAPHQL):
        return "graphql"
    as_path = PurePosixPath(path)
    return "buf" if as_path.name == "buf.yaml" or not as_path.suffix else "openapi"  # a folder holds buf.yaml


def discover(cwd: Path, sha: str | None = None) -> list[tuple[str, str]]:
    """(kind, path) for each schema: the config list when set, else the tracked files with the usual names, in the
    working tree or, given `sha`, in that commit's tree."""
    listed = settings.strings(cwd, "rubric.apiSchemas")
    if listed:
        found = []
        for path in listed:
            kind = _kind(path)
            found.append((kind, str(PurePosixPath(path).parent) if path.endswith("buf.yaml") else path))
        return found
    tracked = git_paths(cwd, "ls-tree", "-r", "--name-only", sha) if sha else git_paths(cwd, "ls-files")
    return (
        [("openapi", p) for p in sorted(tracked) if OPENAPI_NAME.match(PurePosixPath(p).name)]
        + [("buf", str(PurePosixPath(p).parent)) for p in sorted(tracked) if PurePosixPath(p).name == "buf.yaml"]
        + [("graphql", p) for p in sorted(tracked) if p.endswith(GRAPHQL) and not _operations(cwd, p, sha)]
    )


def _operations(cwd: Path, path: str, sha: str | None = None) -> bool:
    if sha:
        text = git_bytes(cwd, "show", f"{sha}:{path}").decode("utf-8", errors="replace")
    else:
        file = top(cwd) / path
        text = file.read_text(encoding="utf-8", errors="replace") if file.is_file() else ""
    return _client_document(text)


def _client_document(text: str) -> bool:
    """True for a file with an operation or fragment definition and no type system definition. Only the first word
    of each top-level definition counts (a bare `{` is an anonymous query), never text inside braces, strings or
    comments."""
    starts, depth = set(), 0
    for token in re.findall(r"[{}()]|[A-Za-z_][A-Za-z0-9_]*", NOISE.sub(" ", text)):
        if token in "{(":
            if depth == 0 and token == "{":
                starts.add("{")
            depth += 1
        elif token in "})":
            depth = max(depth - 1, 0)
        elif depth == 0:
            starts.add(token)
    return bool(starts & (EXECUTABLE | {"{"})) and not starts & TYPE_SYSTEM


def _file(kind: str, path: str) -> str:
    return f"{path}/buf.yaml" if kind == "buf" else path


def _gone(cwd: Path, base: str) -> list[tuple[str, str]]:
    """Schemas in the merge base's tree that the working tree no longer has: deleted or renamed on the branch. A
    listed glob is gone when it matched schema files at the base and matches none now."""
    root = top(cwd)
    return [
        (kind, path)
        for kind, path in discover(cwd, base)
        if (
            _members(cwd, path, base) and not _members(cwd, path)
            if _glob(path)
            else git(cwd, "cat-file", "-t", f"{base}:{_file(kind, path)}", check=False) == "blob"
            and not (root / _file(kind, path)).is_file()
        )
    ]


def _glob(path: str) -> bool:
    return any(c in path for c in "*?[")


EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"  # git's empty tree, to list a commit's files by pathspec


def _members(cwd: Path, pattern: str, sha: str | None = None) -> list[str]:
    """The GraphQL schema files a listed glob matches: tracked now, or in the tree of `sha`. Client documents are
    left out."""
    spec = f":(glob){pattern}"
    if sha:  # ls-tree takes no pathspec magic; a diff from the empty tree lists the commit's files that match
        matched = git_paths(cwd, "diff", "--name-only", "--no-renames", EMPTY_TREE, sha, "--", spec)
    else:
        matched = git_paths(cwd, "ls-files", "--", spec)
    return [p for p in matched if p.endswith(GRAPHQL) and not _operations(cwd, p, sha)]


def _units(cwd: Path, schemas: list[tuple[str, str]], base: str) -> list[tuple[str, list[str], list[str]]]:
    """The schemas to compare, each as its files at head and the files of its base copy. With `rubric.apiSchemas`
    set, each entry is one schema: a glob makes every GraphQL file it matches one schema, expanded at head and at the
    base, so a member the branch deleted is still compared; a plain file stands alone. With nothing listed, the
    GraphQL files in one folder are one schema, often split over several files. Other kinds always stand alone."""
    listed = bool(settings.strings(cwd, "rubric.apiSchemas"))
    units: list[tuple[str, list[str], list[str]]] = []
    folders: dict[str, list[str]] = {}
    for kind, path in schemas:
        if kind != "graphql":
            units.append((kind, [path], [path]))
        elif _glob(path):
            if files := _members(cwd, path):
                units.append((kind, files, _members(cwd, path, base)))
        elif listed:
            units.append((kind, [path], [path]))
        elif (folder := str(PurePosixPath(path).parent)) in folders:
            folders[folder].append(path)
        else:
            folders[folder] = [path]
            units.append((kind, folders[folder], folders[folder]))
    return units


def _pointer(paths: list[str]) -> str:
    """graphql-inspector loads several files as one schema from a brace glob."""
    return paths[0] if len(paths) == 1 else "{" + ",".join(paths) + "}"


def _graphql(
    cwd: Path, base: str, paths: list[str], base_paths: list[str], scratch: Path, ran: list[tuple[str, int]]
) -> tuple[str, list[str], str]:
    label = " + ".join(paths)
    copies = [p for p in base_paths if _at_base(cwd, base, p, scratch) is not None]
    if not copies:
        return PASSED, [], f"{label} (added, not compared)"
    prefix = lookup(INSPECTOR)
    if prefix is None:
        return NOT_MEASURED, [], f"{label}: {missing(api, INSPECTOR).reason}"
    old = str(scratch / copies[0]) if len(copies) == 1 else f"{scratch}/{_pointer(copies)}"
    argv = [*prefix, "diff", old, _pointer(paths)]
    proc = subprocess.run(argv, cwd=top(cwd), capture_output=True, text=True, check=False)
    ran.append((shlex.join(argv), proc.returncode))
    if proc.returncode == 0:
        return PASSED, [], ""
    breaks = [f"{label}: {line.split('✖', 1)[1].strip()}" for line in proc.stdout.splitlines() if "✖" in line]
    if proc.returncode == 1 and breaks:
        return FAILED, breaks, ""
    # exit 1 with no break line is a schema that did not load (graphql-inspector 8.0.0), not a break
    said = [line.removeprefix("[error]").strip() for line in (proc.stdout + proc.stderr).splitlines()]
    why = next((line for line in said if line.startswith("Error")), f"exit {proc.returncode}")
    return NOT_MEASURED, [], f"{label}: graphql-inspector could not compare it: {why}"


def _at_base(cwd: Path, base: str, path: str, scratch: Path) -> Path | None:
    if git(cwd, "cat-file", "-t", f"{base}:{path}", check=False) != "blob":
        return None
    target = scratch / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(git_bytes(cwd, "show", f"{base}:{path}"))
    return target


def _spec_at_base(cwd: Path, base: str, path: str, scratch: Path) -> Path | None:
    """The OpenAPI file at the base with the YAML and JSON files of its folder beside it, so a relative `$ref` to a
    sibling resolves as it does at head."""
    copy = _at_base(cwd, base, path, scratch)
    if copy is None:
        return None
    folder = str(PurePosixPath(path).parent)
    # shortcut: a $ref that climbs above the spec's folder (../) still fails to load; copy the whole tree if that shows up
    for rel in git_paths(cwd, "ls-tree", "-r", "--name-only", base, "--", folder):
        if rel != path and PurePosixPath(rel).suffix in (".yaml", ".yml", ".json"):
            _at_base(cwd, base, rel, scratch)
    return copy


def _compare(
    cwd: Path, base: str, kind: str, path: str, scratch: Path, ran: list[tuple[str, int]]
) -> tuple[str, list[str], str]:
    """(status, breaks, note) for one schema; note says why it was not compared or measured. Each tool's argv is
    added to `ran`."""
    root = top(cwd)
    if kind == "buf":
        if git(cwd, "cat-file", "-t", f"{base}:{path}/buf.yaml", check=False) != "blob":
            return PASSED, [], f"{path} (added, not compared)"
        prefix = lookup(BUF)
        if prefix is None:
            return NOT_MEASURED, [], f"{path}: {missing(api, BUF).reason}"
        # buf takes its breaking rules from the input module's buf.yaml: the base's, never the branch's
        if not put(root, f"{path}/buf.yaml", at_base(cwd, base, f"{path}/buf.yaml")):
            return FAILED, [f"{path}/buf.yaml: the branch put a folder or symlink where the base's buf.yaml goes"], ""
        argv = [*prefix, "breaking", path, "--against", f".git#ref={base},subdir={path}", "--error-format", "json"]
        proc = subprocess.run(argv, cwd=root, capture_output=True, text=True, check=False)
        ran.append((shlex.join(argv), proc.returncode))
        breaks = []
        for line in proc.stdout.splitlines():
            try:
                found = json.loads(line)
            except ValueError:
                continue
            if isinstance(found, dict) and found.get("type"):
                breaks.append(
                    f"{found.get('path')}:{found.get('start_line')}: {found['type']}: {found.get('message', '')}"
                )
        if breaks:  # buf's exit code on a break is not documented (100 in 1.76.0): the parsed lines decide
            return FAILED, breaks, ""
        return (
            (PASSED, [], "")
            if proc.returncode == 0
            else (NOT_MEASURED, [], f"buf exited {proc.returncode}: {shlex.join(argv)}")
        )
    copy = _spec_at_base(cwd, base, path, scratch)
    if copy is None:
        return PASSED, [], f"{path} (added, not compared)"
    prefix = lookup(OASDIFF)
    if prefix is None:
        return NOT_MEASURED, [], f"{path}: {missing(api, OASDIFF).reason}"
    argv = [*prefix, "breaking", "--fail-on", "ERR", str(copy), path]
    # an empty config outranks every .oasdiff.* lookup, so no ignore or severity file the branch can edit applies;
    # oasdiff 1.42.0 reads the format from the name, so it is an empty .yaml file, not os.devnull
    with tempfile.TemporaryDirectory(prefix="rubric-oasdiff-") as folder:
        (empty := Path(folder) / "oasdiff.yaml").write_text("")
        env = {**os.environ, "OASDIFF_CONFIG": str(empty)}
        proc = subprocess.run(argv, cwd=root, capture_output=True, text=True, check=False, env=env)
    ran.append((shlex.join(argv), proc.returncode))
    if proc.returncode == 0:
        return PASSED, [], ""
    if proc.returncode != 1:
        return NOT_MEASURED, [], f"oasdiff exited {proc.returncode} on {path}"
    breaks = [f"{path}: {where}: {what}" for where, what in OASDIFF_BREAK.findall(proc.stdout)]
    return FAILED, breaks or [f"{path}: oasdiff exited 1"], ""


# an oasdiff item, `<file>: <METHOD> <path>: <message>`, names its operation
OPERATION_ITEM = re.compile(r"^[^:]+: ([A-Z]+ /\S*): ")


def _allowed(item: str, allow: list[str] | None) -> bool:
    """An allowed break names the item's operation (`GET /pets`) or the whole item, exactly: never part of one."""
    found = OPERATION_ITEM.match(item)
    return any(text == item or (found is not None and text == found.group(1)) for text in allow or [])


def check(cwd: Path, base: str, allow: list[str] | None = None) -> Result:
    """Gating: no breaking change in any schema file against the merge base, except those the caller allows."""
    try:
        listed = settings.strings(cwd, "rubric.apiSchemas")
    except GuardError as exc:
        return api.result(NOT_MEASURED, str(exc))
    # only a GraphQL glob is expanded per member; any other glob would be looked up as a literal file and pass unrun
    if refused := [p for p in listed if _glob(p) and _kind(p) != "graphql"]:
        return api.result(
            NOT_MEASURED,
            f"rubric.apiSchemas: {', '.join(refused)}: only a glob ending in .graphql or .graphqls is expanded; "
            "list each OpenAPI file or buf module by its path",
        )
    with prepared_head(cwd, base) as wt:  # the committed tree at HEAD: uncommitted files never count
        gone = _gone(wt, base)
        schemas = [(k, p) for k, p in discover(wt) if (k, p) not in gone and (_glob(p) or (wt / _file(k, p)).exists())]
        if not schemas and not gone:
            return api.result(NOT_APPLICABLE, "no API schema file in the tree and none listed in rubric.apiSchemas")
        with tempfile.TemporaryDirectory(prefix="rubric-api-") as folder:  # the merge-base copies, outside the repo
            return _check(wt, base, allow, gone, schemas, Path(folder))


def _check(
    cwd: Path,
    base: str,
    allow: list[str] | None,
    gone: list[tuple[str, str]],
    schemas: list[tuple[str, str]],
    scratch: Path,
) -> Result:
    breaks, allowed, notes, unmeasured = [], [], [], []
    compared: list[str] = []  # only schemas whose comparison finished
    ran: list[tuple[str, int]] = []  # the argv and exit code of every tool run, in order
    for _, path in gone:
        compared.append(path)
        item = f"{path}: schema removed on the branch"
        (allowed if _allowed(item, allow) else breaks).append(item)
    for kind, paths, base_paths in _units(cwd, schemas, base):
        if kind == "graphql":
            status, found, note = _graphql(cwd, base, paths, base_paths, scratch, ran)
        else:
            status, found, note = _compare(cwd, base, kind, paths[0], scratch, ran)
        if status != NOT_MEASURED and not note.endswith("(added, not compared)"):
            compared.append(" + ".join(paths))
        for item in found:
            (allowed if _allowed(item, allow) else breaks).append(item)
        if status == NOT_MEASURED:
            unmeasured.append(note)
        elif note:
            notes.append(note)
    parts = [
        f"compared: {', '.join(compared)}" if compared else "",
        *notes,
        *unmeasured,
        *(f"allowed: {a}" for a in allowed),
    ]
    reason = "; ".join(p for p in parts if p)
    command = "; ".join(argv for argv, _ in ran) or "no tool ran"
    # the tools' own exit code: the first non-zero in run order, else 0; None when no tool ran
    code = next((c for _, c in ran if c), 0) if ran else None
    if breaks:
        return api.result(FAILED, reason, command, code, breaks)
    if unmeasured:
        return api.result(NOT_MEASURED, reason, command, code)
    return api.result(PASSED, reason, command, code)


api = Check("api-breaks", True, lambda ctx, c: check(ctx.cwd, ctx.base, ctx.options.get("allow_break")))
