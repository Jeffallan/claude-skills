"""Adversarial probes of the guard by OWASP Top 10 (2025) category (intake:testing-owasp).

Access control itself (A01) is the matrix in test_intake_authorization.py. These are the cases a matrix cell
cannot hold. A test where the defense holds asserts the specific refusal. Inputs come from the fixtures below.
"""

from __future__ import annotations

import json

from conftest import guard_cli
import pytest


def _start(repo, ticket: str = "T1", mode: str = "goal"):
    return guard_cli("marker", "start", "demo", ticket, "--mode", mode, cwd=repo.root)


# --- A05 injection: the command a caller hands to `guard run` ---


# --- A06 insecure design: the project's invariants attacked directly ---


def _red(repo) -> None:
    assert _start(repo).returncode == 0
    repo.write("tests/test_app.py", "from src.app import add\n\n\ndef test_add():\n    assert add(1, 2) == 4\n")
    red = guard_cli("run", "red", "--", "python3 -m pytest -q tests -p no:cacheprovider", cwd=repo.root)
    assert red.returncode == 0, red.stdout + red.stderr


# --- A08 integrity: data the guard reads back from the committed tree ---


@pytest.mark.parametrize(
    "record",
    [{"row": "F1", "status": "approved-by-nobody"}, {"row": "", "status": "wontfix"}, {"status": "accepted"}],
    ids=["unknown-status", "empty-row", "no-row"],
)
def test_A08_import_refuses_a_file_holding_a_record_that_is_not_a_decision_and_appends_nothing(git_repo, record):
    good = {"row": "F2", "status": "wontfix", "spec": "demo", "at": "2026-01-01T00:00:00+00:00"}
    lines = "".join(json.dumps(r) + "\n" for r in (good, record))
    git_repo.write("docs/specs/todo/demo/review/decisions.jsonl", lines)
    result = guard_cli("decisions", "import", "demo", cwd=git_repo.root)
    assert result.returncode == 1
    assert "holds a record that is not an owner decision" in result.stderr
    assert not (git_repo.guard / "decisions.jsonl").exists()


# --- A09 logging: the events that change what the guard enforces leave a record ---


# --- A10 exceptional conditions: what a hook does when it cannot decide ---
