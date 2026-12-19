import json
from pathlib import Path

import pytest
from rubric import currentstate
from rubric.__main__ import main

SD = """---
command: intake:create-system-description
verified: {sha}
---
# System Description

Billing for small teams.

**Sources:** intake docs. **Last updated:** 2026-11-20 at {sha}

## 1. Purpose and scope

Scope.

## 2. Components

```mermaid
flowchart TD
  api --> db
```

| Component | What it does | Status |
|-----------|--------------|--------|
| API | Serves `src/app.py::add` | `wired` |
| Exporter | CSV export, no caller yet | built, not wired |
| Billing v2 | Named by spec billing-v2 | `planned` |

## 3. Data flow

Flows.
"""

ROOT = Path(__file__).resolve().parents[2]
FINDINGS = """# Intake Findings

## Summary

| ID | Finding | Severity | Area | Status | Surfaced by |
|----|---------|----------|------|--------|-------------|
| F-001 | Any user sees any invoice | High | access | open | intake:document-authorization |
| F-002 | Typo in a label | Low | ui | fixed | intake:document-features |
| F-003 | Rounding drops cents | Medium | billing | ticketed | intake:testing-features |

## Open questions
"""


def with_state(git_repo, sd=SD, findings=FINDINGS):
    sha = git_repo.git("rev-parse", "--short", "HEAD")
    git_repo.write("docs/system-description.md", sd.format(sha=sha))
    if findings is not None:
        git_repo.write("docs/intake-findings.md", findings)
    git_repo.commit("docs: system description\n\nIntake: intake:create-system-description")
    return sha


def test_compiles_components_findings_drift_and_build_point(git_repo, capsys):
    sha = with_state(git_repo)
    assert main(["current-state"]) == 0
    data = json.loads((git_repo.root / "docs/current-state.json").read_text())
    assert data["schema"] == 2
    assert data["built_at"] == {"head": git_repo.head(), "system_description": sha, "date": "2026-11-20"}
    assert [(c["name"], c["status"]) for c in data["components"]] == [
        ("API", "wired"),
        ("Exporter", "built, not wired"),
        ("Billing v2", "planned"),
    ]
    assert data["components"][0]["does"] == "Serves `src/app.py::add`"
    assert data["components"][0]["source"] == "docs/system-description.md#2-components"
    assert [f["id"] for f in data["findings"]] == ["F-001", "F-003"]  # fixed and invalid rows are not current
    assert data["findings"][0]["source"] == "docs/intake-findings.md#F-001"
    assert data["drift"] == []
    assert "docs/current-state.json" in capsys.readouterr().out


def test_drift_rows_name_their_source(git_repo):
    with_state(git_repo)
    sha = git_repo.git("rev-parse", "--short", "HEAD")
    git_repo.write("docs/api.md", f"---\nverified: {sha}\n---\n# API\n\n`src/app.py::add`\n")
    git_repo.commit("docs: api")
    git_repo.write("src/app.py", "def add(a, b):\n    return b + a\n")
    git_repo.commit("change add")
    data = currentstate.build(git_repo.root)
    rows = {d["doc"]: d for d in data["drift"]}
    assert "api.md" in rows and rows["api.md"]["source"] == "rubric docs-drift"


def test_no_findings_file_means_no_findings(git_repo):
    with_state(git_repo, findings=None)
    assert currentstate.build(git_repo.root)["findings"] == []


def test_unknown_status_fails_loudly(git_repo, capsys):
    with_state(git_repo, sd=SD.replace("| `planned` |", "| maybe |"))
    assert main(["current-state"]) == 1
    assert "Billing v2: unknown status 'maybe'" in capsys.readouterr().err
    assert not (git_repo.root / "docs/current-state.json").exists()


def test_missing_component_table_fails_loudly(git_repo, capsys):
    with_state(git_repo, sd=SD.split("| Component")[0] + "\n## 3. Data flow\n")
    assert main(["current-state"]) == 1
    assert "no component table" in capsys.readouterr().err


