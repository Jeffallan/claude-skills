"""#574: spec:triage cuts from an approved base branch, and spec:create rebases onto it."""

from pathlib import Path
import re

COMMANDS = Path(__file__).resolve().parents[2] / "plugin/commands/spec"


def section(name: str, start: str, end: str) -> str:
    return (COMMANDS / name).read_text(encoding="utf-8").split(start)[1].split(end)[0]


def has_word_base(text: str) -> bool:
    """The word "base", never inside "rebase"."""
    return re.search(r"\bbase\b", text) is not None


def test_write_step_cuts_from_the_approved_base() -> None:
    approval = section("triage.md", "\n## Step 4", "\n## Step 5")
    write = section("triage.md", "\n## Step 5", "\n## Report")
    assert "Base:" in approval
    assert has_word_base(write)
    assert "origin/<default-branch>" not in write


def test_spec_create_rebases_onto_the_spec_base() -> None:
    setup = section("create.md", "\n## Setup\n", "\n## Step 1")
    assert has_word_base(setup)
    assert "git rebase origin/<default-branch>" not in setup
