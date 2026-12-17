"""The intake scorer names failing tests, keeps the suite output and can start the run's services first (2026-12-13)."""

from __future__ import annotations

from pathlib import Path


def test_a_failing_suite_names_its_failing_tests(tmp_path: Path) -> None:
    from eval_intake_run import suite_check

    (tmp_path / "out.txt").write_text(
        "FAILED tests/test_a.py::test_one - assert 1 == 2\n  \u2715 cart total rounds (3 ms)\n"
        "Tests: 1 failed, 40 passed, 41 total\n",
        encoding="utf-8",
    )
    cmd = "cat out.txt; exit 1"
    got, _ = suite_check(tmp_path, cmd)
    assert got["pass"] is False
    assert "tests/test_a.py::test_one" in got["detail"]
    assert "cart total rounds" in got["detail"]


def test_the_suite_output_is_kept_when_asked(tmp_path: Path) -> None:
    from eval_intake_run import suite_check

    log = tmp_path / "suite.txt"
    suite_check(tmp_path, "echo hello-suite", log=log)
    assert "hello-suite" in log.read_text(encoding="utf-8")


def test_a_setup_command_runs_before_the_suite(tmp_path: Path) -> None:
    from eval_intake_run import suite_check

    got, _ = suite_check(tmp_path, "test -f up.flag", setup="touch up.flag")
    assert got["pass"] is True, got


def test_a_failing_setup_fails_the_check_without_running_the_suite(tmp_path: Path) -> None:
    from eval_intake_run import suite_check

    got, _ = suite_check(tmp_path, "touch ran.flag", setup="exit 3")
    assert got["pass"] is False
    assert "setup" in got["detail"]
    assert not (tmp_path / "ran.flag").exists()
