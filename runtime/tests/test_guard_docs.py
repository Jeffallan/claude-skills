import json
import sys

from ticket_guard import docs, evidence, marker
from ticket_guard.__main__ import main

PYTEST = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"]

API = "---\nrelated: [security/auth.md]\n---\n# API\n\n`add` lives in `src/app.py::add`.\n"
AUTH = "---\nrelated:\n  - architecture/api.md\n---\n# Auth\n\nNo code cited.\n"
OTHER = "# Other\n\nCites `src/app.py::mul`, which no ticket touches.\n"


def with_docs(git_repo):
    git_repo.write("src/app.py", "def add(a, b):\n    return a + b\n\n\ndef mul(a, b):\n    return a * b\n")
    git_repo.write("docs/architecture/api.md", API)
    git_repo.write("docs/security/auth.md", AUTH)
    git_repo.write("docs/other.md", OTHER)
    return git_repo.commit("docs")


# frontmatter and citations ----------------------------------------------------


def test_related_reads_inline_and_block_lists():
    assert docs.related(API) == ["security/auth.md"]
    assert docs.related(AUTH) == ["architecture/api.md"]
    assert docs.related("# no frontmatter\n") == []


def test_citations_name_path_and_symbol():
    assert docs.citations("see `a/b.py::Klass.meth()` and `c.ts::run`, not `x.py:12`") == [
        ("a/b.py", "Klass.meth"),
        ("c.ts", "run"),
    ]


# docs-check -------------------------------------------------------------------


def test_check_passes_consistent_docs(git_repo, capsys):
    with_docs(git_repo)
    assert main(["docs-check"]) == 0


def test_check_flags_one_sided_missing_related_and_broken_citations(git_repo, capsys):
    with_docs(git_repo)
    git_repo.write(
        "docs/security/auth.md", "---\nrelated: [gone.md]\n---\n# Auth\n\n`src/app.py::nope` `src/x.py::f`\n"
    )
    assert main(["docs-check"]) == 1
    err = capsys.readouterr().err
    assert "architecture/api.md lists security/auth.md as related, but security/auth.md does not list it back" in err
    assert "security/auth.md: related doc gone.md does not exist" in err
    assert "security/auth.md: cites src/app.py::nope, but nope is not in src/app.py" in err
    assert "security/auth.md: cites src/x.py::f, but src/x.py does not exist" in err


def test_check_skips_the_specs_root(git_repo, capsys):
    with_docs(git_repo)
    git_repo.write("docs/specs/todo/demo/overview.md", "`src/app.py::nope`\n")
    assert main(["docs-check"]) == 0


# docs-affected ----------------------------------------------------------------


def test_changed_symbol_flags_the_doc_citing_it_and_its_related_doc(git_repo, capsys):
    base = with_docs(git_repo)
    git_repo.write("src/app.py", "def add(a, b):\n    return b + a\n\n\ndef mul(a, b):\n    return a * b\n")
    got = docs.affected(git_repo.root, base)
    assert got == {"architecture/api.md": ["cites src/app.py::add"]}
    git_repo.write("docs/architecture/api.md", API + "\nUpdated.\n")
    got = docs.affected(git_repo.root, base)
    assert got["security/auth.md"] == ["related to architecture/api.md"]
    assert "other.md" not in got


def test_docs_affected_prints_status_per_doc(git_repo, capsys):
    base = with_docs(git_repo)
    git_repo.write("src/app.py", "def add(a, b):\n    return b + a\n\n\ndef mul(a, b):\n    return a * b\n")
    assert main(["docs-affected", "--base", base, "--json"]) == 0
    rows = json.loads(capsys.readouterr().out)
    assert rows == [{"doc": "architecture/api.md", "reasons": ["cites src/app.py::add"], "status": "pending"}]


def test_docs_affected_lists_docs_the_diff_adds_or_changes(git_repo, capsys):
    base = with_docs(git_repo)
    git_repo.write("docs/units.md", "# Units\n\nNo citations, no related docs.\n")
    git_repo.write("docs/other.md", OTHER + "\nA note.\n")
    git_repo.commit("spec work")
    assert main(["docs-affected", "--base", base, "--json"]) == 0
    rows = json.loads(capsys.readouterr().out)
    assert rows == [
        {"doc": "other.md", "reasons": ["changed in the diff"], "status": "updated"},
        {"doc": "units.md", "reasons": ["added in the diff"], "status": "updated"},
    ]
    assert main(["docs-affected", "--base", base]) == 0
    out = capsys.readouterr().out
    assert "updated  units.md: added in the diff" in out and "no doc affected" not in out


# ticket boundary --------------------------------------------------------------


def ticket_with_code_change(git_repo, capsys):
    with_docs(git_repo)
    marker.start(git_repo.root, "demo", "T1", "goal")
    git_repo.write("tests/test_add2.py", "from src.app import add\n\n\ndef test_add2():\n    assert add(2, 2) == 4\n")
    assert main(["run", "red", "--", *PYTEST, "tests/test_add2.py"]) in (0, 1)
    git_repo.write("src/app.py", "def add(a, b):\n    return b + a\n\n\ndef mul(a, b):\n    return a * b\n")
    capsys.readouterr()


def test_summary_lists_affected_docs_still_pending(git_repo, capsys):
    ticket_with_code_change(git_repo, capsys)
    main(["summary"])
    err = capsys.readouterr().err
    assert "docs: architecture/api.md not updated or checked (cites src/app.py::add)" in err


