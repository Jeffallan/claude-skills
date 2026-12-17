"""The JUnit XML reader, the suite at head, and tests removed or skipped since the merge base."""

from __future__ import annotations

import json
from pathlib import Path
import sys

import pytest

FIXTURES = Path(__file__).parent / "fixtures" / "rubric"
PYTEST_XML = FIXTURES / "pytest-8.3.4" / "junit.xml"  # captured from real pytest 8.3.4, see test_sample.py.txt

JEST_JUNIT = """<?xml version="1.0" encoding="UTF-8"?>
<testsuites name="jest tests" tests="3" failures="1" errors="0" time="0.52">
  <testsuite name="add" errors="0" failures="1" skipped="1" timestamp="2026-12-08T00:00:00" time="0.41" tests="3">
    <testcase classname="add adds two numbers" name="add adds two numbers" time="0.001"></testcase>
    <testcase classname="add rejects strings" name="add rejects strings" time="0.002">
      <failure>Error: expect(received).toThrow()</failure>
    </testcase>
    <testcase classname="add waits for the api" name="add waits for the api" time="0">
      <skipped/>
    </testcase>
  </testsuite>
</testsuites>
"""

GOTESTSUM = """<?xml version="1.0" encoding="UTF-8"?>
<testsuites tests="3" failures="1" errors="0" time="0.010">
\t<testsuite tests="3" failures="1" time="0.010" name="example.com/calc" timestamp="2026-12-08T00:00:00Z">
\t\t<properties><property name="go.version" value="go1.22.0"></property></properties>
\t\t<testcase classname="example.com/calc" name="TestAdd" time="0.000"></testcase>
\t\t<testcase classname="example.com/calc" name="TestSub" time="0.000">
\t\t\t<failure message="Failed" type="">calc_test.go:12: got 1, want 0</failure>
\t\t</testcase>
\t\t<testcase classname="example.com/calc" name="TestNetwork" time="0.000">
\t\t\t<skipped message="calc_test.go:20: no network"></skipped>
\t\t</testcase>
\t</testsuite>
</testsuites>
"""

SUREFIRE = {
    "TEST-com.example.CalcTest.xml": """<?xml version="1.0" encoding="UTF-8"?>
<testsuite name="com.example.CalcTest" time="0.02" tests="2" errors="1" skipped="0" failures="0">
  <testcase name="adds" classname="com.example.CalcTest" time="0.01"/>
  <testcase name="divides" classname="com.example.CalcTest" time="0.01">
    <error message="/ by zero" type="java.lang.ArithmeticException">java.lang.ArithmeticException: / by zero</error>
  </testcase>
</testsuite>
""",
    "TEST-com.example.IoTest.xml": """<?xml version="1.0" encoding="UTF-8"?>
<testsuite name="com.example.IoTest" time="0.01" tests="1" errors="0" skipped="1" failures="0">
  <testcase name="reads" classname="com.example.IoTest" time="0"><skipped message="disabled on CI"/></testcase>
</testsuite>
""",
}

VITEST = """<?xml version="1.0" encoding="UTF-8" ?>
<testsuites name="vitest tests" tests="2" failures="0" errors="0" time="0.31">
    <testsuite name="src/calc.test.ts" timestamp="2026-12-08T00:00:00" hostname="host" tests="2" failures="0" errors="0" skipped="1" time="0.01">
        <testcase classname="src/calc.test.ts" name="calc &gt; adds" time="0.001">
        </testcase>
        <testcase classname="src/calc.test.ts" name="calc &gt; todo later" time="0">
            <skipped/>
        </testcase>
    </testsuite>
</testsuites>
"""


def _outcomes(cases):
    return {cid: c.outcome for cid, c in cases.items()}


# reading -----------------------------------------------------------------------------------


def test_reads_every_pytest_outcome_with_its_message():
    from rubric import junit

    cases = junit.read(PYTEST_XML)
    assert _outcomes(cases) == {
        "tests.test_sample.test_pass": "passed",
        "tests.test_sample.test_fail": "failed",
        "tests.test_sample.test_error": "error",
        "tests.test_sample.test_skip": "skipped",
        "tests.test_sample.test_xfail": "xfail",
        "tests.test_sample.test_param[1]": "passed",
        "tests.test_sample.test_param[2]": "passed",
        "tests.test_sample.TestGroup.test_method": "passed",
    }
    assert cases["tests.test_sample.test_skip"].message == "needs a database"
    assert cases["tests.test_sample.test_xfail"].message == "known bug 12"


def test_reads_jest_junit(tmp_path):
    from rubric import junit

    (tmp_path / "junit.xml").write_text(JEST_JUNIT)
    assert _outcomes(junit.read(tmp_path / "junit.xml")) == {
        "add adds two numbers.add adds two numbers": "passed",
        "add rejects strings.add rejects strings": "failed",
        "add waits for the api.add waits for the api": "skipped",
    }


