"""#576: the config wizard proposes `--plugin-dir` for a repo that ships the plugin it runs."""

from pathlib import Path

OPERATIONS = Path(__file__).resolve().parents[2] / "plugin/references/adapters/operations.md"


def wizard() -> str:
    return OPERATIONS.read_text(encoding="utf-8").split("\n## Config wizard\n")[1].split("\n## ")[0]


def test_wizard_proposes_plugin_dir_for_a_shipped_manifest() -> None:
    text = wizard()
    assert ".claude-plugin/plugin.json" in text
    assert "--plugin-dir" in text
    assert "goal.extraArgs" in text
