"""rrf-2: the goal kickoffs and the allow default no longer lean on the ticket guard."""

SPEC_WIDE_END = "names a spec-wide stop from <stops> in that file. "
NORMAL_FINISH = "A Blocked ticket is a normal finish: it needs no BLOCKED: line."


def test_the_batch_kickoff_names_no_guard_skill_or_hook():
    from rubric.batches import kickoff

    text = kickoff("docs/specs/todo/s/goal-prompt.md", ["t-1", "t-2"])
    assert "ticket-guard" not in text
    assert "hook" not in text


def test_the_whole_kickoff_names_no_guard_skill_or_hook():
    from rubric.batches import whole_kickoff

    text = whole_kickoff("docs/specs/todo/s/goal-prompt.md")
    assert "ticket-guard" not in text
    assert "hook" not in text


def test_the_batch_kickoff_accepts_a_blocked_ticket_as_a_normal_finish():
    from rubric.batches import kickoff

    text = kickoff("docs/specs/todo/s/goal-prompt.md", ["t-1"])
    assert SPEC_WIDE_END in text
    assert NORMAL_FINISH in text


def test_the_whole_kickoff_accepts_a_blocked_ticket_as_a_normal_finish():
    from rubric.batches import whole_kickoff

    text = whole_kickoff("docs/specs/todo/s/goal-prompt.md")
    assert SPEC_WIDE_END in text
    assert NORMAL_FINISH in text
    assert text.endswith("Read that file first, and again after any compaction.")


def test_goal_allow_defaults_to_the_skill_tool():
    from rubric.settings import DEFAULTS

    assert DEFAULTS["goal.allow"] == ["Skill"]
