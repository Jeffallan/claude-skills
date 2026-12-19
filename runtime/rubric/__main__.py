"""Entry point: `python3 rubric.pyz <command> ...`. The archive stores this file as its own __main__.py."""

from __future__ import annotations

import argparse
import sys

from rubric import cli


class _Version(argparse.Action):
    """`--version`: print the plugin version and exit; plugin.json is read only when the flag is given."""

    def __call__(self, parser: argparse.ArgumentParser, *_: object) -> None:
        from rubric.errors import BadInput
        from rubric.gitutil import plugin_version

        try:
            version = plugin_version()
        except BadInput as exc:
            parser.exit(2, f"{exc}\n")
        print(version)
        parser.exit(0)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="rubric")
    parser.add_argument("--version", action=_Version, nargs=0, help="print the plugin version and exit")
    sub = parser.add_subparsers(dest="command", required=True)
    cli.add_parser(sub)
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    return cli.run(args)


if __name__ == "__main__":
    sys.exit(main())
