"""Entry point: `python3 rubric.pyz <command> ...`. The archive stores this file as its own __main__.py."""

from __future__ import annotations

import argparse
import sys

from rubric import cli


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="rubric")
    sub = parser.add_subparsers(dest="command", required=True)
    cli.add_parser(sub)
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    return cli.run(args)


if __name__ == "__main__":
    sys.exit(main())
