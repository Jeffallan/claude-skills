"""Smoke tests from intake:testing-setup: one per layer, proving the wiring before any real test."""

from __future__ import annotations

import socket

from conftest import guard_cli, refuse_non_local
import pytest


def test_unit_layer_imports_the_package():
    from ticket_guard import marker

    assert marker.MODES == ("attended", "goal")


def test_integration_layer_runs_the_shipped_archive_allowed_and_denied(git_repo):
    denied = guard_cli("marker", "status", cwd=git_repo.root)
    assert denied.returncode == 1 and "no marker" in denied.stderr
    allowed = guard_cli("marker", "start", "demo", "T1", cwd=git_repo.root)
    assert allowed.returncode == 0, allowed.stderr
    assert (git_repo.guard / "marker.json").is_file()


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
