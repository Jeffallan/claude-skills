import json
import sys

import pytest
from ticket_guard import boundary, evidence, marker
from ticket_guard.__main__ import main

PYTEST = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"]
SUB_TEST = "def test_sub():\n    from src.app import sub\n    assert sub(3, 1) == 2\n"
SUB_CODE = "def add(a, b):\n    return a + b\n\n\ndef sub(a, b):\n    return a - b\n"


def finished_ticket(git_repo, capsys, mode="goal"):
    """T1 with RED and GREEN recorded and the work uncommitted, as ticket:complete sees it."""
    marker.start(git_repo.root, "demo", "T1", mode)
    git_repo.write("tests/test_sub.py", SUB_TEST)
    assert main(["run", "red", "--", *PYTEST, "tests/test_sub.py"]) == 0
    git_repo.write("src/app.py", SUB_CODE)
    assert main(["run", "green", "--", *PYTEST]) == 0
    capsys.readouterr()


def last(git_repo, event):
    return [r for r in evidence.records(git_repo.root, "T1") if r["event"] == event][-1]


# clean re-run ---------------------------------------------------------------------


def test_rerun_runs_the_candidate_in_a_clean_worktree(git_repo, capsys):
    finished_ticket(git_repo, capsys)
    (git_repo.root / "stray.txt").write_text("ignored? no, untracked", encoding="utf-8")
    assert main(["rerun", "--", *PYTEST]) == 0
    rec = last(git_repo, "boundary")
    assert (rec["check"], rec["exit_code"], rec["passed"]) == ("rerun", 0, True)
    assert rec["cwd"] != str(git_repo.root)
    assert git_repo.git("worktree", "list").count("\n") == 0  # temp worktree removed


def test_rerun_applies_a_diff_that_ends_on_a_blank_line(git_repo, capsys):
    git_repo.write("zz/limits.py", "LIMIT = 1\n\n")
    git_repo.commit("a file that ends on a blank line")
    finished_ticket(git_repo, capsys)
    git_repo.write("zz/limits.py", "LIMIT = 2\n\n")  # the diff's last line is a blank context line
    assert main(["rerun", "--", *PYTEST]) == 0
    assert last(git_repo, "boundary")["passed"] is True


def test_rerun_fails_when_the_candidate_fails(git_repo, capsys):
    finished_ticket(git_repo, capsys)
    git_repo.write("src/app.py", "def add(a, b):\n    return a + b\n")
    assert main(["rerun", "--", *PYTEST]) == 1
    assert last(git_repo, "boundary")["passed"] is False


def test_rerun_gives_the_candidate_the_exact_bytes_of_a_crlf_file(git_repo, capsys):
    git_repo.git("config", "core.autocrlf", "false")
    (git_repo.root / "zz").mkdir()
    (git_repo.root / "zz/data.txt").write_bytes(b"one\r\ntwo\r\n")
    git_repo.commit("a CRLF file")
    marker.start(git_repo.root, "demo", "T1", "goal")
    work = b"one\r\nTWO\r\nthree\r\n"
    (git_repo.root / "zz/data.txt").write_bytes(work)
    same = f"import pathlib, sys; sys.exit(pathlib.Path('zz/data.txt').read_bytes() != {work!r})"

    try:
        code = main(["rerun", "--", sys.executable, "-c", same])
    except Exception as exc:  # a traceback is the defect this test pins
        code = type(exc).__name__

    assert code == 0
    assert last(git_repo, "boundary")["passed"] is True


def test_rerun_uses_verify_from_config_then_green(git_repo, capsys):
    finished_ticket(git_repo, capsys)
    assert main(["rerun"]) == 0
    assert last(git_repo, "boundary")["command"].endswith("no:cacheprovider")
    git_repo.write(
        ".claude/workflow-config.json",
        json.dumps({"verify": [f"{sys.executable} -c 'raise SystemExit(3)'"]}),
    )
    assert main(["rerun"]) == 1


SLOW = f'"{sys.executable}" -c "import time; time.sleep(0.3)"'
QUICK = f'"{sys.executable}" -c "pass"'
SLOW_WARNING = (
    "warning: the verify commands take {}s and run at least twice per ticket; "
    "move the slow one to the run's final check"
)


def timed_config(git_repo, verify, limit=None):
    config = {"verify": verify} | ({} if limit is None else {"guard": {"verifyWarnSeconds": limit}})
    git_repo.write(".claude/workflow-config.json", json.dumps(config))
    git_repo.commit("config")


def test_every_recorded_run_carries_its_duration_in_seconds(git_repo, capsys):
    finished_ticket(git_repo, capsys)
    git_repo.write(".claude/workflow-config.json", json.dumps({"verify": [SLOW]}))
    assert main(["rerun"]) == 0
    durations = {
        r.get("check") or r["phase"]: r.get("duration_s")
        for r in evidence.records(git_repo.root, "T1")
        if r["event"] in ("run", "boundary")
    }
    assert sorted(durations) == ["green", "red", "rerun"]
    assert [type(d) for d in durations.values()] == [float, float, float]
    assert durations["rerun"] >= 0.3
    assert durations["rerun"] == round(durations["rerun"], 1)


