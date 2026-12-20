"""launcher-interface-rv-6: `rubric tickets` reads the tracker keys as committed at HEAD, so an uncommitted
edit can neither redirect the Jira credential nor switch the tracker."""

from __future__ import annotations

import json

EMAIL = "sentinel-email-0b6d@example.invalid"
TOKEN = "sentinel-jira-token-2e8f71"
CONFIG = ".claude/workflow-config.json"


def _jira(site: str) -> dict:
    return {"tracker": "jira", "jira": {"site": site, "project": "KEY", "repoScope": {}}}


def _tickets(capsys) -> tuple[int | str | None, str, str]:
    from rubric.__main__ import main

    try:
        code = main(["tickets", "--json"])
    except SystemExit as exc:
        code = exc.code
    out = capsys.readouterr()
    return code, out.out, out.err


def test_jira_site_comes_from_head_not_the_working_tree(git_repo, capsys, monkeypatch):
    monkeypatch.setenv("JIRA_EMAIL", EMAIL)
    monkeypatch.setenv("JIRA_API_TOKEN", TOKEN)
    git_repo.write(CONFIG, json.dumps(_jira("https://127.0.0.1:9")))
    git_repo.commit("chore: jira tracker")
    # a loopback host the safety guard allows, so a read of the working tree would also fail fast with exit 2
    git_repo.write(CONFIG, json.dumps(_jira("https://localhost:9")))

    code, out, err = _tickets(capsys)
    assert code == 2
    assert out == ""
    assert "127.0.0.1:9" in err
    assert "localhost" not in err
    assert TOKEN not in err and EMAIL not in err


def test_tracker_comes_from_head_not_the_working_tree(git_repo, capsys, monkeypatch):
    for name in ("JIRA_EMAIL", "JIRA_API_TOKEN", "LINEAR_API_KEY"):
        monkeypatch.delenv(name, raising=False)
    git_repo.write(CONFIG, json.dumps(_jira("example.atlassian.net")))
    git_repo.commit("chore: jira tracker")
    git_repo.write(CONFIG, json.dumps({**_jira("example.atlassian.net"), "tracker": "linear", "linear": {"team": "T"}}))

    code, out, err = _tickets(capsys)
    assert code == 2
    assert out == ""
    assert "JIRA_EMAIL" in err and "JIRA_API_TOKEN" in err
    assert "LINEAR_API_KEY" not in err


def test_a_config_only_in_the_working_tree_is_a_missing_key(git_repo, capsys, monkeypatch):
    for name in ("JIRA_EMAIL", "JIRA_API_TOKEN"):
        monkeypatch.delenv(name, raising=False)
    git_repo.write(CONFIG, json.dumps(_jira("example.atlassian.net")))

    code, out, err = _tickets(capsys)
    assert code == 2
    assert out == ""
    assert "needs tracker" in err
    assert "JIRA_EMAIL" not in err
