"""No new function over the complexity limit (lizard, head against the merge base) and no new clone (jscpd).

Each test runs the pinned real lizard 1.26.1 and jscpd 5.4.3 (scripts/install-rubric-tools.sh).
"""

from __future__ import annotations

import json
from pathlib import Path
import shlex
import shutil

import pytest

SUMMARIZE = (  # 106 tokens to jscpd 5.4.3, over its 50-token default
    "def summarize(rows, key, limit):\n    total = 0\n    counted = 0\n    seen = {}\n    for row in rows:\n"
    "        value = row.get(key, 0)\n        if value is None or value < 0:\n            continue\n"
    '        total += value\n        counted += 1\n        seen[row["name"]] = seen.get(row["name"], 0) + value\n'
    "        if counted >= limit:\n            break\n    average = total / counted if counted else 0\n"
    '    return {"total": total, "count": counted, "average": average, "seen": seen}\n'
)


def _busy(name: str, indent: str = "") -> str:
    """CCN 21: twenty `if` branches."""
    body = "".join(f"{indent}    if x == {i}:\n{indent}        y += {i}\n" for i in range(20))
    args = "self, x" if indent else "x"
    return f"{indent}def {name}({args}):\n{indent}    y = 0\n{body}{indent}    return y\n"


TANGLED = "\n\n" + _busy("tangled")  # src/app.py line 5 at head


def _argv(record) -> list[str]:
    return shlex.split(record.command.split(", and on the base")[0])[1:]


def _path_with(tmp_path, monkeypatch, *keep: str):
    """A PATH holding git, node and the named real tools only: no other tool, uvx or npx can be found."""
    only = tmp_path / "only-some-tools"
    only.mkdir()
    for name in ("git", "node", *keep):
        (only / name).symlink_to(shutil.which(name))
    monkeypatch.setenv("PATH", str(only))


def _head(git_repo, extra_config=None, at_base=""):
    """The merge base, then a head that adds `tangled` to src/app.py and a new src/report.py."""
    if extra_config or at_base:
        if extra_config:
            git_repo.write(".claude/workflow-config.json", json.dumps({"rubric": extra_config}))
        if at_base:
            git_repo.write("src/app.py", (git_repo.root / "src/app.py").read_text() + at_base)
        git_repo.commit("config")
    base = git_repo.head()
    if not at_base:
        git_repo.write("src/app.py", (git_repo.root / "src/app.py").read_text() + TANGLED)
    else:
        git_repo.write("src/app.py", (git_repo.root / "src/app.py").read_text() + "\n\ndef small():\n    return 1\n")
    git_repo.write("src/report.py", "def report():\n    return 1\n")
    git_repo.write("README.md", "not code\n")
    git_repo.commit("head")
    return base


def test_a_new_function_over_ccn_15_fails_as_file_and_function(git_repo):
    from rubric import structure

    base = _head(git_repo)
    before = git_repo.git("status", "--porcelain")
    record = structure.complexity_check(git_repo.root, base)
    assert (record.status, record.gating) == ("failed", True)
    assert record.items == ["src/app.py::tangled (line 5, CCN 21)"]
    assert _argv(record) == ["-C", "15", "-w", "src/app.py", "src/report.py"]
    assert record.command.endswith(", and on the base for 1 file(s)")  # report.py does not exist at the base
    assert git_repo.git("status", "--porcelain") == before


def test_a_function_already_over_15_at_the_base_passes(git_repo):
    from rubric import structure

    base = _head(git_repo, at_base=TANGLED)
    record = structure.complexity_check(git_repo.root, base)
    assert record.status == "passed", record.items


def test_the_ccn_limit_is_configurable(git_repo):
    from rubric import structure

    base = _head(git_repo, {"ccn": 25})
    record = structure.complexity_check(git_repo.root, base)
    assert _argv(record)[:2] == ["-C", "25"]
    assert record.status == "passed", record.items  # CCN 21 is under 25


def test_no_changed_code_file_passes_without_running_lizard(git_repo):
    from rubric import structure

    base = git_repo.head()
    git_repo.write("README.md", "docs only\n")
    git_repo.commit("docs")
    record = structure.complexity_check(git_repo.root, base)
    assert (record.status, record.reason) == ("passed", "no changed code files")
    assert record.command == ""


def test_a_lizard_failure_with_nothing_parsed_is_not_measured(git_repo):
    """lizard 1.26.1 exits 2 on a CCN limit it cannot read."""
    from rubric import structure

    base = _head(git_repo, {"ccn": "abc"})
    record = structure.complexity_check(git_repo.root, base)
    assert (record.status, record.exit_code) == ("not measured", 2)


