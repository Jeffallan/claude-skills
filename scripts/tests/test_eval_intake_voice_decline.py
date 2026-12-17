"""human-voice-pass: a note that declines the human-voice skill and records a pass by hand claims no call."""

from __future__ import annotations

NOTE = """# Intake Checklist

- [x] `intake:existing-docs`: inventory
  - 2026-12-12: wrote docs/intake-existing-docs.md. Skills: fullstack-dev-skills:code-documenter; writing-with-agents:human-voice not loaded: the brief didn't name it. human-voice: by hand.
"""


def _voice(tmp_path, note: str, loads: list):
    from eval_intake_run import voice_check

    (tmp_path / "docs").mkdir()
    (tmp_path / "docs/intake-checklist.md").write_text(note, encoding="utf-8")
    return voice_check(tmp_path, ([("existing-docs", 0, 10)], loads, None))


def test_a_declined_skill_with_a_pass_by_hand_passes(tmp_path):
    out = _voice(tmp_path, NOTE, [])
    assert out["pass"] is True, out


def test_a_note_that_claims_the_skill_still_needs_its_call(tmp_path):
    claimed = NOTE.replace(
        "writing-with-agents:human-voice not loaded: the brief didn't name it. human-voice: by hand.",
        "human-voice: writing-with-agents:human-voice.",
    )
    out = _voice(tmp_path, claimed, [])
    assert out["pass"] is False and "no call" in out["detail"], out
