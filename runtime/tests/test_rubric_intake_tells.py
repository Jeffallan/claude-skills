"""tell_problems reads fences by the guard's one fence rule, `plan.fenced` (#604)."""

from __future__ import annotations

import pytest
from tests.conftest import GitRepo
from tests.test_guard_tally import FENCES_THE_OLD_READERS_GOT_WRONG

SEC = "docs/security/security.md"
TELL_LINE = "The check runs once \u2014 then stops.\n"


def test_a_tell_after_a_nested_fence_is_reported(git_repo: GitRepo) -> None:
    from rubric import intake

    # the inner fence opens without closing, so a fence-toggle ends the doc inside a fence
    git_repo.write(SEC, "# Security\n\n````markdown\n```python\ncode\n````\n\n" + TELL_LINE)
    assert intake.tell_problems(git_repo.root) == [f"{SEC}:8"]


@pytest.mark.parametrize(
    "fence",
    ["```\n{}```\n", "````\n{}````\n", "~~~\n{}~~~\n", "```text\n{}```\n", *FENCES_THE_OLD_READERS_GOT_WRONG],
)
def test_a_tell_inside_a_fence_is_not_reported(git_repo: GitRepo, fence: str) -> None:
    from rubric import intake

    git_repo.write(SEC, "# Security\n\n" + fence.format(TELL_LINE) + "\nPlain prose.\n")
    assert intake.tell_problems(git_repo.root) == []
