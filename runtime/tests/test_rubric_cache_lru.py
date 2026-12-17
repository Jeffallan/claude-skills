"""rv-23: one LRU-bounded run cache, keyed by the code tree, shared by rubric's runs and `rubric cached`."""

from __future__ import annotations

import json
import os
import sys

from tests.conftest import NO_SEMGREP, rubric_cli

PYTEST_CMD = f"{sys.executable} -m pytest -q -p no:cacheprovider --junitxml=junit.xml"
TRAILERS = "\n\nCo-Authored-By: Someone <s@example.com>"


def _cache(repo):
    return repo.root / ".git" / "rubric" / "cache"


def _keep(repo, name, size=10):
    """Keep one entry in-process, as a fresh `rubric check` would, and return its file."""
    from rubric import gitutil

    gitutil.REUSE, gitutil._kept = True, {}
    before = set(_cache(repo).glob("*.json"))
    gitutil.kept(repo.root, [name], lambda: {"name": name, "pad": "x" * size})
    return (set(_cache(repo).glob("*.json")) - before or {None}).pop()


def _config(repo, rubric):
    repo.write(".claude/workflow-config.json", json.dumps({"rubric": rubric}))
    return repo.commit("config")


def test_eviction_by_count_keeps_the_most_recently_used_and_a_hit_refreshes_recency(git_repo):
    from rubric import gitutil

    _config(git_repo, {"cacheEntries": 2})
    a = _keep(git_repo, "a")
    b = _keep(git_repo, "b")
    os.utime(a, (1000, 1000))
    os.utime(b, (2000, 2000))
    gitutil._kept = {}
    assert gitutil.kept(git_repo.root, ["a"], lambda: {"name": "rerun"})["name"] == "a"  # a hit
    c = _keep(git_repo, "c")
    assert sorted(_cache(git_repo).glob("*.json")) == sorted([a, c])  # b was least recently used


def test_eviction_by_size_keeps_the_most_recently_used(git_repo):
    _config(git_repo, {"cacheMB": 0.001})  # about 1 kB
    a = _keep(git_repo, "a", 600)
    os.utime(a, (1000, 1000))
    b = _keep(git_repo, "b", 600)
    assert list(_cache(git_repo).glob("*.json")) == [b]


def test_a_docs_only_commit_reuses_the_suite_run_and_code_or_lockfile_changes_miss(git_repo, tmp_path):
    from rubric import gitutil, junit

    log = tmp_path / "runs.log"
    _config(git_repo, {"test": f"echo run >> {log} && {PYTEST_CMD}", "junit": "junit.xml"})

    def runs():
        gitutil._kept = {}
        assert junit.suite_run(git_repo.root, "HEAD") is not None
        return len(log.read_text().splitlines())

    assert runs() == 1
    git_repo.write("docs/notes.txt", "notes\n")
    git_repo.write("README.md", "readme\n")
    git_repo.commit("docs: notes")
    assert runs() == 1
    git_repo.write("src/app.py", "def add(a, b):\n    return b + a\n")
    git_repo.commit("refactor: add")
    assert runs() == 2
    git_repo.write("uv.lock", "version = 1\n")
    git_repo.commit("build: lock")
    assert runs() == 3


def test_rubric_cached_replays_a_hit_and_reruns_on_a_code_change_or_no_cache(git_repo, tmp_path):
    log = tmp_path / "runs.log"
    script = f"echo out; echo err >&2; echo run >> {log}; exit 3"

    def cached(*flags):
        return rubric_cli("cached", *flags, "--", "sh", "-c", script, cwd=git_repo.root)

    first = cached()
    assert (first.returncode, first.stdout, first.stderr) == (3, "out\n", "err\n")
    again = cached()
    assert (again.returncode, again.stdout) == (3, "out\n")
    assert again.stderr.startswith("err\n") and "rubric cached: reused a run from " in again.stderr
    assert len(log.read_text().splitlines()) == 1
    git_repo.write("src/app.py", "def add(a, b):\n    return b + a\n")  # uncommitted: the working tree counts
    assert cached().returncode == 3
    assert len(log.read_text().splitlines()) == 2
    git_repo.write("docs/notes.md", "notes\n")
    assert "reused" in cached().stderr
    forced = cached("--no-cache")
    assert forced.returncode == 3 and "reused" not in forced.stderr
    assert len(log.read_text().splitlines()) == 3


def test_rubric_cached_does_not_keep_a_run_killed_by_a_signal(git_repo, tmp_path):
    log = tmp_path / "runs.log"
    for _ in range(2):
        proc = rubric_cli("cached", "--", "sh", "-c", f"echo run >> {log}; kill -9 $$", cwd=git_repo.root)
        assert proc.returncode == 137 and "reused" not in proc.stderr
    assert len(log.read_text().splitlines()) == 2


def test_red_says_the_tests_changed_after_red_when_the_parent_run_passes(git_repo):
    base = _config(git_repo, {"test": PYTEST_CMD, "junit": "junit.xml"})
    git_repo.write("src/app.py", "def add(a, b):\n    return a + b\n\n\ndef sub(a, b):\n    return a - b\n")
    git_repo.write("tests/test_sub.py", "import src.app as app\n\n\ndef test_sub():\n    assert app.sub(3, 1) == 2\n")
    git_repo.commit(f"feat: sub\n\nTicket: T1{TRAILERS}")
    git_repo.write("tests/test_sub.py", "def test_sub():\n    assert True\n")
    git_repo.commit("test: loosen")
    args = ["check", "--json", "--base", base, "--spec", "demo", "--test", "T1=tests/test_sub.py::test_sub"]
    proc = rubric_cli(*args, *NO_SEMGREP, cwd=git_repo.root)
    red = {r["check"]: r for r in json.loads(proc.stdout)["records"]}["red"]
    assert red["status"] == "failed"
    assert any("passed at the parent" in i and "its test file changed after RED" in i for i in red["items"])
