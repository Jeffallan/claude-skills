"""The discovery scorer, run in process on the synthetic topic of scripts/test-eval-loop.sh, so its scoring counts
toward coverage (guard-removal-rv-6). The shell suite keeps the approve-outcome cases."""

from __future__ import annotations

import json
from pathlib import Path
import sys

DISCOVERY = "# Billing\n\n**Topic:** billing\n\n## Features\n\n| # | Item | Route | Feature Forge file |\n|---|------|-------|--------------------|\n| F1 | CSV export of invoices | Clear | - |\n| F2 | Plan upgrades | Feature Forge | plan-upgrades.md |\n| F3 | Tax rules per country | Research | - |\n\n## Blocking decisions\n\n| # | Decision | Options | Recommendation | Blocks |\n|---|----------|---------|----------------|--------|\n| D1 | Proration on upgrade | A) daily, B) none | A | P2 |\n\n## Proposed tickets\n\n| # | Title | Item | Depends on | Blocked by decisions |\n|---|-------|------|------------|----------------------|\n| P1 | Export invoices as CSV | F1 | - | - |\n| P2 | Upgrade a plan mid-cycle | F2 | - | D1 |\n\nCreated as ENG-1: P1"
SYNTHESIS = "# Billing: synthesis\n\n## Blocking decisions\n\n| # | Decision | Options | Recommendation | Blocks |\n|---|----------|---------|----------------|--------|\n| D2 | VAT registration threshold | A) per country, B) EU-wide | A | P4 |\n\n## Proposed tickets\n\n| # | Title | Item | Depends on | Blocked by decisions |\n|---|-------|------|------------|----------------------|\n| P4 | Tax rate table per country | F3 | - | D2 |\n\nCreated as ENG-2: P4"
GOLD = {
    "topic": "billing",
    "routes": {"csv export": "Clear", "plan upgrade": "Feature Forge", "tax rules": "Research"},
    "decisions": ["prorat", "VAT"],
    "tickets": ["export.*csv", "tax rate"],
}


def _topic(tmp_path: Path, discovery: str = DISCOVERY, synthesis: str = SYNTHESIS) -> Path:
    topic = tmp_path / "repo/docs/specs/todo/discovery/billing"
    topic.mkdir(parents=True)
    (topic / "discovery.md").write_text(discovery + "\n", encoding="utf-8")
    (topic / "synthesis.md").write_text(synthesis + "\n", encoding="utf-8")
    return tmp_path / "repo"


def _checks(tmp_path, capsys, monkeypatch, repo: Path, gold: dict) -> dict[str, bool | None]:
    from eval_discovery_run import main

    path = tmp_path / "gold.json"
    path.write_text(json.dumps(gold), encoding="utf-8")
    monkeypatch.setattr(
        sys, "argv", ["eval_discovery_run.py", "--repo", str(repo), "--topic", "billing", "--gold", str(path)]
    )
    main()
    d = json.loads(capsys.readouterr().out)
    return {c["id"]: (None if c.get("skipped") else c["pass"]) for c in d["checks"]}


def test_a_matching_run_passes_routing_decisions_and_tickets(tmp_path, capsys, monkeypatch):
    c = _checks(tmp_path, capsys, monkeypatch, _topic(tmp_path), GOLD)
    assert (c["routing"], c["blocking-decisions"], c["approved-tickets"]) == (True, True, True)


def test_a_wrong_run_fails_routing_decisions_and_tickets(tmp_path, capsys, monkeypatch):
    discovery = DISCOVERY.replace("| F3 | Tax rules per country | Research |", "| F3 | Tax rules per country | Clear |")
    discovery = discovery.replace("Created as ENG-1: P1", "")
    synthesis = SYNTHESIS.replace("| D2 | VAT registration threshold", "| D2 | Invoice numbering")
    c = _checks(tmp_path, capsys, monkeypatch, _topic(tmp_path, discovery, synthesis), GOLD)
    assert (c["routing"], c["blocking-decisions"], c["approved-tickets"]) == (False, False, False)


def test_a_gold_route_may_list_alternatives_but_must_match_one_whole(tmp_path, capsys, monkeypatch):
    repo = _topic(tmp_path)
    one_of = {"topic": "billing", "routes": {"plan upgrade": "Clear|Feature Forge"}, "decisions": [], "tickets": []}
    assert _checks(tmp_path, capsys, monkeypatch, repo, one_of)["routing"] is True
    part = {"topic": "billing", "routes": {"plan upgrade": "Clear|Feature"}, "decisions": [], "tickets": []}
    assert _checks(tmp_path, capsys, monkeypatch, repo, part)["routing"] is False
