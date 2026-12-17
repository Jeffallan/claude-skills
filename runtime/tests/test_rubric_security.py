"""Security deltas against the merge base: secrets (gitleaks), static findings (semgrep) and vulnerable dependencies
(osv-scanner). Each test runs the pinned real tool: gitleaks 8.30.1, semgrep 1.186.0 and osv-scanner 2.7.1
(scripts/install-rubric-tools.sh). osv-scanner reads the online advisory database."""

from __future__ import annotations

import json
import os
from pathlib import Path
import shlex
import shutil

import pytest
from tests.conftest import GitRepo

RULES = Path(__file__).parent / "fixtures" / "rubric" / "semgrep-1.186.0" / "rules.yml"
# planted by concatenation, so no scanner reading this repository finds a whole key in this file
KEY = "AKIA" + "Z7RXQ2MBN4KJ5WTY"
PYYAML_IDS = ["GHSA-6757-jp84-gxfx", "GHSA-8q59-q68h-6hv4", "PYSEC-2020-96", "PYSEC-2021-142"]


def _untouched(git_repo):
    return git_repo.git("status", "--porcelain", "--untracked-files=all"), git_repo.head()


def _argv(record) -> list[str]:
    """The record's command without the tool's own path, which depends on where the pinned tool is installed."""
    return shlex.split(record.command)[1:]


# secrets --------------------------------------------------------------------------------------------


def _planted(git_repo):
    base = git_repo.head()
    git_repo.write("src/config.py", f'AWS_KEY = "{KEY}"\n')
    git_repo.commit("config")
    return base


def test_a_planted_secret_fails_by_file_line_and_rule_without_its_value(git_repo):
    from rubric import security

    base = _planted(git_repo)
    before = _untouched(git_repo)
    record = security.secrets_check(git_repo.root, base)
    assert (record.status, record.gating, record.exit_code) == ("failed", True, 1)
    assert record.items == ["src/config.py:1 aws-access-token"]
    assert KEY not in json.dumps(record.to_dict())
    argv = _argv(record)
    path = argv[argv.index("--report-path") + 1]
    ignore = argv[argv.index("--gitleaks-ignore-path") + 1]
    assert argv == [
        "git",
        f"--log-opts={base}..HEAD",
        "--redact",
        "--report-format",
        "json",
        "--report-path",
        path,
        "--exit-code",
        "1",
        "--ignore-gitleaks-allow",
        "--gitleaks-ignore-path",
        ignore,
    ]
    assert "detect" not in argv and "protect" not in argv
    assert not Path(path).is_relative_to(git_repo.root)
    assert _untouched(git_repo) == before


def test_no_secret_passes(git_repo):
    from rubric import security

    base = git_repo.head()
    git_repo.write("src/app.py", "def add(a, b):\n    return b + a\n")
    git_repo.commit("no secret")
    assert security.secrets_check(git_repo.root, base).status == "passed"


def test_a_gitleaks_error_never_passes(git_repo):
    """gitleaks 8.30.1 exits 1 on any error and writes no report: an invalid config at the base must not pass."""
    from rubric import security

    git_repo.write(".gitleaks.toml", "not toml [[[\n")
    git_repo.commit("broken config at the base")
    base = _planted(git_repo)
    record = security.secrets_check(git_repo.root, base)
    assert record.status in ("failed", "not measured")
    assert record.status != "passed"


# static findings ------------------------------------------------------------------------------------

EVAL_RUN = "def add(a, b):\n    return a + b\n\n\ndef run(code):\n    print(code)\n    return eval(code)\n"


def _rules(git_repo) -> str:
    """Commit the local rule file (an ERROR rule no-eval, a WARNING rule no-print) as rubric.semgrepConfig."""
    git_repo.write("rules.yml", RULES.read_text())
    git_repo.write(".claude/workflow-config.json", json.dumps({"rubric": {"semgrepConfig": "rules.yml"}}))
    return git_repo.commit("semgrep config")


def _eval_run(git_repo) -> str:
    base = _rules(git_repo)
    git_repo.write("src/app.py", EVAL_RUN)
    git_repo.commit("run")
    return base


