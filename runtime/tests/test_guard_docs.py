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


def test_a_new_file_under_the_sources_globs_is_drift(git_repo, capsys):
    drift_repo(git_repo)
    git_repo.write("src/billing.py", "def charge():\n    return 1\n")
    git_repo.commit("feat: billing")
    assert "matches sources src/*.py: src/billing.py" in drift(git_repo)["architecture/api.md"]["reasons"]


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
    assert "architecture/api.md: verified 0000000 is not a commit" in capsys.readouterr().err


def test_docs_drift_prints_json(git_repo, capsys):
    drift_repo(git_repo)
    git_repo.write("src/billing.py", "def charge():\n    return 1\n")
    git_repo.commit("feat: billing")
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


def test_source_pattern_match_alone_is_reported_as_a_note_separate_from_cited_drift(git_repo, capsys):
    base = drift_repo(git_repo)
    git_repo.write("src/auth.py", "def login(user):\n    return bool(user)\n")
    git_repo.write(
        "docs/security/auth.md",
        f"---\ncommand: intake:document-security\nverified: {base[:7]}\nsources:\n  - src/*.py\n"
        f"related: [architecture/api.md]\n---\n# Auth\n\n`src/auth.py::login`.\n",
    )
    git_repo.commit("docs: auth\n\nIntake: intake:document-security")

    # Touch an uncited file under src/*.py (api.md has sources: [src/*.py] only)
    # and touch the cited symbol in auth.py (auth.md has a changed cited symbol).
    git_repo.write("src/billing.py", "def charge():\n    return 1\n")
    git_repo.write("src/auth.py", "def login(user):\n    return user is not None\n")
    git_repo.commit("feat: billing and auth")
    capsys.readouterr()

    rows = docs.drift(git_repo.root)
    by_doc = {r["doc"]: r for r in rows}
    assert by_doc["security/auth.md"]["grade"] == "drift"
    assert by_doc["architecture/api.md"]["grade"] == "note"
    assert [r["doc"] for r in rows] == ["security/auth.md", "architecture/api.md"]

    assert main(["docs-drift"]) == 0
    out = capsys.readouterr().out
    drift_part, sep, note_part = out.partition("Notes (source pattern only):")
    assert sep == "Notes (source pattern only):"
    assert "security/auth.md" in drift_part and "architecture/api.md" not in drift_part
    assert "architecture/api.md" in note_part and "security/auth.md" not in note_part


def test_docs_drift_handles_missing_verified_commit(git_repo, capsys):
    git_repo.write("docs/bad.md", "---\nverified: 0000000\n---\n# Bad\n")
    git_repo.commit("bad verified")
    rows = docs.drift(git_repo.root)
    assert rows == [
        {
            "doc": "bad.md",
            "command": None,
            "verified": "0000000",
            "reasons": ["verified 0000000 is not a commit"],
            "grade": "drift",
        }
    ]
    assert main(["docs-drift"]) == 0
    assert "bad.md (no command, verified 0000000): verified 0000000 is not a commit" in capsys.readouterr().out