def test_reads_gotestsum_with_its_skip_message(tmp_path):
    from rubric import junit

    (tmp_path / "go.xml").write_text(GOTESTSUM)
    cases = junit.read(tmp_path / "go.xml")
    assert _outcomes(cases) == {
        "example.com/calc.TestAdd": "passed",
        "example.com/calc.TestSub": "failed",
        "example.com/calc.TestNetwork": "skipped",
    }
    assert cases["example.com/calc.TestNetwork"].message == "calc_test.go:20: no network"


def test_reads_a_surefire_folder_and_a_glob(tmp_path):
    from rubric import junit

    folder = tmp_path / "target" / "surefire-reports"
    folder.mkdir(parents=True)
    for name, text in SUREFIRE.items():
        (folder / name).write_text(text)
    expected = {
        "com.example.CalcTest.adds": "passed",
        "com.example.CalcTest.divides": "error",
        "com.example.IoTest.reads": "skipped",
    }
    assert _outcomes(junit.read(folder)) == expected
    assert _outcomes(junit.read("target/surefire-reports/TEST-*.xml", root=tmp_path)) == expected


def test_reads_vitest(tmp_path):
    from rubric import junit

    (tmp_path / "v.xml").write_text(VITEST)
    assert _outcomes(junit.read(tmp_path / "v.xml")) == {
        "src/calc.test.ts.calc > adds": "passed",
        "src/calc.test.ts.calc > todo later": "skipped",
    }


def test_unreadable_xml_raises_naming_the_file(tmp_path):
    from rubric import junit

    (tmp_path / "bad.xml").write_text("<testsuite><testcase")
    with pytest.raises(junit.JUnitError, match=r"bad\.xml"):
        junit.read(tmp_path / "bad.xml")


def test_no_report_found_raises(tmp_path):
    from rubric import junit

    with pytest.raises(junit.JUnitError, match="no JUnit report"):
        junit.read("reports/*.xml", root=tmp_path)


# names -------------------------------------------------------------------------------------


def test_names_match_after_normalising_pytest_paths_bare_names_and_parameters():
    from rubric import junit

    ids = list(junit.read(PYTEST_XML))
    assert junit.match("tests/test_sample.py::test_pass", ids) == ["tests.test_sample.test_pass"]
    assert junit.match("tests/test_sample.py::TestGroup::test_method", ids) == [
        "tests.test_sample.TestGroup.test_method"
    ]
    assert junit.match("test_fail", ids) == ["tests.test_sample.test_fail"]
    assert junit.match("test_param", ids) == ["tests.test_sample.test_param[1]", "tests.test_sample.test_param[2]"]
    assert junit.match("test_param[2]", ids) == ["tests.test_sample.test_param[2]"]
    assert junit.match("test_nothing", ids) == []


def test_a_bare_name_in_two_places_is_ambiguous():
    from rubric import junit

    with pytest.raises(junit.JUnitError, match="ambiguous"):
        junit.match("test_x", ["a.test_x", "b.test_x"])


# removed or skipped ------------------------------------------------------------------------


def _cases(**outcomes):
    from rubric.junit import Case

    return {
        cid: Case(cid, outcome, f"why {cid}" if outcome in ("skipped", "xfail") else "")
        for cid, outcome in outcomes.items()
    }


def test_identical_reports_pass():
    from rubric import junit

    both = _cases(a="passed", b="skipped")
    assert junit.removed_or_skipped(both, both) == []


def test_a_test_missing_at_head_and_a_rename_are_removed():
    from rubric import junit

    base, head = _cases(a="passed", b="passed", c="passed"), _cases(a="passed", c2="passed")
    assert junit.removed_or_skipped(base, head) == ["b: removed", "c: removed"]


def test_a_new_skip_or_xfail_fails_unless_allowed():
    from rubric import junit

    base, head = _cases(a="passed", b="passed"), _cases(a="skipped", b="xfail", n="skipped")
    assert junit.removed_or_skipped(base, head) == [
        "a: skipped at head (why a)",
        "b: xfail at head (why b)",
        "n: skipped at head (why n)",
    ]
    assert junit.removed_or_skipped(base, head, allow=["a", "n"]) == ["b: xfail at head (why b)"]
    assert junit.removed_or_skipped(_cases(a="passed"), _cases(), allow=["a"]) == []


# the checks on a repository --------------------------------------------------------------


def _configure(git_repo, test, junit_glob="junit.xml"):
    git_repo.write(".claude/workflow-config.json", json.dumps({"rubric": {"test": test, "junit": junit_glob}}))
    git_repo.commit("config")


