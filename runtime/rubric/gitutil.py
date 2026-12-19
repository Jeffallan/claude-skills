"""Small git helpers and the ticket-guard paths under the git directory."""

from __future__ import annotations

from collections.abc import Callable, Iterator
import contextlib
from datetime import UTC, datetime
import functools
import hashlib
import json
import os
from pathlib import Path, PurePosixPath, PureWindowsPath
import shutil
import subprocess
import tempfile
from typing import Any

from rubric.errors import CorruptGuardFile, GuardError, NotARepo

GUARD_DIR = "ticket-guard"


def require_path_segment(name: str, kind: str) -> str:
    """A spec or ticket safe to join as exactly one path segment."""
    if not name or name in {".", ".."} or "/" in name or "\\" in name or PureWindowsPath(name).drive:
        raise GuardError(f"{kind} must be a single path segment, not {name!r}")
    return name


# The diff of a ticket's work as a patch: the file's real bytes, whatever diff filters the repo sets
WORK_DIFF = ("diff", "--binary", "--no-textconv", "--no-ext-diff")


def _root(cwd: Path) -> Path:
    """The worktree root, so a command means the same from any folder; `cwd` itself where git names none."""
    # Not cached: a repository created inside a folder already asked about becomes that folder's root
    result = subprocess.run(
        ["git", "rev-parse", "--show-toplevel"], cwd=cwd, capture_output=True, text=True, encoding="utf-8", check=False
    )
    found = result.stdout.strip()
    return Path(found) if result.returncode == 0 and found else cwd


def shell(cmd: str, cwd: Path, **kwargs: Any) -> subprocess.CompletedProcess[Any]:
    """Run a command from the repository's own config (setup, test, lint) through /bin/sh, as subprocess.run with a shell would,
    since such commands use `&&`, pipes and globs. Never call it with text from anywhere else."""
    argv = [os.environ.get("COMSPEC", "cmd.exe"), "/c", cmd] if os.name == "nt" else ["/bin/sh", "-c", cmd]
    return subprocess.run(argv, cwd=cwd, check=False, **kwargs)


