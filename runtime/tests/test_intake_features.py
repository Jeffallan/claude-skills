"""Characterization tests from intake:testing-features for the guard.

Each test pins what the code does today.
"""

from __future__ import annotations

import json
from pathlib import Path
import re

from conftest import guard_cli
from ticket_guard import cli, settings

ROOT = Path(__file__).resolve().parents[2]


# --- parity: the hook names live in the parser and in the plugin's hooks.json ---


def test_every_hook_the_plugin_registers_is_a_guard_subcommand_and_the_reverse():
    hooks = json.loads((ROOT / "plugin" / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]
    called = {
        re.search(r"guard\.pyz\\?\" hook ([a-z-]+)$", entry["command"]).group(1)
        for groups in hooks.values()
        for group in groups
        for entry in group["hooks"]
    }
    assert called == set(cli.HOOKS)


def test_documented_defaults_are_what_an_empty_config_gives(git_repo):
    assert {key: settings.get(git_repo.root, key) for key in settings.DEFAULTS} == {
        "specsRoot": "docs/specs",
        "guard.markerWarnHours": 24,
        "guard.verifyWarnSeconds": 90,
        "guard.greenFailLimit": 3,
        "goal.batchSize": 3,
        "goal.allow": ["Skill(fullstack-dev-skills:ticket-guard)"],
        "goal.permissionMode": "auto",
    }
    assert settings.get(git_repo.root, "docsRoot") is None  # its default lives at the call site


def test_a_config_that_is_not_json_is_refused_with_exit_1(git_repo):
    git_repo.write(".claude/workflow-config.json", "{not json")
    result = guard_cli("docs-drift", cwd=git_repo.root)
    assert result.returncode == 1
    assert ".claude/workflow-config.json does not parse" in result.stderr
