"""`guard test-files`: the owner sees which tracked files the test patterns match before the first plan."""

import json

CONFIG = ".claude/workflow-config.json"


def guard(capsys, *args):
    """Exit code, stdout and stderr of `guard test-files <args>`; argparse's exit counts as a code."""
    from ticket_guard.__main__ import main

    try:
        code = main(["test-files", *args])
    except SystemExit as exc:
        code = exc.code
    out = capsys.readouterr()
    return code, out.out, out.err


def test_the_default_patterns_list_tracked_test_files_by_folder_with_a_total(git_repo, capsys):
    git_repo.write("tests/unit/test_more.py", "def test_x():\n    assert True\n")
    git_repo.write("tests/unit/helpers.py", "")
    git_repo.commit("more tests")
    code, out, _ = guard(capsys)
    assert code == 0
    lines = out.splitlines()
    assert lines[0] == "patterns: default"
    assert lines[2:] == ["    2  tests/unit/", "    1  tests/", "total: 3 files in 2 folders"]


def test_a_spec_folder_of_markdown_is_listed_under_the_default_patterns(git_repo, capsys):
    git_repo.write("plugin/commands/spec/create.md", "# Spec Create\n")
    git_repo.commit("a command file")
    code, out, _ = guard(capsys, "--json")
    assert code == 0
    assert json.loads(out) == {
        "patterns": "default",
        "folders": {"plugin/commands/spec": ["plugin/commands/spec/create.md"], "tests": ["tests/test_app.py"]},
    }


def test_configured_patterns_replace_the_defaults(git_repo, capsys):
    git_repo.write("plugin/commands/spec/create.md", "# Spec Create\n")
    git_repo.write("checks/run.sh", "true\n")
    git_repo.write(CONFIG, json.dumps({"guard": {"testPatterns": ["checks/*"]}}))
    git_repo.commit("configured")
    code, out, _ = guard(capsys)
    assert code == 0
    assert out.splitlines() == ["patterns: checks/*", "    1  checks/", "total: 1 files in 1 folders"]


def test_untracked_files_are_left_out(git_repo, capsys):
    git_repo.write("tests/test_new.py", "def test_new():\n    assert True\n")
    code, out, _ = guard(capsys, "--json")
    assert code == 0
    assert json.loads(out)["folders"] == {"tests": ["tests/test_app.py"]}


def test_the_explicit_line_set_as_patterns_matches_the_same_files(git_repo, capsys):
    git_repo.write("plugin/commands/spec/create.md", "# Spec Create\n")
    git_repo.write("web/cart.test.ts", "")
    git_repo.write("pkg/test_pkg.py", "")
    git_repo.write(CONFIG, "{}\n")
    git_repo.commit("mixed layout")
    code, before, _ = guard(capsys, "--json")
    assert code == 0
    _, text, _ = guard(capsys)
    explicit = text.splitlines()[1]
    assert explicit.startswith("explicit: ")
    sets = [arg for pattern in explicit.removeprefix("explicit: ").split() for arg in ("--set", pattern)]
    assert guard(capsys, *sets)[0] == 0
    _, after, _ = guard(capsys, "--json")
    assert json.loads(after)["folders"] == json.loads(before)["folders"]
    assert len(json.loads(before)["folders"]) == 4


def test_set_writes_the_patterns_and_keeps_every_other_key(git_repo, capsys):
    config = {"tracker": "github-issues", "verify": ["make test"], "guard": {"greenFailLimit": 5}}
    git_repo.write(CONFIG, json.dumps(config, indent=2) + "\n")
    code, out, _ = guard(capsys, "--set", "tests/*", "--set", "scripts/test-*.sh")
    assert code == 0
    config["guard"]["testPatterns"] = ["tests/*", "scripts/test-*.sh"]
    assert (git_repo.root / CONFIG).read_text(encoding="utf-8") == json.dumps(config, indent=2) + "\n"
    assert out.splitlines()[0] == "patterns: tests/* scripts/test-*.sh"


def test_set_refuses_while_a_goal_mode_marker_exists(git_repo, capsys):
    from ticket_guard import marker

    git_repo.write(CONFIG, "{}\n")
    git_repo.commit("config")
    marker.start(git_repo.root, "demo", "T1", "goal")
    code, _, err = guard(capsys, "--set", "nothing/*")
    assert code == 1
    assert err.strip() == (
        "guard.testPatterns stays as it is while ticket T1 runs in goal mode: "
        "narrowing it weakens the tamper scan. Set it between runs"
    )
    assert (git_repo.root / CONFIG).read_text(encoding="utf-8") == "{}\n"


def test_set_refuses_a_config_that_does_not_parse(git_repo, capsys):
    git_repo.write(CONFIG, '{"tracker": \n')
    code, _, err = guard(capsys, "--set", "tests/*")
    assert code == 1
    assert "workflow-config.json does not parse" in err
    assert (git_repo.root / CONFIG).read_text(encoding="utf-8") == '{"tracker": \n'


def test_set_refuses_an_empty_pattern_and_a_missing_config(git_repo, capsys):
    code, _, err = guard(capsys, "--set", "tests/*")
    assert (code, err.strip()) == (1, "no .claude/workflow-config.json: run the config wizard first")
    git_repo.write(CONFIG, "{}\n")
    code, _, err = guard(capsys, "--set", " ")
    assert (code, err.strip()) == (1, "a test pattern is empty")
    assert (git_repo.root / CONFIG).read_text(encoding="utf-8") == "{}\n"