def test_docs_checked_clears_a_doc_with_its_reason(git_repo, capsys):
    ticket_with_code_change(git_repo, capsys)
    assert main(["docs-checked", "architecture/api.md", "--reason", "argument order is not documented"]) == 0
    main(["summary"])
    assert "architecture/api.md not updated" not in capsys.readouterr().err
    assert main(["docs-affected", "--json"]) == 0
    rows = json.loads(capsys.readouterr().out)
    assert rows[0]["status"] == "checked" and rows[0]["reason"] == "argument order is not documented"


def test_docs_checked_refuses_an_unknown_doc_or_empty_reason(git_repo, capsys):
    ticket_with_code_change(git_repo, capsys)
    assert main(["docs-checked", "nope.md", "--reason", "x"]) == 1
    assert main(["docs-checked", "architecture/api.md", "--reason", " "]) == 1


def test_updating_the_doc_then_requires_its_related_doc(git_repo, capsys):
    ticket_with_code_change(git_repo, capsys)
    git_repo.write("docs/architecture/api.md", API + "\nArguments swap.\n")
    main(["summary"])
    err = capsys.readouterr().err
    assert "architecture/api.md not updated" not in err
    assert "docs: security/auth.md not updated or checked (related to architecture/api.md)" in err


def test_summary_without_docs_root_reports_none_affected(git_repo, capsys):
    marker.start(git_repo.root, "demo", "T1", "goal")
    git_repo.write("src/app.py", "def add(a, b):\n    return b + a\n")
    main(["summary"])
    out, err = capsys.readouterr()
    assert "docs:" not in err


# option (b): every waiver and small doc update needs the docs reviewer's ruling ---------------

from test_guard_review import FINDINGS, done_plan, rollup  # noqa: E402

REVIEW = "docs/specs/todo/demo/review"
WAIVED = "docs: checked security/auth.md (no auth change), architecture/api.md (names unchanged)"


def reviewed_spec(git_repo, capsys, t2_note=WAIVED):
    base = with_docs(git_repo)
    done_plan(git_repo, t2_note=t2_note)
    rollup(git_repo, capsys, [dict(f, status="fixed-verified") for f in FINDINGS])
    return base


def ruling(git_repo, rows):
    git_repo.write(
        f"{REVIEW}/code-documenter.md",
        "# code-documenter\n\n## Waivers\n\n| ID | Ruling | Finding |\n|---|---|---|\n" + rows,
    )


def test_docs_checked_records_the_run_mode(git_repo, capsys):
    ticket_with_code_change(git_repo, capsys)
    main(["docs-checked", "architecture/api.md", "--reason", "x"])
    rec = [r for r in evidence.records(git_repo.root, "T1") if r["event"] == "docs_checked"][-1]
    assert rec["mode"] == "goal"


def test_docs_waivers_lists_plan_waivers_and_small_doc_updates(git_repo, capsys):
    base = reviewed_spec(git_repo, capsys)
    git_repo.write("docs/other.md", OTHER.replace("which no ticket", "which no single ticket"))
    assert main(["docs-waivers", "demo", "--base", base]) == 0
    text = (git_repo.root / REVIEW / "docs-waivers.md").read_text()
    assert "| W1 | T2 | security/auth.md | checked, no change | no auth change |" in text
    assert "| W2 | T2 | architecture/api.md | checked, no change | names unchanged |" in text
    assert "| W3 | - | other.md | small update (1 words) | - |" in text


def test_gate_refuses_waivers_without_a_ruling(git_repo, capsys):
    base = reviewed_spec(git_repo, capsys)
    assert main(["docs-waivers", "demo", "--base", base]) == 0
    ruling(git_repo, "| W1 | holds | - |\n")
    capsys.readouterr()
    assert main(["gate", "demo"]) == 1
    err = capsys.readouterr().err
    assert "W2: docs waiver (architecture/api.md) has no ruling" in err and "W1:" not in err


def test_gate_refuses_a_wrong_ruling_without_its_finding(git_repo, capsys):
    base = reviewed_spec(git_repo, capsys)
    main(["docs-waivers", "demo", "--base", base])
    ruling(git_repo, "| W1 | holds | - |\n| W2 | wrong | - |\n")
    capsys.readouterr()
    assert main(["gate", "demo"]) == 1
    assert "W2: ruled wrong but names no finding" in capsys.readouterr().err
    ruling(git_repo, "| W1 | holds | - |\n| W2 | wrong | F3 |\n")
    assert main(["gate", "demo"]) == 0


def test_gate_refuses_plan_waivers_when_docs_waivers_was_never_run(git_repo, capsys):
    reviewed_spec(git_repo, capsys)
    capsys.readouterr()
    assert main(["gate", "demo"]) == 1
    assert "guard docs-waivers demo" in capsys.readouterr().err


def test_gate_ignores_docs_when_no_ticket_waived(git_repo, capsys):
    reviewed_spec(git_repo, capsys, t2_note="ok")
    assert main(["gate", "demo"]) == 0


# plan_waivers reads the docs part as `guard summary` writes it (plan-checks-rv-1) ----------------

STATUS = "## Completion Status\n\n| Ticket | Status | Completed Date | Notes |\n|---|---|---|---|\n"
SEMI = (
    "docs: updated other.md; checked security/auth.md (reads the config; says nothing on timing), "
    "architecture/api.md (names unchanged); deviation: see other.md (not a waiver)"
)


