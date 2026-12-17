"""Lint, format and types on the branch (the project's own commands, or pre-commit on the changed files) and the
optional layer rules. Each test runs the pinned real pre-commit 4.2.0 and semgrep 1.186.0
(scripts/install-rubric-tools.sh), with the local rule files under fixtures/rubric/."""

from __future__ import annotations

import json
from pathlib import Path
import shlex
import shutil
import sys

CAPTURED = Path(__file__).parent / "fixtures" / "rubric"


def _out(rel: str) -> str:
    return (CAPTURED / rel).read_text()


def _only_git(tmp_path, monkeypatch):
    """A PATH holding only git: no pre-commit, semgrep, uvx or npx can be found."""
    only = tmp_path / "only-git"
    only.mkdir()
    (only / "git").symlink_to(shutil.which("git"))
    monkeypatch.setenv("PATH", str(only))


def _untouched(git_repo):
    return git_repo.git("status", "--porcelain", "--untracked-files=all"), git_repo.head()


def _config(git_repo, rubric: dict):
    git_repo.write(".claude/workflow-config.json", json.dumps({"rubric": rubric}))
    git_repo.commit("config")


def _precommit(git_repo):
    git_repo.write(".pre-commit-config.yaml", _out("pre-commit-4.2.0/pre-commit-config.yaml"))
    base = git_repo.commit("pre-commit config")
    git_repo.write("src/app.py", "def add(a, b):\n    # TODO: rounding\n    return a + b\n")
    git_repo.commit("head")
    return base


def test_a_pre_commit_failure_names_hook_and_file_with_the_exact_argv(git_repo):
    from rubric import lint

    base = _precommit(git_repo)
    before = _untouched(git_repo)
    record = lint.lint_check(git_repo.root, base)
    assert (record.status, record.gating, record.exit_code) == ("failed", True, 1)
    assert record.items == ["no-todo: src/app.py"]
    assert shlex.split(record.command)[1:] == ["run", "--from-ref", base, "--to-ref", "HEAD"]
    assert _untouched(git_repo) == before


def test_a_clean_pre_commit_passes(git_repo):
    from rubric import lint

    _precommit(git_repo)
    base = git_repo.head()
    git_repo.write("src/app.py", "def add(a, b):\n    # rounding is exact\n    return a + b\n")
    git_repo.commit("no TODO")
    record = lint.lint_check(git_repo.root, base)
    assert record.status == "passed", record.reason


def test_project_commands_replace_pre_commit_and_all_run(git_repo):
    from rubric import lint

    fail = f"{sys.executable} -c 'raise SystemExit(2)'"
    ok = f"{sys.executable} -c 'pass'"
    fail3 = f"{sys.executable} -c 'raise SystemExit(3)'"
    _config(git_repo, {"lint": [fail, ok, fail3]})
    base = _precommit(git_repo)  # its TODO would fail pre-commit, which must not run
    record = lint.lint_check(git_repo.root, base)
    assert record.status == "failed"
    assert record.items == [f"{fail}: exit 2", f"{fail3}: exit 3"]
    assert "pre-commit" not in record.command


def test_neither_configured_is_not_applicable(git_repo):
    from rubric import lint, result

    record = lint.lint_check(git_repo.root, git_repo.head())
    assert record.status == "not applicable"
    assert result.overall([record]) == "passed"


def test_pre_commit_missing_is_not_measured(git_repo, tmp_path, monkeypatch):
    from rubric import lint

    base = _precommit(git_repo)
    _only_git(tmp_path, monkeypatch)
    record = lint.lint_check(git_repo.root, base)
    assert record.status == "not measured" and "pre-commit" in record.reason


def test_the_project_commands_never_touch_the_owners_tree(git_repo):
    from rubric import lint

    _config(git_repo, {"lint": [f"{sys.executable} -c \"open('src/app.py', 'w').write('fixed')\""]})
    before = _untouched(git_repo)
    assert lint.lint_check(git_repo.root, git_repo.head()).status == "passed"
    assert _untouched(git_repo) == before
    assert "fixed" not in (git_repo.root / "src/app.py").read_text()


# layer rules ----------------------------------------------------------------------------------------


def _layers(git_repo, money: str):
    """The layer rule `domain-imports-web` (src/domain/ may not import src.web) and src/domain/money.py at HEAD;
    returns the base, the commit before both."""
    base = git_repo.head()
    git_repo.write("layers.yml", _out("semgrep-1.186.0/layers.yml"))
    git_repo.write("src/web/views.py", "")
    git_repo.write("src/domain/money.py", money)
    _config(git_repo, {"layerRules": "layers.yml"})
    return base


