"""rubric's skeleton: usage, the result record, tool lookup, "not measured", overall and the check order."""

from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess

from conftest import RUBRIC_PYZ
import pytest


def _status(repo) -> str:
    return repo.git("status", "--porcelain")


def test_no_command_prints_usage_and_exits_2(capsys):
    from rubric.__main__ import main

    with pytest.raises(SystemExit) as exc:
        main([])
    assert exc.value.code == 2
    assert "usage: rubric" in capsys.readouterr().err


@pytest.mark.parametrize(("code", "status"), [(0, "passed"), (3, "failed")])
def test_a_command_records_its_exit_code_and_status(git_repo, code, status):
    """A real program on PATH (sh) run with the check's arguments."""
    from rubric.result import Check, Context, Tool, command_check

    tool = Tool("sh", "install a POSIX shell")
    args = ["-c", f"echo ok; exit {code}"]
    check = Check("lint", True, lambda ctx, c: command_check(ctx, c, tool, args))
    result = check.fn(Context(git_repo.root, git_repo.head()), check)
    assert (result.status, result.exit_code, result.gating) == (status, code, True)
    assert result.command.endswith(f"sh -c 'echo ok; exit {code}'")


def test_a_missing_tool_is_not_measured_with_its_hint_and_changes_nothing(git_repo):
    from rubric.result import Check, Context, Tool, command_check

    tool = Tool("nosuchtool", "uv tool install nosuchtool", pypi="nosuchtool", pin="1.0")
    check = Check("lint", True, lambda ctx, c: command_check(ctx, c, tool, []))
    result = check.fn(Context(git_repo.root, git_repo.head()), check)
    assert result.status == "not measured"
    assert result.exit_code is None
    assert "uv tool install nosuchtool" in result.reason
    assert _status(git_repo) == ""


def _result(status: str, gating: bool = True):
    from rubric.result import Result

    return Result("c", "", None, status, "", gating)


def test_overall_gating_not_measured_flags():
    from rubric.result import overall

    assert overall([_result("passed"), _result("not measured")]) == "flagged"


def test_overall_shown_not_measured_and_not_applicable_change_nothing():
    from rubric.result import overall

    assert overall([_result("passed"), _result("not measured", gating=False), _result("not applicable")]) == "passed"
    assert overall([_result("failed", gating=False)]) == "passed"
    assert overall([]) == "passed"


def test_overall_failed_outranks_flagged():
    from rubric.result import overall

    assert overall([_result("not measured"), _result("failed"), _result("passed")]) == "failed"


def test_a_failing_or_raising_check_does_not_stop_later_ones(git_repo):
    from rubric.result import Check, Context, run_all

    ran: list[str] = []

    def failing(ctx, c):
        ran.append("a")
        return c.result("failed", "broken", items=["x"])

    def raising(ctx, c):
        ran.append("b")
        raise RuntimeError("boom")

    def passing(ctx, c):
        ran.append("c")
        return c.result("passed")

    checks = [Check("a", True, failing), Check("b", True, raising), Check("c", False, passing)]
    results = run_all(Context(git_repo.root, git_repo.head()), checks)
    assert ran == ["a", "b", "c"]
    assert [r.status for r in results] == ["failed", "not measured", "passed"]
    assert "boom" in results[1].reason
    assert results[2].gating is False


@pytest.mark.parametrize(
    ("statuses", "code", "overall"),
    [(["passed"], 0, "passed"), (["failed", "not measured"], 1, "failed"), (["not measured"], 3, "flagged")],
)
def test_check_json_prints_overall_and_records(git_repo, monkeypatch, capsys, statuses, code, overall):
    from rubric import result
    from rubric.__main__ import main

    checks = [result.Check(f"c{i}", True, lambda ctx, c, s=s: c.result(s, "why")) for i, s in enumerate(statuses)]
    monkeypatch.setattr(result, "CHECKS", checks)
    assert main(["check", "--json", "--base", git_repo.head()]) == code
    data = json.loads(capsys.readouterr().out)
    assert data["overall"] == overall
    assert [r["status"] for r in data["records"]] == statuses
    assert set(data["records"][0]) == {"check", "command", "exit_code", "status", "reason", "gating", "items"}


def test_check_outside_a_repo_exits_2(tmp_path, monkeypatch, capsys):
    from rubric.__main__ import main

    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path.parent))
    assert main(["check"]) == 2
    assert "not a git repository" in capsys.readouterr().err


