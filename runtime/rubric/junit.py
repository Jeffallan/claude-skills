"""JUnit XML: read any runner's report, run the suite at a commit, and the two suite checks.

Every runner in the workflow's table can write JUnit XML (some through an add-on), so one reader replaces the
guard's pytest/unittest allow-list. A test is named `classname.name`, the way the report holds it.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import asdict, dataclass
from glob import glob
from pathlib import Path
import xml.etree.ElementTree as ET

from rubric import settings
from rubric.gitutil import code_key, git, kept, shell, top, worktree
from rubric.result import FAILED, NOT_MEASURED, PASSED, Check, Result

HINTS = {
    "pytest": "pytest --junitxml=junit.xml",
    "jest": "npm i -D jest-junit, then jest --reporters=default --reporters=jest-junit",
    "vitest": "vitest run --reporter=junit --outputFile=junit.xml",
    "go": "gotestsum --junitfile junit.xml",
    "dotnet": "dotnet add package JUnitXml.TestLogger, then dotnet test --logger junit",
    "cargo": "cargo nextest run --profile ci, with a [profile.ci.junit] entry in .config/nextest.toml",
    "maven": "Surefire writes target/surefire-reports/TEST-*.xml; set rubric.junit to that glob",
}
SKIPS = ("skipped", "xfail")


class JUnitError(Exception):
    """A report that is missing or cannot be read, or a test name that matches more than one test."""


@dataclass(frozen=True)
class Case:
    id: str
    outcome: str  # passed, failed, error, skipped or xfail
    message: str


@dataclass(frozen=True)
class Run:
    sha: str
    command: str
    exit_code: int
    cases: dict[str, Case] | None  # None when no report could be read
    problem: str  # why cases is None, or why the run did not reach the tests


def _files(spec: Path | str, root: Path | None) -> list[Path]:
    path = Path(spec) if root is None or Path(spec).is_absolute() else root / spec
    if path.is_dir():
        return sorted(path.rglob("*.xml"))
    if path.is_file():
        return [path]
    return sorted(Path(p) for p in glob(str(path), recursive=True))


def _case(node: ET.Element) -> Case:
    classname, name = node.get("classname", ""), node.get("name", "")
    cid = f"{classname}.{name}" if classname else name
    for tag, outcome in (("failure", "failed"), ("error", "error"), ("skipped", "skipped")):
        child = node.find(tag)
        if child is not None:
            if tag == "skipped" and child.get("type") == "pytest.xfail":
                outcome = "xfail"
            message = child.get("message") or (child.text or "").strip().split("\n", 1)[0]
            if tag == "error" and not classname and message == "collection failure":
                cid = f"{name} (collection failure)"  # pytest names the module here: no test name may match it
            return Case(cid, outcome, message)
    return Case(cid, "passed", "")


def read(spec: Path | str, root: Path | None = None) -> dict[str, Case]:
    """Every test case in one report file, a folder of them, or a glob (relative to `root`)."""
    files = _files(spec, root)
    if not files:
        raise JUnitError(f"no JUnit report at {spec}")
    cases: dict[str, Case] = {}
    for path in files:
        shown = path.relative_to(root).as_posix() if root and path.is_relative_to(root) else path.name
        try:
            data = path.read_bytes()
            if b"<!DOCTYPE" in data.upper():  # no JUnit writer emits one; refusing it keeps out entity expansion
                raise JUnitError(f"cannot read the JUnit report {shown}: it carries a DOCTYPE")
            root_element = ET.fromstring(data)
        except (ET.ParseError, OSError) as exc:
            raise JUnitError(f"cannot read the JUnit report {shown}: {exc}") from exc
        cases |= {c.id: c for c in map(_case, root_element.iter("testcase"))}
    return cases


def _normal(name: str) -> str:
    """`tests/test_app.py::Cls::test_x` as the report names it: `tests.test_app.Cls.test_x`."""
    if "::" not in name:
        return name
    path, _, rest = name.partition("::")
    return path.removesuffix(".py").replace("/", ".") + "." + rest.replace("::", ".")


def _bare(cid: str) -> str:
    return cid.split("[", 1)[0]


def match(name: str, ids: list[str]) -> list[str]:
    """The report's ids a caller's test name means: the full id, or a unique dotted suffix of one; a name without
    `[` also matches its parametrised cases."""
    want = _normal(name)
    key = (lambda i: i) if "[" in want else _bare
    found = [i for i in ids if key(i) == want]
    if found:
        return found
    found = [i for i in ids if key(i).endswith("." + want)]
    if len({_bare(i) for i in found}) > 1:
        raise JUnitError(f"{name} is ambiguous: {', '.join(sorted({_bare(i) for i in found}))}")
    return found


def removed_or_skipped(base: dict[str, Case], head: dict[str, Case], allow: list[str] | None = None) -> list[str]:
    """Tests at the base missing at head, and tests skipped or xfail at head that were not at the base."""
    allowed = {i for name in allow or [] for i in match(name, [*base, *head])}
    items = [f"{cid}: removed" for cid in sorted(base) if cid not in head and cid not in allowed]
    for cid in sorted(head):
        case = head[cid]
        was = base.get(cid)
        if case.outcome in SKIPS and (was is None or was.outcome not in SKIPS) and cid not in allowed:
            items.append(f"{cid}: {case.outcome} at head ({case.message})")
    return items


def runners(cwd: Path) -> list[str]:
    """The test runners this project uses, by the files at its root."""
    root = top(cwd)
    package = root / "package.json"
    text = package.read_text(encoding="utf-8") if package.is_file() else ""
    return [
        runner
        for runner, present in (
            ("vitest", '"vitest"' in text),
            ("jest", '"jest"' in text),
            ("go", (root / "go.mod").is_file()),
            ("cargo", (root / "Cargo.toml").is_file()),
            ("dotnet", any(root.glob("*.csproj")) or any(root.glob("*.sln"))),
            ("maven", (root / "pom.xml").is_file()),
            ("pytest", any((root / f).is_file() for f in ("pyproject.toml", "setup.cfg", "pytest.ini", "tox.ini"))),
        )
        if present
    ]


def runner_hint(cwd: Path) -> str:
    """The add-on that makes this project's runner write JUnit XML."""
    hints = "; ".join(f"{r}: {HINTS[r]}" for r in (runners(cwd) or list(HINTS)))
    return f"set rubric.test in {settings.CONFIG} to a command that writes JUnit XML ({hints})"


