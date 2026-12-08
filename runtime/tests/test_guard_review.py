import json
from pathlib import Path
import stat
import sys

import pytest
from ticket_guard import evidence, metrics, review
from ticket_guard.__main__ import main

REVIEW = "docs/specs/todo/demo/review"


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


U = {
    "input_tokens": 10,
    "output_tokens": 90,
    "cache_read_input_tokens": 300_000,
    "cache_creation_input_tokens": 1_900,
}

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
    tdir = git_repo.root.parent / "subagents"
    tdir.mkdir(exist_ok=True)
    transcript(
        tdir / "agent-abc.jsonl",
        [
            ("m1", U, "2026-11-09T10:01:00.000Z"),
            ("m1", U, "2026-11-09T10:01:00.500Z"),  # one message split in two entries
            ("m2", U, "2026-11-09T10:06:10.000Z"),
        ],
    )
    verdicts = git_repo.root.parent / "verdicts.json"
    verdicts.write_text(json.dumps(findings))
    code = main(
        [
            "rollup",
            "demo",
            "--verdicts",
            str(verdicts),
            "--transcripts",
            str(tdir),
            *extra,
        ]
    )
    capsys.readouterr()
    return code


def table(git_repo):
    from ticket_guard.plan import cells

    lines = (git_repo.root / REVIEW / "rollup.md").read_text().splitlines()
    rows = [cells(x) for x in lines if x.startswith("|")]
    header = rows[0]
    return {r[0]: dict(zip(header, r, strict=True)) for r in rows[2:]}


# rollup ---------------------------------------------------------------------------


def test_rollup_lists_every_finding_with_cost_from_the_transcript(git_repo, capsys):
    assert rollup(git_repo, capsys) == 0
    rows = table(git_repo)
    assert list(rows) == ["F3", "F7", "F9"]
    f3 = rows["F3"]
    assert f3["Sources"] == "code-reviewer, test-master"
    assert f3["Tokens"] == "604,000"  # 2 messages x 302,000, the split entry counted once
    assert f3["Minutes"] == "6"  # 10:00:00 brief to 10:06:10 last reply
    assert rows["F9"]["Tokens"] == "-"
    assert rows["F9"]["Claim"] == "Untested \\| edge"


def test_rollup_counts_a_shared_verifier_once(git_repo, capsys):
    batch = [dict(FINDINGS[2], id=f"A{n}", agent_id="abc", tier="advisory") for n in (1, 2, 3)]
    assert rollup(git_repo, capsys, findings=batch) == 0
    rows = table(git_repo)
    assert (rows["A1"]["Tokens"], rows["A1"]["Minutes"]) == ("604,000", "6")
    for other in ("A2", "A3"):
        assert rows[other]["Tokens"] == rows[other]["Minutes"] == "shared with A1"


def test_rollup_takes_owner_statuses_only_from_decisions(git_repo, capsys):
    rollup(git_repo, capsys)
    assert table(git_repo)["F7"]["Status"] == "open"
    main(["decide", "F7", "wontfix", "--spec", "demo"])
    rollup(git_repo, capsys)
    assert table(git_repo)["F7"]["Status"] == "wontfix"


def test_rollup_rejects_findings_without_an_id(git_repo, capsys):
    verdicts = git_repo.root.parent / "v.json"
    verdicts.write_text(json.dumps([{"tier": "blocking"}]))
    assert main(["rollup", "demo", "--verdicts", str(verdicts)]) == 1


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


def test_gate_refuses_open_blocking_rows(git_repo, capsys):
    done_plan(git_repo)
    rollup(git_repo, capsys)
    code, out = gate(capsys)
    assert code == 1
    assert "F3" in out and "F7" in out and "F9" not in out


def test_gate_passes_fixed_verified_and_logged_owner_statuses(git_repo, capsys):
    done_plan(git_repo)
    findings = [dict(FINDINGS[0], status="fixed-verified"), FINDINGS[1], FINDINGS[2]]
    rollup(git_repo, capsys, findings)
    main(["decide", "F7", "rejection-accepted", "--spec", "demo"])
    capsys.readouterr()
    code, out = gate(capsys)
    assert code == 0, out


def test_gate_ignores_owner_statuses_edited_into_the_markdown(git_repo, capsys):
    done_plan(git_repo)
    rollup(git_repo, capsys, [dict(FINDINGS[0], status="fixed-verified")])
    path = git_repo.root / REVIEW / "rollup.md"
    path.write_text(path.read_text().replace("fixed-verified", "wontfix"))
    code, out = gate(capsys)
    assert code == 1 and "F3" in out


def test_gate_refuses_blocked_tickets_until_accepted(git_repo, capsys):
    done_plan(git_repo, t2="Blocked", t2_note="needs a decision")
    rollup(git_repo, capsys, [dict(FINDINGS[0], status="fixed-verified")])
    code, out = gate(capsys)
    assert code == 1 and "T2" in out
    main(["decide", "T2", "accepted", "--spec", "demo"])
    assert gate(capsys)[0] == 0


def test_gate_refuses_unfinished_tickets(git_repo, capsys):
    rollup(git_repo, capsys, [dict(FINDINGS[0], status="fixed-verified")])
    code, out = gate(capsys)
    assert code == 1 and "T1" in out and "Pending" in out


def test_gate_fails_closed_without_a_rollup(git_repo, capsys):
    done_plan(git_repo)
    code, out = gate(capsys)
    assert code == 2 and "rollup" in out


def test_gate_lists_readiness_blocked_tickets(git_repo, capsys):
    done_plan(git_repo)
    rollup(git_repo, capsys, [dict(FINDINGS[0], status="fixed-verified")])
    git_repo.write(
        "docs/specs/todo/demo/overview.md",
        "# Demo\n\n**Spec:** demo\n\n## Readiness\n\n| Ticket | Readiness | Note |\n"
        "|---|---|---|\n| T1 | Ready | - |\n| T8 | Blocked: question | Which DB? |\n",
    )
    code, out = gate(capsys)
    assert code == 0 and "T8" in out and "Which DB?" in out


def test_gate_labels_a_ticket_blocked_during_a_run_as_blocked(git_repo, capsys, monkeypatch):
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "owner-1")  # the owner decides in a session of their own
    done_plan(git_repo, t2="Blocked", t2_note="docs/units.md never written")
    rollup(git_repo, capsys, [dict(FINDINGS[0], status="fixed-verified")])
    git_repo.write(
        "docs/specs/todo/demo/overview.md",
        "# Demo\n\n## Readiness\n\n| Ticket | Readiness | Note |\n"
        "|---|---|---|\n| T2 | Blocked | fix round |\n| T8 | Blocked: question | Which DB? |\n",
    )
    evidence.append(git_repo.root, "T2", "marker_start", mode="goal", start_sha=git_repo.head())
    assert main(["decide", "T2", "accepted", "--spec", "demo"]) == 0
    code, out = gate(capsys)
    assert code == 0
    assert "Blocked during a run: T2 (docs/units.md never written)" in out
    assert "never entered the run: T2" not in out
    assert "Readiness-blocked, never entered the run: T8" in out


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


def pr_feedback(git_repo, status, row_id="P1"):
    header = "| " + " | ".join(review.COLUMNS) + " |\n|" + "---|" * len(review.COLUMNS)
    row = f"| {row_id} | advisory | advisory | reviewer | a.py:1 | Rename x | - | - | link | - | - | - | {status} |"
    git_repo.write(f"{REVIEW}/pr-feedback-1.md", f"# PR feedback, round 1\n\n{header}\n{row}\n")


def test_gate_refuses_pr_feedback_rows_not_fixed_verified(git_repo, capsys):
    done_plan(git_repo)
    rollup(git_repo, capsys, [dict(FINDINGS[0], status="fixed-verified")])
    pr_feedback(git_repo, "open")
    code, out = gate(capsys)
    assert code == 1 and "P1" in out and "pr-feedback-1.md" in out
    pr_feedback(git_repo, "fixed-verified")
    assert gate(capsys)[0] == 0


def test_gate_accepts_logged_owner_status_on_pr_feedback(git_repo, capsys):
    done_plan(git_repo)
    rollup(git_repo, capsys, [dict(FINDINGS[0], status="fixed-verified")])
    pr_feedback(git_repo, "wontfix")
    assert gate(capsys)[0] == 1  # markdown alone is not trusted
    main(["decide", "P1", "wontfix", "--spec", "demo"])
    assert gate(capsys)[0] == 0


def test_answered_closes_pr_feedback_questions_but_not_review_findings(git_repo, capsys):
    done_plan(git_repo)
    rollup(git_repo, capsys, [FINDINGS[0]])
    pr_feedback(git_repo, "open", row_id="P2")
    main(["decide", "P2", "answered", "--spec", "demo"])
    main(["decide", "F3", "answered", "--spec", "demo"])
    capsys.readouterr()
    code, out = gate(capsys)
    assert code == 1 and "F3" in out and "P2" not in out


def test_rollup_reads_transcripts_from_several_folders(git_repo, capsys):
    """Verifier transcripts span sessions: --transcripts repeats, and each folder is searched."""
    other = git_repo.root.parent / "session-2"
    other.mkdir()
    transcript(other / "agent-def.jsonl", [("m9", U, "2026-11-09T10:03:00.000Z")])
    batch = [dict(FINDINGS[2], id="S2", agent_id="def", tier="advisory")]
    assert rollup(git_repo, capsys, FINDINGS + batch, extra=("--transcripts", str(other))) == 0
    rows = table(git_repo)
    assert rows["F3"]["Tokens"] == "604,000"  # still found in the first folder
    assert rows["S2"]["Tokens"] == "302,000"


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


def test_decisions_import_into_a_fresh_store_makes_the_gate_pass(git_repo, capsys):
    exported = decided_and_exported(git_repo, capsys)
    assert gate(capsys)[0] == 1
    assert main(["decisions", "import", "demo"]) == 0
    assert "F7" in capsys.readouterr().out
    rec = json.loads((git_repo.guard / "decisions.jsonl").read_text())
    assert rec["imported_from"] == str(exported)
    assert gate(capsys)[0] == 0


def test_decisions_import_is_idempotent(git_repo, capsys):
    decided_and_exported(git_repo, capsys)
    main(["decisions", "import", "demo"])
    assert main(["decisions", "import", "demo"]) == 0
    assert "nothing to import" in capsys.readouterr().out
    assert len((git_repo.guard / "decisions.jsonl").read_text().splitlines()) == 1


