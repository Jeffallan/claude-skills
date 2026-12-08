"""RED and GREEN wrappers: run the ticket's check, save the log, append the evidence record."""

from __future__ import annotations

import hashlib
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import time
from typing import Any

from ticket_guard import evidence, files, marker, settings
from ticket_guard.errors import GuardError
from ticket_guard.gitutil import guard_dir, head, require_path_segment, top

RED_TYPES = ("test", "stand-in", "refactor")
# Exit codes and output that mean the tests never ran: pytest 2 (interrupted), 4 (usage), 5 (none collected).
COLLECTION_EXITS = frozenset({2, 4, 5})
COLLECTION_ERROR = re.compile(
    r"error collecting|errors during collection|no tests ran|no tests found|"
    r"SyntaxError|Failed to load|Cannot find module",
    re.IGNORECASE,
)
# The runner never started: shell 126/127, `python -m <runner>` without it installed, or a shell
# "not found". A test's own import error prints the module quoted, so it still counts as RED.
RUNNER_EXITS = frozenset({126, 127})
RUNNER_MISSING = re.compile(r"(?m): No module named [\w.]+$|: command not found$|^sh: \d+: \S+: not found$")
# Words a runner prints when a test fails, in a report that may name no file.
FAILURE_REPORT = re.compile(r"fail|error|assert|not ok", re.IGNORECASE)


def _test_link(command: list[str], output: str, tests: list[str]) -> str | None:
    """How the run is tied to the changed test files.

    "verified" when the command or its output names one (repo path, file name, or the name without its
    extension, as a module or class appears), "unverified" when the output reports a failure and names
    none, None when nothing shows a test ran.

    shortcut: a name match, not proof that the named file's own tests failed; upgrade to parsing each
    runner's report if a run is found recording RED for tests that never failed.
    """
    seen = " ".join(command) + "\n" + output
    if any(name in seen for rel in tests for name in (rel, Path(rel).name, Path(rel).stem)):
        return "verified"
    return "unverified" if FAILURE_REPORT.search(output) else None


def active(cwd: Path) -> dict[str, Any]:
    data = marker.read(cwd)
    if data is None:
        raise GuardError("no marker: run `guard marker start` first")
    return data


def execute(
    cwd: Path,
    ticket: str,
    phase: str,
    command: list[str],
    echo: bool = True,
    run_in: Path | None = None,
) -> dict[str, Any]:
    """Run `command` from the repo root (or `run_in`), save its log, return the run fields."""
    require_path_segment(ticket, "ticket")
    root = run_in or top(cwd)
    started = evidence.now()
    shell = len(command) == 1  # one argument is a shell string, as in workflow-config `verify`
    clock = time.monotonic()
    proc = subprocess.run(
        command[0] if shell else command,
        cwd=root,
        shell=shell,
        capture_output=True,
        text=True,
        check=False,
    )
    duration = round(time.monotonic() - clock, 1)
    output = proc.stdout + proc.stderr
    log = guard_dir(cwd) / "logs" / f"{ticket}-{phase}-{started.replace(':', '')}.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text(output, encoding="utf-8")
    if echo:
        sys.stdout.write(output[-4000:])
    return {
        "phase": phase,
        "command": " ".join(command),
        "argv": command,
        "cwd": str(root),
        "exit_code": proc.returncode,
        "head_sha": head(root),
        "tree_hash": files.tree_hash(root),
        "log_path": str(log),
        "log_sha256": hashlib.sha256(output.encode()).hexdigest(),
        "started_at": started,
        "duration_s": duration,
        "output": output,
    }


def latest(records: list[dict[str, Any]], phase: str, valid_only: bool = True) -> dict[str, Any] | None:
    for rec in reversed(records):
        if rec.get("event") == "run" and rec.get("phase") == phase and (not valid_only or rec.get("valid", True)):
            return rec
    return None


