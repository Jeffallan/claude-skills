import json
from pathlib import Path
import stat
import sys

import pytest
from rubric import metrics
from rubric.__main__ import main

REVIEW = "docs/specs/todo/demo/review"

# the rollup table the old review flow wrote; its reader went with the guard (v0.6.0)
ROLLUP_COLUMNS = (
    "ID",
    "Tier",
    "Suggested",
    "Sources",
    "Location",
    "Claim",
    "Verdict",
    "Proof",
    "Evidence",
    "Reason",
    "Tokens",
    "Minutes",
    "Status",
)


def transcript(path, messages):
    """Write a subagent transcript: (message id, usage, timestamp) per assistant entry."""
    lines = [{"type": "user", "timestamp": "2026-11-09T10:00:00.000Z", "message": {}}]
    for mid, usage, ts in messages:
        lines.append(
            {
                "type": "assistant",
                "timestamp": ts,
                "message": {"id": mid, "usage": usage},
            }
        )
    path.write_text("\n".join(json.dumps(x) for x in lines) + "\n")


FINDINGS = [
    {
        "id": "F3",
        "tier": "blocking",
        "suggested": "blocking",
        "sources": ["code-reviewer", "test-master"],
        "location": "src/app.py:1",
        "claim": "Races logout",
        "verdict": "confirmed",
        "proof": "ran",
        "evidence": "review/repro/F3.test.py, exit 1",
        "reason": "Stale token",
        "agent_id": "abc",
        "status": "open",
    },
    {
        "id": "F7",
        "tier": "warning",
        "suggested": "blocking",
        "sources": "security-reviewer",
        "location": "api.py:8",
        "claim": "Unvalidated id",
        "verdict": "rejected",
        "proof": "read",
        "evidence": "api.py:80",
        "reason": "Unreachable",
        "status": "wontfix",
    },
    {
        "id": "F9",
        "tier": "advisory",
        "suggested": "advisory",
        "sources": "test-master",
        "location": "t.py:2",
        "claim": "Untested | edge",
        "verdict": "unresolved",
        "proof": "none",
        "evidence": "-",
        "reason": "Could not run",
        "status": "open",
    },
]


def rollup(git_repo, capsys, findings=FINDINGS, extra=()):
    """review/rollup.md in the documented row format, as a spec reviewed before v0.6.0 holds it (the guard's
    `rollup` command was removed in v0.6.0)."""
    cols = ("id", "tier", "suggested", "sources", "location", "claim", "verdict", "proof", "evidence", "reason")
    head = "| ID | Tier | Suggested | Sources | Location | Claim | Verdict | Proof | Evidence | Reason | Tokens | Minutes | Status |"
    rows = [
        "| "
        + " | ".join(str(f.get(c, "-")).replace("|", "\\|") for c in cols)
        + f" | - | - | {f.get('status', 'open')} |"
        for f in findings
    ]
    git_repo.write(f"{REVIEW}/rollup.md", "\n".join(["# Rollup", "", head, "|" + "---|" * 13, *rows]) + "\n")
    capsys.readouterr()
    return 0


def table(git_repo):
    from rubric.plan import cells

    lines = (git_repo.root / REVIEW / "rollup.md").read_text().splitlines()
    rows = [cells(x) for x in lines if x.startswith("|")]
    header = rows[0]
    return {r[0]: dict(zip(header, r, strict=True)) for r in rows[2:]}


# rollup ---------------------------------------------------------------------------


# gate -----------------------------------------------------------------------------


def done_plan(git_repo, t2="Done", t2_note="-"):
    path = git_repo.root / "docs/specs/todo/demo/implementation-plan.md"
    text = path.read_text()
    text = text.replace("| T1 | Pending | - | - |", "| T1 | Done | 2026-11-10 | ok |")
    text = text.replace("| T2 | Pending | - | - |", f"| T2 | {t2} | - | {t2_note} |")
    text = text.replace("| T3 | Pending | - | - |", "| T3 | Done | 2026-11-10 | ok |")
    path.write_text(text)


