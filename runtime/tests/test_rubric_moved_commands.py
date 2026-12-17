"""spec-index, spec-status, current-state and docs-drift in rubric match guard, but for the tool name rubric writes
and the gate and live-ticket columns rubric does not have; a file either tool wrote passes the other's --check."""

from __future__ import annotations

import json

from test_guard_spec_status import ROLLUP, on_branch, plan

NO_HOST = '{"codeHost": {"type": "none"}}'


def _run(main, args, capsys):
    capsys.readouterr()
    try:
        code = main(args)
    except SystemExit as exc:  # argparse refusals
        code = exc.code
    cap = capsys.readouterr()
    return code, cap.out, cap.err


def _tools():
    from rubric.__main__ import main as rubric
    from ticket_guard.__main__ import main as guard

    return guard, rubric


# spec-index -------------------------------------------------------------------


# spec-status ------------------------------------------------------------------


def test_spec_status_reads_the_gate_from_the_review_result_not_the_rollup(git_repo, capsys):
    _, rubric = _tools()
    git_repo.write(".claude/workflow-config.json", NO_HOST)
    git_repo.commit("config")
    on_branch(
        git_repo,
        "ready",
        {"implementation-plan.md": plan(["Done"]), "review/rollup.md": ROLLUP.format(tier="advisory")},
    )
    code, out, _ = _run(rubric, ["spec-status", "--json"], capsys)
    assert code == 0
    assert {r["spec"]: r["state"] for r in json.loads(out)}["ready"] == "In review"


# current-state ----------------------------------------------------------------


# docs-drift -------------------------------------------------------------------
