"""Changed-line coverage through diff-cover against the merge base, and overall coverage no lower than there.

Each test runs the pinned real diff-cover 12.0.0 (scripts/install-rubric-tools.sh). The coverage command copies the
report committed at each commit, writing the folder it ran in as the Cobertura `<source>`, as `--cov=.` does; the
`--cov=src` case (F67) fails on the real tool until rubric-runtime-core-rv-23 adds it back.
"""

from __future__ import annotations

import json
import shlex
import shutil
import sys

# the coverage command copies the report committed at each commit, so base and head measure differently
COPY = (
    f'{sys.executable} -c "import os, pathlib, sys; pathlib.Path(sys.argv[2]).write_text('
    f"pathlib.Path(sys.argv[1]).read_text().replace('{{{{cwd}}}}', os.getcwd()))\" cov/{{name}} {{name}}"
)
HEAD_APP = "def add(a, b):\n    return a + b\n\n\ndef sub(a, b):\n    return a - b\n"


def _cobertura(rate: float, new_line_hits: int = 1) -> str:
    """A Cobertura report on src/app.py at head: lines 1, 2 and 5 hit, line 6 (inside the new `sub`) as given."""
    lines = "".join(f'<line number="{n}" hits="{h}"/>' for n, h in ((1, 1), (2, 1), (5, 1), (6, new_line_hits)))
    return (
        f'<?xml version="1.0" ?>\n<coverage version="7.6.0" line-rate="{rate}" lines-valid="4">\n'
        "<sources><source>{cwd}</source></sources>\n"
        f'<packages><package name="src" line-rate="{rate}"><classes>'
        f'<class name="app.py" filename="src/app.py" line-rate="{rate}"><lines>{lines}</lines></class>'
        "</classes></package></packages></coverage>\n"
    )


def _lcov(hit: int, found: int, new_line_hits: int = 1) -> str:
    da = f"DA:1,1\nDA:2,1\nDA:5,1\nDA:6,{new_line_hits}\n"
    return f"SF:src/app.py\n{da}LF:{found}\nLH:{hit}\nend_of_record\n"


def _setup(git_repo, base_report: str, head_report: str, name="coverage.xml", extra=None):
    """Config and the base report on one commit, the head report and new code on the next; returns the base sha."""
    config = {"rubric": {"coverageCommand": COPY.format(name=name), "coverageReport": name, **(extra or {})}}
    git_repo.write(".claude/workflow-config.json", json.dumps(config))
    git_repo.write(f"cov/{name}", base_report)
    base = git_repo.commit("base report")
    git_repo.write(f"cov/{name}", head_report)
    git_repo.write("src/app.py", HEAD_APP)
    git_repo.commit("head report and new code")
    return base


def _argv(record) -> list[str]:
    return shlex.split(record.command)[1:]


def test_an_uncovered_changed_line_fails_and_is_named_with_the_exact_argv(git_repo):
    from rubric import coverage

    base = _setup(git_repo, _cobertura(0.5), _cobertura(0.75, new_line_hits=0))
    before = git_repo.git("status", "--porcelain")
    record = coverage.changed_lines_check(git_repo.root, base)
    assert (record.status, record.gating, record.exit_code) == ("failed", True, 1)
    assert record.items == ["src/app.py:6"]
    assert _argv(record) == ["coverage.xml", f"--compare-branch={base}", "--fail-under=80"]
    assert "origin/main" not in record.command
    assert git_repo.git("status", "--porcelain") == before


def test_a_clean_control_passes(git_repo):
    from rubric import coverage

    base = _setup(git_repo, _cobertura(0.5), _cobertura(1.0))
    record = coverage.changed_lines_check(git_repo.root, base)
    assert record.status == "passed", record.reason


def test_the_threshold_is_configurable(git_repo):
    from rubric import coverage

    base = _setup(git_repo, _cobertura(0.5), _cobertura(1.0), extra={"changedLineCoverage": 90})
    record = coverage.changed_lines_check(git_repo.root, base)
    assert _argv(record)[-1] == "--fail-under=90"
    assert record.status == "passed", record.reason