def gate(capsys):
    code = main(["gate", "demo"])
    out = capsys.readouterr()
    return code, out.out + out.err


# metrics --------------------------------------------------------------------------


def fake_tool(bin_dir, name, output, code=0):
    body = f"#!{sys.executable}\nprint({output!r})\nraise SystemExit({code})\n"
    if sys.platform == "win32":
        py_path = bin_dir / f"{name}.py"
        py_path.write_text(body, encoding="utf-8")
        path = bin_dir / f"{name}.cmd"
        path.write_text(f'@echo off\r\n"{sys.executable}" "{py_path}" %*\r\n', encoding="utf-8")
        return str(path)
    path = bin_dir / name
    path.write_text(body, encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IEXEC)
    return str(path)


def test_metrics_runs_installed_tools_and_notes_missing_ones(git_repo, capsys, monkeypatch, tmp_path):
    base = git_repo.head()
    git_repo.write("src/app.py", "def add(a, b):\n    return a + b\n\n\ndef unused():\n    pass\n")
    git_repo.write("web/a.ts", "export const x = 1\n")
    git_repo.commit("work")
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    tools = {
        "vulture": fake_tool(bin_dir, "vulture", "src/app.py:5: unused function 'unused'", 3),
        "lizard": fake_tool(bin_dir, "lizard", "NLOC CCN\n2 1 add@1-2@src/app.py"),
    }
    monkeypatch.setattr(metrics.shutil, "which", lambda name: tools.get(name))
    assert main(["metrics", "demo", "--base", base]) == 0
    text = (git_repo.root / REVIEW / "metrics.md").read_text()
    assert "unused function 'unused'" in text
    assert "add@1-2@src/app.py" in text
    assert "jscpd: not installed" in text and "knip: not installed" in text
    assert "src/app.py" in text and "web/a.ts" in text


def test_metrics_with_no_tools_still_writes_the_file(git_repo, capsys, monkeypatch):
    base = git_repo.head()
    git_repo.write("src/app.py", "def add(a, b):\n    return a + b + 0\n")
    git_repo.write("web/a.ts", "export const x = 1\n")
    git_repo.commit("work")
    monkeypatch.setattr(metrics.shutil, "which", lambda name: None)
    assert main(["metrics", "demo", "--base", base]) == 3  # no tool ran: distinct from pass and refuse
    out = capsys.readouterr()
    assert "No metric tool ran (not installed: jscpd, knip, vulture, lizard)" in out.err
    text = (git_repo.root / REVIEW / "metrics.md").read_text()
    assert text.count("not installed, so this check did not run") == 4
    assert "No metric tool ran" in text


def test_metrics_json_names_each_tools_outcome(git_repo, capsys, monkeypatch, tmp_path):
    base = git_repo.head()
    git_repo.write("src/app.py", "def add(a, b):\n    return a + b + 0\n")
    git_repo.commit("work")
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    tools = {"lizard": fake_tool(bin_dir, "lizard", "ok")}
    monkeypatch.setattr(metrics.shutil, "which", lambda name: tools.get(name))
    assert main(["metrics", "demo", "--base", base, "--json"]) == 0
    got = json.loads(capsys.readouterr().out)
    assert got["tools"] == {"jscpd": "missing", "knip": "no-files", "vulture": "missing", "lizard": "ran"}
    assert got["ran"] == ["lizard"] and got["missing"] == ["jscpd", "vulture"]
    assert Path(got["path"]).as_posix().endswith("review/metrics.md")
    monkeypatch.setattr(metrics.shutil, "which", lambda name: None)
    assert main(["metrics", "demo", "--base", base, "--json"]) == 3
    got = json.loads(capsys.readouterr().out)
    assert got["ran"] == [] and got["missing"] == ["jscpd", "vulture", "lizard"]