def test_missing_system_description_fails_loudly(git_repo, capsys):
    assert main(["current-state"]) == 1
    assert "docs/system-description.md" in capsys.readouterr().err


def test_malformed_findings_table_fails_loudly(git_repo, capsys):
    with_state(git_repo, findings="# Intake Findings\n\n## Summary\n\n| ID | What |\n|----|------|\n| F-001 | x |\n")
    assert main(["current-state"]) == 1
    assert "intake-findings.md" in capsys.readouterr().err


def test_validate_rejects_a_hand_edited_shape():
    assert currentstate.validate({"schema": 2}) != []
    good = {
        "schema": 2,
        "built_at": {"head": "a", "system_description": "b", "date": "c"},
        "components": [{"name": "A", "does": "", "status": "wired", "source": "s"}],
        "findings": [],
        "drift": [],
    }
    assert currentstate.validate(good) == []
    good["components"][0]["status"] = "maybe"
    assert currentstate.validate(good) != []


def test_code_at_a_cell_edge_keeps_its_backticks(git_repo):
    rows = "| F-004 | Rate limiting is off unless `NODE_ENV=production` | Medium | auth | open | x |\n| F-005 | `requireAdmin` is dead code | Low | auth | open | x |\n"
    with_state(git_repo, findings=FINDINGS.replace("\n## Open questions", rows + "\n## Open questions"))
    found = {f["id"]: f["finding"] for f in currentstate.build(git_repo.root)["findings"]}
    assert found["F-004"] == "Rate limiting is off unless `NODE_ENV=production`"
    assert found["F-005"] == "`requireAdmin` is dead code"
    assert currentstate.build(git_repo.root)["components"][0]["status"] == "wired"  # a fully quoted cell is unquoted


def test_check_says_missing_when_nothing_was_compiled(git_repo, capsys):
    with_state(git_repo)
    assert main(["current-state", "--check"]) == 1
    assert capsys.readouterr().out.split()[0] == "missing"


def test_check_says_fresh_right_after_a_compile(git_repo, capsys):
    with_state(git_repo)
    main(["current-state"])
    capsys.readouterr()
    assert main(["current-state", "--check"]) == 0
    assert capsys.readouterr().out.split()[0] == "fresh"


def test_check_says_stale_once_the_description_moves_on(git_repo, capsys):
    sha = with_state(git_repo)
    main(["current-state"])
    text = (git_repo.root / "docs/system-description.md").read_text()
    git_repo.write("docs/system-description.md", text.replace(f"at {sha}", "at abcdef1"))
    capsys.readouterr()
    assert main(["current-state", "--check"]) == 1
    out = capsys.readouterr().out
    assert out.split()[0] == "stale" and "spec:current" in out


def test_check_says_stale_for_a_hand_broken_file_and_writes_nothing(git_repo, capsys):
    with_state(git_repo)
    git_repo.write("docs/current-state.json", "{not json")
    assert main(["current-state", "--check"]) == 1
    assert capsys.readouterr().out.split()[0] == "stale"
    assert (git_repo.root / "docs/current-state.json").read_text() == "{not json"


def test_check_says_missing_without_a_system_description(git_repo, capsys):
    assert main(["current-state", "--check"]) == 1
    assert capsys.readouterr().out.split()[0] == "missing"


def test_the_intake_template_component_table_compiles_with_one_row_per_status():
    from rubric.currentstate import STATUSES, components

    path = "plugin/references/intake/procedures/create-system-description.md"
    procedure = (ROOT / path).read_text(encoding="utf-8")
    template = procedure.split("## Output template")[1].split("```markdown\n")[1].split("\n```")[0]
    rows = components(path, template)
    assert [r["status"] for r in rows] == list(STATUSES)
    assert "| Component | What it does | Status | Wired by |" in template
    assert "exactly one of `wired`, `built, not wired` or `planned`" in template


