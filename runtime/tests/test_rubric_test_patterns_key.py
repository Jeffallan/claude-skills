"""gr-11: the RED gate reads `rubric.testPatterns` (and `guard.testPatterns` with a warning); rubric ignores a leftover
guard marker."""

from __future__ import annotations

import json

PLAN = "docs/specs/todo/demo/implementation-plan.md"
SUBJECT = "docs(demo): record Blocked rows in the plan"
SUB = "def add(a, b):\n    return a + b\n\n\ndef sub(a, b):\n    return a - b\n"
# a name the default convention does not treat as a test: only a configured pattern makes it one
CHECK = "import src.app as app\n\n\ndef test_sub():\n    assert app.sub(3, 1) == 2\n"
MARKER = json.dumps({"ticket": "T2", "mode": "goal"})


def _overlaid(git_repo, tmp_path, config, out="overlay"):
    """The files the RED gate writes over the parent: config committed, then a ticket adding src and checks/."""
    from rubric import red

    git_repo.write(".claude/workflow-config.json", json.dumps(config))
    parent = git_repo.commit("config")
    git_repo.write("src/app.py", SUB)
    git_repo.write("checks/verify_sub.py", CHECK)
    git_repo.commit("feat: work\n\nTicket: T1")
    wt = tmp_path / out
    wt.mkdir()
    red._overlay(git_repo.root, parent)(wt)
    return sorted(p.relative_to(wt).as_posix() for p in wt.rglob("*") if p.is_file())


def _leftover_marker(git_repo):
    path = git_repo.guard / "marker.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(MARKER, encoding="utf-8")
    return path


def test_rubric_test_patterns_is_read(git_repo, tmp_path, capsys):
    from conftest import GitRepo

    assert _overlaid(git_repo, tmp_path, {"rubric": {"testPatterns": ["checks/*"]}}) == ["checks/verify_sub.py"]
    # with both keys set the new one wins: src/app.py, which only the old key matches, is not a test
    both = {"rubric": {"testPatterns": ["checks/*"]}, "guard": {"testPatterns": ["src/*"]}}
    assert _overlaid(GitRepo(tmp_path / "both"), tmp_path, both, "overlay-both") == ["checks/verify_sub.py"]
    assert "warning" not in capsys.readouterr().err


def test_guard_test_patterns_still_read_with_a_warning(git_repo, tmp_path, capsys):
    assert _overlaid(git_repo, tmp_path, {"guard": {"testPatterns": ["checks/*"]}}) == ["checks/verify_sub.py"]
    warnings = [line for line in capsys.readouterr().err.splitlines() if line.startswith("warning:")]
    assert len(warnings) == 1
    assert "rubric.testPatterns" in warnings[0] and "guard.testPatterns" in warnings[0]


def test_block_ignores_a_leftover_marker(git_repo):
    from rubric import plan
    from rubric.__main__ import main
    from rubric.errors import GuardError

    marker = _leftover_marker(git_repo)
    start = git_repo.head()
    git_repo.write("src/app.py", "def add(a, b):\n    return 0\n")
    try:
        code = main(["block", "T1", "why", "--spec", "demo"])
    except SystemExit as exc:
        code = exc.code
    assert code == 0
    assert git_repo.git("rev-parse", "HEAD~1") == start
    assert git_repo.git("log", "-1", "--format=%s") == SUBJECT
    assert "| T1 | Blocked | - | why |" in (git_repo.root / PLAN).read_text()
    assert git_repo.git("status", "--porcelain") == ""
    assert marker.read_text(encoding="utf-8") == MARKER  # rubric leaves the leftover alone
    blocked = git_repo.head()

    # the plan commit on its own: a Blocked row written by hand
    plan.set_status(git_repo.root / PLAN, "T3", plan.BLOCKED, "later")
    try:
        committed: object = plan.commit(git_repo.root, "demo")
    except GuardError as exc:
        committed = str(exc)
    assert committed is True
    assert git_repo.git("rev-parse", "HEAD~1") == blocked
    assert git_repo.git("status", "--porcelain") == ""
    assert marker.read_text(encoding="utf-8") == MARKER


def test_an_empty_rubric_test_patterns_counts_as_set(git_repo, capsys):
    """An empty list is a setting, not a missing key: the default convention applies and the old key is not read."""
    from rubric.files import gate_patterns

    config = {"rubric": {"testPatterns": []}, "guard": {"testPatterns": ["checks/*"]}}
    git_repo.write(".claude/workflow-config.json", json.dumps(config))
    git_repo.commit("empty rubric.testPatterns beside an old guard key")
    capsys.readouterr()
    assert gate_patterns(git_repo.root) is None
    assert "guard.testPatterns" not in capsys.readouterr().err
