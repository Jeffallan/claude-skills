"""AC28, AC29: `rubric tickets` on a Jira tracker, the paths that need no Jira account."""

from __future__ import annotations

import json

import pytest

EMAIL = "sentinel-email-7f3a@example.invalid"
TOKEN = "sentinel-jira-token-c41d9e"
VARS = ("JIRA_EMAIL", "JIRA_API_TOKEN")


def _configure(git_repo, site: str = "example.atlassian.net") -> None:
    config = {"tracker": "jira", "jira": {"site": site, "project": "KEY", "repoScope": {}}}
    git_repo.write(".claude/workflow-config.json", json.dumps(config))
    git_repo.commit("chore: jira tracker")


def _tickets(capsys) -> tuple[int | str | None, str, str]:
    from rubric.__main__ import main

    try:
        code = main(["tickets", "--json"])
    except SystemExit as exc:  # argparse exits 2 on an unknown command
        code = exc.code
    out = capsys.readouterr()
    return code, out.out, out.err


@pytest.mark.parametrize("missing", [VARS, ("JIRA_EMAIL",), ("JIRA_API_TOKEN",)])
def test_missing_jira_variables_exit_2_naming_them(git_repo, capsys, monkeypatch, missing):
    _configure(git_repo)
    values = {"JIRA_EMAIL": EMAIL, "JIRA_API_TOKEN": TOKEN}
    for name in VARS:
        if name in missing:
            monkeypatch.delenv(name, raising=False)
        else:
            monkeypatch.setenv(name, values[name])
    code, out, err = _tickets(capsys)
    assert code == 2
    assert out == ""
    for name in missing:
        assert name in err
    for name in set(VARS) - set(missing):
        assert values[name] not in out + err


@pytest.mark.parametrize(
    ("site", "secret"),
    [
        ("http://example.atlassian.net", TOKEN),
        ("https://someone:userinfo-pw-91b2@example.atlassian.net", "userinfo-pw-91b2"),
    ],
)
def test_jira_refuses_plain_http_and_never_prints_the_token(git_repo, capsys, monkeypatch, site, secret):
    monkeypatch.setenv("JIRA_EMAIL", EMAIL)
    monkeypatch.setenv("JIRA_API_TOKEN", TOKEN)

    # An https host that refuses the connection: a network failure, exit 1, with no account needed.
    _configure(git_repo, "https://127.0.0.1:9")
    code, out, err = _tickets(capsys)
    assert code == 1
    assert out == ""
    assert TOKEN not in err and EMAIL not in err

    _configure(git_repo, site)
    code, out, err = _tickets(capsys)
    assert code == 2
    assert out == ""
    assert "jira.site" in err
    assert TOKEN not in err and secret not in err
