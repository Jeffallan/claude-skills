"""#577: new tickets can be assigned to the owner or labelled, asked once per run."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLUGIN = ROOT / "plugin"


def section(path: Path, start: str, end: str) -> str:
    return path.read_text(encoding="utf-8").split(start)[1].split(end)[0]


def test_approve_offers_assignee_or_label() -> None:
    text = section(PLUGIN / "commands/discovery/approve.md", "\n## Step 2", "\n## Step 4")
    assert "once per run" in text
    assert "assign" in text
    assert "label" in text


def test_complete_offers_assignee_or_label() -> None:
    text = section(PLUGIN / "commands/spec/complete.md", "\n## Step 7", "\n## Report")
    assert "assign" in text
    assert "label" in text


def test_github_create_row_names_assignee_and_label() -> None:
    lines = (PLUGIN / "references/adapters/github-issues.md").read_text(encoding="utf-8").splitlines()
    row = next(line for line in lines if line.startswith("| Create |"))
    assert "--assignee" in row
    assert "--label" in row
    assert "missing" in row