# schema 2: drift rows carry notes (#509) --------------------------------------

DRIFT_ROW = {"doc": "api.md", "verified": "abc1234", "reasons": ["cites src/app.py::add"], "source": "guard docs-drift"}


def state(schema, sha, drift):
    return {
        "schema": schema,
        "built_at": {"head": "a" * 40, "system_description": sha, "date": "2026-11-20"},
        "components": [{"name": "API", "does": "", "status": "wired", "source": "s"}],
        "findings": [],
        "drift": drift,
    }


def test_a_drift_row_needs_notes_at_schema_2():
    from rubric import currentstate

    assert currentstate.validate(state(2, "abc1234", [{**DRIFT_ROW, "notes": []}])) == []
    assert currentstate.validate(state(2, "abc1234", [DRIFT_ROW])) == [
        "drift[0] needs doc, verified, reasons, notes, source and a source"
    ]


def test_compiled_drift_rows_carry_reasons_and_notes(git_repo):
    from rubric import currentstate

    with_state(git_repo)
    sha = git_repo.git("rev-parse", "--short", "HEAD")
    git_repo.write("docs/api.md", f"---\nverified: {sha}\nsources: [src/*.py]\n---\n# API\n\n`src/app.py::add`\n")
    git_repo.write("docs/tree.md", f"---\nverified: {sha}\nsources: [src/*.py]\n---\n# Tree\n")
    git_repo.commit("docs: api and tree\n\nIntake: intake:document-api")
    git_repo.write("src/app.py", "def add(a, b):\n    return b + a\n")
    git_repo.commit("change add")
    data = currentstate.build(git_repo.root)
    assert data["schema"] == 2
    # Only the api.md row: the fixture's system description also cites `add`, so it is a drift row too.
    assert [r for r in data["drift"] if r["doc"] == "api.md"] == [
        {
            "doc": "api.md",
            "command": None,
            "verified": sha,
            "reasons": ["cites src/app.py::add"],
            "notes": ["matches sources src/*.py: src/app.py"],
            "source": "rubric docs-drift",
        }
    ]


def test_check_says_stale_for_a_file_written_at_schema_1(git_repo, capsys):
    sha = with_state(git_repo)
    old = json.dumps(state(1, sha, [DRIFT_ROW]))
    git_repo.write("docs/current-state.json", old)
    assert main(["current-state", "--check"]) == 1
    out = capsys.readouterr().out
    assert out.split()[0] == "stale" and "spec:current" in out
    # v0.5.4 wrote schema 1: say so, never that the description moved on when only the schema did
    assert "an older version (schema 1, now 2)" in out and "does not match" not in out
    assert (git_repo.root / "docs/current-state.json").read_text() == old


# --check compares findings and drift, and warns on source changes (#505) --------

SD_WITH_SOURCES = SD.replace("verified: {sha}\n", "sources: [src/*.py]\n")  # no `verified:`, so never a drift row
SOURCES_WARNING = (
    "warning: files under the sources of system-description.md changed since current-state.json was built"
    " ({files}); run `intake`, then `spec:current`\n"
)


def test_check_prints_only_fresh_right_after_a_compile(git_repo, capsys):
    with_state(git_repo, sd=SD_WITH_SOURCES)
    main(["current-state"])
    capsys.readouterr()
    assert main(["current-state", "--check"]) == 0
    assert capsys.readouterr().out == "fresh\n"


def test_check_stays_fresh_and_warns_when_a_later_commit_touches_a_described_source(git_repo, capsys):
    with_state(git_repo, sd=SD_WITH_SOURCES)
    main(["current-state"])
    git_repo.write("src/extra.py", "def extra():\n    return 1\n")
    git_repo.commit("add extra")
    capsys.readouterr()
    assert main(["current-state", "--check"]) == 0
    assert capsys.readouterr().out == "fresh\n" + SOURCES_WARNING.format(files="src/extra.py")


