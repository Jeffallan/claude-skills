"""A ticket's test patterns are fixed when it starts, whatever git tracks (rv-14)."""

import json

import pytest
from ticket_guard import evidence, marker
from ticket_guard.__main__ import main

CONFIG = ".claude/workflow-config.json"
CHECK = "def test_check():\n    assert 1\n"
EMPTY_CHECK = "def test_check():\n    pass\n"
NARROW = ["docs/unrelated/*"]
INVALID = "guard.testPatterns must be a list of non-empty strings in .claude/workflow-config.json"
FAIL = ["sh", "-c", "echo FAILED checks/new_check.py; exit 1"]


def config(git_repo, patterns):
    git_repo.write(CONFIG, json.dumps({"guard": {"testPatterns": patterns}}))


def start(git_repo, patterns=("checks/*",), ignored=False, mode="goal"):
    """T1 started on a repo whose tests sit under checks/; `ignored` keeps the config out of git."""
    if ignored:
        git_repo.write(".gitignore", CONFIG + "\n")
    if patterns is not None:
        config(git_repo, list(patterns))
    git_repo.write("checks/app_check.py", CHECK)
    git_repo.commit("checks")
    assert main(["marker", "start", "demo", "T1", "--mode", mode]) == 0


def weaken(git_repo):
    git_repo.write("checks/app_check.py", EMPTY_CHECK)


def last(git_repo, event):
    return [r for r in evidence.records(git_repo.root, "T1") if r["event"] == event][-1]


def scan_rows(git_repo):
    rec = last(git_repo, "tamper_scan")
    return [(f["kind"], f["file"]) for f in rec["flags"]], rec.get("patterns")


def drop_marker_patterns(git_repo):
    """The marker as a guard before this ticket wrote it."""
    data = marker.read(git_repo.root)
    data.pop("test_patterns", None)
    marker.path(git_repo.root).write_text(json.dumps(data), encoding="utf-8")


# marker start records the patterns ---------------------------------------------------


def test_marker_start_records_the_test_patterns_in_the_marker_and_the_evidence(git_repo, capsys):
    start(git_repo)
    assert marker.read(git_repo.root).get("test_patterns") == ["checks/*"]
    assert last(git_repo, "marker_start").get("test_patterns") == ["checks/*"]


@pytest.mark.parametrize("patterns", [None, []])
def test_marker_start_records_default_when_no_patterns_are_set(git_repo, capsys, patterns):
    start(git_repo, patterns=patterns)
    assert marker.read(git_repo.root).get("test_patterns") == "default"
    assert last(git_repo, "marker_start").get("test_patterns") == "default"


def test_marker_start_records_the_patterns_of_a_gitignored_config(git_repo, capsys):
    start(git_repo, ignored=True)
    assert marker.read(git_repo.root).get("test_patterns") == ["checks/*"]


@pytest.mark.parametrize(
    "guard",
    [
        {"testPatterns": "checks/*"},
        {"testPatterns": {"checks/*": 1}},
        {"testPatterns": [1, "checks/*"]},
        {"testPatterns": ["checks/*", ""]},
        {"testPatterns": None},
        {"testPatterns": [["checks/*"]]},
        "x",
        ["checks/*"],
    ],
)
def test_marker_start_refuses_test_patterns_that_are_not_a_list_of_non_empty_strings(git_repo, capsys, guard):
    git_repo.write(CONFIG, json.dumps({"guard": guard}))
    git_repo.commit("config")
    assert main(["marker", "start", "demo", "T1", "--mode", "goal"]) == 1
    assert capsys.readouterr().err.strip() == INVALID
    assert marker.read(git_repo.root) is None


def test_a_resumed_ticket_keeps_the_patterns_it_started_with(git_repo, capsys):
    start(git_repo)
    weaken(git_repo)
    config(git_repo, NARROW)
    git_repo.commit("narrow the patterns")
    assert main(["marker", "start", "demo", "T1", "--mode", "goal"]) == 0
    assert marker.read(git_repo.root).get("test_patterns") == ["checks/*"]
    assert main(["tamper-scan"]) == 1
    assert scan_rows(git_repo) == (
        [("no-assertion", "checks/app_check.py"), ("patterns-changed", CONFIG)],
        ["checks/*"],
    )