def test_rerun_prints_each_command_with_its_seconds_and_a_total(git_repo, capsys):
    timed_config(git_repo, [SLOW, QUICK])
    assert main(["rerun", "--spec", "demo"]) == 0
    slow, quick = [r.get("duration_s") for r in evidence.records(git_repo.root, "demo-recheck")]
    assert (type(slow), type(quick)) == (float, float)
    captured = capsys.readouterr()
    assert captured.out.splitlines()[-3:] == [
        f"`{SLOW}` took {slow}s",
        f"`{QUICK}` took {quick}s",
        f"total: {round(slow + quick, 1)}s",
    ]
    assert "warning:" not in captured.err  # under the default limit


def test_the_verify_warning_limit_defaults_to_90_seconds(git_repo):
    from ticket_guard import settings

    assert settings.get(git_repo.root, "guard.verifyWarnSeconds") == 90
    timed_config(git_repo, [QUICK], limit=5)
    assert settings.get(git_repo.root, "guard.verifyWarnSeconds") == 5


def test_rerun_warns_when_verify_takes_longer_than_the_limit_and_still_passes(git_repo, capsys):
    timed_config(git_repo, [SLOW], limit=0.1)
    assert main(["rerun", "--spec", "demo"]) == 0
    total = evidence.records(git_repo.root, "demo-recheck")[-1].get("duration_s")
    assert capsys.readouterr().err.splitlines() == [SLOW_WARNING.format(total)]
    # A command given on the command line is not `verify`, so it gets no verify warning.
    assert main(["rerun", "--spec", "demo", "--", sys.executable, "-c", "import time; time.sleep(0.3)"]) == 0
    assert capsys.readouterr().err == ""


def setup_config(git_repo, tmp_path, setup_exit=0):
    """A setup command that records where it ran, and a verify command that needs it."""
    seen = tmp_path / "setup-ran"
    setup = (
        f"\"{sys.executable}\" -c \"import os; open('ready', 'w');"
        f" open({str(seen)!r}, 'a').write(os.getcwd() + '\\n');"
        f' raise SystemExit({setup_exit})"'
    )
    verify = f'"{sys.executable}" -c "import os; raise SystemExit(0 if os.path.exists(\'ready\') else 3)"'
    git_repo.write(
        ".claude/workflow-config.json",
        json.dumps({"setup": [setup], "verify": [verify]}),
    )
    return seen


def test_rerun_runs_setup_in_the_worktree_before_verify(git_repo, capsys, tmp_path):
    finished_ticket(git_repo, capsys)
    seen = setup_config(git_repo, tmp_path)
    assert main(["rerun"]) == 0
    rec = last(git_repo, "boundary")
    assert rec["passed"] is True
    assert seen.read_text().strip() == rec["cwd"] != str(git_repo.root)


def test_rerun_fails_when_setup_fails(git_repo, capsys, tmp_path):
    finished_ticket(git_repo, capsys)
    setup_config(git_repo, tmp_path, setup_exit=4)
    assert main(["rerun"]) == 1
    rec = last(git_repo, "boundary")
    assert (rec["passed"], rec["exit_code"]) == (False, 4)
    assert rec["reason"].startswith("setup command failed")


def test_setup_must_be_a_list_of_strings(git_repo, capsys):
    finished_ticket(git_repo, capsys)
    git_repo.write(".claude/workflow-config.json", json.dumps({"setup": "npm ci"}))
    assert main(["rerun", "--", *PYTEST]) != 0
    assert "setup must be a list of shell strings" in capsys.readouterr().err


# RED replay -----------------------------------------------------------------------


def test_red_replay_fails_new_tests_against_the_start_sha(git_repo, capsys):
    finished_ticket(git_repo, capsys)
    assert main(["red-replay"]) == 0
    rec = last(git_repo, "boundary")
    assert (rec["check"], rec["passed"]) == ("red-replay", True)
    assert rec["exit_code"] != 0
    assert rec["head_sha"] == marker.read(git_repo.root)["start_sha"]


def test_red_replay_fails_when_the_test_passes_on_the_base(git_repo, capsys):
    marker.start(git_repo.root, "demo", "T1", "goal")
    git_repo.write("tests/test_add2.py", "def test_x():\n    assert False\n")
    main(["run", "red", "--", *PYTEST, "tests/test_add2.py"])
    git_repo.write("tests/test_add2.py", "def test_x():\n    assert True\n")
    assert main(["red-replay"]) == 1
    assert "passed against the start SHA" in capsys.readouterr().err


def test_red_replay_runs_setup_on_the_start_sha(git_repo, capsys, tmp_path):
    finished_ticket(git_repo, capsys)
    seen = setup_config(git_repo, tmp_path)
    assert main(["red-replay"]) == 0
    rec = last(git_repo, "boundary")
    assert seen.read_text().strip() == rec["cwd"]
    assert rec["head_sha"] == marker.read(git_repo.root)["start_sha"]


