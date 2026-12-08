"""`guard run red`: the failed-test check never trusts a folder it did not follow (plan-checks-rv-4)."""

import sys

import pytest
from ticket_guard import evidence, marker

PT = f'"{sys.executable}" -B -m pytest -q -p no:cacheprovider'
UT = f'"{sys.executable}" -B -m unittest'
FAILS = "def test_t():\n    assert 1 == 2\n"
PASSES = "def test_t():\n    assert 1 == 1\n"
U_FAILS = "import unittest\n\n\nclass T(unittest.TestCase):\n    def test_t(self):\n        self.assertEqual(1, 2)\n"
U_PASSES = U_FAILS.replace("1, 2", "1, 1")
IN_PKG = f"cd pkg && {PT} tests/test_a.py"

# A command that changes folder in a way the guard does not follow, per runner.
PYTEST_ELSEWHERE = {
    "sh -c in one string": f"sh -c '{IN_PKG}'",
    "bash -lc in one string": f"bash -lc '{IN_PKG}'",
    "sh -c under timeout": f"timeout 60 sh -c '{IN_PKG}'",
    "pushd in a quoted script": f"bash -c 'pushd pkg >/dev/null && {PT} tests/test_a.py'",
    "env --chdir": f"env --chdir=pkg {PT} tests/test_a.py",
    "env -C": f"env -C pkg {PT} tests/test_a.py",
}
UNITTEST_ELSEWHERE = {
    "discover with a start folder": f"{UT} discover pkg/tests",
    "discover --start-directory": f"{UT} discover --start-directory pkg/tests",
    "discover -t": f"{UT} discover -t pkg/tests pkg/tests",
    "discover -p then a start folder": f"{UT} discover -p 'test_*.py' pkg/tests",
    "discover after -munittest": f'"{sys.executable}" -B -munittest discover pkg/tests',
}
FIND_ELSEWHERE = f"find pkg/tests -name test_a.py -execdir {PT} {{}} +"
ELSEWHERE = [
    *(
        pytest.param("tests/test_a.py", "pkg/tests/test_a.py", FAILS, PASSES, cmd, id=name)
        for name, cmd in PYTEST_ELSEWHERE.items()
    ),
    *(
        pytest.param("test_u.py", "pkg/tests/test_u.py", U_FAILS, U_PASSES, cmd, id=name)
        for name, cmd in UNITTEST_ELSEWHERE.items()
    ),
    pytest.param("test_a.py", "pkg/tests/test_a.py", FAILS, PASSES, FIND_ELSEWHERE, id="find -execdir"),
]


def run_red(git_repo, capsys, base, changed, command):
    """Commit `base`, start T1, write `changed`, run RED: the exit code, the record and stderr."""
    from ticket_guard.__main__ import main

    for rel, text in base.items():
        git_repo.write(rel, text)
    git_repo.commit("the files the ticket did not change")
    marker.start(git_repo.root, "demo", "T1", "goal")
    marker.claim(git_repo.root, "s1")
    for rel, text in changed.items():
        git_repo.write(rel, text)
    code = main(["run", "red", "--", *command])
    return code, evidence.records(git_repo.root, "T1")[-1], capsys.readouterr().err


@pytest.mark.parametrize("twin, in_pkg, fails, passes, script", ELSEWHERE)
def test_red_is_never_refused_for_a_folder_change_the_guard_did_not_follow(
    git_repo, capsys, twin, in_pkg, fails, passes, script
):
    # the ticket's failing test is under pkg/; the root holds an unchanged, passing file the output's path also fits
    code, rec, err = run_red(git_repo, capsys, {twin: passes}, {in_pkg: fails}, [script])
    assert "RED is not valid" not in err
    assert (code, rec["valid"], rec["reason"], rec.get("failed_tests")) == (0, True, None, "not checked")


@pytest.mark.parametrize("twin, in_pkg, fails, passes, script", ELSEWHERE)
def test_red_never_records_an_unrelated_failure_as_checked_after_a_folder_change_it_did_not_follow(
    git_repo, capsys, twin, in_pkg, fails, passes, script
):
    # the failing test is an old one under pkg/; the ticket changed the root file of the same name, which did not run
    code, rec, err = run_red(git_repo, capsys, {in_pkg: fails}, {twin: fails}, [script])
    assert "RED is not valid" not in err
    assert (code, rec["valid"], rec.get("failed_tests")) == (0, True, "not checked")


def test_red_is_not_checked_when_python_changes_folder_itself(git_repo, capsys):
    script = (
        "import os, sys, pytest; os.chdir('pkg'); "
        "sys.exit(pytest.main(['-q', '-p', 'no:cacheprovider', 'tests/test_a.py']))"
    )
    command = [sys.executable, "-B", "-c", script]
    code, rec, err = run_red(git_repo, capsys, {"tests/test_a.py": PASSES}, {"pkg/tests/test_a.py": FAILS}, command)
    assert "RED is not valid" not in err
    assert (code, rec["valid"], rec.get("failed_tests")) == (0, True, "not checked")