PYTEST_CMD = f"{sys.executable} -m pytest -q -p no:cacheprovider --junitxml=junit.xml"


def _state(git_repo):
    return git_repo.head(), git_repo.git("status", "--porcelain"), git_repo.git("worktree", "list")


def test_a_broken_add_fails_the_head_check_and_names_the_test(git_repo):
    from rubric import junit

    _configure(git_repo, PYTEST_CMD)
    git_repo.write("src/app.py", "def add(a, b):\n    return 0\n")
    git_repo.commit("break add")
    before = _state(git_repo)
    record = junit.suite_check(git_repo.root)
    assert (record.status, record.gating) == ("failed", True)
    assert record.items == ["tests.test_app.test_add: failed"]
    assert _state(git_repo) == before


def test_a_passing_suite_passes(git_repo):
    from rubric import junit

    _configure(git_repo, PYTEST_CMD)
    assert junit.suite_check(git_repo.root).status == "passed"


def test_a_deleted_test_is_named_against_the_merge_base(git_repo):
    from rubric import junit

    _configure(git_repo, PYTEST_CMD)
    base = git_repo.head()
    git_repo.write("tests/test_app.py", "def test_other():\n    assert True\n")
    git_repo.commit("drop test_add")
    before = _state(git_repo)
    record = junit.removed_check(git_repo.root, base)
    assert (record.status, record.gating) == ("failed", True)
    assert record.items == ["tests.test_app.test_add: removed"]
    assert junit.removed_check(git_repo.root, base, allow=["tests/test_app.py::test_add"]).status == "passed"
    assert _state(git_repo) == before


def test_a_command_with_no_report_gates_on_exit_and_leaves_removed_not_measured(git_repo):
    from rubric import junit

    _configure(git_repo, f"{sys.executable} -c 'raise SystemExit(1)'")
    suite = junit.suite_check(git_repo.root)
    assert (suite.status, suite.exit_code) == ("failed", 1)
    removed = junit.removed_check(git_repo.root, git_repo.head())
    assert removed.status == "not measured" and "no JUnit report" in removed.reason


def test_unreadable_xml_leaves_removed_not_measured_naming_the_file(git_repo):
    from rubric import junit

    _configure(git_repo, f"{sys.executable} -c \"open('junit.xml', 'w').write('<testsuite')\"")
    removed = junit.removed_check(git_repo.root, git_repo.head())
    assert removed.status == "not measured" and "junit.xml" in removed.reason


@pytest.mark.parametrize(
    ("marker", "text", "hint"),
    [
        ("go.mod", "module example.com/calc\n", "gotestsum --junitfile"),
        ("package.json", '{"devDependencies": {"jest": "^30.0.0"}}', "jest-junit"),
        ("package.json", '{"devDependencies": {"vitest": "^3.0.0"}}', "--reporter=junit"),
        ("Cargo.toml", "[package]\nname = 'x'\n", "[profile.ci.junit]"),
        ("app.csproj", "<Project/>", "JUnitXml.TestLogger"),
        ("pyproject.toml", "[project]\nname = 'x'\n", "--junitxml"),
    ],
)
def test_without_rubric_test_the_checks_are_not_measured_with_the_runners_add_on(git_repo, marker, text, hint):
    from rubric import junit

    git_repo.write(marker, text)
    git_repo.commit("runner")
    for record in (junit.suite_check(git_repo.root), junit.removed_check(git_repo.root, git_repo.head())):
        assert record.status == "not measured"
        assert hint in record.reason and "rubric.test" in record.reason


def test_both_checks_run_in_rubric_check(git_repo, capsys):
    from rubric.__main__ import main

    _configure(git_repo, PYTEST_CMD)
    assert main(["check", "--json", "--base", git_repo.head(), "--spec", "demo", "--allow", "x"]) in (0, 1, 3)
    records = {r["check"]: r for r in json.loads(capsys.readouterr().out)["records"]}
    assert records["suite"]["status"] == "passed"
    assert records["tests-removed"]["status"] == "passed"


# output that is not UTF-8 (review F26) ------------------------------------------------------------------


def test_a_suite_printing_a_byte_that_is_not_utf8_passes_and_runs_once(git_repo, tmp_path):
    from rubric import junit, result

    runs = tmp_path / "runs.log"
    byte = f"{sys.executable} -c 'import sys; sys.stdout.buffer.write(bytes([255]))'"
    _configure(git_repo, f"git rev-parse HEAD >> {runs} && {byte} && {PYTEST_CMD}")
    head = git_repo.head()
    records = result.run_all(result.Context(git_repo.root, head), [junit.suite, junit.removed])
    assert records[0].status == "passed", records[0].reason
    assert runs.read_text().splitlines().count(head) == 1