def test_a_layer_violation_names_the_rule_and_place(git_repo):
    from rubric import lint

    base = _layers(git_repo, "from src.web import views\n\n\ndef cents(x):\n    return views, x\n")
    record = lint.layers_check(git_repo.root, base)
    assert (record.status, record.gating) == ("failed", True)
    assert record.items == ["src/domain/money.py:1 domain-imports-web"]
    assert shlex.split(record.command)[1:] == [
        "scan",
        "--baseline-commit",
        base,
        "--config",
        "layers.yml",
        "--error",
        "--disable-nosem",
        "--metrics=off",
        "--json",
    ]


def test_no_layer_violation_passes(git_repo):
    from rubric import lint

    base = _layers(git_repo, "def cents(x):\n    return round(x * 100)\n")
    record = lint.layers_check(git_repo.root, base)
    assert record.status == "passed", record.reason


def test_no_rules_file_is_not_applicable(git_repo):
    from rubric import lint

    record = lint.layers_check(git_repo.root, git_repo.head())
    assert record.status == "not applicable"
    assert "semgrep" not in record.command


def test_semgrep_missing_with_rules_is_not_measured(git_repo, tmp_path, monkeypatch):
    from rubric import lint

    _config(git_repo, {"layerRules": "layers.yml"})
    _only_git(tmp_path, monkeypatch)
    record = lint.layers_check(git_repo.root, git_repo.head())
    assert record.status == "not measured" and "semgrep" in record.reason


def test_both_run_in_rubric_check(git_repo, capsys):
    from rubric.__main__ import main

    main(["check", "--json", "--base", git_repo.head(), "--spec", "demo"])
    records = {r["check"]: r for r in json.loads(capsys.readouterr().out)["records"]}
    assert records["lint"]["status"] == "not applicable"
    assert records["layer-rules"]["status"] == "not applicable"


# setup runs first (review F35) --------------------------------------------------------------------------


def _setup_and_lint(git_repo, setup: list[str], lint: list[str]):
    git_repo.write(".claude/workflow-config.json", json.dumps({"setup": setup, "rubric": {"lint": lint}}))
    base = git_repo.commit("config")
    git_repo.write("src/app.py", "def add(a, b):\n    return b + a\n")
    git_repo.commit("head")
    return base


def test_lint_runs_after_the_setup_commands(git_repo):
    from rubric import lint

    base = _setup_and_lint(git_repo, ["touch .ready"], ["test -f .ready"])
    record = lint.lint_check(git_repo.root, base)
    assert record.status == "passed", record.items
    assert not (git_repo.root / ".ready").exists()


def test_a_failed_setup_leaves_lint_not_measured(git_repo):
    from rubric import lint

    base = _setup_and_lint(git_repo, ["exit 3"], ["true"])
    record = lint.lint_check(git_repo.root, base)
    assert record.status == "not measured"
    assert "exit 3" in record.reason


# list settings reject a string (review F34) ---------------------------------------------------------------


def test_a_string_for_rubric_lint_is_not_measured_and_runs_nothing(git_repo):
    from rubric import lint

    git_repo.write(".claude/workflow-config.json", json.dumps({"rubric": {"lint": "true"}}))
    base = git_repo.commit("config")
    git_repo.write(".pre-commit-config.yaml", _out("pre-commit-4.2.0/pre-commit-config.yaml"))
    git_repo.commit("head")
    record = lint.lint_check(git_repo.root, base)
    assert record.status == "not measured"
    assert "rubric.lint" in record.reason
    assert (record.command, record.exit_code) == ("", None)  # neither pre-commit nor the string ran


def test_a_string_for_rubric_api_schemas_is_not_measured_and_runs_nothing(git_repo):
    from rubric import api

    git_repo.write(".claude/workflow-config.json", json.dumps({"rubric": {"apiSchemas": "ab"}}))
    git_repo.write("openapi.yaml", "openapi: 3.0.3\n")
    base = git_repo.commit("config")
    git_repo.write("openapi.yaml", "openapi: 3.0.3\n# head\n")
    git_repo.commit("head")
    record = api.check(git_repo.root, base)
    assert record.status == "not measured"
    assert "rubric.apiSchemas" in record.reason
    assert (record.command, record.exit_code) == ("", None)  # no schema tool ran