def test_an_error_finding_gates_with_the_exact_argv(git_repo):
    from rubric import security

    base = _eval_run(git_repo)
    before = _untouched(git_repo)
    record = security.static_check(git_repo.root, base)
    assert (record.status, record.gating, record.exit_code) == ("failed", True, 1)
    assert record.items == ["src/app.py:7 no-eval"]
    assert _argv(record) == [
        "scan",
        "--baseline-commit",
        base,
        "--severity",
        "ERROR",
        "--error",
        "--disable-nosem",
        "--metrics=off",
        "--json",
        "--config",
        "rules.yml",
    ]
    assert _untouched(git_repo) == before


def test_the_default_semgrep_config_is_p_default(git_repo):
    from rubric import security

    base = git_repo.head()
    git_repo.write("src/app.py", "def add(a, b):\n    return b + a\n")
    git_repo.commit("head")
    record = security.static_check(git_repo.root, base)
    assert _argv(record)[-2:] == ["--config", "p/default"]
    assert record.status == "passed", record.reason


def test_a_warning_is_shown_only_and_never_fails_overall(git_repo):
    from rubric import result, security

    base = _eval_run(git_repo)
    record = security.warnings_check(git_repo.root, base)
    assert (record.status, record.gating) == ("failed", False)
    assert record.items == ["src/app.py:6 no-print"]
    assert _argv(record) == [
        "scan",
        "--baseline-commit",
        base,
        "--disable-nosem",
        "--metrics=off",
        "--json",
        "--config",
        "rules.yml",
    ]
    assert result.overall([record]) == "passed"


def test_no_error_finding_passes_and_the_config_comes_from_settings(git_repo):
    from rubric import security

    base = _rules(git_repo)
    git_repo.write("src/app.py", "def add(a, b):\n    return b + a\n")
    git_repo.commit("head")
    record = security.static_check(git_repo.root, base)
    assert record.status == "passed", record.reason
    assert _argv(record)[-2:] == ["--config", "rules.yml"]


# dependencies ---------------------------------------------------------------------------------------


def _lockfiles(git_repo, base_text, head_text):
    if base_text is not None:
        git_repo.write("requirements.txt", base_text)
        git_repo.commit("base lockfile")
    base = git_repo.head()
    git_repo.write("requirements.txt", head_text)
    git_repo.commit("head lockfile")
    return base


def _pyyaml(items: list[str]) -> list[str]:
    return [i for i in items if i.startswith("requirements.txt pyyaml@5.3.0: ")]


def _deps_run(tmp_path_factory, base_text, head_text):
    """One real deps_check, shared by the tests that read the same lockfile pair: (record, repo state before, after)."""
    from rubric import security

    repo = GitRepo(tmp_path_factory.mktemp("deps") / "work")
    base = _lockfiles(repo, base_text, head_text)
    before = _untouched(repo)
    record = security.deps_check(repo.root, base)
    return record, before, _untouched(repo)


@pytest.fixture(scope="module")
def pyyaml_added(tmp_path_factory):
    return _deps_run(tmp_path_factory, "jinja2==2.4.1\n", "jinja2==2.4.1\npyyaml==5.3\n")


@pytest.fixture(scope="module")
def same_ids(tmp_path_factory):
    return _deps_run(tmp_path_factory, "jinja2==2.4.1\n", "jinja2==2.4.1\n# pinned\n")


def test_a_new_vulnerability_id_fails_and_is_named(pyyaml_added):
    record, before, after = pyyaml_added
    assert (record.status, record.gating) == ("failed", True)
    assert record.items == _pyyaml(record.items), "only pyyaml's ids are new"
    assert set(PYYAML_IDS) <= {i.rsplit(": ", 1)[1] for i in record.items}
    assert record.command.endswith(" scan source -r --format json . (in worktrees at HEAD and at the base)")
    assert after == before


def test_an_id_present_at_both_passes(same_ids):
    record = same_ids[0]
    assert record.status == "passed", record.items


def test_a_lockfile_new_on_the_branch_counts_every_id_as_new(git_repo):
    from rubric import security

    base = _lockfiles(git_repo, None, "jinja2==2.4.1\npyyaml==5.3\n")
    record = security.deps_check(git_repo.root, base)
    assert record.status == "failed"
    assert {i.split()[1].split("@")[0] for i in record.items} == {"jinja2", "pyyaml"}
    assert len(record.items) > len(PYYAML_IDS)


def test_no_lockfile_is_not_applicable(git_repo):
    from rubric import result, security

    record = security.deps_check(git_repo.root, git_repo.head())
    assert record.status == "not applicable"
    assert result.overall([record]) == "passed"


