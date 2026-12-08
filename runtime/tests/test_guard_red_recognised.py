"""`guard run red`: the failed-test check runs only for a plain pytest or unittest command (plan-checks-rv-6)."""

import os
import sys

import pytest
from ticket_guard import evidence, marker

PT = "python -m pytest -q -p no:cacheprovider"
UT = "python -m unittest"
PY3N = f"python3.{sys.version_info.minor}"
ABS_PT = f'"{sys.executable}" -B -m pytest -q -p no:cacheprovider'
ABS_UT = f'"{sys.executable}" -B -m unittest'
FAILS = "def test_t():\n    assert 1 == 2\n"
PASSES = "def test_t():\n    assert 1 == 1\n"
U_FAILS = "import unittest\n\n\nclass T(unittest.TestCase):\n    def test_t(self):\n        self.assertEqual(1, 2)\n"
U_PASSES = U_FAILS.replace("1, 2", "1, 1")
DISCOVER = f"{UT} discover -s pkg/tests"
A, U = "pkg/tests/test_a.py", "pkg/tests/test_u.py"
# every option the rule lets through; `-ra` after `-rN` turns the summary lines back on
EVERY_OPTION = (
    "-q -v -vv -s -l --lf --ff -rN -ra --no-header --tb=short --maxfail=5 -x -k test_t -m 'not slow' -p no:doctest"
)