def test_a_ticket_blocked_and_started_again_reads_a_gitignored_config_as_it_then_stands(git_repo, capsys):
    """A known gap, shown and not fixed here: a narrowing made in the blocked attempt becomes the next one's patterns."""
    start(git_repo, ignored=True)
    config(git_repo, NARROW)  # the reset in `guard block` leaves an ignored file alone
    assert main(["block", "T1", "stuck"]) == 0
    assert main(["marker", "start", "demo", "T1", "--mode", "goal"]) == 0
    assert marker.read(git_repo.root).get("test_patterns") == NARROW


# tamper scan ---------------------------------------------------------------------------


def test_tamper_scan_flags_a_weakened_test_when_the_config_is_gitignored(git_repo, capsys):
    start(git_repo, ignored=True)
    weaken(git_repo)
    assert main(["tamper-scan"]) == 1
    assert scan_rows(git_repo) == ([("no-assertion", "checks/app_check.py")], ["checks/*"])


def test_tamper_scan_keeps_the_start_patterns_when_a_gitignored_config_is_narrowed(git_repo, capsys):
    start(git_repo, ignored=True)
    weaken(git_repo)
    config(git_repo, NARROW)
    assert main(["tamper-scan"]) == 1
    assert scan_rows(git_repo) == (
        [("no-assertion", "checks/app_check.py"), ("patterns-changed", CONFIG)],
        ["checks/*"],
    )
    assert last(git_repo, "tamper_scan")["flags"][1]["detail"] == (
        "guard.testPatterns changed since the ticket started "
        "(working tree: added docs/unrelated/*, removed checks/*); "
        "the scan used the patterns the ticket started with"
    )


def test_tamper_scan_says_which_patterns_changed_at_head_and_in_the_working_tree(git_repo, capsys):
    start(git_repo)
    config(git_repo, ["checks/*", "e2e/*"])
    git_repo.commit("add e2e")
    config(git_repo, [])
    assert main(["tamper-scan"]) == 1
    assert [f["detail"] for f in last(git_repo, "tamper_scan")["flags"]] == [
        "guard.testPatterns changed since the ticket started "
        "(working tree: removed checks/*; HEAD: added e2e/*); "
        "the scan used the patterns the ticket started with"
    ]


@pytest.mark.parametrize("now", [["e2e/*", "checks/*"], ["checks/*", "e2e/*", "checks/*"]])
def test_tamper_scan_raises_no_flag_for_the_same_patterns_reordered_or_repeated(git_repo, capsys, now):
    start(git_repo, patterns=("checks/*", "e2e/*"))
    config(git_repo, now)
    assert main(["tamper-scan"]) == 0
    assert scan_rows(git_repo) == ([], ["checks/*", "e2e/*"])
    git_repo.commit("reorder")
    assert main(["tamper-scan"]) == 0
    assert scan_rows(git_repo) == ([], ["checks/*", "e2e/*"])


def test_tamper_scan_flags_a_tracked_config_removed_from_git_and_kept_in_the_working_tree(git_repo, capsys):
    start(git_repo)
    git_repo.git("rm", "-q", "--cached", CONFIG)
    git_repo.git("commit", "-q", "-m", "untrack the config")
    assert main(["tamper-scan"]) == 1
    assert [(f["kind"], f["detail"]) for f in last(git_repo, "tamper_scan")["flags"]] == [
        (
            "patterns-changed",
            "guard.testPatterns changed since the ticket started (HEAD: removed checks/*); "
            "the scan used the patterns the ticket started with",
        )
    ]


@pytest.mark.parametrize("committed", [False, True])
@pytest.mark.parametrize("patterns", ["checks/*", [1, "checks/*"], {"checks/*": 1}, [""]])
def test_tamper_scan_refuses_invalid_test_patterns_written_during_the_ticket(git_repo, capsys, patterns, committed):
    start(git_repo)
    weaken(git_repo)
    config(git_repo, patterns)
    if committed:
        git_repo.commit("bad patterns")
        config(git_repo, ["checks/*"])
    capsys.readouterr()
    assert main(["tamper-scan"]) == 1
    where = " as committed at HEAD" if committed else ""
    assert capsys.readouterr().err.strip() == INVALID + where
    assert [r for r in evidence.records(git_repo.root, "T1") if r["event"] == "tamper_scan"] == []


