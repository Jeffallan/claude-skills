"""AC13 to AC15, AC18 to AC22: `rubric next --json`, the offline and deterministic action list (#593)."""

from __future__ import annotations

import contextlib
import io
import json
import os
from pathlib import Path
import shutil

from conftest import rubric_cli
import jsonschema
from rubric.__main__ import main
from test_guard_batches import GOAL_FILE, argv_of, goal_prompt
from test_guard_current_state import with_state
from test_guard_spec_status import OVERVIEW, on_branch, plan

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = ROOT / "plugin" / "runtime" / "schemas" / "next.v1.json"
PLUGIN_JSON = ROOT / "plugin" / ".claude-plugin" / "plugin.json"


def run_next(capsys, *args: str) -> tuple[int | str | None, str, str]:
    """Exit code, stdout and stderr of `rubric next --json`; an unknown command counts as its argparse exit code."""
    try:
        code = main(["next", "--json", *args])
    except SystemExit as exc:
        code = exc.code
    out = capsys.readouterr()
    return code, out.out, out.err


def next_json(capsys, *args: str) -> dict:
    code, out, err = run_next(capsys, *args)
    assert code == 0, err
    return json.loads(out)


def launched(capsys, *args: str) -> list[str]:
    """The argv `rubric launch` prints, from `claude` on (a `cd ... &&` prefix is left out)."""
    try:
        code = main(["launch", *args])
    except SystemExit as exc:
        code = exc.code
    out = capsys.readouterr().out
    assert code == 0
    argv = argv_of(out)
    return argv[argv.index("claude") :]


def planned_spec(repo) -> None:
    """demo's goal prompt committed and a spec/demo branch at it: every ticket Pending, so the spec is Planned."""
    goal_prompt(repo)
    repo.git("branch", "spec/demo")


def by_id(data: dict) -> dict[str, dict]:
    return {a["id"]: a for a in data["actions"]}


def fresh_state(repo) -> None:
    """A compiled, committed current state, so `next` has no intake to propose."""
    with_state(repo)
    with contextlib.redirect_stdout(io.StringIO()):  # its "wrote ..." line is not next's output
        assert main(["current-state"]) == 0
    repo.commit("current state")


def test_two_runs_print_the_same_bytes(git_repo, capsys):
    planned_spec(git_repo)
    on_branch(git_repo, "draft", {"overview.md": OVERVIEW.format(name="draft", after="none", status="Draft")})
    code, first, err = run_next(capsys)
    assert code == 0, err
    assert first.strip(), "next printed nothing"
    code, second, _ = run_next(capsys)
    assert code == 0
    assert second == first


def test_next_validates_against_the_schema(git_repo, capsys):
    planned_spec(git_repo)
    on_branch(git_repo, "draft", {"overview.md": OVERVIEW.format(name="draft", after="none", status="Draft")})
    on_branch(git_repo, "built", {"implementation-plan.md": plan(["Done", "Done"])})
    on_branch(
        git_repo,
        "ready",
        {"implementation-plan.md": plan(["Done"]), "review/result.md": "# Review result\n\n**Result:** passed\n"},
    )
    data = next_json(capsys)

    assert SCHEMA.is_file(), f"{SCHEMA} is not shipped"
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    validator = jsonschema.validators.validator_for(schema)
    validator.check_schema(schema)
    assert schema.get("additionalProperties") is False  # closed objects: a new field is a v2
    validator(schema).validate(data)

    assert data["schema"] == 1
    assert data["rubric_version"] == json.loads(PLUGIN_JSON.read_text(encoding="utf-8"))["version"]
    assert git_repo.git("rev-parse", "spec/demo") in json.dumps(data["inputs"])
    # repo-level intake first, then spec actions by spec name, then step order
    assert [a["id"] for a in data["actions"]] == [
        "intake",
        "built:review",
        "demo:goal",
        "demo:goal-batch",
        "draft:create",
        "ready:complete",
    ]
    for action in data["actions"]:
        if action["mode"] == "attended":
            assert action["args"] == []