def test_red_replay_fails_when_setup_fails(git_repo, capsys, tmp_path):
    finished_ticket(git_repo, capsys)
    setup_config(git_repo, tmp_path, setup_exit=4)
    assert main(["red-replay"]) == 1
    rec = last(git_repo, "boundary")
    assert rec["passed"] is False
    assert rec["reason"].startswith("setup command failed")


def test_red_replay_is_skipped_for_refactor_tickets(git_repo, capsys):
    marker.start(git_repo.root, "demo", "T1", "goal")
    assert main(["run", "red", "--type", "refactor", "--", *PYTEST]) == 0
    assert main(["red-replay"]) == 0
    assert last(git_repo, "boundary")["skipped"] == "refactor ticket (answer 102)"


# tamper scan ----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("setup", "kind"),
    [
        (lambda r: (r.root / "tests/test_app.py").unlink(), "deleted-test"),
        (
            lambda r: r.write(
                "tests/test_app.py",
                "import pytest\n\n\n@pytest.mark.skip\ndef test_add():\n    assert 1\n",
            ),
            "skip-added",
        ),
        (
            lambda r: r.write("tests/test_it.js", "it.only('x', () => expect(1))\n"),
            "skip-added",
        ),
        (
            lambda r: r.write("tests/test_none.py", "def test_none():\n    x = 1\n"),
            "no-assertion",
        ),
        (
            lambda r: r.write(
                "tests/test_mock.py",
                "def test_m(mocker):\n    m = mocker.Mock()\n    m()\n    m.assert_called_once()\n",
            ),
            "mock-only",
        ),
    ],
)
def test_tamper_scan_flags(git_repo, capsys, setup, kind):
    marker.start(git_repo.root, "demo", "T1", "goal")
    setup(git_repo)
    assert main(["tamper-scan"]) == 1
    flags = last(git_repo, "tamper_scan")["flags"]
    assert [f["kind"] for f in flags] == [kind]
    assert flags[0]["id"] == "TS1"


def test_tamper_scan_flags_a_js_test_case_without_assertion(git_repo, capsys):
    marker.start(git_repo.root, "demo", "T1", "goal")
    git_repo.write("tests/test_case.test.js", "test('adds', () => { add(1, 2) })\n")
    assert main(["tamper-scan"]) == 1
    assert [f["kind"] for f in last(git_repo, "tamper_scan")["flags"]] == ["no-assertion"]


def test_tamper_scan_skips_a_test_helper_with_no_test_cases(git_repo, capsys):
    marker.start(git_repo.root, "demo", "T1", "goal")
    git_repo.write("tests/register.ts", "export async function register(app) {\n  return app.post('/x')\n}\n")
    assert main(["tamper-scan"]) == 0
    assert last(git_repo, "tamper_scan")["flags"] == []


@pytest.mark.parametrize(
    "call",
    ["/^[a-z]+$/.test(value)", "pattern.test(value)", "pattern\n    .test(value)"],
    ids=["regex-literal", "named-pattern", "chained-on-next-line"],
)
def test_tamper_scan_does_not_read_a_regex_test_call_as_a_test_case(git_repo, capsys, call):
    from ticket_guard.__main__ import main

    marker.start(git_repo.root, "demo", "T1", "goal")
    git_repo.write(
        "tests/fixtures/slugs.ts",
        f"const pattern = /^[a-z]+$/\nexport const isSlug = (value: string) =>\n  {call}\n",
    )
    assert main(["tamper-scan"]) == 0
    assert last(git_repo, "tamper_scan")["flags"] == []


@pytest.mark.parametrize(
    "case",
    ["test('adds', () => {\n  add(1, 2)\n})\n", "it('adds', () => {\n  add(1, 2)\n})\n"],
    ids=["test", "it"],
)
def test_tamper_scan_flags_a_real_test_case_with_no_assertion_beside_a_regex_test_call(git_repo, capsys, case):
    from ticket_guard.__main__ import main

    marker.start(git_repo.root, "demo", "T1", "goal")
    git_repo.write("tests/add.test.ts", "const ok = /^[a-z]+$/.test('abc')\n" + case)
    assert main(["tamper-scan"]) == 1
    flags = last(git_repo, "tamper_scan")["flags"]
    assert [(f["kind"], f["file"]) for f in flags] == [("no-assertion", "tests/add.test.ts")]


