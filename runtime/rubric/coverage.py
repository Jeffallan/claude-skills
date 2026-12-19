"""Coverage: changed lines through diff-cover against the merge base, and overall coverage no lower than there.

The project's coverage command writes Cobertura XML or lcov in a throwaway worktree at each commit; diff-cover reads
either. `--compare-branch` is always the merge-base sha, since diff-cover's own default is origin/main.
"""

from __future__ import annotations

import base64
import configparser
import contextlib
from dataclasses import dataclass, replace
import fnmatch
import html
import io
import os
from pathlib import Path
import re
import shlex
import subprocess
import tempfile
import tomllib
import xml.etree.ElementTree as ET

from rubric import junit, settings
from rubric.gitutil import at_base, code_key, git, git_bytes, kept, put, shell, top, worktree
from rubric.result import FAILED, NOT_MEASURED, PASSED, Check, Result, Tool, lookup, missing
from rubric.structure import changed_code

DIFF_COVER = Tool("diff-cover", "uv tool install diff-cover==12.0.0", pypi="diff-cover", pin="12.0.0")
# diff-cover 12.0.0 has no JSON report flag, so its console report is read: `src/calc.py (25.0%): Missing lines 6-8`
UNCOVERED = re.compile(r"(?m)^(.+?) \([\d.]+%\): Missing lines (.+)$")
# every file diff-cover matched in the report gets a line: `src/app.py (100%)`, or the Missing form above
REPORTED = re.compile(r"(?m)^(\S.*?) \([\d.]+%\)(?::|$)")
DEFAULT_REPORT, DEFAULT_THRESHOLD = "coverage.xml", 80
# the tree that wrote a report, kept as a token so diff-cover's worktree can stand in for it (`--cov=src` names it)
TREE = b"\0rubric-coverage-tree\0"
NO_COMMAND = f"set rubric.coverageCommand in {settings.CONFIG} to a command that writes Cobertura XML or lcov"


@dataclass(frozen=True)
class Measure:
    sha: str
    command: str
    rate: float | None  # percent of lines covered; None when the run gave no report
    problem: str
    diff: subprocess.CompletedProcess[str] | None  # diff-cover's run, when asked for and found
    diff_argv: list[str]
    saved: bytes = b""  # the report the run wrote, so diff-cover reads it without running the command again
    exit_code: int | None = None  # the command's, once it ran
    cases: dict[str, junit.Case] | None = None  # the rubric.junit reports it wrote, which the suite checks reuse


def rate(path: Path) -> float:
    """Percent of lines covered: Cobertura's root line-rate, or lcov's LH over LF."""
    text = path.read_text(encoding="utf-8")
    if text.lstrip().startswith("<"):
        return float(ET.fromstring(text).get("line-rate", "0")) * 100
    found = sum(int(n) for n in re.findall(r"(?m)^LF:(\d+)", text))
    hit = sum(int(n) for n in re.findall(r"(?m)^LH:(\d+)", text))
    return 100.0 * hit / found if found else 100.0


def uncovered(saved: bytes, covered: float) -> float | None:
    """Lines the report counts as not covered: Cobertura's lines-valid less lines-covered (lines-valid at the rate
    when lines-covered is missing), or lcov's LF less LH. None when the report gives no line count."""
    text = saved.replace(TREE, b"").decode("utf-8", errors="replace")  # the run's folder, swapped out when saved
    if text.lstrip().startswith("<"):
        root = ET.fromstring(text)
        valid = root.get("lines-valid")
        if valid is None:
            return None
        hit = root.get("lines-covered")
        return float(valid) - (float(hit) if hit is not None else float(valid) * covered / 100)
    found = sum(int(n) for n in re.findall(r"(?m)^LF:(\d+)", text))
    hit = sum(int(n) for n in re.findall(r"(?m)^LH:(\d+)", text))
    return float(found - hit)


_diffs: dict[tuple[str, ...], Measure] = {}


def measure(cwd: Path, sha: str, base: str | None = None, config: str | None = None) -> Measure | None:
    """The coverage command in a worktree at `sha`, run once per commit, under the coverage.py settings of `config`
    (default `base`); with `base`, diff-cover too, on the report that run wrote. None without a coverage command."""
    command = settings.get(cwd, "rubric.coverageCommand")
    if not command:
        return None
    report = settings.get(cwd, "rubric.coverageReport") or DEFAULT_REPORT
    sha = git(cwd, "rev-parse", sha)
    config = git(cwd, "rev-parse", config or base or sha)
    key = (str(top(cwd)), sha, command, report, config)
    junit_report = settings.get(cwd, "rubric.junit") or ""
    setup = settings.setup_commands(cwd, "HEAD")
    kept_key = ["coverage", code_key(cwd, sha), command, report, config, junit_report, setup]
    got = kept(cwd, kept_key, lambda: _json(_measure(cwd, sha, command, report, config, junit_report, setup)))
    saved = base64.b64decode(got["saved"])
    run = Measure(
        sha, command, got["rate"], got["problem"], None, [], saved, got["exit_code"], junit.load(got["cases"])
    )
    if base is None or run.rate is None:
        return run
    threshold = settings.get(cwd, "rubric.changedLineCoverage") or DEFAULT_THRESHOLD
    diff_key = (*key, str(threshold), base)
    if diff_key not in _diffs:
        _diffs[diff_key] = _diff_cover(cwd, run, report, threshold, base)
    return _diffs[diff_key]