def test_the_archive_runs_help_through_uv_with_nothing_else_on_path(tmp_path):
    import rubric  # noqa: F401  the source must exist before the archive can

    uv = shutil.which("uv")
    if uv is None:
        pytest.skip("uv is not installed")
    bin_dir = tmp_path / "only-uv"
    bin_dir.mkdir()
    (bin_dir / "uv").symlink_to(uv)
    env = {"PATH": str(bin_dir), "HOME": os.environ.get("HOME", str(tmp_path))}
    proc = subprocess.run(
        ["uv", "run", "-q", "--no-project", "--python", ">=3.11", str(RUBRIC_PYZ), "--help"],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert "usage: rubric" in proc.stdout
    assert Path(RUBRIC_PYZ).is_file()


# settings as committed (review F7) ------------------------------------------------------------------


def test_an_uncommitted_config_edit_cannot_lower_a_gate(git_repo):
    from rubric import lint

    git_repo.write(".claude/workflow-config.json", json.dumps({"rubric": {"lint": ["false"]}}))
    base = git_repo.commit("config")
    git_repo.write("src/app.py", "def add(a, b):\n    return b + a\n")
    git_repo.commit("head")
    git_repo.write(".claude/workflow-config.json", json.dumps({"rubric": {"lint": ["true"]}}))
    record = lint.lint_check(git_repo.root, base)
    assert record.status == "failed", record.reason


def test_rubric_keys_come_from_head_and_other_keys_from_the_working_tree(git_repo):
    from rubric import settings

    git_repo.write(".claude/workflow-config.json", json.dumps({"rubric": {"ccn": 15}, "docsRoot": "docs"}))
    git_repo.commit("config")
    git_repo.write(".claude/workflow-config.json", json.dumps({"rubric": {"ccn": 99}, "docsRoot": "manual"}))
    assert settings.get(git_repo.root, "rubric.ccn") == 15
    assert settings.get(git_repo.root, "docsRoot") == "manual"


# invocation errors exit 2 and run no check (review F5, F6) ---------------------------------------------


def _check_exit(*args):
    from rubric.__main__ import main

    try:
        return main(["check", "--json", *args])
    except SystemExit as exc:
        return exc.code


@pytest.mark.parametrize(
    "args",
    [["--base", "HEAD~1..HEAD"], ["--test", "foo"], ["--base", "nosuchref"]],
    ids=["range", "malformed-test", "unknown-base"],
)
def test_an_invocation_error_exits_2_with_no_check_record(git_repo, capsys, args):
    git_repo.write("src/app.py", "def add(a, b):\n    return b + a\n")
    git_repo.commit("second")
    assert _check_exit(*args) == 2
    out, err = capsys.readouterr()
    assert "records" not in out and "overall" not in out
    assert err.strip()


def test_a_repository_with_no_commits_exits_2(tmp_path, monkeypatch, capsys):
    empty = tmp_path / "empty"
    empty.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=empty, check=True)
    monkeypatch.chdir(empty)
    assert _check_exit() == 2
    out, _ = capsys.readouterr()
    assert "records" not in out


def test_a_base_naming_one_commit_still_runs_the_checks(git_repo, capsys):
    git_repo.write("src/app.py", "def add(a, b):\n    return b + a\n")
    git_repo.commit("second")
    assert _check_exit("--base", "HEAD~1", "--spec", "demo") in (0, 1, 3)
    records = json.loads(capsys.readouterr().out)["records"]
    assert records


# the lookup cache lasts one test (review F23) ------------------------------------------------------------


def _path_of(tmp_path, monkeypatch, *names: str):
    """A PATH holding git and the named real programs only."""
    only = tmp_path / "only-some-tools"
    only.mkdir()
    for name in ("git", *names):
        (only / name).symlink_to(shutil.which(name))
    monkeypatch.setenv("PATH", str(only))


def test_a_tool_found_through_uvx_in_one_test(tmp_path, monkeypatch):
    """First half of the review's F23 order: with uvx and no lizard on PATH, this caches a uvx hit for lizard."""
    from rubric.result import lookup
    from rubric.structure import LIZARD

    _path_of(tmp_path, monkeypatch, "uvx", "python3", "realpath", "dirname")  # uv's relocatable shims call both
    found = lookup(LIZARD)
    if found is None:  # say why uvx refused, so a runner-only failure explains itself
        argv = [shutil.which("uvx") or "uvx", "--offline", "--from", f"lizard=={LIZARD.pin}", "lizard", "--help"]
        proc = subprocess.run(argv, capture_output=True, text=True, check=False)
        pytest.fail(f"uvx exit {proc.returncode}: {proc.stderr[-1500:]}")
    assert found[1:3] == ["--offline", "--from"]


def test_is_not_found_in_the_next_one_without_uvx(tmp_path, monkeypatch):
    """Second half, run after the first: the lookup cache must not outlive the test that filled it."""
    from rubric.result import lookup
    from rubric.structure import LIZARD

    _path_of(tmp_path, monkeypatch)
    assert lookup(LIZARD) is None


# setup as committed (review F69) ------------------------------------------------------------------------------


def test_an_uncommitted_setup_entry_cannot_change_what_lint_measures(git_repo):
    from rubric import lint

    git_repo.write(".claude/workflow-config.json", json.dumps({"rubric": {"lint": ["test ! -f bad"]}}))
    git_repo.write("bad", "x\n")
    base = git_repo.commit("lint that fails while bad exists")
    git_repo.write(
        ".claude/workflow-config.json", json.dumps({"rubric": {"lint": ["test ! -f bad"]}, "setup": ["rm bad"]})
    )
    record = lint.lint_check(git_repo.root, base)
    assert record.status == "failed", (record.reason, record.items)
    assert (git_repo.root / "bad").exists()
