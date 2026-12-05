import json
from pathlib import Path
import stat
import sys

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
    main(["decide", "T2", "accepted"])  # no spec: the gate applies it to every spec
    main(["decide", "F7", "wontfix", "--spec", "demo"])
    main(["decide", "X1", "wontfix", "--spec", "other"])
    assert main(["decisions", "export", "demo"]) == 0
    assert "2 decisions" in capsys.readouterr().out
    recs = [json.loads(x) for x in (git_repo.root / REVIEW / "decisions.jsonl").read_text().splitlines()]
    assert [(r["row"], r["spec"]) for r in recs] == [("T2", None), ("F7", "demo")]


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
    main(["decide", "F7", "accepted", "--spec", "demo"])
    main(["decisions", "import", "demo"])
    from ticket_guard import decisions

    assert decisions.latest(git_repo.root, "demo")["F7"] == "accepted"
    assert exported.is_file()


# revoking a decision ----------------------------------------------------------------


def test_revoke_withdraws_an_owner_decision_and_keeps_the_history(git_repo, capsys):
    done_plan(git_repo)
    fixed = dict(FINDINGS[0], status="fixed-verified")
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

    for status in ("wontfix", "revoke", "rejection-accepted"):
        main(["decide", "F7", status, "--spec", "demo"])
    assert decisions.latest(git_repo.root, "demo")["F7"] == "rejection-accepted"


def test_revoke_is_refused_in_goal_mode(git_repo, capsys):
    from ticket_guard import marker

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
