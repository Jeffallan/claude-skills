from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

PLAN = """# Demo plan

**Spec:** demo

## Completion Status

| Ticket | Status | Completed Date | Notes |
|--------|--------|----------------|-------|
| T1 | Pending | - | - |
| T2 | Pending | - | - |
| T3 | Pending | - | - |

## Execution Order

| # | Ticket | Summary | Risk | Dependencies |
|---|--------|---------|------|--------------|
| 1 | T1 | One | Low | None |
| 2 | T2 | Two | Low | None |
| 3 | T3 | Three | Low | None |

## Tickets

### T1: One

**Skill:** none
**Docs:** none
**Depends on:** none
**Type:** test

Build one.

**RED:** `test_one`, run with `python -m pytest tests/test_app.py`
**RED files:** tests/test_app.py
**Proved:** failed 1 of 1 before, passed 1 of 1 with a throwaway implementation

**Acceptance criteria:**
- [ ] One works: `python -m pytest tests/test_app.py`

### T2: Two

**Skill:** none
**Docs:** none
**Depends on:** none
**Type:** test

Build two.

**RED:** `test_two`, run with `python -m pytest tests/test_app.py`
**RED files:** tests/test_app.py
**Proved:** failed 1 of 1 before, passed 1 of 1 with a throwaway implementation

**Acceptance criteria:**
- [ ] Two works: `python -m pytest tests/test_app.py`

### T3: Three

**Skill:** none
**Docs:** none
**Depends on:** none
**Type:** test

Build three.

**RED:** `test_three`, run with `python -m pytest tests/test_app.py`
**RED files:** tests/test_app.py
**Proved:** failed 1 of 1 before, passed 1 of 1 with a throwaway implementation

**Acceptance criteria:**
- [ ] Three works: `python -m pytest tests/test_app.py`

## Open questions

| # | Ticket | Question | Asked by |
|---|--------|----------|----------|
"""


class GitRepo:
    """A throwaway git repo with one commit, a demo spec plan and a src/tests layout."""

    def __init__(self, root: Path):
        self.root = root
        root.mkdir(parents=True)
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "t@example.com")
        self.git("config", "user.name", "T")
        self.git("config", "commit.gpgsign", "false")
        self.write("docs/specs/todo/demo/implementation-plan.md", PLAN)
        self.write("src/app.py", "def add(a, b):\n    return a + b\n")
        self.write(
            "tests/test_app.py",
            "from src.app import add\n\n\ndef test_add():\n    assert add(1, 2) == 3\n",
        )
        self.write("src/__init__.py", "")
        self.commit("init")

    def git(self, *args: str) -> str:
        result = subprocess.run(["git", *args], cwd=self.root, capture_output=True, text=True, check=True)
        return result.stdout.strip()

    def write(self, rel: str, text: str) -> Path:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def commit(self, message: str) -> str:
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)
        return self.head()

    def head(self) -> str:
        return self.git("rev-parse", "HEAD")

    @property
    def guard(self) -> Path:
        return self.root / ".git" / "ticket-guard"


@pytest.fixture
def git_repo(tmp_path, monkeypatch) -> GitRepo:
    repo = GitRepo(tmp_path / "work")
    monkeypatch.chdir(repo.root)
    monkeypatch.delenv("CLAUDE_PROJECT_DIR", raising=False)
    for name in ("CLAUDE_SESSION_ID", "CLAUDE_CODE_SESSION_ID"):  # a run inside Claude Code has one set
        monkeypatch.delenv(name, raising=False)
    return repo


# --- intake:testing-setup: safety guard and the integration layer's helper ---

LOCAL_HOSTS = frozenset({"127.0.0.1", "::1", "localhost"})
PYZ = Path(__file__).resolve().parents[2] / "plugin" / "runtime" / "guard.pyz"


def refuse_non_local(address: object) -> None:
    """Raise unless a socket address is a loopback host; an address of unknown shape counts as not local."""
    host = address[0] if isinstance(address, tuple) and address else None
    if host not in LOCAL_HOSTS:
        raise RuntimeError(f"BLOCKED by the intake safety guard: tests may only reach local hosts, not {address!r}")