def git(cwd: Path, *args: str, check: bool = True) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=_root(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    if check and result.returncode != 0:
        raise GuardError(f"git {' '.join(args)} failed: {result.stderr.strip()}")
    return result.stdout.rstrip()  # keep leading spaces: porcelain status columns


def git_bytes(
    cwd: Path, *args: str, stdin: bytes | None = None, env: dict[str, str] | None = None, check: bool = True
) -> bytes:
    """Git's stdout untouched: a patch decoded as text loses CRs and bytes that are not UTF-8."""
    result = subprocess.run(
        ["git", *args],
        cwd=_root(cwd),
        input=stdin,
        capture_output=True,
        env=os.environ | env if env else None,
        check=False,
    )
    if check and result.returncode != 0:
        first = (result.stderr.decode("utf-8", errors="replace").strip().splitlines() or [""])[0]
        raise GuardError(f"git {' '.join(args)} failed: {first}")
    return result.stdout


def git_paths(cwd: Path, *args: str) -> list[str]:
    """The path names a git listing prints, read with `-z`: git C-quotes a non-ASCII or quoted name otherwise."""
    return [os.fsdecode(p) for p in git_bytes(cwd, args[0], "-z", *args[1:]).split(b"\0") if p]


def git_dir(cwd: Path) -> Path | None:
    result = subprocess.run(
        ["git", "rev-parse", "--absolute-git-dir"],
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    return Path(result.stdout.strip()) if result.returncode == 0 else None


def common_git_dir(cwd: Path) -> Path | None:
    """Common git directory shared across all worktrees of the repository."""
    result = subprocess.run(
        ["git", "rev-parse", "--git-common-dir"],
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    if result.returncode != 0:
        return None
    found = Path(result.stdout.strip())
    return found.resolve() if found.is_absolute() else (cwd / found).resolve()


def guard_dir(cwd: Path) -> Path:
    found = git_dir(cwd)
    if found is None:
        raise NotARepo(f"not a git repository: {cwd}")
    return found / GUARD_DIR


def common_guard_dir(cwd: Path) -> Path:
    found = common_git_dir(cwd)
    if found is None:
        raise NotARepo(f"not a git repository: {cwd}")
    return found / GUARD_DIR


def top(cwd: Path) -> Path:
    return Path(git(cwd, "rev-parse", "--show-toplevel"))


def head(cwd: Path) -> str:
    return git(cwd, "rev-parse", "HEAD")


def branch(cwd: Path) -> str:
    return git(cwd, "branch", "--show-current")


def write_json(path: Path, data: Any) -> None:
    """Write to a temp file in the same folder, then rename, so readers never see half a file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(data, handle, indent=2)
            handle.write("\n")
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def append_jsonl(path: Path, record: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, sort_keys=True) + "\n")


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    if not path.is_file():
        raise CorruptGuardFile(f"corrupt guard file {path}: not a file")
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return []
    except (OSError, UnicodeDecodeError) as exc:
        raise CorruptGuardFile(f"corrupt guard file {path}: {exc}") from exc
    records: list[dict[str, Any]] = []
    for number, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError as exc:
            raise CorruptGuardFile(f"corrupt guard file {path}: line {number} does not parse: {exc}") from exc
        if not isinstance(record, dict):
            raise CorruptGuardFile(f"corrupt guard file {path}: line {number} is not a JSON object")
        records.append(record)
    return records


REUSE = True  # `rubric check --no-cache` turns it off: every run is done again and overwrites what was kept
_kept: dict[Path, Any] = {}


def _archive() -> Path | None:
    """The `.pyz` rubric runs from, or None when it runs from source."""
    return next((p for p in Path(__file__).resolve().parent.parents if p.is_file()), None)


def plugin_version() -> str:
    """The `version` in the plugin's `.claude-plugin/plugin.json`: beside the archive's `runtime/` folder, or the
    repo's `plugin/` folder when rubric runs from source. Raises `BadInput` naming the file when it can't be read."""
    from rubric.errors import BadInput

    archive = _archive()
    root = archive.parent.parent if archive else Path(__file__).resolve().parents[2] / "plugin"
    path = root / ".claude-plugin" / "plugin.json"
    try:
        version = json.loads(path.read_text(encoding="utf-8"))["version"]
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise BadInput(f"cannot read the plugin version from {path}: {type(exc).__name__}") from None
    if not isinstance(version, str):
        raise BadInput(f"cannot read the plugin version from {path}: version is not a string")
    return version


@functools.cache
def _build() -> str:
    """A hash of rubric's own build, so a new build never reuses a run an old one kept: the `.pyz` it runs from, or
    the `.py` files beside this one when it runs from source."""
    here = Path(__file__).resolve().parent
    archive = _archive()
    digest = hashlib.sha256()
    for item in [archive] if archive else sorted(here.glob("*.py")):
        digest.update(item.name.encode() + b"\0" + item.read_bytes())
    return digest.hexdigest()


def code_key(cwd: Path, rev: str) -> str:
    """A hash of the code at `rev` (a commit or a tree): every tracked file but the docs root and Markdown files,
    with the settings file's `rubric` block standing for the whole file. Lockfiles and tool config are tracked files,
    so they count; untracked or ignored files (a `.env`, `node_modules`) are not in it, and `--no-cache` reruns."""
    from rubric import settings

    try:
        config = json.loads(git(cwd, "show", f"{rev}:{settings.CONFIG}", check=False) or "{}")
    except ValueError:
        config = {}
    config = config if isinstance(config, dict) else {}
    docs = str(config.get("docsRoot") or "docs").strip("/") + "/"
    digest = hashlib.sha256(json.dumps(config.get("rubric")).encode())
    for entry in git_bytes(cwd, "ls-tree", "-r", "-z", rev).split(b"\0"):
        name = os.fsdecode(entry.partition(b"\t")[2])
        if entry and not (name.startswith(docs) or name.endswith(".md") or name == settings.CONFIG):
            digest.update(entry + b"\0")
    return digest.hexdigest()


def worktree_tree(cwd: Path) -> str:
    """The tree of the tracked files as they are on disk, uncommitted changes included, built in a copy of the index."""
    with tempfile.TemporaryDirectory() as tmp:
        index, real = Path(tmp) / "index", (git_dir(cwd) or Path(tmp)) / "index"
        if real.is_file():
            shutil.copy2(real, index)  # keeps its mtime, which git's racy-clean check compares with
        env = {"GIT_INDEX_FILE": str(index)}
        git_bytes(cwd, "add", "-u", env=env)
        return git_bytes(cwd, "write-tree", env=env).decode().strip()


def _evict(cwd: Path, folder: Path) -> None:
    """Delete the least recently used entries until `rubric.cacheEntries` (200) and `rubric.cacheMB` (200) hold."""
    from rubric import settings

    entries = settings.get(cwd, "rubric.cacheEntries") or 200
    limit = (settings.get(cwd, "rubric.cacheMB") or 200) * 1024 * 1024
    found = []
    for path in folder.glob("*.json"):
        with contextlib.suppress(OSError):  # another process evicted it first
            found.append((path.stat().st_mtime, path.stat().st_size, path))
    total = 0
    for count, (_, size, path) in enumerate(sorted(found, reverse=True), 1):  # most recently used first
        total += size
        if count > entries or total > limit:
            path.unlink(missing_ok=True)


def kept(cwd: Path, key: list[Any], run: Callable[[], Any]) -> Any:
    """`run()`'s JSON result, done once per process and kept under `<git common dir>/rubric/cache/` by a hash of
    `key` and the rubric build, so a later `rubric check` reuses it unless REUSE is off. A run with a problem and
    no cases (it crashed or wrote no report) is not kept on disk. A hit marks the entry used; a write evicts the
    least recently used entries past the bounds."""
    digest = hashlib.sha256(json.dumps([_build(), *key]).encode()).hexdigest()
    path = common_guard_dir(cwd).parent / "rubric" / "cache" / f"{digest}.json"
    if path not in _kept and REUSE and path.is_file():
        with contextlib.suppress(OSError, ValueError):  # a damaged entry is run again
            _kept[path] = json.loads(path.read_text(encoding="utf-8"))
            os.utime(path)
    if path not in _kept:
        _kept[path] = run()
        if not (_kept[path].get("problem") and _kept[path].get("cases") is None):  # not measured: retry next time
            write_json(path, _kept[path])
            _evict(cwd, path.parent)
    return _kept[path]


def cached_run(cwd: Path, argv: list[str]) -> tuple[dict, bool]:
    """Run `argv` in `cwd`, or replay the run kept for it on the same working-tree code: (the run, whether it ran).

    `rubric cached` and `rubric intake-check` share these entries, so a suite either one ran is the other's hit.
    """
    ran: list[bool] = []

    def run() -> dict:
        ran.append(True)
        try:
            proc = subprocess.run(argv, cwd=cwd, capture_output=True, text=True, errors="replace", check=False)
        except OSError as exc:  # cannot start: not kept
            return {"problem": str(exc), "exit_code": 127, "stdout": "", "stderr": f"rubric cached: {exc}\n"}
        problem = f"killed by signal {-proc.returncode}" if proc.returncode < 0 else ""  # not kept
        code = 128 - proc.returncode if proc.returncode < 0 else proc.returncode
        at = datetime.now(UTC).isoformat(timespec="seconds")
        return {"problem": problem, "exit_code": code, "stdout": proc.stdout, "stderr": proc.stderr, "at": at}

    where = cwd.relative_to(top(cwd)).as_posix()
    got = kept(cwd, ["cached", code_key(cwd, worktree_tree(cwd)), argv, where], run)
    return got, bool(ran)


@contextlib.contextmanager
def worktree(cwd: Path, sha: str) -> Iterator[Path]:
    base = Path(tempfile.mkdtemp(prefix="guard-wt-"))
    path = base / "wt"
    git(cwd, "worktree", "add", "-q", "--detach", str(path), sha)
    try:
        yield path
    finally:
        git(cwd, "worktree", "remove", "--force", str(path), check=False)
        shutil.rmtree(base, ignore_errors=True)
        git(cwd, "worktree", "prune", check=False)


# The gating tools' ignore and config files: the merge base's copies apply, never the branch's (review F85 to F90).
BASE_FILES = (".gitleaksignore", ".gitleaks.toml", ".semgrepignore", "osv-scanner.toml", "whitelizard.txt")
DROPPED = (".gitignore", ".ignore")  # the worktree holds tracked files only, so no ignore file is needed
# jscpd 5.4.3 reads the first of these it finds, then the `jscpd` key of package.json
JSCPD_CONFIGS = (".jscpd.json", ".config/jscpd.json", ".config/.jscpd.json")


def at_base(cwd: Path, base: str, path: str) -> bytes | None:
    """The file's bytes at `base`, or None when it is no file there."""
    if git(cwd, "cat-file", "-t", f"{base}:{path}", check=False) != "blob":
        return None
    return git_bytes(cwd, "show", f"{base}:{path}")


def _clear(wt: Path, rel: str) -> bool:
    """`rel` can be written or deleted in place: no folder above it is a symlink or a file, and it is no folder, so
    nothing lands outside the worktree or through a link (review F96, F97)."""
    path = wt
    for part in PurePosixPath(rel).parts[:-1]:
        path = path / part
        if path.is_symlink() or (path.exists() and not path.is_dir()):
            return False
    return (wt / rel).is_symlink() or not (wt / rel).is_dir()


def not_files(cwd: Path, name: str) -> list[str]:
    """Paths at HEAD called `name` that are no regular file: a folder holding tracked files, or a symlink."""
    found = set()
    for entry in git_bytes(cwd, "ls-tree", "-r", "-z", "HEAD").split(b"\0"):
        if not entry:
            continue
        meta, _, raw = entry.partition(b"\t")
        parts = PurePosixPath(os.fsdecode(raw)).parts
        found.update("/".join(parts[: i + 1]) for i, part in enumerate(parts[:-1]) if part == name)
        if parts[-1] == name and meta.startswith(b"120000"):
            found.add("/".join(parts))
    return sorted(found)


def put(wt: Path, rel: str, data: bytes | None) -> bool:
    """Write `data` at `rel` in the worktree, or delete the file there when `data` is None. A path HEAD has in the
    way is left as it is: the base copy was for a folder that no longer exists, and replacing the branch's file
    would take it out of the scan. Returns whether the path now holds `data`."""
    if not _clear(wt, rel):
        return False
    target = wt / rel
    if target.is_symlink() or (data is None and target.exists()):
        target.unlink()
    if data is not None:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    return True


def restore(wt: Path, cwd: Path, base: str, name: str) -> list[str]:
    """Put every file called `name` in the worktree `wt` back as the merge base has it, deleting those the branch
    added: a suppression the base already had keeps working, and one the branch adds hides nothing."""
    listed = git_paths(wt, "ls-tree", "-r", "--name-only", "HEAD")
    if git(cwd, "cat-file", "-t", f"{base}^{{tree}}", check=False) == "tree":  # an unreadable base has no files
        listed += git_paths(cwd, "ls-tree", "-r", "--name-only", base)
    found = {p for p in listed if PurePosixPath(p).name == name}
    for rel in sorted(found):
        put(wt, rel, at_base(cwd, base, rel))
    return sorted(found)


def _extended(data: bytes) -> str | None:
    """The relative `[extend] path` of a gitleaks config inside the repository, or None."""
    import tomllib

    try:
        path = tomllib.loads(data.decode("utf-8")).get("extend", {}).get("path")
    except (UnicodeDecodeError, tomllib.TOMLDecodeError, AttributeError):
        return None
    if not isinstance(path, str) or PurePosixPath(path).is_absolute() or ".." in PurePosixPath(path).parts:
        return None
    return PurePosixPath(path).as_posix()


def _jscpd_config(cwd: Path, base: str) -> bytes:
    """The config jscpd would read at the base, or an empty one."""
    for rel in JSCPD_CONFIGS:
        if (data := at_base(cwd, base, rel)) is not None:
            return data
    try:
        found = json.loads(at_base(cwd, base, "package.json") or b"{}").get("jscpd")
    except (ValueError, AttributeError):
        found = None
    return json.dumps(found if isinstance(found, dict) else {}).encode()


def prepare(wt: Path, cwd: Path, base: str) -> None:
    """Make the ignore and config files every gating tool reads in `wt` the merge base's."""
    for name in BASE_FILES:
        restore(wt, cwd, base, name)
    # gitleaks resolves a relative `[extend] path` against the folder it runs in
    config, seen = at_base(cwd, base, ".gitleaks.toml"), set()
    while config is not None and (rel := _extended(config)) is not None and rel not in seen:
        seen.add(rel)
        config = at_base(cwd, base, rel)
        put(wt, rel, config)
    for path in [p for name in DROPPED for p in wt.rglob(name)]:
        if not path.is_dir() and _clear(wt, path.relative_to(wt).as_posix()):  # a folder is no ignore file
            path.unlink()
    put(wt, JSCPD_CONFIGS[0], _jscpd_config(cwd, base))  # outranks every other jscpd config, when it is a file


@contextlib.contextmanager
def prepared_head(cwd: Path, base: str, *, sha: str | None = None, commit: bool = False) -> Iterator[Path]:
    """A throwaway worktree at `sha` (HEAD by default) holding the merge base's ignore and config files.

    `commit` records the preparation on the worktree's detached HEAD, for a tool that needs a clean tree (semgrep's
    baseline scan); no branch moves. gitleaks scans commits, so it never gets one."""
    with worktree(cwd, sha or head(cwd)) as wt:
        prepare(wt, cwd, base)
        if commit:
            git(wt, "add", "-A", "-f", "--", ".")
            if git(wt, "status", "--porcelain"):
                ident = ["-c", "user.name=rubric", "-c", "user.email=rubric@localhost", "-c", "commit.gpgsign=false"]
                git(wt, *ident, "commit", "-q", "--no-verify", "-m", "rubric: the merge base's ignore and config files")
        yield wt
