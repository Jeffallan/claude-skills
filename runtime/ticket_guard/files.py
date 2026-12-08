"""Which files are tests, what changed since the start SHA, and digests of both."""

from __future__ import annotations

from collections.abc import Callable
from fnmatch import fnmatch
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from typing import Any

from ticket_guard import marker, settings
from ticket_guard.errors import GuardError
from ticket_guard.gitutil import git, git_paths, top

TEST_DIRS = frozenset({"tests", "test", "__tests__", "spec"})
TEST_NAMES = (
    "test_*.py",
    "*_test.py",
    "*_test.go",
    "*.test.*",
    "*.spec.*",
    "*_spec.rb",
)


SNAPSHOTS = ("*__snapshots__/*", "*.snap", "*.golden", "*/golden/*", "*/snapshots/*")


def _checked(value: Any, where: str) -> list[str] | None:
    if not isinstance(value, list) or not all(isinstance(p, str) and p for p in value):
        raise GuardError(f"guard.testPatterns must be a list of non-empty strings in {where}")
    return value or None


def test_patterns(cwd: Path, sha: str | None = None) -> list[str] | None:
    """`guard.testPatterns` in the working tree, or as committed at `sha`; None means the default convention."""
    guard = settings.load(cwd, sha).get("guard", {})
    value = guard.get("testPatterns", []) if isinstance(guard, dict) else None
    return _checked(value, settings.CONFIG + (f" as committed at {sha}" if sha else ""))


def config_tracked(cwd: Path, sha: str) -> bool:
    return bool(git(cwd, "rev-parse", "-q", "--verify", f"{sha}:{settings.CONFIG}", check=False))


def ticket_patterns(cwd: Path, recorded: Any, start_sha: str) -> list[str] | None:
    """The patterns a ticket started with, as its marker (or start record) holds them: a list or "default".

    A marker from before they were recorded has none: the start SHA's config stands in, or the working
    tree's when the config is not tracked there, with a warning line either way.
    """
    if recorded == "default":
        return None
    if recorded is not None:
        return _checked(recorded, "the marker (test_patterns)")
    tracked = config_tracked(cwd, start_sha)
    source = (
        "using guard.testPatterns as committed at the start SHA"
        if tracked
        else f"{settings.CONFIG} is not tracked at the start SHA, so using the working tree's guard.testPatterns"
    )
    print(
        f"warning: the marker for this ticket records no test patterns (an older guard wrote it); {source}",
        file=sys.stderr,
    )
    return test_patterns(cwd, start_sha if tracked else None)


def test_matcher(patterns: list[str] | None) -> Callable[[str], bool]:
    """Default convention; a ticket's patterns (fnmatch on the repo path) replace it."""
    if patterns:
        return lambda rel: any(fnmatch(rel, p) for p in patterns)

    def default(rel: str) -> bool:
        parts = rel.split("/")
        return bool(TEST_DIRS & set(parts[:-1])) or any(fnmatch(parts[-1], n) for n in TEST_NAMES)

    return default


def explicit_defaults() -> list[str]:
    """The default convention written as `guard.testPatterns`. fnmatch's `*` crosses `/`, so these match slightly more."""
    folders = [pattern for name in sorted(TEST_DIRS) for pattern in (f"{name}/*", f"*/{name}/*")]
    names = [pattern for name in TEST_NAMES for pattern in ([name] if name.startswith("*") else [name, f"*/{name}"])]
    return folders + names


def tracked_tests(cwd: Path) -> dict[str, list[str]]:
    """Tracked files the test patterns match, by parent folder (`.` for the root), largest folder first."""
    is_test = test_matcher(test_patterns(cwd))
    folders: dict[str, list[str]] = {}
    for rel in git_paths(cwd, "ls-files"):
        if rel and is_test(rel):
            folders.setdefault(rel.rpartition("/")[0] or ".", []).append(rel)
    return dict(sorted(folders.items(), key=lambda item: (-len(item[1]), item[0])))


def set_patterns(cwd: Path, patterns: list[str]) -> None:
    """Write `guard.testPatterns`. Refused in a goal-mode ticket, where narrowing it would hide files from the tamper scan."""
    if any(not pattern.strip() for pattern in patterns):
        raise GuardError("a test pattern is empty")
    data = marker.read(cwd)
    if data and data.get("mode") == "goal":
        raise GuardError(
            f"guard.testPatterns stays as it is while ticket {data['ticket']} runs in goal mode: "
            "narrowing it weakens the tamper scan. Set it between runs"
        )
    settings.write(cwd, "guard.testPatterns", patterns)


def changed_since(cwd: Path, sha: str) -> list[str]:
    """Tracked files changed against `sha` (committed or not) plus untracked files."""
    tracked = git_paths(cwd, "diff", "--name-only", "--no-renames", sha)
    untracked = git_paths(cwd, "ls-files", "--others", "--exclude-standard")
    return sorted({*tracked, *untracked})


def all_tests(cwd: Path, patterns: list[str] | None) -> list[str]:
    listed = git_paths(cwd, "ls-files", "--cached", "--others", "--exclude-standard")
    root, is_test = top(cwd), test_matcher(patterns)
    return sorted(p for p in listed if is_test(p) and (root / p).is_file())


def digest(cwd: Path, rels: list[str]) -> str:
    """sha256 over each path and its content (a missing file counts as deleted)."""
    root = top(cwd)
    h = hashlib.sha256()
    for rel in sorted(rels):
        path = root / rel
        content = path.read_bytes() if path.is_file() else b"<deleted>"
        h.update(rel.encode() + b"\0" + hashlib.sha256(content).digest())
    return h.hexdigest()


def tree_hash(cwd: Path) -> str:
    """The git tree of the working tree as it is now, through a throwaway index."""
    root = top(cwd)
    fd, index = tempfile.mkstemp(prefix="guard-index-")
    os.close(fd)
    os.unlink(index)
    env = {**os.environ, "GIT_INDEX_FILE": index}
    try:
        subprocess.run(["git", "add", "-A"], cwd=root, env=env, check=True, capture_output=True)
        out = subprocess.run(
            ["git", "write-tree"],
            cwd=root,
            env=env,
            check=True,
            capture_output=True,
            text=True,
        )
        return out.stdout.strip()
    finally:
        Path(index).unlink(missing_ok=True)