def test_check_does_not_warn_when_a_later_commit_touches_an_unrelated_file(git_repo, capsys):
    with_state(git_repo, sd=SD_WITH_SOURCES)
    main(["current-state"])
    git_repo.write("tests/test_extra.py", "def test_extra():\n    assert True\n")
    git_repo.commit("add a test")
    capsys.readouterr()
    assert main(["current-state", "--check"]) == 0
    assert capsys.readouterr().out == "fresh\n"


def test_check_says_stale_once_the_findings_change(git_repo, capsys):
    with_state(git_repo)
    main(["current-state"])
    git_repo.write("docs/intake-findings.md", FINDINGS.replace("| ticketed |", "| fixed |"))
    capsys.readouterr()
    assert main(["current-state", "--check"]) == 1
    assert (
        capsys.readouterr().out == "stale\ncurrent-state.json does not match intake-findings.md; run `spec:current`\n"
    )


def test_check_says_stale_once_the_drift_list_changes(git_repo, capsys):
    with_state(git_repo)  # this description has `verified:` and cites src/app.py::add
    main(["current-state"])
    git_repo.write("src/app.py", "def add(a, b):\n    return b + a\n")
    git_repo.commit("change add")
    capsys.readouterr()
    assert main(["current-state", "--check"]) == 1
    assert (
        capsys.readouterr().out == "stale\ncurrent-state.json does not match `rubric docs-drift`; run `spec:current`\n"
    )


def test_check_stays_fresh_and_warns_when_the_build_commit_is_not_an_ancestor(git_repo, capsys):
    with_state(git_repo, sd=SD_WITH_SOURCES)
    main(["current-state"])
    path = git_repo.root / "docs/current-state.json"
    data = json.loads(path.read_text())
    lost = git_repo.git("commit-tree", "HEAD^{tree}", "-m", "squashed away")  # a commit with no parent
    data["built_at"]["head"] = lost
    path.write_text(json.dumps(data))
    capsys.readouterr()
    assert main(["current-state", "--check"]) == 0
    assert capsys.readouterr().out == (
        "fresh\nwarning: cannot tell what changed since current-state.json was built:"
        f" its commit {lost[:7]} is not an ancestor of HEAD; run `spec:current`\n"
    )


# --check compares the components too (rv-9) -----------------------------------

NOT_THE_DESCRIPTION = "stale\ncurrent-state.json does not match system-description.md; run `spec:current`\n"


def edit_description(git_repo, old, new):
    text = (git_repo.root / "docs/system-description.md").read_text()
    assert old in text
    git_repo.write("docs/system-description.md", text.replace(old, new))


def edit_compiled_components(git_repo, change):
    path = git_repo.root / "docs/current-state.json"
    data = json.loads(path.read_text())
    change(data["components"])
    path.write_text(json.dumps(data, indent=2) + "\n")


def assert_stale_until_recompiled(capsys):
    """`--check` names the description, twice running, and a recompile turns it back to `fresh`."""
    for _ in range(2):  # the check writes nothing, so a repeat says the same
        capsys.readouterr()
        assert main(["current-state", "--check"]) == 1
        assert capsys.readouterr().out == NOT_THE_DESCRIPTION
    assert main(["current-state"]) == 0
    capsys.readouterr()
    assert main(["current-state", "--check"]) == 0
    assert capsys.readouterr().out == "fresh\n"


def test_check_says_stale_when_a_status_cell_changes_under_the_same_last_updated_line(git_repo, capsys):
    with_state(git_repo)
    main(["current-state"])
    edit_description(git_repo, "| built, not wired |", "| `wired` |")
    assert_stale_until_recompiled(capsys)


def test_check_says_stale_when_a_changed_status_cell_is_committed(git_repo, capsys):
    with_state(git_repo)
    main(["current-state"])
    git_repo.commit("docs: compile current state\n\nIntake: spec:current")
    edit_description(git_repo, "| built, not wired |", "| `wired` |")
    git_repo.commit("docs: the exporter is wired\n\nIntake: intake:create-system-description")
    assert_stale_until_recompiled(capsys)