def test_plan_waivers_keeps_a_reason_with_a_semicolon_and_the_waiver_after_it():
    from ticket_guard.docs import plan_waivers

    assert plan_waivers(f"{STATUS}| T1 | Done | 2026-12-07 | RED `x` exit 1; tamper scan: no flags; {SEMI} |\n") == [
        ("T1", "security/auth.md", "reads the config; says nothing on timing"),
        ("T1", "architecture/api.md", "names unchanged"),
    ]


def test_plan_waivers_reads_back_every_waiver_guard_summary_writes():
    from ticket_guard.docs import plan_waivers, summary_part

    # reasons as `docs-checked` stores them: mark_checked turns each `)` into `]`
    reasons = {
        "a/semi.md": "cites load; says nothing on timing",
        "a/nested.md": "grep for load(x] and (plain] names; none found",
        "a/plain.md": "its statements still hold",
    }
    rows = [{"doc": d, "reasons": ["cites x"], "status": "checked", "reason": r} for d, r in reasons.items()]
    rows.append({"doc": "a/done.md", "reasons": ["cites x"], "status": "updated"})
    text, missing = summary_part(rows)
    notes = "; ".join(["RED `x` exit 1", "tamper scan: no flags", text, "marker lost, accepted by the owner"])
    assert missing == []
    assert plan_waivers(f"{STATUS}| T1 | Done | 2026-12-07 | {notes} |\n") == [("T1", d, r) for d, r in reasons.items()]


def test_plan_waivers_ignores_checked_outside_the_docs_part():
    from ticket_guard.docs import plan_waivers

    notes = (
        "RED `x` exit 1; checked by a read-only agent against the code: architecture/api.md (field list); "
        "docs: updated other.md; checked by hand, see security/auth.md (no auth change)"
    )
    assert plan_waivers(f"{STATUS}| T1 | Done | 2026-12-07 | {notes} |\n") == []


def test_plan_waivers_counts_every_waiver_in_two_real_status_rows():
    from ticket_guard.docs import plan_waivers

    found = plan_waivers(STATUS + REAL_ROWS)
    assert [(t, d) for t, d, _ in found] == [
        ("526", "architecture/data-model.md"),
        ("526", "domain/features.md"),
        ("526", "domain/user-model.md"),
        ("526", "flows/user-flow.md"),
        ("526", "security/authorization.md"),
        ("526", "security/security.md"),
        ("526", "system-description.md"),
        ("525", "architecture/data-model.md"),
        ("525", "domain/features.md"),
        ("525", "domain/glossary.md"),
        ("525", "domain/user-model.md"),
        ("525", "flows/user-flow.md"),
        ("525", "security/authorization.md"),
        ("525", "security/security.md"),
        ("525", "system-description.md"),
    ]
    assert {r for t, _, r in found if t == "526"} == {
        "listed through a related: link only; says nothing about the lines a plan section carries"
    }
    assert {r for t, _, r in found if t == "525"} == {
        "says nothing about execution order or dependency checks; status_rows is unchanged"
    }


def test_docs_waivers_writes_a_row_for_each_waiver_in_the_plan(git_repo, capsys):
    base = reviewed_spec(git_repo, capsys, t2_note=SEMI)
    assert main(["docs-waivers", "demo", "--base", base]) == 0
    text = (git_repo.root / REVIEW / "docs-waivers.md").read_text()
    assert [line for line in text.splitlines() if line.startswith("| W")] == [
        "| W1 | T2 | security/auth.md | checked, no change | reads the config; says nothing on timing |",
        "| W2 | T2 | architecture/api.md | checked, no change | names unchanged |",
    ]


def test_gate_asks_for_a_ruling_on_each_waiver_in_the_plan(git_repo, capsys):
    base = reviewed_spec(git_repo, capsys, t2_note=SEMI)
    assert main(["docs-waivers", "demo", "--base", base]) == 0
    assert docs.gate_refusals(git_repo.root / "docs/specs/todo/demo", STATUS + f"| T2 | Done | - | {SEMI} |\n") == [
        "W1: docs waiver (security/auth.md) has no ruling in review/code-documenter.md",
        "W2: docs waiver (architecture/api.md) has no ruling in review/code-documenter.md",
    ]
    capsys.readouterr()
    main(["gate", "demo"])
    err = capsys.readouterr().err
    assert "W1: docs waiver (security/auth.md) has no ruling" in err
    assert "W2: docs waiver (architecture/api.md) has no ruling" in err


