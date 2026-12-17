"""Owner rulings a v0.5.4 guard wrote and current ones stay readable: `rubric decisions export` writes both (gr-1, AC20)."""

from __future__ import annotations

import json

# v0.5.4's shape: no `kind`, no `digest`.
OLD = {"row": "F1", "status": "wontfix", "spec": "demo", "at": "2026-11-01T10:00:00Z"}
NEW = {
    "row": "R1",
    "status": "accepted",
    "spec": "demo",
    "at": "2026-12-01T10:00:00Z",
    "kind": "changed",
    "digest": "abc123",
    "session_id": "owner-1",
    "session_source": "environment",
}


def test_old_and_new_rulings_are_exported(git_repo, capsys):
    from rubric.__main__ import main

    store = git_repo.root / git_repo.git("rev-parse", "--git-common-dir") / "ticket-guard" / "decisions.jsonl"
    store.parent.mkdir(parents=True, exist_ok=True)
    store.write_text("".join(json.dumps(r) + "\n" for r in (OLD, NEW)), encoding="utf-8")
    try:
        code = main(["decisions", "export", "demo"])
    except SystemExit as exc:  # argparse refuses a command it does not know
        code = exc.code
    assert code == 0, capsys.readouterr().err
    out = git_repo.root / "docs/specs/todo/demo/review/decisions.jsonl"
    assert [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines()] == [OLD, NEW]
