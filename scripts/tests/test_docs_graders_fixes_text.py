"""rv-25 addition: the final-head docs graders' fixes (verify caching, rubric.junit, buf on the network, the key count)."""

from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
TRACKER = ROOT / "docs/TRACKER_SETUP.md"
COMMANDS = ROOT / "docs/WORKFLOW_COMMANDS.md"
CONFIG = ROOT / "docs/operations/configuration.md"
NETWORK = [
    ROOT / "docs/architecture/external-integrations.md",
    ROOT / "docs/intake-existing-docs.md",
    ROOT / "plugin/README.md",
]
WORDS = {13: "thirteen", 14: "fourteen", 15: "fifteen", 16: "sixteen", 17: "seventeen"}


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def test_verify_can_be_cached_and_call_the_plugins_rubric() -> None:
    for path in (TRACKER, COMMANDS):
        text = read(path)
        assert "rubric cached -- <command>" in text, path
        assert "--no-cache" in text, path
        assert 'uv run -q --no-project --python ">=3.11"' in text and "runtime/rubric.pyz" in text, path


def test_rubric_junit_is_named_next_to_rubric_test() -> None:
    for path in (TRACKER, COMMANDS):
        line = next(line for line in read(path).splitlines() if "`rubric.test`" in line)
        assert "`rubric.junit`" in line, path


def test_buf_is_on_every_network_list() -> None:
    for path in NETWORK:
        line = next(line for line in read(path).splitlines() if "reaches the network only through the tools" in line)
        assert "buf" in line, path


def test_the_rubric_key_count_matches_the_table() -> None:
    text = read(CONFIG)
    keys = set(re.findall(r"^\| `(rubric\.\w+)`", text, re.MULTILINE))
    assert f"any of the {WORDS[len(keys)]} `rubric.*` keys" in text