def test_decisions_import_refuses_in_goal_mode(git_repo, capsys):
    from ticket_guard import marker

    decided_and_exported(git_repo, capsys)
    git_repo.commit("review")
    marker.start(git_repo.root, "demo", "T1", "goal")
    assert main(["decisions", "import", "demo"]) == 1
    assert "attended" in capsys.readouterr().err
    assert not (git_repo.guard / "decisions.jsonl").exists()


def test_gate_hints_at_import_when_the_committed_decisions_would_satisfy_it(git_repo, capsys):
    decided_and_exported(git_repo, capsys)
    code, out = gate(capsys)
    assert code == 1 and "guard decisions import demo" in out


def test_gate_gives_no_import_hint_when_the_export_would_not_help(git_repo, capsys):
    done_plan(git_repo)
    rollup(git_repo, capsys)
    code, out = gate(capsys)
    assert code == 1 and "decisions import" not in out


def test_an_imported_older_decision_does_not_override_a_newer_local_one(git_repo, capsys):
    exported = git_repo.write(
        f"{REVIEW}/decisions.jsonl",
        json.dumps({"row": "F7", "status": "wontfix", "spec": "demo", "at": "2026-01-01T00:00:00+00:00"}) + "\n",
    )
    rollup(git_repo, capsys)
    main(["decide", "F7", "accepted", "--spec", "demo"])
    main(["decisions", "import", "demo"])
    from ticket_guard import decisions

    assert decisions.latest(git_repo.root, "demo")["F7"] == "accepted"
    assert exported.is_file()


# revoking a decision ----------------------------------------------------------------


def test_revoke_withdraws_an_owner_decision_and_keeps_the_history(git_repo, capsys):
    done_plan(git_repo)
    fixed = dict(FINDINGS[0], status="fixed-verified")
    rollup(git_repo, capsys, [fixed, dict(FINDINGS[1], status="fixed-verified")])
    main(["decide", "F7", "wontfix", "--spec", "demo"])
    rollup(git_repo, capsys, [fixed, dict(FINDINGS[1], status="fixed-verified")])
    assert table(git_repo)["F7"]["Status"] == "wontfix"  # the owner status hides the verified fix
    assert main(["decide", "F7", "revoke", "--spec", "demo"]) == 0
    assert "recorded F7: revoke" in capsys.readouterr().out
    rollup(git_repo, capsys, [fixed, dict(FINDINGS[1], status="fixed-verified")])
    assert table(git_repo)["F7"]["Status"] == "fixed-verified"
    assert gate(capsys)[0] == 0
    rollup(git_repo, capsys, [fixed, dict(FINDINGS[1], status="open")])
    code, out = gate(capsys)
    assert code == 1 and "F7" in out  # with no fix, the revoked row blocks again
    store = [json.loads(x) for x in (git_repo.guard / "decisions.jsonl").read_text().splitlines()]
    assert [r["status"] for r in store] == ["wontfix", "revoke"]
    main(["decisions", "export", "demo"])
    exported = [json.loads(x) for x in (git_repo.root / REVIEW / "decisions.jsonl").read_text().splitlines()]
    assert [r["status"] for r in exported] == ["wontfix", "revoke"]


def test_a_later_decision_replaces_a_revoked_one(git_repo, capsys):
    from ticket_guard import decisions

    rollup(git_repo, capsys)
    for status in ("wontfix", "revoke", "rejection-accepted"):
        main(["decide", "F7", status, "--spec", "demo"])
    assert decisions.latest(git_repo.root, "demo")["F7"] == "rejection-accepted"


def test_revoke_is_refused_in_goal_mode(git_repo, capsys):
    from ticket_guard import marker

    rollup(git_repo, capsys)
    git_repo.commit("review")
    main(["decide", "F7", "wontfix", "--spec", "demo"])
    marker.start(git_repo.root, "demo", "T1", "goal")
    assert main(["decide", "F7", "revoke", "--spec", "demo"]) == 1
    assert "attended" in capsys.readouterr().err
    assert len((git_repo.guard / "decisions.jsonl").read_text().splitlines()) == 1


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


def test_gate_refuses_an_assumption_the_run_changed_until_the_owner_accepts_it(git_repo, capsys):
    ready_for_gate(git_repo, capsys, ASSUMPTIONS + CHANGED)
    code, out = gate(capsys)
    assert code == 1
    assert "demo:R1" in out and "demo:R2" in out and "The worker has no caller" in out
    assert "demo:A1:" not in out and "demo:A2" not in out  # checked at planning, not the run's rows
    main(["decide", "demo:R1", "accepted", "--spec", "demo"])
    capsys.readouterr()  # drop decide's own line, which names the row
    code, out = gate(capsys)
    assert code == 1 and "demo:R2" in out and "demo:R1" not in out
    main(["decide", "demo:R2", "accepted", "--spec", "demo"])
    assert gate(capsys)[0] == 0


def test_gate_ignores_an_acceptance_written_into_the_assumptions_file(git_repo, capsys):
    edited = CHANGED.replace("| Did |", "| Did | Review |").replace("|-----|\n", "|-----|---|\n")
    edited = edited.replace("T1's steps |", "T1's steps | accepted |").replace(
        "Read `units` |", "Read `units` | accepted |"
    )
    ready_for_gate(git_repo, capsys, ASSUMPTIONS + edited)
    code, out = gate(capsys)
    assert code == 1 and "demo:R1" in out


def test_gate_passes_when_the_run_changed_no_assumption(git_repo, capsys):
    ready_for_gate(git_repo, capsys, ASSUMPTIONS)
    assert gate(capsys)[0] == 0
    ready_for_gate(git_repo, capsys, ASSUMPTIONS + "\n## Changed during the run\n\nNone.\n")
    assert gate(capsys)[0] == 0


def test_gate_passes_a_spec_planned_before_the_assumptions_file_existed(git_repo, capsys):
    ready_for_gate(git_repo, capsys, None)
    assert gate(capsys)[0] == 0


# rows the old reader dropped ------------------------------------------------------------

HEAD = "\n## Changed during the run\n\n"
TH = "| ID | Ticket | Assumption | Found | Did |\n|----|--------|------------|-------|-----|\n"
R = {n: f"| demo:R{n} | T1 | new | found {n} | did {n} |\n" for n in range(1, 6)}
FENCE = "```"
UNDECIDED = "demo:R{}: the run changed an assumption (found {})".format
NO_SEPARATOR = "assumptions.md:{}: a changed-assumption row the gate cannot read (no separator row)".format
OUTSIDE = "assumptions.md:{}: demo:R1 is outside a changed-assumption table the gate can read".format
# ASSUMPTIONS is 8 lines, so a shape's first line is line 9 of the file.
DROPPED_SHAPES = {
    "heading at level 3": ("\n### Changed during the run\n\n" + TH + R[1], (), [UNDECIDED(1, 1)]),
    "heading with a suffix": ("\n## Changed during the run (T3)\n\n" + TH + R[1], (), [UNDECIDED(1, 1)]),
    "heading with a trailing colon": ("\n## Changed during the run:\n\n" + TH + R[1], (), [UNDECIDED(1, 1)]),
    "bold line for a heading": ("\n**Changed during the run**\n\n" + TH + R[1], (), [OUTSIDE(14)]),
    "table with no heading": ("\n" + TH + R[1], (), [OUTSIDE(12)]),
    "blank line before an appended row": (
        HEAD + TH + R[1] + R[2] + "\n" + R[3],
        ("demo:R1", "demo:R2"),
        [NO_SEPARATOR(17)],
    ),
    "blank line between the separator and the first row": (HEAD + TH + "\n" + R[1], (), [NO_SEPARATOR(15)]),
    "header and a row with no separator": (
        HEAD + TH.splitlines()[0] + "\n" + R[1],
        (),
        [NO_SEPARATOR(12), NO_SEPARATOR(13)],
    ),
    "rows with no header and no separator": (
        HEAD + R[3] + R[4] + R[5],
        (),
        [NO_SEPARATOR(12), NO_SEPARATOR(13), NO_SEPARATOR(14)],
    ),
    "second table under the heading": (HEAD + TH + "\n" + TH + R[1], (), [UNDECIDED(1, 1)]),
    "row behind an unrelated first table": (
        HEAD + "| Note | Value |\n|---|---|\n| a | b |\n\n" + TH + R[1],
        (),
        [UNDECIDED(1, 1)],
    ),
    "heading twice, the first with None.": (HEAD + "None.\n" + HEAD + TH + R[1], (), [UNDECIDED(1, 1)]),
    "fenced example of the section earlier in the file": (
        f"\n{FENCE}markdown\n## Changed during the run\n\n{TH}{FENCE}\n" + HEAD + TH + R[1],
        (),
        [UNDECIDED(1, 1)],
    ),
    "fenced example table under the heading": (
        HEAD + f"{FENCE}markdown\n{TH}{FENCE}\n\n" + TH + R[1],
        (),
        [UNDECIDED(1, 1)],
    ),
    "line break inside a cell": (
        HEAD + TH + R[1] + R[2] + "| demo:R3 | T1 | new | found\n3 | did |\n" + R[4],
        ("demo:R1", "demo:R2", "demo:R3"),
        [
            "assumptions.md:16: a changed-assumption row the gate cannot read (4 cells, the header has 5)",
            NO_SEPARATOR(18),
        ],
    ),
}


def accept(capsys, *ids):
    for row_id in ids:
        assert main(["decide", row_id, "accepted", "--spec", "demo"]) == 0
    capsys.readouterr()  # drop decide's own lines, which name the rows


@pytest.mark.parametrize("shape", DROPPED_SHAPES)
def test_gate_refuses_a_changed_assumption_row_however_the_section_is_written(git_repo, capsys, shape):
    text, accepted, expected = DROPPED_SHAPES[shape]
    ready_for_gate(git_repo, capsys, ASSUMPTIONS + text)
    accept(capsys, *accepted)
    code, out = gate(capsys)
    assert (code, [line for line in expected if line not in out]) == (1, []), out


def test_gate_reads_a_well_formed_changed_table_without_an_unreadable_refusal(git_repo, capsys):
    ready_for_gate(git_repo, capsys, ASSUMPTIONS + HEAD + TH + R[1] + R[2] + R[3])
    accept(capsys, "demo:R1", "demo:R2")
    code, out = gate(capsys)
    assert code == 1 and UNDECIDED(3, 3) in out
    assert "demo:R1" not in out and "demo:R2" not in out and "assumptions.md:" not in out
    accept(capsys, "demo:R3")
    assert gate(capsys) == (0, "gate passed for demo\n")