def test_lcov_input_goes_to_diff_cover_as_it_is(git_repo):
    from rubric import coverage

    base = _setup(git_repo, _lcov(3, 4), _lcov(3, 4, new_line_hits=0), name="coverage.lcov")
    record = coverage.changed_lines_check(git_repo.root, base)
    assert record.items == ["src/app.py:6"]
    assert _argv(record)[0] == "coverage.lcov"


def test_without_diff_cover_it_is_not_measured_and_flags(git_repo, tmp_path, monkeypatch):
    """A PATH holding only git: neither diff-cover nor uvx can be found."""
    from rubric import coverage, result

    base = _setup(git_repo, _cobertura(0.5), _cobertura(0.5))
    only = tmp_path / "only-git"
    only.mkdir()
    (only / "git").symlink_to(shutil.which("git"))
    monkeypatch.setenv("PATH", str(only))
    record = coverage.changed_lines_check(git_repo.root, base)
    assert record.status == "not measured" and "diff-cover" in record.reason
    assert result.overall([record]) == "flagged"


def test_an_unexpected_diff_cover_exit_is_not_measured(git_repo):
    """diff-cover 12.0.0 exits 2 on a threshold it cannot read."""
    from rubric import coverage

    base = _setup(git_repo, _cobertura(0.5), _cobertura(0.5), extra={"changedLineCoverage": "abc"})
    record = coverage.changed_lines_check(git_repo.root, base)
    assert (record.status, record.exit_code) == ("not measured", 2)


def test_a_missing_report_is_not_measured_without_calling_diff_cover(git_repo):
    from rubric import coverage

    base = _setup(git_repo, _cobertura(0.5), _cobertura(0.5))
    config = json.loads((git_repo.root / ".claude/workflow-config.json").read_text())
    config["rubric"]["coverageCommand"] = f"{sys.executable} -c 'pass'"
    git_repo.write(".claude/workflow-config.json", json.dumps(config))
    git_repo.commit("command writes nothing")
    record = coverage.changed_lines_check(git_repo.root, base)
    assert record.status == "not measured" and "coverage.xml" in record.reason
    assert "diff-cover" not in record.command


def test_an_overall_drop_fails_naming_both_rates_cobertura(git_repo):
    from rubric import coverage

    base = _setup(git_repo, _cobertura(0.8), _cobertura(0.7))
    record = coverage.overall_check(git_repo.root, base)
    assert (record.status, record.gating) == ("failed", True)
    assert "80.0%" in record.reason and "70.0%" in record.reason


def test_an_overall_drop_fails_naming_both_rates_lcov(git_repo):
    from rubric import coverage

    base = _setup(git_repo, _lcov(8, 10), _lcov(7, 10), name="coverage.lcov")
    record = coverage.overall_check(git_repo.root, base)
    assert record.status == "failed"
    assert "80.0%" in record.reason and "70.0%" in record.reason


def test_deleting_covered_code_passes_though_the_rate_falls_lcov(git_repo):
    """80% of 10 lines at the base, 75% of 8 at head: two covered lines went, and no line is newly uncovered."""
    from rubric import coverage

    base = _setup(git_repo, _lcov(8, 10), _lcov(6, 8), name="coverage.lcov")
    record = coverage.overall_check(git_repo.root, base)
    assert record.status == "passed", record.reason
    assert "75.0%" in record.reason and "80.0%" in record.reason


def test_deleting_covered_code_passes_though_the_rate_falls_cobertura(git_repo):
    from rubric import coverage

    def report(rate: float, valid: int, covered: int) -> str:
        return _cobertura(rate).replace('lines-valid="4"', f'lines-valid="{valid}" lines-covered="{covered}"')

    base = _setup(git_repo, report(0.8, 10, 8), report(0.75, 8, 6))
    assert coverage.overall_check(git_repo.root, base).status == "passed"


def test_overall_equal_or_higher_passes(git_repo):
    from rubric import coverage

    base = _setup(git_repo, _cobertura(0.7), _cobertura(0.8))
    assert coverage.overall_check(git_repo.root, base).status == "passed"