def _clone(git_repo, minimum=None):
    """src/util.py with `summarize` at the base; head adds src/report.py, a copy of it renamed."""
    if minimum:
        git_repo.write(".claude/workflow-config.json", json.dumps({"rubric": {"minTokens": minimum}}))
    git_repo.write("src/util.py", SUMMARIZE)
    base = git_repo.commit("summarize")
    git_repo.write("src/report.py", SUMMARIZE.replace("summarize", "summarize_copy"))
    git_repo.commit("a copy")
    return base


def test_a_new_clone_fails_naming_both_places_with_the_exact_argv(git_repo):
    from rubric import structure

    base = _clone(git_repo)
    before = git_repo.git("status", "--porcelain")
    record = structure.duplication_check(git_repo.root, base)
    assert (record.status, record.gating, record.exit_code) == ("failed", True, 1)
    assert record.items == ["src/report.py:1-15 and src/util.py:1-15 (106 tokens)"]
    argv = _argv(record)
    out = argv[argv.index("--output") + 1]
    assert argv == [
        "--min-tokens",
        "50",
        "--baseline-from-ref",
        base,
        "--fail-on-new-clones",
        "--reporters",
        "json",
        "--output",
        out,
        "--silent",
        ".",
    ]
    assert "--threshold" not in argv
    assert not Path(out).is_relative_to(git_repo.root)
    assert git_repo.git("status", "--porcelain") == before


CHECK_JSON = json.dumps(  # a committed spec:review result, far over jscpd's 50-token default
    {"records": [{"name": f"check-{i}", "status": "passed", "reason": "no new clone", "items": []} for i in range(8)]},
    indent=2,
)


def test_committed_review_check_json_is_no_clone_but_code_still_is(git_repo):
    from rubric import structure

    git_repo.write("docs/specs/completed/one/review/check.json", CHECK_JSON)
    base = git_repo.commit("one spec's review result")
    git_repo.write("docs/specs/todo/two/review/check.json", CHECK_JSON)
    git_repo.commit("another spec's review result, the same records")
    record = structure.duplication_check(git_repo.root, base)
    assert record.status == "passed", record.items
    git_repo.write("src/util.py", SUMMARIZE)
    git_repo.write("src/report.py", SUMMARIZE.replace("summarize", "summarize_copy"))
    git_repo.commit("a code clone")
    record = structure.duplication_check(git_repo.root, base)
    assert record.status == "failed" and any("src/report.py" in i for i in record.items), record.items


def test_a_clean_control_passes(git_repo):
    from rubric import structure

    base = _head(git_repo)
    record = structure.duplication_check(git_repo.root, base)
    assert record.status == "passed", record.reason


def test_min_tokens_is_configurable(git_repo):
    from rubric import structure

    base = _clone(git_repo, minimum=200)
    record = structure.duplication_check(git_repo.root, base)
    assert _argv(record)[:2] == ["--min-tokens", "200"]
    assert record.status == "passed", record.items  # the 106-token clone is under 200


def test_each_tool_missing_is_not_measured_and_the_other_still_runs(git_repo, tmp_path, monkeypatch, capsys):
    from rubric.__main__ import main

    base = _head(git_repo)
    _path_with(tmp_path, monkeypatch, "lizard")
    main(["check", "--json", "--base", base, "--spec", "demo"])
    records = {r["check"]: r for r in json.loads(capsys.readouterr().out)["records"]}
    assert records["duplication"]["status"] == "not measured" and "jscpd" in records["duplication"]["reason"]
    assert records["complexity"]["status"] == "failed"


def test_lizard_missing_is_not_measured_while_jscpd_runs(git_repo, tmp_path, monkeypatch, capsys):
    from rubric.__main__ import main

    base = _head(git_repo)
    _path_with(tmp_path, monkeypatch, "jscpd")
    main(["check", "--json", "--base", base, "--spec", "demo"])
    records = {r["check"]: r for r in json.loads(capsys.readouterr().out)["records"]}
    assert records["complexity"]["status"] == "not measured" and "lizard" in records["complexity"]["reason"]
    assert records["duplication"]["status"] == "passed"


# renamed files and methods with the same name (review F31, F32) -----------------------------------------


def _class(name: str) -> str:
    return f"class {name}:\n" + _busy("check", "    ")


