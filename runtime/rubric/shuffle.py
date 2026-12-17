"""One suite run in random order, its seed recorded: shown, never gating (owner decision row 20)."""

from __future__ import annotations

from pathlib import Path
import random

from rubric import junit, settings
from rubric.gitutil import git, shell, worktree
from rubric.result import FAILED, NOT_MEASURED, PASSED, Check, Result

NO_SHUFFLE = "has no shuffle"
HINTS = {
    # the opt-in plugin, run ephemerally: an installed shuffle-always plugin would reorder the owner's every run
    "pytest": "uv run --with pytest-random-order pytest -p random_order --random-order-seed={seed}",
    "jest": "jest --randomize --seed={seed}",
    "vitest": "vitest run --sequence.shuffle --sequence.seed={seed}",
    "go": "go test -shuffle={seed} ./...",
    "maven": "mvn test -Dsurefire.runOrder=random -Dsurefire.runOrder.random.seed={seed}",
    "cargo": f"cargo nextest {NO_SHUFFLE}",
    "dotnet": f"NUnit and xUnit {NO_SHUFFLE} within a class",
}


def _hint(cwd: Path) -> str:
    found = junit.runners(cwd) or list(HINTS)
    hints = "; ".join(f"{r}: {HINTS[r]}" for r in found if r in HINTS)
    return f"set rubric.testShuffled in {settings.CONFIG}, with {{seed}} where the seed goes ({hints})"


def check(cwd: Path, seed: int | None = None) -> Result:
    """Shown only: rubric.testShuffled with the seed put in, run in a throwaway worktree at HEAD."""
    template = settings.get(cwd, "rubric.testShuffled")
    if not template:
        return shuffled.result(NOT_MEASURED, _hint(cwd))
    seed = random.randrange(1, 2**31) if seed is None else seed
    command = template.replace("{seed}", str(seed))
    with worktree(cwd, git(cwd, "rev-parse", "HEAD")) as wt:
        for cmd in settings.setup_commands(cwd, "HEAD"):
            setup = shell(cmd, wt, capture_output=True, text=True, errors="replace")
            if setup.returncode != 0:
                return shuffled.result(NOT_MEASURED, f"setup command failed: {cmd}", cmd, setup.returncode)
        proc = shell(command, wt, capture_output=True, text=True, errors="replace")
    status = PASSED if proc.returncode == 0 else FAILED
    return shuffled.result(status, f"seed {seed}: exit {proc.returncode}", command, proc.returncode)


shuffled = Check("shuffled", False, lambda ctx, c: check(ctx.cwd, ctx.options.get("seed")))
