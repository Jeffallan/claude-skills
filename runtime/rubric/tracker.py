"""`rubric tickets --json`: a read-only snapshot of the configured tracker's open tickets and spec groups.

The snapshot holds no body and no time of the run, so two reads of an unchanged tracker print the same bytes.
"""

from __future__ import annotations

import base64
from collections.abc import Callable
from datetime import UTC, datetime
import json
import os
from pathlib import Path
import re
import ssl
import subprocess
from typing import Any
import urllib.error
from urllib.parse import urlsplit
import urllib.request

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
    """`github.repo` as committed at HEAD, else `owner/repo` from the origin URL with any userinfo dropped; None when
    neither gives a name that fullmatches `owner/repo`."""
    configured = settings.get(cwd, "github.repo", "HEAD")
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


def _spec_labels(task: dict[str, Any]) -> list[str]:
    """The names of a Backlog.md task's `spec:<name>` labels, sorted."""
    return sorted(label.removeprefix("spec:") for label in task.get("labels") or [] if label.startswith("spec:"))


def _backlog_ticket(cwd: Path, top: Path, task: dict[str, Any], group: str | None) -> dict[str, Any]:
    """One open task as a ticket: its description and notes from `backlog task view`, its date from git."""
    view = _json(_cli(top, ["backlog", "task", "view", task["id"], "--json"]), "backlog task view")["task"]
    body = (view.get("description") or "") + "\n" + (view.get("implementationNotes") or "")
    return {
        "id": task["id"],
        "title": task["title"],
        "spec": spec_of(body, group),
        "group": group,
        "updated": _committed(cwd, view["path"]),
    }


def _backlog(cwd: Path) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Backlog.md: a task that is another task's parent is a group; a ticket's group is its parent's title, else a
    `spec:<name>` label. Open means a status other than `Done`."""
    top = gitutil.top(cwd)
    tasks = _json(_cli(top, ["backlog", "task", "list", "--json"]), "backlog task list")["tasks"]
    is_group = _backlog_group_ids(tasks)
    by_id = {t["id"]: t for t in tasks}
    groups = [
        {"id": t["id"], "name": t["title"], "state": "closed" if t["status"] == "Done" else "open"}
        for t in tasks
        if t["id"] in is_group
    ]
    tickets = [
        _backlog_ticket(cwd, top, task, _backlog_group(task, by_id, is_group))
        for task in tasks
        if task["id"] not in is_group and task["status"] != "Done"
    ]
    return tickets, groups


def _backlog_group_ids(tasks: list[dict[str, Any]]) -> set[str]:
    """Tasks that are another task's parent, or whose title a `spec:<name>` label names."""
    parents = {t["parentTaskId"] for t in tasks if t.get("parentTaskId")}
    labelled = {name for t in tasks for name in _spec_labels(t)}
    return {t["id"] for t in tasks if t["id"] in parents or t["title"] in labelled}


def _backlog_group(task: dict[str, Any], by_id: dict[str, dict[str, Any]], is_group: set[str]) -> str | None:
    """A task's group: its parent's title when the parent is a group, else its last `spec:<name>` label."""
    parent = by_id.get(task.get("parentTaskId") or "")
    if parent and parent["id"] in is_group:
        return parent["title"]
    labels = _spec_labels(task)
    return labels[-1] if labels else None


MAX_BODY = 10 * 1024 * 1024
MAX_PAGES = 200


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Refuse every redirect: a credential must never follow one to another origin."""

    def redirect_request(self, *_: Any) -> None:
        return None  # urllib then raises HTTPError with the 3xx code


def _post_json(origin: str, path: str, payload: dict[str, Any], headers: dict[str, str], what: str) -> Any:
    """POST JSON to `origin` + `path` over HTTPS and return the parsed reply. Any failure is a `GuardError` naming the
    HTTP code or the exception's type and the endpoint path, never a header and never more than 200 characters of
    the reply's `errorMessages`."""
    request = urllib.request.Request(
        origin + path,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", "Accept": "application/json", **headers},
        method="POST",
    )
    opener = urllib.request.build_opener(_NoRedirect, urllib.request.HTTPSHandler(context=ssl.create_default_context()))
    try:
        with opener.open(request, timeout=30) as reply:
            body = reply.read(MAX_BODY + 1)
    except urllib.error.HTTPError as exc:
        detail = ""
        try:
            messages = json.loads(exc.read(MAX_BODY)).get("errorMessages") or []
            detail = ": " + "; ".join(str(m) for m in messages)[:200] if messages else ""
        except (OSError, ValueError, AttributeError):
            pass
        raise GuardError(f"{what} request to {origin}{path} failed: HTTP {exc.code}{detail}") from None
    except (OSError, ValueError) as exc:  # URLError, timeouts and TLS errors are OSErrors
        raise GuardError(f"{what} request to {origin}{path} failed: {type(exc).__name__}") from None
    if len(body) > MAX_BODY:
        raise GuardError(f"{what} reply from {path} is over {MAX_BODY} bytes")
    try:
        return json.loads(body)
    except ValueError:
        raise GuardError(f"{what} reply from {path} is not JSON") from None