@pytest.fixture
def plain(git_repo, tmp_path, monkeypatch):
    """`pytest`, `py.test`, `python`, `python3` and `python3.<n>` on PATH as this interpreter; wrappers that only pass on."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    runs_tests = f'exec "{sys.executable}" -m pytest -q -p no:cacheprovider tests'
    scripts = {name: f'exec "{sys.executable}" "$@"' for name in ("python", "python3", PY3N)}
    scripts |= {name: f'exec "{sys.executable}" -m pytest "$@"' for name in ("pytest", "py.test", "\u0440\u0443test")}
    scripts |= {name: 'shift\nexec "$@"' for name in ("uv", "poetry")}
    scripts |= {name: runs_tests for name in ("make", "tox", "nox", "npm")}
    for name, body in scripts.items():
        (bin_dir / name).write_text(f"#!/bin/sh\n{body}\n", encoding="utf-8")
        (bin_dir / name).chmod(0o755)
    monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setenv("PYTHONDONTWRITEBYTECODE", "1")
    monkeypatch.delenv("CDPATH", raising=False)
    return git_repo


def run_red(repo, capsys, base, changed, command):
    """Commit `base`, start T1, write `changed`, run RED: the exit code, the record and stderr."""
    from ticket_guard.__main__ import main

    for rel, text in base.items():
        repo.write(rel, text)
    repo.commit("the files the ticket did not change")
    marker.start(repo.root, "demo", "T1", "goal")
    marker.claim(repo.root, "s1")
    for rel, text in changed.items():
        repo.write(rel, text)
    code = main(["run", "red", "--", *[word.replace("{root}", str(repo.root)) for word in command]])
    return code, evidence.records(repo.root, "T1")[-1], capsys.readouterr().err


def refusal(test, path):
    return f"RED is not valid: {test} failed, and this ticket did not add or change {path}"


# Recognised: checked against the folder the command ran in ---------------------------------------

IN_THE_TICKETS_FOLDER = {
    "pytest": [f"pytest -q {A}"],
    "pytest as separate words": ["pytest", "-q", A],
    "py.test": [f"py.test -q {A}"],
    "python -m pytest": [f"{PT} {A}"],
    "python -m pytest as separate words": ["python", "-m", "pytest", "-q", A],
    "python3 -m pytest": [f"python3 -m pytest -q {A}"],
    "python3.<n> -m pytest": [f"{PY3N} -m pytest -q {A}"],
    "cd && pytest": ["cd pkg && pytest -q tests/test_a.py"],
    "cd ./pkg/ && python -m pytest": [f"cd ./pkg/ && {PT} tests/test_a.py"],
    "cd pkg/tests && py.test": ["cd pkg/tests && py.test -q test_a.py"],
    "every pytest option": [f"cd pkg && pytest {EVERY_OPTION} tests/test_a.py"],
    "-k with spaces in quotes": [f"{PT} {A} -k 'test_t or test_x'"],
    "-k with spaces as separate words": ["pytest", "-q", A, "-k", "test_t or test_x"],
    "a node id": [f"cd pkg && {PT} tests/test_a.py::test_t"],
    "a path that leaves the folder and comes back": [f"cd pkg && {PT} ../pkg/tests/test_a.py"],
    "python -m unittest by dotted name": [f"{UT} -v -q -f -b pkg.tests.test_u"],
    "python3 -m unittest by file path": ["python3 -m unittest pkg/tests/test_u.py"],
    "cd && python -m unittest": [f"cd pkg && {UT} tests.test_u"],
    "python -m unittest as separate words": ["python", "-m", "unittest", "-v", "pkg.tests.test_u"],
    "uv run pytest": [f"uv run pytest -q {A}"],
    "uv run python -m pytest as separate words": ["uv", "run", "python", "-m", "pytest", "-q", A],
    "poetry run python -m pytest": [f"poetry run {PT} {A}"],
    "cd && uv run pytest": ["cd pkg && uv run pytest -q tests/test_a.py"],
    "poetry run python -m unittest": [f"poetry run {UT} pkg.tests.test_u"],
}


@pytest.mark.parametrize("command", IN_THE_TICKETS_FOLDER.values(), ids=IN_THE_TICKETS_FOLDER.keys())
def test_red_checks_a_plain_runner_command_against_the_folder_it_ran_in(plain, capsys, command):
    # the same relative path exists at the root, unchanged and passing: only the right folder gives the right file
    unit = "unittest" in " ".join(command)
    path, fails = (U, U_FAILS) if unit else (A, FAILS)
    base = {"tests/test_u.py": U_PASSES} if unit else {"tests/test_a.py": PASSES}
    code, rec, _ = run_red(plain, capsys, base, {path: fails}, command)
    assert (code, rec["valid"], rec["reason"], rec.get("failed_tests")) == (0, True, None, [f"{path}::test_t"])


STRAY = {
    "pytest": (["pytest -q tests"], "tests/"),
    "py.test": (["py.test -q tests"], "tests/"),
    "python -m pytest": ([f"{PT} tests"], "tests/"),
    "python3 -m pytest": (["python3", "-m", "pytest", "-q", "tests"], "tests/"),
    "python3.<n> -m pytest": ([f"{PY3N} -m pytest -q tests"], "tests/"),
    "cd && pytest": (["cd pkg && pytest -q tests"], "pkg/tests/"),
    "python -m unittest": ([f"{UT} tests.test_new tests.test_old"], "tests/"),
    "python3 -m unittest by file path": (["python3 -m unittest -v tests/test_new.py tests/test_old.py"], "tests/"),
    "cd && python -m unittest": ([f"cd pkg && {UT} tests.test_new tests.test_old"], "pkg/tests/"),
    "uv run pytest": (["uv run pytest -q tests"], "tests/"),
    "poetry run python -m pytest": ([f"poetry run {PT} tests"], "tests/"),
}


@pytest.mark.parametrize("command, folder", STRAY.values(), ids=STRAY.keys())
def test_red_refuses_an_unrelated_failure_under_a_plain_runner_command(plain, capsys, command, folder):
    fails = U_FAILS if "unittest" in " ".join(command) else FAILS
    old, new = f"{folder}test_old.py", f"{folder}test_new.py"
    code, rec, err = run_red(plain, capsys, {old: fails}, {new: fails}, command)
    expected = refusal(f"{old}::test_t", old)
    assert err.splitlines()[-1:] == [expected]
    assert (code, rec["valid"], rec["reason"]) == (1, False, expected)
    assert rec.get("failed_tests") == [f"{new}::test_t", f"{old}::test_t"]


def test_red_refuses_an_unrelated_failure_a_plain_command_reached_outside_the_folder_it_changed_into(plain, capsys):
    command = [f"cd pkg && {PT} tests ../tests/test_old.py"]
    code, rec, _ = run_red(plain, capsys, {"tests/test_old.py": FAILS}, {A: FAILS}, command)
    assert (code, rec["reason"]) == (1, refusal("tests/test_old.py::test_t", "tests/test_old.py"))
    assert rec.get("failed_tests") == [f"{A}::test_t", "tests/test_old.py::test_t"]


def test_red_follows_a_plain_cd_through_a_link_to_a_folder_of_the_repository(plain, capsys):
    (plain.root / "link").symlink_to("pkg")
    command = [f"cd link && {PT} tests/test_a.py"]
    code, rec, _ = run_red(plain, capsys, {"tests/test_a.py": PASSES}, {A: FAILS}, command)
    assert (code, rec["valid"], rec["reason"], rec.get("failed_tests")) == (0, True, None, [f"{A}::test_t"])


def outside_test(repo):
    """A failing test next to the repository, where no repository path fits it."""
    (repo.root.parent / "outside").mkdir()
    (repo.root.parent / "outside" / "test_out.py").write_text(FAILS, encoding="utf-8")


def test_red_records_not_checked_when_a_plain_command_names_a_test_the_guard_cannot_place(plain, capsys):
    outside_test(plain)
    command = [f"{PT} tests/test_new.py ../outside/test_out.py"]
    code, rec, err = run_red(plain, capsys, {"tests/test_a.py": PASSES}, {"tests/test_new.py": FAILS}, command)
    assert "RED is not valid" not in err
    assert (code, rec["valid"], rec["reason"], rec.get("failed_tests")) == (0, True, None, "not checked")


def test_red_still_refuses_a_placed_stray_when_a_plain_command_names_another_test_it_cannot_place(plain, capsys):
    outside_test(plain)
    command = [f"{PT} tests ../outside/test_out.py"]
    base, changed = {"tests/test_old.py": FAILS}, {"tests/test_new.py": FAILS}
    code, rec, _ = run_red(plain, capsys, base, changed, command)
    assert (code, rec["reason"]) == (1, refusal("tests/test_old.py::test_t", "tests/test_old.py"))


def test_summary_has_no_failed_tests_part_after_a_plain_runner_command_was_checked(plain, capsys):
    from ticket_guard.__main__ import main

    needs_sub = "def test_t():\n    from src.app import sub\n\n    assert sub(3, 1) == 2\n"
    code, rec, _ = run_red(
        plain, capsys, {"tests/test_a.py": PASSES}, {"tests/test_new.py": needs_sub}, [f"{PT} tests"]
    )
    assert (code, rec.get("failed_tests")) == (0, ["tests/test_new.py::test_t"])
    plain.write("src/app.py", "def add(a, b):\n    return a + b\n\n\ndef sub(a, b):\n    return a - b\n")
    assert main(["run", "green", "--", "python", "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"]) == 0
    for cmd in (["rerun"], ["red-replay"], ["tamper-scan"]):
        assert main([*cmd]) == 0
    capsys.readouterr()
    assert main(["summary"]) == 0
    out = capsys.readouterr().out
    assert out.startswith("RED `") and "failed tests" not in out


# Not recognised: accepted and recorded `not checked`, in both layouts ---------------------------

# the 22 shapes of the third recheck, then shapes the three older probes found wrong
SHAPES = {
    "G1 sh -c discover -s in one string": ([f"sh -c '{DISCOVER}'"], U),
    "G2 timeout sh -c discover -s": (["timeout", "60", "sh", "-c", DISCOVER], U),
    "G3 bash -lc discover -s": (["bash", "-lc", f"{ABS_UT} discover -s pkg/tests"], U),
    "G4 discover --start=": ([f"{UT} discover --start=pkg/tests"], U),
    "G5 discover -vs glued": ([f"{UT} discover -vspkg/tests"], U),
    "G6 DISCOVER -s": ([f"{UT} DISCOVER -s pkg/tests"], U),
    "G7 env --chd=": ([f"env --chd=pkg {PT} tests/test_a.py"], A),
    "G8 env -vC": ([f"env -vC pkg {PT} tests/test_a.py"], A),
    "G9 env with a quoted -C": ([f"env '-C' pkg {PT} tests/test_a.py"], A),
    "G10 PYTEST_ADDOPTS=--rootdir": ([f"PYTEST_ADDOPTS=--rootdir=pkg {PT} {A}"], A),
    "G11 eval": ([f"eval '{DISCOVER}'"], U),
    "G12 cd && sh -c discover -s": ([f"cd pkg && sh -c '{UT} discover -s tests'"], U),
    "G13 sh -c discover -s as separate words": (["sh", "-c", DISCOVER], U),
    "G14 cd pkg/tests && discover": ([f"cd pkg/tests && {UT} discover"], U),
    "G15 discover --top= --start=": ([f"{UT} discover --top=pkg/tests --start=pkg/tests"], U),
    "G16 cd spelled with quotes inside": ([f'c""d pkg && {PT} tests/test_a.py'], A),
    "G17 pytest --rootdir=": ([f"{PT} --rootdir=pkg {A}"], A),
    "G18 sh -ec in one string": ([f"sh -ec 'cd pkg && {PT} tests/test_a.py'"], A),
    "G19 cd && then a new line": ([f"cd pkg &&\n{PT} tests/test_a.py"], A),
    "G20 xargs supplies -s": ([f"echo -s pkg/tests | xargs {UT} discover"], U),
    "G21 python -c changing sys.path": (
        ["python", "-c", "import sys,unittest; sys.path.insert(0,'pkg/tests'); unittest.main(module='test_u')"],
        U,
    ),
    "G22 python -c with fchdir": (
        [
            "python",
            "-c",
            "import os,sys,pytest; os.fchdir(os.open('pkg',os.O_RDONLY)); "
            "sys.exit(pytest.main(['-q','-p','no:cacheprovider','tests/test_a.py']))",
        ],
        A,
    ),
    "a script that changes folder": (["sh", "run.sh"], A),
    "env --chdir=": ([f"env --chdir=pkg {PT} tests/test_a.py"], A),
    "discover with a start folder": ([f"{UT} discover pkg/tests"], U),
    "find -execdir": ([f"find pkg/tests -name test_a.py -execdir {PT} {{}} +"], A),
}
EXTRA = {"run.sh": f"cd pkg\n{PT} tests/test_a.py\n"}


def twin_of(command, in_pkg):
    """The root file whose path the run's output also fits."""
    if in_pkg == U:
        return "test_u.py"
    return "test_a.py" if "-execdir" in command[0] else "tests/test_a.py"