def test_no_base_report_is_not_measured(git_repo):
    from rubric import coverage

    git_repo.write(
        ".claude/workflow-config.json", json.dumps({"rubric": {"coverageCommand": COPY.format(name="coverage.xml")}})
    )
    base = git_repo.commit("config, no report at the base")
    git_repo.write("cov/coverage.xml", _cobertura(0.9))
    git_repo.commit("head report")
    record = coverage.overall_check(git_repo.root, base)
    assert record.status == "not measured" and "at the base" in record.reason


def test_no_coverage_command_leaves_both_not_measured(git_repo):
    from rubric import coverage

    for record in (
        coverage.changed_lines_check(git_repo.root, git_repo.head()),
        coverage.overall_check(git_repo.root, git_repo.head()),
    ):
        assert record.status == "not measured" and "rubric.coverageCommand" in record.reason


def test_both_run_in_rubric_check(git_repo, capsys):
    from rubric.__main__ import main

    base = _setup(git_repo, _cobertura(0.5), _cobertura(1.0))
    main(["check", "--json", "--base", base, "--spec", "demo"])
    records = {r["check"]: r for r in json.loads(capsys.readouterr().out)["records"]}
    assert records["changed-line-coverage"]["status"] == "passed"
    assert records["overall-coverage"]["status"] == "passed"


# the coverage command runs once per commit (review F28) ---------------------------------------------------


def test_both_checks_share_one_coverage_run_at_head(git_repo, tmp_path):
    from rubric import coverage

    runs = tmp_path / "runs.log"
    count = f"git rev-parse HEAD >> {runs} && "
    config = {"rubric": {"coverageCommand": count + COPY.format(name="coverage.xml"), "coverageReport": "coverage.xml"}}
    git_repo.write(".claude/workflow-config.json", json.dumps(config))
    git_repo.write("cov/coverage.xml", _cobertura(0.5))
    base = git_repo.commit("base report")
    git_repo.write("cov/coverage.xml", _cobertura(1.0))
    git_repo.write("src/app.py", HEAD_APP)
    head = git_repo.commit("head report and new code")
    changed = coverage.changed_lines_check(git_repo.root, base)
    assert changed.status == "passed", changed.reason
    assert coverage.overall_check(git_repo.root, base).status == "passed"
    logged = runs.read_text().splitlines()
    assert (logged.count(head), logged.count(base)) == (1, 1)
    assert _argv(changed)[0] == "coverage.xml"
    assert len([key for key in coverage._diffs if key[0] == str(git_repo.root)]) == 1  # one diff-cover run


# a coverage source below the repository root (review F67) ---------------------------------------------------


def _cov_src(new_line_hits: int, filename: str = "app.py") -> str:
    """The report `--cov=src` writes: `<source>` is the src folder of the tree that ran it, filenames relative to it."""
    return (
        _cobertura(0.75, new_line_hits)
        .replace("<source>{cwd}</source>", "<source>{cwd}/src</source>")
        .replace('filename="src/app.py"', f'filename="{filename}"')
    )


def test_an_uncovered_changed_line_fails_when_the_coverage_source_is_below_the_root(git_repo):
    from rubric import coverage

    base = _setup(git_repo, _cov_src(1), _cov_src(0))
    record = coverage.changed_lines_check(git_repo.root, base)
    assert record.status == "failed", (record.reason, record.items)
    assert record.items == ["src/app.py:6"]


def test_a_covered_change_passes_when_the_coverage_source_is_below_the_root(git_repo):
    from rubric import coverage

    base = _setup(git_repo, _cov_src(1), _cov_src(1))
    record = coverage.changed_lines_check(git_repo.root, base)
    assert record.status == "passed", (record.reason, record.items)


def test_a_report_matching_no_changed_source_file_is_not_measured(git_repo):
    """Changed code exists, but the report covers only a file the branch did not change: never `passed`."""
    from rubric import coverage, result

    base = _setup(git_repo, _cov_src(1, "other.py"), _cov_src(0, "other.py"))
    record = coverage.changed_lines_check(git_repo.root, base)
    assert record.status == "not measured", (record.reason, record.items)
    assert result.overall([record]) == "flagged"