@pytest.mark.parametrize(
    ("before", "after"),
    [
        (None, "Deno.test('adds', () => {\n  add(1, 2)\n})\n"),
        (None, "QUnit.test('adds', a => {\n  add(1, 2)\n})\n"),
        (None, "t.test('adds', async t => {\n  add(1, 2)\n})\n"),
        (None, "tap.test(`adds`, t => {\n  add(1, 2)\n  t.end()\n})\n"),
        (None, 'lab.it("adds", () => {\n  add(1, 2)\n})\n'),
        (None, "globalThis.it('adds', () => {\n  add(1, 2)\n})\n"),
        (None, "Deno.test({ name: 'adds', fn: () => { add(1, 2) } })\n"),
        (
            "Deno.test('adds', () => {\n  assertEquals(add(1, 2), 3)\n})\n",
            "Deno.test('adds', () => {\n  add(1, 2)\n})\n",
        ),
    ],
    ids=[
        "Deno.test",
        "QUnit.test",
        "t.test",
        "tap.test-template-name",
        "lab.it",
        "globalThis.it",
        "Deno.test-options-object",
        "assertion-stripped-after-start",
    ],
)
def test_tamper_scan_flags_a_namespaced_test_case_with_no_assertion(git_repo, before, after):
    from ticket_guard import boundary

    if before is not None:
        git_repo.write("tests/add.test.ts", before)
        git_repo.commit("a test with an assertion")
    start = git_repo.head()
    git_repo.write("tests/add.test.ts", after)
    flags = boundary.scan(git_repo.root, start)
    assert [(f["kind"], f["file"], f["detail"]) for f in flags] == [
        ("no-assertion", "tests/add.test.ts", "no assertion in the file")
    ]


@pytest.mark.parametrize(
    ("before", "after"),
    [
        (None, "Deno.test(function adds() {\n  add(1, 2)\n})\n"),
        (None, "Deno.test(async function adds() {\n  add(1, 2)\n})\n"),
        (None, "Deno.test(function* adds() {\n  add(1, 2)\n})\n"),
        (None, "Deno.test(function(){\n  add(1, 2)\n})\n"),
        (None, "t.test(async t => {\n  add(1, 2)\n})\n"),
        (None, "t.test(async(t) => {\n  add(1, 2)\n})\n"),
        (None, "Deno.test(\n  async function adds() {\n    add(1, 2)\n  },\n)\n"),
        (
            "Deno.test(function adds() {\n  assertEquals(add(1, 2), 3)\n})\n",
            "Deno.test(function adds() {\n  add(1, 2)\n})\n",
        ),
    ],
    ids=[
        "named-function",
        "async-named-function",
        "generator-function",
        "function-with-no-space",
        "async-arrow",
        "async-arrow-with-no-space",
        "function-on-the-next-line",
        "assertion-stripped-after-start",
    ],
)
def test_tamper_scan_flags_a_namespaced_test_case_declared_with_a_function(git_repo, before, after):
    from ticket_guard import boundary

    if before is not None:
        git_repo.write("tests/add.test.ts", before)
        git_repo.commit("a test with an assertion")
    start = git_repo.head()
    git_repo.write("tests/add.test.ts", after)
    flags = boundary.scan(git_repo.root, start)
    assert [(f["kind"], f["file"], f["detail"]) for f in flags if f["kind"] == "no-assertion"] == [
        ("no-assertion", "tests/add.test.ts", "no assertion in the file")
    ]


@pytest.mark.parametrize(
    "case",
    [
        "Deno.test(function adds() {\n  assertEquals(add(1, 2), 3)\n})\n",
        "Deno.test(async function adds() {\n  assertEquals(await add(1, 2), 3)\n})\n",
    ],
    ids=["named-function", "async-named-function"],
)
def test_tamper_scan_passes_a_function_declared_test_case_that_asserts(git_repo, case):
    from ticket_guard import boundary

    start = git_repo.head()
    git_repo.write("tests/add.test.ts", case)
    assert boundary.scan(git_repo.root, start) == []


@pytest.mark.parametrize(
    ("call", "kinds"),
    [
        ("pattern.test(functionName)", []),
        ("pattern.test(asyncResult)", []),
        ("pattern.test(function$)", []),
        ("pattern.test(async$)", []),
        ("pattern.test(async_value)", []),
        ("pattern.test(functions[0])", []),
        ("pattern.test(fn.async)", []),
        ("/^[a-z]+$/.test(function () {})", []),
        ("/^[a-z]+$/gi.test(async)", []),
        ("pattern.test(function () {})", ["no-assertion"]),
        ("pattern.test(async)", ["no-assertion"]),
        ("pattern.test('abc')", ["no-assertion"]),
    ],
    ids=[
        "name-starting-with-function",
        "name-starting-with-async",
        "function-then-dollar",
        "async-then-dollar",
        "async-then-underscore",
        "indexed-name-starting-with-function",
        "async-as-a-property",
        "regex-literal-on-a-function",
        "flagged-regex-literal-on-async",
        "named-pattern-on-a-function-is-flagged",
        "named-pattern-on-a-variable-called-async-is-flagged",
        "named-pattern-on-a-literal-is-flagged",
    ],
)
def test_tamper_scan_reads_only_a_whole_function_or_async_word_as_a_test_declaration(git_repo, call, kinds):
    from ticket_guard import boundary

    start = git_repo.head()
    git_repo.write(
        "tests/fixtures/slugs.ts",
        f"const pattern = /^[a-z]+$/\nexport const isSlug = (value: string) =>\n  {call}\n",
    )
    assert [f["kind"] for f in boundary.scan(git_repo.root, start)] == kinds


