"""`rubric tickets --json` on the text tracker's two fixed mappings (tiki and Backlog.md), read through the real CLIs."""

from __future__ import annotations

from datetime import datetime
import json
import os
from pathlib import Path
import subprocess

from conftest import RUBRIC_PYZ, rubric_cli
import jsonschema

SCHEMA = RUBRIC_PYZ.parent / "schemas" / "tickets.v1.json"
MTIME = 978307200  # 2001-01-01: far from every commit date, so a reader that uses mtime gets it wrong


def _env(tmp_path: Path) -> dict[str, str]:
    # tiki writes its default workflow.yaml under the XDG config dir on first use; keep it out of the real home
    return {**os.environ, "XDG_CONFIG_HOME": str(tmp_path / "xdg")}


def _run(argv: list[str], cwd: Path, env: dict[str, str]) -> str:
    result = subprocess.run(argv, cwd=cwd, env=env, capture_output=True, text=True, check=True)
    return result.stdout


def _commit_at(repo, rel: str, when: str, env: dict[str, str]) -> None:
    """Commit one ticket file with a fixed date, so its `updated` is known."""
    repo.git("add", "--", rel)
    stamped = {**env, "GIT_AUTHOR_DATE": when, "GIT_COMMITTER_DATE": when}
    subprocess.run(["git", "commit", "-q", "-m", f"ticket {rel}"], cwd=repo.root, env=stamped, check=True)


def _config(repo, instructions: str, tickets_dir: str) -> None:
    repo.write(
        ".claude/workflow-config.json",
        json.dumps({"tracker": "text", "text": {"instructions": instructions, "ticketsDir": tickets_dir}}),
    )
    repo.commit("config")


# Each ticket: (title, body, status, commit date). The spec follows operations.md: the last `Spec:` line, cleared by a
# later `Released from` line. A closed ticket is not in the snapshot.
TICKETS = [
    ("One", "Body one\n\nSpec: demo", "open", "2026-03-01T10:00:00+00:00"),
    ("Two", "Closed work\n\nSpec: demo", "done", "2026-03-02T10:00:00+00:00"),
    ("Three", "Body three\n\nSpec: demo\n\nReleased from demo: later", "open", "2026-03-03T10:00:00+00:00"),
    ("Four", "Body four\n\nSpec: demo\n\nSpec: other", "open", "2026-03-04T10:00:00+00:00"),
]
EXPECTED_SPEC = {"One": "demo", "Three": None, "Four": "other"}


def tiki_fixture(repo, env) -> dict[str, tuple[str, str]]:
    """Tickets made by `tiki exec 'create ...'` in `tickets/`; returns title -> (id, file)."""
    folder = repo.root / "tickets"
    folder.mkdir()
    made = {}
    for title, body, status, when in TICKETS:
        state = "done" if status == "done" else "ready"
        out = _run(
            ["tiki", "exec", f'create title="{title}" description="{body}" status="{state}"'], folder, env
        ).strip()
        assert out.startswith("created "), out
        ticket_id = out.split()[1]
        rel = f"tickets/{title.lower()}.md"
        assert (repo.root / rel).is_file(), sorted(p.name for p in folder.iterdir())
        _commit_at(repo, rel, when, env)
        made[title] = (ticket_id, rel)
    _config(repo, "tiki exec --help", "tickets")
    return made


def backlog_fixture(repo, env) -> dict[str, tuple[str, str]]:
    """Tickets made by `backlog task create` under a `demo` group task; returns title -> (id, file)."""
    _run(
        [
            "backlog",
            "init",
            "demo",
            "--defaults",
            "--check-branches",
            "false",
            "--include-remote",
            "false",
            "--auto-open-browser",
            "false",
        ],
        repo.root,
        env,
    )
    repo.commit("backlog init")
    _run(["backlog", "task", "create", "demo", "-d", "The demo spec group"], repo.root, env)
    repo.commit("group")
    made = {}
    for title, body, status, when in TICKETS:
        argv = ["backlog", "task", "create", title, "-d", body, "-p", "TASK-1"]
        if status == "done":
            argv += ["-s", "Done", "--no-dod-defaults"]
        out = _run(argv, repo.root, env)
        ticket_id = next(line.split()[-1] for line in out.splitlines() if line.startswith("Created task "))
        files = [p for p in (repo.root / "backlog" / "tasks").iterdir() if f"{ticket_id.lower()} - " in p.name]
        assert len(files) == 1, files
        rel = files[0].relative_to(repo.root).as_posix()
        _commit_at(repo, rel, when, env)
        made[title] = (ticket_id, rel)
    _config(repo, "backlog --help", "backlog")
    return made


def _touch_old(repo, made) -> None:
    for _, rel in made.values():
        os.utime(repo.root / rel, (MTIME, MTIME))


def _snapshot(repo, env) -> tuple[subprocess.CompletedProcess[str], dict | None]:
    result = rubric_cli("tickets", "--json", cwd=repo.root, env=env)
    assert (result.returncode, result.stderr) == (0, ""), (result.returncode, result.stderr, result.stdout)
    return result, json.loads(result.stdout)


def test_tiki_and_backlog_fixtures_validate(git_repo, tmp_path):
    env = _env(tmp_path)
    for build in (tiki_fixture, backlog_fixture):
        repo = type(git_repo)(tmp_path / build.__name__)
        made = build(repo, env)
        _touch_old(repo, made)
        _, snap = _snapshot(repo, env)

        jsonschema.validate(snap, json.loads(SCHEMA.read_text(encoding="utf-8")))
        assert snap["tracker"] == "text"
        by_id = {t["id"]: t for t in snap["tickets"]}
        assert made["Two"][0] not in by_id, f"{build.__name__}: a closed ticket is in the snapshot"
        for title, spec in EXPECTED_SPEC.items():
            ticket_id, rel = made[title]
            assert ticket_id in by_id, f"{build.__name__}: {title} ({ticket_id}) missing from {sorted(by_id)}"
            ticket = by_id[ticket_id]
            assert (ticket["title"], ticket["spec"]) == (title, spec), (build.__name__, ticket)
            committed = repo.git("log", "-1", "--format=%cI", "--", rel)
            assert datetime.fromisoformat(ticket["updated"]) == datetime.fromisoformat(committed), (
                build.__name__,
                title,
                ticket["updated"],
                committed,
            )


def test_two_text_runs_print_the_same_bytes(git_repo, tmp_path):
    env = _env(tmp_path)
    for build in (tiki_fixture, backlog_fixture):
        repo = type(git_repo)(tmp_path / build.__name__)
        build(repo, env)
        first, _ = _snapshot(repo, env)
        second, _ = _snapshot(repo, env)
        assert first.stdout.encode() == second.stdout.encode(), build.__name__
