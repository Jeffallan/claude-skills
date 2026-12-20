"""In-process tests for `rubric tickets` and `rubric next` (launcher-interface-rv-4).

The RED tests of #591 to #598 run most of these paths through the archive in a subprocess, which coverage does not
see. These run them in this process, with the real `git`, `tiki` and `backlog`; nothing is stubbed. Jira and Linear
replies need an account, so only their request-side checks are here.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from test_guard_batches import goal_prompt
from test_guard_spec_status import on_branch, plan
from test_rubric_tickets_text import backlog_fixture, tiki_fixture


def _main(capsys, *argv: str) -> tuple[int | str | None, str, str]:
    from rubric.__main__ import main

    try:
        code = main(list(argv))
    except SystemExit as exc:
        code = exc.code
    out = capsys.readouterr()
    return code, out.out, out.err


def _snap(tmp_path: Path, tickets=(), groups=(), name: str = "snap.json") -> Path:
    path = tmp_path / name
    data = {"schema": 1, "tracker": "github-issues", "scope": "o/r", "tickets": list(tickets), "groups": list(groups)}
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def _ticket(ticket_id: str, spec: str | None = None, group: str | None = None) -> dict:
    return {"id": ticket_id, "title": "T", "spec": spec, "group": group, "updated": "2026-12-18T10:00:00Z"}


# --- next --tickets, in process ---


def test_next_with_a_snapshot_lists_create_and_triage_in_process(git_repo, capsys, tmp_path):
    on_branch(git_repo, "live", {"implementation-plan.md": plan(["Pending"])})
    on_branch(git_repo, "shipped", {"implementation-plan.md": plan(["Done"])}, completed=True)
    git_repo.git("branch", "spec/fresh")
    snap = _snap(
        tmp_path,
        [_ticket("9"), _ticket("10", spec="shipped", group="shipped"), _ticket("11", group="live"), _ticket("T1")],
        [
            {"id": "1", "name": "live", "state": "open"},
            {"id": "2", "name": "fresh", "state": "open"},
            {"id": "3", "name": "brand-new", "state": "open"},
            {"id": "4", "name": "Not Kebab", "state": "open"},
            {"id": "5", "name": "old", "state": "closed"},
        ],
    )
    code, out, err = _main(capsys, "next", "--json", "--tickets", str(snap))
    assert code == 0, err
    data = json.loads(out)
    ids = [a["id"] for a in data["actions"]]
    assert ids.count("fresh:create") == 1  # the Triaged spec's own create, not a second one
    assert "brand-new:create" in ids and "live:create" not in ids and "old:create" not in ids
    triage = next(a for a in data["actions"] if a["step"] == "triage")
    assert triage["tickets"] == [
        {"id": "9", "reason": "ungrouped"},
        {"id": "10", "reason": "open-in-completed-spec"},
        {"id": "T1", "reason": "open-in-completed-spec"},  # in shipped's completed plan
    ]
    assert any("Not Kebab" in w for w in data["warnings"])


@pytest.mark.parametrize(
    ("content", "said"),
    [("{not json", "is not JSON"), (json.dumps({"schema": 1}), "not a tickets.v1 snapshot")],
)
def test_a_bad_snapshot_exits_2_in_process(git_repo, capsys, tmp_path, content, said):
    path = tmp_path / "bad.json"
    path.write_text(content, encoding="utf-8")
    code, out, err = _main(capsys, "next", "--json", "--tickets", str(path))
    assert (code, out) == (2, "")
    assert said in err


def test_a_missing_or_oversized_snapshot_exits_2(git_repo, capsys, tmp_path):
    code, out, err = _main(capsys, "next", "--json", "--tickets", str(tmp_path / "absent.json"))
    assert (code, out) == (2, "") and "cannot read" in err
    big = tmp_path / "big.json"
    big.write_bytes(b" " * (10 * 1024 * 1024 + 1))
    code, out, err = _main(capsys, "next", "--json", "--tickets", str(big))
    assert (code, out) == (2, "") and "bytes" in err


def test_next_outside_a_repo_exits_2(tmp_path, capsys, monkeypatch):
    monkeypatch.chdir(tmp_path)
    code, out, err = _main(capsys, "next", "--json")
    assert (code, out) == (2, "") and "not inside a git repository" in err


# --- next's goal-action warnings ---


def test_a_planned_spec_without_a_goal_prompt_warns(git_repo, capsys):
    git_repo.git("branch", "spec/demo")  # demo's plan, but no goal-prompt.md
    code, out, err = _main(capsys, "next", "--json")
    assert code == 0, err
    data = json.loads(out)
    assert not [a for a in data["actions"] if a["spec"] == "demo"]
    assert any("no goal-prompt.md" in w for w in data["warnings"])


def test_a_ticket_id_unfit_for_a_prompt_gives_no_goal_batch(git_repo, capsys):
    goal_prompt(git_repo)
    plan_file = git_repo.root / "docs/specs/todo/demo/implementation-plan.md"
    plan_file.write_text(plan_file.read_text().replace("| T1 |", "| $(x) |"), encoding="utf-8")
    git_repo.commit("an unsafe ticket id")
    git_repo.git("branch", "spec/demo")
    code, out, err = _main(capsys, "next", "--json")
    assert code == 0, err
    data = json.loads(out)
    ids = {a["id"] for a in data["actions"]}
    assert "demo:goal" in ids and "demo:goal-batch" not in ids
    assert any("won't put in a prompt" in w for w in data["warnings"])


def test_a_bad_goal_setting_exits_2_from_next(git_repo, capsys):
    goal_prompt(git_repo)
    git_repo.git("branch", "spec/demo")
    git_repo.write(".claude/workflow-config.json", json.dumps({"text": {"ticketsDir": "../out"}}))
    git_repo.commit("a ticketsDir a relative rule can't hold")
    code, out, err = _main(capsys, "next", "--json")
    assert (code, out) == (2, "") and "text.ticketsDir" in err


# --- text trackers, in process, with the real CLIs ---


@pytest.mark.parametrize("build", [tiki_fixture, backlog_fixture], ids=["tiki", "backlog"])
def test_text_readers_run_in_process(git_repo, capsys, tmp_path, monkeypatch, build):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    repo = type(git_repo)(tmp_path / "repo")
    made = build(repo, dict(__import__("os").environ))
    monkeypatch.chdir(repo.root)
    code, out, err = _main(capsys, "tickets", "--json")
    assert code == 0, err
    snap = json.loads(out)
    assert snap["tracker"] == "text" and made["One"][0] in {t["id"] for t in snap["tickets"]}

    (repo.root / made["One"][1]).unlink()  # a ticket file the tool can't see any more is left out, not an error
    repo.git("add", "-A")
    repo.commit("drop one ticket")
    code, _, err = _main(capsys, "tickets", "--json")
    assert code == 0, err


def test_an_uncommitted_tiki_ticket_exits_2(git_repo, capsys, tmp_path, monkeypatch):
    import os
    import subprocess

    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    repo = type(git_repo)(tmp_path / "repo")
    tiki_fixture(repo, dict(os.environ))
    subprocess.run(
        ["tiki", "exec", 'create title="Fresh" status="ready"'],
        cwd=repo.root / "tickets",
        check=True,
        capture_output=True,
    )
    monkeypatch.chdir(repo.root)
    code, out, err = _main(capsys, "tickets", "--json")
    assert (code, out) == (2, "") and "is not committed" in err


@pytest.mark.parametrize(
    ("text", "said"),
    [
        ({"instructions": "tiki exec --help"}, "needs text.ticketsDir"),
        ({"instructions": "tiki exec --help", "ticketsDir": "/abs"}, "text.ticketsDir"),
        ({"instructions": ""}, "text.instructions starts with"),
    ],
)
def test_text_config_errors_exit_2(git_repo, capsys, text, said):
    git_repo.write(".claude/workflow-config.json", json.dumps({"tracker": "text", "text": text}))
    git_repo.commit("text config")
    code, out, err = _main(capsys, "tickets", "--json")
    assert (code, out) == (2, "") and said in err


@pytest.mark.parametrize(("tracker", "tool"), [("text", "tiki"), ("github-issues", "gh")])
def test_a_missing_tool_exits_2_naming_it(git_repo, capsys, monkeypatch, tmp_path, tracker, tool):
    config = {"tracker": tracker, "github": {"repo": "o/r"}, "text": {"instructions": "tiki", "ticketsDir": "t"}}
    git_repo.write(".claude/workflow-config.json", json.dumps(config))
    (git_repo.root / "t").mkdir()
    git_repo.commit("config")
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    (bin_dir / "git").symlink_to(__import__("shutil").which("git"))
    monkeypatch.setenv("PATH", str(bin_dir))
    code, out, err = _main(capsys, "tickets", "--json")
    assert (code, out) == (2, "") and f"{tool} is not installed" in err


# --- Jira and Linear: what needs no account ---


def test_jira_config_errors_exit_2_before_the_environment(git_repo, capsys, monkeypatch):
    monkeypatch.delenv("JIRA_EMAIL", raising=False)
    for jira, said in (
        ({"site": "x.atlassian.net"}, "jira.project, jira.repoScope"),
        ({"site": "x.atlassian.net", "project": 5, "repoScope": {}}, "jira.project"),
        ({"site": "x.atlassian.net", "project": "K", "repoScope": {"team": "a"}}, "jira.repoScope"),
        ({"site": "https://x.atlassian.net/path", "project": "K", "repoScope": {}}, "jira.site"),
        ({"site": "https://x.atlassian.net:notaport", "project": "K", "repoScope": {}}, "jira.site"),
    ):
        git_repo.write(".claude/workflow-config.json", json.dumps({"tracker": "jira", "jira": jira}))
        git_repo.commit("jira config")
        code, out, err = _main(capsys, "tickets", "--json")
        assert (code, out) == (2, ""), jira
        assert said in err, (jira, err)


def test_linear_config_errors_exit_2(git_repo, capsys):
    for linear, said in (({"team": 5}, "linear.team"), ({"team": "ENG", "repoScope": {"label": ""}}, "repoScope")):
        git_repo.write(".claude/workflow-config.json", json.dumps({"tracker": "linear", "linear": linear}))
        git_repo.commit("linear config")
        code, out, err = _main(capsys, "tickets", "--json")
        assert (code, out) == (2, ""), linear
        assert said in err


def test_jql_quote_escapes_and_always_quotes():
    from rubric.tracker import jql_quote

    assert jql_quote("web-app") == '"web-app"'
    assert jql_quote('a" OR project = "B') == '"a\\" OR project = \\"B"'
    assert jql_quote("back\\slash") == '"back\\\\slash"'


@pytest.mark.parametrize(
    ("site", "origin"),
    [("x.atlassian.net", "https://x.atlassian.net"), ("https://x.atlassian.net:8443/", "https://x.atlassian.net:8443")],
)
def test_jira_origin_accepts_a_bare_or_https_host(site, origin):
    from rubric.tracker import jira_origin

    assert jira_origin(site) == origin


@pytest.mark.parametrize("site", ["", 5, "ftp://x", "https://u:p@x", "https://x/a", "https://x?q=1", "https://x#f"])
def test_jira_origin_refuses_without_echoing(site):
    from rubric.errors import BadInput
    from rubric.tracker import jira_origin

    with pytest.raises(BadInput) as refused:
        jira_origin(site)
    assert "jira.site" in str(refused.value) and "u:p" not in str(refused.value)


def test_adf_text_keeps_one_line_per_block():
    from rubric.tracker import adf_text

    doc = {
        "type": "doc",
        "content": [
            {"type": "paragraph", "content": [{"type": "text", "text": "Body"}, {"type": "hardBreak"}]},
            {"type": "heading", "content": [{"type": "text", "text": "Spec: alpha"}]},
            "loose",
        ],
    }
    assert adf_text(doc) == "Body\n\nSpec: alpha\nloose"
    assert adf_text(None) == ""


def test_utc_normalizes_and_refuses():
    from rubric.errors import GuardError
    from rubric.tracker import utc

    assert utc("2024-01-01T10:00:00.000+0100") == "2024-01-01T09:00:00Z"
    assert utc("2024-01-01T10:00:00") == "2024-01-01T10:00:00Z"
    with pytest.raises(GuardError):
        utc("yesterday")


def test_linear_connection_reads_errors_and_paths():
    from rubric.errors import GuardError
    from rubric.tracker import _linear_connection

    page = {"nodes": [1], "pageInfo": {"hasNextPage": False}}
    assert (
        _linear_connection({"data": {"teams": {"nodes": [{"projects": page}]}}}, ("teams", "nodes", "projects")) == page
    )
    assert _linear_connection({"data": {"teams": {"nodes": []}}}, ("teams", "nodes", "projects")) == {}
    with pytest.raises(GuardError, match="refused the query: bad team"):
        _linear_connection({"errors": [{"message": "bad team"}]}, ("issues",))
    with pytest.raises(GuardError, match="not an object"):
        _linear_connection([], ("issues",))


def _require_linear_team():
    import importlib

    tracker = importlib.import_module("rubric.tracker")
    assert hasattr(tracker, "require_linear_team"), "rubric.tracker has no require_linear_team(reply, team)"
    return tracker.require_linear_team


def test_an_unmatched_linear_team_is_refused():
    from rubric.errors import BadInput

    require_linear_team = _require_linear_team()
    with pytest.raises(BadInput) as refused:
        require_linear_team({"data": {"teams": {"nodes": []}}}, "Typo")
    assert "linear.team" in str(refused.value)
    assert "'Typo'" in str(refused.value)
    with pytest.raises(BadInput) as long_refused:
        require_linear_team({"data": {"teams": {"nodes": []}}}, "x" * 200)
    assert "linear.team" in str(long_refused.value)
    assert "x" * 65 not in str(long_refused.value)  # the repr is capped at 64 characters


def test_a_linear_team_with_no_projects_is_not_refused():
    require_linear_team = _require_linear_team()
    assert require_linear_team({"data": {"teams": {"nodes": [{"projects": {"nodes": []}}]}}}, "ENG") is None


def test_github_repo_reads_the_origin_forms(git_repo):
    from rubric.tracker import github_repo

    assert github_repo(git_repo.root) is None  # no config, no origin
    git_repo.git("remote", "add", "origin", "git@github.com:acme/widgets.git")
    assert github_repo(git_repo.root) == "acme/widgets"
    git_repo.write(".claude/workflow-config.json", json.dumps({"github": {"repo": "not a repo"}}))
    git_repo.commit("chore: bad repo name")  # github.repo is read as committed at HEAD
    assert github_repo(git_repo.root) is None


@pytest.mark.parametrize(
    "bad",
    [
        {"schema": True, "tracker": "text", "scope": "s", "tickets": [], "groups": []},
        {"schema": 1, "tracker": "gitea", "scope": "s", "tickets": [], "groups": []},
        {"schema": 1, "tracker": "text", "scope": 1, "tickets": {}, "groups": []},
        {
            "schema": 1,
            "tracker": "text",
            "scope": "s",
            "tickets": [],
            "groups": [{"id": "1", "name": "a", "state": "x"}],
        },
        {
            "schema": 1,
            "tracker": "text",
            "scope": "s",
            "groups": [],
            "tickets": [{"id": "1", "title": "t", "spec": "Not Kebab", "group": None, "updated": "2026-12-18"}],
        },
        {"schema": 1, "tracker": "text", "scope": "s", "groups": [], "tickets": ["x"]},
    ],
)
def test_validate_refuses_what_the_schema_refuses(bad):
    import jsonschema
    from rubric.tracker import validate
    from tests.conftest import SCHEMAS

    assert validate(bad)
    assert not jsonschema.Draft202012Validator(json.loads((SCHEMAS / "tickets.v1.json").read_text())).is_valid(bad)


# --- real failures of the tools rubric starts (launcher-interface-rv-5) ---


def test_gh_failing_on_a_missing_repository_exits_2(git_repo, capsys):
    config = {"tracker": "github-issues", "github": {"repo": "Jeffallan/no-such-repository-for-rubric-tests"}}
    git_repo.write(".claude/workflow-config.json", json.dumps(config))
    git_repo.commit("a repository that does not exist")
    code, out, err = _main(capsys, "tickets", "--json")
    assert (code, out) == (2, "") and "gh failed" in err


def test_github_with_no_repository_name_exits_2(git_repo, capsys):
    git_repo.write(".claude/workflow-config.json", json.dumps({"tracker": "github-projects"}))
    git_repo.commit("no github.repo and no origin")
    code, out, err = _main(capsys, "tickets", "--json")
    assert (code, out) == (2, "") and "github.repo" in err


def test_backlog_without_a_project_exits_2(git_repo, capsys, tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    config = {"tracker": "text", "text": {"instructions": "backlog --help", "ticketsDir": "backlog"}}
    git_repo.write(".claude/workflow-config.json", json.dumps(config))
    git_repo.commit("backlog never initialized")
    code, out, err = _main(capsys, "tickets", "--json")
    assert (code, out) == (2, "") and "backlog" in err


def test_a_backlog_spec_label_groups_a_task_with_no_parent(git_repo, capsys, tmp_path, monkeypatch):
    import os
    import subprocess

    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    repo = type(git_repo)(tmp_path / "repo")
    backlog_fixture(repo, dict(os.environ))
    subprocess.run(
        ["backlog", "task", "create", "Loose", "-d", "No parent", "-l", "spec:alpha"],
        cwd=repo.root,
        check=True,
        capture_output=True,
    )
    repo.git("add", "-A")
    repo.commit("a labelled task")
    monkeypatch.chdir(repo.root)
    code, out, err = _main(capsys, "tickets", "--json")
    assert code == 0, err
    loose = next(t for t in json.loads(out)["tickets"] if t["title"] == "Loose")
    assert (loose["group"], loose["spec"]) == ("alpha", "alpha")
