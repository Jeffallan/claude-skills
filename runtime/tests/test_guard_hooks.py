import io
import json
from pathlib import Path
import sys

import pytest
from ticket_guard import evidence, marker
from ticket_guard.__main__ import main

FAIL_TEST = "def test_sub():\n    from src.app import sub\n    assert sub(3, 1) == 2\n"
RED_CMD = [sys.executable, "-c", "import sys; print('FAILED tests/test_sub.py::test_sub'); sys.exit(1)"]


def hook(capsys, monkeypatch, name, payload):
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(payload)))
    code = main(["hook", name])
    return code, capsys.readouterr().out


def started(git_repo, mode="goal"):
    marker.start(git_repo.root, "demo", "T1", mode)
    marker.claim(git_repo.root, "s1")


def red(git_repo, capsys, *extra):
    git_repo.write("tests/test_sub.py", FAIL_TEST)
    code = main(["run", "red", *extra, "--", *RED_CMD])
    capsys.readouterr()
    return code


# RED and GREEN wrappers ---------------------------------------------------------


def test_red_records_a_failing_run_of_new_tests(git_repo, capsys):
    started(git_repo)
    assert red(git_repo, capsys) == 0
    rec = [r for r in evidence.records(git_repo.root, "T1") if r["event"] == "run"][-1]
    assert rec["phase"] == "red" and rec["valid"] is True
    assert rec["exit_code"] == 1
    assert rec["test_files"] == ["tests/test_sub.py"]
    for key in ("command", "cwd", "head_sha", "tree_hash", "test_files_digest"):
        assert rec[key]
    assert rec["log_sha256"]
    assert Path(rec["log_path"]).is_file()


def test_red_is_invalid_when_the_tests_pass(git_repo, capsys):
    started(git_repo)
    git_repo.write("tests/test_sub.py", FAIL_TEST)
    assert main(["run", "red", "--", sys.executable, "-c", "pass"]) == 1
    assert "RED needs a failing" in capsys.readouterr().err


def test_red_is_invalid_after_a_source_change(git_repo, capsys):
    started(git_repo)
    git_repo.write("src/app.py", "def sub(a, b):\n    return a - b\n")
    assert red(git_repo, capsys) == 1
    rec = evidence.records(git_repo.root, "T1")[-1]
    assert rec["valid"] is False and "src/app.py" in rec["reason"]


def test_red_is_invalid_on_a_collection_error(git_repo, capsys):
    started(git_repo)
    git_repo.write("tests/test_sub.py", FAIL_TEST)
    cmd = [
        sys.executable,
        "-c",
        "import sys; print('ERROR collecting tests'); sys.exit(2)",
    ]
    assert main(["run", "red", "--", *cmd]) == 1
    assert "collection" in capsys.readouterr().err


@pytest.mark.parametrize(
    "script, kind",
    [
        (
            "import sys; print('/usr/bin/python3: No module named pytest'); sys.exit(1)",
            "test",
        ),
        (
            "import sys; print('bash: line 1: pytest: command not found'); sys.exit(1)",
            "test",
        ),
        ("import sys; print('sh: 1: pytest: not found'); sys.exit(1)", "stand-in"),
        ("import sys; sys.exit(127)", "test"),
    ],
)
def test_red_is_invalid_when_the_runner_is_missing(git_repo, capsys, script, kind):
    started(git_repo)
    git_repo.write("tests/test_sub.py", FAIL_TEST)
    cmd = [sys.executable, "-c", script]
    assert main(["run", "red", "--type", kind, "--", *cmd]) == 1
    assert "test runner did not start" in capsys.readouterr().err


def test_red_accepts_a_missing_module_inside_a_test(git_repo, capsys):
    started(git_repo)
    git_repo.write("tests/test_sub.py", FAIL_TEST)
    out = "tests/test_sub.py:1: in test_sub\nE   ModuleNotFoundError: No module named 'src.app'"
    assert main(["run", "red", "--", *_exits_1(out)]) == 0


def _exits_1(prints: str = "") -> list[str]:
    return [sys.executable, "-c", f"import sys; print({prints!r}); sys.exit(1)"]


def test_red_is_invalid_when_nothing_shows_the_changed_tests_ran(git_repo, capsys):
    started(git_repo)
    git_repo.write("tests/test_sub.py", FAIL_TEST)
    assert main(["run", "red", "--", *_exits_1()]) == 1
    assert "shows the changed test files ran" in capsys.readouterr().err
    assert evidence.records(git_repo.root, "T1")[-1]["valid"] is False


@pytest.mark.parametrize(
    "cmd",
    [
        _exits_1("FAILED tests/test_sub.py::test_sub - assert 1 == 2"),
        _exits_1("FAIL: test_sub (tests.test_sub.SubTest)"),
        [*_exits_1(), "tests/test_sub.py"],
    ],
    ids=["path in the output", "module in the output", "path in the command"],
)
def test_red_is_tied_to_a_changed_test_file_by_name(git_repo, capsys, cmd):
    started(git_repo)
    git_repo.write("tests/test_sub.py", FAIL_TEST)
    assert main(["run", "red", "--", *cmd]) == 0
    assert evidence.records(git_repo.root, "T1")[-1]["test_link"] == "verified"
    assert "not tied" not in capsys.readouterr().err


def test_unverified_red_is_refused_in_a_goal_run(git_repo, capsys):
    started(git_repo)
    git_repo.write("tests/test_sub.py", FAIL_TEST)
    assert main(["run", "red", "--", *_exits_1("1 test failed")]) == 1
    rec = evidence.records(git_repo.root, "T1")[-1]
    assert (rec["valid"], rec["test_link"]) == (False, "unverified")
    assert "goal run" in capsys.readouterr().err


def test_red_from_a_runner_that_names_no_file_is_recorded_as_unverified(git_repo, capsys):
    started(git_repo, mode="attended")
    git_repo.write("tests/test_sub.py", FAIL_TEST)
    assert main(["run", "red", "--", *_exits_1("1 test failed")]) == 0
    rec = evidence.records(git_repo.root, "T1")[-1]
    assert (rec["valid"], rec["test_link"]) == (True, "unverified")
    assert "names none of the changed test files" in capsys.readouterr().err


