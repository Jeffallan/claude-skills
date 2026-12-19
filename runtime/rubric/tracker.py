"""`rubric tickets --json`: a read-only snapshot of the configured tracker's open tickets and spec groups.

The snapshot holds no body and no time of the run, so two reads of an unchanged tracker print the same bytes.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
import json
from pathlib import Path
import re
import subprocess
from typing import Any
from urllib.parse import urlsplit

from rubric import gitutil, settings
from rubric.errors import BadInput, CorruptGuardFile, GuardError, NotARepo

SPEC_NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
REPO_NAME = re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+")
MAX_NODES = 20_000
_SPEC_LINE = re.compile(r"^Spec:\s*(\S+)\s*$")
_RELEASED_LINE = re.compile(r"^Released from \S+:")


def spec_of(body: str, group: str | None) -> str | None:
    """The ticket's spec: its last `Spec:` line, cleared by a later `Released from <spec>:` line; with no `Spec:`
    line, the group's name unless a Released line says the ticket left it. A name that isn't kebab-case is None."""
    spec: str | None = None
    released = False
    for line in body.splitlines():
        if match := _SPEC_LINE.match(line):
            spec, released = match.group(1), False
        elif _RELEASED_LINE.match(line):
            released = True
    if released:
        return None
    name = spec if spec is not None else group
    return name if name is not None and SPEC_NAME.fullmatch(name) else None


def natural_key(ticket_id: str) -> list[Any]:
    """Sort key putting `#9` before `#10` and `ENG-9` before `ENG-10`: text and numbers alternate, so they align."""
    return [int(part) if part.isdigit() else part for part in re.split(r"(\d+)", ticket_id)]


def utc(ts: str) -> str:
    """A GitHub, Jira or Linear timestamp as `YYYY-MM-DDTHH:MM:SSZ`; one with no offset is read as UTC."""
    try:
        when = datetime.fromisoformat(ts)
    except (TypeError, ValueError):
        raise GuardError(f"the tracker returned a timestamp rubric can't read: {str(ts)[:40]!r}") from None
    if when.tzinfo is None:
        when = when.replace(tzinfo=UTC)
    return when.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def snapshot(tracker: str, scope: str, tickets: list[dict[str, Any]], groups: list[dict[str, Any]]) -> dict[str, Any]:
    """The tickets.v1 document: tickets in natural id order, groups by name then id."""
    keys = ("id", "title", "spec", "group", "updated")
    return {
        "schema": 1,
        "tracker": tracker,
        "scope": scope,
        "tickets": sorted(({k: t[k] for k in keys} for t in tickets), key=lambda t: natural_key(t["id"])),
        "groups": sorted(
            ({k: g[k] for k in ("id", "name", "state")} for g in groups),
            key=lambda g: (g["name"], natural_key(g["id"])),
        ),
    }


def github_repo(cwd: Path) -> str | None:
    """`github.repo` from the config, else `owner/repo` from the origin URL with any userinfo dropped; None when
    neither gives a name that fullmatches `owner/repo`."""
    configured = settings.get(cwd, "github.repo")
    if isinstance(configured, str) and configured:
        return configured if REPO_NAME.fullmatch(configured) else None
    url = gitutil.git(cwd, "remote", "get-url", "origin", check=False).strip()
    if not url:
        return None
    # a URL, or scp-like `git@github.com:owner/repo.git`
    path = urlsplit(url).path if "://" in url else url.rpartition(":")[2]
    parts = [p for p in path.removesuffix("/").removesuffix(".git").split("/") if p]
    name = "/".join(parts[-2:])
    return name if len(parts) >= 2 and REPO_NAME.fullmatch(name) else None


def _gh(cwd: Path, *args: str, timeout: int = 120) -> str:
    """Run a read-only `gh` call as argv; a missing `gh`, a timeout or a failure raises `GuardError`."""
    try:
        out = subprocess.run(["gh", *args], cwd=cwd, capture_output=True, text=True, timeout=timeout, check=False)
    except FileNotFoundError:
        raise GuardError("gh is not installed; rubric tickets reads GitHub through it") from None
    except subprocess.TimeoutExpired:
        raise GuardError(f"gh did not answer within {timeout}s") from None
    if out.returncode != 0:
        first = (out.stderr.strip().splitlines() or [f"exit {out.returncode}"])[0]
        raise GuardError(f"gh failed: {first}")
    return out.stdout


def _gh_issues(cwd: Path, repo: str, query: str) -> list[dict[str, Any]]:
    """Every issue (no PRs) a paginated REST listing returns, one compact JSON object per line."""
    jq = ".[] | select(.pull_request == null) | {number, title, body, state, updated_at, parent_issue_url, labels: [.labels[].name]}"
    lines = _gh(cwd, "api", "--paginate", f"repos/{repo}/issues?{query}&per_page=100", "--jq", jq).splitlines()
    if len(lines) > MAX_NODES:
        raise GuardError(f"{repo} returned more than {MAX_NODES} issues; rubric tickets refuses a snapshot that large")
    return [json.loads(line) for line in lines if line.strip()]


def github(cwd: Path, tracker: str) -> dict[str, Any]:
    """Groups are issues labelled `spec`, open and closed; tickets are the open issues without that label, grouped
    by their parent issue when the parent is a group."""
    repo = github_repo(cwd)
    if repo is None:
        raise BadInput("rubric tickets needs github.repo in .claude/workflow-config.json or a GitHub origin remote")
    spec_issues = _gh_issues(cwd, repo, "labels=spec&state=all")
    names = {issue["number"]: issue["title"] for issue in spec_issues}
    groups = [{"id": f"#{i['number']}", "name": i["title"], "state": i["state"].lower()} for i in spec_issues]
    tickets = []
    for issue in _gh_issues(cwd, repo, "state=open"):
        if "spec" in issue["labels"]:
            continue
        parent = (issue.get("parent_issue_url") or "").rpartition("/")[2]
        group = names.get(int(parent)) if parent.isdigit() else None
        tickets.append(
            {
                "id": f"#{issue['number']}",
                "title": issue["title"],
                "spec": spec_of(issue.get("body") or "", group),
                "group": group,
                "updated": utc(issue["updated_at"]),
            }
        )
    return snapshot(tracker, repo, tickets, groups)


def _cli(cwd: Path, argv: list[str], timeout: int = 60) -> str:
    """Run a text tracker's read verb as argv; a missing binary names the script that installs the pinned one."""
    try:
        out = subprocess.run(argv, cwd=cwd, capture_output=True, text=True, timeout=timeout, check=False)
    except FileNotFoundError:
        raise GuardError(
            f"{argv[0]} is not installed; scripts/install-rubric-tools.sh installs the pinned one"
        ) from None
    except subprocess.TimeoutExpired:
        raise GuardError(f"{argv[0]} did not answer within {timeout}s") from None
    if out.returncode != 0:
        first = (out.stderr.strip().splitlines() or [f"exit {out.returncode}"])[0]
        raise GuardError(f"{argv[0]} failed: {first}")
    return out.stdout