def test_metrics_with_no_code_changed_is_not_a_missing_tool(git_repo, capsys, monkeypatch):
    base = git_repo.head()
    git_repo.write("README.md", "# hi\n")
    git_repo.commit("docs only")
    monkeypatch.setattr(metrics.shutil, "which", lambda name: None)
    assert main(["metrics", "demo", "--base", base]) == 0


def test_metrics_skips_tools_for_languages_the_diff_lacks(git_repo, capsys, monkeypatch):
    base = git_repo.head()
    git_repo.write("web/a.ts", "export const x = 1\n")
    git_repo.commit("ts only")
    monkeypatch.setattr(metrics.shutil, "which", lambda name: None)
    assert main(["metrics", "demo", "--base", base]) == 3  # jscpd and knip read .ts and are missing
    text = (git_repo.root / REVIEW / "metrics.md").read_text()
    assert "vulture: no changed files it reads" in text and "vulture: not installed" not in text
    assert "knip: not installed" in text


# decisions export / import ---------------------------------------------------------


def decided_and_exported(git_repo, capsys):
    """F7 decided by the owner, the decisions exported, then the local store lost (a fresh clone)."""
    done_plan(git_repo)
    rollup(git_repo, capsys, [dict(FINDINGS[0], status="fixed-verified"), FINDINGS[1]])
    main(["decide", "F7", "rejection-accepted", "--spec", "demo"])
    main(["decide", "X1", "wontfix", "--spec", "other"])
    assert main(["decisions", "export", "demo"]) == 0
    capsys.readouterr()
    (git_repo.guard / "decisions.jsonl").unlink()
    return git_repo.root / REVIEW / "decisions.jsonl"


def test_decisions_export_writes_the_specs_records_to_review(git_repo, capsys):
    done_plan(git_repo, t2="Blocked", t2_note="needs a decision")
    rollup(git_repo, capsys)
    main(["decide", "T2", "accepted", "--spec", "demo"])
    main(["decide", "F7", "wontfix", "--spec", "demo"])
    main(["decide", "X1", "wontfix", "--spec", "other"])
    assert main(["decisions", "export", "demo"]) == 0
    assert "2 decisions" in capsys.readouterr().out
    recs = [json.loads(x) for x in (git_repo.root / REVIEW / "decisions.jsonl").read_text().splitlines()]
    assert [(r["row"], r["spec"]) for r in recs] == [("T2", "demo"), ("F7", "demo")]


def test_decisions_import_is_idempotent(git_repo, capsys):
    decided_and_exported(git_repo, capsys)
    main(["decisions", "import", "demo"])
    assert main(["decisions", "import", "demo"]) == 0
    assert "nothing to import" in capsys.readouterr().out
    assert len((git_repo.guard / "decisions.jsonl").read_text().splitlines()) == 1


def test_an_imported_older_decision_does_not_override_a_newer_local_one(git_repo, capsys):
    exported = git_repo.write(
        f"{REVIEW}/decisions.jsonl",
        json.dumps({"row": "F7", "status": "wontfix", "spec": "demo", "at": "2026-01-01T00:00:00+00:00"}) + "\n",
    )
    rollup(git_repo, capsys)
    main(["decide", "F7", "accepted", "--spec", "demo"])
    main(["decisions", "import", "demo"])
    from rubric import decisions

    assert decisions.latest(git_repo.root, "demo")["F7"] == "accepted"
    assert exported.is_file()


# revoking a decision ----------------------------------------------------------------


def test_a_later_decision_replaces_a_revoked_one(git_repo, capsys):
    from rubric import decisions

    rollup(git_repo, capsys)
    for status in ("wontfix", "revoke", "rejection-accepted"):
        main(["decide", "F7", status, "--spec", "demo"])
    assert decisions.latest(git_repo.root, "demo")["F7"] == "rejection-accepted"


# assumptions a goal run changed -----------------------------------------------------

