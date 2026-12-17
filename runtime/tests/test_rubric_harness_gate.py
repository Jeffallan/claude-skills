"""ir-9: the harness check excuses Python test tooling in dev groups and replays its suite from the shared cache."""

from __future__ import annotations

import hashlib
from pathlib import Path

from tests.conftest import GitRepo, rubric_cli

PYPROJECT = """[project]
name = "demo"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = [{deps}]
{groups}"""


def pyproject(deps: str = '"click>=8"', dev: list[str] | None = None) -> str:
    groups = "" if dev is None else "\n[dependency-groups]\ndev = [" + ", ".join(f'"{d}"' for d in dev) + "]\n"
    return PYPROJECT.format(deps=deps, groups=groups)


def entry(name: str, version: str) -> str:
    digest = hashlib.sha256(f"{name}-{version}".encode()).hexdigest()
    return f"""
[[package]]
name = "{name}"
version = "{version}"
source = {{ registry = "https://pypi.org/simple" }}
sdist = {{ url = "https://files.example/{name}-{version}.tar.gz", hash = "sha256:{digest}" }}
"""


def uv_lock(click: str = "8.1.7", dev: list[tuple[str, str]] | None = None) -> str:
    root = """version = 1
requires-python = ">=3.11"

[[package]]
name = "demo"
version = "0.1.0"
source = { virtual = "." }
dependencies = [{ name = "click" }]
"""
    if dev:
        root += "\n[package.dev-dependencies]\ndev = [" + ", ".join(f'{{ name = "{n}" }}' for n, _ in dev) + "]\n"
    root += '\n[package.metadata]\nrequires-dist = [{ name = "click", specifier = ">=8" }]\n'
    if dev:
        reqs = ", ".join(f'{{ name = "{n}" }}' for n, _ in dev)
        root += f"\n[package.metadata.requires-dev]\ndev = [{reqs}]\n"
    return root + entry("click", click) + "".join(entry(n, v) for n, v in dev or [])


def harness_repo(root: Path) -> tuple[GitRepo, str]:
    repo = GitRepo(root)
    repo.write("pyproject.toml", pyproject())
    repo.write("uv.lock", uv_lock())
    repo.commit("app")
    repo.write("docs/intake-goal-prompt.md", "Run intake.\n")
    start = repo.commit("docs(intake): goal prompt")
    return repo, start


def characterize(repo: GitRepo, start: str):
    from rubric import intake, result

    assert "characterize-dont-fix" in [c.name for c in intake.CHECKS["harness"]]
    check = next(c for c in intake.CHECKS["harness"] if c.name == "characterize-dont-fix")
    return check.fn(result.Context(repo.root, start), check)


def test_python_dev_group_is_excused(tmp_path: Path) -> None:
    repo, start = harness_repo(tmp_path / "work")
    repo.write("pyproject.toml", pyproject(dev=["pytest-cov>=5"]))
    repo.write("uv.lock", uv_lock(dev=[("pytest-cov", "5.0.0"), ("coverage", "7.6.1")]))
    repo.commit("test(intake): uv add --dev pytest-cov")
    r = characterize(repo, start)
    assert r.status == "passed", r

    repo.write("pyproject.toml", pyproject(deps='"click>=8", "requests>=2"', dev=["pytest-cov>=5"]))
    repo.commit("feat: a runtime dependency")
    r = characterize(repo, start)
    assert r.status == "failed" and "pyproject.toml" in r.reason, r

    repo.write("pyproject.toml", pyproject(dev=["pytest-cov>=5", "black"]))
    repo.commit("chore: black in the dev group")
    r = characterize(repo, start)
    assert r.status == "failed" and "pyproject.toml" in r.reason, r

    repo.write("pyproject.toml", pyproject(dev=["pytest-cov>=5"]))
    repo.write("uv.lock", uv_lock(click="8.1.8", dev=[("pytest-cov", "5.0.0"), ("coverage", "7.6.1")]))
    repo.commit("chore: relock")
    r = characterize(repo, start)
    assert r.status == "failed" and "uv.lock" in r.reason and "pyproject.toml" not in r.reason, r


def test_second_call_at_same_tree_is_a_cache_hit(tmp_path: Path) -> None:
    repo, _ = harness_repo(tmp_path / "work")
    log = tmp_path / "runs.log"
    suite = ["sh", "-c", f"echo ran >> {log}"]
    first = rubric_cli("intake-check", "harness", "--", *suite, cwd=repo.root)
    assert first.returncode == 0, (first.stdout, first.stderr)
    cached = rubric_cli("cached", "--", *suite, cwd=repo.root)
    again = rubric_cli("intake-check", "harness", "--", *suite, cwd=repo.root)
    assert log.read_text(encoding="utf-8").count("ran") == 1
    for out in (cached, again):
        assert out.returncode == 0 and "reused a run from" in out.stdout + out.stderr, (out.stdout, out.stderr)


def harness_exit(repo: GitRepo) -> tuple[int, str]:
    out = rubric_cli("intake-check", "harness", "--", "true", cwd=repo.root)
    return out.returncode, out.stdout + out.stderr


def test_dev_only_manifests_are_no_hard_stop(tmp_path: Path) -> None:
    repo, start = harness_repo(tmp_path / "work")
    repo.write("docs/intake-checklist.md", "- [x] `intake:testing-setup`\n  Test paths: tests/e2e/**.\n")
    repo.write("tests/e2e/package.json", '{\n  "type": "module"\n}\n')
    repo.commit("test(intake): an ESM test package")
    assert characterize(repo, start).status == "passed"
    code, out = harness_exit(repo)
    assert code != 4, out

    repo.write("qa/pyproject.toml", '[tool.pytest.ini_options]\ntestpaths = ["."]\n')
    repo.commit("test(intake): pytest settings for qa/")
    assert characterize(repo, start).status == "passed"
    code, out = harness_exit(repo)
    assert code != 4, out


def test_a_runtime_dependency_still_hard_stops(tmp_path: Path) -> None:
    repo, _start = harness_repo(tmp_path / "work")
    repo.write("pyproject.toml", pyproject(deps='"click>=8", "requests>=2"'))
    repo.commit("feat: a runtime dependency")
    code, out = harness_exit(repo)
    assert code == 4 and "pyproject.toml" in out, out
