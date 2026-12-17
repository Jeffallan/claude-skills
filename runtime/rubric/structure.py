"""Structure deltas against the merge base: no new function over the complexity limit (lizard) and no new clone
(jscpd). Both read the committed trees through throwaway worktrees, so uncommitted files never count."""

from __future__ import annotations

import json
from pathlib import Path
import re
import shlex
import subprocess
import tempfile

from rubric import settings
from rubric.gitutil import JSCPD_CONFIGS, git, git_paths, prepared_head, worktree
from rubric.metrics import CODE, TOOLS
from rubric.result import FAILED, NOT_MEASURED, PASSED, Check, Result, Tool, lookup, missing

LIZARD = Tool("lizard", TOOLS["lizard"][3], pypi="lizard", pin="1.26.1")
JSCPD = Tool("jscpd", TOOLS["jscpd"][3], npm="jscpd", pin="5.4.3")
# lizard 1.26.1 -w: `src/app.py:5: warning: tangled has 17 NLOC, 20 CCN, 89 token, 8 PARAM, 17 length, 0 ND`
WARNING = re.compile(r"(?m)^(.+?):(\d+): warning: (.+?) has .*?(\d+) CCN")
DEFAULT_CCN, DEFAULT_TOKENS = 15, 50


def changed_code(cwd: Path, base: str) -> list[str]:
    """Code files added, changed or renamed between `base` and HEAD."""
    return [p for p in git_paths(cwd, "diff", "--name-only", "--diff-filter=AMR", base, "HEAD") if p.endswith(CODE)]


def _warnings(argv: list[str], wt: Path) -> tuple[list[tuple[str, str, str, str]], subprocess.CompletedProcess[str]]:
    """(file, function, line, CCN) for every warning: a list, since methods of two classes share a bare name."""
    proc = subprocess.run(argv, cwd=wt, capture_output=True, text=True, check=False)
    return [(f, fn, line, ccn) for f, line, fn, ccn in WARNING.findall(proc.stdout)], proc


def _renamed(cwd: Path, base: str) -> dict[str, str]:
    """Head path -> base path for each file git sees as renamed between the base and HEAD."""
    lines = git(cwd, "diff", "-M", "--name-status", "--diff-filter=R", base, "HEAD").splitlines()
    return {parts[2]: parts[1] for parts in (line.split("\t") for line in lines) if len(parts) == 3}


def _new(at_head: list[tuple[str, str, str, str]], at_base: list[tuple[str, str, str, str]]):
    """The head warnings beyond the base's count for the same (file, function); of those, ones on a line the base
    had flagged are taken as the old ones."""
    new = []
    for key in dict.fromkeys((f, fn) for f, fn, _, _ in at_head):
        here = [w for w in at_head if w[:2] == key]
        there = [w for w in at_base if w[:2] == key]
        extra = len(here) - len(there)
        if extra > 0:
            lines = {w[2] for w in there}
            ranked = [w for w in here if w[2] in lines] + [w for w in here if w[2] not in lines]
            new += ranked[-extra:]
    return sorted(new)


def complexity_check(cwd: Path, base: str) -> Result:
    """Gating: no function over the CCN limit at head that was not over it at the base. lizard's exit never gates."""
    files = changed_code(cwd, base)
    if not files:
        return complexity.result(PASSED, "no changed code files")
    prefix = lookup(LIZARD)
    if prefix is None:
        return missing(complexity, LIZARD)
    ccn = str(settings.get(cwd, "rubric.ccn") or DEFAULT_CCN)
    head_argv = [*prefix, "-C", ccn, "-w", *files]
    with prepared_head(cwd, base) as wt:  # lizard reads ./whitelizard.txt
        at_head, proc = _warnings(head_argv, wt)
    if proc.returncode != 0 and not at_head:
        return complexity.result(
            NOT_MEASURED,
            f"lizard exited {proc.returncode} and printed no warning",
            shlex.join(head_argv),
            proc.returncode,
        )
    renamed = _renamed(cwd, base)
    as_base = {f: renamed.get(f, f) for f in files}  # a renamed file is compared with its base path
    existing = [f for f in files if git(cwd, "cat-file", "-t", f"{base}:{as_base[f]}", check=False) == "blob"]
    at_base: list[tuple[str, str, str, str]] = []
    if existing:
        with worktree(cwd, base) as wt:
            found, _ = _warnings([*prefix, "-C", ccn, "-w", *(as_base[f] for f in existing)], wt)
        to_head = {as_base[f]: f for f in existing}
        at_base = [(to_head.get(f, f), fn, line, n) for f, fn, line, n in found]
    new = _new(at_head, at_base)
    command = shlex.join(head_argv) + f", and on the base for {len(existing)} file(s)"
    if new:
        items = [f"{f}::{fn} (line {line}, CCN {n})" for f, fn, line, n in new]
        return complexity.result(FAILED, f"{len(new)} new function(s) over CCN {ccn}", command, proc.returncode, items)
    return complexity.result(PASSED, f"no new function over CCN {ccn}", command, proc.returncode)


