"""The random-order suite run: its seed recorded, shown and never gating."""

from __future__ import annotations

import json
import sys

# exits 1 when the seed is 13, so one test can see a failing shuffled run
SHUFFLED = f"{sys.executable} -c \"import sys; sys.exit(1 if sys.argv[1] == '13' else 0)\" {{seed}}"


def _configure(git_repo, shuffled=SHUFFLED):
    git_repo.write(".claude/workflow-config.json", json.dumps({"rubric": {"testShuffled": shuffled}}))
    git_repo.commit("config")


def test_the_seed_reaches_the_command_and_the_reason(git_repo):
    from rubric import shuffle

    _configure(git_repo)
    record = shuffle.check(git_repo.root, seed=42)
    assert (record.status, record.gating, record.exit_code) == ("passed", False, 0)
    assert record.command.endswith(" 42")
    assert "seed 42" in record.reason


def test_a_failing_run_is_failed_but_never_gates(git_repo):
    from rubric import result, shuffle

    _configure(git_repo)
    record = shuffle.check(git_repo.root, seed=13)
    assert (record.status, record.gating, record.exit_code) == ("failed", False, 1)
    assert "seed 13" in record.reason
    assert result.overall([record]) == "passed"


def test_no_seed_records_a_random_one(git_repo):
    import re

    from rubric import shuffle

    _configure(git_repo)
    record = shuffle.check(git_repo.root)
    seed = re.search(r"seed (\d+)", record.reason)
    assert seed and record.command.endswith(f" {seed.group(1)}")


def test_an_unset_key_is_not_measured_and_changes_nothing(git_repo):
    from rubric import result, shuffle

    git_repo.write("pyproject.toml", "[project]\nname = 'x'\n")
    git_repo.commit("python project")
    before = git_repo.git("status", "--porcelain"), git_repo.head()
    record = shuffle.check(git_repo.root)
    assert (record.status, record.gating) == ("not measured", False)
    assert "rubric.testShuffled" in record.reason and "pytest-random-order" in record.reason
    assert "randomly" not in record.reason
    assert result.overall([record]) == "passed"
    assert (git_repo.git("status", "--porcelain"), git_repo.head()) == before


def test_a_runner_with_no_shuffle_says_so(git_repo):
    from rubric import shuffle

    git_repo.write("Cargo.toml", "[package]\nname = 'x'\n")
    git_repo.commit("rust project")
    record = shuffle.check(git_repo.root)
    assert record.status == "not measured" and "no shuffle" in record.reason


def test_the_run_never_touches_a_manifest_or_the_tree(git_repo):
    from rubric import shuffle

    _configure(git_repo, f"{sys.executable} -c \"open('pyproject.toml', 'w').write('changed')\" {{seed}}")
    before = git_repo.git("status", "--porcelain"), git_repo.head()
    shuffle.check(git_repo.root, seed=1)
    assert (git_repo.git("status", "--porcelain"), git_repo.head()) == before
    assert not (git_repo.root / "pyproject.toml").exists()


def test_no_hint_names_pytest_randomly():
    from rubric import shuffle

    assert all("randomly" not in hint for hint in shuffle.HINTS.values())


def test_rubric_check_shows_it(git_repo, capsys):
    from rubric.__main__ import main

    _configure(git_repo)
    main(["check", "--json", "--base", git_repo.head(), "--spec", "demo"])
    records = {r["check"]: r for r in json.loads(capsys.readouterr().out)["records"]}
    assert records["shuffled"]["gating"] is False
