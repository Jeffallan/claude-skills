"""Entry point: `python3 guard.pyz <command> ...`, the v0.6.0 shim (`ticket_guard/cli.py`)."""

from __future__ import annotations

import sys

from ticket_guard import cli


def main(argv: list[str] | None = None) -> int:
    return cli.main(sys.argv[1:] if argv is None else argv)


if __name__ == "__main__":
    sys.exit(main())