def _json(text: str, what: str) -> Any:
    try:
        return json.loads(text)
    except ValueError:
        raise GuardError(f"{what} did not print JSON") from None


def _committed(cwd: Path, rel: str) -> str:
    """The last commit date of a ticket file, never its mtime; an uncommitted file is refused by name."""
    when = gitutil.git(cwd, "log", "-1", "--format=%cI", "--", rel, check=False).strip()
    if not when:
        raise BadInput(f"{rel} is not committed; commit the ticket file so its date is the commit's")
    return utc(when)


_FRONT_ID = re.compile(r"^id:\s*(\S+)\s*$", re.M)


def _tiki(cwd: Path, folder: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """tiki: open tickets are those whose status is not `done`; a `spec:<name>` tag is the group."""
    top = gitutil.top(cwd)
    rows = _json(
        _cli(top / folder, ["tiki", "exec", "--format", "json", "select id, title, status, description, tags"]),
        "tiki exec",
    )
    files = {}
    for path in sorted((top / folder).rglob("*.md")):
        head = path.read_text(encoding="utf-8", errors="replace").split("\n---", 1)[0]
        if match := _FRONT_ID.search(head):
            files.setdefault(match.group(1), path.relative_to(top).as_posix())
    tickets, open_tags, tags = [], set(), set()
    for row in rows:
        mine = sorted(tag for tag in row.get("tags") or [] if tag.startswith("spec:"))
        tags.update(mine)
        if row.get("status") == "done":
            continue
        open_tags.update(mine)
        group = mine[-1].removeprefix("spec:") if mine else None
        rel = files.get(row["id"])
        if rel is None:
            raise GuardError(f"tiki listed {row['id']!r}, but no ticket file under {folder} has that id")
        tickets.append(
            {
                "id": row["id"],
                "title": row["title"],
                "spec": spec_of(row.get("description") or "", group),
                "group": group,
                "updated": _committed(cwd, rel),
            }
        )
    groups = [
        {"id": tag, "name": tag.removeprefix("spec:"), "state": "open" if tag in open_tags else "closed"}
        for tag in tags
    ]
    return tickets, groups


def _backlog(cwd: Path) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Backlog.md: a task that is another task's parent is a group; a ticket's group is its parent's title, else a
    `spec:<name>` label. Open means a status other than `Done`."""
    top = gitutil.top(cwd)
    tasks = _json(_cli(top, ["backlog", "task", "list", "--json"]), "backlog task list")["tasks"]
    parents = {t["parentTaskId"] for t in tasks if t.get("parentTaskId")}
    by_id = {t["id"]: t for t in tasks}
    labelled = {
        label.removeprefix("spec:") for t in tasks for label in t.get("labels") or [] if label.startswith("spec:")
    }
    is_group = {t["id"] for t in tasks if t["id"] in parents or t["title"] in labelled}
    groups = [
        {"id": t["id"], "name": t["title"], "state": "closed" if t["status"] == "Done" else "open"}
        for t in tasks
        if t["id"] in is_group
    ]
    tickets = []
    for task in tasks:
        if task["id"] in is_group or task["status"] == "Done":
            continue
        parent = by_id.get(task.get("parentTaskId") or "")
        labels = sorted(label.removeprefix("spec:") for label in task.get("labels") or [] if label.startswith("spec:"))
        group = parent["title"] if parent and parent["id"] in is_group else (labels[-1] if labels else None)
        view = _json(_cli(top, ["backlog", "task", "view", task["id"], "--json"]), "backlog task view")["task"]
        text = (view.get("description") or "") + "\n" + (view.get("implementationNotes") or "")
        tickets.append(
            {
                "id": task["id"],
                "title": task["title"],
                "spec": spec_of(text, group),
                "group": group,
                "updated": _committed(cwd, view["path"]),
            }
        )
    return tickets, groups


TEXT_READERS = ("tiki", "backlog")


def text(cwd: Path, tracker: str) -> dict[str, Any]:
    """The text tracker, read through the tool the first word of `text.instructions` names."""
    from rubric.batches import tickets_dir

    instructions = settings.get(cwd, "text.instructions")
    word = instructions.split()[0] if isinstance(instructions, str) and instructions.split() else instructions
    if word not in TEXT_READERS:
        raise BadInput(
            f"rubric tickets reads the text tracker only through {', '.join(TEXT_READERS)}; "
            f"text.instructions starts with {word!r}"
        )
    try:
        folder = tickets_dir(cwd)
    except GuardError as exc:
        raise BadInput(str(exc)) from None
    if folder is None:
        raise BadInput("rubric tickets needs text.ticketsDir for the text tracker")
    tickets, groups = _tiki(cwd, folder) if word == "tiki" else _backlog(cwd)
    return snapshot(tracker, folder, tickets, groups)


READERS: dict[str, Callable[[Path, str], dict[str, Any]]] = {
    "github-issues": github,
    "github-projects": github,
    "text": text,
}


def read(cwd: Path) -> dict[str, Any]:
    """The snapshot of the configured tracker. Not a repo, a config that won't parse and a tracker with no reader
    are `NotARepo` or `BadInput` (exit 2); a failed tracker read is `GuardError` (exit 1)."""
    if gitutil.git_dir(cwd) is None:
        raise NotARepo(f"{cwd} is not inside a git repository")
    try:
        name = settings.get(cwd, "tracker")
    except CorruptGuardFile as exc:
        raise BadInput(str(exc)) from None
    reader = READERS.get(name) if isinstance(name, str) else None
    if reader is None:
        raise BadInput(f"rubric tickets has no reader for tracker {name!r}; supported: {', '.join(READERS)}")
    return reader(cwd, name)


_TICKET_KEYS = {"id", "title", "spec", "group", "updated"}
_GROUP_KEYS = {"id", "name", "state"}
_SPEC_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_UPDATED_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
_TRACKER_VALUES = ("github-issues", "github-projects", "text", "jira", "linear")


def validate(data: Any) -> list[str]:
    """Where `data` breaks plugin/runtime/schemas/tickets.v1.json; empty when it matches. Mirrors every constraint
    the schema states, and nothing it can't: test_rubric_next_tickets.py holds the two to the same fixtures."""

    def closed(obj: Any, keys: set[str], where: str) -> bool:
        if not isinstance(obj, dict):
            out.append(f"{where} is not an object")
            return False
        if set(obj) != keys:
            out.append(f"{where} must have exactly the keys {', '.join(sorted(keys))}")
            return False
        return True

    def text(value: Any, where: str, pattern: re.Pattern[str] | None = None, null: bool = False) -> None:
        if value is None and null:
            return
        if not isinstance(value, str):
            out.append(f"{where} is not a string" + (" or null" if null else ""))
        elif pattern is not None and not pattern.search(value):
            out.append(f"{where} does not match {pattern.pattern}")

    out: list[str] = []
    if not closed(data, {"schema", "tracker", "scope", "tickets", "groups"}, "the snapshot"):
        return out
    if data["schema"] != 1 or isinstance(data["schema"], bool):
        out.append("schema is not 1")
    if data["tracker"] not in _TRACKER_VALUES or not isinstance(data["tracker"], str):
        out.append(f"tracker is not one of {', '.join(_TRACKER_VALUES)}")
    text(data["scope"], "scope")
    for key, keys in (("tickets", _TICKET_KEYS), ("groups", _GROUP_KEYS)):
        if not isinstance(data[key], list):
            out.append(f"{key} is not a list")
            continue
        for i, item in enumerate(data[key]):
            where = f"{key}[{i}]"
            if not closed(item, keys, where):
                continue
            text(item["id"], f"{where}.id")
            if key == "tickets":
                text(item["title"], f"{where}.title")
                text(item["spec"], f"{where}.spec", _SPEC_PATTERN, null=True)
                text(item["group"], f"{where}.group", null=True)
                text(item["updated"], f"{where}.updated", _UPDATED_PATTERN)
            else:
                text(item["name"], f"{where}.name")
                if item["state"] not in ("open", "closed") or not isinstance(item["state"], str):
                    out.append(f"{where}.state is not open or closed")
    return out