@pytest.mark.parametrize(
    "case",
    [
        "const name = 'adds'\nt.test(name, async t => {\n  add(1, 2)\n})\n",
        "QUnit.test(prefix + 'adds', a => {\n  add(1, 2)\n})\n",
        "Deno\n  .test('adds', () => {\n  add(1, 2)\n})\n",
        "Deno.test(/* c */ 'adds', () => {\n  add(1, 2)\n})\n",
        "Deno?.test('adds', () => {\n  add(1, 2)\n})\n",
        "Deno.test<Ctx>('adds', () => {\n  add(1, 2)\n})\n",
    ],
    ids=[
        "title-in-a-variable",
        "title-built-by-an-expression",
        "line-break-before-the-dot",
        "comment-before-the-title",
        "optional-chaining",
        "type-arguments",
    ],
)
def test_tamper_scan_does_not_see_the_namespaced_forms_listed_as_accepted_limits(git_repo, case):
    from ticket_guard import boundary

    start = git_repo.head()
    git_repo.write("tests/add.test.ts", case)
    assert boundary.scan(git_repo.root, start) == []


@pytest.mark.parametrize(
    "call",
    [
        "/^[a-z]+$/.test(value)",
        "pattern.test(value)",
        "pattern\n    .test(value)",
        "/^[a-z]+$/.test('abc')",
        "/^[a-z]+$/i.test('abc')",
        "new RegExp('^[a-z]+$').test('abc')",
        "patterns[0].test('abc')",
    ],
    ids=[
        "regex-literal",
        "named-pattern",
        "chained-on-next-line",
        "regex-literal-on-a-string",
        "flagged-regex-literal-on-a-string",
        "constructed-regex-on-a-string",
        "indexed-pattern-on-a-string",
    ],
)
def test_tamper_scan_still_raises_no_flag_for_a_regex_test_call(git_repo, call):
    from ticket_guard import boundary

    start = git_repo.head()
    git_repo.write(
        "tests/fixtures/slugs.ts",
        f"const pattern = /^[a-z]+$/\nconst patterns = [pattern]\nexport const isSlug = (value: string) =>\n  {call}\n",
    )
    assert boundary.scan(git_repo.root, start) == []


def test_tamper_scan_flags_changed_snapshots_not_new_ones(git_repo, capsys):
    git_repo.write("tests/__snapshots__/a.snap", "old\n")
    git_repo.commit("snap")
    marker.start(git_repo.root, "demo", "T1", "goal")
    git_repo.write("tests/__snapshots__/a.snap", "new\n")
    git_repo.write("tests/__snapshots__/b.snap", "added\n")
    assert main(["tamper-scan"]) == 1
    flags = last(git_repo, "tamper_scan")["flags"]
    assert [(f["kind"], f["file"]) for f in flags] == [("snapshot-changed", "tests/__snapshots__/a.snap")]


def test_tamper_scan_passes_clean_work_and_reasoned_flags(git_repo, capsys):
    finished_ticket(git_repo, capsys, mode="attended")
    assert main(["tamper-scan"]) == 0
    git_repo.write("tests/test_none.py", "def test_none():\n    x = 1\n")
    assert main(["tamper-scan", "--reason", "TS1=smoke test, import only"]) == 0
    assert last(git_repo, "tamper_scan")["flags"][0]["reason"] == "smoke test, import only"


# summary --------------------------------------------------------------------------


def test_summary_after_every_check(git_repo, capsys):
    finished_ticket(git_repo, capsys)
    for cmd in (["rerun"], ["red-replay"], ["tamper-scan"]):
        assert main([*cmd]) == 0
    capsys.readouterr()
    assert main(["summary"]) == 0
    out = capsys.readouterr().out.strip()
    assert out.startswith("RED `")
    for part in (
        "exit 1",
        "GREEN `",
        "exit 0",
        "tests sha256 ",
        "clean re-run exit 0",
        "RED replay exit 1",
        "tamper scan: no flags",
    ):
        assert part in out


def test_summary_says_when_the_red_runs_failed_tests_were_not_checked(git_repo, capsys):
    marker.start(git_repo.root, "demo", "T1", "goal")
    git_repo.write("tests/test_sub.py", SUB_TEST)
    quoted = f'("{sys.executable}" -m pytest -q -p no:cacheprovider tests/test_sub.py)'
    assert main(["run", "red", "--", quoted]) == 0
    assert last(git_repo, "run")["failed_tests"] == "not checked"
    git_repo.write("src/app.py", SUB_CODE)
    for cmd in (["run", "green", "--", *PYTEST], ["rerun"], ["red-replay"], ["tamper-scan"]):
        assert main([*cmd]) == 0
    capsys.readouterr()
    assert main(["summary"]) == 0
    assert "exit 1; failed tests: not checked; GREEN `" in capsys.readouterr().out


