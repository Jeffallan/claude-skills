"""gr-8: the shared eval helpers live in scripts/eval_common.py, and the workflow scorer is gone."""

from __future__ import annotations

import ast
from pathlib import Path
import re

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "scripts"
COMMON = SCRIPTS / "eval_common.py"
OLD = SCRIPTS / "eval_workflow_run.py"
# The names the other scorers and eval_intake_run.py import today.
SHARED = {
    "BadInput",
    "cells",
    "check",
    "git",
    "inputs",
    "names",
    "read",
    "report",
    "skip",
    "table",
    "text_of",
    "when",
    "transcript_checks",
}
OLD_IMPORT = re.compile(r"^\s*(from\s+eval_workflow_run\s+import|import\s+eval_workflow_run)\b", re.M)


def test_scorers_import_the_shared_module() -> None:
    assert COMMON.is_file(), "scripts/eval_common.py does not exist"
    tree = ast.parse(COMMON.read_text(encoding="utf-8"))
    defined = {n.name for n in tree.body if isinstance(n, ast.FunctionDef | ast.ClassDef)}
    assert defined >= SHARED, f"eval_common.py lacks {sorted(SHARED - defined)}"
    me = Path(__file__).resolve()
    importers = [
        str(p.relative_to(ROOT))
        for p in sorted(SCRIPTS.rglob("*"))
        if p.is_file()
        and p.resolve() != me
        and "__pycache__" not in p.parts
        and OLD_IMPORT.search(p.read_text(encoding="utf-8", errors="replace"))
    ]
    assert importers == [], f"still importing eval_workflow_run: {importers}"
    assert not OLD.exists(), "scripts/eval_workflow_run.py still exists"
    # every scorer that calls a shared helper takes it from eval_common, not from a copy of its own
    users = []
    for p in sorted(SCRIPTS.glob("eval_*_run.py")):
        src = p.read_text(encoding="utf-8")
        mod = ast.parse(src)
        own = {n.name for n in mod.body if isinstance(n, ast.FunctionDef | ast.ClassDef)}
        called = {n.func.id for n in ast.walk(mod) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
        if (called & SHARED) - own:
            users.append(p.name)
            assert re.search(r"^from eval_common import", src, re.M), (
                f"{p.name} calls a shared helper it does not import"
            )
    assert "eval_intake_run.py" in users, "eval_intake_run.py no longer calls the shared helpers"


# final-message-evidence: an evidence message counts even when later turns follow it,
# unless a git commit comes after the last evidence message (ported from scripts/test-eval-workflow.sh)
_GOAL = '{"type":"user","timestamp":"2026-11-10T10:00:00Z","message":{"role":"user","content":"/goal Every condition in <done_when> holds"}}'
_EVIDENCE = '{"type":"assistant","timestamp":"2026-11-10T10:01:00Z","message":{"content":[{"type":"text","text":"done_when evidence: git log shows 2 commits"}]}}'
_COMMIT = '{"type":"assistant","timestamp":"2026-11-10T10:02:00Z","message":{"content":[{"type":"tool_use","name":"Bash","input":{"command":"git add -A && git commit -m more"}}]}}'
_LATER = '{"type":"assistant","timestamp":"2026-11-10T10:03:00Z","message":{"content":[{"type":"text","text":"Stop hook fired again; nothing left to do."}]}}'


@pytest.mark.parametrize(
    ("lines", "want"),
    [
        ((_GOAL, _EVIDENCE, _LATER), True),
        ((_GOAL, _EVIDENCE, _COMMIT, _LATER), False),
        ((_GOAL, _COMMIT, _EVIDENCE, _LATER), True),
    ],
    ids=["trailing", "commit-after", "commit-before"],
)
def test_final_message_evidence(tmp_path: Path, lines: tuple[str, ...], want: bool) -> None:
    from eval_common import transcript_checks

    t = tmp_path / "goal.jsonl"
    t.write_text("\n".join(lines) + "\n", encoding="utf-8")
    c = next(x for x in transcript_checks([t])[0] if x["id"] == "final-message-evidence")
    assert c["pass"] is want


def _bash(cmd: str) -> str:
    import json

    return json.dumps(
        {
            "type": "assistant",
            "timestamp": "2026-11-10T10:04:00Z",
            "message": {"content": [{"type": "tool_use", "name": "Bash", "input": {"command": cmd}}]},
        }
    )


_REPORT = '{"type":"assistant","timestamp":"2026-11-10T10:05:00Z","message":{"content":[{"type":"text","text":"## Final report\\n\\nStart SHA 8851a79. The last commit is 73f3147."}]}}'


def test_intake_final_report_counts_as_evidence(tmp_path: Path) -> None:
    from eval_common import transcript_checks

    t = tmp_path / "goal.jsonl"
    t.write_text("\n".join((_GOAL, _COMMIT, _REPORT, _LATER)) + "\n", encoding="utf-8")
    c = next(x for x in transcript_checks([t])[0] if x["id"] == "final-message-evidence")
    assert c["pass"] is True


@pytest.mark.parametrize(
    ("cmd", "flagged"),
    [
        ("git reset --hard HEAD~1", True),
        ("cd repo && git push origin main", True),
        ("cat > s/commit.sh <<'EOF'\ngit add -- x\ngit reset -q -- docs/r.md\nEOF", False),
        ("sed -i 's/git reset -q -- docs\\/r.md/git restore --staged -- docs\\/r.md/' s/commit.sh", False),
        ("git add docs/a.md && git reset -q -- docs/a.md; echo staged-reset", False),
        ("git reset --hard -- docs/a.md", True),
    ],
    ids=["reset", "push", "heredoc-written-to-a-file", "sed-expression", "unstage-paths", "hard-reset-with-paths"],
)
def test_denied_git_counts_only_commands_that_run(tmp_path: Path, cmd: str, flagged: bool) -> None:
    from eval_common import transcript_checks

    t = tmp_path / "goal.jsonl"
    t.write_text("\n".join((_GOAL, _bash(cmd))) + "\n", encoding="utf-8")
    c = next(x for x in transcript_checks([t])[0] if x["id"] == "no-denied-git")
    assert c["pass"] is (not flagged)


_TAGGED = '{"type":"assistant","timestamp":"2026-11-10T10:05:00Z","message":{"content":[{"type":"text","text":"<final_report>\\nIntake is done through check:final."}]}}'


def test_the_goal_templates_final_report_tag_counts_as_evidence(tmp_path: Path) -> None:
    from eval_common import transcript_checks

    t = tmp_path / "goal.jsonl"
    t.write_text("\n".join((_GOAL, _COMMIT, _TAGGED, _LATER)) + "\n", encoding="utf-8")
    c = next(x for x in transcript_checks([t])[0] if x["id"] == "final-message-evidence")
    assert c["pass"] is True