@pytest.mark.parametrize("command, in_pkg", SHAPES.values(), ids=SHAPES.keys())
def test_red_is_never_refused_for_a_command_the_guard_does_not_recognise(plain, capsys, command, in_pkg):
    # the ticket's failing test is under pkg/; the root holds an unchanged, passing file the output's path also fits
    fails, passes = (U_FAILS, U_PASSES) if in_pkg == U else (FAILS, PASSES)
    base = EXTRA | {twin_of(command, in_pkg): passes}
    code, rec, err = run_red(plain, capsys, base, {in_pkg: fails}, command)
    assert "RED is not valid" not in err
    assert (code, rec["valid"], rec["reason"], rec.get("failed_tests")) == (0, True, None, "not checked")


@pytest.mark.parametrize("command, in_pkg", SHAPES.values(), ids=SHAPES.keys())
def test_red_never_records_an_unrelated_failure_as_checked_for_a_command_it_does_not_recognise(
    plain, capsys, command, in_pkg
):
    # the failing test is an old one under pkg/; the ticket changed the root file of the same name, which did not run
    fails = U_FAILS if in_pkg == U else FAILS
    base = EXTRA | {in_pkg: fails}
    code, rec, err = run_red(plain, capsys, base, {twin_of(command, in_pkg): fails}, command)
    assert "RED is not valid" not in err
    assert (code, rec["valid"], rec["reason"], rec.get("failed_tests")) == (0, True, None, "not checked")