def _required(cwd: Path, *keys: str) -> list[Any]:
    values = [settings.get(cwd, key, "HEAD") for key in keys]
    missing = [key for key, value in zip(keys, values, strict=True) if value in (None, "")]
    if missing:
        raise BadInput(f"rubric tickets needs {', '.join(missing)} in .claude/workflow-config.json")
    return values


def _env(*names: str) -> list[str]:
    """Credentials from the environment only; the error names the unset variables and never a value."""
    values = [os.environ.get(name) or "" for name in names]
    if unset := [name for name, value in zip(names, values, strict=True) if not value]:
        raise BadInput(f"rubric tickets needs {', '.join(unset)} set in the environment")
    return values


def _scope(value: Any, key: str, kinds: tuple[str, ...]) -> tuple[str, str] | None:
    """A repoScope: `{}` (no filter) or one `{"<kind>": "<value>"}` with a non-empty string."""
    if value == {}:
        return None
    if isinstance(value, dict) and len(value) == 1:
        kind, scope = next(iter(value.items()))
        if kind in kinds and isinstance(scope, str) and scope:
            return kind, scope
    shapes = " or ".join(f'{{"{k}": "<value>"}}' for k in kinds)
    raise BadInput(f"{key} must be {{}} or {shapes}")


def jira_origin(site: Any) -> str:
    """`jira.site` as an https origin; refused, without echoing it, when it has another scheme, userinfo, no host,
    or a path, query or fragment. A port is allowed."""
    refusal = BadInput("jira.site must be an https host such as example.atlassian.net, with no userinfo or path")
    if not isinstance(site, str) or not site:
        raise refusal
    parts = urlsplit(site if "://" in site else f"https://{site}")
    try:
        parts.port  # noqa: B018 - a bad port raises here
    except ValueError:
        raise refusal from None
    if parts.scheme != "https" or "@" in parts.netloc or not parts.hostname:
        raise refusal
    if parts.path not in ("", "/") or parts.query or parts.fragment:
        raise refusal
    return f"https://{parts.netloc}"


def jql_quote(value: str) -> str:
    """A JQL string literal: backslashes and double quotes escaped, always quoted."""
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def adf_text(node: Any) -> str:
    """Plain text from an Atlassian Document Format description: one line per paragraph or hard break."""
    out: list[str] = []

    def walk(item: Any) -> None:
        if isinstance(item, list):
            for child in item:
                walk(child)
        elif isinstance(item, dict):
            kind = item.get("type")
            if kind == "text":
                out.append(str(item.get("text", "")))
            elif kind == "hardBreak":
                out.append("\n")
            walk(item.get("content") or [])
            if kind in ("paragraph", "heading", "codeBlock", "listItem", "blockquote"):
                out.append("\n")
        elif isinstance(item, str):
            out.append(item)

    walk(node)
    return "".join(out)


def _jira_search(origin: str, auth: str, jql: str, fields: list[str]) -> list[dict[str, Any]]:
    """Every issue a JQL search returns, paged by nextPageToken."""
    issues: list[dict[str, Any]] = []
    token = None
    for _ in range(MAX_PAGES):
        payload: dict[str, Any] = {"jql": jql, "fields": fields, "maxResults": 100}
        if token:
            payload["nextPageToken"] = token
        page = _post_json(origin, "/rest/api/3/search/jql", payload, {"Authorization": f"Basic {auth}"}, "Jira")
        if not isinstance(page, dict):
            raise GuardError("Jira reply from /rest/api/3/search/jql is not an object")
        issues += page.get("issues") or []
        token = page.get("nextPageToken")
        if page.get("isLast", not token) or not token:
            return issues
    raise GuardError(f"Jira returned more than {MAX_PAGES} pages; rubric tickets refuses a snapshot that large")