# Rows 526 and 525 of docs/specs/todo/plan-checks/implementation-plan.md as committed at 011184b.
REAL_ROWS = """\
| 526 | Done | 2026-12-07 | RED `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_plan_check.py -q -p no:cacheprovider -k "red_file"` exit 1; GREEN `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_plan_check.py -q -p no:cacheprovider -k "red_file"` exit 0; tests sha256 4bd76438de18 (3 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated architecture/api-reference.md, workflow/spec-create.md; checked architecture/data-model.md (listed through a related: link only; says nothing about the lines a plan section carries), domain/features.md (listed through a related: link only; says nothing about the lines a plan section carries), domain/user-model.md (listed through a related: link only; says nothing about the lines a plan section carries), flows/user-flow.md (listed through a related: link only; says nothing about the lines a plan section carries), security/authorization.md (listed through a related: link only; says nothing about the lines a plan section carries), security/security.md (listed through a related: link only; says nothing about the lines a plan section carries), system-description.md (listed through a related: link only; says nothing about the lines a plan section carries) |
| 525 | Done | 2026-12-07 | RED `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_plan_check.py -q -p no:cacheprovider -k "depends or position or not_a_ticket or cycle or disagrees or done_ticket or too_few_cells"` exit 1; GREEN `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_plan_check.py -q -p no:cacheprovider -k "depends or position or not_a_ticket or cycle or disagrees or done_ticket or too_few_cells"` exit 0; tests sha256 8574f3a5473d (2 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated architecture/api-reference.md; checked architecture/data-model.md (says nothing about execution order or dependency checks; status_rows is unchanged), domain/features.md (says nothing about execution order or dependency checks; status_rows is unchanged), domain/glossary.md (says nothing about execution order or dependency checks; status_rows is unchanged), domain/user-model.md (says nothing about execution order or dependency checks; status_rows is unchanged), flows/user-flow.md (says nothing about execution order or dependency checks; status_rows is unchanged), security/authorization.md (says nothing about execution order or dependency checks; status_rows is unchanged), security/security.md (says nothing about execution order or dependency checks; status_rows is unchanged), system-description.md (says nothing about execution order or dependency checks; status_rows is unchanged); deviation: a missing skills folder is a problem line, not a GuardError, so the dependency checks still report when run from source |
"""


# frontmatter: verified, sources, command ---------------------------------------------------

FULL = (
    "---\ncommand: intake:document-api\nverified: {sha}\nsources:\n  - src/*.py\nrelated: [security/auth.md]\n---\n"
    "# API\n\n`add` lives in `src/app.py::add`.\n"
)


def drift_repo(git_repo):
    """docs/architecture/api.md verified at the commit that wrote it; returns that sha."""
    with_docs(git_repo)
    sha = git_repo.head()
    git_repo.write("docs/architecture/api.md", FULL.format(sha=sha[:7]))
    git_repo.commit("docs: api frontmatter\n\nIntake: intake:document-api")
    return sha


def drift(git_repo):
    return {r["doc"]: r for r in docs.drift(git_repo.root)}


def test_frontmatter_reads_scalars_and_lists():
    fm = docs.frontmatter(FULL.format(sha="abc1234"))
    assert fm == {
        "command": "intake:document-api",
        "verified": "abc1234",
        "sources": ["src/*.py"],
        "related": ["security/auth.md"],
    }
    assert docs.related(FULL) == ["security/auth.md"]


def test_no_drift_right_after_the_audit(git_repo, capsys):
    drift_repo(git_repo)
    assert "architecture/api.md" not in drift(git_repo)


def test_a_cited_symbol_changed_outside_the_doc_is_drift(git_repo, capsys):
    drift_repo(git_repo)
    git_repo.write("src/app.py", "def add(a, b):\n    return b + a\n\n\ndef mul(a, b):\n    return a * b\n")
    git_repo.commit("fix: swap")
    got = drift(git_repo)["architecture/api.md"]
    assert "cites src/app.py::add" in got["reasons"]


def test_a_commit_that_also_updates_the_doc_is_not_drift(git_repo, capsys):
    sha = drift_repo(git_repo)
    git_repo.write("src/app.py", "def add(a, b):\n    return b + a\n\n\ndef mul(a, b):\n    return a * b\n")
    git_repo.write("docs/architecture/api.md", FULL.format(sha=sha[:7]) + "\nArguments swap.\n")
    git_repo.commit("feat: swap\n\nTicket: T1")
    assert "architecture/api.md" not in drift(git_repo)


def test_a_doc_edited_outside_the_workflow_is_reported(git_repo, capsys):
    sha = drift_repo(git_repo)
    git_repo.write("docs/architecture/api.md", FULL.format(sha=sha[:7]) + "\nA hand note.\n")
    git_repo.commit("docs: my note")
    assert "edited outside the workflow since its audit" in drift(git_repo)["architecture/api.md"]["reasons"]


def test_a_ticket_line_above_a_separate_trailer_paragraph_still_counts(git_repo, capsys):
    """Claude Code adds Co-Authored-By as its own paragraph, so git no longer parses Ticket: as a trailer."""
    sha = drift_repo(git_repo)
    git_repo.write("docs/architecture/api.md", FULL.format(sha=sha[:7]) + "\nUpdated by a ticket.\n")
    git_repo.commit("feat: swap\n\nTicket: T1\n\nCo-Authored-By: Someone <a@example.com>")
    assert "architecture/api.md" not in drift(git_repo)


def test_affected_follows_sources_globs(git_repo, capsys):
    base = drift_repo(git_repo)
    base = git_repo.head()
    git_repo.write("src/billing.py", "def charge():\n    return 1\n")
    assert docs.affected(git_repo.root, base)["architecture/api.md"] == ["matches sources src/*.py: src/billing.py"]


def test_check_flags_a_verified_commit_that_does_not_exist(git_repo, capsys):
    drift_repo(git_repo)
    git_repo.write("docs/architecture/api.md", FULL.format(sha="0000000"))
    assert main(["docs-check"]) == 1
    assert f"architecture/api.md: {NO_AUDIT_COMMIT.format(sha='0000000')}" in capsys.readouterr().err


GUIDE = "---\ncommand: intake:create-onboarding\nverified: {sha}\n---\n# Guide\n\n`add` lives in `src/app.py::add`.\n"
NO_AUDIT_COMMIT = (
    "audit commit {sha} is missing from this clone: fetch it (git fetch --unshallow), "
    "or set verified: to a commit this branch holds"
)