@pytest.fixture(scope="session", autouse=True)
def safety_guard():
    """Fail closed on any network connection a test makes to a non-local host.

    shortcut: covers this Python process only, not the programs a test starts (git, a fake claude); upgrade to a
    network namespace if a test ever starts a real client.
    """
    import socket

    real = socket.socket.connect

    def connect(self, address):
        if self.family != getattr(socket, "AF_UNIX", None):
            refuse_non_local(address)
        return real(self, address)

    socket.socket.connect = connect
    yield
    socket.socket.connect = real


def guard_cli(*args: str, cwd: Path, stdin: str | None = None) -> subprocess.CompletedProcess[str]:
    """Run the shipped archive the way the hooks and commands do: a separate process, `guard <args>`."""
    import sys

    return subprocess.run([sys.executable, str(PYZ), *args], cwd=cwd, input=stdin, capture_output=True, text=True)


# --- rubric: the archive and the pinned real tools ---

RUBRIC_PYZ = PYZ.parent / "rubric.pyz"


def rubric_cli(*args: str, cwd: Path, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    """Run the shipped rubric archive as a separate process, the way a caller's shell line does."""
    import sys

    return subprocess.run([sys.executable, str(RUBRIC_PYZ), *args], cwd=cwd, env=env, capture_output=True, text=True)


# The two semgrep checks take most of a full `rubric check` (the registry's p/default, about 11 s); a test that reads
# no semgrep record leaves them out. The checks themselves are tested in test_rubric_security.py.
NO_SEMGREP = ("--skip", "static-security", "--skip", "security-warnings")


# The pinned analysis tools (scripts/install-rubric-tools.sh) come first on PATH, so a direct pytest run uses the pins
# as `make guard-test` does. A test whose tool is missing fails; none is skipped.
RUBRIC_TOOLS = Path(os.environ.get("RUBRIC_TOOLS") or Path.home() / ".cache" / "rubric-tools") / "bin"
os.environ["PATH"] = f"{RUBRIC_TOOLS}{os.pathsep}{os.environ.get('PATH', '')}"


@pytest.fixture(autouse=True)
def fresh_lookup(monkeypatch):
    """Reset rubric's tool lookup cache for every test, so a test that changes PATH sees its own lookup."""
    from rubric import result

    monkeypatch.setattr(result, "_found", {})


def commit_plan(spec: str) -> int:
    """What `guard commit-plan` did before v0.6.0: `rubric.plan.commit`, which `rubric block` and `run-batches` run."""
    from rubric import plan
    from rubric.errors import GuardError

    try:
        done = plan.commit(Path.cwd(), spec)
    except GuardError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print("committed the plan" if done else "nothing to commit: the plan is clean")
    return 0


def saved_patch(repo: GitRepo) -> Path:
    """The patch `rubric block` saved for ticket T1."""
    return repo.guard.parent / "rubric" / "blocked" / "T1.patch"


def assert_saved_patch_restores(repo: GitRepo, path: Path, work: bytes) -> None:
    """The saved patch applies cleanly and gives `path` back its blocked work."""
    applied = subprocess.run(["git", "apply", str(saved_patch(repo))], cwd=repo.root, capture_output=True)
    assert (applied.returncode, applied.stderr) == (0, b"")
    assert path.read_bytes() == work


@pytest.fixture
def finding_f1(git_repo):
    """`decide` refuses an id the spec does not hold: F1 in a committed rollup gives it one."""
    table = (
        "| ID | Tier | Suggested | Status | Claim |\n|---|---|---|---|---|\n| F1 | blocking | blocking | open | x |\n"
    )
    git_repo.write("docs/specs/todo/demo/review/rollup.md", table)
    git_repo.commit("review")


def decisions(repo: GitRepo) -> list[dict]:
    """The records in the shared decision store, oldest first."""
    store = repo.guard / "decisions.jsonl"
    return [json.loads(line) for line in store.read_text().splitlines()] if store.is_file() else []
