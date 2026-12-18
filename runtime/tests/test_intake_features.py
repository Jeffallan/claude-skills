"""Characterization tests from intake:testing-features for the guard.

Each test pins what the code does today.
"""

from __future__ import annotations

from pathlib import Path

from conftest import rubric_cli
from rubric import settings

ROOT = Path(__file__).resolve().parents[2]


# --- parity: the hook names live in the parser and in the plugin's hooks.json ---


def test_documented_defaults_are_what_an_empty_config_gives(git_repo):
    assert {key: settings.get(git_repo.root, key) for key in settings.DEFAULTS} == {
        "specsRoot": "docs/specs",
        "goal.batchSize": 3,
        "goal.allow": ["Skill"],
        "goal.permissionMode": "auto",
    }
    assert settings.get(git_repo.root, "docsRoot") is None  # its default lives at the call site


def test_a_config_that_is_not_json_is_refused_with_exit_1(git_repo):
    git_repo.write(".claude/workflow-config.json", "{not json")
    result = rubric_cli("docs-drift", cwd=git_repo.root)
    assert result.returncode == 1
    assert ".claude/workflow-config.json does not parse" in result.stderr