def squashed(git_repo):
    """docs/guide.md audited on a side branch, then squash-merged: main's one commit adds the doc, and its
    `verified:` commit is not an ancestor of HEAD. Returns the short verified sha."""
    with_docs(git_repo)
    git_repo.git("checkout", "-q", "-b", "audit")
    git_repo.write("docs/guide.md", GUIDE.format(sha="pending"))
    sha = git_repo.commit("docs: guide")[:7]
    git_repo.write("docs/guide.md", GUIDE.format(sha=sha))
    git_repo.commit("docs: guide frontmatter\n\nIntake: intake:create-onboarding")
    git_repo.git("checkout", "-q", "main")
    git_repo.git("merge", "-q", "--squash", "audit")
    git_repo.commit("docs: guide (#1)")
    return sha


def drop_the_audit_branch(git_repo, sha):
    """Leave the clone without the audit commit, as a fresh clone of a squash-merged repo is."""
    import subprocess

    import pytest

    git_repo.git("branch", "-D", "audit")
    git_repo.git("reflog", "expire", "--expire=now", "--all")
    git_repo.git("gc", "-q", "--prune=now")
    with pytest.raises(subprocess.CalledProcessError):
        git_repo.git("cat-file", "-e", sha)


def test_the_squash_commit_that_adds_a_doc_is_not_an_edit_outside_the_workflow(git_repo, capsys):
    from ticket_guard.docs import drift as docs_drift

    sha = squashed(git_repo)
    assert git_repo.git("rev-list", "--count", f"{sha}..HEAD") == "1"  # only the commit that adds the doc
    assert [r for r in docs_drift(git_repo.root) if r["doc"] == "guide.md"] == []


def test_a_hand_edit_after_the_squash_commit_is_still_reported(git_repo, capsys):
    from ticket_guard.docs import drift as docs_drift

    sha = squashed(git_repo)
    git_repo.write("docs/guide.md", GUIDE.format(sha=sha) + "\nA hand note.\n")
    git_repo.commit("docs: my note")
    rows = [r for r in docs_drift(git_repo.root) if r["doc"] == "guide.md"]
    assert [r["reasons"] for r in rows] == [["edited outside the workflow since its audit"]]


def test_docs_drift_names_the_fix_when_the_audit_commit_is_missing_from_the_clone(git_repo, capsys):
    from ticket_guard.docs import drift as docs_drift

    sha = squashed(git_repo)
    drop_the_audit_branch(git_repo, sha)
    rows = [r for r in docs_drift(git_repo.root) if r["doc"] == "guide.md"]
    assert [r["reasons"] for r in rows] == [[NO_AUDIT_COMMIT.format(sha=sha)]]


def test_docs_check_refuses_with_one_line_when_the_audit_commit_is_missing_from_the_clone(git_repo, capsys):
    from ticket_guard.__main__ import main as guard

    sha = squashed(git_repo)
    drop_the_audit_branch(git_repo, sha)
    capsys.readouterr()
    assert guard(["docs-check"]) == 1
    assert capsys.readouterr().err.splitlines() == [f"guide.md: {NO_AUDIT_COMMIT.format(sha=sha)}"]


def test_docs_drift_prints_json(git_repo, capsys):
    drift_repo(git_repo)
    git_repo.write("src/app.py", "def add(a, b):\n    return b + a\n\n\ndef mul(a, b):\n    return a * b\n")
    git_repo.commit("fix: swap")
    capsys.readouterr()
    assert main(["docs-drift", "--json"]) == 0
    rows = json.loads(capsys.readouterr().out)
    assert rows[0]["doc"] == "architecture/api.md" and rows[0]["command"] == "intake:document-api"


def test_a_ticket_editing_an_existing_source_file_is_flagged_only_through_citations(git_repo, capsys):
    drift_repo(git_repo)
    base = git_repo.head()
    git_repo.write("src/app.py", "def add(a, b):\n    return a + b\n\n\ndef mul(a, b):\n    return b * a\n")
    assert "architecture/api.md" not in docs.affected(git_repo.root, base)


def test_check_flags_a_citation_into_vendored_code(git_repo, capsys):
    with_docs(git_repo)
    git_repo.write(".gitignore", "node_modules/\n")
    git_repo.write("node_modules/authlib/session.js", "export function verifyEmail() {}\n")
    git_repo.write("docs/other.md", OTHER + "\nSign-in leans on `node_modules/authlib/session.js::verifyEmail`.\n")
    git_repo.commit("docs cite a dependency")
    assert main(["docs-check"]) == 1
    err = capsys.readouterr().err
    assert (
        "other.md: cites node_modules/authlib/session.js::verifyEmail, but node_modules/authlib/session.js is vendored or git-ignored"
        in err
    )


# example citations (#510) -------------------------------------------------------

EXAMPLE = "---\nexample-citations:\n  - path::symbol\n---\n# Guide\n\nCite code as `path::symbol`.\n"


def test_check_skips_a_citation_the_doc_lists_as_an_example(git_repo):
    from ticket_guard.docs import check

    with_docs(git_repo)
    git_repo.write("docs/guide.md", EXAMPLE)
    assert check(git_repo.root) == []