def test_tamper_scan_takes_the_patterns_from_the_start_record_when_the_marker_is_lost(git_repo, capsys):
    start(git_repo, ignored=True)
    weaken(git_repo)
    config(git_repo, NARROW)
    marker.path(git_repo.root).unlink()
    assert main(["tamper-scan", "--ticket", "T1"]) == 1
    assert scan_rows(git_repo) == (
        [("no-assertion", "checks/app_check.py"), ("patterns-changed", CONFIG)],
        ["checks/*"],
    )


# a marker written before the patterns were recorded ------------------------------------

OLD_MARKER = "warning: the marker for this ticket records no test patterns (an older guard wrote it); "


def test_an_older_marker_scans_with_the_start_commit_patterns_and_says_so(git_repo, capsys):
    start(git_repo)
    drop_marker_patterns(git_repo)
    weaken(git_repo)
    config(git_repo, NARROW)
    capsys.readouterr()
    assert main(["tamper-scan"]) == 1
    assert scan_rows(git_repo) == (
        [("no-assertion", "checks/app_check.py"), ("patterns-changed", CONFIG)],
        ["checks/*"],
    )
    assert OLD_MARKER + "using guard.testPatterns as committed at the start SHA" in capsys.readouterr().err


def test_an_older_marker_scans_with_the_working_tree_patterns_when_the_config_is_not_tracked(git_repo, capsys):
    start(git_repo, ignored=True)
    drop_marker_patterns(git_repo)
    weaken(git_repo)
    capsys.readouterr()
    assert main(["tamper-scan"]) == 1
    assert scan_rows(git_repo) == ([("no-assertion", "checks/app_check.py")], ["checks/*"])
    assert (
        OLD_MARKER + f"{CONFIG} is not tracked at the start SHA, so using the working tree's guard.testPatterns"
        in capsys.readouterr().err
    )


def test_an_older_marker_runs_red_with_the_start_commit_patterns_and_says_so(git_repo, capsys):
    start(git_repo)
    drop_marker_patterns(git_repo)
    config(git_repo, ["*"])
    git_repo.write("src/app.py", "x = 1\n")
    capsys.readouterr()
    assert main(["run", "red", "--", *FAIL]) == 1
    assert last(git_repo, "run")["reason"] == f"non-test files changed before RED: {CONFIG}, src/app.py"
    assert OLD_MARKER + "using guard.testPatterns as committed at the start SHA" in capsys.readouterr().err


# RED and the refactor stand-in ---------------------------------------------------------


@pytest.mark.parametrize("ignored", [False, True])
def test_run_red_counts_production_files_as_non_tests_when_the_patterns_are_widened_first(git_repo, capsys, ignored):
    start(git_repo, ignored=ignored)
    config(git_repo, ["*"])
    git_repo.write("src/app.py", "x = 1\n")
    assert main(["run", "red", "--", "sh", "-c", "echo FAILED src/app.py; exit 1"]) == 1
    rec = last(git_repo, "run")
    changed = "src/app.py" if ignored else f"{CONFIG}, src/app.py"
    assert (rec["valid"], rec["reason"], rec["test_files"]) == (
        False,
        f"non-test files changed before RED: {changed}",
        [],
    )


def test_run_red_freezes_only_files_the_start_patterns_call_tests(git_repo, capsys):
    start(git_repo, ignored=True)
    config(git_repo, ["*"])
    git_repo.write("checks/new_check.py", "def test_new():\n    assert 0\n")
    assert main(["run", "red", "--", *FAIL]) == 0
    assert last(git_repo, "run")["test_files"] == ["checks/new_check.py"]


def test_refactor_red_lists_the_tests_by_the_start_patterns(git_repo, capsys):
    start(git_repo, ignored=True)
    config(git_repo, ["*"])
    assert main(["run", "red", "--type", "refactor", "--", "true"]) == 0
    assert last(git_repo, "run")["test_files"] == ["checks/app_check.py"]


def test_run_red_refuses_a_marker_whose_patterns_are_not_a_list_of_strings(git_repo, capsys):
    start(git_repo)
    marker.update(git_repo.root, test_patterns="checks/*")
    git_repo.write("checks/new_check.py", "def test_new():\n    assert 0\n")
    capsys.readouterr()
    assert main(["run", "red", "--", *FAIL]) == 1
    assert capsys.readouterr().err.strip() == (
        "guard.testPatterns must be a list of non-empty strings in the marker (test_patterns)"
    )