def test_a_renamed_file_keeps_its_over_limit_function_from_the_base(git_repo):
    from rubric import structure

    git_repo.write("src/old.py", _busy("busy"))
    base = git_repo.commit("busy at the base")
    git_repo.git("mv", "src/old.py", "src/new.py")
    git_repo.commit("rename")
    record = structure.complexity_check(git_repo.root, base)
    assert record.status == "passed", record.items
    assert _argv(record) == ["-C", "15", "-w", "src/new.py"]
    assert record.command.endswith(", and on the base for 1 file(s)")  # src/new.py, read as src/old.py there


def test_a_second_over_limit_method_with_the_same_name_is_new(git_repo):
    from rubric import structure

    git_repo.write("src/checks.py", _class("A"))
    base = git_repo.commit("A.check at the base")
    git_repo.write("src/checks.py", _class("A") + "\n\n" + _class("B"))
    git_repo.commit("B.check")
    record = structure.complexity_check(git_repo.root, base)
    assert record.status == "failed"
    assert record.items == ["src/checks.py::check (line 48, CCN 21)"]


# scratch folders are removed after each check (review F27) ----------------------------------------------

KEY = "AKIA" + "Z7RXQ2MBN4KJ5WTY"  # planted by concatenation
OPENAPI = "openapi: 3.0.3\ninfo:\n  title: Pets\n  version: 1.0.0\npaths: {}\n"


def _in_test_tmp(tmp_path, monkeypatch):
    import tempfile

    folder = tmp_path / "tmp"
    folder.mkdir()
    monkeypatch.setenv("TMPDIR", str(folder))
    monkeypatch.setattr(tempfile, "tempdir", str(folder))
    return folder


def _left(folder):
    return sorted(p.name for p in folder.iterdir() if p.name.startswith("rubric-"))


# Each check's real runs: a pass, a failure, and the tool's own error (jscpd and gitleaks exit 1 on an error and
# write no report, a failure without names; oasdiff exits 102 on a $ref it cannot load).
REF = OPENAPI.replace("paths: {}\n", "paths:\n  /pets:\n    $ref: './missing.yaml#/pets'\n")
GET = '    get:\n      responses:\n        "200":\n          description: ok\n'


def _scratch_case(git_repo, which: str, outcome: str):
    """Commit the base and head for one check and outcome; returns the base to compare against."""
    files = {
        ("duplication", "passed"): ({}, {"src/report.py": "def report():\n    return 1\n"}),
        ("duplication", "failed"): (
            {"src/util.py": SUMMARIZE},
            {"src/report.py": SUMMARIZE.replace("summarize", "s2")},
        ),
        ("duplication", "error"): ({}, {"src/report.py": "def report():\n    return 1\n"}),
        ("secrets", "passed"): ({}, {"src/report.py": "def report():\n    return 1\n"}),
        ("secrets", "failed"): ({}, {"src/config.py": f'AWS_KEY = "{KEY}"\n'}),
        ("secrets", "error"): ({".gitleaks.toml": "not toml [[[\n"}, {"src/config.py": f'AWS_KEY = "{KEY}"\n'}),
        ("api", "passed"): ({"openapi.yaml": OPENAPI}, {"openapi.yaml": OPENAPI + "# head\n"}),
        ("api", "failed"): (
            {"openapi.yaml": OPENAPI.replace("paths: {}\n", "paths:\n  /pets:\n" + GET)},
            {"openapi.yaml": OPENAPI},
        ),
        ("api", "error"): ({"openapi.yaml": REF}, {"openapi.yaml": REF + "# head\n"}),
    }[(which, outcome)]
    for rel, text in files[0].items():
        git_repo.write(rel, text)
    base = git_repo.commit("base") if files[0] else git_repo.head()
    for rel, text in files[1].items():
        git_repo.write(rel, text)
    git_repo.commit("head")
    return "0" * 40 if (which, outcome) == ("duplication", "error") else base  # jscpd cannot read that baseline


EXPECTED = {
    ("duplication", "error"): "failed",
    ("secrets", "error"): "failed",
    ("api", "error"): "not measured",
}


@pytest.mark.parametrize("outcome", ["passed", "failed", "error"])
@pytest.mark.parametrize("which", ["duplication", "secrets", "api"])
def test_no_scratch_folder_is_left_after_a_check(git_repo, tmp_path, monkeypatch, which, outcome):
    from rubric import api, security, structure

    folder = _in_test_tmp(tmp_path, monkeypatch)
    base = _scratch_case(git_repo, which, outcome)
    run = {"duplication": structure.duplication_check, "secrets": security.secrets_check, "api": api.check}[which]
    record = run(git_repo.root, base)
    assert record.status == EXPECTED.get((which, outcome), outcome), record.reason
    assert _left(folder) == []