# all three -------------------------------------------------------------------------------------------


def test_each_tool_missing_is_not_measured_and_the_others_still_run(git_repo, tmp_path, monkeypatch, capsys):
    """A PATH holding git and the real gitleaks and osv-scanner, but no semgrep, uvx or npx."""
    from rubric.__main__ import main

    base = _lockfiles(git_repo, "jinja2==2.4.1\n", "jinja2==2.4.1\n# pinned\n")
    only = tmp_path / "only-some-tools"
    only.mkdir()
    for name in ("git", "gitleaks", "osv-scanner"):
        (only / name).symlink_to(shutil.which(name))
    monkeypatch.setenv("PATH", str(only))
    before = _untouched(git_repo)
    main(["check", "--json", "--base", base, "--spec", "demo"])
    records = {r["check"]: r for r in json.loads(capsys.readouterr().out)["records"]}
    assert records["secrets"]["status"] == "passed"
    assert records["dependencies"]["status"] == "passed"
    for name in ("static-security", "security-warnings"):
        assert records[name]["status"] == "not measured" and "semgrep" in records[name]["reason"]
    assert records["security-warnings"]["gating"] is False
    assert _untouched(git_repo) == before  # no raw report lands under the repository root
    assert os.environ["PATH"] == str(only)


# dependencies keyed by lockfile, package and id (review F1) ------------------------------------------
# osv-scanner 2.7.1 prints each source.path absolute, under the worktree it scanned.


def test_absolute_source_paths_match_across_worktrees(same_ids):
    record = same_ids[0]
    assert record.status == "passed", record.items


def test_a_version_bump_keeping_the_same_id_passes(git_repo):
    """pyyaml 5.3.1 keeps advisories 5.3 had (fixed only in 5.4): the key leaves the version out."""
    from rubric import security

    base = _lockfiles(git_repo, "jinja2==2.4.1\npyyaml==5.3\n", "jinja2==2.4.1\npyyaml==5.3.1\n")
    record = security.deps_check(git_repo.root, base)
    assert record.status == "passed", record.items


def test_a_new_id_still_fails_and_is_named_with_absolute_paths(pyyaml_added):
    record = pyyaml_added[0]
    assert record.status == "failed"
    assert record.items and record.items == _pyyaml(record.items)
    assert all(not i.startswith("/") for i in record.items)


# suppressions added on the branch (review F8, F9, F10) -------------------------------------------------
# The branch-added .gitleaksignore case (F8) fails on the real gitleaks until rubric-runtime-core-rv-27 adds it back.

GITLEAKS_TOML = '[extend]\nuseDefault = true\n\n[allowlist]\npaths = ["src/config.py"]\n'


def test_a_gitleaks_allow_comment_added_on_the_branch_does_not_hide_a_secret(git_repo):
    from rubric import security

    base = git_repo.head()
    git_repo.write("src/config.py", f'AWS_KEY = "{KEY}"  # gitleaks:allow\n')
    git_repo.commit("config")
    record = security.secrets_check(git_repo.root, base)
    assert record.status == "failed"
    assert record.items == ["src/config.py:1 aws-access-token"]


def test_a_gitleaksignore_at_the_base_still_hides_a_secret(git_repo):
    from rubric import security

    git_repo.write(".gitleaksignore", "src/config.py:aws-access-token:1\n")
    git_repo.commit("ignore file at the base")
    base = _planted(git_repo)
    assert security.secrets_check(git_repo.root, base).status == "passed"


def test_a_gitleaks_config_added_on_the_branch_does_not_hide_a_secret(git_repo):
    from rubric import security

    base = git_repo.head()
    git_repo.write(".gitleaks.toml", GITLEAKS_TOML)
    _planted(git_repo)
    assert security.secrets_check(git_repo.root, base).status == "failed"


def test_a_gitleaks_config_at_the_base_still_applies(git_repo):
    from rubric import security

    git_repo.write(".gitleaks.toml", GITLEAKS_TOML)
    git_repo.commit("config at the base")
    base = _planted(git_repo)
    assert security.secrets_check(git_repo.root, base).status == "passed"


def test_a_nosemgrep_comment_added_on_the_branch_does_not_hide_an_error(git_repo):
    from rubric import security

    base = _rules(git_repo)
    git_repo.write("src/app.py", "def add(a, b):\n    return eval('a + b')  # nosemgrep\n")
    git_repo.commit("eval")
    record = security.static_check(git_repo.root, base)
    assert record.status == "failed"