@pytest.mark.parametrize("body", ["", "None.\n", "Nothing changed in this run.\n\n### Notes\n\nNone.\n"])
def test_gate_passes_a_changed_section_that_holds_no_rows(git_repo, capsys, body):
    ready_for_gate(git_repo, capsys, ASSUMPTIONS + HEAD + body)
    assert gate(capsys) == (0, "gate passed for demo\n")


# a changed row removed after it was recorded -----------------------------------------

A_MD = "docs/specs/todo/demo/assumptions.md"
ONE_ROW = "\n".join(CHANGED.splitlines()[:-1]) + "\n"  # demo:R1 only
NO_ROWS = "\n".join(CHANGED.splitlines()[:-2]) + "\n"  # the section and its header, no row
REMOVED = "- demo:R1: a changed-assumption row was removed from assumptions.md in {}; restore it"


def test_gate_refuses_a_changed_row_a_later_commit_deleted_until_the_owner_accepts_it(git_repo, capsys):
    ready_for_gate(git_repo, capsys, ASSUMPTIONS + ONE_ROW)
    git_repo.commit("T1 records demo:R1")
    git_repo.write(A_MD, ASSUMPTIONS + NO_ROWS)
    dropped = git_repo.commit("drop the row, keep the section")

    code, out = gate(capsys)

    assert code == 1
    assert REMOVED.format(dropped[:12]) in out
    assert "`guard decide demo:R1 accepted --spec demo`" in out
    assert main(["decide", "demo:R1", "accepted", "--spec", "demo"]) == 0
    capsys.readouterr()
    assert gate(capsys) == (0, "gate passed for demo\n")


def test_gate_refuses_every_changed_row_of_an_assumptions_file_a_later_commit_deleted(git_repo, capsys):
    ready_for_gate(git_repo, capsys, ASSUMPTIONS + CHANGED)
    git_repo.commit("T1 and T3 record their rows")
    (git_repo.root / A_MD).unlink()
    dropped = git_repo.commit("drop the file")

    code, out = gate(capsys)

    assert code == 1
    assert REMOVED.format(dropped[:12]) in out
    assert f"- demo:R2: a changed-assumption row was removed from assumptions.md in {dropped[:12]}" in out


def test_gate_refuses_a_changed_row_added_in_one_commit_and_removed_in_the_next(git_repo, capsys):
    ready_for_gate(git_repo, capsys, ASSUMPTIONS)
    git_repo.commit("plan")  # the diff from here to HEAD is empty for the file once the row is gone
    git_repo.write(A_MD, ASSUMPTIONS + ONE_ROW)
    git_repo.commit("T1 records demo:R1")
    git_repo.write(A_MD, ASSUMPTIONS)
    dropped = git_repo.commit("T2 drops it")

    code, out = gate(capsys)

    assert code == 1
    assert REMOVED.format(dropped[:12]) in out


def test_gate_refuses_a_committed_changed_row_missing_from_the_working_tree(git_repo, capsys):
    ready_for_gate(git_repo, capsys, ASSUMPTIONS + ONE_ROW)
    git_repo.commit("T1 records demo:R1")
    git_repo.write(A_MD, ASSUMPTIONS + NO_ROWS)

    code, out = gate(capsys)

    assert code == 1
    assert REMOVED.format("the working tree") in out


# a ruling covers the row it was given for, and nothing else -------------------------

A_PATH = "docs/specs/todo/demo/assumptions.md"
R1_ROW = "| demo:R1 | T1 | demo:A1 | The worker has no caller | Called it from the scheduler, inside T1's steps |"


def accept_rows(capsys, *rows):
    for row in rows:
        assert main(["decide", row, "accepted", "--spec", "demo"]) == 0
    capsys.readouterr()


def store(git_repo):
    return [json.loads(x) for x in (git_repo.guard / "decisions.jsonl").read_text().splitlines()]


def test_gate_hint_for_a_changed_row_prints_the_full_command_with_the_spec(git_repo, capsys):
    ready_for_gate(git_repo, capsys, ASSUMPTIONS + CHANGED)
    code, out = gate(capsys)
    assert code == 1
    assert "then `guard decide demo:R1 accepted --spec demo`" in out
    assert "then `guard decide demo:R2 accepted --spec demo`" in out


def test_gate_hint_for_a_blocked_ticket_prints_the_full_command_with_the_spec(git_repo, capsys):
    done_plan(git_repo, t2="Blocked", t2_note="needs a decision")
    rollup(git_repo, capsys, [dict(FINDINGS[0], status="fixed-verified")])
    code, out = gate(capsys)
    assert code == 1 and "accept it with `guard decide T2 accepted --spec demo`" in out


def test_a_ruling_stores_a_digest_of_the_row_that_ignores_cell_whitespace(git_repo, capsys):
    ready_for_gate(git_repo, capsys, ASSUMPTIONS + CHANGED)
    accept_rows(capsys, "demo:R1", "demo:R2")
    first, second = store(git_repo)
    assert (first["row"], second["row"]) == ("demo:R1", "demo:R2")
    assert [len(r.get("digest") or "") for r in (first, second)] == [64, 64]
    assert first["digest"] != second["digest"]
    respaced = R1_ROW.replace(" | ", "   |  ").replace("no caller", "no   caller")
    git_repo.write(A_PATH, ASSUMPTIONS + CHANGED.replace(R1_ROW, respaced))
    assert gate(capsys) == (0, "gate passed for demo\n")


def test_gate_refuses_a_row_rewritten_after_the_owner_ruled_on_it(git_repo, capsys):
    ready_for_gate(git_repo, capsys, ASSUMPTIONS + CHANGED)
    accept_rows(capsys, "demo:R1", "demo:R2")
    rewritten = "| demo:R1 | T3 | demo:A2 | REWRITTEN finding | REWRITTEN action |"
    git_repo.write(A_PATH, ASSUMPTIONS + CHANGED.replace(R1_ROW, rewritten))
    code, out = gate(capsys)
    assert code == 1
    assert (
        "demo:R1: the row changed after the owner ruled on it (REWRITTEN finding); "
        "rule on it again in spec:review, then `guard decide demo:R1 accepted --spec demo`"
    ) in out
    assert "demo:R2" not in out


def test_gate_refuses_a_changed_row_that_reuses_a_ruled_id(git_repo, capsys):
    ready_for_gate(git_repo, capsys, ASSUMPTIONS + CHANGED)
    accept_rows(capsys, "demo:R1", "demo:R2")
    git_repo.write(A_PATH, ASSUMPTIONS + CHANGED + "| demo:R1 | T3 | new | a different finding | other |\n")
    code, out = gate(capsys)
    assert code == 1
    assert 'demo:R1: the id is on 2 rows under "Changed during the run"; give each row its own id' in out
    assert "demo:R2" not in out
    assert main(["decide", "demo:R1", "accepted", "--spec", "demo"]) == 1
    assert "demo:R1 is on 2 rows under" in capsys.readouterr().err


def test_an_accepted_blocked_ticket_never_clears_a_changed_row_with_its_id(git_repo, capsys):
    done_plan(git_repo, t2="Blocked", t2_note="waiting")
    rollup(git_repo, capsys, [dict(FINDINGS[0], status="fixed-verified")])
    main(["decide", "T2", "accepted", "--spec", "demo"])
    assert gate(capsys)[0] == 0
    row = "| T2 | T3 | new | unrelated changed assumption | did it |\n"
    git_repo.write(A_PATH, ASSUMPTIONS + CHANGED.split("| demo:R1")[0] + row)
    code, out = gate(capsys)
    assert code == 1
    assert "T2: a changed-assumption id must be demo:R<n> (unrelated changed assumption)" in out


def test_a_ruling_on_a_changed_row_is_not_an_owner_status_for_any_other_row(git_repo, capsys):
    from ticket_guard import decisions

    ready_for_gate(git_repo, capsys, ASSUMPTIONS + CHANGED)
    accept_rows(capsys, "demo:R1")
    rollup(git_repo, capsys)
    main(["decide", "F7", "wontfix", "--spec", "demo"])
    assert decisions.latest(git_repo.root, "demo") == {"F7": "wontfix"}


