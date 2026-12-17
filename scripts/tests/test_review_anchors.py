"""rrf-9: one anchor file per judgment item, each shipped flag-only."""

from pathlib import Path
import re

ANCHORS = Path(__file__).resolve().parents[2] / "plugin/references/review/anchors"
IDS = [f"C{i}" for i in range(1, 13)] + [f"D{i}" for i in range(1, 6)]


def _file(item: str) -> Path:
    return ANCHORS / f"{item[0].lower()}{int(item[1:]):02d}.md"


def test_every_item_has_an_anchor_file_with_its_id():
    for item in IDS:
        path = _file(item)
        assert path.is_file(), f"{path} is missing"
        assert path.read_text().startswith(f"# {item}: "), path


def test_each_anchor_file_has_three_levels_with_one_example_each():
    for item in IDS:
        text = _file(item).read_text()
        levels = re.split(r"(?m)^## ([012])\n", text)
        assert levels[1::2] == ["0", "1", "2"], item
        for body in levels[2::2]:
            assert len(re.findall(r"(?m)^Example: ", body)) == 1, item


def test_each_anchor_file_ships_flag_only():
    for item in IDS:
        text = _file(item).read_text()
        assert "\n**Status:** flag-only\n" in text, item
        kind = "code" if item.startswith("C") else "docs"
        assert f"\n**Kind:** {kind}\n" in text, item
