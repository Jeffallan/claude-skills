"""Lint, format and types on the branch, and the project's optional layer rules.

Each runs in a throwaway worktree at HEAD, so a fixer hook or a formatting command never touches the owner's tree.
"""

from __future__ import annotations

import json
from pathlib import Path
import re
import shlex
import subprocess

from rubric import settings
from rubric.errors import GuardError
from rubric.gitutil import git, prepared_head, shell, worktree
from rubric.result import FAILED, NOT_APPLICABLE, NOT_MEASURED, PASSED, Check, Result, Tool, lookup, missing
from rubric.security import SEMGREP

PRE_COMMIT = Tool("pre-commit", "uv tool install pre-commit==4.2.0", pypi="pre-commit", pin="4.2.0")
# pre-commit 4.2.0: `no TODO markers....Failed`, `- hook id: no-todo`, then `src/domain/money.py:5: ...` lines
HOOK = re.compile(r"(?ms)^[^\n]*\.Failed\n- hook id: (\S+)\n(.*?)(?=^[^\n]*\.{3,}|\Z)")
FILE_LINE = re.compile(r"(?m)^([^\s:-][^:\n]*):\d+")


def _precommit_items(output: str) -> list[str]:
    items = []
    for hook, body in HOOK.findall(output):
        files = list(dict.fromkeys(FILE_LINE.findall(body)))
        items += [f"{hook}: {f}" for f in files] or [f"{hook}: failed"]
    return items


def _setup(cwd: Path, wt: Path) -> Result | None:
    """`setup` in the fresh worktree first, as the suite runs do: lint often needs installed dependencies."""
    for cmd in settings.setup_commands(cwd, "HEAD"):
        proc = shell(cmd, wt, capture_output=True, text=True, errors="replace")
        if proc.returncode != 0:
            return lint.result(
                NOT_MEASURED, f"setup command failed: {cmd}: exit {proc.returncode}", cmd, proc.returncode
            )
    return None


def lint_check(cwd: Path, base: str) -> Result:
    """Gating: every `rubric.lint` command passes at HEAD, or else pre-commit passes on the files changed since the
    base. Neither configured is not applicable."""
    try:
        commands = settings.strings(cwd, "rubric.lint")
    except GuardError as exc:
        return lint.result(NOT_MEASURED, str(exc))
    head = git(cwd, "rev-parse", "HEAD")
    if commands:
        failed = []
        with worktree(cwd, head) as wt:
            if (unready := _setup(cwd, wt)) is not None:
                return unready
            for cmd in commands:  # every one, even after a failure: one fix round sees them all
                proc = shell(cmd, wt, capture_output=True, text=True, errors="replace")
                if proc.returncode != 0:
                    failed.append(f"{cmd}: exit {proc.returncode}")
        if failed:
            return lint.result(
                FAILED, f"{len(failed)} of {len(commands)} command(s) failed", "; ".join(commands), 1, failed
            )
        return lint.result(PASSED, f"{len(commands)} command(s) passed", "; ".join(commands), 0)
    if git(cwd, "cat-file", "-t", f"{head}:.pre-commit-config.yaml", check=False) != "blob":
        return lint.result(NOT_APPLICABLE, f"no rubric.lint in {settings.CONFIG} and no .pre-commit-config.yaml")
    prefix = lookup(PRE_COMMIT)
    if prefix is None:
        return missing(lint, PRE_COMMIT)
    argv = [*prefix, "run", "--from-ref", base, "--to-ref", "HEAD"]
    with worktree(cwd, head) as wt:
        if (unready := _setup(cwd, wt)) is not None:
            return unready
        proc = subprocess.run(argv, cwd=wt, capture_output=True, text=True, errors="replace", check=False)
    command = shlex.join(argv)
    if proc.returncode == 0:
        return lint.result(PASSED, "pre-commit passed on the changed files", command, 0)
    items = _precommit_items(proc.stdout)
    if not items:
        return lint.result(
            NOT_MEASURED, f"pre-commit exited {proc.returncode} and named no failed hook", command, proc.returncode
        )
    return lint.result(FAILED, f"{len(items)} hook failure(s)", command, proc.returncode, items)


def layers_check(cwd: Path, base: str) -> Result:
    """Gating: the project's semgrep layer rules (`rubric.layerRules`) find no violation new since `base`."""
    rules = settings.get(cwd, "rubric.layerRules")
    if not rules:
        return layers.result(NOT_APPLICABLE, f"no rubric.layerRules in {settings.CONFIG}")
    prefix = lookup(SEMGREP)
    if prefix is None:
        return missing(layers, SEMGREP)
    # nosemgrep comments never count: one the base had sits on a violation the baseline already holds
    argv = [*prefix, "scan", "--baseline-commit", base, "--config", rules, "--error", "--disable-nosem"]
    argv += ["--metrics=off", "--json"]
    with prepared_head(cwd, base, commit=True) as wt:  # semgrep's baseline scan needs a clean tree
        proc = subprocess.run(argv, cwd=wt, capture_output=True, text=True, errors="replace", check=False)
    command = shlex.join(argv)
    try:
        results = json.loads(proc.stdout)["results"]
    except (ValueError, KeyError, TypeError):
        return layers.result(
            NOT_MEASURED, f"semgrep exited {proc.returncode} with no readable JSON", command, proc.returncode
        )
    if proc.returncode not in (0, 1):
        return layers.result(NOT_MEASURED, f"semgrep exited {proc.returncode}", command, proc.returncode)
    items = [f"{r['path']}:{r['start']['line']} {r['check_id']}" for r in results]
    if items:
        return layers.result(FAILED, f"{len(items)} layer rule violation(s)", command, proc.returncode, items)
    return layers.result(PASSED, "no layer rule violation", command, proc.returncode)


lint = Check("lint", True, lambda ctx, c: lint_check(ctx.cwd, ctx.base))
layers = Check("layer-rules", True, lambda ctx, c: layers_check(ctx.cwd, ctx.base))