ASSUMPTIONS = """# Assumptions: demo

**Checked:** 2026-12-05 against `docs/current-state.json` built at abc1234

| ID | Ticket | Kind | Assumption | Quoted from | Checked against | Verdict | Source | Decision |
|----|--------|------|------------|-------------|-----------------|---------|--------|----------|
| demo:A1 | T1 | component | The worker is wired | overview.md | components: Worker | holds | components: Worker | - |
| demo:A2 | T2 | interface | `add` takes two ints | overview.md | src/app.py::add | unknown | - | - |
"""
CHANGED = """
## Changed during the run

| ID | Ticket | Assumption | Found | Did |
|----|--------|------------|-------|-----|
| demo:R1 | T1 | demo:A1 | The worker has no caller | Called it from the scheduler, inside T1's steps |
| demo:R2 | T3 | new | The config key is `units`, not `unit` | Read `units` |
"""


def ready_for_gate(git_repo, capsys, assumptions):
    done_plan(git_repo)
    rollup(git_repo, capsys, [dict(FINDINGS[0], status="fixed-verified")])
    if assumptions is not None:
        git_repo.write("docs/specs/todo/demo/assumptions.md", assumptions)


# rows the old reader dropped ------------------------------------------------------------

HEAD = "\n## Changed during the run\n\n"
TH = "| ID | Ticket | Assumption | Found | Did |\n|----|--------|------------|-------|-----|\n"
R = {n: f"| demo:R{n} | T1 | new | found {n} | did {n} |\n" for n in range(1, 6)}
FENCE = "```"
# ASSUMPTIONS is 8 lines, so a shape's first line is line 9 of the file.


# a changed row removed after it was recorded -----------------------------------------

A_MD = "docs/specs/todo/demo/assumptions.md"
ONE_ROW = "\n".join(CHANGED.splitlines()[:-1]) + "\n"  # demo:R1 only
NO_ROWS = "\n".join(CHANGED.splitlines()[:-2]) + "\n"  # the section and its header, no row
REMOVED = "- demo:R1: a changed-assumption row was removed from assumptions.md in {}; restore it"


# a ruling covers the row it was given for, and nothing else -------------------------

A_PATH = "docs/specs/todo/demo/assumptions.md"


def store(git_repo):
    return [json.loads(x) for x in (git_repo.guard / "decisions.jsonl").read_text().splitlines()]


def test_decide_refuses_a_changed_row_without_the_spec(git_repo, capsys):
    ready_for_gate(git_repo, capsys, ASSUMPTIONS + CHANGED)
    assert main(["decide", "demo:R1", "accepted"]) == 1
    assert (
        "demo:R1 is a changed assumption: its ruling is bound to the row, so name the spec "
        "(`rubric decide demo:R1 accepted --spec <spec-name>`)"
    ) in capsys.readouterr().err
    assert not (git_repo.guard / "decisions.jsonl").exists()


def test_decide_refuses_a_changed_row_that_is_not_in_the_file(git_repo, capsys):
    ready_for_gate(git_repo, capsys, ASSUMPTIONS + CHANGED)
    assert main(["decide", "demo:R9", "accepted", "--spec", "demo"]) == 1
    err = capsys.readouterr().err
    assert 'demo:R9 is not a row under "## Changed during the run" in' in err and "assumptions.md" in err
    assert main(["decide", "other:R1", "accepted", "--spec", "demo"]) == 1
    assert "other:R1 is not a row under" in capsys.readouterr().err
    assert not (git_repo.guard / "decisions.jsonl").exists()


# rv-15: no blind lines in the row reader or the history check ------------------------

# ASSUMPTIONS is 8 lines, so a shape's first line is line 9 of the file.


GONE = "- {}: a changed-assumption row was removed from assumptions.md in {}; restore it".format


# every owner decision covers the content it was given for (rv-13) -------------------

