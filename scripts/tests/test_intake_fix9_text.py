"""ir-fix9 procedure rules (owner, 2026-12-14): writers lint their docs, one behaviour per observation, intent covers
every behaviour, claimed controls get probed, and the self-check names ir-fix8's slips."""

from __future__ import annotations

import json
from pathlib import Path
import re

import pytest

ROOT = Path(__file__).resolve().parents[2]
INTAKE = ROOT / "plugin/references/intake"


def _read(rel: str) -> str:
    return (INTAKE / rel).read_text(encoding="utf-8")


def test_writers_lint_with_the_gates_own_default_config() -> None:
    src = (ROOT / "runtime/rubric/docgate.py").read_text(encoding="utf-8")
    default = json.loads(re.search(r"DEFAULT_LINT_CONFIG = '(.*?)\\n'", src).group(1))
    rules = _read("rules.md")
    assert "markdownlint-cli2" in rules
    assert json.dumps(default) in rules


def test_one_behaviour_per_observation() -> None:
    assert "one behaviour per observation" in _read("observations.md")


def test_intent_must_cover_every_behaviour() -> None:
    assert "covers every behaviour" in _read("procedures/adjudicate.md")


@pytest.mark.parametrize("item", ["testing-owasp", "testing-authorization"])
def test_claimed_controls_are_probed(item: str) -> None:
    text = _read(f"procedures/{item}.md")
    assert "**Claimed controls.**" in text
    assert "contradicts" in text


@pytest.mark.parametrize("item", ["testing-features", "testing-authorization", "testing-owasp", "testing-user-flows"])
def test_self_check_names_the_issue_number_slip(item: str) -> None:
    assert "never holds a number in parentheses" in _read(f"procedures/{item}.md")
