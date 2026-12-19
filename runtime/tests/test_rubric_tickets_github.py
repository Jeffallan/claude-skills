"""`rubric tickets --json`: the GitHub reader and the tickets.v1 snapshot (#591).

The snapshot tests read this repository's real GitHub tracker through `gh auth`. `gh` runs as a subprocess, which the
in-process safety guard does not see. The body rule (AC5, AC6) is called as `rubric.tracker.spec_of(body, group)`:
no issue on the real tracker has a Released line after its Spec line, and creating one would be a tracker write.
"""

from __future__ import annotations

import importlib
import importlib.util
import json
from pathlib import Path
import re

SCHEMA = Path(__file__).resolve().parents[2] / "plugin" / "runtime" / "schemas" / "tickets.v1.json"
REPO = "Jeffallan/claude-skills"


def _configure(git_repo, config: dict) -> None:
    git_repo.write(".claude/workflow-config.json", json.dumps(config, indent=2) + "\n")
    git_repo.commit("chore: tracker config")


def _github(git_repo) -> None:
    _configure(git_repo, {"tracker": "github-issues", "specsRoot": "docs/specs", "github": {"repo": REPO}})


def _run(capsys, *argv: str) -> tuple[int, str, str]:
    from rubric.__main__ import main

    try:
        code = main(list(argv))
    except SystemExit as exit:  # argparse exits on an unknown command
        code = exit.code
    captured = capsys.readouterr()
    return code, captured.out, captured.err


def _snapshot(git_repo, capsys) -> dict:
    _github(git_repo)
    code, out, err = _run(capsys, "tickets", "--json")
    assert code == 0, f"tickets --json exited {code}: {err}"
    return json.loads(out)


def _tracker():
    assert importlib.util.find_spec("rubric.tracker") is not None, "rubric.tracker does not exist"
    tracker = importlib.import_module("rubric.tracker")
    assert hasattr(tracker, "spec_of"), "rubric.tracker has no spec_of(body, group)"
    return tracker


def _natural(ticket_id: str) -> list:
    return [int(part) if part.isdigit() else part for part in re.split(r"(\d+)", ticket_id)]


def test_the_github_snapshot_validates_against_the_schema(git_repo, capsys):
    snapshot = _snapshot(git_repo, capsys)

    import jsonschema

    jsonschema.validate(snapshot, json.loads(SCHEMA.read_text()))
    assert (snapshot["schema"], snapshot["tracker"]) == (1, "github-issues")
    assert snapshot["tickets"], "this repository has open issues"


def test_a_released_line_after_the_spec_line_clears_the_spec():
    tracker = _tracker()

    released = "Do the thing.\n\nSpec: alpha\n\nReleased from alpha: not landed\n"
    assert tracker.spec_of(released, None) is None
    regrouped = "Do the thing.\n\nSpec: alpha\n\nReleased from alpha: not landed\n\nSpec: beta\n"
    assert tracker.spec_of(regrouped, None) == "beta"


def test_spec_comes_from_the_last_spec_line_then_the_group(git_repo, capsys):
    tracker = _tracker()

    assert tracker.spec_of("Body.\n\nSpec: alpha\n\nSpec: beta\n", None) == "beta"
    assert tracker.spec_of("Body.\n\nSpec: alpha\n", "gamma") == "alpha"
    assert tracker.spec_of("Body with no spec line.\n", "gamma") == "gamma"
    assert tracker.spec_of("Body with no spec line.\n", None) is None

    snapshot = _snapshot(git_repo, capsys)
    names = {group["name"] for group in snapshot["groups"]}
    assert all(ticket["group"] is None or ticket["group"] in names for ticket in snapshot["tickets"])


def test_tickets_sort_in_natural_id_order_and_groups_keep_their_state(git_repo, capsys):
    snapshot = _snapshot(git_repo, capsys)

    ids = [ticket["id"] for ticket in snapshot["tickets"]]
    assert ids == sorted(ids, key=_natural)
    assert all(re.fullmatch(r"#\d+", ticket_id) for ticket_id in ids), ids
    names = [group["name"] for group in snapshot["groups"]]
    assert names == sorted(names)
    # workflow-fixes (#599) is a completed spec whose group issue is closed
    closed = [group for group in snapshot["groups"] if group["name"] == "workflow-fixes"]
    assert [(group["id"], group["state"].lower()) for group in closed] == [("#599", "closed")]


def test_an_unsupported_tracker_exits_2_naming_it(git_repo, capsys):
    # a text tracker is unsupported until #598 and then only for tiki and Backlog.md, so its message names "text"
    for config, named in (
        ({"tracker": "redmine"}, ("redmine", "github-issues")),
        ({"tracker": "text", "text": {"instructions": "docs/tickets.md", "ticketsDir": "tickets"}}, ("text",)),
    ):
        _configure(git_repo, config)
        code, out, err = _run(capsys, "tickets", "--json")
        assert (code, out) == (2, ""), (config, code, out, err)
        assert all(word in err for word in named), (config, err)
