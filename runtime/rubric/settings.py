"""Settings from the project's `.claude/workflow-config.json` (missing file or key: defaults)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from rubric.errors import CorruptGuardFile, GuardError
from rubric.gitutil import git, require_path_segment, top

CONFIG = ".claude/workflow-config.json"
DEFAULTS: dict[str, Any] = {
    "specsRoot": "docs/specs",
    "goal.batchSize": 3,
    "goal.allow": ["Skill"],
    # A bare `claude -p` refuses every edit (pilot F6).
    "goal.permissionMode": "auto",
}


def load(cwd: Path, sha: str | None = None) -> dict[str, Any]:
    """The working tree's config, or the one committed at `sha`."""
    path = top(cwd) / CONFIG
    if sha is None and not path.is_file():
        return {}
    try:
        if sha is None:
            data = json.loads(path.read_text(encoding="utf-8"))
        else:
            data = json.loads(git(cwd, "show", f"{sha}:{CONFIG}", check=False) or "{}")
    except json.JSONDecodeError as exc:
        # Corrupt, not a plain error: the hooks fail safe on it instead of standing down.
        raise CorruptGuardFile(f"{path} does not parse: {exc}") from exc
    return data if isinstance(data, dict) else {}


def get(cwd: Path, key: str, sha: str | None = None) -> Any:
    """A dotted key such as 'goal.batchSize', falling back to DEFAULTS. A `rubric.*` key is read as committed
    at HEAD: it sets a gate, and an uncommitted edit would lower it without showing in the diff."""
    if sha is None and key.startswith("rubric."):
        sha = "HEAD"
    value: Any = load(cwd, sha)
    for part in key.split("."):
        if not isinstance(value, dict) or part not in value:
            return DEFAULTS.get(key)
        value = value[part]
    return value


def spec_dir(cwd: Path, spec: str, sha: str | None = None) -> Path:
    """The spec's folder under todo/, or completed/ when it has moved there; with `sha`, as committed there."""
    require_path_segment(spec, "spec")
    base = top(cwd)
    root = base / get(cwd, "specsRoot", sha)
    todo = root / "todo" / spec
    done = root / "completed" / spec
    if sha is None:
        return done if done.is_dir() and not todo.is_dir() else todo

    def committed(path: Path) -> bool:
        return bool(git(cwd, "ls-tree", "-d", sha, "--", path.relative_to(base).as_posix(), check=False))

    return done if committed(done) and not committed(todo) else todo


def strings(cwd: Path, key: str, sha: str | None = None) -> list[str]:
    """A key that holds a list of strings (empty when unset). Anything else is refused: a string would otherwise be
    walked one character at a time. With `sha`, as committed there."""
    value = get(cwd, key, sha)
    if value is None:
        return []
    if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
        raise GuardError(f"{key} must be a list of strings in {CONFIG}")
    return value


def setup_commands(cwd: Path, sha: str | None = None) -> list[str]:
    """`setup`: shell strings a fresh worktree runs before the tests (it has no node_modules, no venv), from the
    working tree or as committed at `sha`. rubric passes HEAD: setup runs before its gated commands, so an
    uncommitted entry would change what they measure."""
    value = get(cwd, "setup", sha) or []
    if not isinstance(value, list) or not all(isinstance(c, str) for c in value):
        raise GuardError("setup must be a list of shell strings in the workflow config")
    return value