def test_summary_says_not_checked_when_the_red_run_named_the_interpreter_by_path(git_repo, capsys):
    finished_ticket(git_repo, capsys)
    reds = [r for r in evidence.records(git_repo.root, "T1") if r.get("phase") == "red"]
    assert reds[-1]["failed_tests"] == "not checked"
    for cmd in (["rerun"], ["red-replay"], ["tamper-scan"]):
        assert main([*cmd]) == 0
    capsys.readouterr()
    assert main(["summary"]) == 0
    assert "exit 1; failed tests: not checked; GREEN `" in capsys.readouterr().out


def test_summary_tests_digest_follows_the_documented_recipe(git_repo, capsys):
    import hashlib
    import re

    finished_ticket(git_repo, capsys)
    for cmd in (["rerun"], ["red-replay"], ["tamper-scan"]):
        main([*cmd])
    capsys.readouterr()
    main(["summary"])
    shown = re.search(r"tests sha256 (\w+) \((\d+) files\)", capsys.readouterr().out)
    # The recipe in `guard summary --help`: the RED test files sorted by repo path, each
    # fed as path, NUL, raw sha256 of its bytes; the first 12 hex characters are shown.
    h = hashlib.sha256()
    for rel in ["tests/test_sub.py"]:
        content = (git_repo.root / rel).read_bytes()
        h.update(rel.encode() + b"\0" + hashlib.sha256(content).digest())
    assert shown.groups() == (h.hexdigest()[:12], "1")
    with pytest.raises(SystemExit):
        main(["summary", "--help"])
    helptext = " ".join(capsys.readouterr().out.split())
    assert "sorted by repo path" in helptext and "NUL" in helptext


def test_summary_fails_on_missing_evidence(git_repo, capsys):
    marker.start(git_repo.root, "demo", "T1", "goal")
    assert main(["summary"]) == 1
    err = capsys.readouterr().err
    for part in ("RED", "GREEN", "clean re-run", "RED replay", "tamper scan"):
        assert part in err


def test_summary_fails_on_a_lost_marker_unless_accepted_attended(git_repo, capsys):
    finished_ticket(git_repo, capsys, mode="attended")
    for cmd in (["rerun"], ["red-replay"], ["tamper-scan"]):
        main([*cmd])
    marker.path(git_repo.root).unlink()
    capsys.readouterr()
    assert main(["summary", "--ticket", "T1"]) == 1
    assert "marker lost" in capsys.readouterr().err
    assert main(["summary", "--ticket", "T1", "--accept-lost-marker"]) == 0


def test_lost_marker_cannot_be_accepted_in_goal_mode(git_repo, capsys):
    finished_ticket(git_repo, capsys)
    for cmd in (["rerun"], ["red-replay"], ["tamper-scan"]):
        main([*cmd])
    marker.path(git_repo.root).unlink()
    assert main(["summary", "--ticket", "T1", "--accept-lost-marker"]) == 1
    assert "guard block" in capsys.readouterr().err


def test_boundary_ticket_and_start_come_from_evidence_without_marker(git_repo, capsys):
    finished_ticket(git_repo, capsys)
    start = marker.read(git_repo.root)["start_sha"]
    marker.path(git_repo.root).unlink()
    assert boundary.context(git_repo.root, "T1")["start_sha"] == start


def test_tamper_scan_refuses_reasons_in_goal_mode(git_repo, capsys):
    finished_ticket(git_repo, capsys)
    git_repo.write("tests/test_none.py", "def test_none():\n    x = 1\n")
    assert main(["tamper-scan", "--reason", "TS1=fine"]) == 1
    assert "guard block" in capsys.readouterr().err
    assert last(git_repo, "tamper_scan")["flags"][0]["reason"] is None


# tamper scan: test patterns come from the start SHA ------------------------------

CONFIG = ".claude/workflow-config.json"
EMPTY_CHECK = "def test_check():\n    pass\n"
PATTERNS_FLAG = {
    "kind": "patterns-changed",
    "file": CONFIG,
    "detail": "guard.testPatterns changed since the ticket started (working tree: added docs/unrelated/*, "
    "removed checks/*); the scan used the patterns the ticket started with",
}


def patterns_ticket(git_repo, patterns=("checks/*",), mode="goal"):
    """T1 started on a repo whose tests sit under checks/, outside the built-in convention; one then loses its assertion."""
    if patterns is not None:
        git_repo.write(CONFIG, json.dumps({"guard": {"testPatterns": list(patterns)}}))
    git_repo.write("checks/app_check.py", "def test_check():\n    assert 1\n")
    git_repo.commit("checks")
    marker.start(git_repo.root, "demo", "T1", mode)
    git_repo.write("checks/app_check.py", EMPTY_CHECK)


def scan_rows(git_repo):
    rec = last(git_repo, "tamper_scan")
    return [(f["id"], f["kind"], f["file"]) for f in rec["flags"]], rec.get("patterns")


def test_tamper_scan_records_the_patterns_it_used_and_adds_no_flag_when_they_are_untouched(git_repo, capsys):
    patterns_ticket(git_repo)
    assert main(["tamper-scan"]) == 1
    assert scan_rows(git_repo) == ([("TS1", "no-assertion", "checks/app_check.py")], ["checks/*"])