FIXED = dict(FINDINGS[0], status="fixed-verified")
BLOCKER = dict(FINDINGS[1], status="open")  # F7: warning, suggested blocking
# One row of each kind, and the status that clears it.
EACH = {
    "finding": ("F7", "wontfix"),
    "feedback": ("P1", "answered"),
    "ticket": ("T2", "accepted"),
    "changed": ("demo:R1", "accepted"),
}


def feedback_file(git_repo, round_no=1, row_id="P1", claim="Rename x", location="a.py:1", status="open"):
    header = "| " + " | ".join(ROLLUP_COLUMNS) + " |\n|" + "---|" * len(ROLLUP_COLUMNS)
    row = f"| {row_id} | advisory | advisory | reviewer | {location} | {claim} | - | - | link | - | - | - | {status} |"
    git_repo.write(f"{REVIEW}/pr-feedback-{round_no}.md", f"# PR feedback, round {round_no}\n\n{header}\n{row}\n")


def decide(capsys, *args):
    code = main(["decide", *args])
    out = capsys.readouterr()
    return code, out.out + out.err


def refused(out):
    return [line[2:] for line in out.splitlines() if line.startswith("- ")]


def one_of_each(git_repo, capsys):
    """A spec with one row of each kind waiting for the owner: F7, P1, the Blocked T2 and demo:R1."""
    done_plan(git_repo, t2="Blocked", t2_note="waiting for the vendor")
    rollup(git_repo, capsys, [FIXED, BLOCKER])
    feedback_file(git_repo)
    git_repo.write(A_PATH, ASSUMPTIONS + HEAD + TH + R[1])


@pytest.mark.parametrize("row, status", EACH.values(), ids=list(EACH))
def test_decide_refuses_every_kind_without_a_spec(git_repo, capsys, row, status):
    one_of_each(git_repo, capsys)
    for asked in (status, "revoke"):
        code, err = decide(capsys, row, asked)
        assert code == 1 and f"so name the spec (`rubric decide {row} {asked} --spec <spec-name>`)" in err
    assert not (git_repo.guard / "decisions.jsonl").exists()


@pytest.mark.parametrize(
    "row, status",
    [("F99", "wontfix"), ("P9", "answered"), ("T1", "accepted"), ("T9", "accepted"), ("f7", "wontfix")],
)
def test_decide_refuses_an_id_the_spec_does_not_hold(git_repo, capsys, row, status):
    one_of_each(git_repo, capsys)  # T1 is Done: only a Blocked ticket takes a decision
    code, err = decide(capsys, row, status, "--spec", "demo")
    assert code == 1
    assert (
        f"{row} is not in demo: no finding in review/rollup.md, PR-feedback row, Blocked ticket "
        "or changed-assumption row has that id"
    ) in err
    assert not (git_repo.guard / "decisions.jsonl").exists()


def test_decide_refuses_an_id_two_kinds_share(git_repo, capsys):
    one_of_each(git_repo, capsys)
    feedback_file(git_repo, row_id="T2")
    code, err = decide(capsys, "T2", "accepted", "--spec", "demo")
    assert code == 1
    assert "T2 is a PR-feedback row and a Blocked ticket in demo; give each its own id before the owner rules" in err
    assert not (git_repo.guard / "decisions.jsonl").exists()


# a decision an older guard recorded keeps counting, with a warning (rv-13) -----------

# Every (kind, id, status) v0.5.4 cleared a row with.


def only(git_repo, capsys, kind):
    """The spec of `one_of_each` with every row but this kind's decided by this guard."""
    one_of_each(git_repo, capsys)
    for other, (row, status) in EACH.items():
        if other != kind:
            assert decide(capsys, row, status, "--spec", "demo")[0] == 0


# a PR-feedback row is identified by its round and its id (rv-22) ---------------------

NAME_THE_ROUND = (
    "P1 is a PR-feedback row in rounds 1 and 2 of demo; name the round (`rubric decide P1 {} --spec demo --round <n>`)"
).format
SECOND = "Second round"


