"""Which files are tests, what changed since the start SHA, and digests of both."""

from __future__ import annotations

from collections.abc import Callable
from fnmatch import fnmatch
from pathlib import Path

from rubric import settings
from rubric.errors import GuardError
from rubric.gitutil import git_paths

TEST_DIRS = frozenset({"tests", "test", "__tests__", "spec"})
TEST_NAMES = (
    "test_*.py",
    "*_test.py",
    "*_test.go",
    "*.test.*",
    "*.spec.*",
    "*_spec.rb",
)


def gate_patterns(cwd: Path) -> list[str] | None:
    """`rubric.testPatterns` as committed at HEAD; None means the default convention, which an empty list also gives."""
    value = settings.get(cwd, "rubric.testPatterns")
    if value is None:
        return None
    if not isinstance(value, list) or not all(isinstance(p, str) and p for p in value):
        raise GuardError(
            f"rubric.testPatterns must be a list of non-empty strings in {settings.CONFIG} as committed at HEAD"
        )
    return value or None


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
