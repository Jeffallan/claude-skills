"""Characterization tests from intake:testing-features for the maintainer scripts.

Each test pins what the code does today.
"""

from datetime import date
from email.message import Message
import importlib.util
import io
import json
from pathlib import Path
from typing import Any
import urllib.error

import eol_check
import pytest
import skill_baselines

ROOT = Path(__file__).resolve().parents[2]
TODAY = date(2026, 1, 1)


def _http_error(code: int, retry_after: str | None = None) -> urllib.error.HTTPError:
    headers = Message()
    if retry_after is not None:
        headers["Retry-After"] = retry_after
    return urllib.error.HTTPError("https://example.invalid", code, "x", headers, None)


# --- eol_check ---


@pytest.mark.parametrize(
    ("retry_after", "seconds"),
    [(None, 30.0), ("soon", 30.0), ("5", 5.0), ("500", 120.0), ("-3", 0.0), ("Wed, 21 Oct 2026 07:28:00 GMT", 30.0)],
)
def test_retry_wait_comes_from_the_header_and_is_clamped(retry_after: str | None, seconds: float) -> None:
    assert eol_check._retry_after_seconds(_http_error(429, retry_after)) == seconds


def test_fetch_returns_none_for_an_unknown_product(monkeypatch: pytest.MonkeyPatch) -> None:
    def urlopen(req: Any, timeout: int) -> Any:
        raise _http_error(404)

    monkeypatch.setattr(eol_check.urllib.request, "urlopen", urlopen)
    assert eol_check.fetch_releases("nope") is None


def test_fetch_quotes_the_slug_and_retries_once_after_a_429(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[str] = []
    slept: list[float] = []

    def urlopen(req: Any, timeout: int) -> Any:
        calls.append(req.full_url)
        if len(calls) == 1:
            raise _http_error(429, "7")
        return io.BytesIO(json.dumps({"result": {"releases": [{"name": "1"}]}}).encode())

    monkeypatch.setattr(eol_check.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(eol_check.time, "sleep", slept.append)
    assert eol_check.fetch_releases("a/b c") == [{"name": "1"}]
    assert calls == [f"{eol_check.API_BASE}/a%2Fb%20c"] * 2
    assert slept == [7.0]


def test_fetch_raises_other_http_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    def urlopen(req: Any, timeout: int) -> Any:
        raise _http_error(500)

    monkeypatch.setattr(eol_check.urllib.request, "urlopen", urlopen)
    with pytest.raises(urllib.error.HTTPError) as caught:
        eol_check.fetch_releases("python")
    assert caught.value.code == 500


def test_report_header_always_prints_the_default_window() -> None:
    results = eol_check.check([], {}, TODAY, window_days=10)
    assert f"warning window: {eol_check.WINDOW_DAYS} days" in eol_check.render_report(results, TODAY)


def test_main_returns_1_when_an_input_is_not_json(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    bad = tmp_path / "pairs.json"
    bad.write_text("{not json", encoding="utf-8")
    assert eol_check.main(["--input", str(bad), "--slugs", str(bad)]) == 1
    assert "error reading input" in capsys.readouterr().err


# --- skill_baselines ---


@pytest.mark.parametrize(
    ("raw", "pairs"),
    [
        ('"React 19, Next.js 15"', [("React", "19"), ("Next.js", "15")]),
        ("'Spring Boot 3.4'", [("Spring Boot", "3.4")]),
        ("Kubernetes", [("Kubernetes", "")]),
        ("Go 1.23, , ", [("Go", "1.23")]),
        ("", []),
    ],
)
def test_baseline_value_splits_on_commas_and_takes_the_last_word_as_the_version(
    raw: str, pairs: list[tuple[str, str]]
) -> None:
    assert skill_baselines._parse_baseline_value(raw) == pairs


def test_frontmatter_is_empty_when_missing_or_never_closed() -> None:
    assert skill_baselines._extract_frontmatter("# Title\n") == []
    assert skill_baselines._extract_frontmatter("---\nname: x\n") == []
    assert skill_baselines._extract_frontmatter("---\nname: x\n---\nbody\n") == ["name: x"]


def test_only_the_first_baseline_line_of_a_skill_is_read(tmp_path: Path) -> None:
    skill = tmp_path / "demo" / "SKILL.md"
    skill.parent.mkdir()
    skill.write_text("---\nmetadata:\n  baseline: A 1\n  baseline: B 2\n---\n", encoding="utf-8")
    assert skill_baselines.read_baselines(tmp_path) == [{"source": "demo", "product": "A", "version": "1"}]


# --- build-rubric ---


def _build_rubric() -> Any:
    spec = importlib.util.spec_from_file_location("build_rubric", ROOT / "scripts" / "build-rubric.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _runtime_copy(tmp_path: Path) -> Path:
    src = tmp_path / "runtime"
    (src / "rubric" / "__pycache__").mkdir(parents=True)
    (src / "rubric" / "__main__.py").write_text("print('hi')\n", encoding="utf-8")
    (src / "rubric" / "a.py").write_text("A = 1\n", encoding="utf-8")
    (src / "rubric" / "__pycache__" / "a.py").write_text("stale\n", encoding="utf-8")
    return src


def test_rubric_archive_is_reproducible_and_leaves_out_caches(tmp_path: Path) -> None:
    build_rubric = _build_rubric()
    src = _runtime_copy(tmp_path)
    first = build_rubric.build(src)
    assert first == build_rubric.build(src)
    assert first.startswith(b"#!/usr/bin/env python3\n")
    assert b"__pycache__" not in first


def test_rubric_check_passes_on_a_fresh_archive_and_fails_after_any_source_change(tmp_path: Path) -> None:
    build_rubric = _build_rubric()
    src, out = _runtime_copy(tmp_path), tmp_path / "out" / "rubric.pyz"
    assert build_rubric.main([str(src), str(out), "--check"]) == 1  # no archive yet
    assert build_rubric.main([str(src), str(out)]) == 0
    assert build_rubric.main([str(src), str(out), "--check"]) == 0
    (src / "rubric" / "a.py").write_text("A = 1  # a comment is a change too\n", encoding="utf-8")
    assert build_rubric.main([str(src), str(out), "--check"]) == 1
