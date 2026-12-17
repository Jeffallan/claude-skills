"""`build-guard.py --check` compares what the archive holds, not its compressed bytes."""

import importlib.util
import io
from pathlib import Path
import zipfile

spec = importlib.util.spec_from_file_location("build_guard", Path(__file__).parents[1] / "build-guard.py")
assert spec and spec.loader
build_guard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build_guard)


def _source(tmp_path: Path) -> Path:
    src = tmp_path / "runtime"
    (src / "ticket_guard").mkdir(parents=True)
    (src / "__main__.py").write_text("print('hi')\n" * 50)
    (src / "ticket_guard" / "a.py").write_text("x = 1\n" * 50)
    return src


def _recompress(data: bytes, level: int) -> bytes:
    """The same archive as another zlib would write it: same entries, different compressed bytes."""
    shebang, _, body = data.partition(b"\n")
    buf = io.BytesIO()
    buf.write(shebang + b"\n")
    with (
        zipfile.ZipFile(io.BytesIO(body)) as old,
        zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED, compresslevel=level) as new,
    ):
        for info in old.infolist():
            new.writestr(info, old.read(info), compresslevel=level)
    return buf.getvalue()


def test_check_passes_an_archive_compressed_differently(tmp_path):
    src, out = _source(tmp_path), tmp_path / "guard.pyz"
    other = _recompress(build_guard.build(src), 1)
    assert other != build_guard.build(src)
    out.write_bytes(other)
    assert build_guard.main([str(src), str(out), "--check"]) == 0


def test_check_fails_when_a_source_file_changed(tmp_path):
    src, out = _source(tmp_path), tmp_path / "guard.pyz"
    out.write_bytes(build_guard.build(src))
    (src / "ticket_guard" / "a.py").write_text("x = 2\n")
    assert build_guard.main([str(src), str(out), "--check"]) == 1


def test_check_fails_on_an_extra_or_missing_file(tmp_path):
    src, out = _source(tmp_path), tmp_path / "guard.pyz"
    out.write_bytes(build_guard.build(src))
    (src / "ticket_guard" / "b.py").write_text("y = 1\n")
    assert build_guard.main([str(src), str(out), "--check"]) == 1
    (src / "ticket_guard" / "b.py").unlink()
    (src / "ticket_guard" / "a.py").unlink()
    assert build_guard.main([str(src), str(out), "--check"]) == 1


def test_check_fails_on_a_file_that_is_not_an_archive(tmp_path):
    src, out = _source(tmp_path), tmp_path / "guard.pyz"
    out.write_bytes(b"#!/usr/bin/env python3\nnot a zip")
    assert build_guard.main([str(src), str(out), "--check"]) == 1