def test_decide_refuses_a_changed_row_without_the_spec(git_repo, capsys):
    ready_for_gate(git_repo, capsys, ASSUMPTIONS + CHANGED)
    assert main(["decide", "demo:R1", "accepted"]) == 1
    assert (
        "demo:R1 is a changed assumption: its ruling is bound to the row, so name the spec "
        "(`guard decide demo:R1 accepted --spec <spec-name>`)"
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


def test_gate_refuses_a_ruling_recorded_without_the_rows_digest(git_repo, capsys):
    ready_for_gate(git_repo, capsys, ASSUMPTIONS + CHANGED)
    accept_rows(capsys, "demo:R2")
    legacy = {"row": "demo:R1", "status": "accepted", "spec": None, "at": "2026-12-01T00:00:00+00:00"}
    with (git_repo.guard / "decisions.jsonl").open("a") as fh:
        fh.write(json.dumps(legacy) + "\n")
    code, out = gate(capsys)
    assert code == 1
    assert (
        "demo:R1: the owner's ruling was recorded without the row's content, so it no longer counts "
        "(The worker has no caller); record it again with `guard decide demo:R1 accepted --spec demo`"
    ) in out


def test_only_accepted_clears_a_changed_row(git_repo, capsys):
    ready_for_gate(git_repo, capsys, ASSUMPTIONS + CHANGED)
    accept_rows(capsys, "demo:R2")
    for status in ("wontfix", "rejection-accepted", "answered"):
        assert main(["decide", "demo:R1", status, "--spec", "demo"]) == 0
        capsys.readouterr()
        code, out = gate(capsys)
        assert code == 1
        assert "demo:R1: the run changed an assumption (The worker has no caller)" in out, status
    accept_rows(capsys, "demo:R1")
    assert gate(capsys)[0] == 0
    assert main(["decide", "demo:R1", "revoke", "--spec", "demo"]) == 0
    capsys.readouterr()
    code, out = gate(capsys)
    assert code == 1 and "demo:R1: the run changed an assumption" in out


def test_export_and_import_carry_the_digest_and_the_gate_still_checks_it(git_repo, capsys):
    ready_for_gate(git_repo, capsys, ASSUMPTIONS + CHANGED)
    accept_rows(capsys, "demo:R1", "demo:R2")
    digests = [r.get("digest") for r in store(git_repo)]
    assert [len(d or "") for d in digests] == [64, 64]
    assert main(["decisions", "export", "demo"]) == 0
    (git_repo.guard / "decisions.jsonl").unlink()
    code, out = gate(capsys)
    assert code == 1 and "guard decisions import demo" in out
    assert main(["decisions", "import", "demo"]) == 0
    assert [r["digest"] for r in store(git_repo)] == digests
    assert gate(capsys)[0] == 0
    git_repo.write(A_PATH, ASSUMPTIONS + CHANGED.replace("Read `units`", "Read both keys"))
    code, out = gate(capsys)
    assert code == 1 and "demo:R2: the row changed after the owner ruled on it" in out


def test_gate_refuses_a_removed_row_restored_with_other_content_after_the_ruling_on_its_removal(git_repo, capsys):
    ready_for_gate(git_repo, capsys, ASSUMPTIONS + CHANGED)
    git_repo.commit("T1 and T3 record their rows")
    git_repo.write(A_PATH, ASSUMPTIONS + CHANGED.replace(R1_ROW + "\n", ""))
    git_repo.commit("drop demo:R1")
    accept_rows(capsys, "demo:R1", "demo:R2")
    removal = store(git_repo)[0]
    assert (removal["row"], removal.get("removed"), len(removal.get("digest") or "")) == ("demo:R1", True, 64)
    assert gate(capsys) == (0, "gate passed for demo\n")
    rewritten = "| demo:R1 | T3 | demo:A2 | REWRITTEN finding | REWRITTEN action |"
    git_repo.write(A_PATH, ASSUMPTIONS + CHANGED.replace(R1_ROW, rewritten))
    code, out = gate(capsys)
    assert code == 1
    assert "demo:R1: the row changed after the owner ruled on it (REWRITTEN finding)" in out


# rv-15: no blind lines in the row reader or the history check ------------------------

NOT_A_HEADER = (
    "assumptions.md:{}: a changed-assumption row the gate cannot read "
    "(the table has no header row whose first cell is ID)"
).format
OUTSIDE_AS = "assumptions.md:{}: {} is outside a changed-assumption table the gate can read".format
DEEP = "\n#### Changed during the run\n\n"  # a heading level the reader does not take for the section
BARE = "| R1 | T1 | new | found 1 | did 1 |\n"
# ASSUMPTIONS is 8 lines, so a shape's first line is line 9 of the file.
BLIND_SHAPES = {
    "an undecided row where the header should be": (
        HEAD + R[1] + TH.splitlines()[1] + "\n",
        (),
        [NOT_A_HEADER(12), NOT_A_HEADER(13)],
    ),
    "a headerless table whose later row is accepted": (
        HEAD + R[1] + TH.splitlines()[1] + "\n" + R[2],
        ("demo:R2",),
        [NOT_A_HEADER(12), NOT_A_HEADER(13), NOT_A_HEADER(14)],
    ),
    "an unrelated table under the heading": (
        HEAD + "| Note | Value |\n|---|---|\n| a | b |\n",
        (),
        [NOT_A_HEADER(12), NOT_A_HEADER(13), NOT_A_HEADER(14)],
    ),
    "an id in the header row of a readable table": (
        HEAD + "| ID | demo:R1 | new | found 1 | did 1 |\n" + TH.splitlines()[1] + "\n",
        (),
        [OUTSIDE_AS(12, "demo:R1")],
    ),
    "a lower-case r under a heading the reader skips": (
        DEEP + TH + "| demo:r1 | T1 | new | found 1 | did 1 |\n",
        (),
        [OUTSIDE_AS(14, "demo:r1")],
    ),
    "a decorated lower-case id in prose": (
        "\nSee **demo:r1.** for what the run found.\n",
        (),
        [OUTSIDE_AS(10, "demo:r1")],
    ),
    "a bare id under a heading the reader skips": (DEEP + TH + BARE, (), [OUTSIDE_AS(14, "R1")]),
    "a bare id under a misspelt heading": ("\n## Changes during the run\n\n" + TH + BARE, (), [OUTSIDE_AS(14, "R1")]),
    "a bare id under an indented heading": ("\n ## Changed during the run\n\n" + TH + BARE, (), [OUTSIDE_AS(14, "R1")]),
    "a bare id in a quoted row": ("\n> | R1 | T1 | new | found 1 | did 1 |\n", (), [OUTSIDE_AS(10, "R1")]),
    "a bare id on rows with no leading pipe": (
        HEAD + "ID | Ticket | Assumption | Found | Did\n---|---|---|---|---\nR1 | T1 | new | found 1 | did 1\n",
        (),
        [OUTSIDE_AS(14, "R1")],
    ),
}


@pytest.mark.parametrize("shape", BLIND_SHAPES)
def test_gate_refuses_a_changed_row_on_a_line_the_reader_used_to_skip(git_repo, capsys, shape):
    text, accepted, expected = BLIND_SHAPES[shape]
    ready_for_gate(git_repo, capsys, ASSUMPTIONS + text)
    accept(capsys, *accepted)
    code, out = gate(capsys)
    assert (code, [line for line in expected if line not in out]) == (1, []), out


def test_gate_reads_a_table_whose_header_spells_id_in_lower_case(git_repo, capsys):
    ready_for_gate(git_repo, capsys, ASSUMPTIONS + HEAD + TH.replace("| ID |", "| id |") + R[1])
    code, out = gate(capsys)
    assert code == 1 and UNDECIDED(1, 1) in out and "assumptions.md:" not in out
    accept(capsys, "demo:R1")
    assert gate(capsys) == (0, "gate passed for demo\n")


DONE_MD = "docs/specs/completed/demo/assumptions.md"
GONE = "- {}: a changed-assumption row was removed from assumptions.md in {}; restore it".format


def move_to_completed(git_repo):
    (git_repo.root / "docs/specs/completed").mkdir(parents=True, exist_ok=True)
    git_repo.git("mv", "docs/specs/todo/demo", "docs/specs/completed/demo")


def test_gate_refuses_a_row_removed_before_the_spec_folder_moved_to_completed(git_repo, capsys):
    ready_for_gate(git_repo, capsys, ASSUMPTIONS + HEAD + TH + R[1])
    git_repo.commit("T1 records demo:R1")
    git_repo.write(A_MD, ASSUMPTIONS + HEAD + TH)
    dropped = git_repo.commit("drop the row")
    move_to_completed(git_repo)
    git_repo.commit("move the spec to completed")

    code, out = gate(capsys)

    assert code == 1 and GONE("demo:R1", dropped[:12]) in out, out


def test_gate_refuses_a_row_removed_in_the_commit_that_moves_the_spec_folder(git_repo, capsys):
    ready_for_gate(git_repo, capsys, ASSUMPTIONS + HEAD + TH + R[1])
    git_repo.commit("T1 records demo:R1")
    move_to_completed(git_repo)
    git_repo.write(DONE_MD, "# Assumptions\n")  # too unlike the old file for git to call it a rename
    moved = git_repo.commit("move the spec and drop the row")

    code, out = gate(capsys)

    assert code == 1 and GONE("demo:R1", moved[:12]) in out, out


def test_gate_asks_for_a_ruling_and_reports_no_removal_when_the_moved_file_keeps_its_row(git_repo, capsys):
    ready_for_gate(git_repo, capsys, ASSUMPTIONS + HEAD + TH + R[1])
    git_repo.commit("T1 records demo:R1")
    move_to_completed(git_repo)
    git_repo.commit("move the spec to completed")

    code, out = gate(capsys)

    assert code == 1 and UNDECIDED(1, 1) in out and "was removed" not in out, out


@pytest.mark.parametrize(
    "written, reported",
    [
        ("`demo:R1`", "demo:R1"),
        ("**demo:R1**", "demo:R1"),
        ("demo:R1.", "demo:R1"),
        ("demo:r1", "demo:R1"),
        ("Demo:R1", "demo:R1"),
        ("_demo:R1_", "demo:R1"),
        ("R1", "demo:R1"),
        ("other:R1", "other:R1"),
    ],
)
def test_gate_refuses_the_removal_of_a_row_recorded_under_a_decorated_id(git_repo, capsys, written, reported):
    ready_for_gate(git_repo, capsys, ASSUMPTIONS + HEAD + TH + R[1].replace("demo:R1", written))
    git_repo.commit("T1 records its row")
    git_repo.write(A_MD, ASSUMPTIONS + HEAD + TH)
    dropped = git_repo.commit("drop the row")

    code, out = gate(capsys)

    assert code == 1 and GONE(reported, dropped[:12]) in out, out
    assert f"`guard decide {reported} accepted --spec demo`" in out
    accept(capsys, reported)
    assert gate(capsys) == (0, "gate passed for demo\n")


def test_gate_reports_one_refusal_and_no_removal_when_an_id_is_decorated_in_place(git_repo, capsys):
    ready_for_gate(git_repo, capsys, ASSUMPTIONS + HEAD + TH + R[1])
    git_repo.commit("T1 records demo:R1")
    git_repo.write(A_MD, ASSUMPTIONS + HEAD + TH + R[1].replace("demo:R1", "`demo:R1`"))
    git_repo.commit("decorate the id")

    code, out = gate(capsys)

    assert code == 1 and "`demo:R1`: a changed-assumption id must be demo:R<n>" in out, out
    assert "was removed" not in out, out


def test_gate_refuses_the_removal_of_a_committed_row_line_it_could_never_read(git_repo, capsys):
    ready_for_gate(git_repo, capsys, ASSUMPTIONS + "\n" + R[1])  # no heading, no header, no separator
    git_repo.commit("T1 records a row the reader cannot place")
    assert OUTSIDE(10) in gate(capsys)[1]
    git_repo.write(A_MD, ASSUMPTIONS)
    dropped = git_repo.commit("drop the line")

    code, out = gate(capsys)

    assert code == 1 and GONE("demo:R1", dropped[:12]) in out, out


def test_the_owner_can_accept_the_removal_of_a_row_line_the_gate_could_never_read(git_repo, capsys):
    ready_for_gate(git_repo, capsys, ASSUMPTIONS + DEEP + TH + R[1])
    git_repo.commit("T1 records a row under a heading the reader skips")
    git_repo.write(A_MD, ASSUMPTIONS)
    git_repo.commit("drop the section")
    assert gate(capsys)[0] == 1

    accept(capsys, "demo:R1")

    assert gate(capsys) == (0, "gate passed for demo\n")


def test_gate_refuses_a_removed_row_whose_id_another_rows_cell_still_mentions(git_repo, capsys):
    mention = "| demo:R2 | T1 | demo:R1 | found 2 | did 2 |\n"
    ready_for_gate(git_repo, capsys, ASSUMPTIONS + HEAD + TH + R[1] + mention)
    git_repo.commit("T1 records two rows")
    git_repo.write(A_MD, ASSUMPTIONS + HEAD + TH + mention)
    dropped = git_repo.commit("drop demo:R1")
    accept(capsys, "demo:R2")

    code, out = gate(capsys)

    assert code == 1 and GONE("demo:R1", dropped[:12]) in out, out


def test_gate_run_from_a_subdirectory_refuses_a_removed_row(git_repo, capsys, monkeypatch):
    ready_for_gate(git_repo, capsys, ASSUMPTIONS + HEAD + TH + R[1])
    git_repo.commit("T1 records demo:R1")
    git_repo.write(A_MD, ASSUMPTIONS + HEAD + TH)
    dropped = git_repo.commit("drop the row")
    monkeypatch.chdir(git_repo.root / "src")

    code, out = gate(capsys)

    assert code == 1 and GONE("demo:R1", dropped[:12]) in out, out


SHALLOW = (
    "the gate cannot run: this is a shallow clone, so the gate cannot see a changed-assumption row an earlier "
    "commit removed; run it on a full clone (`git fetch --unshallow`); refusing\n"
)


def test_gate_refuses_to_run_on_a_shallow_clone(git_repo, capsys, monkeypatch, tmp_path):
    ready_for_gate(git_repo, capsys, ASSUMPTIONS + HEAD + TH + R[1])
    git_repo.commit("T1 records demo:R1")
    git_repo.write(A_MD, ASSUMPTIONS + HEAD + TH)
    git_repo.commit("drop the row")
    git_repo.write("src/later.py", "later = 1\n")
    git_repo.commit("later work")
    shallow = tmp_path / "shallow"
    git_repo.git("clone", "-q", "--depth", "1", git_repo.root.as_uri(), str(shallow))
    monkeypatch.chdir(shallow)

    assert gate(capsys) == (2, SHALLOW)


# every owner decision covers the content it was given for (rv-13) -------------------

PLAN_MD = "docs/specs/todo/demo/implementation-plan.md"
CHANGED_AFTER = "{}: changed after the owner ruled on it; rule on it again".format
NO_LONGER_COUNTS = (
    "{0}: the owner's decision was recorded without the content it was given for, so it no longer counts; "
    "record it again with `guard decide {0} {1} --spec demo`"
).format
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
    header = "| " + " | ".join(review.COLUMNS) + " |\n|" + "---|" * len(review.COLUMNS)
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


def decide_each(capsys):
    for row, status in EACH.values():
        assert decide(capsys, row, status, "--spec", "demo")[0] == 0


def test_a_decision_stores_the_kind_it_was_given_for_and_a_digest_of_the_content(git_repo, capsys):
    one_of_each(git_repo, capsys)
    assert gate(capsys)[0] == 1
    decide_each(capsys)
    recs = store(git_repo)
    assert [(r["row"], r.get("kind"), r["spec"]) for r in recs] == [
        ("F7", "finding", "demo"),
        ("P1", "feedback", "demo"),
        ("T2", "ticket", "demo"),
        ("demo:R1", "changed", "demo"),
    ]
    assert [len(r.get("digest") or "") for r in recs] == [64, 64, 64, 64]
    assert len({r["digest"] for r in recs}) == 4
    assert gate(capsys) == (0, "gate passed for demo\n")


@pytest.mark.parametrize("status", ["wontfix", "rejection-accepted", "answered"])
def test_gate_refuses_a_pr_feedback_row_rewritten_after_the_owner_ruled_on_it(git_repo, capsys, status):
    done_plan(git_repo)
    rollup(git_repo, capsys, [FIXED])
    feedback_file(git_repo)
    assert decide(capsys, "P1", status, "--spec", "demo")[0] == 0
    assert gate(capsys)[0] == 0
    feedback_file(git_repo, claim="A DIFFERENT, NEW COMPLAINT")
    code, out = gate(capsys)
    assert code == 1 and refused(out) == [CHANGED_AFTER("P1")]
    feedback_file(git_repo, location="b.py:9")
    code, out = gate(capsys)
    assert code == 1 and refused(out) == [CHANGED_AFTER("P1")]
    feedback_file(git_repo, claim="Rename   x", status="wontfix")  # spacing and the status cell are not content
    assert gate(capsys) == (0, "gate passed for demo\n")


def test_gate_and_decide_read_a_pr_feedback_id_that_a_second_file_reuses_as_a_second_row(git_repo, capsys):
    done_plan(git_repo)
    rollup(git_repo, capsys, [FIXED])
    feedback_file(git_repo)
    assert decide(capsys, "P1", "wontfix", "--spec", "demo")[0] == 0
    feedback_file(git_repo, round_no=2, claim="second file reusing P1")
    code, out = gate(capsys)
    assert code == 1
    assert refused(out) == ["P1 (pr-feedback-2.md): PR feedback is open (second file reusing P1)"]
    code, err = decide(capsys, "P1", "wontfix", "--spec", "demo")
    assert code == 1
    assert err == (
        "P1 is a PR-feedback row in rounds 1 and 2 of demo; name the round "
        "(`guard decide P1 wontfix --spec demo --round <n>`)\n"
    )
    assert len(store(git_repo)) == 1


@pytest.mark.parametrize("status", ["wontfix", "rejection-accepted"])
@pytest.mark.parametrize(
    "change",
    [{"claim": "ENTIRELY DIFFERENT BLOCKER"}, {"location": "x.py:9"}, {"claim": "Other", "location": "x.py:9"}],
    ids=["claim", "location", "both"],
)
def test_gate_refuses_a_finding_a_rebuilt_rollup_changed_after_the_owner_ruled_on_it(git_repo, capsys, status, change):
    done_plan(git_repo)
    rollup(git_repo, capsys, [FIXED, BLOCKER])
    assert decide(capsys, "F7", status, "--spec", "demo")[0] == 0
    rollup(git_repo, capsys, [FIXED, BLOCKER])
    assert table(git_repo)["F7"]["Status"] == status
    assert gate(capsys)[0] == 0
    rollup(git_repo, capsys, [FIXED, dict(BLOCKER, **change)])
    assert table(git_repo)["F7"]["Status"] == "open"  # the rollup shows no status the owner did not give this finding
    code, out = gate(capsys)
    assert code == 1 and refused(out) == [CHANGED_AFTER("F7")]


def test_gate_refuses_a_finding_whose_tier_rose_to_blocking_after_the_owner_ruled_on_it(git_repo, capsys):
    done_plan(git_repo)
    rollup(git_repo, capsys, [FIXED, dict(BLOCKER, suggested="warning")])
    assert decide(capsys, "F7", "wontfix", "--spec", "demo")[0] == 0
    assert gate(capsys)[0] == 0
    rollup(git_repo, capsys, [FIXED, BLOCKER])
    code, out = gate(capsys)
    assert code == 1 and refused(out) == [CHANGED_AFTER("F7")]


def test_a_wontfix_survives_a_rollup_rebuild_that_leaves_claim_tier_and_location_unchanged(git_repo, capsys):
    done_plan(git_repo)
    piped = dict(BLOCKER, claim="Unvalidated | id\nreaches the query", sources=["a", "b"])
    rollup(git_repo, capsys, [dict(FINDINGS[0]), piped])
    for row in ("F3", "F7"):
        assert decide(capsys, row, "wontfix", "--spec", "demo")[0] == 0
    rebuilt = [
        dict(FINDINGS[0], status="fixed-verified", agent_id="other", reason="recheck passed", evidence="exit 0"),
        # Tier and Suggested swap places: the higher of the two is still blocking.
        dict(piped, status="reopened", verdict="confirmed", sources="c", tier="blocking", suggested="warning"),
    ]
    rollup(git_repo, capsys, rebuilt)
    assert (table(git_repo)["F3"]["Status"], table(git_repo)["F7"]["Status"]) == ("wontfix", "wontfix")
    assert gate(capsys) == (0, "gate passed for demo\n")


def test_gate_refuses_a_blocked_ticket_whose_reason_changed_after_it_was_accepted(git_repo, capsys):
    done_plan(git_repo, t2="Blocked", t2_note="waiting")
    rollup(git_repo, capsys, [FIXED])
    assert decide(capsys, "T2", "accepted", "--spec", "demo")[0] == 0
    assert gate(capsys)[0] == 0
    plan_md = git_repo.root / PLAN_MD
    plan_md.write_text(plan_md.read_text().replace("| waiting |", "| A NEW AND DIFFERENT BLOCKER |"))
    code, out = gate(capsys)
    assert code == 1 and refused(out) == [CHANGED_AFTER("T2")]
    plan_md.write_text(plan_md.read_text().replace("| A NEW AND DIFFERENT BLOCKER |", "|   waiting |"))
    assert gate(capsys)[0] == 0


def test_gate_refuses_a_ticket_id_on_two_completion_status_rows(git_repo, capsys):
    done_plan(git_repo, t2="Blocked", t2_note="waiting")
    rollup(git_repo, capsys, [FIXED])
    plan_md = git_repo.root / PLAN_MD
    plan_md.write_text(plan_md.read_text().replace("| T3 | Done |", "| T2 | Done | 2026-11-10 | ok |\n| T3 | Done |"))
    code, out = gate(capsys)
    assert code == 1
    assert refused(out) == ["T2: the id is on 2 rows of the Completion Status table; give each its own id"]


@pytest.mark.parametrize("row, status", EACH.values(), ids=list(EACH))
def test_decide_refuses_every_kind_without_a_spec(git_repo, capsys, row, status):
    one_of_each(git_repo, capsys)
    for asked in (status, "revoke"):
        code, err = decide(capsys, row, asked)
        assert code == 1 and f"so name the spec (`guard decide {row} {asked} --spec <spec-name>`)" in err
    assert not (git_repo.guard / "decisions.jsonl").exists()


def test_decide_takes_the_spec_from_an_active_marker(git_repo, capsys):
    one_of_each(git_repo, capsys)
    git_repo.commit("review")
    assert main(["marker", "start", "demo", "T1", "--mode", "attended"]) == 0
    assert decide(capsys, "T2", "accepted")[0] == 0
    assert [(r["row"], r["spec"], r.get("kind")) for r in store(git_repo)] == [("T2", "demo", "ticket")]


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


def test_a_decision_never_clears_a_row_of_another_kind_with_its_id(git_repo, capsys):
    done_plan(git_repo, t2="Blocked", t2_note="waiting")
    rollup(git_repo, capsys, [FIXED, BLOCKER])
    assert decide(capsys, "F7", "wontfix", "--spec", "demo")[0] == 0
    assert decide(capsys, "T2", "accepted", "--spec", "demo")[0] == 0
    assert gate(capsys)[0] == 0
    # One feedback row takes the finding's id, claim and location; another takes the ticket's id and reason.
    feedback_file(git_repo, row_id="F7", claim=BLOCKER["claim"], location=BLOCKER["location"])
    feedback_file(git_repo, round_no=2, row_id="T2", claim="waiting")
    code, out = gate(capsys)
    assert code == 1
    assert refused(out) == [
        "F7 (pr-feedback-1.md): PR feedback is open (Unvalidated id)",
        "T2 (pr-feedback-2.md): PR feedback is open (waiting)",
    ]


def test_an_accepted_on_a_line_the_gate_cannot_read_never_accepts_a_blocked_ticket_with_that_id(git_repo, capsys):
    done_plan(git_repo)
    rollup(git_repo, capsys, [FIXED])
    git_repo.write(A_PATH, "```\n| demo:R1 | x |\n```\n" + ASSUMPTIONS)
    assert decide(capsys, "demo:R1", "accepted", "--spec", "demo")[0] == 0
    (rec,) = store(git_repo)
    assert (rec.get("kind"), len(rec.get("digest") or "")) == ("changed", 64)
    git_repo.write(A_PATH, ASSUMPTIONS)
    plan_md = git_repo.root / PLAN_MD
    plan_md.write_text(
        plan_md.read_text().replace("| T1 | Done | 2026-11-10 | ok |", "| demo:R1 | Blocked | - | waiting |")
    )
    code, out = gate(capsys)
    assert code == 1
    assert refused(out) == [
        "demo:R1: Blocked (waiting); move it out or accept it with `guard decide demo:R1 accepted --spec demo`"
    ]


@pytest.mark.parametrize("kind", EACH)
@pytest.mark.parametrize("lacks", ["digest", "kind", "spec"])
def test_gate_refuses_a_bound_record_that_lost_its_digest_its_kind_or_its_spec(git_repo, capsys, kind, lacks):
    one_of_each(git_repo, capsys)
    decide_each(capsys)
    assert gate(capsys)[0] == 0
    recs = store(git_repo)
    for rec in recs:
        if rec.get("kind") == kind and lacks == "spec":
            rec["spec"] = None
        elif rec.get("kind") == kind:
            del rec[lacks]
    (git_repo.guard / "decisions.jsonl").write_text("".join(json.dumps(r) + "\n" for r in recs))
    row, status = EACH[kind]
    want = NO_LONGER_COUNTS(row, status)
    if kind == "changed":  # the wording rv-7 gave this kind
        want = (
            "demo:R1: the owner's ruling was recorded without the row's content, so it no longer counts "
            "(found 1); record it again with `guard decide demo:R1 accepted --spec demo`"
        )
    code, out = gate(capsys)
    assert code == 1 and refused(out) == [want]


def test_a_decision_given_for_another_spec_never_counts(git_repo, capsys):
    one_of_each(git_repo, capsys)
    decide_each(capsys)
    recs = [dict(r, spec="other") for r in store(git_repo)]
    (git_repo.guard / "decisions.jsonl").write_text("".join(json.dumps(r) + "\n" for r in recs))
    code, out = gate(capsys)
    assert code == 1
    assert [line.split(":")[0] for line in refused(out)] == ["F7", "P1 (pr-feedback-1.md)", "T2", "demo"]
    code, err = decide(capsys, "F7", "wontfix", "--spec", "other")
    assert code == 1 and "F7 is not in other" in err


def test_gate_refuses_an_accepted_changed_row_whose_header_was_rewritten(git_repo, capsys):
    ready_for_gate(git_repo, capsys, ASSUMPTIONS + HEAD + TH + R[1])
    accept_rows(capsys, "demo:R1")
    assert gate(capsys)[0] == 0
    swapped = "| ID | Ticket | Assumption | Did | Found |\n|--|--|--|--|--|\n"
    git_repo.write(A_PATH, ASSUMPTIONS + HEAD + swapped + R[1])
    code, out = gate(capsys)
    assert code == 1
    assert refused(out) == [
        "demo:R1: the row changed after the owner ruled on it (found 1); "
        "rule on it again in spec:review, then `guard decide demo:R1 accepted --spec demo`"
    ]
    git_repo.write(A_PATH, ASSUMPTIONS + HEAD + TH.replace("| ID | Ticket |", "|ID|  Ticket  |") + R[1])
    assert gate(capsys) == (0, "gate passed for demo\n")


def test_export_and_import_carry_kind_and_digest_for_every_kind(git_repo, capsys):
    one_of_each(git_repo, capsys)
    decide_each(capsys)
    bound = [(r["row"], r.get("kind"), r.get("digest")) for r in store(git_repo)]
    assert [kind for _, kind, _ in bound] == list(EACH)
    assert main(["decisions", "export", "demo"]) == 0
    (git_repo.guard / "decisions.jsonl").unlink()
    code, out = gate(capsys)
    assert code == 1 and "guard decisions import demo" in out
    assert main(["decisions", "import", "demo"]) == 0
    capsys.readouterr()
    assert [(r["row"], r["kind"], r["digest"]) for r in store(git_repo)] == bound
    assert gate(capsys) == (0, "gate passed for demo\n")
    feedback_file(git_repo, claim="rewritten after the import")
    code, out = gate(capsys)
    assert code == 1 and CHANGED_AFTER("P1") in out


@pytest.mark.parametrize("kind", EACH)
def test_revoke_withdraws_a_decision_of_every_kind_and_a_new_one_covers_the_new_content(git_repo, capsys, kind):
    one_of_each(git_repo, capsys)
    decide_each(capsys)
    row, status = EACH[kind]
    code, out = decide(capsys, row, "revoke", "--spec", "demo")
    assert code == 0 and out.startswith(f"recorded {row}: revoke")
    code, out = gate(capsys)
    assert code == 1
    (line,) = refused(out)
    assert line.startswith(row) and "after the owner ruled" not in line and "no longer counts" not in line
    plan_md = git_repo.root / PLAN_MD
    plan_md.write_text(plan_md.read_text().replace("waiting for the vendor", "the vendor said no"))
    feedback_file(git_repo, claim="Rename y")
    rollup(git_repo, capsys, [FIXED, dict(BLOCKER, claim="Unvalidated name")])
    git_repo.write(A_PATH, ASSUMPTIONS + HEAD + TH + R[1].replace("found 1", "found more"))
    assert decide(capsys, row, status, "--spec", "demo")[0] == 0
    code, out = gate(capsys)
    assert code == 1 and len(refused(out)) == 3 and not any(line.startswith(row) for line in refused(out))


# a decision an older guard recorded keeps counting, with a warning (rv-13) -----------

OLDER_GUARD = (
    "warning: {0}: the owner's decision was recorded by an older guard and is not bound to what it was given for; "
    "record it again with `guard decide {0} {1} --spec demo` to bind it"
).format
# Every (kind, id, status) v0.5.4 cleared a row with.
OLDER = [
    ("finding", "F7", "wontfix"),
    ("finding", "F7", "rejection-accepted"),
    ("feedback", "P1", "wontfix"),
    ("feedback", "P1", "rejection-accepted"),
    ("feedback", "P1", "answered"),
    ("ticket", "T2", "accepted"),
]
OLDER_IDS = [f"{kind}-{status}" for kind, _, status in OLDER]
THREE = ["finding", "feedback", "ticket"]  # the kinds v0.5.4 had


def rewrite(git_repo, capsys, kind):
    """Change what the row of this kind says, as `one_of_each` wrote it."""
    if kind == "finding":
        rollup(git_repo, capsys, [FIXED, dict(BLOCKER, claim="A DIFFERENT BLOCKER")])
    elif kind == "feedback":
        feedback_file(git_repo, claim="A DIFFERENT COMPLAINT")
    else:
        plan_md = git_repo.root / PLAN_MD
        plan_md.write_text(plan_md.read_text().replace("waiting for the vendor", "the vendor said no"))


def write_store(git_repo, records):
    git_repo.guard.mkdir(parents=True, exist_ok=True)
    (git_repo.guard / "decisions.jsonl").write_text("".join(json.dumps(r) + "\n" for r in records))


def older_record(git_repo, row, status, spec="demo", at="2026-11-20T00:00:00+00:00"):
    """Append a record as the v0.5.4 guard wrote it: no kind and no digest."""
    rec = {"row": row, "status": status, "spec": spec, "session_id": "s", "session_source": "flag", "at": at}
    have = store(git_repo) if (git_repo.guard / "decisions.jsonl").is_file() else []
    write_store(git_repo, [*have, rec])


def only(git_repo, capsys, kind):
    """The spec of `one_of_each` with every row but this kind's decided by this guard."""
    one_of_each(git_repo, capsys)
    for other, (row, status) in EACH.items():
        if other != kind:
            assert decide(capsys, row, status, "--spec", "demo")[0] == 0


def gate_streams(capsys):
    code = main(["gate", "demo"])
    out = capsys.readouterr()
    return code, out.out, out.err.splitlines()


@pytest.mark.parametrize("spec", ["demo", None], ids=["its-spec", "no-spec"])
@pytest.mark.parametrize("kind, row, status", OLDER, ids=OLDER_IDS)
def test_a_decision_an_older_guard_recorded_still_clears_its_row_and_the_gate_warns(
    git_repo, capsys, kind, row, status, spec
):
    only(git_repo, capsys, kind)
    code, out = gate(capsys)
    assert code == 1 and len(refused(out)) == 1 and refused(out)[0].startswith(row)
    older_record(git_repo, row, status, spec)
    assert gate_streams(capsys) == (0, "gate passed for demo\n", [OLDER_GUARD(row, status)])
    rewrite(git_repo, capsys, kind)  # it was never bound, so it clears the row whatever the row now says
    assert gate_streams(capsys) == (0, "gate passed for demo\n", [OLDER_GUARD(row, status)])


@pytest.mark.parametrize("spec", ["demo", None], ids=["its-spec", "no-spec"])
def test_a_decision_an_older_guard_recorded_never_clears_a_changed_assumption_row(git_repo, capsys, spec):
    only(git_repo, capsys, "changed")
    older_record(git_repo, "demo:R1", "accepted", spec)
    code, _, err = gate_streams(capsys)
    assert code == 1
    assert err == [
        "gate refused:",
        "- demo:R1: the owner's ruling was recorded without the row's content, so it no longer counts "
        "(found 1); record it again with `guard decide demo:R1 accepted --spec demo`",
    ]


@pytest.mark.parametrize(
    "kind, row, status",
    [
        ("finding", "F7", "answered"),
        ("finding", "F7", "accepted"),
        ("feedback", "P1", "accepted"),
        ("ticket", "T2", "wontfix"),
        ("ticket", "T2", "answered"),
    ],
)
def test_an_older_record_clears_only_what_its_status_cleared_in_the_older_guard(git_repo, capsys, kind, row, status):
    only(git_repo, capsys, kind)
    older_record(git_repo, row, status)
    code, _, err = gate_streams(capsys)
    assert code == 1
    assert len(err) == 2 and err[1].startswith(f"- {row}") and "warning" not in "".join(err)


@pytest.mark.parametrize("kind", THREE)
def test_recording_an_older_decision_again_binds_it_and_ends_the_warning(git_repo, capsys, kind):
    row, status = EACH[kind]
    only(git_repo, capsys, kind)
    older_record(git_repo, row, status, None)
    assert gate_streams(capsys) == (0, "gate passed for demo\n", [OLDER_GUARD(row, status)])
    assert decide(capsys, row, status, "--spec", "demo")[0] == 0
    last = store(git_repo)[-1]
    assert (last["row"], last.get("kind"), len(last.get("digest") or "")) == (row, kind, 64)
    assert gate_streams(capsys) == (0, "gate passed for demo\n", [])
    rewrite(git_repo, capsys, kind)
    assert gate_streams(capsys) == (1, "", ["gate refused:", "- " + CHANGED_AFTER(row)])


@pytest.mark.parametrize("kind", THREE)
def test_an_older_record_appended_after_a_bound_one_does_not_release_the_row_from_its_digest(git_repo, capsys, kind):
    row, status = EACH[kind]
    one_of_each(git_repo, capsys)
    decide_each(capsys)
    rewrite(git_repo, capsys, kind)
    older_record(git_repo, row, status, at="2099-01-01T00:00:00+00:00")
    assert gate_streams(capsys) == (1, "", ["gate refused:", "- " + CHANGED_AFTER(row)])


@pytest.mark.parametrize("kind", THREE)
def test_a_bound_record_stripped_of_kind_and_digest_counts_as_an_older_one_and_the_gate_warns(git_repo, capsys, kind):
    """The store is not authenticated: this hand edit is possible, so the gate makes it visible."""
    row, status = EACH[kind]
    one_of_each(git_repo, capsys)
    decide_each(capsys)
    recs = store(git_repo)
    assert [r.get("kind") for r in recs] == list(EACH)
    for rec in recs:
        if rec["kind"] == kind:
            del rec["kind"], rec["digest"]
    write_store(git_repo, recs)
    rewrite(git_repo, capsys, kind)
    assert gate_streams(capsys) == (0, "gate passed for demo\n", [OLDER_GUARD(row, status)])


@pytest.mark.parametrize("value", [None, "", 0, False])
@pytest.mark.parametrize("key", ["kind", "digest"])
def test_a_record_that_names_a_kind_or_a_digest_with_an_empty_value_is_not_an_older_one(git_repo, capsys, key, value):
    only(git_repo, capsys, "finding")
    older_record(git_repo, "F7", "wontfix")
    recs = store(git_repo)
    recs[-1][key] = value
    write_store(git_repo, recs)
    assert gate_streams(capsys) == (1, "", ["gate refused:", "- " + NO_LONGER_COUNTS("F7", "wontfix")])


def test_an_older_record_given_for_another_spec_never_counts(git_repo, capsys):
    only(git_repo, capsys, "finding")
    older_record(git_repo, "F7", "wontfix", "other")
    assert gate_streams(capsys) == (1, "", ["gate refused:", "- F7: blocking finding is open (Unvalidated id)"])


@pytest.mark.parametrize("revoked_by", ["this guard", "an older guard"])
def test_a_revoke_withdraws_a_decision_an_older_guard_recorded(git_repo, capsys, revoked_by):
    only(git_repo, capsys, "ticket")
    older_record(git_repo, "T2", "accepted", None)
    if revoked_by == "this guard":
        assert decide(capsys, "T2", "revoke", "--spec", "demo")[0] == 0
    else:
        older_record(git_repo, "T2", "revoke", None, at="2026-11-21T00:00:00+00:00")
    code, _, err = gate_streams(capsys)
    assert code == 1
    assert err == [
        "gate refused:",
        "- T2: Blocked (waiting for the vendor); move it out or accept it with `guard decide T2 accepted --spec demo`",
    ]


def test_the_gate_prints_the_older_guard_warning_beside_its_refusals_and_once_per_id(git_repo, capsys):
    one_of_each(git_repo, capsys)
    feedback_file(git_repo, round_no=2, row_id="F7", claim="the same id on a feedback row")
    older_record(git_repo, "F7", "wontfix")  # v0.5.4 matched by id alone: it clears both rows named F7
    older_record(git_repo, "T2", "accepted", None)
    code, _, err = gate_streams(capsys)
    assert code == 1
    assert err[:2] == [OLDER_GUARD("F7", "wontfix"), OLDER_GUARD("T2", "accepted")]
    assert [line.split(":")[0] for line in err[2:]] == ["gate refused", "- P1 (pr-feedback-1.md)", "- demo"]


def test_the_gate_does_not_warn_about_an_older_record_on_a_row_it_does_not_need_to_clear(git_repo, capsys):
    done_plan(git_repo)
    rollup(git_repo, capsys, [FIXED, dict(BLOCKER, status="fixed-verified"), FINDINGS[2]])
    for row in ("F3", "F7", "F9", "T2", "gone"):
        older_record(git_repo, row, "accepted" if row == "T2" else "wontfix")
    assert gate_streams(capsys) == (0, "gate passed for demo\n", [])


def test_rollup_shows_a_status_an_older_guard_recorded_as_it_did_before(git_repo, capsys):
    done_plan(git_repo)
    rollup(git_repo, capsys, [FIXED, BLOCKER])
    older_record(git_repo, "F7", "rejection-accepted", None)
    older_record(git_repo, "F3", "answered")  # never an owner status for a finding
    rollup(git_repo, capsys, [FIXED, dict(BLOCKER, claim="reworded")])
    assert (table(git_repo)["F7"]["Status"], table(git_repo)["F3"]["Status"]) == (
        "rejection-accepted",
        "fixed-verified",
    )


def test_an_imported_older_decision_counts_with_the_warning(git_repo, capsys):
    only(git_repo, capsys, "feedback")
    rec = {"row": "P1", "status": "answered", "spec": None, "at": "2026-11-20T00:00:00+00:00"}
    git_repo.write(f"{REVIEW}/decisions.jsonl", json.dumps(rec) + "\n")
    code, out = gate(capsys)
    assert code == 1 and "guard decisions import demo" in out
    assert main(["decisions", "import", "demo"]) == 0
    capsys.readouterr()
    assert gate_streams(capsys) == (0, "gate passed for demo\n", [OLDER_GUARD("P1", "answered")])


def test_spec_status_reads_a_spec_cleared_by_an_older_decision_as_ready_to_complete(git_repo, capsys):
    only(git_repo, capsys, "ticket")
    git_repo.commit("review")
    git_repo.git("branch", "spec/demo")
    assert main(["spec-status"]) == 0
    assert "In review" in capsys.readouterr().out
    older_record(git_repo, "T2", "accepted", None)
    assert main(["spec-status"]) == 0
    out = capsys.readouterr()
    assert "Ready to complete" in out.out and "warning" not in out.out + out.err


# a PR-feedback row is identified by its round and its id (rv-22) ---------------------

OPEN_IN = "P1 (pr-feedback-{}.md): PR feedback is open ({})".format
NAME_THE_ROUND = (
    "P1 is a PR-feedback row in rounds 1 and 2 of demo; name the round (`guard decide P1 {} --spec demo --round <n>`)"
).format
OLDER_GUARD_IN = (
    "warning: P1 (pr-feedback-{0}.md): the owner's decision was recorded by an older guard and is not bound to what "
    "it was given for; record it again with `guard decide P1 {1} --spec demo --round {0}` to bind it"
).format
SECOND = "Second round"


def two_rounds(git_repo, capsys):
    """A spec whose only open rows are a P1 in round 1 (`Rename x`) and another P1 in round 2 (`Second round`)."""
    done_plan(git_repo)
    rollup(git_repo, capsys, [FIXED])
    feedback_file(git_repo)
    feedback_file(git_repo, round_no=2, claim=SECOND, location="b.py:2")


def decide_in(capsys, *args):
    """`guard decide`, with its exit code when the arguments are refused too, and the lines it printed."""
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


def bound_without_a_round(git_repo, location, claim, status="wontfix", at="2026-11-25T00:00:00+00:00"):
    """Append a record as rv-13's guard wrote it for a feedback row: a kind and a digest, and no round."""
    from ticket_guard import decisions

    rec = {"row": "P1", "status": status, "spec": "demo", "session_id": "s", "session_source": "flag", "at": at}
    rec |= {"kind": "feedback", "digest": decisions.digest("feedback", ["P1", location, claim])}
    have = store(git_repo) if (git_repo.guard / "decisions.jsonl").is_file() else []
    write_store(git_repo, [*have, rec])


def test_the_same_id_in_two_rounds_is_two_rows_and_a_decision_clears_only_its_round(git_repo, capsys):
    two_rounds(git_repo, capsys)
    code, out = gate(capsys)
    assert code == 1 and refused(out) == [OPEN_IN(1, "Rename x"), OPEN_IN(2, SECOND)]
    code, lines = decide_in(capsys, "P1", "wontfix", "--round", "1")
    assert (code, lines[0].split(" (")[0]) == (0, "recorded P1: wontfix, round 1")
    last = store(git_repo)[-1]
    assert (last["kind"], last["round"], len(last["digest"])) == ("feedback", "1", 64)
    code, out = gate(capsys)
    assert code == 1 and refused(out) == [OPEN_IN(2, SECOND)]
    assert decide_in(capsys, "P1", "answered", "--round", "2")[0] == 0
    assert stored(git_repo) == [("P1", "wontfix", "1"), ("P1", "answered", "2")]
    assert gate_streams(capsys) == (0, "gate passed for demo\n", [])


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
    assert gate_streams(capsys) == (0, "gate passed for demo\n", [])


def test_an_id_twice_in_one_round_file_is_refused_for_that_file_only(git_repo, capsys):
    two_rounds(git_repo, capsys)
    first = git_repo.root / REVIEW / "pr-feedback-1.md"
    first.write_text(first.read_text() + first.read_text().splitlines()[-1].replace("Rename x", "Rename y") + "\n")
    twice = "P1: the id is on 2 rows of pr-feedback-1.md; give each its own id"
    code, out = gate(capsys)
    assert code == 1 and refused(out) == [twice, OPEN_IN(2, SECOND)]
    code, lines = decide_in(capsys, "P1", "wontfix", "--round", "1")
    assert (code, lines) == (
        1,
        ["P1 is the id of 2 rows of review/pr-feedback-1.md; give each row its own id"],
    )
    assert decide_in(capsys, "P1", "wontfix", "--round", "2")[0] == 0
    code, out = gate(capsys)
    assert code == 1 and refused(out) == [twice]
    assert stored(git_repo) == [("P1", "wontfix", "2")]


@pytest.mark.parametrize("spec", ["demo", None], ids=["its-spec", "no-spec"])
def test_a_decision_an_older_guard_recorded_clears_the_id_in_every_round_with_a_warning_per_round(
    git_repo, capsys, spec
):
    two_rounds(git_repo, capsys)
    older_record(git_repo, "P1", "wontfix", spec)
    warnings = [OLDER_GUARD_IN(1, "wontfix"), OLDER_GUARD_IN(2, "wontfix")]
    assert gate_streams(capsys) == (0, "gate passed for demo\n", warnings)
    feedback_file(git_repo, claim="rewritten: it was never bound")
    assert gate_streams(capsys) == (0, "gate passed for demo\n", warnings)
    # Binding one round, as the warning says, leaves the older record clearing the other.
    assert decide_in(capsys, "P1", "wontfix", "--round", "1")[0] == 0
    assert gate_streams(capsys) == (0, "gate passed for demo\n", [OLDER_GUARD_IN(2, "wontfix")])
    assert decide_in(capsys, "P1", "wontfix", "--round", "2")[0] == 0
    assert gate_streams(capsys) == (0, "gate passed for demo\n", [])


def test_revoking_one_round_leaves_an_older_record_clearing_the_other(git_repo, capsys):
    two_rounds(git_repo, capsys)
    older_record(git_repo, "P1", "answered")
    assert decide_in(capsys, "P1", "revoke", "--round", "2")[0] == 0
    code, out, err = gate_streams(capsys)
    assert (code, out) == (1, "")
    assert err == [OLDER_GUARD_IN(1, "answered"), "gate refused:", "- " + OPEN_IN(2, SECOND)]


@pytest.mark.parametrize(
    "location, claim, still_open",
    [("a.py:1", "Rename x", OPEN_IN(2, SECOND)), ("b.py:2", SECOND, OPEN_IN(1, "Rename x"))],
    ids=["round-1", "round-2"],
)
def test_a_bound_decision_with_no_round_counts_for_the_round_whose_row_it_matches(
    git_repo, capsys, location, claim, still_open
):
    two_rounds(git_repo, capsys)
    bound_without_a_round(git_repo, location, claim)
    code, out, err = gate_streams(capsys)
    assert (code, out, err) == (1, "", ["gate refused:", "- " + still_open])


def test_a_bound_decision_with_no_round_that_matches_no_row_is_reported_as_changed_in_each_round(git_repo, capsys):
    two_rounds(git_repo, capsys)
    bound_without_a_round(git_repo, "a.py:1", "Rename x")
    feedback_file(git_repo, claim="REWRITTEN")
    code, out = gate(capsys)
    assert code == 1 and refused(out) == [
        "P1 (pr-feedback-1.md): changed after the owner ruled on it; rule on it again",
        "P1 (pr-feedback-2.md): changed after the owner ruled on it; rule on it again",
    ]
    assert decide_in(capsys, "P1", "wontfix", "--round", "1")[0] == 0
    code, out = gate(capsys)
    assert code == 1
    assert refused(out) == ["P1 (pr-feedback-2.md): changed after the owner ruled on it; rule on it again"]
    assert decide_in(capsys, "P1", "answered", "--round", "2")[0] == 0
    assert gate_streams(capsys) == (0, "gate passed for demo\n", [])


def test_a_decision_given_in_one_round_is_refused_once_that_rounds_row_is_rewritten(git_repo, capsys):
    two_rounds(git_repo, capsys)
    assert decide_in(capsys, "P1", "wontfix", "--round", "1")[0] == 0
    assert decide_in(capsys, "P1", "wontfix", "--round", "2")[0] == 0
    feedback_file(git_repo, round_no=2, claim="REWRITTEN", location="b.py:2")
    code, out = gate(capsys)
    assert code == 1
    assert refused(out) == ["P1 (pr-feedback-2.md): changed after the owner ruled on it; rule on it again"]
    feedback_file(git_repo, round_no=2, claim="Rename x")  # round 1's row, word for word, is still round 2's row
    code, out = gate(capsys)
    assert code == 1
    assert refused(out) == ["P1 (pr-feedback-2.md): changed after the owner ruled on it; rule on it again"]


def test_export_and_import_carry_the_round_of_each_decision(git_repo, capsys):
    two_rounds(git_repo, capsys)
    assert decide_in(capsys, "P1", "wontfix", "--round", "1")[0] == 0
    assert decide_in(capsys, "P1", "wontfix", "--round", "2")[0] == 0  # same status, and often the same second
    assert main(["decisions", "export", "demo"]) == 0
    exported = (git_repo.root / REVIEW / "decisions.jsonl").read_text().splitlines()
    assert [json.loads(line).get("round") for line in exported] == ["1", "2"]
    (git_repo.guard / "decisions.jsonl").unlink()
    code, out = gate(capsys)
    assert code == 1 and "guard decisions import demo" in out
    assert main(["decisions", "import", "demo"]) == 0
    capsys.readouterr()
    assert stored(git_repo) == [("P1", "wontfix", "1"), ("P1", "wontfix", "2")]
    assert gate_streams(capsys) == (0, "gate passed for demo\n", [])
    assert main(["decisions", "import", "demo"]) == 0
    assert "nothing to import" in capsys.readouterr().out


def test_revoke_with_a_round_withdraws_only_that_rounds_decision(git_repo, capsys):
    two_rounds(git_repo, capsys)
    assert decide_in(capsys, "P1", "wontfix", "--round", "1")[0] == 0
    assert decide_in(capsys, "P1", "answered", "--round", "2")[0] == 0
    code, lines = decide_in(capsys, "P1", "revoke")
    assert (code, lines) == (1, [NAME_THE_ROUND("revoke")])
    code, lines = decide_in(capsys, "P1", "revoke", "--round", "1")
    assert (code, lines[0].split(" (")[0]) == (0, "recorded P1: revoke, round 1")
    assert stored(git_repo)[-1] == ("P1", "revoke", "1")
    code, out = gate(capsys)
    assert code == 1 and refused(out) == [OPEN_IN(1, "Rename x")]
    assert decide_in(capsys, "P1", "rejection-accepted", "--round", "1")[0] == 0
    assert gate_streams(capsys) == (0, "gate passed for demo\n", [])


def test_a_revoke_with_no_round_still_withdraws_the_decision_on_an_id_in_one_round(git_repo, capsys):
    done_plan(git_repo)
    rollup(git_repo, capsys, [FIXED])
    feedback_file(git_repo, round_no=2)
    assert decide_in(capsys, "P1", "wontfix")[0] == 0
    assert decide_in(capsys, "P1", "revoke")[0] == 0
    assert stored(git_repo) == [("P1", "wontfix", "2"), ("P1", "revoke", None)]
    code, out = gate(capsys)
    assert code == 1 and refused(out) == [OPEN_IN(2, "Rename x")]


def test_a_row_moved_to_another_rounds_file_is_open_there_and_the_gate_prints_the_command(git_repo, capsys):
    done_plan(git_repo)
    rollup(git_repo, capsys, [FIXED])
    feedback_file(git_repo)
    assert decide_in(capsys, "P1", "wontfix")[0] == 0
    assert gate(capsys)[0] == 0
    (git_repo.root / REVIEW / "pr-feedback-1.md").unlink()
    feedback_file(git_repo, round_no=2)
    code, out = gate(capsys)
    assert code == 1
    assert refused(out) == [
        OPEN_IN(2, "Rename x") + "; the owner's wontfix was recorded for this row in round 1, so record it for "
        "this round with `guard decide P1 wontfix --spec demo --round 2`"
    ]
    assert decide_in(capsys, "P1", "wontfix", "--round", "2")[0] == 0
    assert gate_streams(capsys) == (0, "gate passed for demo\n", [])


def test_a_decision_on_a_finding_is_untouched_by_a_feedback_round_that_reuses_its_id(git_repo, capsys):
    done_plan(git_repo)
    rollup(git_repo, capsys, [FIXED, BLOCKER])
    assert decide_in(capsys, "F7", "wontfix")[0] == 0
    assert stored(git_repo) == [("F7", "wontfix", None)]
    feedback_file(git_repo, row_id="F7", claim="a feedback row with the finding's id")
    feedback_file(git_repo, round_no=2, row_id="F7", claim="and another")
    code, out = gate(capsys)
    assert code == 1 and refused(out) == [
        "F7 (pr-feedback-1.md): PR feedback is open (a feedback row with the finding's id)",
        "F7 (pr-feedback-2.md): PR feedback is open (and another)",
    ]
    code, lines = decide_in(capsys, "F7", "wontfix", "--round", "1")
    assert (code, lines) == (
        1,
        [
            "F7 is a finding in review/rollup.md and a PR-feedback row in demo; "
            "give each its own id before the owner rules on one"
        ],
    )


def test_spec_status_reads_a_spec_with_one_round_decided_and_one_open_as_in_review(git_repo, capsys):
    two_rounds(git_repo, capsys)
    git_repo.commit("review")
    git_repo.git("branch", "spec/demo")
    assert decide_in(capsys, "P1", "wontfix", "--round", "1")[0] == 0
    assert main(["spec-status"]) == 0
    assert "| demo | In review |" in capsys.readouterr().out
    assert decide_in(capsys, "P1", "answered", "--round", "2")[0] == 0
    assert main(["spec-status"]) == 0
    out = capsys.readouterr()
    assert "| demo | Ready to complete |" in out.out and "warning" not in out.out + out.err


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


def test_a_stored_round_that_is_not_text_names_no_round_so_its_record_clears_nothing(git_repo, capsys):
    two_rounds(git_repo, capsys)
    assert decide_in(capsys, "P1", "wontfix", "--round", "1")[0] == 0
    write_store(git_repo, [{**store(git_repo)[0], "round": 1}])
    code, out = gate(capsys)
    assert code == 1 and refused(out) == [OPEN_IN(1, "Rename x"), OPEN_IN(2, SECOND)]
