"""Build a bundled runtime archive: zip packages under runtime/ and an entry point into one runnable file.

`--check` fails when the files inside the committed archive no longer match the source. It compares
contents, not archive bytes: the compressed bytes depend on the machine's zlib.

`--entry` names the file, relative to the runtime dir, stored as the archive's __main__.py (default
__main__.py); `--package` names a package folder to bundle and repeats (default ticket_guard and rubric, which
ticket_guard imports).

Usage: python3 scripts/build-guard.py <runtime dir> <output .pyz> [--entry FILE] [--package NAME]... [--check]
"""

import argparse
import io
from pathlib import Path
import sys
import zipfile

SHEBANG = b"#!/usr/bin/env python3\n"
# guard.pyz: ticket_guard imports the shared core from rubric, so a guard built without it cannot start
DEFAULT_PACKAGES = ("ticket_guard", "rubric")


def sources(src: Path, entry: str = "__main__.py", packages: tuple[str, ...] = DEFAULT_PACKAGES) -> dict[str, bytes]:
    files = sorted(p for pkg in packages for p in (src / pkg).rglob("*.py") if "__pycache__" not in p.parts)
    return {"__main__.py": (src / entry).read_bytes()} | {
        path.relative_to(src).as_posix(): path.read_bytes() for path in files
    }


def build(src: Path, entry: str = "__main__.py", packages: tuple[str, ...] = DEFAULT_PACKAGES) -> bytes:
    buf = io.BytesIO()
    buf.write(SHEBANG)
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, data in sorted(sources(src, entry, packages).items()):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            zf.writestr(info, data)
    return buf.getvalue()


def current(src: Path, out: Path, entry: str = "__main__.py", packages: tuple[str, ...] = DEFAULT_PACKAGES) -> bool:
    """Whether the archive at `out` starts with the shebang and holds exactly the source files."""
    if not out.is_file():
        return False
    data = out.read_bytes()
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            held = {name: zf.read(name) for name in zf.namelist()}
    except zipfile.BadZipFile:
        return False
    return data.startswith(SHEBANG) and held == sources(src, entry, packages)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="build-guard.py")
    parser.add_argument("src", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--entry", default="__main__.py")
    parser.add_argument("--package", action="append", dest="packages")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    src, out, entry, packages = args.src, args.out, args.entry, tuple(args.packages or DEFAULT_PACKAGES)
    if args.check:
        if current(src, out, entry, packages):
            print(f"{out} is current")
            return 0
        print(f"{out} is stale: run `make guard` and commit it", file=sys.stderr)
        return 1
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(build(src, entry, packages))
    out.chmod(0o755)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
