"""Build the bundled guard: zip runtime/ticket_guard and its entry point into one runnable file.

`--check` fails when the files inside the committed plugin/runtime/guard.pyz no longer match the
source. It compares contents, not archive bytes: the compressed bytes depend on the machine's zlib.

Usage: python3 scripts/build-guard.py <runtime dir> <output .pyz> [--check]
"""

import io
from pathlib import Path
import sys
import zipfile

SHEBANG = b"#!/usr/bin/env python3\n"


def sources(src: Path) -> dict[str, bytes]:
    files = sorted(
        p for p in [src / "__main__.py", *(src / "ticket_guard").rglob("*.py")] if "__pycache__" not in p.parts
    )
    return {path.relative_to(src).as_posix(): path.read_bytes() for path in files}


def build(src: Path) -> bytes:
    buf = io.BytesIO()
    buf.write(SHEBANG)
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, data in sources(src).items():
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            zf.writestr(info, data)
    return buf.getvalue()


def current(src: Path, out: Path) -> bool:
    """Whether the archive at `out` starts with the shebang and holds exactly the source files."""
    if not out.is_file():
        return False
    data = out.read_bytes()
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            held = {name: zf.read(name) for name in zf.namelist()}
    except zipfile.BadZipFile:
        return False
    return data.startswith(SHEBANG) and held == sources(src)


def main(argv: list[str]) -> int:
    src, out = Path(argv[0]), Path(argv[1])
    if "--check" in argv[2:]:
        if current(src, out):
            print(f"{out} is current")
            return 0
        print(f"{out} is stale: run `make guard` and commit it", file=sys.stderr)
        return 1
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(build(src))
    out.chmod(0o755)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