def suite_run(cwd: Path, sha: str, base: str | None = None) -> Run | None:
    """The cases at `sha`: from the coverage command's run when it wrote the `rubric.junit` reports (one run per
    commit, under `base`'s coverage settings), else `setup` then `rubric.test` in a throwaway worktree; None when
    `rubric.test` is not set. Kept per commit, so the RED, coverage and shuffle checks reuse it."""
    from rubric import coverage  # coverage reads JUnit through this module

    command = settings.get(cwd, "rubric.test")
    if not command:
        return None
    shared = coverage.measure(cwd, sha, config=base)
    if shared is not None and shared.cases is not None:
        return Run(shared.sha, shared.command, shared.exit_code, shared.cases, "")
    return run_at(cwd, git(cwd, "rev-parse", sha), command, settings.get(cwd, "rubric.junit") or "")


def run_at(
    cwd: Path, sha: str, command: str, report: str, overlay: Callable[[Path], None] | None = None, overlaid: str = ""
) -> Run:
    """`setup` then `command` at `sha`, with `overlay` applied first; kept on disk by every input, `overlaid` standing
    for what the overlay writes."""
    setup = settings.setup_commands(cwd, "HEAD")
    key = ["junit", code_key(cwd, sha), command, report, setup, overlaid]  # a docs-only commit reuses the run
    run = kept(cwd, key, lambda: _json(_run_at(cwd, sha, command, report, setup, overlay)))
    return Run(sha, run["command"], run["exit_code"], load(run["cases"]), run["problem"])


def dump(cases: dict[str, Case] | None) -> list[list[str]] | None:
    """Cases as JSON, for the runs kept on disk."""
    return None if cases is None else [[c.id, c.outcome, c.message] for c in cases.values()]


def load(data: list[list[str]] | None) -> dict[str, Case] | None:
    return None if data is None else {c[0]: Case(*c) for c in data}


def _json(run: Run) -> dict:
    return {**asdict(run), "cases": dump(run.cases)}


def _run_at(
    cwd: Path, sha: str, command: str, report: str, setup: list[str], overlay: Callable[[Path], None] | None
) -> Run:
    with worktree(cwd, sha) as wt:
        if overlay is not None:
            overlay(wt)
        for stale in _files(report, wt) if report else []:  # a committed report would pass for this run's
            stale.unlink()
        for cmd in setup:
            proc = shell(cmd, wt, capture_output=True, text=True, errors="replace")
            if proc.returncode != 0:
                return Run(sha, cmd, proc.returncode, None, f"setup command failed: {cmd}")
        proc = shell(command, wt, capture_output=True, text=True, errors="replace")
        if not report:
            return Run(sha, command, proc.returncode, None, "no JUnit report: rubric.junit is not set")
        try:
            return Run(sha, command, proc.returncode, read(report, wt), "")
        except JUnitError as exc:
            return Run(sha, command, proc.returncode, None, str(exc))


def suite_check(cwd: Path, base: str | None = None) -> Result:
    """Gating: the suite exits 0 at head. Without a report it still gates on the exit code."""
    run = suite_run(cwd, "HEAD", base)
    if run is None:
        return suite.result(NOT_MEASURED, runner_hint(cwd))
    if run.exit_code == 0:
        return suite.result(PASSED, f"exit 0 at {run.sha[:12]}", run.command, 0)
    bad = [f"{c.id}: {c.outcome}" for c in (run.cases or {}).values() if c.outcome in ("failed", "error")]
    reason = run.problem or f"exit {run.exit_code} at {run.sha[:12]}"
    return suite.result(FAILED, reason, run.command, run.exit_code, bad)


def removed_check(cwd: Path, base: str, allow: list[str] | None = None) -> Result:
    """Gating: no test the base ran is missing at head, and none is newly skipped or xfail, unless allowed."""
    head_run = suite_run(cwd, "HEAD", base)
    if head_run is None:
        return removed.result(NOT_MEASURED, runner_hint(cwd))
    base_run = suite_run(cwd, base, base)
    assert base_run is not None  # the same rubric.test as the head run
    command = f"{head_run.command} at {base_run.sha[:12]} and {head_run.sha[:12]}"
    for run in (head_run, base_run):
        if run.cases is None:
            return removed.result(NOT_MEASURED, f"at {run.sha[:12]}: {run.problem}", command)
    assert head_run.cases is not None and base_run.cases is not None
    try:
        items = removed_or_skipped(base_run.cases, head_run.cases, allow)
    except JUnitError as exc:  # an ambiguous --allow name
        return removed.result(NOT_MEASURED, str(exc), command)
    if items:
        return removed.result(FAILED, f"{len(items)} test(s) removed or newly skipped", command, 1, items)
    return removed.result(PASSED, f"{len(head_run.cases)} tests, none removed or newly skipped", command, 0)


suite = Check("suite", True, lambda ctx, c: suite_check(ctx.cwd, ctx.base))
removed = Check("tests-removed", True, lambda ctx, c: removed_check(ctx.cwd, ctx.base, ctx.options.get("allow")))
