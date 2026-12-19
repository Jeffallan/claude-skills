"""`rubric --version` prints the `version` of the plugin.json the archive ships beside (#590)."""

from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess
import sys

import pytest
from tests.conftest import RUBRIC_PYZ, rubric_cli

PLUGIN_JSON = Path(__file__).resolve().parents[2] / "plugin" / ".claude-plugin" / "plugin.json"


def plugin_version() -> str:
    return json.loads(PLUGIN_JSON.read_text())["version"]


def test_version_from_the_archive_is_the_plugin_json_version(tmp_path):
    out = rubric_cli("--version", cwd=tmp_path)
    assert (out.returncode, out.stdout.strip()) == (0, plugin_version()), out.stderr


def test_version_from_source_is_the_plugin_json_version(capsys):
    from rubric.__main__ import main

    with pytest.raises(SystemExit) as exit_info:
        main(["--version"])
    captured = capsys.readouterr()
    assert (exit_info.value.code, captured.out.strip()) == (0, plugin_version()), captured.err


def test_an_archive_without_plugin_json_names_the_missing_file(tmp_path):
    archive = tmp_path / "runtime" / "rubric.pyz"
    archive.parent.mkdir()
    shutil.copy2(RUBRIC_PYZ, archive)
    assert not (tmp_path / ".claude-plugin" / "plugin.json").exists()

    out = _run(archive, "--version", tmp_path)
    assert out.returncode != 0
    assert out.stdout == ""
    assert "plugin.json" in out.stderr, out.stderr

    help_run = _run(archive, "--help", tmp_path)
    assert help_run.returncode == 0, help_run.stderr
    assert help_run.stdout.startswith("usage: rubric")


def _run(archive: Path, arg: str, cwd: Path) -> subprocess.CompletedProcess[str]:
    """Run a copied archive, which `rubric_cli` (bound to the shipped one) can't."""
    return subprocess.run([sys.executable, str(archive), arg], cwd=cwd, capture_output=True, text=True)