def _json(run: Measure) -> dict:
    saved = base64.b64encode(run.saved).decode()
    return {
        "rate": run.rate,
        "problem": run.problem,
        "saved": saved,
        "exit_code": run.exit_code,
        "cases": junit.dump(run.cases),
    }


def _diff_cover(cwd: Path, run: Measure, report: str, threshold: object, base: str) -> Measure:
    """diff-cover in a fresh worktree at the run's commit, reading the report the run saved."""
    prefix = lookup(DIFF_COVER)
    if prefix is None:
        return run
    argv = [*prefix, report, f"--compare-branch={base}", f"--fail-under={threshold}"]
    with worktree(cwd, run.sha) as wt:
        (wt / report).parent.mkdir(parents=True, exist_ok=True)
        (wt / report).write_bytes(run.saved.replace(TREE, str(wt).encode()))
        diff = subprocess.run(argv, cwd=wt, capture_output=True, text=True, errors="replace", check=False)
    return replace(run, diff=diff, diff_argv=argv)


# coverage.py reads the first of these that holds its settings, and a .coveragerc, even an empty one, ends the search
COVERAGE_CONFIGS = (
    (".coveragerc", b""),
    ("setup.cfg", b"[coverage:"),
    ("tox.ini", b"[coverage:"),
    ("pyproject.toml", b"[tool.coverage"),
)
RC_BLOCKED = (
    "the branch put a folder at .coveragerc, where the base's coverage settings go"  # a symlink there is replaced
)


def _ini_value(value: object) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, list):
        return "".join(f"\n{_ini_value(v)}" for v in value)
    return str(value)


def _as_coveragerc(name: str, data: bytes) -> bytes:
    """coverage.py settings from one of COVERAGE_CONFIGS, as .coveragerc text."""
    if name == ".coveragerc":
        return data
    parser = configparser.ConfigParser(interpolation=None)
    parser.optionxform = str  # type: ignore[assignment,method-assign]  # keys keep their case, as coverage reads them
    if name == "pyproject.toml":
        tables = tomllib.loads(data.decode("utf-8")).get("tool", {}).get("coverage", {})
        for section, values in tables.items():
            if isinstance(values, dict):
                parser[section] = {key: _ini_value(value) for key, value in values.items()}
    else:
        source = configparser.ConfigParser(interpolation=None)
        source.optionxform = str  # type: ignore[assignment,method-assign]
        source.read_string(data.decode("utf-8"))
        for section in source.sections():
            if section.startswith("coverage:"):
                parser[section.removeprefix("coverage:")] = dict(source[section])
    text = io.StringIO()
    parser.write(text)
    return text.getvalue().encode()


def _coverage_settings(cwd: Path, config: str) -> bytes:
    """The coverage.py settings `config` holds, as .coveragerc text, else empty: the branch's own .coveragerc,
    setup.cfg, tox.ini or pyproject.toml never applies (review F102, F106)."""
    for name, marker in COVERAGE_CONFIGS:
        data = at_base(cwd, config, name)
        if data is not None and marker in data:
            try:
                return _as_coveragerc(name, data)
            except (UnicodeDecodeError, ValueError, configparser.Error):  # tomllib's error is a ValueError
                return b""  # coverage.py could not read it at the base either
    return b""


