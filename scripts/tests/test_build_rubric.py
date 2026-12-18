"""`build-rubric.py --entry --package` chooses what the archive holds; the defaults build rubric.pyz."""

import importlib.util
import io
from pathlib import Path
import zipfile

ROOT = Path(__file__).parents[2]
spec = importlib.util.spec_from_file_location("build_rubric", ROOT / "scripts" / "build-rubric.py")
assert spec and spec.loader
build_rubric = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build_rubric)


def _source(tmp_path: Path) -> Path:
    src = tmp_path / "runtime"
    for pkg in ("other", "rubric"):
        (src / pkg).mkdir(parents=True)
        (src / pkg / "a.py").write_text(f"name = {pkg!r}\n")
    (src / "__main__.py").write_text("print('other')\n")
    (src / "rubric" / "__main__.py").write_text("print('rubric')\n")
    return src


def _names(data: bytes) -> dict[str, bytes]:
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        return {name: zf.read(name) for name in zf.namelist()}


def test_entry_and_packages_choose_what_the_archive_holds(tmp_path):
    src = _source(tmp_path)
    held = _names(build_rubric.build(src))
    assert held == {
        "__main__.py": b"print('rubric')\n",
        "rubric/__main__.py": b"print('rubric')\n",
        "rubric/a.py": b"name = 'rubric'\n",
    }
    both = _names(build_rubric.build(src, "__main__.py", ("other", "rubric")))
    assert set(both) == {"__main__.py", "other/a.py", "rubric/a.py", "rubric/__main__.py"}


def test_check_uses_the_same_entry_and_packages(tmp_path):
    src, out = _source(tmp_path), tmp_path / "other.pyz"
    flags = ["--entry", "__main__.py", "--package", "other"]
    assert build_rubric.main([str(src), str(out), *flags]) == 0
    assert build_rubric.main([str(src), str(out), *flags, "--check"]) == 0
    assert build_rubric.main([str(src), str(out), "--check"]) == 1  # the defaults describe rubric.pyz, not this


def test_the_default_build_is_a_rubric_that_starts(tmp_path):
    import subprocess
    import sys

    out = tmp_path / "rubric.pyz"
    out.write_bytes(build_rubric.build(ROOT / "runtime"))
    proc = subprocess.run([sys.executable, str(out), "tally", "--help"], capture_output=True, text=True, check=False)
    assert proc.returncode == 0, proc.stderr
    assert "usage" in proc.stdout
