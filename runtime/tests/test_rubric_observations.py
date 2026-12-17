"""The observe-then-judge commands (references/intake/observations.md): real git, in-process `rubric` runs."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from tests.conftest import GitRepo

OBS = "docs/intake-observations"
DOC = "docs/domain/features.md"
SLUG = "domain__features"
TRACKER = "docs/intake-findings.md"
SKELETON = """# Intake Findings

Issues found while running intake on 2026-12-13, at intake/demo abc1234.

**Status values:** `open` (default), `ticketed: <ref>`, `accepted-risk`, `fixed`, `invalid`.

## Summary

| ID | Finding | Severity | Area | Status | Surfaced by |
|----|---------|----------|------|--------|-------------|

## Open questions

| # | Command | Question | Draft decision |
|---|---------|----------|----------------|

## Findings

## Test coverage

| ID | Characterization test | Intended-behavior test |
|----|-----------------------|------------------------|
"""
FEATURES = """---
command: intake:document-features
verified: abc1234
sources: [src/club/loans.py]
related: []
---

# Features

Members borrow books through `src/club/loans.py::lend`, and the fee comes from `src/club/fees.py::late_fee`.

## Gotchas for implementers

<!-- gotchas:begin -->
<!-- gotchas:end -->

## Accuracy audit