def _measure(
    cwd: Path, sha: str, command: str, report: str, config: str, junit_report: str, setup: list[str]
) -> Measure:
    with worktree(cwd, sha) as wt:
        (wt / report).unlink(missing_ok=True)  # a committed report would pass for this run's
        for stale in junit._files(junit_report, wt) if junit_report else []:
            stale.unlink()
        for cmd in setup:
            if shell(cmd, wt, capture_output=True).returncode != 0:
                return Measure(sha, command, None, f"setup command failed: {cmd}", None, [])
        rc = _coverage_settings(cwd, config)
        # in the worktree, which coverage.py reads first whatever runner wraps it (tox drops COVERAGE_RCFILE), and
        # through COVERAGE_RCFILE, outside the repository
        if not put(wt, ".coveragerc", rc):
            return Measure(sha, command, None, RC_BLOCKED, None, [])
        with tempfile.TemporaryDirectory(prefix="rubric-coverage-") as folder:
            (Path(folder) / ".coveragerc").write_bytes(rc)
            env = {**os.environ, "COVERAGE_RCFILE": str(Path(folder) / ".coveragerc")}
            proc = shell(command, wt, capture_output=True, text=True, errors="replace", env=env)
        ran = {"exit_code": proc.returncode, "cases": None}
        if junit_report:
            with contextlib.suppress(junit.JUnitError):  # no report: the suite checks run rubric.test instead
                ran["cases"] = junit.read(junit_report, wt)
        if proc.returncode != 0:
            return Measure(sha, command, None, f"the coverage command exited {proc.returncode}", None, [], **ran)
        path = wt / report
        if not path.is_file():  # diff-cover exits 1 on a missing report, the code it uses for a failure
            return Measure(sha, command, None, f"the coverage command wrote no {report}", None, [], **ran)
        try:
            covered = rate(path)
        except (ET.ParseError, ValueError) as exc:
            return Measure(sha, command, None, f"cannot read {report}: {exc}", None, [], **ran)
        saved = path.read_bytes()
        for tree in dict.fromkeys((str(wt.resolve()), str(wt))):  # the longer, resolved form first
            saved = saved.replace(tree.encode(), TREE)
        return Measure(sha, command, covered, "", None, [], saved, **ran)


TOOL_CONFIG = re.compile(r"\.config\.(js|mjs|cjs|ts)$")  # tool config no test suite runs (owner, 2026-12-11)
EXCLUDE_KEY = "rubric.coverageExclude"


def split_exclusions(patterns: list[str]) -> tuple[list[str], list[str]]:
    """`rubric.coverageExclude` patterns as (usable, refused). Empty, absolute (a leading `/` or a drive), with a
    `..` part or a backslash, or only wildcards and `/`: refused, since each exempts nothing or everything."""
    usable, refused = [], []
    for p in patterns:
        bad = (
            not p
            or p.startswith("/")
            or re.match(r"[A-Za-z]:", p)
            or ".." in p.split("/")
            or "\\" in p
            or re.fullmatch(r"[*?/]+", p)
        )
        (refused if bad else usable).append(p)
    return usable, refused


def _unmatched(cwd: Path, base: str, stdout: str, saved: bytes) -> list[str]:
    """The changed code files with added lines that neither diff-cover's report nor the coverage report names: their
    lines were not measured. diff-cover leaves out a measured file none of whose added lines is coverable (a comment,
    or a later line of a multi-line statement), so the coverage report's own file names count too."""
    reported = set(REPORTED.findall(stdout)) | _named(saved)
    added = _added(cwd, base)
    return [f for f in changed_code(cwd, base) if f in added and f not in reported]


def _named(saved: bytes) -> set[str]:
    """The tree-relative files a saved report measures: Cobertura's filenames, each joined to every `<source>` in the
    tree that wrote it and taken as it is, or lcov's `SF:` paths."""
    text = saved.decode("utf-8", errors="replace")
    tree = TREE.decode()
    names = {html.unescape(n) for n in re.findall(r'filename="([^"]*)"', text)}
    names |= {n.strip() for n in re.findall(r"(?m)^SF:(.*)$", text)}
    sources = [html.unescape(s) for s in re.findall(r"<source>([^<]*)</source>", text)]
    roots = {""} | {s[len(tree) :].strip("/") for s in sources if s.startswith(tree)}
    return {
        name[len(tree) :].lstrip("/") if name.startswith(tree) else f"{root}/{name}".lstrip("/")
        for name in names
        for root in roots
    }


def _added(cwd: Path, base: str) -> set[str]:
    """The files with added lines since `base`, as diff-cover counts them: a moved file only for the lines its move
    added (renames detected), each name unquoted (-z), as `changed_code` reads it."""
    fields = git_bytes(cwd, "diff", "--numstat", "-z", "-M", base, "HEAD").split(b"\0")
    added, i = set(), 0
    while i < len(fields):
        entry, i = fields[i], i + 1
        if not entry:
            continue
        count, _, rest = entry.split(b"\t", 2)
        if not rest:  # a rename: the old name, then the new one, follow as their own fields
            rest, i = fields[i + 1], i + 2
        if count not in (b"0", b"-"):
            added.add(os.fsdecode(rest))
    return added