def test_a_pending_spec_yields_goal_actions_with_the_launch_args(git_repo, capsys):
    from rubric.batches import claude_args, kickoff, whole_kickoff

    planned_spec(git_repo)
    actions = by_id(next_json(capsys))
    goal, batch = actions["demo:goal"], actions["demo:goal-batch"]

    whole = launched(capsys, "demo")
    batched = launched(capsys, "demo", "--batch")
    for action, printed in ((goal, whole), (batch, batched)):
        assert (action["spec"], action["mode"], action["branch"]) == ("demo", "unattended", "spec/demo")
        assert action["args"] == claude_args(git_repo.root)
        assert action["args"] == printed[1:-2]  # what `rubric launch` prints between `claude` and `-- <prompt>`
        assert action["prompt"] == printed[-1]
    assert (goal["step"], batch["step"]) == ("goal", "goal-batch")
    assert goal["prompt"] == whole_kickoff(GOAL_FILE)
    assert batch["prompt"] == kickoff(GOAL_FILE, ["T1", "T2", "T3"])  # goal.batchSize defaults to 3
    assert "--" not in goal["args"]


def test_no_current_state_yields_an_intake_action(git_repo, capsys):
    planned_spec(git_repo)
    data = next_json(capsys)
    intake = [a for a in data["actions"] if a["step"] == "intake"]
    assert len(intake) == 1
    assert intake[0]["id"] == "intake" and intake[0]["mode"] == "attended" and intake[0]["args"] == []
    assert data["actions"][0]["id"] == "intake"  # repo-level actions come first

    fresh_state(git_repo)  # control: a compiled current state proposes no intake
    assert "intake" not in by_id(next_json(capsys))


def test_an_unreadable_config_exits_2_and_nothing_to_do_is_empty(git_repo, capsys):
    git_repo.git("rm", "-rq", "docs/specs")
    git_repo.commit("no specs")
    fresh_state(git_repo)
    data = next_json(capsys)
    assert data["actions"] == []

    git_repo.write(".claude/workflow-config.json", "{not json")
    git_repo.commit("a config rubric cannot read")
    code, out, err = run_next(capsys)
    assert (code, out) == (2, "")
    assert "workflow-config.json" in err


def test_next_makes_no_network_call(git_repo, capsys, tmp_path):
    """safety_guard (autouse) refuses any socket in this process; the archive run has no `gh` to start."""
    planned_spec(git_repo)
    git_repo.write(".claude/workflow-config.json", json.dumps({"codeHost": {"type": "github"}}))
    git_repo.commit("a GitHub code host, so a PR lookup would reach for gh")
    git_repo.git("remote", "add", "origin", "https://someone:sekret@github.com/acme/widgets.git")

    code, in_process, err = run_next(capsys)
    assert code == 0, err
    data = json.loads(in_process)
    assert data["repo"] == "acme/widgets"  # from the origin, userinfo stripped
    assert "sekret" not in in_process

    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    (bin_dir / "git").symlink_to(shutil.which("git"))
    env = {**os.environ, "PATH": str(bin_dir)}
    assert shutil.which("gh", path=env["PATH"]) is None
    archived = rubric_cli("next", "--json", cwd=git_repo.root, env=env)
    assert archived.returncode == 0, archived.stderr
    assert archived.stdout == in_process


def test_goal_settings_come_from_head_and_warn_in_json(git_repo, capsys):
    planned_spec(git_repo)
    default = by_id(next_json(capsys))["demo:goal"]["args"]
    assert default[:2] == ["--permission-mode", "auto"]
    assert "goal." not in json.dumps(next_json(capsys)["warnings"])

    # an uncommitted edit, as a goal session could leave for the next unattended launch
    git_repo.write(
        ".claude/workflow-config.json",
        json.dumps({"goal": {"permissionMode": "bypassPermissions", "extraArgs": ["--settings", "planted.json"]}}),
    )
    data = next_json(capsys)
    assert by_id(data)["demo:goal"]["args"] == default
    assert "bypassPermissions" not in json.dumps(data)

    git_repo.write(
        ".claude/workflow-config.json",
        json.dumps({"goal": {"permissionMode": "acceptEdits", "extraArgs": ["--plugin-dir", "build"]}}),
    )
    git_repo.commit("a committed non-default goal config")
    data = next_json(capsys)
    args = by_id(data)["demo:goal"]["args"]
    assert args[args.index("--permission-mode") + 1] == "acceptEdits"
    assert args[args.index("--plugin-dir") + 1] == "build"
    warnings = json.dumps(data["warnings"])
    assert "goal.permissionMode" in warnings and "goal.extraArgs" in warnings


def test_an_unsafe_spec_name_yields_no_action(git_repo, capsys):
    planned_spec(git_repo)
    bad = "spec/$(id)"
    git_repo.git("branch", bad)
    data = next_json(capsys)

    assert not [a for a in data["actions"] if "$(" in json.dumps(a)]
    assert "$(id)" in json.dumps(data["warnings"])
    assert {"demo:goal", "demo:goal-batch"} <= set(by_id(data))  # control: the safe spec keeps its actions