# a changed code file the report cannot match, beside one it does (review F88) -------------------------------------

TOOL = "def tool(x):\n    if x:\n        return 1\n    return 2\n"


def test_a_changed_code_file_the_report_cannot_match_is_not_measured_and_named(git_repo):
    from rubric import coverage, result

    base = _setup(git_repo, _cov_src(1), _cov_src(1))  # src/app.py changed and covered
    git_repo.write("scripts/tool.py", TOOL)  # changed code outside the --cov=src source, absent from the report
    git_repo.commit("uncovered script outside the coverage source")
    record = coverage.changed_lines_check(git_repo.root, base)
    assert record.status == "not measured", (record.reason, record.items)
    assert "scripts/tool.py" in record.reason and "src/app.py" not in record.reason, record.reason
    assert result.overall([record]) == "flagged"


def test_an_unmatched_file_does_not_hide_an_uncovered_line_in_a_matched_one(git_repo):
    from rubric import coverage

    base = _setup(git_repo, _cov_src(1), _cov_src(0))  # src/app.py line 6 uncovered
    git_repo.write("scripts/tool.py", TOOL)
    git_repo.commit("uncovered script outside the coverage source")
    record = coverage.changed_lines_check(git_repo.root, base)
    assert record.status == "failed", (record.reason, record.items)
    assert record.items == ["src/app.py:6"]


def test_a_tool_config_file_is_left_out_and_named_but_unmatched_code_is_not(git_repo):
    """A tool config no suite runs (site/astro.config.mjs) leaves the unmatched list and shows as an item."""
    from rubric import coverage

    base = _setup(git_repo, _cov_src(1), _cov_src(1))  # src/app.py changed and covered
    git_repo.write("site/astro.config.mjs", "export default {\n  site: 'https://example.org',\n};\n")
    git_repo.commit("site config")
    record = coverage.changed_lines_check(git_repo.root, base)
    assert record.status in ("passed", "failed"), (record.reason, record.items)
    assert any("site/astro.config.mjs" in i for i in record.items), record.items
    git_repo.write("scripts/tool.py", TOOL)
    git_repo.commit("uncovered script outside the coverage source")
    record = coverage.changed_lines_check(git_repo.root, base)
    assert record.status == "not measured" and "scripts/tool.py" in record.reason, (record.reason, record.items)
    assert "astro.config.mjs" not in record.reason, record.reason


# rubric.coverageExclude, read only as committed at the base (#609) -----------------------------------------------

SYNC = "export const pages = [\n  'a',\n];\n"


def _excluded(git_repo, patterns) -> str:
    """Base config with `rubric.coverageExclude` as given; the branch changes site/sync.mjs, which no suite measures."""
    base = _setup(git_repo, _cov_src(1), _cov_src(1), extra={"coverageExclude": patterns})
    git_repo.write("site/sync.mjs", SYNC)
    git_repo.commit("site script no suite runs")
    return base


def test_a_file_the_base_excludes_is_left_out_and_named(git_repo):
    """AC11: a base pattern leaves the unmeasured file out and names the file and the pattern."""
    from rubric import coverage

    base = _excluded(git_repo, ["site/*.mjs"])
    record = coverage.changed_lines_check(git_repo.root, base)
    assert record.status != "not measured", (record.reason, record.items)
    assert any("site/sync.mjs" in i and "'site/*.mjs'" in i and "rubric.coverageExclude" in i for i in record.items), (
        record.items
    )


def test_an_exclusion_added_on_the_branch_is_ignored(git_repo):
    """AC12: a pattern present only on the branch exempts nothing."""
    from rubric import coverage

    base = _setup(git_repo, _cov_src(1), _cov_src(1))
    config = json.loads((git_repo.root / ".claude/workflow-config.json").read_text())
    config["rubric"]["coverageExclude"] = ["site/*.mjs"]
    git_repo.write(".claude/workflow-config.json", json.dumps(config))
    git_repo.write("site/sync.mjs", SYNC)
    git_repo.commit("branch exempts its own file")
    record = coverage.changed_lines_check(git_repo.root, base)
    assert record.status == "not measured", (record.reason, record.items)
    assert "site/sync.mjs" in record.reason, record.reason