def jira(cwd: Path, tracker: str) -> dict[str, Any]:
    """Open non-Epic issues of `jira.project` in the repo's component or label; groups are the project's Epics."""
    site, project, repo_scope = _required(cwd, "jira.site", "jira.project", "jira.repoScope")
    origin = jira_origin(site)
    if not isinstance(project, str):
        raise BadInput("jira.project must be a project key such as KEY")
    scope = _scope(repo_scope, "jira.repoScope", ("component", "label"))
    email, token = _env("JIRA_EMAIL", "JIRA_API_TOKEN")
    auth = base64.b64encode(f"{email}:{token}".encode()).decode()
    where = f"project = {jql_quote(project)}"
    epics = _jira_search(origin, auth, f"{where} AND issuetype = Epic", ["summary", "status"])
    names = {e["key"]: e["fields"]["summary"] for e in epics}
    groups = [
        {
            "id": e["key"],
            "name": e["fields"]["summary"],
            "state": "closed" if e["fields"]["status"]["statusCategory"]["key"] == "done" else "open",
        }
        for e in epics
    ]
    if scope:
        where += f" AND {'labels' if scope[0] == 'label' else 'component'} = {jql_quote(scope[1])}"
    jql = f"{where} AND statusCategory != Done AND issuetype not in (Epic, subTaskIssueTypes())"
    tickets = []
    for issue in _jira_search(origin, auth, jql, ["summary", "description", "updated", "parent"]):
        fields = issue["fields"]
        group = names.get((fields.get("parent") or {}).get("key"))
        tickets.append(
            {
                "id": issue["key"],
                "title": fields["summary"],
                "spec": spec_of(adf_text(fields.get("description")), group),
                "group": group,
                "updated": utc(fields["updated"]),
            }
        )
    label = f"{project} {scope[0]}={scope[1]}" if scope else project
    return snapshot(tracker, label, tickets, groups)


LINEAR_ORIGIN = "https://api.linear.app"
_LINEAR_PAGE = "pageInfo { hasNextPage endCursor }"
_LINEAR_ISSUE = "nodes { identifier title description updatedAt project { name } }"
_LINEAR_OPEN = 'team: { key: { eq: $team } }, state: { type: { nin: ["completed", "canceled", "duplicate"] } }'
# constant queries: the team, label and cursor travel only as GraphQL variables
LINEAR_ISSUES = (
    "query($team: String!, $after: String) { issues(first: 100, after: $after, filter: { "
    + _LINEAR_OPEN
    + f" }}) {{ {_LINEAR_ISSUE} {_LINEAR_PAGE} }} }}"
)
LINEAR_LABELLED_ISSUES = (
    "query($team: String!, $label: String!, $after: String) { issues(first: 100, after: $after, filter: { "
    + _LINEAR_OPEN
    + f", labels: {{ name: {{ eq: $label }} }} }}) {{ {_LINEAR_ISSUE} {_LINEAR_PAGE} }} }}"
)
LINEAR_PROJECTS = (
    "query($team: String!, $after: String) { teams(filter: { key: { eq: $team } }) { nodes { "
    f"projects(first: 100, after: $after) {{ nodes {{ id name status {{ type }} }} {_LINEAR_PAGE} }} }} }} }}"
)


def _linear_connection(reply: Any, path: tuple[str, ...]) -> dict[str, Any]:
    """The connection object at `path` in a Linear reply; an `errors` reply or a non-object is a `GuardError`."""
    if not isinstance(reply, dict):
        raise GuardError("Linear reply from /graphql is not an object")
    if errors := reply.get("errors"):
        first = errors[0].get("message") if isinstance(errors, list) and isinstance(errors[0], dict) else errors
        raise GuardError(f"Linear refused the query: {str(first)[:200]}")
    found: Any = reply.get("data") or {}
    for step in path:
        if isinstance(found, list):  # the one team the key filter matched, or none
            found = found[0] if found and isinstance(found[0], dict) else {}
        found = found.get(step) or {} if isinstance(found, dict) else {}
    return found if isinstance(found, dict) else {}