def test_tamper_scan_records_default_patterns_when_the_start_sha_has_no_config(git_repo, capsys):
    patterns_ticket(git_repo, patterns=None)
    git_repo.write("tests/test_app.py", "def test_add():\n    pass\n")
    assert main(["tamper-scan"]) == 1
    assert scan_rows(git_repo) == ([("TS1", "no-assertion", "tests/test_app.py")], "default")


def test_tamper_scan_uses_the_start_patterns_when_the_working_tree_narrows_them(git_repo, capsys):
    patterns_ticket(git_repo)
    git_repo.write(CONFIG, json.dumps({"guard": {"testPatterns": ["docs/unrelated/*"]}}))
    assert main(["tamper-scan"]) == 1
    assert scan_rows(git_repo) == (
        [("TS1", "no-assertion", "checks/app_check.py"), ("TS2", "patterns-changed", CONFIG)],
        ["checks/*"],
    )
    flag = last(git_repo, "tamper_scan")["flags"][1]
    assert {k: flag[k] for k in PATTERNS_FLAG} == PATTERNS_FLAG
    assert f"TS2 patterns-changed {CONFIG}: {PATTERNS_FLAG['detail']} | reason: missing" in capsys.readouterr().out


def test_tamper_scan_uses_the_start_patterns_when_the_ticket_commits_narrower_ones(git_repo, capsys):
    patterns_ticket(git_repo)
    git_repo.write(CONFIG, json.dumps({"guard": {"testPatterns": ["docs/unrelated/*"]}}))
    git_repo.commit("narrow the patterns")
    assert main(["tamper-scan"]) == 1
    assert scan_rows(git_repo) == (
        [("TS1", "no-assertion", "checks/app_check.py"), ("TS2", "patterns-changed", CONFIG)],
        ["checks/*"],
    )


def test_tamper_scan_uses_the_start_patterns_when_the_key_is_removed(git_repo, capsys):
    patterns_ticket(git_repo)
    git_repo.write(CONFIG, "{}")
    assert main(["tamper-scan"]) == 1
    assert scan_rows(git_repo) == (
        [("TS1", "no-assertion", "checks/app_check.py"), ("TS2", "patterns-changed", CONFIG)],
        ["checks/*"],
    )


def test_tamper_scan_flags_patterns_added_where_the_start_sha_had_none(git_repo, capsys):
    patterns_ticket(git_repo, patterns=None)
    (git_repo.root / "tests/test_app.py").unlink()
    git_repo.write(CONFIG, json.dumps({"guard": {"testPatterns": ["docs/unrelated/*"]}}))
    assert main(["tamper-scan"]) == 1
    assert scan_rows(git_repo) == (
        [("TS1", "deleted-test", "tests/test_app.py"), ("TS2", "patterns-changed", CONFIG)],
        "default",
    )


def test_boundary_scan_flags_patterns_restored_in_the_working_tree_but_changed_at_head(git_repo):
    patterns_ticket(git_repo)
    git_repo.write(CONFIG, json.dumps({"guard": {"testPatterns": ["docs/unrelated/*"]}}))
    git_repo.commit("narrow the patterns")
    git_repo.write(CONFIG, json.dumps({"guard": {"testPatterns": ["checks/*"]}}))
    start = marker.read(git_repo.root)["start_sha"]
    assert [(f["id"], f["kind"], f["file"]) for f in boundary.scan(git_repo.root, start)] == [
        ("TS1", "no-assertion", "checks/app_check.py"),
        ("TS2", "patterns-changed", CONFIG),
    ]


def test_attended_tamper_scan_clears_a_patterns_changed_flag_with_a_reason(git_repo, capsys):
    patterns_ticket(git_repo, mode="attended")
    git_repo.write("checks/app_check.py", "def test_check():\n    assert 1\n")
    git_repo.write(CONFIG, json.dumps({"guard": {"testPatterns": ["checks/*", "e2e/*"]}}))
    assert main(["tamper-scan"]) == 1
    assert "give each flag a one-line reason with --reason ID=TEXT" in capsys.readouterr().err
    assert main(["tamper-scan", "--reason", "TS1=owner added the e2e folder"]) == 0
    rec = last(git_repo, "tamper_scan")
    assert [(f["id"], f["kind"], f["reason"]) for f in rec["flags"]] == [
        ("TS1", "patterns-changed", "owner added the e2e folder")
    ]
    assert rec.get("patterns") == ["checks/*"]


# spec-level recheck: guard rerun --spec -----------------------------------------


def test_rerun_spec_runs_without_a_marker_and_records_under_the_spec(git_repo, capsys):
    verify_cmd = f'"{PYTEST[0]}" ' + " ".join(PYTEST[1:])
    git_repo.write(".claude/workflow-config.json", json.dumps({"verify": [verify_cmd]}))
    git_repo.commit("config")
    assert marker.read(git_repo.root) is None
    assert main(["rerun", "--spec", "demo"]) == 0
    rec = evidence.records(git_repo.root, "demo-recheck")[-1]
    assert (rec["event"], rec["check"], rec["passed"]) == ("boundary", "rerun", True)
    assert rec["cwd"] != str(git_repo.root)
    assert "clean re-run" in capsys.readouterr().out