REFUSED = ["", "/abs/*", "../x/*", "**", "*"]


def test_a_refused_exclusion_pattern_is_listed_and_ignored(git_repo):
    """AC13: empty, absolute, `..` and wildcard-only patterns exempt nothing and each is listed."""
    from rubric import coverage

    base = _excluded(git_repo, REFUSED)
    record = coverage.changed_lines_check(git_repo.root, base)
    assert record.status == "not measured", (record.reason, record.items)
    assert "site/sync.mjs" in record.reason, record.reason
    for pattern in REFUSED:
        assert f"ignored pattern: {pattern!r}" in record.items, (pattern, record.items)


# The unmatched-file guard reads renames and non-ASCII names as diff-cover does (review F98) -------------------------

import pytest  # noqa: E402


def _full_report(path: str) -> str:
    """A Cobertura report with every line of HEAD_APP in `path` hit, its source the tree that wrote it."""
    lines = "".join(f'<line number="{n}" hits="1"/>' for n in (1, 2, 5, 6))
    return (
        '<?xml version="1.0" ?>\n<coverage version="7.6.0" line-rate="1.0" lines-valid="4">\n'
        "<sources><source>{cwd}</source></sources>\n"
        '<packages><package name="src" line-rate="1.0"><classes>'
        f'<class name="x" filename="{path}" line-rate="1.0"><lines>{lines}</lines></class>'
        "</classes></package></packages></coverage>\n"
    )


def _moved(git_repo, edit: str | None):
    """src/a.py covered at the base; the branch moves it to src/b.py, with `edit` as its new text when given."""
    config = {"rubric": {"coverageCommand": COPY.format(name="coverage.xml"), "coverageReport": "coverage.xml"}}
    git_repo.write(".claude/workflow-config.json", json.dumps(config))
    git_repo.write("cov/coverage.xml", _full_report("src/a.py"))
    git_repo.write("src/a.py", HEAD_APP)
    base = git_repo.commit("base")
    git_repo.git("mv", "src/a.py", "src/b.py")
    if edit is not None:
        git_repo.write("src/b.py", edit)
    git_repo.write("cov/coverage.xml", _full_report("src/b.py"))
    git_repo.commit("move")
    return base


@pytest.mark.parametrize(
    "edit",
    [None, HEAD_APP.replace("\n\ndef sub(a, b):\n    return a - b\n", "\n")],
    ids=["pure-move", "move-with-deletions"],
)
def test_a_moved_file_with_no_added_line_is_measured(git_repo, edit):
    from rubric import coverage

    base = _moved(git_repo, edit)
    record = coverage.changed_lines_check(git_repo.root, base)
    assert record.status == "passed", (record.reason, record.items)


def test_a_non_ascii_file_the_report_cannot_match_is_not_measured_and_named(git_repo):
    from rubric import coverage

    base = _setup(git_repo, _cov_src(1), _cov_src(1))  # src/app.py changed and covered
    git_repo.write("scripts/café.py", TOOL)  # outside the --cov=src source, absent from the report
    git_repo.commit("uncovered script with a non-ASCII name")
    record = coverage.changed_lines_check(git_repo.root, base)
    assert record.status == "not measured", (record.reason, record.items)
    assert "scripts/café.py" in record.reason and "src/app.py" not in record.reason, record.reason


# Both coverage runs use the base's coverage.py settings, never the branch's (review F102) ---------------------------

REAL_COVERAGE = (
    "uv run -q --no-project --with coverage==7.6.10 --with pytest python -m coverage run --source=src -m pytest -q tests"
    " && uv run -q --no-project --with coverage==7.6.10 python -m coverage xml -o coverage.xml"
)
OLD = "def old(x):\n" + "".join(f"    if x == {i}:\n        return {i}\n" for i in range(4)) + "    return -1\n"
NEW = "def g():\n    return 1\n"
UNTESTED = "\n\ndef h(x):\n    y = x + 1\n    return y\n"  # base 5/12 lines; head 6/15, or 3/5 omitting old
TESTS = "from src.legacy.old import old\nfrom src.new import g\n\n\ndef test_g():\n    assert g() == 1\n    assert old(0) == 0\n"
OMIT = "[run]\nomit = src/legacy/*\n"


