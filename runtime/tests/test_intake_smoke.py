"""Smoke tests from intake:testing-setup: one per layer, proving the wiring before any real test."""

from __future__ import annotations

import socket

from conftest import refuse_non_local, rubric_cli
import pytest


def test_unit_layer_imports_the_package():
    from rubric import settings

    assert settings.CONFIG == ".claude/workflow-config.json"


def test_integration_layer_runs_the_shipped_archive_allowed_and_denied(git_repo):
    # the guard's marker commands were removed in v0.6.0 (guard-removal gr-4); rubric's archive takes the layer
    denied = rubric_cli("block", "T9", "why", "--spec", "demo", cwd=git_repo.root)
    assert denied.returncode == 1 and "no row in the Completion Status table" in denied.stderr
    allowed = rubric_cli("spec-index", cwd=git_repo.root)
    assert allowed.returncode == 0, allowed.stderr
    assert (git_repo.root / "docs/specs/INDEX.md").is_file()


def test_safety_guard_lets_a_loopback_connection_through():
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    with socket.socket() as client, pytest.raises(ConnectionRefusedError):
        client.connect(("127.0.0.1", port))  # nothing listens: the guard passed it on and the OS refused


@pytest.mark.parametrize("address", [("192.0.2.1", 443), ("endoflife.date", 443), ("api.github.com", 443), None])
def test_safety_guard_aborts_a_non_local_connection(address):
    with pytest.raises(RuntimeError, match="BLOCKED by the intake safety guard"):
        refuse_non_local(address)


def test_safety_guard_is_installed_on_real_sockets():
    with socket.socket() as client, pytest.raises(RuntimeError, match="BLOCKED by the intake safety guard"):
        client.connect(("192.0.2.1", 443))