def test_red_is_not_checked_when_the_command_cannot_be_split_into_words(git_repo, capsys):
    script = f"{PT} tests <<EOF\nit's\nEOF"  # sh reads a here-document; shlex sees a quote that never closes
    code, rec, err = run_red(git_repo, capsys, {"tests/test_old.py": FAILS}, {"tests/test_new.py": FAILS}, [script])
    assert "RED is not valid" not in err
    assert (code, rec["valid"], rec.get("failed_tests")) == (0, True, "not checked")


@pytest.mark.parametrize(
    "script",
    [f"{PT} tests; true && false", f"({PT} tests)", f"echo `{PT} tests` && false"],
    ids=["a semicolon", "a subshell", "backticks"],
)
def test_red_is_not_checked_when_punctuation_outside_quotes_may_hide_a_folder_change(git_repo, capsys, script):
    code, rec, err = run_red(git_repo, capsys, {"tests/test_old.py": FAILS}, {"tests/test_new.py": FAILS}, [script])
    assert "RED is not valid" not in err
    assert (code, rec["valid"], rec.get("failed_tests")) == (0, True, "not checked")


STRAY_AT_THE_ROOT = {
    "pytest -s": [f"{PT} -s tests"],
    "parentheses in a quoted argument": [f"{PT} tests -k '(test_t)'"],
    "a semicolon and a backtick in a quoted argument": [f"{PT} tests -o 'junit_suite_name=a;b`c'"],
    "parentheses in a double-quoted argument": [f'{PT} tests -k "(test_t)"'],
    "a quoted script without a folder change": [f"sh -c '{PT} tests; exit 1'"],
    "punctuation in an argument passed as argv": [
        sys.executable,
        "-c",
        "import sys; print('FAILED tests/test_new.py::test_t'); print('FAILED tests/test_old.py::test_t'); sys.exit(1)",
    ],
    "a later name that maps to no file": [f"{PT} tests || {UT} nosuchmod_x"],
}


@pytest.mark.parametrize("command", STRAY_AT_THE_ROOT.values(), ids=STRAY_AT_THE_ROOT.keys())
def test_red_does_not_check_an_unrelated_failure_when_the_interpreter_is_named_by_path(git_repo, capsys, command):
    code, rec, err = run_red(git_repo, capsys, {"tests/test_old.py": FAILS}, {"tests/test_new.py": FAILS}, command)
    assert "RED is not valid" not in err
    assert (code, rec["valid"], rec["reason"]) == (0, True, None)
    assert rec.get("failed_tests") == "not checked"


@pytest.mark.parametrize(
    "script",
    [f"{UT} discover", f"{UT} discover -v -p 'test_*.py'", f"{UT} discover --pattern='test_*.py' -k test_t"],
    ids=["no arguments", "-p", "--pattern= and -k"],
)
def test_red_does_not_check_an_unrelated_failure_under_unittest_discover_from_the_root(git_repo, capsys, script):
    code, rec, _ = run_red(git_repo, capsys, {"test_old.py": U_FAILS}, {"test_new.py": U_FAILS}, [script])
    assert (code, rec["valid"], rec["reason"]) == (0, True, None)
    assert rec.get("failed_tests") == "not checked"


def test_red_does_not_check_an_unrelated_failure_reached_from_a_folder_by_interpreter_path(git_repo, capsys):
    script = f"cd pkg && {PT} -s tests ../tests/test_old.py"
    base, changed = {"tests/test_old.py": FAILS}, {"pkg/tests/test_a.py": FAILS}
    code, rec, _ = run_red(git_repo, capsys, base, changed, [script])
    assert (code, rec["reason"]) == (0, None)
    assert rec.get("failed_tests") == "not checked"


CHECKED = {
    "cd && with a twin at the root": ([IN_PKG], "pkg/tests/test_a.py"),
    "sh -c as argv": (["sh", "-c", IN_PKG], "pkg/tests/test_a.py"),
    "cd ./pkg/ &&": ([f"cd ./pkg/ && {PT} tests/test_a.py"], "pkg/tests/test_a.py"),
    "pytest -c": ([f"{PT} -c pkg/pytest.ini pkg/tests/test_a.py"], "pkg/tests/test_a.py"),
    "pytest -s": ([f"{PT} -s pkg/tests/test_a.py"], "pkg/tests/test_a.py"),
    "pytest -k with parentheses": ([f"{PT} pkg/tests/test_a.py -k '(test_t)'"], "pkg/tests/test_a.py"),
    "cd && unittest by dotted name": ([f"cd pkg && {UT} tests.test_u"], "pkg/tests/test_u.py"),
    "unittest by dotted name": ([f"{UT} pkg.tests.test_u"], "pkg/tests/test_u.py"),
}


@pytest.mark.parametrize("command, path", CHECKED.values(), ids=CHECKED.keys())
def test_red_accepts_a_correct_run_unchecked_when_the_interpreter_is_named_by_path(git_repo, capsys, command, path):
    base = {"tests/test_a.py": PASSES, "pkg/pytest.ini": "[pytest]\n"}
    changed = {path: U_FAILS if path.endswith("test_u.py") else FAILS}
    code, rec, _ = run_red(git_repo, capsys, base, changed, command)
    assert (code, rec["valid"], rec["reason"], rec.get("failed_tests")) == (0, True, None, "not checked")
