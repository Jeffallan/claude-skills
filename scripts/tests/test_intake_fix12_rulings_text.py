"""ir-fix12 owner rulings (2026-12-16) on what the adjudicator counts as a defect: misleading names and missing
features count, a role route needs a caller-role check and a last-holder guard, and a framework admin screen that
leaves out a field the app manages elsewhere is not a defect on that ground alone. ir-fix13 rulings (same day): a
migration right only if two id sequences match is a defect, and a lock on deleting finished records is intended."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ADJUDICATE = ROOT / "plugin/references/intake/procedures/adjudicate.md"


def _phase2() -> str:
    text = ADJUDICATE.read_text(encoding="utf-8")
    return text.split("### Phase 2: Decide", 1)[1].split("### Phase 3", 1)[0]


def test_misleading_names_and_missing_features_are_defects() -> None:
    defect = _phase2().split("2. **`intended`**", 1)[0]
    assert "a name that says the opposite of what the code does" in defect
    assert "a feature the app plainly needs and lacks" in defect


def test_role_routes_need_a_caller_check_and_a_last_holder_guard() -> None:
    text = _phase2()
    assert "**Role and active-flag changes.**" in text
    assert "a role above the caller's own" in text
    assert "the last holder of a role only one account holds" in text


def test_admin_screen_leaving_out_a_managed_field_is_not_a_defect() -> None:
    assert "**Framework admin screens.**" in _phase2()


def test_a_result_right_only_by_coincidence_is_a_defect() -> None:
    defect = _phase2().split("2. **`intended`**", 1)[0]
    assert "a result that is right today only because two separate rules happen to agree" in defect


def test_a_migration_right_only_if_id_sequences_match_is_a_defect() -> None:
    text = _phase2()
    assert "**Data migrations.**" in text
    assert "two id sequences happen to match" in text


def test_a_lock_on_deleting_finished_records_is_intended() -> None:
    text = _phase2()
    assert "**Locks on finished records.**" in text
    assert "a record nobody can ever correct is still a `defect`" in text