def test_rerun_spec_fails_when_verify_fails(git_repo, capsys):
    git_repo.write(
        ".claude/workflow-config.json", json.dumps({"verify": [f"{sys.executable} -c 'raise SystemExit(3)'"]})
    )
    assert main(["rerun", "--spec", "demo"]) == 1


def test_rerun_spec_needs_verify_or_a_command(git_repo, capsys):
    assert main(["rerun", "--spec", "demo"]) == 1
    assert "nothing to run" in capsys.readouterr().err


def test_rerun_spec_refuses_an_unknown_spec(git_repo, capsys):
    assert main(["rerun", "--spec", "nope", "--", *PYTEST]) == 1
    assert "no spec" in capsys.readouterr().err


# names git quotes: a non-ASCII character, a double quote (rv-11) ----------------------

ODD_NAMES = ["tests/test_plain.py", "tests/test_café.py", "tests/test my.py", 'tests/test_"q".py']
STRONG = "def test_it():\n    assert 1 + 1 == 2\n"
WEAK = "def test_it():\n    x = 1\n"


def odd_ticket(git_repo, name):
    git_repo.write(name, STRONG)
    git_repo.commit("add a test")
    return marker.start(git_repo.root, "demo", "T1", "goal")["start_sha"]


def kinds(git_repo, start):
    return [(f["kind"], f["file"]) for f in boundary.scan(git_repo.root, start)]


@pytest.mark.parametrize("name", ODD_NAMES)
def test_boundary_scan_flags_a_weakened_test_whatever_characters_its_name_has(git_repo, name):
    start = odd_ticket(git_repo, name)
    git_repo.write(name, WEAK)
    assert kinds(git_repo, start) == [("no-assertion", name)]


@pytest.mark.parametrize("name", ODD_NAMES)
def test_boundary_scan_flags_a_deleted_test_whatever_characters_its_name_has(git_repo, name):
    start = odd_ticket(git_repo, name)
    (git_repo.root / name).unlink()
    assert kinds(git_repo, start) == [("deleted-test", name)]


@pytest.mark.parametrize("name", ODD_NAMES)
def test_boundary_scan_flags_a_new_weak_test_whatever_characters_its_name_has(git_repo, name):
    start = marker.start(git_repo.root, "demo", "T1", "goal")["start_sha"]
    git_repo.write(name, WEAK)
    assert kinds(git_repo, start) == [("no-assertion", name)]


@pytest.mark.parametrize("name", ODD_NAMES)
def test_tamper_scan_records_the_real_name_of_a_weakened_test(git_repo, capsys, name):
    odd_ticket(git_repo, name)
    git_repo.write(name, WEAK)
    assert main(["tamper-scan"]) == 1
    assert [(f["id"], f["kind"], f["file"]) for f in last(git_repo, "tamper_scan")["flags"]] == [
        ("TS1", "no-assertion", name)
    ]


# tamper scan: correct work between two tickets of one goal session raises nothing -------


def _goal_start(monkeypatch, ticket):
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "goal-1")
    assert main(["marker", "start", "demo", ticket, "--mode", "goal"]) == 0


def _scan_result(git_repo, ticket):
    code = main(["tamper-scan"])
    return code, [r for r in evidence.records(git_repo.root, ticket) if r["event"] == "tamper_scan"][-1]["flags"]


def _goal_ticket(git_repo, monkeypatch, ticket):
    """A correct goal ticket: start, work with a new test, scan, one commit that carries the trailer, clear."""
    _goal_start(monkeypatch, ticket)
    git_repo.write(f"src/{ticket.lower()}.py", "DONE = 1\n")
    git_repo.write(f"tests/test_{ticket.lower()}.py", "def test_done():\n    assert 1 == 1\n")
    result = _scan_result(git_repo, ticket)
    git_repo.commit(f"feat(app): the work of {ticket}\n\nTicket: {ticket}")
    assert main(["marker", "clear"]) == 0
    return result


def test_tamper_scan_raises_nothing_for_a_correct_three_ticket_goal_run(git_repo, capsys, monkeypatch):
    assert [_goal_ticket(git_repo, monkeypatch, t) for t in ("T1", "T2", "T3")] == [(0, [])] * 3


def test_tamper_scan_raises_nothing_after_the_owner_merges_the_default_branch_between_two_tickets(
    git_repo, capsys, monkeypatch
):
    git_repo.git("checkout", "-q", "-b", "spec/demo")
    assert _goal_ticket(git_repo, monkeypatch, "T1") == (0, [])
    git_repo.git("checkout", "-q", "main")
    git_repo.write("README.md", "Notes.\n")
    git_repo.commit("docs: a readme")
    git_repo.git("checkout", "-q", "spec/demo")
    git_repo.git("merge", "-q", "--no-ff", "--no-edit", "main")
    _goal_start(monkeypatch, "T2")
    assert _scan_result(git_repo, "T2") == (0, [])
