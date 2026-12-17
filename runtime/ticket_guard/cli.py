"""`guard ...` after v0.6.0: a removed command warns, `gate` stops, `hook` is silent, a moved one forwards to rubric.

shortcut: a shim with a fixed end; gr-10 removes it in the release after v0.6.0.
"""

from __future__ import annotations

import sys

REMOVED = (
    "marker",
    "run",
    "rerun",
    "red-replay",
    "tamper-scan",
    "summary",
    "rollup",
    "docs-affected",
    "docs-checked",
    "docs-waivers",
    "test-files",
    "commit-plan",
    "allow-rewrite",
)
MOVED = (
    "tally",
    "plan-check",
    "metrics",
    "launch",
    "run-batches",
    "decide",
    "decisions",
    "docs-check",
    "docs-drift",
    "current-state",
    "spec-status",
    "spec-index",
    "block",
)
USAGE = "usage: guard <command> ...; the ticket guard was removed in v0.6.0, and its moved commands run under rubric"


def _removed(cmd: str) -> str:
    return (
        f"warning: the ticket guard was removed in v0.6.0: guard {cmd} does nothing now; "
        "the rubric review checks the work after the run"
    )


def main(argv: list[str]) -> int:
    """Look only at the first argument: the rest belongs to a command that may no longer parse it."""
    cmd = argv[0] if argv else ""
    if cmd == "hook":
        return 0
    if cmd in REMOVED:
        print(_removed(cmd), file=sys.stderr)
        return 0
    if cmd == "gate":
        print(_removed(cmd) + "; run spec:review to judge the spec", file=sys.stderr)
        return 1
    if cmd in MOVED:
        from rubric.__main__ import main as rubric

        print(f"moved to rubric {cmd}", file=sys.stderr)
        return rubric(argv)
    print(USAGE, file=sys.stderr)
    return 2