def duplication_check(cwd: Path, base: str) -> Result:
    """Gating: jscpd finds no clone at head that the base did not have. Never `--threshold`, which measures the
    whole tree."""
    prefix = lookup(JSCPD)
    if prefix is None:
        return missing(duplication, JSCPD)
    tokens = str(settings.get(cwd, "rubric.minTokens") or DEFAULT_TOKENS)
    with tempfile.TemporaryDirectory(
        prefix="rubric-jscpd-"
    ) as scratch:  # outside the repository: the report quotes the code
        return _duplication(prefix, tokens, base, cwd, Path(scratch))


def _duplication(prefix: list[str], tokens: str, base: str, cwd: Path, out: Path) -> Result:
    argv = [*prefix, "--min-tokens", tokens, "--baseline-from-ref", base, "--fail-on-new-clones"]
    argv += ["--reporters", "json", "--output", str(out), "--silent", "."]
    with prepared_head(cwd, base) as wt:  # the base's jscpd config, and no ignore file
        config = wt / JSCPD_CONFIGS[0]
        if config.is_symlink() or not config.is_file():  # jscpd would read the branch's next config instead
            reason = f"the branch put a folder or symlink at {JSCPD_CONFIGS[0]}, where the base's jscpd config goes"
            return duplication.result(FAILED, reason, items=[JSCPD_CONFIGS[0]])
        results = (wt / str(settings.get(cwd, "specsRoot"))).rglob("review/check.json")  # specs' records share text
        for doc in [*wt.rglob("*.md"), *wt.rglob("*.mdx"), *results]:  # docs repeat text by design (owner ruling)
            if doc.is_file() or doc.is_symlink():
                doc.unlink()
        proc = subprocess.run(argv, cwd=wt, capture_output=True, text=True, check=False)
    command = shlex.join(argv)
    if proc.returncode == 0:
        return duplication.result(PASSED, f"no new clone of {tokens} tokens or more", command, 0)
    if proc.returncode != 1:
        return duplication.result(NOT_MEASURED, f"jscpd exited {proc.returncode}", command, proc.returncode)
    try:
        report = json.loads((out / "jscpd-report.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return duplication.result(FAILED, "new clones, and no readable jscpd report to name them", command, 1)
    items = [
        f"{d['firstFile']['name']}:{d['firstFile']['start']}-{d['firstFile']['end']} and "
        f"{d['secondFile']['name']}:{d['secondFile']['start']}-{d['secondFile']['end']} ({d['tokens']} tokens)"
        for d in report.get("duplicates", [])
        if d.get("isNew")
    ]
    return duplication.result(FAILED, f"{len(items)} new clone(s) of {tokens} tokens or more", command, 1, items)


complexity = Check("complexity", True, lambda ctx, c: complexity_check(ctx.cwd, ctx.base))
duplication = Check("duplication", True, lambda ctx, c: duplication_check(ctx.cwd, ctx.base))


def whole_tree_complexity(cwd: Path, rev: str = "HEAD") -> tuple[int | None, str]:
    """(functions over the CCN limit in the whole tree at `rev`, the command), no base diff; None without lizard."""
    prefix = lookup(LIZARD)
    if prefix is None:
        return None, f"lizard is not installed (install: {LIZARD.hint})"
    ccn = str(settings.get(cwd, "rubric.ccn") or DEFAULT_CCN)
    argv = [*prefix, "-C", ccn, "-w", "."]
    with worktree(cwd, rev) as wt:
        found, _ = _warnings(argv, wt)
    return len(found), shlex.join(argv)


def whole_tree_clones(cwd: Path, rev: str = "HEAD") -> tuple[int | None, str]:
    """(clones of the token limit or more in the whole tree at `rev`, Markdown aside, the command); None without
    jscpd or a readable report. The report quotes the code, so it goes to a temporary folder outside the repo."""
    prefix = lookup(JSCPD)
    if prefix is None:
        return None, f"jscpd is not installed (install: {JSCPD.hint})"
    tokens = str(settings.get(cwd, "rubric.minTokens") or DEFAULT_TOKENS)
    with tempfile.TemporaryDirectory(prefix="rubric-jscpd-") as scratch, worktree(cwd, rev) as wt:
        argv = [*prefix, "--min-tokens", tokens, "--ignore", "**/*.md,**/*.mdx", "--reporters", "json"]
        argv += ["--output", scratch, "--silent", "."]
        subprocess.run(argv, cwd=wt, capture_output=True, text=True, check=False)
        try:
            report = json.loads((Path(scratch) / "jscpd-report.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None, shlex.join(argv)
    return len(report.get("duplicates", [])), shlex.join(argv)