def test_a_semgrepignore_added_on_the_branch_does_not_hide_an_error(git_repo):
    from rubric import security

    base = _rules(git_repo)
    git_repo.write(".semgrepignore", "src/\n")
    git_repo.write("src/app.py", "def add(a, b):\n    return eval('a + b')\n")
    git_repo.commit("eval, ignored")
    assert security.static_check(git_repo.root, base).status == "failed"
    assert git_repo.git("status", "--porcelain") == ""


def test_a_semgrepignore_at_the_base_still_applies(git_repo):
    from rubric import security

    git_repo.write(".semgrepignore", "src/\n")
    base = _rules(git_repo)
    git_repo.write("src/app.py", "def add(a, b):\n    return eval('a + b')\n")
    git_repo.commit("eval")
    assert security.static_check(git_repo.root, base).status == "passed"


OSV_TOML = "".join(f'[[IgnoredVulns]]\nid = "{i}"\n\n' for i in PYYAML_IDS)


def test_an_osv_scanner_toml_added_on_the_branch_does_not_hide_a_vulnerability(git_repo):
    from rubric import security

    git_repo.write("requirements.txt", "jinja2==2.4.1\n")
    base = git_repo.commit("base lockfile")
    git_repo.write("requirements.txt", "jinja2==2.4.1\npyyaml==5.3\n")
    git_repo.write("osv-scanner.toml", OSV_TOML)
    git_repo.commit("pyyaml, ignored")
    record = security.deps_check(git_repo.root, base)
    assert record.status == "failed"
    assert set(PYYAML_IDS) <= {i.rsplit(": ", 1)[1] for i in record.items}
    assert record.items == _pyyaml(record.items)


def test_an_osv_scanner_toml_at_the_base_still_applies(git_repo):
    from rubric import security

    git_repo.write("requirements.txt", "jinja2==2.4.1\npyyaml==5.3\n")
    git_repo.write("osv-scanner.toml", OSV_TOML)
    base = git_repo.commit("pyyaml, ignored")
    git_repo.write("requirements.txt", "jinja2==2.4.1\npyyaml==5.3\n# pinned\n")
    git_repo.commit("head")
    assert security.deps_check(git_repo.root, base).status == "passed"


# a .gitignore added on the branch cannot hide a lockfile (review F71) ------------------------------------------


def test_a_gitignore_added_on_the_branch_does_not_hide_a_lockfile(git_repo):
    from rubric import security

    base = _lockfiles(git_repo, "jinja2==2.4.1\n", "jinja2==2.4.1\npyyaml==5.3\n")
    git_repo.write(".gitignore", "requirements.txt\n")
    git_repo.commit("ignore the lockfile")
    record = security.deps_check(git_repo.root, base)
    assert record.status == "failed", (record.reason, record.items)
    assert set(PYYAML_IDS) <= {i.rsplit(": ", 1)[1] for i in record.items}


def test_without_the_gitignore_the_same_branch_still_fails(git_repo):
    from rubric import security

    base = _lockfiles(git_repo, "jinja2==2.4.1\n", "jinja2==2.4.1\npyyaml==5.3\n")
    record = security.deps_check(git_repo.root, base)
    assert record.status == "failed", (record.reason, record.items)


def test_an_untracked_ignored_lockfile_is_not_scanned(git_repo):
    from rubric import security

    git_repo.write(".gitignore", "requirements.txt\n")
    base = git_repo.commit("ignore lockfiles")
    git_repo.write("src/app.py", "def add(a, b):\n    return b + a\n")
    git_repo.commit("head")
    git_repo.write("requirements.txt", "pyyaml==5.3\n")  # untracked, ignored
    record = security.deps_check(git_repo.root, base)
    assert record.status == "not applicable", (record.reason, record.items)


# a .gitleaksignore added on the branch (review F8, round 2) ------------------------------------------------------


def test_a_gitleaksignore_added_on_the_branch_does_not_hide_a_secret(git_repo):
    from rubric import security

    base = git_repo.head()
    git_repo.write(".gitleaksignore", "src/config.py:aws-access-token:1\n")
    _planted(git_repo)
    record = security.secrets_check(git_repo.root, base)
    assert record.status == "failed", (record.reason, record.items)
    assert record.items == ["src/config.py:1 aws-access-token"]
