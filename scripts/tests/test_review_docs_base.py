"""#615: spec:review, spec:complete and the doc writer run `rubric check --docs` on its default base, which follows the
branch's recorded spec base, instead of passing the merge base with the default branch."""

from pathlib import Path
import re

import pytest

PLUGIN = Path(__file__).resolve().parents[2] / "plugin"
FILES = [
    PLUGIN / "commands/spec/review.md",
    PLUGIN / "commands/spec/complete.md",
    PLUGIN / "references/review/doc-writer.md",
]


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.name)
def test_rubric_check_docs_takes_no_merge_base(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    assert "rubric check --docs" in text
    assert not re.search(r"rubric [a-z-]+[^`\n]*--base <merge-base>", text)


@pytest.mark.parametrize("path", FILES[:2], ids=lambda p: p.name)
def test_the_merge_base_is_the_one_rubric_check_uses(path: Path) -> None:
    assert "the merge base `rubric check` uses" in path.read_text(encoding="utf-8")
