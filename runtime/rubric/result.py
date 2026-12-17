"""The result record, the check list and order, tool lookup and the "not measured" rule.

Each check returns one Result: its command, exit code, status and reason, whether it gates, and the items that
failed. A tool that cannot be found makes its check "not measured" with an install hint; a gating check that was not
measured flags the run and never passes it.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from pathlib import Path
import shlex
import shutil
import subprocess
from typing import Any

PASSED, FAILED, NOT_MEASURED, NOT_APPLICABLE = "passed", "failed", "not measured", "not applicable"
FLAGGED = "flagged"
PROBE_SECONDS = 120


@dataclass
class Result:
    check: str
    command: str
    exit_code: int | None
    status: str
    reason: str
    gating: bool
    items: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Context:
    """What every check reads: the repository, the base the deltas compare against, and caller-supplied inputs."""

    cwd: Path
    base: str
    options: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Check:
    name: str
    gating: bool
    fn: Callable[[Context, Check], Result]

    def result(
        self,
        status: str,
        reason: str = "",
        command: str = "",
        exit_code: int | None = None,
        items: list[str] | None = None,
    ) -> Result:
        return Result(self.name, command, exit_code, status, reason, self.gating, list(items or []))


@dataclass(frozen=True)
class Tool:
    """An analysis tool: its command, install hint, and the package uvx (pypi) or npx (npm) can run, pinned."""

    name: str
    hint: str
    pypi: str | None = None
    npm: str | None = None
    pin: str | None = None


# Filled in order by rubric.checks, which the command line imports.
CHECKS: list[Check] = []

_found: dict[Tool, list[str] | None] = {}


def _probe(argv: list[str]) -> bool:
    try:
        proc = subprocess.run([*argv, "--help"], capture_output=True, text=True, timeout=PROBE_SECONDS, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return False
    # markdownlint-cli2 prints its help and exits 2, so a help naming the tool counts as found too; stdout only,
    # since uvx and npx name a tool they cannot find on stderr
    return proc.returncode == 0 or Path(argv[-1]).name in proc.stdout


def lookup(tool: Tool) -> list[str] | None:
    """The argv prefix that runs the tool: PATH first, then the pinned package uvx or npx already holds offline."""
    if (exe := shutil.which(tool.name)) is not None:
        return [exe]
    if tool not in _found:
        argv = None
        uvx, npx = shutil.which("uvx"), shutil.which("npx")
        if tool.pypi and tool.pin and uvx:
            argv = [uvx, "--offline", "--from", f"{tool.pypi}=={tool.pin}", tool.name]
        elif tool.npm and tool.pin and npx:
            argv = [npx, "--no", "--package", f"{tool.npm}@{tool.pin}", "--", tool.name]
        _found[tool] = argv if argv and _probe(argv) else None
    return _found[tool]


def missing(check: Check, tool: Tool) -> Result:
    return check.result(NOT_MEASURED, f"{tool.name} is not installed (install: {tool.hint})")


def command_check(ctx: Context, check: Check, tool: Tool, args: list[str]) -> Result:
    """Run a tool on the repository: exit 0 passes, any other code fails; a missing tool is not measured."""
    prefix = lookup(tool)
    if prefix is None:
        return missing(check, tool)
    argv = [*prefix, *args]
    proc = subprocess.run(argv, cwd=ctx.cwd, capture_output=True, text=True, check=False)
    status = PASSED if proc.returncode == 0 else FAILED
    return check.result(status, f"exit {proc.returncode}", shlex.join(argv), proc.returncode)


def run_all(ctx: Context, checks: list[Check]) -> list[Result]:
    """Every check, in order; one that raises is not measured and the rest still run."""
    results = []
    for check in checks:
        try:
            results.append(check.fn(ctx, check))
        except Exception as exc:  # one broken check must not hide the others' failures
            results.append(check.result(NOT_MEASURED, f"the check raised {type(exc).__name__}: {exc}"))
    return results


def overall(results: list[Result]) -> str:
    """Any gating failure fails; else any gating check not measured flags; else passed."""
    gating = [r.status for r in results if r.gating]
    if FAILED in gating:
        return FAILED
    if NOT_MEASURED in gating:
        return FLAGGED
    return PASSED