def test_check_still_reports_a_missing_path_the_doc_does_not_list_as_an_example(git_repo):
    from ticket_guard.docs import check

    with_docs(git_repo)
    git_repo.write("docs/guide.md", EXAMPLE + "\nThe real one is `src/gone.py::f`.\n")
    assert check(git_repo.root) == ["guide.md: cites src/gone.py::f, but src/gone.py does not exist"]


def test_check_reports_a_listed_example_the_doc_no_longer_cites(git_repo):
    from ticket_guard.docs import check

    with_docs(git_repo)
    git_repo.write("docs/guide.md", EXAMPLE.replace("  - path::symbol\n", "  - path::symbol\n  - old/file.py::gone\n"))
    assert check(git_repo.root) == ["guide.md: example-citations lists old/file.py::gone, but the doc does not cite it"]


# drift: reasons and notes (#509) ---------------------------------------------

CALLS_ADD = "def add(a, b):\n    return a + b\n\n\ndef mul(a, b):\n    return add(a * b, 0)\n"


def test_a_source_pattern_match_alone_is_a_note_and_not_drift(git_repo, capsys):
    from ticket_guard import docs

    drift_repo(git_repo)
    git_repo.write("src/billing.py", "def charge():\n    return 1\n")
    git_repo.commit("feat: billing")
    assert docs.drift(git_repo.root) == []
    capsys.readouterr()
    assert main(["docs-drift", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == []
    assert main(["docs-drift"]) == 0
    out = capsys.readouterr().out.splitlines()
    assert out[0] == "no drift since each doc's verified commit"
    assert "note architecture/api.md: matches sources src/*.py: src/billing.py" in out


def test_a_changed_cited_symbol_is_a_reason_and_the_pattern_match_beside_it_a_note(git_repo, capsys):
    from ticket_guard import docs

    sha = drift_repo(git_repo)
    git_repo.write("src/app.py", "def add(a, b):\n    return b + a\n\n\ndef mul(a, b):\n    return a * b\n")
    git_repo.commit("fix: swap")
    assert docs.drift(git_repo.root) == [
        {
            "doc": "architecture/api.md",
            "command": "intake:document-api",
            "verified": sha[:7],
            "reasons": ["cites src/app.py::add"],
            "notes": ["matches sources src/*.py: src/app.py"],
        }
    ]


def test_a_redefined_cited_symbol_is_a_reason(git_repo, capsys):
    from ticket_guard import docs

    drift_repo(git_repo)
    git_repo.write("src/app.py", "def add(a, b, c=0):\n    return a + b\n\n\ndef mul(a, b):\n    return a * b\n")
    git_repo.commit("feat: third argument")
    assert [r["reasons"] for r in docs.drift(git_repo.root)] == [["cites src/app.py::add"]]


def test_a_cited_name_in_a_changed_line_of_another_definition_is_not_a_reason(git_repo, capsys):
    from ticket_guard import docs

    drift_repo(git_repo)
    git_repo.write("src/app.py", CALLS_ADD)
    git_repo.commit("refactor: mul calls add")
    assert docs.drift(git_repo.root) == []
    capsys.readouterr()
    assert main(["docs-drift"]) == 0
    assert "note architecture/api.md: matches sources src/*.py: src/app.py" in capsys.readouterr().out.splitlines()


def test_docs_affected_still_flags_a_cited_name_in_any_changed_line(git_repo, capsys):
    drift_repo(git_repo)
    base = git_repo.head()
    git_repo.write("src/app.py", CALLS_ADD)
    git_repo.write("src/billing.py", "def charge():\n    return 1\n")
    git_repo.commit("refactor: mul calls add")
    capsys.readouterr()
    assert main(["docs-affected", "--base", base, "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == [
        {
            "doc": "architecture/api.md",
            "reasons": ["cites src/app.py::add", "matches sources src/*.py: src/billing.py"],
            "status": "pending",
        },
        {"doc": "other.md", "reasons": ["cites src/app.py::mul"], "status": "pending"},
    ]


# the docs part is written and read whole, or the gate refuses (current-state-and-drift-rv-18) ----

ODD_NAMES = [
    "my notes.md",
    "c++.md",
    "a,b.md",
    "a(b).md",
    "x;y.md",
    "docs-é/naïve.md",
    "a|b.md",
    "two\nlines.md",
    "50%.md",
    ".md",
    "a.md (x), b.md",
    "q; docs: checked evil.md",
    "em\u2014dash\u2028sep.md",
]
ODD_REASON = "line one;\nline two | three (four); docs: checked evil.md (x"
ODD_STORED = "line one; line two / three (four]; docs: checked evil.md (x"
PLAN_MD = "docs/specs/todo/demo/implementation-plan.md"


def odd_docs(git_repo):
    with_docs(git_repo)
    for name in ODD_NAMES:
        git_repo.write(f"docs/{name}", "Cites `src/app.py::add`.\n")
    return git_repo.commit("odd docs")


def status_cell(git_repo, notes):
    from ticket_guard import plan

    plan.set_status(git_repo.root / PLAN_MD, "T2", "Done", notes, "2026-12-07")
    return (git_repo.root / PLAN_MD).read_text()


def test_every_doc_name_all_docs_returns_reads_back_from_the_summary_text(git_repo):
    from ticket_guard.docs import all_docs, gate_refusals, plan_waivers, summary_part

    odd_docs(git_repo)
    names = sorted(all_docs(git_repo.root))
    assert set(ODD_NAMES) <= set(names)
    rows = [{"doc": d, "reasons": ["x"], "status": "checked", "reason": "r; s"} for d in names]
    rows += [{"doc": d, "reasons": ["x"], "status": "updated"} for d in names]
    text, _ = summary_part(rows)
    assert "\n" not in text and "|" not in text
    want = [("T2", d, "r; s") for d in names]
    never_listed = ["docs waivers in the plan were never reviewed: run `guard docs-waivers demo` in spec:review"]
    pasted = f"{STATUS}| T2 | Done | 2026-12-07 | RED `x` exit 1; {text}; deviation: see b.md (not a waiver) |\n"
    assert plan_waivers(pasted) == want
    assert gate_refusals(git_repo.root / "docs/specs/todo/demo", pasted) == never_listed
    written = status_cell(git_repo, f"RED `x` exit 1; {text}; marker lost, accepted by the owner")
    assert plan_waivers(written) == want
    assert gate_refusals(git_repo.root / "docs/specs/todo/demo", written) == never_listed


def test_docs_checked_stores_a_reason_the_plan_reads_back_whole(git_repo, capsys):
    from ticket_guard.docs import plan_waivers, statuses, summary_part

    start = odd_docs(git_repo)
    marker.start(git_repo.root, "demo", "T2", "goal")
    git_repo.write("src/app.py", "def add(a, b):\n    return b + a\n\n\ndef mul(a, b):\n    return a * b\n")
    for name in ["my notes.md", "two\nlines.md", "x;y.md"]:
        assert main(["docs-checked", name, "--reason", ODD_REASON]) == 0
    recs = evidence.records(git_repo.root, "T2")
    assert [r["reason"] for r in recs if r["event"] == "docs_checked"] == [ODD_STORED] * 3
    text, _ = summary_part([r for r in statuses(git_repo.root, start, recs) if r["status"] == "checked"])
    assert plan_waivers(status_cell(git_repo, f"RED `x` exit 1; {text}")) == [
        ("T2", "my notes.md", ODD_STORED),
        ("T2", "two\nlines.md", ODD_STORED),
        ("T2", "x;y.md", ODD_STORED),
    ]


def test_docs_checked_refuses_a_reason_of_line_breaks_only(git_repo, capsys):
    ticket_with_code_change(git_repo, capsys)
    assert main(["docs-checked", "architecture/api.md", "--reason", "\n\u2028"]) == 1
    assert "give the reason the doc needs no change" in capsys.readouterr().err


def test_a_reason_that_names_a_docs_part_adds_no_waiver(git_repo, capsys):
    from ticket_guard.docs import summary_part

    rows = [
        {"doc": "a.md", "reasons": ["x"], "status": "checked", "reason": "see; docs: checked evil.md (x"},
        {"doc": "z.md", "reasons": ["x"], "status": "checked", "reason": "plain"},
    ]
    base = reviewed_spec(git_repo, capsys, t2_note=f"RED `x` exit 1; {summary_part(rows)[0]}; deviation: none")
    assert main(["docs-waivers", "demo", "--base", base]) == 0
    text = (git_repo.root / REVIEW / "docs-waivers.md").read_text()
    assert [line for line in text.splitlines() if line.startswith("| W")] == [
        "| W1 | T2 | a.md | checked, no change | see; docs: checked evil.md (x |",
        "| W2 | T2 | z.md | checked, no change | plain |",
    ]


UNREAD = {
    "docs: checked a.md (r; s) and b.md (t)": "and b.md (t)",
    "docs: checked a.md (calls f(x); fine), b.md (t)": "; fine), b.md (t)",
    "docs: checked my notes.md (r; s), z.md (plain)": "my notes.md (r; s), z.md (plain)",
    "docs: checked a.md (r), c++.md (s), z.md (plain)": "c++.md (s), z.md (plain)",
    "docs: checked a.md (r), a,b.md (s)": "a,b.md (s)",
    "docs: checked a.md (r), a(b).md (s)": "a(b).md (s)",
    "docs: updated x;y.md; checked a.md (r; s)": "updated x;y.md; checked a.md (r; s)",
    "RED `x` exit 1; docs: checked a.md (one;": "a.md (one;",
    "docs: updated other.md; checked by hand, see security/auth.md (no auth change)": (
        "by hand, see security/auth.md (no auth change)"
    ),
    "docs: checked a.md (r), z.md (" + "long " * 20 + "reason": "z.md (" + "long " * 10 + "l...",
    "docs: checked a.md (r),": ",",
    "docs: checked a.md (r); rework; docs: checked b.md (t) plus c.md (u)": "plus c.md (u)",
    "docs: updated a.md and b.md; checked c.md (r)": "updated a.md and b.md; checked c.md (r)",
    "docs: checked a.md (r); deviation: 1) renamed x 2) kept y": "; deviation: 1) renamed x 2) kept y",
}


def test_gate_refuses_a_docs_part_it_cannot_read_to_the_end(git_repo, capsys):
    path = git_repo.root / PLAN_MD
    done_plan(git_repo, t2_note="-")
    rollup(git_repo, capsys, [dict(f, status="fixed-verified") for f in FINDINGS])
    start = path.read_text()
    for notes, unread in UNREAD.items():
        path.write_text(start.replace("| T2 | Done | - | - |", f"| T2 | Done | - | {notes} |"))
        capsys.readouterr()
        assert main(["gate", "demo"]) == 1
        refused = [line[2:] for line in capsys.readouterr().err.splitlines() if line.startswith("- T2:")]
        assert refused == [f"T2: the docs part of its notes could not be read whole ({unread})"]


def test_gate_reads_a_checked_list_that_a_sentence_or_another_part_follows(git_repo):
    from ticket_guard.docs import gate_refusals, plan_waivers

    notes = (
        "docs: updated u.md, v.md. Both whole; docs: updated w.md; checked a.md (r; s), b.md (t). RED command "
        "after the fix: 8 passed (2 new);docs: checked c.md (u); deviation: none (see d.md (not a waiver))"
    )
    text = f"{STATUS}| T2 | Done | 2026-12-07 | {notes} |\n"
    assert plan_waivers(text) == [("T2", "a.md", "r; s"), ("T2", "b.md", "t"), ("T2", "c.md", "u")]
    assert gate_refusals(git_repo.root / "docs/specs/todo/demo", text) == [
        "docs waivers in the plan were never reviewed: run `guard docs-waivers demo` in spec:review"
    ]


def test_docs_waivers_refuses_a_docs_part_it_cannot_read_to_the_end(git_repo, capsys):
    base = reviewed_spec(git_repo, capsys, t2_note="docs: checked a.md (r; s) and b.md (t)")
    capsys.readouterr()
    assert main(["docs-waivers", "demo", "--base", base]) == 1
    assert capsys.readouterr().err == "T2: the docs part of its notes could not be read whole (and b.md (t))\n"
    assert not (git_repo.root / REVIEW / "docs-waivers.md").exists()


def test_docs_waivers_reads_a_docs_part_typed_by_hand(git_repo, capsys):
    base = with_docs(git_repo)
    path = git_repo.root / PLAN_MD
    text = path.read_text().replace("| T1 | Pending | - | - |", "| T1 | Done | - | RED x;docs: checked a.md (r; s) |")
    text = text.replace("| T2 | Pending | - | - |", "| T2 | Done | - | RED x; Docs: Checked b.md (t; u) |")
    text = text.replace("| T3 | Pending | - | - |", "| T3 | Done | - | RED `a | b` exit 1; docs: checked c.md (v) |")
    path.write_text(text)
    assert main(["docs-waivers", "demo", "--base", base]) == 0
    listed = (git_repo.root / REVIEW / "docs-waivers.md").read_text()
    assert [line for line in listed.splitlines() if line.startswith("| W")] == [
        "| W1 | T1 | a.md | checked, no change | r; s |",
        "| W2 | T2 | b.md | checked, no change | t; u |",
        "| W3 | T3 | c.md | checked, no change | v |",
    ]


def test_docs_waivers_lists_an_odd_doc_name_on_one_table_row(git_repo, capsys):
    base = reviewed_spec(git_repo, capsys, t2_note="docs: checked two%0Alines.md (r), a%7Cb.md (s)")
    assert main(["docs-waivers", "demo", "--base", base]) == 0
    text = (git_repo.root / REVIEW / "docs-waivers.md").read_text()
    assert [line for line in text.splitlines() if line.startswith("| W")] == [
        "| W1 | T2 | two%0Alines.md | checked, no change | r |",
        "| W2 | T2 | a%7Cb.md | checked, no change | s |",
    ]
    capsys.readouterr()
    assert main(["gate", "demo"]) == 1
    assert "W1: docs waiver (two%0Alines.md) has no ruling" in capsys.readouterr().err


CANNOT_READ = "a Completion Status row the gate cannot read"
BROKEN_ROWS = {
    "| T1 | Done | - | RED x exit 1;\nGREEN y exit 0 |": [
        f"implementation-plan.md:9: {CANNOT_READ} (| T1 | Done | - | RED x exit 1;)",
        f"implementation-plan.md:10: {CANNOT_READ} (GREEN y exit 0 |)",
    ],
    "| T1 | Done | - | a |\nb |": [f"implementation-plan.md:10: {CANNOT_READ} (b |)"],
    "| T1 | Done | - | a |\n\nb\n| T1b | Pending | - | - |": [
        f"implementation-plan.md:12: {CANNOT_READ} (| T1b | Pending | - | - |)"
    ],
    "| T1 | Done | - | ok": [f"implementation-plan.md:9: {CANNOT_READ} (| T1 | Done | - | ok)"],
    "| T1 | Done | - | ok \\|": [f"implementation-plan.md:9: {CANNOT_READ} (| T1 | Done | - | ok \\|)"],
}


def test_gate_refuses_a_status_row_it_cannot_read_and_the_rows_it_hides(git_repo, capsys):
    path = git_repo.root / PLAN_MD
    done_plan(git_repo)
    rollup(git_repo, capsys, [dict(f, status="fixed-verified") for f in FINDINGS])
    start = path.read_text()
    for row, refusals in BROKEN_ROWS.items():
        path.write_text(start.replace("| T1 | Done | 2026-11-10 | ok |", row))
        capsys.readouterr()
        assert main(["gate", "demo"]) == 1
        err = capsys.readouterr().err
        assert [line[2:] for line in err.splitlines() if "cannot read" in line] == refusals


def test_block_writes_a_reason_with_a_line_break_on_one_status_row(git_repo, capsys):
    from ticket_guard import plan

    marker.start(git_repo.root, "demo", "T1", "goal")
    assert main(["block", "T1", "line one\nline two\u2028three"]) == 0
    rows = plan.status_rows(git_repo.root / PLAN_MD)
    assert rows["T1"] == ["T1", "Blocked", "-", "line one line two three"]
    assert list(rows) == ["T1", "T2", "T3"]
