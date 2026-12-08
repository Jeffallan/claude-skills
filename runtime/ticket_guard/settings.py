"""Settings from the project's `.claude/workflow-config.json` (missing file or key: defaults)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ticket_guard.errors import CorruptGuardFile, GuardError
from ticket_guard.gitutil import git, require_path_segment, top, write_json

CONFIG = ".claude/workflow-config.json"
DEFAULTS: dict[str, Any] = {
    "specsRoot": "docs/specs",
    "guard.markerWarnHours": 24,
    "guard.verifyWarnSeconds": 90,  # the verify commands run at least twice per ticket
    "guard.greenFailLimit": 3,  # provisional key: answer 84 says "about 3"
    "goal.batchSize": 3,
    # Pre-approves the guard skill in `claude -p`, where a denied Skill call leaves batches unguarded.
    "goal.allow": ["Skill(fullstack-dev-skills:ticket-guard)"],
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
    """A dotted key such as 'guard.markerWarnHours', falling back to DEFAULTS."""
    value: Any = load(cwd, sha)
    for part in key.split("."):
        if not isinstance(value, dict) or part not in value:
            return DEFAULTS.get(key)
        value = value[part]
    return value


def write(cwd: Path, key: str, value: Any) -> None:
    """Set a dotted key in the project's config file and keep every other key. The file must exist and parse."""
    path = top(cwd) / CONFIG
    if not path.is_file():
        raise GuardError(f"no {CONFIG}: run the config wizard first")
    data = load(cwd)
    *parents, last = key.split(".")
    node = data
    for part in parents:
        node = node.setdefault(part, {})
    node[last] = value
    write_json(path, data)


def spec_dir(cwd: Path, spec: str) -> Path:
    """The spec's folder under todo/, or completed/ when it has moved there."""
    require_path_segment(spec, "spec")
    root = top(cwd) / get(cwd, "specsRoot")
    todo = root / "todo" / spec
    done = root / "completed" / spec
    return done if done.is_dir() and not todo.is_dir() else todo
