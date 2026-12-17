"""rv-11: red runs once, at the end of spec:review, and spec:complete trusts a passed result when no code changed."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REVIEW = (ROOT / "plugin/commands/spec/review.md").read_text()
COMPLETE = (ROOT / "plugin/commands/spec/complete.md").read_text()
DIFF = "`git diff --name-only <its Head>..HEAD` touches nothing outside the spec's folder"


def section(text: str, start: str, end: str) -> str:
    return text[text.index(start) : text.index(end, text.index(start))]


def test_every_review_round_skips_red() -> None:
    step1 = section(REVIEW, "## Step 1: Checks", "## Step 2")
    assert "--skip red" in step1
    after = next(p for p in REVIEW.split("\n\n") if p.startswith("**After a fix round,**"))
    assert "--skip red" in after and "cache" in after


def test_a_final_full_run_with_the_tests_comes_before_the_result() -> None:
    final = section(REVIEW, "### Docs graders", "review/result.md` and commit it")
    tail = final[final.index("## Step 4") :]
    assert "rubric check --spec <spec-name> --json" in tail
    assert "--test" in tail and "--skip red" not in tail
    assert "review/check.json" in tail


def test_the_rerun_is_no_longer_called_cheap() -> None:
    assert "because it is cheap" not in REVIEW


def test_complete_reruns_the_check_only_when_code_changed_after_the_review() -> None:
    gate = COMPLETE.split("## Step 1: Gate\n")[1].split("\n## ")[0]  # one path since guard-removal gr-2
    assert DIFF in gate
    assert gate.index(DIFF) < gate.index("rubric check")
    assert "then run a fresh `rubric check`" not in gate
    assert "Nothing rechecks those decisions" in gate
