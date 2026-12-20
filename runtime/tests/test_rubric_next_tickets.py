"""`rubric next --json --tickets <file>`: a tracker snapshot adds `create` and `triage` actions, its sha256 joins the
inputs, and the runtime snapshot check agrees with plugin/runtime/schemas/tickets.v1.json (#594)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from conftest import rubric_cli
from test_guard_spec_status import on_branch, plan

SCHEMA = Path(__file__).resolve().parents[2] / "plugin" / "runtime" / "schemas" / "tickets.v1.json"


def ticket(id, spec=None, group=None, title="A ticket"):
    return {"id": id, "title": title, "spec": spec, "group": group, "updated": "2026-12-18T10:00:00Z"}


def group(id, name, state="open"):
    return {"id": id, "name": name, "state": state}


def snapshot(tickets=(), groups=()):
    return {"schema": 1, "tracker": "github-issues", "scope": "open", "tickets": list(tickets), "groups": list(groups)}


def write_snapshot(tmp_path, data, name="snap.json"):
    path = tmp_path / name
    path.write_text(data if isinstance(data, str) else json.dumps(data, indent=2), encoding="utf-8")
    return path


def run_next(repo, snap):
    return rubric_cli("next", "--json", "--tickets", str(snap), cwd=repo.root)


def ok_json(result):
    assert result.returncode == 0, (result.returncode, result.stderr)
    return json.loads(result.stdout)


def test_triage_lists_ungrouped_and_completed_spec_tickets(git_repo, tmp_path):
    on_branch(git_repo, "live", {"implementation-plan.md": plan(["Pending"])})
    on_branch(git_repo, "shipped", {"implementation-plan.md": plan(["Done"])}, completed=True)
    snap = write_snapshot(
        tmp_path,
        snapshot(
            [ticket("1"), ticket("2", spec="shipped", group="20"), ticket("3", spec="live", group="30")],
            [group("20", "shipped"), group("30", "live")],
        ),
    )

    out = ok_json(run_next(git_repo, snap))

    triage = [a for a in out["actions"] if a["step"] == "triage"]
    assert len(triage) == 1
    assert sorted((t["id"], t["reason"]) for t in triage[0]["tickets"]) == [
        ("1", "ungrouped"),
        ("2", "open-in-completed-spec"),
    ]


def test_a_group_without_a_spec_folder_yields_one_create_action(git_repo, tmp_path):
    git_repo.git("branch", "spec/alpha")  # a Triaged spec: branch, no folder
    snap = write_snapshot(
        tmp_path,
        snapshot(
            [ticket("1", spec="alpha", group="10"), ticket("2", spec="beta", group="11")],
            [group("10", "alpha"), group("11", "beta")],
        ),
    )

    out = ok_json(run_next(git_repo, snap))

    ids = [a["id"] for a in out["actions"]]
    assert ids.count("alpha:create") == 1
    assert ids.count("beta:create") == 1
    created = {a["id"]: a for a in out["actions"] if a["id"] in ("alpha:create", "beta:create")}
    assert {a["step"] for a in created.values()} == {"create"}


def test_the_snapshot_hash_is_an_input_and_a_bad_snapshot_exits_2(git_repo, tmp_path):
    good = write_snapshot(tmp_path, snapshot([ticket("1")]))
    out = ok_json(run_next(git_repo, good))
    digest = hashlib.sha256(good.read_bytes()).hexdigest()
    assert digest in out["inputs"]["tickets"]

    bad = write_snapshot(tmp_path, {**snapshot(), "schema": 2}, name="bad.json")
    result = run_next(git_repo, bad)
    assert (result.returncode, result.stdout) == (2, "")
    assert "usage:" not in result.stderr  # the snapshot check refused it, not argparse


VALID = {
    "empty": snapshot(),
    "ungrouped": snapshot([ticket("1")]),
    "grouped": snapshot(
        [ticket("2", spec="alpha", group="10"), ticket("10", spec="alpha", group="10")],
        [group("10", "alpha"), group("11", "old", state="closed")],
    ),
}
INVALID = {
    "schema-2": {**snapshot(), "schema": 2},
    "no-tickets": {k: v for k, v in snapshot().items() if k != "tickets"},
    "extra-top-level-key": {**snapshot(), "generated": "2026-12-18T10:00:00Z"},
    "ticket-without-title": snapshot([{k: v for k, v in ticket("1").items() if k != "title"}]),
    "ticket-with-body": snapshot([{**ticket("1"), "body": "text"}]),
    "integer-ticket-id": snapshot([{**ticket("1"), "id": 1}]),
    "group-without-state": snapshot(groups=[{"id": "10", "name": "alpha"}]),
    "top-level-list": [],
}


def test_the_runtime_check_agrees_with_the_schema(git_repo, tmp_path):
    import jsonschema

    fixtures = {**{n: (d, True) for n, d in VALID.items()}, **{n: (d, False) for n, d in INVALID.items()}}
    expected = {n: ok for n, (_, ok) in fixtures.items()}

    runtime = {}
    for name, (data, _) in fixtures.items():
        result = run_next(git_repo, write_snapshot(tmp_path, data, name=f"{name}.json"))
        assert result.returncode in (0, 2), (name, result.returncode, result.stderr)
        runtime[name] = result.returncode == 0
    assert runtime == expected

    assert SCHEMA.is_file(), SCHEMA
    validator = jsonschema.Draft202012Validator(json.loads(SCHEMA.read_text(encoding="utf-8")))
    schema = {name: validator.is_valid(data) for name, (data, _) in fixtures.items()}
    assert schema == expected


def test_two_runs_with_one_snapshot_print_the_same_bytes(git_repo, tmp_path):
    on_branch(git_repo, "live", {"implementation-plan.md": plan(["Pending"])})
    snap = write_snapshot(
        tmp_path,
        snapshot([ticket("2"), ticket("1", spec="gamma", group="5")], [group("5", "gamma")]),
    )

    first, second = run_next(git_repo, snap), run_next(git_repo, snap)

    assert first.returncode == 0, first.stderr
    assert first.stdout.strip()
    assert (second.returncode, second.stdout) == (0, first.stdout)
