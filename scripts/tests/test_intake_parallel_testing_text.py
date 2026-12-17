"""The testing batch runs in parallel on a harness testing-setup makes parallel-safe (owner, 2026-12-12)."""

from __future__ import annotations

from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[2] / "plugin"


def _intake_section(heading: str, until: str) -> str:
    text = (PLUGIN / "commands/intake.md").read_text(encoding="utf-8")
    return text.split(heading, 1)[1].split(until, 1)[0]


def test_testing_setup_makes_the_harness_parallel_safe() -> None:
    setup = (PLUGIN / "references/intake/procedures/testing-setup.md").read_text(encoding="utf-8")
    assert "INTAKE_TEST_RUN" in setup
    assert "Parallel-safe:" in setup


def test_each_testing_writer_gets_its_own_lane_and_no_full_suite() -> None:
    batch = _intake_section("### Parallel testing writers", "### The brief")
    assert "INTAKE_TEST_RUN=<item>" in batch
    assert "never the whole suite" in batch


def test_serial_fallback_covers_only_the_writers_that_share_the_resource() -> None:
    batch = _intake_section("### Parallel testing writers", "### The brief")
    assert "only the writers that share it" in batch
    assert "Run them serially instead when two test runs can't share this machine" not in batch


def test_wave_merge_drops_duplicate_findings_before_assigning_ids() -> None:
    waves = _intake_section("### Waves", "### The W1 fact-pass brief")
    assert "same location and claim" in waves