PYTEST_FAILED = re.compile(r"(?m)^(?:FAILED|ERROR) ([^\s:]+)::(.+?)(?: - .*)?$")
UNITTEST_FAILED = re.compile(r"(?m)^(?:FAIL|ERROR): (\w+) \(([\w.]+)\)$")
# What the failed-test check reads. Anything outside these lists makes the command not recognised.
# Every other character may mean something to the shell (a brace, a wildcard, a tilde), so it is never plain.
PLAIN_WORD = re.compile(r"[A-Za-z0-9_./:=,+@-]+")
PLAIN_VALUE = re.compile(r"[A-Za-z0-9_./:=,+@ -]+")  # the value of -k, -m or -p may be several quoted words
LEADING_CD = re.compile(r"cd +([A-Za-z0-9_./-]+) +&& +(.+)")  # read from the text itself, before any unquoting
PYTHON_3N = re.compile(r"python3\.[0-9]+")
PLAIN_START = re.compile(r"[A-Za-z0-9_./]")  # a path, node id or module name, never an option, `@file` or wildcard
PYTEST_FLAG = re.compile(r"-q|-v|-vv|-x|-s|-l|--lf|--ff|-ra|-rN|--no-header|--tb=[a-z]+|--maxfail=[0-9]+")
PYTEST_VALUE = frozenset({"-k", "-m", "-p"})
UNITTEST_FLAGS = frozenset({"-v", "-q", "-f", "-b"})


def _run_folder(command: list[str]) -> str | None:
    """The folder a plain pytest or unittest command ran in, relative to the repo root ("" for the root).

    None for every other command: the failed-test check then accepts the run and records `not checked`.
    """
    # shortcut: only the command text is read, so a plugin, a conftest, an ini file or the environment that moves
    # the runner goes unseen; upgrade if a plain command is found reporting paths from another folder
    words, folder = command, ""
    if len(command) == 1:  # one argument is a shell string
        if "\n" in command[0] or "\r" in command[0]:
            return None  # a line break splits commands for the shell and only words for shlex
        into = LEADING_CD.fullmatch(command[0])
        folder = into[1] if into else ""
        if folder.startswith(("/", "-")) or ".." in folder.split("/"):
            return None
        if into and os.environ.get("CDPATH") and not folder.startswith("./"):
            return None  # the shell looks the folder up under CDPATH first
        try:
            words = shlex.split(into[2] if into else command[0])
        except ValueError:  # a quote shlex cannot close
            return None
    if not all(PLAIN_VALUE.fullmatch(word) for word in words):
        return None
    if words[:2] in (["uv", "run"], ["poetry", "run"]):
        words = words[
            2:
        ]  # the bare prefix only: an option of uv or poetry after it is no runner, so it falls out below
    if words[:1] in (["pytest"], ["py.test"]):
        runner, args = "pytest", words[1:]
    elif (
        len(words) >= 3
        and words[1] == "-m"
        and words[2] in ("pytest", "unittest")
        and (words[0] in ("python", "python3") or (words[2] == "pytest" and PYTHON_3N.fullmatch(words[0])))
    ):
        runner, args = words[2], words[3:]
    else:
        return None
    value = False  # the last word was an option that takes the next one
    for arg in args:
        if value or not arg.startswith("-"):
            if not PLAIN_START.match(arg) or (runner == "unittest" and arg.lower() == "discover"):
                return None
            if not value and not PLAIN_WORD.fullmatch(arg):
                return None
            value = False
        elif runner == "pytest" and arg in PYTEST_VALUE:
            value = True
        elif not (PYTEST_FLAG.fullmatch(arg) if runner == "pytest" else arg in UNITTEST_FLAGS):
            return None
    return None if value else folder


def _failed_tests(root: Path, command: list[str], output: str) -> tuple[list[str], bool]:
    """The failing tests a pytest or unittest run names, as sorted `<repo path>::<name>`, and whether each name mapped.

    Empty and False when the command is not one the guard recognises.
    """
    folder = _run_folder(command)
    if folder is None:
        return [], False
    base = root / folder

    def repo_path(candidates: list[str]) -> str | None:
        found = {(base / candidate).resolve() for candidate in candidates}
        found = {path for path in found if path.is_file() and path.is_relative_to(root.resolve())}
        return found.pop().relative_to(root.resolve()).as_posix() if len(found) == 1 else None

    failed, whole = set(), True
    for path, name in PYTEST_FAILED.findall(output):
        if rel := repo_path([path]):
            failed.add(f"{rel}::{name}")
        else:
            whole = False
    for name, dotted in UNITTEST_FAILED.findall(output):
        parts = dotted.split(".")  # module, then class and method: drop trailing parts until a file exists
        if rel := repo_path(["/".join(parts[:end]) + ".py" for end in range(len(parts), 0, -1)]):
            failed.add(f"{rel}::{name}")
        else:
            whole = False
    return sorted(failed), whole