def test_cited_symbol_matches_only_its_definition_or_a_line_inside_it(git_repo, capsys):
    git_repo.write(
        "src/worker.py",
        "class Runner:\n"
        "    def run(self):\n"
        "        return 1\n\n"
        "    def other(self):\n"
        "        return self.run()\n\n\n"
        "def start(cfg):\n"
        "    return cfg\n\n\n"
        "def stop(cfg):\n"
        "    # start clean, read state, then stop\n"
        "    start(cfg)\n"
        "    return None\n",
    )
    git_repo.write(
        "src/client.ts",
        "export function read(id: string) {\n"
        "  return id;\n"
        "}\n\n"
        "export function clear(id: string) {\n"
        "  // read before clear\n"
        "  return read(id);\n"
        "}\n",
    )
    base = git_repo.commit("code")
    git_repo.write("docs/start.md", f"---\nverified: {base[:7]}\n---\n# Start\n\n`src/worker.py::start`\n")
    git_repo.write("docs/read.md", f"---\nverified: {base[:7]}\n---\n# Read\n\n`src/client.ts::read`\n")
    git_repo.write("docs/runner.md", f"---\nverified: {base[:7]}\n---\n# Runner\n\n`src/worker.py::Runner.run`\n")
    git_repo.commit("docs\n\nIntake: intake:document-api")

    # Editing unrelated functions that mention `start`, `read`, or `run` must not flag those docs.
    git_repo.write(
        "src/worker.py",
        "class Runner:\n"
        "    def run(self):\n"
        "        return 1\n\n"
        "    def other(self):\n"
        "        return self.run() + 1\n\n\n"
        "def start(cfg):\n"
        "    return cfg\n\n\n"
        "def stop(cfg):\n"
        "    # start clean, read state, then stop now\n"
        "    return start(cfg)\n",
    )
    git_repo.write(
        "src/client.ts",
        "export function read(id: string) {\n"
        "  return id;\n"
        "}\n\n"
        "export function clear(id: string) {\n"
        "  // read before clear now\n"
        "  return read(id) + '!';\n"
        "}\n",
    )
    assert docs.affected(git_repo.root, git_repo.head()) == {}
    git_repo.commit("edit unrelated bodies")
    assert docs.drift(git_repo.root) == []

    # Editing lines inside the cited definitions themselves must flag those docs.
    git_repo.write(
        "src/worker.py",
        "class Runner:\n"
        "    def run(self):\n"
        "        return 2\n\n"
        "    def other(self):\n"
        "        return self.run() + 1\n\n\n"
        "def start(cfg):\n"
        "    return dict(cfg)\n\n\n"
        "def stop(cfg):\n"
        "    # start clean, read state, then stop now\n"
        "    return start(cfg)\n",
    )
    git_repo.write(
        "src/client.ts",
        "export function read(id: string) {\n"
        "  return id.trim();\n"
        "}\n\n"
        "export function clear(id: string) {\n"
        "  // read before clear now\n"
        "  return read(id) + '!';\n"
        "}\n",
    )
    affected = docs.affected(git_repo.root, git_repo.head())
    assert affected == {
        "read.md": ["cites src/client.ts::read"],
        "runner.md": ["cites src/worker.py::Runner.run"],
        "start.md": ["cites src/worker.py::start"],
    }
    git_repo.commit("edit cited bodies")
    assert sorted(r["doc"] for r in docs.drift(git_repo.root)) == ["read.md", "runner.md", "start.md"]

    # Deleting a cited definition or editing inside a multiline TS signature also flags the doc.
    git_repo.write(
        "src/worker.py",
        "class Runner:\n"
        "    def run(self):\n"
        "        return 2\n\n"
        "    def other(self):\n"
        "        return self.run() + 1\n\n\n"
        "def stop(cfg):\n"
        "    return None\n",
    )
    git_repo.write(
        "src/client.ts",
        "export function read(\n"
        "  id: string,\n"
        "): string {\n"
        "  return id.trim();\n"
        "}\n\n"
        "export function clear(id: string) {\n"
        "  // read before clear now\n"
        "  return read(id) + '!';\n"
        "}\n",
    )
    affected2 = docs.affected(git_repo.root, git_repo.head())
    assert affected2 == {"read.md": ["cites src/client.ts::read"], "start.md": ["cites src/worker.py::start"]}
    git_repo.commit("delete start and multiline read")
    assert docs.affected(git_repo.root, git_repo.head()) == {}
    git_repo.write(
        "src/client.ts",
        "export function read(\n"
        "  id: string,\n"
        "): string {\n"
        "  return id.toUpperCase();\n"
        "}\n\n"
        "export function clear(id: string) {\n"
        "  // read before clear now\n"
        "  return read(id) + '!';\n"
        "}\n",
    )
    assert docs.affected(git_repo.root, git_repo.head()) == {"read.md": ["cites src/client.ts::read"]}
