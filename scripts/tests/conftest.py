"""Session setup for the script tests: the import path and the intake safety guard (intake:testing-setup)."""

from collections.abc import Iterator
from pathlib import Path
import socket
import sys
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

LOCAL_HOSTS = frozenset({"127.0.0.1", "::1", "localhost"})


def refuse_non_local(host: object) -> None:
    """Raise unless `host` is a loopback name or address; anything else, None included, counts as not local."""
    if host not in LOCAL_HOSTS:
        raise RuntimeError(f"BLOCKED by the intake safety guard: tests may only reach local hosts, not {host!r}")


@pytest.fixture(scope="session", autouse=True)
def safety_guard() -> Iterator[None]:
    """Fail closed before a test resolves or connects to a non-local host (endoflife.date included)."""
    real_connect, real_lookup = socket.socket.connect, socket.getaddrinfo

    def connect(self: socket.socket, address: Any) -> None:
        if self.family != getattr(socket, "AF_UNIX", None):
            refuse_non_local(address[0] if isinstance(address, tuple) and address else None)
        return real_connect(self, address)

    def lookup(host: Any, *args: Any, **kwargs: Any) -> Any:
        refuse_non_local(host)
        return real_lookup(host, *args, **kwargs)

    socket.socket.connect = connect  # type: ignore[method-assign]
    socket.getaddrinfo = lookup
    yield
    socket.socket.connect = real_connect  # type: ignore[method-assign]
    socket.getaddrinfo = real_lookup