def two_rounds(git_repo, capsys):
    """A spec whose only open rows are a P1 in round 1 (`Rename x`) and another P1 in round 2 (`Second round`)."""
    done_plan(git_repo)
    rollup(git_repo, capsys, [FIXED])
    feedback_file(git_repo)
    feedback_file(git_repo, round_no=2, claim=SECOND, location="b.py:2")


def decide_in(capsys, *args):
    """`rubric decide`, with its exit code when the arguments are refused too, and the lines it printed."""
    try:
        code = main(["decide", *args, "--spec", "demo"])
    except SystemExit as stop:
        code = stop.code
    out = capsys.readouterr()
    return code, (out.out + out.err).splitlines()


def stored(git_repo):
    """(row, status, round) of every record in the store, in order."""
    if not (git_repo.guard / "decisions.jsonl").is_file():
        return []
    return [(r["row"], r["status"], r.get("round")) for r in store(git_repo)]


@pytest.mark.parametrize("status", ["wontfix", "answered", "revoke"])
def test_decide_without_a_round_on_an_id_in_two_rounds_names_the_rounds_and_the_command(git_repo, capsys, status):
    two_rounds(git_repo, capsys)
    code, lines = decide_in(capsys, "P1", status)
    assert (code, lines) == (1, [NAME_THE_ROUND(status)])
    assert stored(git_repo) == []


@pytest.mark.parametrize("status", ["wontfix", "revoke"])
def test_decide_refuses_a_round_that_holds_no_row_with_the_id(git_repo, capsys, status):
    two_rounds(git_repo, capsys)
    feedback_file(git_repo, round_no=3, row_id="P2", claim="Third round")
    code, lines = decide_in(capsys, "P1", status, "--round", "3")
    assert (code, lines) == (
        1,
        ["P1 is not a PR-feedback row in round 3 of demo; it is in rounds 1 and 2"],
    )
    code, lines = decide_in(capsys, "P2", status, "--round", "1")
    assert (code, lines) == (1, ["P2 is not a PR-feedback row in round 1 of demo; it is in round 3"])
    assert stored(git_repo) == []


@pytest.mark.parametrize("row", ["F7", "T2", "demo:R1", "P9"])
@pytest.mark.parametrize("status", ["accepted", "wontfix", "revoke"])
def test_decide_refuses_a_round_for_an_id_that_is_no_pr_feedback_row(git_repo, capsys, row, status):
    one_of_each(git_repo, capsys)
    code, lines = decide_in(capsys, row, status, "--round", "1")
    assert code == 1
    assert lines == [f"--round names a PR-feedback round, and {row} is not a PR-feedback row in demo"]
    assert stored(git_repo) == []


def test_decide_on_an_id_in_one_round_needs_no_flag_and_records_the_round(git_repo, capsys):
    done_plan(git_repo)
    rollup(git_repo, capsys, [FIXED])
    feedback_file(git_repo, round_no=2, row_id="P4")
    code, lines = decide_in(capsys, "P4", "answered")
    assert (code, lines[0].split(" (")[0]) == (0, "recorded P4: answered, round 2")
    assert stored(git_repo) == [("P4", "answered", "2")]


def test_import_refuses_a_record_whose_round_is_not_text_and_adds_nothing(git_repo, capsys):
    two_rounds(git_repo, capsys)
    assert decide_in(capsys, "P1", "wontfix", "--round", "1")[0] == 0
    good = store(git_repo)[0]
    bad = {**good, "round": 2, "at": "2026-12-01T00:00:00+00:00"}
    exported = git_repo.write(f"{REVIEW}/decisions.jsonl", json.dumps(good) + "\n" + json.dumps(bad) + "\n")
    (git_repo.guard / "decisions.jsonl").unlink()
    assert main(["decisions", "import", "demo"]) == 1
    assert capsys.readouterr().err == f"{exported} holds a record that is not an owner decision: {bad}\n"
    assert stored(git_repo) == []
