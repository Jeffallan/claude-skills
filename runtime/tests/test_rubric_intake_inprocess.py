"""The intake check tests again, in this process, so coverage traces `rubric intake-check` (intake-rubric-rv-3).

The gate tests run the built archive in a subprocess, as a caller does, which coverage cannot follow. Here every one
of their scenarios runs once more through `rubric.__main__.main` with the module's `rubric_cli` (and the seeded
failing check's launcher) swapped for an in-process call; the scenarios and their assertions are the originals.
"""

from __future__ import annotations

import contextlib
import io
import os
from pathlib import Path
import subprocess

import pytest
from tests import (
    test_rubric_final_gate,
    test_rubric_harness_gate,
    test_rubric_intake_gate,
    test_rubric_tests_gate,
)

MODULES = (test_rubric_intake_gate, test_rubric_harness_gate, test_rubric_tests_gate, test_rubric_final_gate)


def in_process(*args: str, cwd: Path, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    """`rubric <args>` run by this interpreter in `cwd`, its output captured as the subprocess would print it."""
    from rubric import gitutil
    from rubric.__main__ import main

    out, err, before = io.StringIO(), io.StringIO(), Path.cwd()
    gitutil._kept.clear()  # a new process starts with an empty in-memory cache
    os.chdir(cwd)
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(list(args))
    finally:
        os.chdir(before)
    return subprocess.CompletedProcess(list(args), code, out.getvalue(), err.getvalue())


def seeded_in_process(repo, name: str = "docs") -> subprocess.CompletedProcess[str]:
    """The gate test's seeded failing check, appended in this process instead of a launcher's."""
    from rubric import intake, result

    def always_fails(ctx, check):
        return check.result(result.FAILED, "seeded failure", items=["intake:document-api"])

    seeded = result.Check("seeded", True, always_fails)
    intake.CHECKS["docs"].append(seeded)
    try:
        return in_process("intake-check", name, cwd=repo.root)
    finally:
        intake.CHECKS["docs"].remove(seeded)


CASES = [
    (module, name)
    for module in MODULES
    for name in dir(module)
    if name.startswith("test_") and callable(getattr(module, name))
]


@pytest.mark.parametrize(("module", "name"), CASES, ids=[f"{m.__name__.split('.')[-1]}::{n}" for m, n in CASES])
def test_scenario_in_process(module, name, tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(module, "rubric_cli", in_process, raising=False)
    if hasattr(module, "seeded"):
        monkeypatch.setattr(module, "seeded", seeded_in_process)
    getattr(module, name)(tmp_path)