def red(cwd: Path, command: list[str], kind: str = "test") -> dict[str, Any]:
    data = active(cwd)
    ticket = data["ticket"]
    plan = (settings.spec_dir(cwd, data["spec"]) / "implementation-plan.md").relative_to(top(cwd))
    patterns = files.ticket_patterns(cwd, data.get("test_patterns"), data["start_sha"])
    is_test = files.test_matcher(patterns)
    changed = [p for p in files.changed_since(cwd, data["start_sha"]) if p != plan.as_posix()]
    tests = [p for p in changed if is_test(p)]
    reason = None
    if kind == "test":
        others = [p for p in changed if not is_test(p)]
        if others:
            reason = f"non-test files changed before RED: {', '.join(others)}"
        elif not tests:
            reason = "no new or changed test files since the start SHA"
    elif kind == "refactor":
        tests = files.all_tests(cwd, patterns)
    run: dict[str, Any] = {}
    link = None
    failed: list[str] | str | None = None  # None: the check did not apply
    if reason is None:
        run = execute(cwd, ticket, "red", command)
        output = run.pop("output")
        if kind == "refactor":
            if run["exit_code"] != 0:
                reason = "a refactor ticket's stand-in needs the full suite passing before the change"
        elif run["exit_code"] == 0:
            reason = "the check passed; RED needs a failing test"
        elif run["exit_code"] in RUNNER_EXITS or RUNNER_MISSING.search(output):
            reason = "the test runner did not start (missing command or module), so nothing failed"
        elif kind == "test" and (run["exit_code"] in COLLECTION_EXITS or COLLECTION_ERROR.search(output)):
            reason = "the failure looks like a collection or import error, not a failing test"
        elif kind == "test":
            link = _test_link(command, output, tests)
            if link is None:
                reason = "nothing in the command or its output shows the changed test files ran"
            elif link == "unverified" and data["mode"] == "goal":
                reason = "the output names none of the changed test files; a goal run needs a failure that names one"
            else:
                found, whole = _failed_tests(top(cwd), command, output)
                stray = next((test for test in found if test.split("::", 1)[0] not in tests), None)
                failed = found if stray or (found and whole) else "not checked"
                if stray:
                    path = stray.split("::", 1)[0]
                    reason = f"RED is not valid: {stray} failed, and this ticket did not add or change {path}"
    return evidence.append(
        cwd,
        ticket,
        "run",
        **({"phase": "red", "command": " ".join(command)} | run),
        red_type=kind,
        test_files=tests,
        test_files_digest=files.digest(cwd, tests),
        test_file_digests={rel: files.digest(cwd, [rel]) for rel in tests},
        test_link=link,
        failed_tests=failed,
        valid=reason is None,
        reason=reason,
    )


def green(cwd: Path, command: list[str], source: str = "wrapper", echo: bool = True) -> dict[str, Any]:
    data = active(cwd)
    ticket = data["ticket"]
    recs = evidence.current(cwd, ticket)
    red_rec = latest(recs, "red")
    if red_rec is None:
        raise GuardError("no valid RED record for this ticket; record RED first")
    run = execute(cwd, ticket, "green", command, echo)
    run.pop("output")
    tests = red_rec["test_files"]
    digest = files.digest(cwd, tests)
    changed, amended = _changed_and_amended(cwd, data, recs, red_rec, digest)
    return evidence.append(
        cwd,
        ticket,
        "run",
        **run,
        source=source,
        test_files=tests,
        test_files_digest=digest,
        tests_changed=bool(changed - amended),
        amended_tests=sorted(changed & amended),
    )


def _changed_and_amended(
    cwd: Path, data: dict[str, Any], recs: list[dict[str, Any]], red_rec: dict[str, Any], digest: str
) -> tuple[set[str], set[str]]:
    """The frozen tests changed since RED, and those an owner-approved amendment after RED covers."""
    if digest == red_rec["test_files_digest"]:
        return set(), set()
    tests = red_rec["test_files"]
    after_red = recs[next(i for i, r in enumerate(recs) if r is red_rec) + 1 :]
    events = {"amendment_applied"}
    per_file = red_rec.get("test_file_digests")
    if per_file is None:
        # shortcut: RED from a build before per-file digests can't say which file changed, so an attended
        # amendment request counts and every frozen file is treated as changed; drop once those runs are done.
        changed = set(tests)
        if data["mode"] == "attended":
            events.add("amendment_requested")
    else:
        changed = {rel for rel in tests if files.digest(cwd, [rel]) != per_file.get(rel)}
    amended = {
        r["file"] for r in after_red if r["event"] in events and r.get("owner_ticket", data["ticket"]) == data["ticket"]
    }
    if per_file is None and amended & changed:
        return amended & changed, amended
    return changed, amended
