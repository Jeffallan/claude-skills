"""Which files are tests, what changed since the start SHA, and digests of both."""

from __future__ import annotations

from collections.abc import Callable
from fnmatch import fnmatch
import functools
from pathlib import Path
import sys
from typing import Any

from rubric import settings
from rubric.errors import GuardError
from rubric.gitutil import git_paths, top

TEST_DIRS = frozenset({"tests", "test", "__tests__", "spec"})
TEST_NAMES = (
    "test_*.py",
    "*_test.py",
    "*_test.go",
    "*.test.*",
    "*.spec.*",
    "*_spec.rb",
)


def _checked(value: Any, where: str, key: str = "guard.testPatterns") -> list[str] | None:
    if not isinstance(value, list) or not all(isinstance(p, str) and p for p in value):
        raise GuardError(f"{key} must be a list of non-empty strings in {where}")
    return value or None


@functools.cache
def _warn_old_key(root: Path) -> None:
    """Once per repository per run: `rubric check` reads the patterns more than once."""
    print(
        "warning: guard.testPatterns is read for this release only; "
        f"rename it to rubric.testPatterns in {settings.CONFIG}",
        file=sys.stderr,
    )


def gate_patterns(cwd: Path) -> list[str] | None:
    """`rubric.testPatterns` as committed at HEAD, else a leftover `guard.testPatterns` with a warning; None means
    the default convention. An empty `rubric.testPatterns` counts as set."""
    where = settings.CONFIG + " as committed at HEAD"
    value = settings.get(cwd, "rubric.testPatterns")
    if value is not None:
        return _checked(value, where, "rubric.testPatterns")
    old = settings.get(cwd, "guard.testPatterns", "HEAD")
    if old is None:
        return None
    _warn_old_key(top(cwd))
    return _checked(old, where)


def test_matcher(patterns: list[str] | None) -> Callable[[str], bool]:
    """Default convention; a ticket's patterns (fnmatch on the repo path) replace it."""
    if patterns:
        return lambda rel: any(fnmatch(rel, p) for p in patterns)

    def default(rel: str) -> bool:
        parts = rel.split("/")
        return bool(TEST_DIRS & set(parts[:-1])) or any(fnmatch(parts[-1], n) for n in TEST_NAMES)

    return default


def changed_since(cwd: Path, sha: str) -> list[str]:
    """Tracked files changed against `sha` (committed or not) plus untracked files."""
    tracked = git_paths(cwd, "diff", "--name-only", "--no-renames", sha)
    untracked = git_paths(cwd, "ls-files", "--others", "--exclude-standard")
    return sorted({*tracked, *untracked})
