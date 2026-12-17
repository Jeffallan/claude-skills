"""`build-guard.py --entry --package` builds rubric.pyz beside guard.pyz; the defaults keep guard.pyz as it was."""

import importlib.util
import io
from pathlib import Path
import zipfile

ROOT = Path(__file__).parents[2]
spec = importlib.util.spec_from_file_location("build_guard", ROOT / "scripts" / "build-guard.py")
assert spec and spec.loader
build_guard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build_guard)


def _source(tmp_path: Path) -> Path:
    src = tmp_path / "runtime"
    for pkg in ("ticket_guard", "rubric"):
        (src / pkg).mkdir(parents=True)
        (src / pkg / "a.py").write_text(f"name = {pkg!r}\n")
    (src / "__main__.py").write_text("print('guard')\n")
    (src / "rubric" / "__main__.py").write_text("print('rubric')\n")
    return src


def _names(data: bytes) -> dict[str, bytes]:
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        return {name: zf.read(name) for name in zf.namelist()}


def test_entry_and_packages_choose_what_the_archive_holds(tmp_path):
    src = _source(tmp_path)
    held = _names(build_guard.build(src, "rubric/__main__.py", ("rubric",)))
    assert held == {
        "__main__.py": b"print('rubric')\n",
        "rubric/__main__.py": b"print('rubric')\n",
        "rubric/a.py": b"name = 'rubric'\n",
    }
    both = _names(build_guard.build(src, "__main__.py", ("ticket_guard", "rubric")))
    assert set(both) == {"__main__.py", "ticket_guard/a.py", "rubric/a.py", "rubric/__main__.py"}


def test_check_uses_the_same_entry_and_packages(tmp_path):
    src, out = _source(tmp_path), tmp_path / "rubric.pyz"
    flags = ["--entry", "rubric/__main__.py", "--package", "rubric"]
    assert build_guard.main([str(src), str(out), *flags]) == 0
    assert build_guard.main([str(src), str(out), *flags, "--check"]) == 0
    assert build_guard.main([str(src), str(out), "--check"]) == 1  # the defaults describe guard.pyz, not this


def test_the_default_build_is_a_guard_that_starts(tmp_path):
    """ticket_guard imports the moved core from rubric, so the defaults must bundle both (review F30)."""
    import subprocess
    import sys

    out = tmp_path / "guard.pyz"
    out.write_bytes(build_guard.build(ROOT / "runtime"))
    proc = subprocess.run([sys.executable, str(out), "tally", "--help"], capture_output=True, text=True, check=False)
    assert proc.returncode == 0, proc.stderr
    assert "usage" in proc.stdout