def _real(git_repo, at_base: dict[str, str]) -> str:
    """A project measured by real coverage.py: src/legacy/old.py mostly untested and src/new.py tested."""
    for rel, text in {
        ".claude/workflow-config.json": json.dumps(
            {"rubric": {"coverageCommand": REAL_COVERAGE, "coverageReport": "coverage.xml"}}
        ),
        "src/legacy/__init__.py": "",
        "src/legacy/old.py": OLD,
        "src/new.py": NEW,
        "tests/__init__.py": "",
        "tests/test_new.py": TESTS,
        **at_base,
    }.items():
        git_repo.write(rel, text)
    return git_repo.commit("measured project")


def test_an_omit_the_branch_adds_does_not_raise_overall_coverage(git_repo):
    from rubric import coverage

    base = _real(git_repo, {})
    git_repo.write("src/new.py", NEW + UNTESTED)  # real coverage falls
    git_repo.write(".coveragerc", OMIT)  # and the branch hides the old untested code
    git_repo.commit("untested code, old code omitted")
    record = coverage.overall_check(git_repo.root, base)
    assert record.status == "failed", (record.reason, record.items)


def test_the_bases_omit_still_applies_when_the_branch_deletes_it(git_repo):
    from rubric import coverage

    base = _real(git_repo, {".coveragerc": OMIT})
    git_repo.git("rm", "-q", ".coveragerc")
    git_repo.commit("drop the coverage config")
    record = coverage.overall_check(git_repo.root, base)
    assert record.status == "passed", (record.reason, record.items)


# The base's coverage.py settings reach coverage.py through tox too (review F106) ------------------------------------

TOX = "uvx -q --from tox==4.68.3 tox -q -e cov"
TOX_INI = (
    "[tox]\nenv_list = cov\nskipsdist = true\n\n[testenv:cov]\ndeps =\n    coverage==7.6.10\n    pytest\n"
    "commands =\n    coverage run --source=src -m pytest -q tests\n    coverage xml -o coverage.xml\n"
)
PROJECT = '[project]\nname = "measured"\nversion = "0"\n'
TOML_OMIT = '\n[tool.coverage.run]\nomit = ["src/legacy/*"]\n'


def _tox(git_repo, at_base: dict[str, str]) -> str:
    """The measured project of the rv-38 tests, its coverage command run through tox 4."""
    _real(git_repo, {"tox.ini": TOX_INI, "pyproject.toml": PROJECT, **at_base})
    config = {"rubric": {"coverageCommand": TOX, "coverageReport": "coverage.xml"}}
    git_repo.write(".claude/workflow-config.json", json.dumps(config))
    return git_repo.commit("coverage through tox")


@pytest.mark.parametrize(
    "branch", [{".coveragerc": OMIT}, {"pyproject.toml": PROJECT + TOML_OMIT}], ids=["coveragerc", "pyproject"]
)
def test_an_omit_the_branch_adds_does_not_raise_coverage_under_tox(git_repo, branch):
    from rubric import coverage

    base = _tox(git_repo, {})
    git_repo.write("src/new.py", NEW + UNTESTED)  # real coverage falls
    for rel, text in branch.items():
        git_repo.write(rel, text)
    git_repo.commit("untested code, old code omitted")
    record = coverage.overall_check(git_repo.root, base)
    assert record.status == "failed", (record.reason, record.items)


def test_a_pyproject_omit_at_the_base_still_applies_under_tox(git_repo):
    from rubric import coverage

    base = _tox(git_repo, {"pyproject.toml": PROJECT + TOML_OMIT})
    git_repo.write("pyproject.toml", PROJECT)
    git_repo.commit("drop the coverage settings")
    record = coverage.overall_check(git_repo.root, base)
    assert record.status == "passed", (record.reason, record.items)