def changed_lines_check(cwd: Path, base: str) -> Result:
    """Gating: diff-cover passes the lines changed since `base` at the configured percentage (default 80).

    A changed file no suite measures is left out when it is tool config or matches a `rubric.coverageExclude`
    pattern as committed at `base`, never as the branch sets it; diff-cover's uncovered lines are never left out.
    A malformed key raises, so the check is not measured."""
    head = measure(cwd, "HEAD", base)
    patterns = settings.strings(cwd, EXCLUDE_KEY, base)
    usable, refused = split_exclusions(patterns)
    notes = [f"ignored pattern: {p!r}" for p in refused]
    if settings.get(cwd, EXCLUDE_KEY, "HEAD") != settings.get(cwd, EXCLUDE_KEY, base):
        notes.append(f"{EXCLUDE_KEY} changed on this branch; it takes effect after merge")
    record = _changed_lines(cwd, base, head, usable)
    return replace(record, items=[*record.items, *notes])


def _leave_out(unmatched: list[str], usable: list[str]) -> tuple[list[str], list[str]]:
    """The `left out:` items for unmeasured files that are tool config or match a usable exclusion pattern, and the
    files still unmatched."""
    left_out = [f"left out: {f} (tool config, no suite runs it)" for f in unmatched if TOOL_CONFIG.search(f)]
    rest = []
    for f in (f for f in unmatched if not TOOL_CONFIG.search(f)):
        if hit := next((p for p in usable if fnmatch.fnmatchcase(f, p)), None):
            left_out.append(f"left out: {f} (matched {hit!r}, {EXCLUDE_KEY} at the base)")
        else:
            rest.append(f)
    return left_out, rest


def _changed_lines(cwd: Path, base: str, head: Measure | None, usable: list[str]) -> Result:
    if head is None:
        return changed.result(NOT_MEASURED, NO_COMMAND)
    if head.problem == RC_BLOCKED:  # a branch path that keeps the base's settings out fails, never holds the gate
        return changed.result(FAILED, f"at head: {RC_BLOCKED}", head.command, items=[".coveragerc"])
    if head.rate is None:
        return changed.result(NOT_MEASURED, f"at head: {head.problem}", head.command)
    if head.diff is None:
        return missing(changed, DIFF_COVER)
    command, code = shlex.join(head.diff_argv), head.diff.returncode
    unmatched = _unmatched(cwd, base, head.diff.stdout, head.saved) if code in (0, 1) else []
    left_out, unmatched = _leave_out(unmatched, usable)
    if code == 0 and unmatched:
        reason = f"diff-cover matched no coverage in the report for {', '.join(unmatched)}; check its source paths"
        return changed.result(NOT_MEASURED, reason, command, 0)
    if code == 0:
        return changed.result(PASSED, "changed lines covered", command, 0, left_out)
    if code == 1:
        items = [f"{path}:{lines.replace(' ', '')}" for path, lines in UNCOVERED.findall(head.diff.stdout)]
        return changed.result(FAILED, "changed-line coverage below the threshold", command, 1, items + left_out)
    return changed.result(NOT_MEASURED, f"diff-cover exited {code}", command, code)


def overall_check(cwd: Path, base: str) -> Result:
    """Gating: overall line coverage at head is not lower than at `base`, unless head also has no more uncovered
    lines than the base. Deleting covered code lowers the rate without leaving any line less tested, so it passes."""
    head = measure(cwd, "HEAD", config=base)  # both runs under the base's coverage.py settings
    if head is None:
        return overall.result(NOT_MEASURED, NO_COMMAND)
    was = measure(cwd, base, config=base)
    assert was is not None  # the same coverage command
    for where, run in (("head", head), ("the base", was)):
        if run.problem == RC_BLOCKED:  # as in changed_lines_check
            return overall.result(FAILED, f"at {where}: {RC_BLOCKED}", run.command, items=[".coveragerc"])
        if run.rate is None:
            return overall.result(NOT_MEASURED, f"at {where}: {run.problem}", run.command)
    assert head.rate is not None and was.rate is not None
    command = f"{head.command} at {was.sha[:12]} and {head.sha[:12]}"
    rates = f"{head.rate:.1f}% at head, {was.rate:.1f}% at the base"
    if head.rate < was.rate:
        missed, was_missed = uncovered(head.saved, head.rate), uncovered(was.saved, was.rate)
        if missed is not None and was_missed is not None and missed <= was_missed:
            reason = (
                f"{rates}; the rate fell with no more uncovered lines ({missed:g} at head, {was_missed:g} at the base)"
            )
            return overall.result(PASSED, reason, command, 0)
        reason = f"overall coverage fell from {was.rate:.1f}% at the base to {head.rate:.1f}% at head"
        return overall.result(FAILED, reason, command, 1)
    return overall.result(PASSED, rates, command, 0)


changed = Check("changed-line-coverage", True, lambda ctx, c: changed_lines_check(ctx.cwd, ctx.base))
overall = Check("overall-coverage", True, lambda ctx, c: overall_check(ctx.cwd, ctx.base))
