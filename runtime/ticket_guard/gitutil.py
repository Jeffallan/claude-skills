"""Small git helpers and the ticket-guard paths under the git directory."""

from __future__ import annotations

import json
import os
from pathlib import Path, PureWindowsPath
import subprocess
import tempfile
from typing import Any

from ticket_guard.errors import CorruptGuardFile, GuardError, NotARepo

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


def worktrees(cwd: Path) -> list[Path]:
    """Every checked-out worktree of the repository, the main one included."""
    lines = git(cwd, "worktree", "list", "--porcelain").splitlines()
    found = [Path(line.removeprefix("worktree ")) for line in lines if line.startswith("worktree ")]
    return [p for p in found if p.is_dir()]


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