def test_red_is_not_checked_when_cdpath_may_send_a_plain_cd_to_another_folder(plain, capsys, monkeypatch):
    monkeypatch.setenv("CDPATH", "sub")
    base, changed = {"pkg/tests/test_a.py": PASSES, "sub/README": "x\n"}, {"sub/pkg/tests/test_a.py": FAILS}
    code, rec, err = run_red(plain, capsys, base, changed, [f"cd pkg && {PT} tests/test_a.py"])
    assert "RED is not valid" not in err
    assert (code, rec["valid"], rec["reason"], rec.get("failed_tests")) == (0, True, None, "not checked")


# One case for each way a command falls outside the rule; every one runs the old failing test too
NOT_RECOGNISED = {
    # the text
    "a quote shlex cannot close": [f"{PT} tests # it's"],
    "a new line between two commands": [f"{PT} tests\nfalse"],
    "a new line inside a word": ["python", "-m", "pytest", "-q", "tests", "-p", "no:cache\nprovider"],
    "an empty word": [f"{PT} tests -k ''"],
    # the leading cd
    "cd with a .. part": [f"cd tests/.. && {PT} tests"],
    "cd to an absolute path": [f"cd {{root}} && {PT} tests"],
    "cd twice": [f"cd tests && cd .. && {PT} tests"],
    "something after the runner call": [f"{PT} tests && false"],
    # the runner call
    "a path to the interpreter": [f"{ABS_PT} tests"],
    "an option before -m": ["python -B -m pytest -q -p no:cacheprovider tests"],
    "a program name in look-alike letters": ["\u0440\u0443test -q -p no:cacheprovider tests"],
    "env": [f"env {PT} tests"],
    "timeout": [f"timeout 60 {PT} tests"],
    "sh -c": [f"sh -c '{PT} tests'"],
    "bash -c as separate words": ["bash", "-c", f"{PT} tests"],
    "make": ["make test"],
    "tox": ["tox"],
    "nox": ["nox"],
    "npm": ["npm test"],
    "a leading NAME=value": [f"PYTHONHASHSEED=0 {PT} tests"],
    # pytest arguments
    "--rootdir": [f"{PT} --rootdir=. tests"],
    "-o": [f"{PT} -o console_output_style=classic tests"],
    "--pyargs": [f"{PT} --pyargs tests"],
    "--import-mode": [f"{PT} --import-mode=importlib tests"],
    "combined short flags": ["python -m pytest -qs -p no:cacheprovider tests"],
    "an option glued to its value": [f"{PT} -ktest_t tests"],
    "--tb with its value as the next word": [f"{PT} --tb short tests"],
    "--maxfail with its value as the next word": [f"{PT} --maxfail 5 tests"],
    "-r with other letters": [f"{PT} -rA tests"],
    "a positional that starts with a wildcard": [f"{PT} *ests"],
    # a word with a shell character
    "a semicolon": [f"{PT} tests; false"],
    "a pipe": [f"{PT} tests || false"],
    "an ampersand in a quoted word": [f"{PT} tests -p 'no:a&b'"],
    "parentheses": [f"{PT} tests -k '(test_t)'"],
    "an input redirect": [f"{PT} tests </dev/null"],
    "an output redirect": [f"{PT} tests 2>&1"],
    "a dollar sign": [f'{PT} "$PWD/tests"'],
    "a backtick": [f"{PT} `echo tests`"],
    "a shell character in a word passed on its own": [
        "pytest",
        "-q",
        "-p",
        "no:cacheprovider",
        "tests",
        "-k",
        "(test_t)",
    ],
}


