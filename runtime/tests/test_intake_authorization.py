"""The access matrix of docs/security/authorization.md as tests (intake:testing-authorization).

Every row runs the shipped archive as a separate process, the way a caller does, and then re-reads the guard's
files. Row ids are `<operation id>-<principal column>`, so a row is found from its matrix cell and the reverse.
A row for a finding that has since been fixed is a plain regression test and names the finding id.
"""

from __future__ import annotations

from conftest import decisions, guard_cli
import pytest

# The operation inventory of docs/architecture/api-reference.md: subcommand path -> operation id.


# --- principals: the state of the marker when the caller runs a command ---


def _enter(repo, principal: str) -> None:
    if principal != "anonymous":
        started = guard_cli("marker", "start", "demo", "T1", "--mode", principal, cwd=repo.root)
        assert started.returncode == 0, started.stderr


# `decide` refuses an id the spec does not hold, so every test here starts with F1 in the committed rollup
pytestmark = pytest.mark.usefixtures("finding_f1")


DECIDE = ["decide", "F1", "wontfix", "--spec", "demo"]

# (row id, command, exit code, text expected in stdout or stderr, stored effect to re-read afterwards)


def test_OP_009_anonymous_and_attended_import_what_was_exported(git_repo):
    assert guard_cli(*DECIDE, cwd=git_repo.root).returncode == 0
    assert guard_cli("decisions", "export", "demo", cwd=git_repo.root).returncode == 0
    git_repo.commit("export the decisions")
    (git_repo.guard / "decisions.jsonl").unlink()  # another clone: the export is there, the store is empty
    _enter(git_repo, "attended")
    result = guard_cli("decisions", "import", "demo", cwd=git_repo.root)
    assert result.returncode == 0 and "imported 1 into" in result.stdout
    assert [d["imported_from"].endswith("review/decisions.jsonl") for d in decisions(git_repo)] == [True]


# --- OP-004: what counts as RED (INV-7) ---


# --- EVENT rows: the session that claimed the marker, and any other session ---
