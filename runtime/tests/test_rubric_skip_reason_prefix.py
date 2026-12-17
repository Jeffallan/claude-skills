"""A Python skip reason written as an f-string or raw string is an exempt n/a: or BLOCKED: reason, as a plain one is."""

from __future__ import annotations

from tests.conftest import GitRepo

MATRIX = """import pytest

NOT_APPLICABLE = {"OP-001": "no route"}


def run_row(op_id, label):
    if label == "n/a":
        pytest.skip(f"n/a: {NOT_APPLICABLE[op_id]}")
    assert op_id


def test_matrix():
    run_row("OP-001", "n/a")


def test_direct():
    pytest.skip(f"n/a: {NOT_APPLICABLE['OP-001']}")


def test_raw():
    pytest.skip(rf"n/a: no caller \\d")


def test_plain():
    pytest.skip("n/a: no route")


def test_bare():
    pytest.skip("later")
"""

BLOCKED = """import pytest

reason = f"BLOCKED: no {BROWSER}"


def test_flows():
    pytest.skip(reason)
"""


def _check(git_repo: GitRepo, rel: str, text: str) -> dict:
    from rubric import intake

    base = git_repo.head()
    git_repo.write(rel, text)
    git_repo.commit("intake tests")
    return intake.bug_tests_check(git_repo.root, base, set(), [])


def test_prefixed_n_a_reasons_are_exempt_and_a_bare_skip_is_not(git_repo: GitRepo) -> None:
    got = _check(git_repo, "tests/test_matrix.py", MATRIX)
    assert got["detail"].startswith("no finding id: ['tests/test_matrix.py:29']"), got["detail"]
    for line in (8, 17, 21, 25):  # the helper's skip, an f-string, a raw string and a plain string
        assert f"tests/test_matrix.py:{line}'" in got["detail"].split(";", 2)[2], got["detail"]


def test_an_f_string_blocked_key_is_listed_as_blocked(git_repo: GitRepo) -> None:
    got = _check(git_repo, "tests/test_flows.py", BLOCKED)
    assert got["pass"], got["detail"]
    assert "blocked (BLOCKED: no {BROWSER}): ['tests/test_flows.py:7']" in got["detail"], got["detail"]
