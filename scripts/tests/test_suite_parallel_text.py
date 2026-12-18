"""The suite and the coverage runs use parallel workers (rubric-review-flow rv-9)."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def recipe(target: str) -> str:
    text = (ROOT / "Makefile").read_text(encoding="utf-8")
    return text.split(f"\n{target}:")[1].split("\n\n")[0]


def test_rubric_test_runs_pytest_with_xdist():
    line = recipe("rubric-test")
    assert "pytest-xdist" in line and "-n auto" in line


def test_scripts_test_runs_pytest_with_xdist():
    line = recipe("scripts-test")
    assert "pytest-xdist" in line and "-n auto" in line


def test_the_coverage_command_runs_in_parallel_under_the_base_settings():
    config = json.loads((ROOT / ".claude/workflow-config.json").read_text(encoding="utf-8"))
    command = config["rubric"]["coverageCommand"]
    assert "pytest-cov" in command and "-n auto" in command
    assert '--cov-config="${COVERAGE_RCFILE' in command
