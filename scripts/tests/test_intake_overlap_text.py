"""ir-5: the next writer starts before the commit, commits stage only the item's files, and slow work runs in the background."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INTAKE = ROOT / "plugin/commands/intake.md"
IREF = ROOT / "plugin/references/intake"
RULES = IREF / "rules.md"


def lines(*paths: Path) -> list[str]:
    return [x for p in paths for x in p.read_text(encoding="utf-8").splitlines()]


def has_line(paths: tuple[Path, ...], *parts: str) -> bool:
    return any(all(p in x for p in parts) for x in lines(*paths))


def test_next_writer_starts_before_the_commit() -> None:
    session = (INTAKE, RULES)
    text = "\n".join(lines(*session))
    assert "Start the next writer only after the current item is committed" not in text
    assert has_line(session, "next writer", "report is in")
    assert has_line(session, "git add --", "Changed files:")
    assert has_line(session, "git add", "never", "`-A`", "`.`", "`-f`")
    assert has_line(session, "git diff --cached --name-only", "subset")
    for bad in ("git add -A", "git add .", "git add -f", "git add --all"):
        assert bad not in text, bad


def test_background_work_is_named() -> None:
    assert has_line((INTAKE, RULES), "suite", "background")
    assert has_line((IREF / "procedures/testing-owasp.md",), "scanner", "background", "batch")
    assert has_line((IREF / "procedures/create-system-description.md",), "final check", "suite", "background")