Checked.
"""


def obs(n: int, slug: str = SLUG, doc: str = DOC, **extra) -> dict:
    """One valid observation: a book-club loan behaviour."""
    item = {
        "id": f"{slug}-{n}",
        "doc": doc,
        "where": "src/club/loans.py::lend",
        "does": "lends a book that another member already holds",
        "reach": "any member, POST /api/loans/",
        "evidence": [{"kind": "code", "ref": "src/club/loans.py:10-20", "outcome": "no check for an open loan"}],
        "intent": [],
    }
    item.update(extra)
    return item


def defect(oid: str, **extra) -> dict:
    item = {
        "id": oid,
        "verdict": "defect",
        "title": "A book can be lent twice",
        "severity": "Medium",
        "area": "loans",
        "row": "Medium, counts go wrong but can be corrected",
        "impact": "two members expect the same copy",
        "recommendation": "refuse a loan on a book already lent",
        "confidence": "suspected",
        "test_needed": {"layer": "integration", "item": "testing-features", "assert": "a second loan answers 409"},
    }
    item.update(extra)
    return item


def put(repo: GitRepo, rel: str, data) -> None:
    repo.write(rel, json.dumps(data, indent=2) + "\n")


def read(repo: GitRepo, rel: str):
    return json.loads((repo.root / rel).read_text(encoding="utf-8"))


def text(repo: GitRepo, rel: str) -> str:
    return (repo.root / rel).read_text(encoding="utf-8")


def rubric(capsys, *args: str) -> tuple[int, str]:
    from rubric.__main__ import main

    code = main(list(args))
    got = capsys.readouterr()
    return code, got.out + got.err


@pytest.fixture
def club(git_repo: GitRepo) -> GitRepo:
    """A repo with the tracker skeleton, the features doc and one fee observation beside the loan one."""
    git_repo.write(TRACKER, SKELETON)
    git_repo.write(DOC, FEATURES)
    fee = obs(2, where="src/club/fees.py::late_fee", does="charges the late fee per day, capped at ten days")
    put(git_repo, f"{OBS}/{SLUG}.json", [obs(1, hint="a held book should not lend again", surprise=True), fee])
    return git_repo


# --- rubric intake-observations ---


def test_valid_observations_pass(club: GitRepo, capsys) -> None:
    code, out = rubric(capsys, "intake-observations")
    assert code == 0, out


def test_a_missing_field_and_empty_evidence_are_named(club: GitRepo, capsys) -> None:
    bad = obs(1, evidence=[])
    del bad["reach"]
    put(club, f"{OBS}/{SLUG}.json", [bad])
    code, out = rubric(capsys, "intake-observations", SLUG)
    assert code == 1, out
    assert f"{SLUG}-1: missing reach" in out and f"{SLUG}-1: evidence needs at least one item" in out, out


def test_a_bad_kind_an_unknown_field_and_a_wrong_slug_are_named(club: GitRepo, capsys) -> None:
    bad = obs(1, surprize=True, intent=[{"kind": "default", "ref": "django", "outcome": "the library does it"}])
    put(club, f"{OBS}/{SLUG}.json", [bad, obs(2, slug="glossary")])
    code, out = rubric(capsys, "intake-observations")
    assert code == 1, out
    assert "unknown field surprize" in out and "intent[0] kind default" in out, out
    assert "glossary-2: id must be domain__features-<n>" in out, out


def test_a_repeated_id_fails(club: GitRepo, capsys) -> None:
    put(club, f"{OBS}/{SLUG}.json", [obs(1), obs(1)])
    code, out = rubric(capsys, "intake-observations")
    assert code == 1 and f"{SLUG}-1: id repeated" in out, out


def test_a_file_that_wont_parse_fails(club: GitRepo, capsys) -> None:
    club.write(f"{OBS}/{SLUG}.json", "[{")
    code, out = rubric(capsys, "intake-observations")
    assert code == 1 and f"{OBS}/{SLUG}.json: not JSON" in out, out


def test_an_uncited_symbol_is_listed_and_does_not_fail(club: GitRepo, capsys) -> None:
    put(club, f"{OBS}/{SLUG}.json", [obs(1)])
    code, out = rubric(capsys, "intake-observations")
    assert code == 0, out
    assert f"flag-only: {DOC}: `src/club/fees.py::late_fee` is in no observation" in out, out
    assert "loans.py::lend" not in out, out


def test_an_evidence_ref_covers_a_citation(club: GitRepo, capsys) -> None:
    ref = {"kind": "code", "ref": "src/club/fees.py::late_fee", "outcome": "reads the setting"}
    put(club, f"{OBS}/{SLUG}.json", [obs(1, evidence=[ref])])
    code, out = rubric(capsys, "intake-observations")
    assert code == 0 and "flag-only" not in out, out


def test_an_unknown_slug_or_no_folder_is_bad_input(club: GitRepo, capsys) -> None:
    assert rubric(capsys, "intake-observations", "nothing__here")[0] == 2
    (club.root / OBS / f"{SLUG}.json").unlink()
    (club.root / OBS).rmdir()
    assert rubric(capsys, "intake-observations")[0] == 2


# --- rubric intake-verdicts ---


def verdicts(repo: GitRepo, *items: dict, slug: str = SLUG) -> None:
    put(repo, f"{OBS}/{slug}.verdicts.json", list(items))


def intended(oid: str) -> dict:
    return {"id": oid, "verdict": "intended", "reason": "the fee setting names ten days"}


def test_complete_verdicts_pass(club: GitRepo, capsys) -> None:
    verdicts(club, defect(f"{SLUG}-1"), intended(f"{SLUG}-2"))
    code, out = rubric(capsys, "intake-verdicts", SLUG)
    assert code == 0, out


def test_a_missing_and_an_extra_verdict_fail(club: GitRepo, capsys) -> None:
    verdicts(club, defect(f"{SLUG}-1"), intended(f"{SLUG}-9"))
    code, out = rubric(capsys, "intake-verdicts")
    assert code == 1, out
    assert f"{SLUG}-2: no verdict" in out and f"{SLUG}-9: no such observation" in out, out


def test_no_verdict_file_fails(club: GitRepo, capsys) -> None:
    code, out = rubric(capsys, "intake-verdicts")
    assert code == 1 and f"{OBS}/{SLUG}.verdicts.json: missing" in out, out


def test_each_verdict_needs_its_fields(club: GitRepo, capsys) -> None:
    no_test = defect(f"{SLUG}-1")
    del no_test["test_needed"]
    verdicts(club, no_test, {"id": f"{SLUG}-2", "verdict": "unknown", "question": "is ten days the policy?"})
    code, out = rubric(capsys, "intake-verdicts")
    assert code == 1, out
    assert f"{SLUG}-1: defect needs test_needed" in out and f"{SLUG}-2: unknown needs best_guess" in out, out


def test_test_needed_takes_a_test_or_evidence_shape(club: GitRepo, capsys) -> None:
    shown = {"layer": "evidence", "command": "grep -c fee logs/app.log", "expect": "a count above zero"}
    wrong = {"layer": "integration", "item": "testing-everything", "assert": "x"}
    verdicts(club, defect(f"{SLUG}-1", test_needed=shown), defect(f"{SLUG}-2", test_needed=wrong))
    code, out = rubric(capsys, "intake-verdicts")
    assert code == 1, out
    assert f"{SLUG}-1" not in out and f"{SLUG}-2: test_needed item testing-everything" in out, out


def test_same_as_must_share_the_where(club: GitRepo, capsys) -> None:
    verdicts(club, defect(f"{SLUG}-1"), {"id": f"{SLUG}-2", "same_as": f"{SLUG}-1"})
    code, out = rubric(capsys, "intake-verdicts")
    assert code == 1 and f"{SLUG}-2: same_as {SLUG}-1 has another where" in out, out


def test_an_unknown_best_guess_names_a_verdict(club: GitRepo, capsys) -> None:
    guess = {"id": f"{SLUG}-2", "verdict": "unknown", "question": "is ten days the policy?", "best_guess": "maybe"}
    verdicts(club, defect(f"{SLUG}-1"), guess)
    code, out = rubric(capsys, "intake-verdicts")
    assert code == 1 and f"{SLUG}-2: best_guess must start with defect, intended or debt" in out, out


# --- rubric intake-file ---

FINDING_BLOCK = """### F-001 A book can be lent twice
- **Severity:** Medium (loans). Row: Medium, counts go wrong but can be corrected
- **Status:** open
- **Location:** `src/club/loans.py::lend`
- **What:** lends a book that another member already holds
- **Impact:** two members expect the same copy
- **Recommendation:** refuse a loan on a book already lent
- **Surfaced in:** [domain/features.md](domain/features.md)
- **Tests:** none yet: routed to testing-features
"""
SUMMARY_ROW = "| F-001 | A book can be lent twice | Medium | loans | open | intake:document-features |"


def judged(repo: GitRepo) -> None:
    verdicts(repo, defect(f"{SLUG}-1"), {"id": f"{SLUG}-2", "verdict": "debt", "reason": "the cap is hard-coded"})


def test_file_writes_the_tracker_ids_debt_and_gotchas(club: GitRepo, capsys) -> None:
    judged(club)
    code, out = rubric(capsys, "intake-file")
    assert code == 0, out
    tracker = text(club, TRACKER)
    assert SUMMARY_ROW in tracker and FINDING_BLOCK in tracker, tracker
    assert tracker.index("## Findings") < tracker.index("### F-001") < tracker.index("## Test coverage"), tracker
    assert read(club, f"{OBS}/ids.json") == {
        f"{SLUG}-1": {"finding": "F-001", "where": "src/club/loans.py::lend", "does": obs(1)["does"]}
    }
    assert "`src/club/fees.py::late_fee`" in text(club, f"{OBS}/debt.md"), text(club, f"{OBS}/debt.md")
    doc = text(club, DOC)
    bullet = "- `src/club/loans.py::lend`: lends a book that another member already holds. Finding: [F-001](../intake-findings.md)."
    assert f"<!-- gotchas:begin -->\n{bullet}\n<!-- gotchas:end -->" in doc, doc


def test_a_surprise_that_is_not_a_defect_is_a_plain_gotcha(club: GitRepo, capsys) -> None:
    verdicts(club, intended(f"{SLUG}-1"), intended(f"{SLUG}-2"))
    code, out = rubric(capsys, "intake-file")
    assert code == 0, out
    doc = text(club, DOC)
    assert "- `src/club/loans.py::lend`: lends a book that another member already holds.\n" in doc, doc
    assert "late_fee`:" not in doc and "### F-" not in text(club, TRACKER), doc


def test_file_twice_changes_nothing(club: GitRepo, capsys) -> None:
    judged(club)
    assert rubric(capsys, "intake-file")[0] == 0
    club.commit("first filing")
    code, out = rubric(capsys, "intake-file")
    assert code == 0, out
    assert club.git("status", "--porcelain") == "", club.git("diff")


def test_entries_it_did_not_write_stay_and_new_ones_take_the_next_id(club: GitRepo, capsys) -> None:
    mine = "### F-001 Overdue mail goes to the wrong member\n- **Severity:** Low (mail)\n- **Status:** fixed\n"
    tracker = SKELETON.replace("## Findings\n", f"## Findings\n\n{mine}").replace(
        "|----|---------|----------|------|--------|-------------|\n",
        "|----|---------|----------|------|--------|-------------|\n| F-001 | Overdue mail | Low | mail | fixed | owner |\n",
    )
    club.write(TRACKER, tracker)
    judged(club)
    assert rubric(capsys, "intake-file")[0] == 0
    got = text(club, TRACKER)
    assert mine in got and "| F-001 | Overdue mail | Low | mail | fixed | owner |" in got, got
    assert "### F-002 A book can be lent twice" in got and "| F-002 | A book can be lent twice |" in got, got


def test_a_later_status_and_tests_line_survive_a_rerun(club: GitRepo, capsys) -> None:
    judged(club)
    assert rubric(capsys, "intake-file")[0] == 0
    edited = (
        text(club, TRACKER)
        .replace("- **Status:** open", "- **Status:** ticketed: BC-7")
        .replace("none yet: routed to testing-features", "`tests/test_loans.py::test_F001_twice`")
    )
    club.write(TRACKER, edited)
    assert rubric(capsys, "intake-file")[0] == 0
    assert text(club, TRACKER) == edited


def test_the_same_where_and_title_in_two_docs_merge(club: GitRepo, capsys) -> None:
    judged(club)
    club.write("docs/flows/user-flow.md", FEATURES.replace("intake:document-features", "intake:document-user-flow"))
    put(club, f"{OBS}/flows__user-flow.json", [obs(1, slug="flows__user-flow", doc="docs/flows/user-flow.md")])
    verdicts(club, defect("flows__user-flow-1"), slug="flows__user-flow")
    assert rubric(capsys, "intake-file")[0] == 0
    got = text(club, TRACKER)
    assert got.count("### F-") == 1, got
    assert (
        "- **Surfaced in:** [domain/features.md](domain/features.md), [flows/user-flow.md](flows/user-flow.md)" in got
    )
    assert "| open | intake:document-features, intake:document-user-flow |" in got, got
    assert read(club, f"{OBS}/ids.json")["flows__user-flow-1"]["finding"] == "F-001"


def test_a_renumbered_observation_keeps_its_finding(club: GitRepo, capsys) -> None:
    put(
        club,
        f"{OBS}/ids.json",
        {f"{SLUG}-7": {"finding": "F-004", "where": "src/club/loans.py::lend", "does": obs(1)["does"]}},
    )
    judged(club)
    assert rubric(capsys, "intake-file")[0] == 0
    assert "### F-004 A book can be lent twice" in text(club, TRACKER)
    assert read(club, f"{OBS}/ids.json")[f"{SLUG}-1"]["finding"] == "F-004"


def test_a_same_as_takes_the_verdict_it_names(club: GitRepo, capsys) -> None:
    put(club, f"{OBS}/{SLUG}.json", [obs(1), obs(2, does="lends a held book")])
    verdicts(club, defect(f"{SLUG}-1"), {"id": f"{SLUG}-2", "same_as": f"{SLUG}-1"})
    assert rubric(capsys, "intake-file")[0] == 0
    assert text(club, TRACKER).count("### F-") == 1
    assert read(club, f"{OBS}/ids.json")[f"{SLUG}-2"]["finding"] == "F-001"


def test_an_unknown_goes_to_open_questions_once(club: GitRepo, capsys) -> None:
    question = {
        "id": f"{SLUG}-2",
        "verdict": "unknown",
        "question": "is ten days the policy?",
        "best_guess": "intended: the fee setting reads like policy",
    }
    verdicts(club, defect(f"{SLUG}-1"), question)
    assert rubric(capsys, "intake-file")[0] == 0
    assert rubric(capsys, "intake-file")[0] == 0
    row = "| 1 | intake:document-features | is ten days the policy? | intended: the fee setting reads like policy |"
    assert text(club, TRACKER).count(row) == 1, text(club, TRACKER)


def test_an_evidence_defect_names_its_command(club: GitRepo, capsys) -> None:
    shown = {"layer": "evidence", "command": "grep -c fee logs/app.log", "expect": "a count above zero"}
    verdicts(club, defect(f"{SLUG}-1", test_needed=shown), intended(f"{SLUG}-2"))
    assert rubric(capsys, "intake-file")[0] == 0
    want = "- **Tests:** none: no test can show it, the output shows a count above zero; evidence: `grep -c fee logs/app.log`"
    assert want in text(club, TRACKER)


def test_invalid_verdicts_write_nothing(club: GitRepo, capsys) -> None:
    verdicts(club, defect(f"{SLUG}-1"))
    before = text(club, TRACKER)
    code, out = rubric(capsys, "intake-file")
    assert code == 1 and f"{SLUG}-2: no verdict" in out, out
    assert text(club, TRACKER) == before and not (club.root / OBS / "ids.json").exists()


def test_a_doc_without_markers_is_reported(club: GitRepo, capsys) -> None:
    club.write(DOC, FEATURES.replace("<!-- gotchas:begin -->\n<!-- gotchas:end -->\n", ""))
    judged(club)
    code, out = rubric(capsys, "intake-file")
    assert code == 1 and f"{DOC}: no <!-- gotchas:begin --> and <!-- gotchas:end --> markers" in out, out


def test_no_tracker_is_bad_input(club: GitRepo, capsys) -> None:
    (club.root / TRACKER).unlink()
    judged(club)
    assert rubric(capsys, "intake-file")[0] == 2


# --- rubric intake-route-tests and intake-test-results ---


def routed(repo: GitRepo, capsys) -> None:
    shown = {"layer": "evidence", "command": "grep -c fee logs/app.log", "expect": "a count above zero"}
    fee = defect(f"{SLUG}-2", title="The fee ignores holidays", test_needed=shown)
    verdicts(repo, defect(f"{SLUG}-1"), fee)
    assert rubric(capsys, "intake-file")[0] == 0
    assert rubric(capsys, "intake-route-tests")[0] == 0


def test_routes_send_each_defect_to_its_item(club: GitRepo, capsys) -> None:
    routed(club, capsys)
    assert read(club, f"{OBS}/routes.json") == {
        "testing-features": [f"{SLUG}-1"],
        "testing-authorization": [],
        "testing-owasp": [],
        "testing-user-flows": [],
    }


def test_a_confirming_result_confirms_and_names_the_test(club: GitRepo, capsys) -> None:
    routed(club, capsys)
    test = "tests/test_loans.py::test_F001_twice_current"
    put(club, f"{OBS}/results/testing-features.json", [{"id": f"{SLUG}-1", "test": test, "outcome": "confirms"}])
    code, out = rubric(capsys, "intake-test-results")
    assert code == 0, out
    assert read(club, f"{OBS}/{SLUG}.verdicts.json")[0]["confidence"] == "confirmed"
    assert f"- **Tests:** `{test}`" in text(club, TRACKER)
    assert read(club, f"{OBS}/readjudicate.json") == []
    edited = text(club, TRACKER)
    assert rubric(capsys, "intake-test-results")[0] == 0 and text(club, TRACKER) == edited


def test_a_contradicting_result_goes_back_to_the_adjudicator(club: GitRepo, capsys) -> None:
    routed(club, capsys)
    result = {"id": f"{SLUG}-1", "test": "tests/test_loans.py::test_twice", "outcome": "contradicts", "note": "refused"}
    put(club, f"{OBS}/results/testing-features.json", [result])
    assert rubric(capsys, "intake-test-results")[0] == 0
    again = read(club, f"{OBS}/readjudicate.json")
    assert [r["id"] for r in again] == [f"{SLUG}-1"] and again[0]["was"]["verdict"] == "defect", again


def test_a_routed_id_with_no_result_fails(club: GitRepo, capsys) -> None:
    routed(club, capsys)
    put(club, f"{OBS}/results/testing-features.json", [])
    code, out = rubric(capsys, "intake-test-results")
    assert code == 1 and f"testing-features: no result for {SLUG}-1" in out, out


def test_no_routes_is_bad_input(club: GitRepo, capsys) -> None:
    assert rubric(capsys, "intake-test-results")[0] == 2


# --- the intake-check records ---


def record(repo: GitRepo, group: str, name: str):
    from rubric import intake, result

    check = next(c for c in intake.CHECKS[group] if c.name == name)
    return check.fn(result.Context(repo.root, repo.head(), {}), check)


NEW = (
    ("docs", "observations-valid", True),
    ("docs", "observation-citations", False),
    ("docs", "verdicts-complete", True),
    ("docs", "filed", True),
    ("tests-and-findings", "routed-results", True),
)


def test_the_records_and_their_gating() -> None:
    from rubric import intake

    for group, name, gating in NEW:
        assert next(c for c in intake.CHECKS[group] if c.name == name).gating is gating, name
    assert "defect-verdicts" not in [c.name for c in intake.CHECKS["docs"]]
    assert "dismissals-reviewed" not in [c.name for c in intake.CHECKS["harness"]]


def test_an_older_run_has_no_observations_to_check(git_repo: GitRepo) -> None:
    from rubric import result

    for group, name, _ in NEW:
        got = record(git_repo, group, name)
        assert got.status == result.NOT_APPLICABLE, (name, got.reason)


def test_the_docs_records_follow_the_run(club: GitRepo, capsys) -> None:
    from rubric import result

    assert record(club, "docs", "observations-valid").status == result.PASSED
    assert record(club, "docs", "observation-citations").status == result.PASSED
    missing = record(club, "docs", "verdicts-complete")
    assert missing.status == result.FAILED and "intake:document-features" in missing.items, missing
    judged(club)
    assert record(club, "docs", "verdicts-complete").status == result.PASSED
    unfiled = record(club, "docs", "filed")
    assert unfiled.status == result.FAILED and f"{SLUG}-1: not in ids.json" in unfiled.items, unfiled
    assert rubric(capsys, "intake-file")[0] == 0
    assert record(club, "docs", "filed").status == result.PASSED


def test_a_bad_observation_sends_its_doc_back(club: GitRepo) -> None:
    from rubric import result

    put(club, f"{OBS}/{SLUG}.json", [obs(1, evidence=[])])
    got = record(club, "docs", "observations-valid")
    assert got.status == result.FAILED and "intake:document-features" in got.items, got
    cited = record(club, "docs", "observation-citations")
    assert cited.status == result.FAILED and not cited.gating
    assert f"{DOC}: `src/club/fees.py::late_fee` is in no observation" in cited.items, cited


def test_routed_results_need_a_result_and_a_second_judgement(club: GitRepo, capsys) -> None:
    from rubric import result

    routed(club, capsys)
    got = record(club, "tests-and-findings", "routed-results")
    assert got.status == result.FAILED and "intake:testing-features" in got.items, got
    note = {"id": f"{SLUG}-1", "test": "tests/test_loans.py::test_twice", "outcome": "contradicts", "note": "refused"}
    put(club, f"{OBS}/results/testing-features.json", [note])
    assert rubric(capsys, "intake-test-results")[0] == 0
    stale = record(club, "tests-and-findings", "routed-results")
    assert stale.status == result.FAILED and f"{SLUG}-1: not judged again" in stale.items, stale
    verdicts(club, intended(f"{SLUG}-1"), read(club, f"{OBS}/{SLUG}.verdicts.json")[1])
    assert record(club, "tests-and-findings", "routed-results").status == result.PASSED


def test_the_archive_runs_the_commands(club: GitRepo) -> None:
    from tests.conftest import rubric_cli

    got = rubric_cli("intake-observations", cwd=club.root)
    assert got.returncode == 0, got.stdout + got.stderr
    assert rubric_cli("intake-verdicts", cwd=club.root).returncode == 1


def test_paths_are_relative_to_the_repository_top(club: GitRepo, capsys, monkeypatch) -> None:
    monkeypatch.chdir(Path(club.root / "docs"))
    assert rubric(capsys, "intake-observations")[0] == 0


def test_the_index_need_not_link_the_written_debt_list(club: GitRepo, capsys) -> None:
    from rubric import intake

    judged(club)
    assert rubric(capsys, "intake-file")[0] == 0
    assert not [p for p in intake._unlinked(club.root) if "intake-observations" in p], intake._unlinked(club.root)


def test_a_finding_from_a_security_doc_points_at_the_restricted_file(club: GitRepo, capsys) -> None:
    from rubric import intake

    sec = "docs/security/security.md"
    club.write(sec, FEATURES.replace("intake:document-features", "intake:document-security"))
    put(club, f"{OBS}/security__security.json", [obs(1, slug="security__security", doc=sec)])
    verdicts(club, defect("security__security-1", area="access control"), slug="security__security")
    judged(club)
    assert rubric(capsys, "intake-file")[0] == 0
    got = text(club, TRACKER)
    assert "- **What:** lends a book that another member already holds Reproduction: restricted file." in got, got
    assert intake.security_what_problems(club.root) == []


# --- one finding per function (ir-fix6) ---

LIMIT = {
    "title": "A loan ignores the member's borrowing limit",
    "severity": "High",
    "area": "limits",
    "row": "High, a rule the club charges for is skipped",
    "impact": "a member holds more books than the plan allows",
    "recommendation": "count open loans before lending",
}
LIMIT_TEST = {"layer": "evidence", "command": "grep -c over_limit logs/app.log", "expect": "a count above zero"}


def two_issues(repo: GitRepo) -> None:
    """Two defects at `src/club/loans.py::lend` with different titles: the loan one and a borrowing-limit one."""
    over = obs(3, does="lends past the member's limit of five open loans")
    put(repo, f"{OBS}/{SLUG}.json", [obs(1), obs(2, where="src/club/fees.py::late_fee", does="charges per day"), over])
    verdicts(repo, defect(f"{SLUG}-1"), intended(f"{SLUG}-2"), defect(f"{SLUG}-3", **LIMIT, test_needed=LIMIT_TEST))


AGGREGATED = """### F-001 lend: A book can be lent twice and 1 more issue
- **Severity:** High (limits). Row: High, a rule the club charges for is skipped
- **Status:** open
- **Location:** `src/club/loans.py::lend`
- **What:** (1) lends a book that another member already holds (2) lends past the member's limit of five open loans
- **Impact:** (1) two members expect the same copy (2) a member holds more books than the plan allows
- **Recommendation:** (1) refuse a loan on a book already lent (2) count open loans before lending
- **Surfaced in:** [domain/features.md](domain/features.md)
- **Tests:** (1) none yet: routed to testing-features (2) none: no test can show it, the output shows a count above zero; evidence: `grep -c over_limit logs/app.log`
"""


def test_defects_in_one_function_file_as_one_finding_with_an_issue_each(club: GitRepo, capsys) -> None:
    two_issues(club)
    code, out = rubric(capsys, "intake-file")
    assert code == 0, out
    got = text(club, TRACKER)
    assert got.count("### F-") == 1 and AGGREGATED in got, got
    assert "| F-001 | lend: A book can be lent twice and 1 more issue | High | limits | open |" in got, got
    ids = read(club, f"{OBS}/ids.json")
    assert ids[f"{SLUG}-1"]["finding"] == ids[f"{SLUG}-3"]["finding"] == "F-001", ids
    assert rubric(capsys, "intake-file")[0] == 0 and text(club, TRACKER) == got


def test_a_defect_joining_a_function_joins_its_finding_and_keeps_its_tests(club: GitRepo, capsys) -> None:
    put(club, f"{OBS}/{SLUG}.json", [obs(1), obs(2, where="src/club/fees.py::late_fee", does="charges per day")])
    verdicts(club, defect(f"{SLUG}-1"), intended(f"{SLUG}-2"))
    assert rubric(capsys, "intake-file")[0] == 0
    edited = text(club, TRACKER).replace("none yet: routed to testing-features", "`tests/test_loans.py::test_twice`")
    club.write(TRACKER, edited)
    two_issues(club)
    assert rubric(capsys, "intake-file")[0] == 0
    got = text(club, TRACKER)
    assert got.count("### F-") == 1 and "### F-001 lend: A book can be lent twice and 1 more issue" in got, got
    assert "- **Tests:** (1) `tests/test_loans.py::test_twice` (2) none: no test can show it" in got, got
    assert read(club, f"{OBS}/ids.json")[f"{SLUG}-3"]["finding"] == "F-001"


def test_a_confirmed_issue_names_its_test_in_its_own_item(club: GitRepo, capsys) -> None:
    two_issues(club)
    over = read(club, f"{OBS}/{SLUG}.verdicts.json")
    over[2]["test_needed"] = {"layer": "unit", "item": "testing-features", "assert": "a sixth loan is refused"}
    verdicts(club, *over)
    assert rubric(capsys, "intake-file")[0] == 0 and rubric(capsys, "intake-route-tests")[0] == 0
    test = "tests/test_loans.py::test_sixth_loan_current"
    results = [
        {"id": f"{SLUG}-1", "outcome": "blocked", "note": "no second member fixture"},
        {"id": f"{SLUG}-3", "test": test, "outcome": "confirms"},
    ]
    put(club, f"{OBS}/results/testing-features.json", results)
    code, out = rubric(capsys, "intake-test-results")
    assert code == 0, out
    assert f"- **Tests:** (1) none yet: routed to testing-features (2) `{test}`\n" in text(club, TRACKER)


def test_the_tracker_records_read_an_aggregated_finding(club: GitRepo, capsys) -> None:
    from rubric import intake

    sec = "docs/security/security.md"
    club.write(sec, FEATURES.replace("intake:document-features", "intake:document-security"))
    put(club, f"{OBS}/security__security.json", [obs(1, slug="security__security", doc=sec)])
    verdicts(club, defect("security__security-1", test_needed=LIMIT_TEST), slug="security__security")
    put(club, f"{OBS}/{SLUG}.json", [obs(1, does="lends past the member's limit"), obs(2, does="charges per day")])
    verdicts(club, defect(f"{SLUG}-1", **LIMIT), intended(f"{SLUG}-2"))
    club.write(
        "tests/test_loans.py",
        "import pytest\n\n\n@pytest.mark.xfail(reason='F-001')\ndef test_sixth_loan():\n    pass\n",
    )
    base = club.head()
    club.commit("intake tests")
    assert rubric(capsys, "intake-file")[0] == 0
    assert rubric(capsys, "intake-route-tests")[0] == 0
    test = "tests/test_loans.py::test_sixth_loan"
    put(club, f"{OBS}/results/testing-features.json", [{"id": f"{SLUG}-1", "test": test, "outcome": "confirms"}])
    assert rubric(capsys, "intake-test-results")[0] == 0
    got = text(club, TRACKER)
    assert f"- **Tests:** (1) `{test}` (2) none: no test can show it" in got, got
    assert intake.security_what_problems(club.root) == [], got
    assert intake.tracker_ids(club.root) == {"001"}
    assert [f["id"] for f in intake.findings(club.root)] == ["F-001"]
    assert intake.evidence_check(club.root)["pass"], intake.evidence_check(club.root)
    assert intake.bug_tests_check(club.root, base, {"001"}, [])["pass"]
    shown = "none: no test can show it, the log shows it; evidence: `grep -c lend logs/app.log`"
    club.write(TRACKER, got.replace(f"`{test}`", shown))
    assert intake.evidence_check(club.root)["pass"], "every issue shows its evidence"
    evidence = (
        "none: no test can show it, the output shows a count above zero; evidence: `grep -c over_limit logs/app.log`"
    )
    club.write(TRACKER, got.replace(evidence, "none yet: routed to testing-features"))
    lacking = intake.evidence_check(club.root)
    assert not lacking["pass"] and "F-001" in lacking["detail"], "issue 2 has neither a test nor evidence"


def test_generated_gotchas_are_lint_clean(club: GitRepo, capsys) -> None:
    from rubric import checks, docgate, result

    if result.lookup(docgate.MARKDOWNLINT) is None:
        pytest.skip("markdownlint-cli2 is not installed (scripts/install-rubric-tools.sh puts it on PATH)")
    # unwrapped, `a*b ... n*m` opens asterisk emphasis and `_cache_` then breaks MD049
    does = "reads user_id from __init__ and a*b from config.py, keyed by n*m and _cache_, then calls `already_quoted`"
    put(club, f"{OBS}/{SLUG}.json", [obs(1, does=does, surprise=True), obs(2, does="charges per day")])
    verdicts(club, intended(f"{SLUG}-1"), intended(f"{SLUG}-2"))
    base = club.head()
    assert rubric(capsys, "intake-file")[0] == 0
    doc = text(club, DOC)
    want = (
        "reads `user_id` from `__init__` and `a*b` from `config.py`, keyed by `n*m` and `_cache_`, then calls "
        "`already_quoted`."
    )
    assert want in doc, doc
    club.commit("gotchas")
    check = next(c for c in checks.DOCS if c.name == "doc-lint")
    got = check.fn(result.Context(club.root, base), check)
    assert got.status == result.PASSED, got.items


def test_an_unrouted_contradiction_goes_back_to_the_adjudicator(club: GitRepo, capsys) -> None:
    routed(club, capsys)
    loan = {"id": f"{SLUG}-1", "test": "tests/test_loans.py::test_twice", "outcome": "confirms"}
    fee = {"id": f"{SLUG}-2", "test": "tests/test_fees.py::test_holiday", "outcome": "contradicts", "note": "skipped"}
    put(club, f"{OBS}/results/testing-features.json", [loan, fee])
    code, out = rubric(capsys, "intake-test-results")
    assert code == 0, out
    again = read(club, f"{OBS}/readjudicate.json")
    assert [r["id"] for r in again] == [f"{SLUG}-2"] and again[0]["was"]["title"] == "The fee ignores holidays", again


def test_an_unrouted_result_that_does_not_contradict_fails(club: GitRepo, capsys) -> None:
    routed(club, capsys)
    loan = {"id": f"{SLUG}-1", "test": "tests/test_loans.py::test_twice", "outcome": "confirms"}
    fee = {"id": f"{SLUG}-2", "test": "tests/test_fees.py::test_holiday", "outcome": "confirms"}
    put(club, f"{OBS}/results/testing-features.json", [loan, fee])
    code, out = rubric(capsys, "intake-test-results")
    assert code == 1 and f"testing-features: {SLUG}-2 was not routed to testing-features" in out, out


def test_an_unrouted_contradiction_in_an_item_with_no_routes_is_read(club: GitRepo, capsys) -> None:
    routed(club, capsys)
    put(club, f"{OBS}/results/testing-features.json", [{"id": f"{SLUG}-1", "test": "t.py::t", "outcome": "confirms"}])
    odd = {"id": f"{SLUG}-2", "test": "tests/test_fees.py::test_holiday", "outcome": "contradicts", "note": "x"}
    put(club, f"{OBS}/results/testing-owasp.json", [odd])
    assert rubric(capsys, "intake-test-results")[0] == 0
    assert [r["id"] for r in read(club, f"{OBS}/readjudicate.json")] == [f"{SLUG}-2"]


def test_a_defect_whose_same_as_was_judged_otherwise_is_still_filed(club: GitRepo, capsys) -> None:
    # the ir-fix5 loss: a full defect verdict that also names a same_as judged debt took the debt and was never filed
    put(club, f"{OBS}/{SLUG}.json", [obs(1), obs(2, does="lends a held book")])
    debt = {"id": f"{SLUG}-1", "verdict": "debt", "reason": "a hardening gap"}
    verdicts(club, debt, defect(f"{SLUG}-2", same_as=f"{SLUG}-1"))
    assert rubric(capsys, "intake-file")[0] == 0
    assert "### F-001 A book can be lent twice" in text(club, TRACKER)
    assert read(club, f"{OBS}/ids.json")[f"{SLUG}-2"]["finding"] == "F-001"
    assert rubric(capsys, "intake-route-tests")[0] == 0
    assert read(club, f"{OBS}/routes.json")["testing-features"] == [f"{SLUG}-2"]


def test_a_same_as_that_agrees_still_takes_its_targets_verdict(club: GitRepo, capsys) -> None:
    put(club, f"{OBS}/{SLUG}.json", [obs(1), obs(2, does="lends a held book")])
    verdicts(club, defect(f"{SLUG}-1"), defect(f"{SLUG}-2", title="Held books lend again", same_as=f"{SLUG}-1"))
    assert rubric(capsys, "intake-file")[0] == 0
    got = text(club, TRACKER)
    assert got.count("### F-") == 1 and "Held books" not in got, got


def test_a_finding_held_in_the_restricted_file_keeps_its_pointer(club: GitRepo, capsys) -> None:
    from rubric import intake

    judged(club)
    club.write("docs/intake-findings-restricted.md", "# Restricted\n\n### F-001 A book can be lent twice\n")
    assert rubric(capsys, "intake-file")[0] == 0
    assert "- **What:** lends a book that another member already holds Reproduction: restricted file." in text(
        club, TRACKER
    )
    assert intake.security_what_problems(club.root) == []


def test_a_same_as_may_not_point_at_another_same_as(club: GitRepo, capsys) -> None:
    # ir-fix7: parallel adjudicators pointed verdicts at each other in loops; no chains means no loops
    put(club, f"{OBS}/{SLUG}.json", [obs(1), obs(2, where="src/club/fees.py::late_fee"), obs(3)])
    verdicts(
        club,
        {"id": f"{SLUG}-1", "same_as": f"{SLUG}-3"},
        intended(f"{SLUG}-2"),
        {"id": f"{SLUG}-3", "same_as": f"{SLUG}-1"},
    )
    code, out = rubric(capsys, "intake-verdicts")
    assert code == 1, out
    assert f"{SLUG}-1: same_as {SLUG}-3 is itself a same_as; point at the verdict it names" in out, out


def test_a_same_as_onto_a_judged_verdict_passes(club: GitRepo, capsys) -> None:
    put(club, f"{OBS}/{SLUG}.json", [obs(1), obs(2, where="src/club/fees.py::late_fee"), obs(3)])
    verdicts(club, {"id": f"{SLUG}-1", "same_as": f"{SLUG}-3"}, intended(f"{SLUG}-2"), defect(f"{SLUG}-3"))
    code, out = rubric(capsys, "intake-verdicts")
    assert code == 0, out