def require_linear_team(reply: Any, team: str) -> None:
    """Refuse a projects reply whose team filter matched no team, so a mistyped `linear.team` exits 2 and never reads
    as a team with no work. Error and non-object replies are left to `_linear_connection`."""
    nodes = ((reply.get("data") or {}).get("teams") or {}).get("nodes") if isinstance(reply, dict) else None
    if nodes == []:
        raise BadInput(f"linear.team {team[:64]!r} matches no Linear team")


def _linear(
    key: str,
    query: str,
    variables: dict[str, Any],
    path: tuple[str, ...],
    first: Callable[[Any], None] | None = None,
) -> list[dict[str, Any]]:
    """Every node a paged Linear query returns at `path`, paged on endCursor; `first` checks the first page's reply."""
    nodes: list[dict[str, Any]] = []
    after = None
    for page_no in range(MAX_PAGES):
        reply = _post_json(
            LINEAR_ORIGIN,
            "/graphql",
            {"query": query, "variables": {**variables, "after": after}},
            {"Authorization": key},
            "Linear",
        )
        found = _linear_connection(reply, path)
        if first and not page_no:
            first(reply)
        nodes += found.get("nodes") or []
        page = found.get("pageInfo") or {}
        if not page.get("hasNextPage"):
            return nodes
        after = page.get("endCursor")
    raise GuardError(f"Linear returned more than {MAX_PAGES} pages; rubric tickets refuses a snapshot that large")


def linear(cwd: Path, tracker: str) -> dict[str, Any]:
    """Open issues of `linear.team`, with the repo's label when scoped; groups are the team's projects."""
    (team,) = _required(cwd, "linear.team")
    if not isinstance(team, str):
        raise BadInput("linear.team must be a team key such as ENG")
    scope = _scope(settings.get(cwd, "linear.repoScope", "HEAD") or {}, "linear.repoScope", ("label",))
    (key,) = _env("LINEAR_API_KEY")
    projects = _linear(
        key,
        LINEAR_PROJECTS,
        {"team": team},
        ("teams", "nodes", "projects"),
        first=lambda reply: require_linear_team(reply, team),
    )
    groups = [
        {
            "id": p["id"],
            "name": p["name"],
            "state": "closed" if (p.get("status") or {}).get("type") in ("completed", "canceled") else "open",
        }
        for p in projects
    ]
    if scope:
        issues = _linear(key, LINEAR_LABELLED_ISSUES, {"team": team, "label": scope[1]}, ("issues",))
    else:
        issues = _linear(key, LINEAR_ISSUES, {"team": team}, ("issues",))
    tickets = []
    for issue in issues:
        group = (issue.get("project") or {}).get("name")
        tickets.append(
            {
                "id": issue["identifier"],
                "title": issue["title"],
                "spec": spec_of(issue.get("description") or "", group),
                "group": group,
                "updated": utc(issue["updatedAt"]),
            }
        )
    return snapshot(tracker, f"{team} label={scope[1]}" if scope else team, tickets, groups)


TEXT_READERS = ("tiki", "backlog")


def text(cwd: Path, tracker: str) -> dict[str, Any]:
    """The text tracker, read through the tool the first word of `text.instructions` names."""
    from rubric.batches import tickets_dir

    instructions = settings.get(cwd, "text.instructions", "HEAD")
    word = instructions.split()[0] if isinstance(instructions, str) and instructions.split() else instructions
    if word not in TEXT_READERS:
        raise BadInput(
            f"rubric tickets reads the text tracker only through {', '.join(TEXT_READERS)}; "
            f"text.instructions starts with {word!r}"
        )
    try:
        folder = tickets_dir(cwd, "HEAD")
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
    "jira": jira,
    "linear": linear,
}


def read(cwd: Path) -> dict[str, Any]:
    """The snapshot of the configured tracker. Not a repo, a config that won't parse and a tracker with no reader
    are `NotARepo` or `BadInput` (exit 2); a failed tracker read is `GuardError` (exit 1)."""
    if gitutil.git_dir(cwd) is None:
        raise NotARepo(f"{cwd} is not inside a git repository")
    try:
        (name,) = _required(cwd, "tracker")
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
