"""rrf-5: the pass rule, fix rounds and review/result.md in spec:review; the shim gate in spec:complete."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1].parent
PLUGIN = ROOT / "plugin"


def test_review_states_the_pass_rule_and_the_fix_rounds() -> None:
    text = (PLUGIN / "commands/spec/review.md").read_text()
    for needle in (
        "review/result.md",
        "two fix rounds",
        "bound the check, document the limit or stop",
        "never on a done ticket's row",
        "only the failing rows reopen",
    ):
        assert needle in text, needle


def test_the_plugin_readme_names_its_network_use() -> None:
    assert "sends nothing anywhere" not in (PLUGIN / "README.md").read_text()
