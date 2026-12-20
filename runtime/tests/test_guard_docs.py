import json

from rubric import docs
from rubric.__main__ import main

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


# ticket boundary --------------------------------------------------------------


# option (b): every waiver and small doc update needs the docs reviewer's ruling ---------------


REVIEW = "docs/specs/todo/demo/review"


def ruling(git_repo, rows):
    git_repo.write(
        f"{REVIEW}/code-documenter.md",
        "# code-documenter\n\n## Waivers\n\n| ID | Ruling | Finding |\n|---|---|---|\n" + rows,
    )


# plan_waivers reads the docs part as `guard summary` writes it (plan-checks-rv-1) ----------------

STATUS = "## Completion Status\n\n| Ticket | Status | Completed Date | Notes |\n|---|---|---|---|\n"


# Rows 526 and 525 of docs/specs/todo/plan-checks/implementation-plan.md as committed at 011184b.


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


def test_a_symbol_cited_twice_is_one_drift_reason(git_repo, capsys):
    sha = drift_repo(git_repo)
    git_repo.write("docs/architecture/api.md", FULL.format(sha=sha[:7]) + "\nAgain: `src/app.py::add`.\n")
    git_repo.commit("docs: cite add twice\n\nIntake: intake:document-api")
    git_repo.write("src/app.py", "def add(a, b):\n    return b + a\n\n\ndef mul(a, b):\n    return a * b\n")
    git_repo.commit("fix: swap")
    assert [r["reasons"] for r in docs.drift(git_repo.root) if r["doc"] == "architecture/api.md"] == [
        ["cites src/app.py::add"]
    ]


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


def test_a_review_line_counts_as_a_workflow_update(git_repo, capsys):
    """spec:review's docs commit carries `Review: <spec-name>` (#607); the no-line control is
    test_a_doc_edited_outside_the_workflow_is_reported."""
    sha = drift_repo(git_repo)
    git_repo.write("docs/architecture/api.md", FULL.format(sha=sha[:7]) + "\nUpdated by spec:review.\n")
    git_repo.commit("docs(demo): update the docs the review found stale\n\nReview: demo")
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
    from rubric.docs import drift as docs_drift

    sha = squashed(git_repo)
    assert git_repo.git("rev-list", "--count", f"{sha}..HEAD") == "1"  # only the commit that adds the doc
    assert [r for r in docs_drift(git_repo.root) if r["doc"] == "guide.md"] == []


def test_a_hand_edit_after_the_squash_commit_is_still_reported(git_repo, capsys):
    from rubric.docs import drift as docs_drift

    sha = squashed(git_repo)
    git_repo.write("docs/guide.md", GUIDE.format(sha=sha) + "\nA hand note.\n")
    git_repo.commit("docs: my note")
    rows = [r for r in docs_drift(git_repo.root) if r["doc"] == "guide.md"]
    assert [r["reasons"] for r in rows] == [["edited outside the workflow since its audit"]]


def test_docs_drift_names_the_fix_when_the_audit_commit_is_missing_from_the_clone(git_repo, capsys):
    from rubric.docs import drift as docs_drift

    sha = squashed(git_repo)
    drop_the_audit_branch(git_repo, sha)
    rows = [r for r in docs_drift(git_repo.root) if r["doc"] == "guide.md"]
    assert [r["reasons"] for r in rows] == [[NO_AUDIT_COMMIT.format(sha=sha)]]


def test_docs_check_refuses_with_one_line_when_the_audit_commit_is_missing_from_the_clone(git_repo, capsys):
    sha = squashed(git_repo)
    drop_the_audit_branch(git_repo, sha)
    capsys.readouterr()
    assert main(["docs-check"]) == 1
    assert capsys.readouterr().err.splitlines() == [f"guide.md: {NO_AUDIT_COMMIT.format(sha=sha)}"]


SPACED = "def add(a, b):\n    total = {total}\n\n    return {ret}\n\n\ndef mul(a, b):\n    return a * b\n"