def test_check_says_stale_when_a_component_row_is_added(git_repo, capsys):
    with_state(git_repo)
    main(["current-state"])
    edit_description(git_repo, "| Billing v2 |", "| Mailer | Sends receipts | `planned` |\n| Billing v2 |")
    assert_stale_until_recompiled(capsys)


def test_check_says_stale_when_the_compiled_components_are_emptied(git_repo, capsys):
    with_state(git_repo)
    main(["current-state"])
    edit_compiled_components(git_repo, lambda rows: rows.clear())
    assert_stale_until_recompiled(capsys)


def test_check_says_stale_when_a_compiled_component_is_edited(git_repo, capsys):
    with_state(git_repo)
    main(["current-state"])
    edit_compiled_components(git_repo, lambda rows: rows[1].update(status="wired"))
    assert_stale_until_recompiled(capsys)


def test_check_names_the_description_first_when_components_and_findings_both_differ(git_repo, capsys):
    with_state(git_repo)
    main(["current-state"])
    edit_description(git_repo, "| built, not wired |", "| `wired` |")
    git_repo.write("docs/intake-findings.md", FINDINGS.replace("| ticketed |", "| fixed |"))
    capsys.readouterr()
    assert main(["current-state", "--check"]) == 1
    assert capsys.readouterr().out == NOT_THE_DESCRIPTION


def test_check_says_stale_with_the_build_error_when_the_live_state_cannot_be_built(git_repo, capsys):
    with_state(git_repo)
    main(["current-state"])
    compiled = (git_repo.root / "docs/current-state.json").read_text()
    edit_description(git_repo, "| `planned` |", "| maybe |")
    capsys.readouterr()
    assert main(["current-state", "--check"]) == 1  # returned, not raised: no traceback
    out, err = capsys.readouterr()
    assert out == "stale\nBilling v2: unknown status 'maybe' (one of: wired, built, not wired, planned)\n"
    assert err == ""
    assert (git_repo.root / "docs/current-state.json").read_text() == compiled


@pytest.mark.parametrize("name", ["src/plain.py", "src/café.py", "src/my file.py", 'src/"q".py'])
def test_check_warning_names_a_changed_source_whatever_characters_its_name_has(git_repo, capsys, name):
    with_state(git_repo, sd=SD_WITH_SOURCES)
    main(["current-state"])
    git_repo.write(name, "x = 1\n")
    git_repo.commit("add a source")
    capsys.readouterr()
    assert main(["current-state", "--check"]) == 0
    assert capsys.readouterr().out == "fresh\n" + SOURCES_WARNING.format(files=name)


def test_an_escaped_pipe_stays_in_its_cell():
    from rubric import currentstate
    from rubric.errors import GuardError

    text = SD.replace("| Serves `src/app.py::add` |", r"| Serves `a \| b` filters |")
    try:
        got = currentstate.components("sd.md", text)
    except GuardError as e:
        pytest.fail(f"the escaped pipe split its cell: {e}")
    assert [(c["name"], c["status"]) for c in got] == [
        ("API", "wired"),
        ("Exporter", "built, not wired"),
        ("Billing v2", "planned"),
    ]
    assert got[0]["does"] == r"Serves `a \| b` filters"


def test_a_commented_table_is_not_compiled():
    from rubric import currentstate

    example = (
        "<!-- An example row:\n\n| Component | What it does | Status |\n|-----------|--------------|--------|\n"
        "| Example | Not a real component | `wired` |\n-->\n\n"
    )
    text = SD.replace("| Component | What it does | Status |", example + "| Component | What it does | Status |", 1)
    got = currentstate.components("sd.md", text)
    assert [c["name"] for c in got] == ["API", "Exporter", "Billing v2"]