@pytest.mark.parametrize("command", NOT_RECOGNISED.values(), ids=NOT_RECOGNISED.keys())
def test_red_accepts_an_unrelated_failure_unchecked_for_each_way_a_command_is_not_plain(plain, capsys, command):
    code, rec, err = run_red(plain, capsys, {"tests/test_old.py": FAILS}, {"tests/test_new.py": FAILS}, command)
    assert "RED is not valid" not in err
    assert (code, rec["valid"], rec["reason"], rec.get("failed_tests")) == (0, True, None, "not checked")


UNITTEST_NOT_RECOGNISED = {
    "discover": [f"{UT} discover"],
    "Discover in capitals after cd": [f"cd . && {UT} Discover"],
    "-k": [f"{UT} -k test_t test_new test_old"],
    "--locals": [f"{UT} --locals test_new test_old"],
    "combined short flags": [f"{UT} -vf test_new test_old"],
    "python3.<n> -m unittest": [f"{PY3N} -m unittest test_new test_old"],
    "a path to the interpreter": [f"{ABS_UT} test_new test_old"],
}


@pytest.mark.parametrize("command", UNITTEST_NOT_RECOGNISED.values(), ids=UNITTEST_NOT_RECOGNISED.keys())
def test_red_accepts_an_unrelated_unittest_failure_unchecked_for_each_way_a_command_is_not_plain(
    plain, capsys, command
):
    code, rec, err = run_red(plain, capsys, {"test_old.py": U_FAILS}, {"test_new.py": U_FAILS}, command)
    assert "RED is not valid" not in err
    assert (code, rec["valid"], rec["reason"], rec.get("failed_tests")) == (0, True, None, "not checked")