def squashed_release(git_repo, main_change):
    """The release case: docs/guide.md, already on main, re-audited on a side branch that also changes cited
    `add`; main commits `main_change` meanwhile; the branch is squash-merged with no trailer, so the squash
    commit modifies the doc and its `verified:` commit is not an ancestor of HEAD. Returns the short sha."""
    with_docs(git_repo)
    git_repo.write("src/app.py", SPACED.format(total="a + b", ret="total"))
    first = git_repo.commit("spaced layout")[:7]
    git_repo.write("docs/guide.md", GUIDE.format(sha=first))
    git_repo.commit("docs: guide\n\nIntake: intake:create-onboarding")
    git_repo.git("checkout", "-q", "-b", "audit")
    git_repo.write("src/app.py", SPACED.format(total="b + a", ret="total"))
    sha = git_repo.commit("fix: swap\n\nTicket: T1")[:7]
    git_repo.write("docs/guide.md", GUIDE.format(sha=sha))
    git_repo.commit("docs: re-audit guide\n\nIntake: intake:create-onboarding")
    git_repo.git("checkout", "-q", "main")
    main_change(git_repo)
    git_repo.git("merge", "-q", "--squash", "audit")
    git_repo.commit("release (#2)")
    return sha


def unrelated_change(git_repo):
    git_repo.write("src/other.py", "def other():\n    return 2\n")
    git_repo.commit("feat: other")


def test_a_squash_merged_audit_does_not_count_main_commits_from_before_the_audit(git_repo, capsys):
    from rubric.docs import drift as docs_drift

    squashed_release(git_repo, unrelated_change)
    assert [r for r in docs_drift(git_repo.root) if r["doc"] == "guide.md"] == []


def test_a_squash_merged_audit_warns_that_its_commit_is_not_on_this_branch(git_repo, capsys):
    from rubric.docs import drift as docs_drift

    sha = squashed_release(git_repo, unrelated_change)
    capsys.readouterr()
    docs_drift(git_repo.root)
    assert (
        f"warning: guide.md: audit commit {sha} is not on this branch; comparing its tree with HEAD"
        in capsys.readouterr().err.splitlines()
    )


def test_a_squash_merged_audit_still_counts_a_cited_change_the_audit_never_read(git_repo, capsys):
    from rubric.docs import drift as docs_drift

    def change_add_on_main(repo):
        repo.write("src/app.py", SPACED.format(total="a + b", ret="total + 0"))
        repo.commit("fix: main changes add")

    squashed_release(git_repo, change_add_on_main)
    rows = [r for r in docs_drift(git_repo.root) if r["doc"] == "guide.md"]
    assert "cites src/app.py::add" in rows[0]["reasons"]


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
    from rubric.docs import check

    with_docs(git_repo)
    git_repo.write("docs/guide.md", EXAMPLE)
    assert check(git_repo.root) == []


def test_check_still_reports_a_missing_path_the_doc_does_not_list_as_an_example(git_repo):
    from rubric.docs import check

    with_docs(git_repo)
    git_repo.write("docs/guide.md", EXAMPLE + "\nThe real one is `src/gone.py::f`.\n")
    assert check(git_repo.root) == ["guide.md: cites src/gone.py::f, but src/gone.py does not exist"]


def test_check_reports_a_listed_example_the_doc_no_longer_cites(git_repo):
    from rubric.docs import check

    with_docs(git_repo)
    git_repo.write("docs/guide.md", EXAMPLE.replace("  - path::symbol\n", "  - path::symbol\n  - old/file.py::gone\n"))
    assert check(git_repo.root) == ["guide.md: example-citations lists old/file.py::gone, but the doc does not cite it"]


# drift: reasons and notes (#509) ---------------------------------------------

CALLS_ADD = "def add(a, b):\n    return a + b\n\n\ndef mul(a, b):\n    return add(a * b, 0)\n"


def test_a_source_pattern_match_alone_is_a_note_and_not_drift(git_repo, capsys):
    from rubric import docs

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
    from rubric import docs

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
    from rubric import docs

    drift_repo(git_repo)
    git_repo.write("src/app.py", "def add(a, b, c=0):\n    return a + b\n\n\ndef mul(a, b):\n    return a * b\n")
    git_repo.commit("feat: third argument")
    assert [r["reasons"] for r in docs.drift(git_repo.root)] == [["cites src/app.py::add"]]


def test_a_cited_name_in_a_changed_line_of_another_definition_is_not_a_reason(git_repo, capsys):
    from rubric import docs

    drift_repo(git_repo)
    git_repo.write("src/app.py", CALLS_ADD)
    git_repo.commit("refactor: mul calls add")
    assert docs.drift(git_repo.root) == []
    capsys.readouterr()
    assert main(["docs-drift"]) == 0
    assert "note architecture/api.md: matches sources src/*.py: src/app.py" in capsys.readouterr().out.splitlines()


# the docs part is written and read whole, or the gate refuses (current-state-and-drift-rv-18) ----
