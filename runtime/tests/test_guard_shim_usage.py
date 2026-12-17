"""The guard shim's edge cases outside gr-4's RED: a call with no command (guard-removal-rv-5, grader item C8)."""

from __future__ import annotations


def test_guard_with_no_arguments_prints_usage_and_exits_two(capsys):
    from ticket_guard.__main__ import main as guard

    capsys.readouterr()
    code = guard([])
    out = capsys.readouterr()
    assert (code, out.out) == (2, "")
    assert out.err.startswith("usage: guard")