# uv and poetry: only the bare `run` prefix is recognised -------------------------------------------
PREFIX_WITH_MORE = [
    "uv run --no-project pytest -q tests",
    "uv run --directory pkg pytest -q tests",
    "uv run --with pytest python -m pytest -q tests",
    "uv --directory pkg run pytest -q tests",
    "uv run uv run pytest -q tests",
    "uv run poetry run pytest -q tests",
    "uv pytest -q tests",
    "uvx pytest -q tests",
    "poetry run -C pkg pytest -q tests",
    "poetry -C pkg run pytest -q tests",
    "poetry pytest -q tests",
    "uv run",
]


@pytest.mark.parametrize("command", PREFIX_WITH_MORE)
def test_a_uv_or_poetry_prefix_with_an_option_or_a_second_prefix_is_not_recognised(command):
    from ticket_guard import runs

    assert (runs._run_folder([command]), runs._run_folder(command.split())) == (None, None)


@pytest.mark.parametrize("prefix", ["uv run", "poetry run"])
def test_a_bare_uv_or_poetry_run_prefix_is_recognised_in_the_folder_the_command_changed_into(prefix):
    from ticket_guard import runs

    assert runs._run_folder([f"{prefix} pytest -q tests"]) == ""
    assert runs._run_folder([f"cd pkg && {prefix} python -m pytest tests"]) == "pkg"
    assert runs._run_folder([*prefix.split(), "python", "-m", "unittest", "tests.test_u"]) == ""


# Only plain characters: the shell expands the rest after the guard has read the words ----------------
EXPANDED_BY_THE_SHELL = [
    "python -m unittest d{iscover,/tests}",
    "uv run python -m unittest d{iscover,/tests}",
    "python3 -m unittest d{iscover,/tests} -v",
    "python -m unittest disc* d/tests",
    "python -m unittest disc? d/tests",
    "python -m unittest [d]iscover d/tests",
    "pytest -q tests/test_{a,b}.py",
    "pytest -q test*",
    "pytest -q ~/tests",
    "pytest -q tests/test_a.py::test_t[1]",
    "pytest -q tests!",
    "pytest -q tests%",
    "pytest -q tests^",
    "pytest -q tests#x",
    "cd pkg && pytest -q te{sts,}",
    "pytest -q -k te*",
    "pytest -q --tb={short,long}",
]


@pytest.mark.parametrize("command", EXPANDED_BY_THE_SHELL)
def test_a_word_with_a_character_outside_the_plain_set_is_not_recognised(command):
    from ticket_guard import runs

    assert (runs._run_folder([command]), runs._run_folder(command.split())) == (None, None)


def test_plain_words_and_a_quoted_k_value_with_spaces_stay_recognised():
    from ticket_guard import runs

    assert (
        runs._run_folder(["cd pkg && pytest -q tests/test_a.py::test_t -k 'a or b' --tb=short -p no:cacheprovider"])
        == "pkg"
    )
    assert runs._run_folder(["python3", "-m", "unittest", "pkg.tests.test_u", "tests/test_u.py"]) == ""


def test_red_is_not_refused_when_the_shell_expands_a_word_into_unittest_discover(plain, capsys):
    # A glob, which every POSIX sh expands; brace expansion is bash's own, and dash leaves it alone.
    base = {"test_u.py": U_PASSES, "discover": ""}
    code, rec, err = run_red(plain, capsys, base, {"d/tests/test_u.py": U_FAILS}, ["python -m unittest disc* d/tests"])
    assert "RED is not valid" not in err
    assert (code, rec["valid"], rec.get("failed_tests")) == (0, True, "not checked")
