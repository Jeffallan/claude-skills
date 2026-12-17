"""ir-1: writers started in one assistant message each own their item window (scripts/eval_intake_run.py).

Transcripts are built the way `scripts/test-eval-intake.sh` builds its v16 cases (`t_agent`, `s_user`, `s_load`):
one main-session record holding every Agent call, one tool result per call carrying `toolUseResult.agentId`, and
one `agent-<id>.jsonl` sidechain file per writer.
"""

from __future__ import annotations

import json
from pathlib import Path

W1 = (
    "document-codebase",
    "document-file-tree",
    "document-data-model",
    "document-integrations",
    "document-api",
    "document-glossary",
    "document-security",
    "document-user-flow",
    "document-config",
    "document-analytics",
)
SM = "fullstack-dev-skills:spec-miner"
HVS = "writing-with-agents:human-voice"


def at(minute: int) -> str:
    return f"2026-11-12T10:{minute:02d}:00Z"


def proc(cmd: str) -> str:
    return f"Procedure: /p/plugin/references/intake/procedures/{cmd}.md. Write the doc."


def aid(cmd: str) -> str:
    return "a" + cmd.removeprefix("document-").replace("-", "")


def write_jsonl(path: Path, records: list[dict]) -> Path:
    path.write_text("".join(json.dumps(r) + "\n" for r in records), encoding="utf-8")
    return path


def main_session(tmp: Path) -> Path:
    """The goal prompt, one record starting all ten W1 writers, their ten results, and a closing message."""
    calls = [
        {"type": "tool_use", "id": f"tu_{aid(c)}", "name": "Agent", "input": {"subagent_type": "x", "prompt": proc(c)}}
        for c in W1
    ]
    records = [
        {"type": "user", "timestamp": at(0), "message": {"role": "user", "content": "/goal Every item is checked"}},
        {"type": "assistant", "timestamp": at(1), "message": {"content": calls}},
    ]
    for c in W1:
        records.append(
            {
                "type": "user",
                "timestamp": at(1),
                "message": {
                    "role": "user",
                    "content": [
                        {"type": "tool_result", "tool_use_id": f"tu_{aid(c)}", "content": f"agentId: {aid(c)}"}
                    ],
                },
                "toolUseResult": {"agentId": aid(c), "prompt": proc(c), "status": "async_launched"},
            }
        )
    records.append(
        {"type": "assistant", "timestamp": at(9), "message": {"content": [{"type": "text", "text": "wave done"}]}}
    )
    return write_jsonl(tmp / "main.jsonl", records)


def agent(tmp: Path, cmd: str, loads: list[tuple[int, str]]) -> Path:
    """A writer's sidechain transcript: its brief, then its Skill loads at the given minutes."""
    a = aid(cmd)
    records = [
        {
            "type": "user",
            "isSidechain": True,
            "agentId": a,
            "timestamp": at(1),
            "message": {"role": "user", "content": proc(cmd)},
        }
    ]
    for minute, skill in loads:
        records.append(
            {
                "type": "assistant",
                "isSidechain": True,
                "agentId": a,
                "timestamp": at(minute),
                "message": {"content": [{"type": "tool_use", "name": "Skill", "input": {"skill": skill}}]},
            }
        )
    return write_jsonl(tmp / f"agent-{a}.jsonl", records)


def checklist(repo: Path, notes: dict[str, str]) -> None:
    lines = []
    for c in W1:
        lines.append(f"- [x] `intake:{c}`")
        lines.append(f"  2026-11-12: {notes.get(c, 'written; human-voice: no changes')}")
    (repo / "docs").mkdir(parents=True, exist_ok=True)
    (repo / "docs/intake-checklist.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def test_agents_started_in_one_message_each_get_their_own_item(tmp_path: Path) -> None:
    import eval_intake_run as run

    k, j = "document-glossary", "document-api"
    paths = [main_session(tmp_path)]
    for c in W1:
        loads = [(4, HVS)] + ([(3, SM)] if c == j else [])  # only sibling j loads the skill item k names
        paths.append(agent(tmp_path, c, loads))
    checklist(tmp_path, {k: f"written with {SM}; human-voice: {HVS}"})

    tl = run.timeline(paths)
    windows = tl[0]
    assert sorted(c for c, _, _ in windows) == sorted(W1)
    assert all(start < end for _, start, end in windows), windows

    result = run.skills_check(tmp_path, tl)
    assert result["pass"] is False, result
    assert f"not loaded by the end of intake:{k}" in result["detail"], result


def test_a_wave_writers_voice_pass_counts_only_for_its_item(tmp_path: Path) -> None:
    import eval_intake_run as run

    k, other = "document-glossary", "document-api"
    paths = [main_session(tmp_path)]
    for c in W1:
        paths.append(agent(tmp_path, c, [(4, HVS)] if c == k else []))
    checklist(tmp_path, {k: f"written; human-voice: {HVS}", other: f"written; human-voice: {HVS}"})

    tl = run.timeline(paths)
    assert all(start < end for _, start, end in tl[0]), tl[0]

    result = run.voice_check(tmp_path, tl)
    assert result["pass"] is False, result
    assert other in result["detail"] and k not in result["detail"], result
