"""Smoke tests from intake:testing-setup for the script tests and the site's end-to-end layer."""

import socket

from conftest import refuse_non_local
import eol_check
import pytest


def test_unit_layer_imports_the_scripts():
    assert eol_check.WINDOW_DAYS == 90


def test_safety_guard_passes_local_targets():
    for host in ("127.0.0.1", "::1", "localhost"):
        refuse_non_local(host)
    assert socket.getaddrinfo("127.0.0.1", 80)


@pytest.mark.parametrize("host", ["endoflife.date", "api.github.com", "192.0.2.1", None])
def test_safety_guard_aborts_a_non_local_target(host):
    with pytest.raises(RuntimeError, match="BLOCKED by the intake safety guard"):
        refuse_non_local(host)


def test_safety_guard_stops_the_real_endoflife_fetch_before_the_name_lookup():
    with pytest.raises(RuntimeError, match="BLOCKED by the intake safety guard"):
        eol_check.fetch_releases("python")


@pytest.mark.skip(
    reason="BLOCKED: no browser driver or site/node_modules installed in this run; the docs site was not built"
)
def test_e2e_layer_home_page_loads():
    raise AssertionError("scaffold only: load /claude-skills/ in a browser and assert the hero renders")