PYTEST = [sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider"]
OLD_FAILURE = "def test_old():\n    assert 1 == 2\n"
OLD_UNITTEST = (
    "import unittest\n\n\nclass OldTest(unittest.TestCase):\n    def test_old(self):\n        self.assertEqual(1, 2)\n"
)


def last_run(git_repo):
    return evidence.records(git_repo.root, "T1")[-1]


def test_red_accepts_a_run_where_only_the_tickets_test_fails(git_repo, capsys):
    started(git_repo)
    git_repo.write("tests/test_sub.py", FAIL_TEST)
    assert main(["run", "red", "--", *PYTEST, "tests"]) == 0
    rec = last_run(git_repo)
    assert (rec["valid"], rec.get("failed_tests")) == (True, "not checked")


def test_red_does_not_check_an_unrelated_failure_when_the_interpreter_is_named_by_path(git_repo, capsys):
    git_repo.write("tests/test_old.py", OLD_FAILURE)
    git_repo.commit("a test that already fails")
    started(git_repo)
    git_repo.write("tests/test_sub.py", FAIL_TEST)
    assert main(["run", "red", "--", *PYTEST, "tests"]) == 0
    assert "RED is not valid" not in capsys.readouterr().err
    rec = last_run(git_repo)
    assert (rec["valid"], rec["reason"]) == (True, None)
    assert rec.get("failed_tests") == "not checked"


def test_red_records_failed_tests_as_not_checked_when_it_cannot_read_the_output(git_repo, capsys):
    started(git_repo)
    git_repo.write("tests/test_sub.sh", "echo 'FAIL: something'\nexit 1\n")
    assert main(["run", "red", "--", "sh", "tests/test_sub.sh"]) == 0
    rec = last_run(git_repo)
    assert (rec["valid"], rec.get("failed_tests")) == (True, "not checked")


@pytest.mark.parametrize("wrap", [[], ["sh", "-c"]], ids=["shell string", "sh -c"])
def test_red_does_not_check_a_run_by_interpreter_path_in_the_folder_the_command_changed_into(git_repo, capsys, wrap):
    git_repo.write("pkg/tests/test_old.py", OLD_FAILURE)
    git_repo.commit("a test that already fails")
    started(git_repo)
    git_repo.write("pkg/tests/test_new.py", "def test_new():\n    assert 1 == 2\n")
    script = f'cd pkg && "{sys.executable}" -B -m pytest -q -p no:cacheprovider tests'
    assert main(["run", "red", "--", *wrap, script]) == 0
    assert "RED is not valid" not in capsys.readouterr().err
    assert last_run(git_repo).get("failed_tests") == "not checked"


def test_red_does_not_check_an_unrelated_unittest_failure_when_the_interpreter_is_named_by_path(git_repo, capsys):
    git_repo.write("tests/test_old.py", OLD_UNITTEST)
    git_repo.commit("a test that already fails")
    started(git_repo)
    git_repo.write("tests/test_sub.py", OLD_UNITTEST.replace("Old", "Sub").replace("old", "sub"))
    assert main(["run", "red", "--", sys.executable, "-B", "-m", "unittest", "tests.test_old", "tests.test_sub"]) == 0
    assert "RED is not valid" not in capsys.readouterr().err
    assert last_run(git_repo).get("failed_tests") == "not checked"


def test_red_does_not_check_a_unittest_name_that_maps_to_no_file(git_repo, capsys):
    started(git_repo)
    git_repo.write("tests/test_sub.py", FAIL_TEST)
    cmd = [*_exits_1("ERROR: test_sub (nowhere.SubTest)"), "tests/test_sub.py"]
    assert main(["run", "red", "--", *cmd]) == 0
    rec = last_run(git_repo)
    assert (rec["valid"], rec.get("failed_tests")) == (True, "not checked")


# A run the guard cannot place is not checked (plan-checks-rv-2) -------------------------------------

NEW_FAILURE = "def test_t():\n    assert 1 == 2\n"
NEW_UNITTEST = (
    "import unittest\n\n\nclass T(unittest.TestCase):\n    def test_t(self):\n        self.assertEqual(1, 2)\n"
)
QUOTED_PYTEST = f'"{sys.executable}" -B -m pytest -q -p no:cacheprovider'


@pytest.mark.parametrize(
    "script",
    [f"cd pkg; {QUOTED_PYTEST} tests/test_a.py", f"(cd pkg && {QUOTED_PYTEST} tests/test_a.py)"],
    ids=["cd then a semicolon", "cd in a subshell"],
)
def test_red_is_not_checked_when_the_command_changes_folder_in_a_way_the_guard_does_not_read(git_repo, capsys, script):
    git_repo.write("tests/test_a.py", NEW_FAILURE)
    git_repo.commit("a file at the root with the path the run reports")
    started(git_repo)
    git_repo.write("pkg/tests/test_a.py", NEW_FAILURE)
    assert main(["run", "red", "--", script]) == 0
    assert "RED is not valid" not in capsys.readouterr().err
    rec = last_run(git_repo)
    assert (rec["valid"], rec["reason"], rec.get("failed_tests")) == (True, None, "not checked")


def test_red_is_not_checked_when_unittest_discovers_from_another_folder(git_repo, capsys):
    git_repo.write("test_a.py", NEW_UNITTEST)
    git_repo.commit("a module at the root with the name the run reports")
    started(git_repo)
    git_repo.write("pkg/tests/test_a.py", NEW_UNITTEST)
    assert main(["run", "red", "--", sys.executable, "-B", "-m", "unittest", "discover", "-s", "pkg/tests"]) == 0
    assert "RED is not valid" not in capsys.readouterr().err
    rec = last_run(git_repo)
    assert (rec["valid"], rec["reason"], rec.get("failed_tests")) == (True, None, "not checked")


def test_red_records_not_checked_instead_of_a_partial_list_when_a_later_command_changes_folder(git_repo, capsys):
    git_repo.write("tests/test_other.py", OLD_FAILURE)
    git_repo.commit("a test that already fails")
    started(git_repo)
    git_repo.write("tests/test_sub.py", FAIL_TEST)
    script = f"{QUOTED_PYTEST} tests/test_sub.py; cd tests; {QUOTED_PYTEST} test_other.py"
    assert main(["run", "red", "--", script]) == 0
    rec = last_run(git_repo)
    assert (rec["valid"], rec.get("failed_tests")) == (True, "not checked")


def test_red_records_not_checked_instead_of_a_partial_list_when_one_failure_maps_to_no_file(git_repo, capsys):
    started(git_repo)
    git_repo.write("tests/test_sub.py", FAIL_TEST)
    git_repo.write(
        "tests/test_run.sh",
        "echo 'FAILED tests/test_sub.py::test_sub - assert 1 == 2'\n"
        "echo 'FAILED elsewhere/test_gone.py::test_gone - assert 1 == 2'\nexit 1\n",
    )
    assert main(["run", "red", "--", "sh", "tests/test_run.sh"]) == 0
    rec = last_run(git_repo)
    assert (rec["valid"], rec.get("failed_tests")) == (True, "not checked")


def test_red_never_maps_a_failure_to_a_file_outside_the_folder_the_command_ran_in(git_repo, capsys):
    git_repo.write("tests/test_a.py", NEW_FAILURE)
    git_repo.commit("a file at the root with the path the run reports")
    started(git_repo)
    git_repo.write("pkg/tests/test_run.sh", "echo 'FAILED tests/test_a.py::test_t - assert 1 == 2'\nexit 1\n")
    assert main(["run", "red", "--", "cd pkg && sh tests/test_run.sh"]) == 0
    assert "RED is not valid" not in capsys.readouterr().err
    rec = last_run(git_repo)
    assert (rec["valid"], rec["reason"], rec.get("failed_tests")) == (True, None, "not checked")


def test_red_stand_in_needs_only_a_failure(git_repo, capsys):
    started(git_repo)
    assert main(["run", "red", "--type", "stand-in", "--", *RED_CMD]) == 0


def test_red_refactor_needs_a_passing_suite_and_freezes_every_test(git_repo, capsys):
    started(git_repo)
    ok = [sys.executable, "-c", "pass"]
    assert main(["run", "red", "--type", "refactor", "--", *ok]) == 0
    rec = evidence.records(git_repo.root, "T1")[-1]
    assert rec["test_files"] == ["tests/test_app.py"]
    assert main(["run", "red", "--type", "refactor", "--", *RED_CMD]) == 1


def test_green_records_and_flags_changed_tests(git_repo, capsys):
    started(git_repo)
    red(git_repo, capsys)
    ok = [sys.executable, "-c", "pass"]
    assert main(["run", "green", "--", *ok]) == 0
    rec = evidence.records(git_repo.root, "T1")[-1]
    assert (rec["phase"], rec["exit_code"], rec["tests_changed"]) == ("green", 0, False)
    git_repo.write("tests/test_sub.py", "def test_sub():\n    pass\n")
    assert main(["run", "green", "--", *ok]) == 1
    assert evidence.records(git_repo.root, "T1")[-1]["tests_changed"] is True
    assert "changed since RED" in capsys.readouterr().err


def test_green_needs_a_red_record(git_repo, capsys):
    started(git_repo)
    assert main(["run", "green", "--", sys.executable, "-c", "pass"]) == 1
    assert "no valid RED record" in capsys.readouterr().err


@pytest.mark.parametrize("phase", ["red", "green"])
@pytest.mark.parametrize("shell", ["sh", "bash", "/bin/zsh", "dash"])
def test_run_refuses_an_unquoted_shell_c_command(git_repo, capsys, phase, shell):
    started(git_repo)
    argv = [shell, "-c", "test", "-f", "docs/units.md"]
    assert main(["run", phase, "--", *argv]) == 1
    err = capsys.readouterr().err
    assert "one quoted string" in err and '-- "test -f docs/units.md"' in err
    assert all(r["event"] != "run" for r in evidence.records(git_repo.root, "T1"))


def test_run_accepts_a_quoted_shell_string_and_sh_c_with_one_script(git_repo, capsys):
    import shutil

    started(git_repo)
    quoted_cmd = (
        f'"{sys.executable}" -c '
        "\"import pathlib; p = pathlib.Path('docs/units.md'); assert p.is_file() and b'x' in p.read_bytes()\""
    )
    assert main(["run", "red", "--type", "stand-in", "--", quoted_cmd]) == 0
    if shutil.which("sh") is not None:
        # The only test of one quoted string that holds a shell operator.
        assert main(["run", "red", "--type", "stand-in", "--", "test -f docs/units.md && grep -q x docs/units.md"]) == 0
        assert main(["run", "red", "--type", "stand-in", "--", "sh", "-c", "test -f docs/units.md"]) == 0


def test_run_needs_a_marker(git_repo, capsys):
    assert main(["run", "red", "--", *RED_CMD]) == 1
    assert "no marker" in capsys.readouterr().err


# PreToolUse ---------------------------------------------------------------------


def edit(git_repo, rel, session="s1", tool="Edit"):
    return {
        "session_id": session,
        "hook_event_name": "PreToolUse",
        "cwd": str(git_repo.root),
        "tool_name": tool,
        "tool_input": {"file_path": str(git_repo.root / rel)},
    }


def decision(out):
    return json.loads(out)["hookSpecificOutput"]["permissionDecision"] if out else None


def test_pre_tool_use_exits_0_silently_without_a_marker(git_repo, capsys, monkeypatch):
    assert hook(capsys, monkeypatch, "pre-tool-use", edit(git_repo, "tests/x.py")) == (
        0,
        "",
    )


def test_freeze_denies_frozen_tests_in_goal_mode(git_repo, capsys, monkeypatch):
    started(git_repo)
    red(git_repo, capsys)
    code, out = hook(capsys, monkeypatch, "pre-tool-use", edit(git_repo, "tests/test_sub.py"))
    assert code == 0 and decision(out) == "deny"
    reason = json.loads(out)["hookSpecificOutput"]["permissionDecisionReason"]
    assert "T1" in reason and "marker.json" in reason and "guard marker clear" in reason
    _, out = hook(capsys, monkeypatch, "pre-tool-use", edit(git_repo, "src/app.py"))
    assert out == ""
    _, out = hook(capsys, monkeypatch, "pre-tool-use", edit(git_repo, "tests/test_sub.py", "s2"))
    assert out == ""  # another session: stand down


def test_freeze_asks_attended_and_records_the_amendment(git_repo, capsys, monkeypatch):
    started(git_repo, "attended")
    red(git_repo, capsys)
    payload = edit(git_repo, "tests/test_sub.py", tool="Write")
    _, out = hook(capsys, monkeypatch, "pre-tool-use", payload)
    assert decision(out) == "ask"
    assert evidence.records(git_repo.root, "T1")[-1]["event"] == "amendment_requested"


def next_ticket(git_repo, mode="goal"):
    marker.clear(git_repo.root)
    marker.start(git_repo.root, "demo", "T2", mode)
    marker.claim(git_repo.root, "s1")


def earlier_ticket(git_repo, capsys, mode="goal"):
    """On a spec branch, T1 records RED on tests/test_sub.py and commits; then T2 starts in the same session."""
    git_repo.git("checkout", "-q", "-b", "spec/demo")
    started(git_repo, mode)
    red(git_repo, capsys)
    git_repo.commit("T1")
    next_ticket(git_repo, mode)


def test_freeze_skips_an_earlier_ticket_started_on_another_branch(git_repo, capsys, monkeypatch):
    git_repo.git("checkout", "-q", "-b", "spec/demo")
    git_repo.write("docs/specs/todo/demo/notes.md", "spec branch commit\n")
    git_repo.commit("spec")
    started(git_repo)
    red(git_repo, capsys)
    git_repo.commit("T1")
    marker.clear(git_repo.root)
    git_repo.git("checkout", "-q", "main")
    git_repo.git("checkout", "-q", "-b", "spec/other")
    next_ticket(git_repo)
    assert hook(capsys, monkeypatch, "pre-tool-use", edit(git_repo, "tests/test_sub.py")) == (0, "")


def test_freeze_skips_an_earlier_ticket_started_before_the_fork_point(git_repo, capsys, monkeypatch):
    started(git_repo)
    red(git_repo, capsys)
    git_repo.commit("T1 on main")
    marker.clear(git_repo.root)
    git_repo.git("checkout", "-q", "-b", "spec/demo")
    next_ticket(git_repo)
    assert hook(capsys, monkeypatch, "pre-tool-use", edit(git_repo, "tests/test_sub.py")) == (0, "")


def test_freeze_skips_an_earlier_tickets_refactor_red(git_repo, capsys, monkeypatch):
    git_repo.git("checkout", "-q", "-b", "spec/demo")
    started(git_repo)
    assert main(["run", "red", "--type", "refactor", "--", sys.executable, "-c", "pass"]) == 0
    capsys.readouterr()
    next_ticket(git_repo)
    assert hook(capsys, monkeypatch, "pre-tool-use", edit(git_repo, "tests/test_app.py")) == (0, "")


def test_freeze_skips_an_earlier_ticket_without_a_start_sha(git_repo, capsys, monkeypatch):
    earlier_ticket(git_repo, capsys)
    path = evidence.path(git_repo.root, "T1")
    recs = [{k: v for k, v in r.items() if k != "start_sha"} for r in evidence.records(git_repo.root, "T1")]
    path.write_text("".join(json.dumps(r) + "\n" for r in recs), encoding="utf-8")
    assert hook(capsys, monkeypatch, "pre-tool-use", edit(git_repo, "tests/test_sub.py")) == (0, "")


def test_freeze_keeps_the_current_tickets_refactor_red(git_repo, capsys, monkeypatch):
    started(git_repo)
    assert main(["run", "red", "--type", "refactor", "--", sys.executable, "-c", "pass"]) == 0
    capsys.readouterr()
    _, out = hook(capsys, monkeypatch, "pre-tool-use", edit(git_repo, "tests/test_app.py"))
    assert decision(out) == "deny"


def test_freeze_denies_an_earlier_tickets_red_tests_in_goal_mode(git_repo, capsys, monkeypatch):
    earlier_ticket(git_repo, capsys)
    _, out = hook(capsys, monkeypatch, "pre-tool-use", edit(git_repo, "tests/test_sub.py"))
    assert decision(out) == "deny"
    reason = json.loads(out)["hookSpecificOutput"]["permissionDecisionReason"]
    assert "ticket T1" in reason and "guard block" in reason
    _, out = hook(capsys, monkeypatch, "pre-tool-use", edit(git_repo, "tests/test_app.py"))
    assert out == ""


def test_freeze_asks_attended_for_an_earlier_tickets_tests_and_names_the_owner(git_repo, capsys, monkeypatch):
    earlier_ticket(git_repo, capsys, "attended")
    _, out = hook(capsys, monkeypatch, "pre-tool-use", edit(git_repo, "tests/test_sub.py", tool="Write"))
    assert decision(out) == "ask"
    assert "ticket T1" in json.loads(out)["hookSpecificOutput"]["permissionDecisionReason"]
    rec = evidence.records(git_repo.root, "T2")[-1]
    assert (rec["event"], rec["file"], rec["tool"], rec["owner_ticket"]) == (
        "amendment_requested",
        "tests/test_sub.py",
        "Write",
        "T1",
    )
    owner = evidence.records(git_repo.root, "T1")[-1]
    assert (owner["event"], owner["file"], owner["from_ticket"]) == ("amendment_requested", "tests/test_sub.py", "T2")


# PostToolUse --------------------------------------------------------------------


def applied(git_repo, rel, tool="Edit"):
    return edit(git_repo, rel, tool=tool) | {"hook_event_name": "PostToolUse", "tool_response": {}}


def test_post_tool_use_records_an_applied_amendment_to_the_current_tickets_tests(git_repo, capsys, monkeypatch):
    started(git_repo, "attended")
    red(git_repo, capsys)
    assert hook(capsys, monkeypatch, "post-tool-use", applied(git_repo, "tests/test_sub.py")) == (0, "")
    rec = evidence.records(git_repo.root, "T1")[-1]
    assert (rec["event"], rec["file"], rec["tool"], rec["owner_ticket"]) == (
        "amendment_applied",
        "tests/test_sub.py",
        "Edit",
        "T1",
    )


def test_post_tool_use_records_an_applied_amendment_to_an_earlier_tickets_tests(git_repo, capsys, monkeypatch):
    earlier_ticket(git_repo, capsys, "attended")
    git_repo.write("tests/test_sub.py", FAIL_TEST.replace("== 2", "== 3"))  # the approved edit changed a recorded line
    hook(capsys, monkeypatch, "post-tool-use", applied(git_repo, "tests/test_sub.py", "MultiEdit"))
    rec = evidence.records(git_repo.root, "T2")[-1]
    assert (rec["event"], rec["tool"], rec["owner_ticket"]) == ("amendment_applied", "MultiEdit", "T1")
    owner = evidence.records(git_repo.root, "T1")[-1]
    assert (owner["event"], owner["from_ticket"]) == ("amendment_applied", "T2")


def test_post_tool_use_ignores_files_that_are_not_frozen(git_repo, capsys, monkeypatch):
    started(git_repo, "attended")
    red(git_repo, capsys)
    before = evidence.records(git_repo.root, "T1")
    for rel in ("src/app.py", "tests/test_app.py"):
        assert hook(capsys, monkeypatch, "post-tool-use", applied(git_repo, rel)) == (0, "")
    assert evidence.records(git_repo.root, "T1") == before


def test_post_tool_use_exits_0_silently_without_a_marker(git_repo, capsys, monkeypatch):
    assert hook(capsys, monkeypatch, "post-tool-use", applied(git_repo, "tests/x.py")) == (0, "")


def test_no_freeze_before_red(git_repo, capsys, monkeypatch):
    started(git_repo)
    _, out = hook(capsys, monkeypatch, "pre-tool-use", edit(git_repo, "tests/test_app.py"))
    assert out == ""


def test_goal_mode_blocks_the_text_ticket_folder(git_repo, capsys, monkeypatch):
    git_repo.write(".claude/workflow-config.json", json.dumps({"text": {"ticketsDir": "tickets"}}))
    git_repo.commit("config")
    started(git_repo)
    _, out = hook(capsys, monkeypatch, "pre-tool-use", edit(git_repo, "tickets/T9.md"))
    assert decision(out) == "deny"
    marker.update(git_repo.root, mode="attended")
    _, out = hook(capsys, monkeypatch, "pre-tool-use", edit(git_repo, "tickets/T9.md"))
    assert out == ""


def test_hooks_survive_bad_input(git_repo, capsys, monkeypatch):
    monkeypatch.setattr(sys, "stdin", io.StringIO("not json"))
    assert main(["hook", "pre-tool-use"]) == 0


# SessionStart -------------------------------------------------------------------


@pytest.mark.parametrize(
    ("setup", "expected"),
    [
        ("none", "guard run red"),
        ("red", "guard run green"),
        ("green", "ticket:complete T1"),
    ],
)
def test_session_start_after_compact_prints_next_step(git_repo, capsys, monkeypatch, setup, expected):
    started(git_repo)
    if setup in ("red", "green"):
        red(git_repo, capsys)
    if setup == "green":
        main(["run", "green", "--", sys.executable, "-c", "pass"])
        capsys.readouterr()
    payload = {"session_id": "s1", "source": "compact", "cwd": str(git_repo.root)}
    code, out = hook(capsys, monkeypatch, "session-start", payload)
    assert code == 0
    assert "T1" in out and "goal" in out and expected in out
    assert "docs/specs/todo/demo/goal-prompt.md" in out


def test_session_start_is_silent_for_other_sources_and_no_marker(git_repo, capsys, monkeypatch):
    payload = {"session_id": "s1", "source": "compact", "cwd": str(git_repo.root)}
    assert hook(capsys, monkeypatch, "session-start", payload) == (0, "")
    started(git_repo)
    payload["source"] = "startup"
    assert hook(capsys, monkeypatch, "session-start", payload) == (0, "")


def test_a_rerun_after_block_judges_only_its_own_evidence(git_repo, capsys, monkeypatch):
    started(git_repo)
    red(git_repo, capsys)
    assert main(["block", "T1", "the tests were wrong"]) == 0
    capsys.readouterr()
    started(git_repo)
    _, out = hook(capsys, monkeypatch, "pre-tool-use", edit(git_repo, "tests/test_sub.py"))
    assert out == ""  # the old attempt's RED no longer freezes this attempt's tests
    git_repo.write("tests/test_sub.py", "def test_sub():\n    from src.app import sub\n    assert sub(5, 2) == 3\n")
    assert main(["run", "red", "--", *RED_CMD]) == 0
    capsys.readouterr()
    reds = [r for r in evidence.current(git_repo.root, "T1") if r["event"] == "run" and r["phase"] == "red"]
    assert len(reds) == 1
    assert len([r for r in evidence.records(git_repo.root, "T1") if r["event"] == "run"]) == 2  # the file keeps both


# Approved amendments and GREEN (eval repo #7) ------------------------------------

OK = [sys.executable, "-c", "pass"]
AMENDED = "def test_sub():\n    from src.app import sub\n    assert sub(4, 1) == 3\n"


def test_green_accepts_a_frozen_test_changed_by_an_approved_amendment(git_repo, capsys, monkeypatch):
    started(git_repo, "attended")
    red(git_repo, capsys)
    git_repo.write("tests/test_sub.py", AMENDED)
    hook(capsys, monkeypatch, "post-tool-use", applied(git_repo, "tests/test_sub.py"))
    assert main(["run", "green", "--", *OK]) == 0
    rec = evidence.records(git_repo.root, "T1")[-1]
    assert (rec["tests_changed"], rec["amended_tests"]) == (False, ["tests/test_sub.py"])


def test_green_still_refuses_a_frozen_test_changed_without_an_amendment(git_repo, capsys, monkeypatch):
    started(git_repo, "attended")
    git_repo.write("tests/test_other.py", FAIL_TEST.replace("test_sub", "test_other"))
    red(git_repo, capsys)
    git_repo.write("tests/test_sub.py", AMENDED)
    git_repo.write("tests/test_other.py", "def test_other():\n    pass\n")
    hook(capsys, monkeypatch, "post-tool-use", applied(git_repo, "tests/test_sub.py"))
    assert main(["run", "green", "--", *OK]) == 1
    assert evidence.records(git_repo.root, "T1")[-1]["tests_changed"] is True


def test_green_ignores_an_amendment_recorded_before_red(git_repo, capsys, monkeypatch):
    started(git_repo, "attended")
    evidence.append(git_repo.root, "T1", "amendment_applied", file="tests/test_sub.py", tool="Edit", owner_ticket="T1")
    red(git_repo, capsys)
    git_repo.write("tests/test_sub.py", AMENDED)
    assert main(["run", "green", "--", *OK]) == 1


def test_green_accepts_a_legacy_red_with_an_attended_amendment_request(git_repo, capsys, monkeypatch):
    """RED records from builds before per-file digests, with only amendment_requested logged."""
    started(git_repo, "attended")
    red(git_repo, capsys)
    log = evidence.path(git_repo.root, "T1")
    recs = [json.loads(line) for line in log.read_text().splitlines()]
    for r in recs:
        r.pop("test_file_digests", None)
    log.write_text("".join(json.dumps(r) + "\n" for r in recs))
    hook(capsys, monkeypatch, "pre-tool-use", edit(git_repo, "tests/test_sub.py"))
    git_repo.write("tests/test_sub.py", AMENDED)
    assert main(["run", "green", "--", *OK]) == 0
    assert evidence.records(git_repo.root, "T1")[-1]["amended_tests"] == ["tests/test_sub.py"]


def test_summary_names_the_amended_tests(git_repo, capsys, monkeypatch):
    from ticket_guard import boundary

    started(git_repo, "attended")
    red(git_repo, capsys)
    git_repo.write("tests/test_sub.py", AMENDED)
    hook(capsys, monkeypatch, "post-tool-use", applied(git_repo, "tests/test_sub.py"))
    main(["run", "green", "--", *OK])
    notes, missing = boundary.summary(git_repo.root)
    assert not [m for m in missing if m.startswith("GREEN")]
    assert "tests amended after RED with approval: tests/test_sub.py" in notes


# The guard's own state --------------------------------------------------------------


def _edit(path, tool="Write", session="s1"):
    return {"session_id": session, "tool_name": tool, "tool_input": {"file_path": str(path)}}


@pytest.mark.parametrize("name", ["marker.json", "decisions.jsonl", "evidence/T1.jsonl"])
def test_a_goal_run_cannot_edit_the_guards_own_files(git_repo, capsys, monkeypatch, name):
    started(git_repo)
    code, out = hook(capsys, monkeypatch, "pre-tool-use", {**_edit(git_repo.guard / name), "cwd": str(git_repo.root)})
    decision = json.loads(out)["hookSpecificOutput"]
    assert (code, decision["permissionDecision"]) == (0, "deny")
    assert "written only by guard commands" in decision["permissionDecisionReason"]


def test_a_goal_run_in_a_linked_worktree_cannot_edit_the_shared_guard_files(git_repo, tmp_path, capsys, monkeypatch):
    wt2 = tmp_path / "wt2"
    git_repo.git("worktree", "add", "-q", "-b", "feat/wt2", str(wt2))
    marker.start(wt2, "demo", "T1", "goal")
    marker.claim(wt2, "s1")
    monkeypatch.chdir(wt2)
    for target in (git_repo.guard / "decisions.jsonl", marker.path(wt2)):
        _, out = hook(capsys, monkeypatch, "pre-tool-use", {**_edit(target), "cwd": str(wt2)})
        assert json.loads(out)["hookSpecificOutput"]["permissionDecision"] == "deny"


def test_an_attended_session_may_edit_the_guards_files(git_repo, capsys, monkeypatch):
    started(git_repo, "attended")
    payload = {**_edit(git_repo.guard / "decisions.jsonl"), "cwd": str(git_repo.root)}
    assert hook(capsys, monkeypatch, "pre-tool-use", payload) == (0, "")


@pytest.mark.parametrize("name", ["tests/test_plain.py", "tests/test_café.py", "tests/test my.py", 'tests/test_"q".py'])
def test_freeze_denies_a_frozen_test_whatever_characters_its_name_has(git_repo, capsys, monkeypatch, name):
    started(git_repo)
    git_repo.write(name, FAIL_TEST)
    failing = [sys.executable, "-c", f"import sys; print({f'FAILED {name}::test_sub'!r}); sys.exit(1)"]
    assert main(["run", "red", "--", *failing]) == 0
    capsys.readouterr()
    _, out = hook(capsys, monkeypatch, "pre-tool-use", edit(git_repo, name))
    assert decision(out) == "deny"


# A later ticket may add to a file an earlier ticket froze, and nothing else ----------

RECORDED = (
    "import sys\n\n\n"
    "def test_sub():\n    from src.app import sub\n\n    assert sub(3, 1) == 2\n\n\n"
    "def test_sub_zero():\n    from src.app import sub\n\n    assert sub(1, 1) == 0\n"
)
APPENDED = RECORDED + "\n\ndef test_sub_negative():\n    from src.app import sub\n\n    assert sub(1, 3) == -2\n"
WITH_IMPORT = RECORDED.replace("import sys\n", "import os\nimport sys\n")
WITH_FIXTURE = RECORDED.replace("def test_sub_zero", "def numbers():\n    return 1, 1\n\n\ndef test_sub_zero")
WEAKENED = RECORDED.replace("assert sub(3, 1) == 2", "assert True")
TEST_REMOVED = RECORDED.split("def test_sub_zero")[0].rstrip() + "\n"
REORDERED = (
    "import sys\n\n\n"
    "def test_sub_zero():\n    from src.app import sub\n\n    assert sub(1, 1) == 0\n\n\n"
    "def test_sub():\n    from src.app import sub\n\n    assert sub(3, 1) == 2\n"
)
REINDENTED = RECORDED.replace("    assert sub(3, 1) == 2", "    if False:\n        assert sub(3, 1) == 2")
# A form feed or a lone CR is no new line to every language: the assertion below sits inside the comment.
FORM_FEED = RECORDED.replace("    assert sub(3, 1) == 2", "    # off\x0c    assert sub(3, 1) == 2")
LONE_CR = RECORDED.replace("    assert sub(3, 1) == 2", "    # off\r    assert sub(3, 1) == 2")
CRLF = APPENDED.replace("\n", "\r\n")
SHARED = "tests/test_sub.py"
ADD_IMPORT = ("import sys\n", "import os\nimport sys\n")
ADD_FIXTURE = ("def test_sub_zero", "def numbers():\n    return 1, 1\n\n\ndef test_sub_zero")
WEAKEN = ("assert sub(3, 1) == 2", "assert True")


def shared_file_frozen_by_t1(git_repo, capsys, mode="goal"):
    """On a spec branch T1 records RED on a two-test file and commits it; then T2 starts in the same session."""
    git_repo.git("checkout", "-q", "-b", "spec/demo")
    started(git_repo, mode)
    git_repo.write(SHARED, RECORDED)
    assert main(["run", "red", "--", *RED_CMD]) == 0
    capsys.readouterr()
    git_repo.commit("T1")
    next_ticket(git_repo, mode)


def write_tool(git_repo, content, rel=SHARED):
    payload = edit(git_repo, rel, tool="Write")
    payload["tool_input"]["content"] = content
    return payload


def edit_tool(git_repo, old, new, rel=SHARED, **extra):
    payload = edit(git_repo, rel)
    payload["tool_input"] |= {"old_string": old, "new_string": new, **extra}
    return payload


def multi_edit_tool(git_repo, *pairs, rel=SHARED):
    payload = edit(git_repo, rel, tool="MultiEdit")
    payload["tool_input"]["edits"] = [{"old_string": old, "new_string": new} for old, new in pairs]
    return payload


def reason_of(out):
    return json.loads(out)["hookSpecificOutput"]["permissionDecisionReason"]


def events(git_repo, ticket):
    return [r["event"] for r in evidence.records(git_repo.root, ticket)]


@pytest.mark.parametrize("mode", ["goal", "attended"])
@pytest.mark.parametrize(
    "build",
    [
        lambda repo: write_tool(repo, APPENDED),
        lambda repo: write_tool(repo, WITH_IMPORT),
        lambda repo: write_tool(repo, RECORDED),
        lambda repo: write_tool(repo, CRLF),
        lambda repo: edit_tool(repo, *ADD_IMPORT),
        lambda repo: edit_tool(repo, *ADD_FIXTURE),
        lambda repo: multi_edit_tool(repo, ADD_IMPORT, ADD_FIXTURE),
        lambda repo: edit_tool(repo, "    from src.app import sub\n", "    from src.app import sub\n    x = 1\n"),
    ],
    ids=[
        "appended-test",
        "import-by-write",
        "same-content",
        "crlf",
        "import-by-edit",
        "fixture",
        "multi-edit",
        "first-match",
    ],
)
def test_a_later_ticket_may_add_lines_to_a_test_file_an_earlier_ticket_froze(
    git_repo, capsys, monkeypatch, mode, build
):
    shared_file_frozen_by_t1(git_repo, capsys, mode)
    assert hook(capsys, monkeypatch, "pre-tool-use", build(git_repo)) == (0, "")
    assert "amendment_requested" not in events(git_repo, "T1") + events(git_repo, "T2")


@pytest.mark.parametrize(
    "build, line, text",
    [
        (lambda repo: edit_tool(repo, *WEAKEN), 7, "assert sub(3, 1) == 2"),
        (lambda repo: write_tool(repo, WEAKENED), 7, "assert sub(3, 1) == 2"),
        (lambda repo: write_tool(repo, TEST_REMOVED), 10, "def test_sub_zero():"),
        (lambda repo: write_tool(repo, REORDERED), 10, "def test_sub_zero():"),
        (lambda repo: write_tool(repo, REINDENTED), 7, "assert sub(3, 1) == 2"),
        (lambda repo: write_tool(repo, FORM_FEED), 7, "assert sub(3, 1) == 2"),
        (lambda repo: write_tool(repo, LONE_CR), 7, "assert sub(3, 1) == 2"),
        (lambda repo: write_tool(repo, ""), 1, "import sys"),
        (lambda repo: multi_edit_tool(repo, ADD_IMPORT, WEAKEN), 7, "assert sub(3, 1) == 2"),
        (
            lambda repo: edit_tool(repo, "from src.app import sub", "pass", replace_all=True),
            5,
            "from src.app import sub",
        ),
        (lambda repo: edit_tool(repo, "def test_sub():\n", "def test_sub(): return\n"), 4, "def test_sub():"),
    ],
    ids=[
        "assertion-by-edit",
        "assertion-by-write",
        "removed-test",
        "reordered",
        "reindented",
        "form-feed",
        "lone-cr",
        "emptied",
        "multi-edit",
        "replace-all",
        "same-line-return",
    ],
)
def test_goal_mode_denies_an_edit_that_changes_or_removes_a_line_an_earlier_ticket_recorded(
    git_repo, capsys, monkeypatch, build, line, text
):
    shared_file_frozen_by_t1(git_repo, capsys)
    code, out = hook(capsys, monkeypatch, "pre-tool-use", build(git_repo))
    assert (code, decision(out)) == (0, "deny")
    assert reason_of(out).startswith(
        f"{SHARED} is frozen after RED for earlier ticket T1: this edit changes or removes line {line} "
        f"of its recorded tests (`{text}`). A later ticket may only add lines. Never weaken a test to get a pass; "
        "if it contradicts the spec, block ticket T2 with `guard block`."
    )


@pytest.mark.parametrize(
    "tool_input",
    [
        {},
        {"old_string": "not in the file", "new_string": "x"},
        {"old_string": "", "new_string": "x"},
        {"old_string": 7, "new_string": "x"},
    ],
    ids=["no-texts", "no-match", "empty-old", "not-a-string"],
)
def test_goal_mode_denies_an_edit_whose_result_cannot_be_worked_out(git_repo, capsys, monkeypatch, tool_input):
    shared_file_frozen_by_t1(git_repo, capsys)
    payload = edit(git_repo, SHARED)
    payload["tool_input"] |= tool_input
    _, out = hook(capsys, monkeypatch, "pre-tool-use", payload)
    assert decision(out) == "deny"
    assert "this edit changes or removes line 1 of its recorded tests (`import sys`)" in reason_of(out)


def test_goal_mode_denies_a_notebook_edit_and_a_malformed_multi_edit_of_a_recorded_file(git_repo, capsys, monkeypatch):
    shared_file_frozen_by_t1(git_repo, capsys)
    notebook = edit(git_repo, SHARED, tool="NotebookEdit")
    notebook["tool_input"] = {"notebook_path": str(git_repo.root / SHARED), "new_source": APPENDED}
    malformed = edit(git_repo, SHARED, tool="MultiEdit")
    malformed["tool_input"]["edits"] = ["not an edit"]
    for payload in (notebook, malformed):
        _, out = hook(capsys, monkeypatch, "pre-tool-use", payload)
        assert decision(out) == "deny"
        assert "this edit changes or removes line 1 of its recorded tests (`import sys`)" in reason_of(out)


def test_an_attended_session_is_asked_before_a_recorded_line_changes_and_both_tickets_record_it(
    git_repo, capsys, monkeypatch
):
    shared_file_frozen_by_t1(git_repo, capsys, "attended")
    _, out = hook(capsys, monkeypatch, "pre-tool-use", edit_tool(git_repo, *WEAKEN))
    assert decision(out) == "ask"
    assert reason_of(out).startswith(
        f"{SHARED} is frozen after RED for earlier ticket T1: this edit changes or removes line 7 "
        "of its recorded tests (`assert sub(3, 1) == 2`). Approve only as a deliberate test amendment."
    )
    rec = evidence.records(git_repo.root, "T2")[-1]
    assert (rec["event"], rec["file"], rec["owner_ticket"]) == ("amendment_requested", SHARED, "T1")
    owner = evidence.records(git_repo.root, "T1")[-1]
    assert (owner["event"], owner["file"], owner["from_ticket"]) == ("amendment_requested", SHARED, "T2")


def test_an_edit_is_judged_against_the_recorded_version_not_the_file_on_disk(git_repo, capsys, monkeypatch):
    shared_file_frozen_by_t1(git_repo, capsys)
    git_repo.write(SHARED, WEAKENED)  # a shell write the hook never saw
    _, out = hook(capsys, monkeypatch, "pre-tool-use", edit_tool(git_repo, *ADD_IMPORT))
    assert decision(out) == "deny"
    assert "line 7 of its recorded tests (`assert sub(3, 1) == 2`)" in reason_of(out)
    restore = edit_tool(git_repo, "assert True", "assert sub(3, 1) == 2")
    assert hook(capsys, monkeypatch, "pre-tool-use", restore) == (0, "")


def test_a_later_ticket_may_rewrite_the_lines_it_added_itself_before_its_red(git_repo, capsys, monkeypatch):
    shared_file_frozen_by_t1(git_repo, capsys)
    git_repo.write(SHARED, APPENDED)
    payload = edit_tool(git_repo, "assert sub(1, 3) == -2", "assert sub(1, 3) == 1 - 3")
    assert hook(capsys, monkeypatch, "pre-tool-use", payload) == (0, "")


def test_the_current_tickets_own_freeze_still_denies_an_added_line_after_its_red(git_repo, capsys, monkeypatch):
    shared_file_frozen_by_t1(git_repo, capsys)
    git_repo.write(SHARED, APPENDED)
    assert main(["run", "red", "--", *RED_CMD]) == 0
    capsys.readouterr()
    _, out = hook(capsys, monkeypatch, "pre-tool-use", edit_tool(git_repo, *ADD_IMPORT))
    assert decision(out) == "deny"
    assert f"{SHARED} is frozen after RED for ticket T2." in reason_of(out)


def test_post_tool_use_records_no_amendment_when_a_later_ticket_only_added_lines(git_repo, capsys, monkeypatch):
    shared_file_frozen_by_t1(git_repo, capsys, "attended")
    git_repo.write(SHARED, APPENDED)
    assert hook(capsys, monkeypatch, "post-tool-use", applied(git_repo, SHARED, "Write")) == (0, "")
    assert "amendment_applied" not in events(git_repo, "T1") + events(git_repo, "T2")


def test_post_tool_use_records_an_amendment_for_both_tickets_when_a_recorded_line_changed(
    git_repo, capsys, monkeypatch
):
    shared_file_frozen_by_t1(git_repo, capsys, "attended")
    git_repo.write(SHARED, WEAKENED)
    hook(capsys, monkeypatch, "post-tool-use", applied(git_repo, SHARED))
    rec = evidence.records(git_repo.root, "T2")[-1]
    assert (rec["event"], rec["file"], rec["owner_ticket"]) == ("amendment_applied", SHARED, "T1")
    owner = evidence.records(git_repo.root, "T1")[-1]
    assert (owner["event"], owner["file"], owner["from_ticket"]) == ("amendment_applied", SHARED, "T2")


def frozen_flags(git_repo, ticket="T2"):
    rec = [r for r in evidence.records(git_repo.root, ticket) if r["event"] == "tamper_scan"][-1]
    return [
        (f["kind"], f["file"], f.get("line"), f["detail"]) for f in rec["flags"] if f["kind"] == "frozen-test-changed"
    ]


def changed(line, text, owner="T1"):
    detail = f"earlier ticket {owner} recorded line {line}, now changed or removed: {text}"
    return [("frozen-test-changed", SHARED, line, detail)]


@pytest.mark.parametrize(
    "content", [APPENDED, WITH_IMPORT, WITH_FIXTURE, CRLF], ids=["appended", "import", "fixture", "crlf"]
)
def test_tamper_scan_raises_no_flag_when_a_later_ticket_only_added_lines_with_no_hook_call(git_repo, capsys, content):
    shared_file_frozen_by_t1(git_repo, capsys)
    (git_repo.root / SHARED).write_bytes(content.encode())
    assert main(["tamper-scan"]) == 0
    assert frozen_flags(git_repo) == []


@pytest.mark.parametrize(
    "content, line, text",
    [
        (WEAKENED, 7, "assert sub(3, 1) == 2"),
        (TEST_REMOVED, 10, "def test_sub_zero():"),
        (REORDERED, 10, "def test_sub_zero():"),
        (REINDENTED, 7, "assert sub(3, 1) == 2"),
        (FORM_FEED, 7, "assert sub(3, 1) == 2"),
        (LONE_CR, 7, "assert sub(3, 1) == 2"),
        (None, 1, "import sys"),
    ],
    ids=["assertion", "removed-test", "reordered", "reindented", "form-feed", "lone-cr", "deleted-file"],
)
def test_tamper_scan_flags_a_recorded_line_changed_by_writing_the_file_directly(git_repo, capsys, content, line, text):
    shared_file_frozen_by_t1(git_repo, capsys)
    if content is None:
        (git_repo.root / SHARED).unlink()
    else:
        (git_repo.root / SHARED).write_bytes(content.encode())
    assert main(["tamper-scan"]) == 1
    assert frozen_flags(git_repo) == changed(line, text)


def test_tamper_scan_flags_a_recorded_line_changed_in_a_commit_since_the_ticket_started(git_repo, capsys):
    shared_file_frozen_by_t1(git_repo, capsys)
    git_repo.write(SHARED, WEAKENED)
    git_repo.commit("T2 work")
    assert main(["tamper-scan"]) == 1
    assert frozen_flags(git_repo) == changed(7, "assert sub(3, 1) == 2")


def test_tamper_scan_still_flags_an_earlier_tickets_line_after_the_current_ticket_froze_the_file_too(git_repo, capsys):
    shared_file_frozen_by_t1(git_repo, capsys)
    git_repo.write(SHARED, APPENDED.replace("assert sub(3, 1) == 2", "assert True"))
    assert main(["run", "red", "--", *RED_CMD]) == 0
    capsys.readouterr()
    assert main(["tamper-scan"]) == 1
    assert frozen_flags(git_repo) == changed(7, "assert sub(3, 1) == 2")


def test_tamper_scan_does_not_hold_a_later_ticket_to_a_file_frozen_on_another_branch(git_repo, capsys):
    git_repo.git("checkout", "-q", "-b", "spec/demo")
    git_repo.write("docs/specs/todo/demo/notes.md", "spec branch commit\n")
    git_repo.commit("spec")
    started(git_repo)
    git_repo.write(SHARED, RECORDED)
    assert main(["run", "red", "--", *RED_CMD]) == 0
    capsys.readouterr()
    git_repo.commit("T1")
    marker.clear(git_repo.root)
    git_repo.git("checkout", "-q", "-b", "spec/other", "main")
    git_repo.write(SHARED, RECORDED)
    git_repo.commit("same file, other branch")
    next_ticket(git_repo)
    git_repo.write(SHARED, WEAKENED)
    assert main(["tamper-scan"]) == 0
    assert frozen_flags(git_repo) == []


def test_only_an_attended_session_clears_a_frozen_test_changed_flag_with_a_reason(git_repo, capsys):
    shared_file_frozen_by_t1(git_repo, capsys, "attended")
    git_repo.write(SHARED, WEAKENED)
    assert main(["tamper-scan"]) == 1
    assert frozen_flags(git_repo) == changed(7, "assert sub(3, 1) == 2")
    assert main(["tamper-scan", "--reason", "TS1=owner dropped the old contract"]) == 0
    marker.update(git_repo.root, mode="goal")
    assert main(["tamper-scan", "--reason", "TS1=fine"]) == 1
    assert frozen_flags(git_repo) == changed(7, "assert sub(3, 1) == 2")


def shared_file_frozen_by_t1_and_t2(git_repo, capsys):
    """T1 records the file; T2 appends a test, records RED and commits; then T3 starts."""
    shared_file_frozen_by_t1(git_repo, capsys)
    git_repo.write(SHARED, APPENDED)
    assert main(["run", "red", "--", *RED_CMD]) == 0
    capsys.readouterr()
    git_repo.commit("T2")
    marker.clear(git_repo.root)
    marker.start(git_repo.root, "demo", "T3", "goal")
    marker.claim(git_repo.root, "s1")


def test_a_file_frozen_by_two_earlier_tickets_is_held_to_the_latest_recorded_version(git_repo, capsys, monkeypatch):
    shared_file_frozen_by_t1_and_t2(git_repo, capsys)
    more = APPENDED + "\n\ndef test_sub_same():\n    from src.app import sub\n\n    assert sub(2, 2) == 0\n"
    assert hook(capsys, monkeypatch, "pre-tool-use", write_tool(git_repo, more)) == (0, "")
    for old, line in (("assert sub(3, 1) == 2", 7), ("assert sub(1, 3) == -2", 19)):
        _, out = hook(capsys, monkeypatch, "pre-tool-use", edit_tool(git_repo, old, "assert True"))
        assert decision(out) == "deny"
        assert f"earlier ticket T2: this edit changes or removes line {line} of its recorded tests (`{old}`)" in (
            reason_of(out)
        )
        git_repo.write(SHARED, APPENDED.replace(old, "assert True"))
        assert main(["tamper-scan"]) == 1
        capsys.readouterr()
        assert frozen_flags(git_repo, "T3") == changed(line, old, "T2")
        git_repo.write(SHARED, APPENDED)
    git_repo.write(SHARED, more)
    assert main(["tamper-scan"]) == 0
    assert frozen_flags(git_repo, "T3") == []
