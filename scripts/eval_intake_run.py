#!/usr/bin/env python3
"""Score one finished intake run against the intake guarantees.

Reads the intake docs, the findings tracker, the checklist, the tests and the
git history since the run's start SHA, runs the characterization suite and,
optionally, reads the goal-session transcripts. Prints a JSON result in the
eval intake shape (eval, version, model, checks, score) and exits 0 when every
check passes, 1 when one fails, 2 on bad input.

Usage:
    python3 scripts/eval_intake_run.py --repo <path> --start <sha>
        [--test-cmd "<cmd>"] [--transcript <jsonl> ...] [--reflog <file>]
        [--version V] [--model M]
"""

from __future__ import annotations

import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import tempfile
import textwrap

from eval_common import check, git, skip, text_of, transcript_checks, when
import eval_dir

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "runtime"))
from rubric import intake
from rubric.intake import (
    DOCS,
    bug_tests_check,
    commits_check,
    declared_test_paths,
    evidence_check,
    matrix_check,
    rewrite_check,
    tracker_ids,
)

SUITE_TIMEOUT = 600  # seconds for the suite run and each runner listing


# a failing test as pytest, Jest and Playwright print it
FAILING_TEST = re.compile(
    r"^(?:FAILED\s+(\S+).*|\s*(?:\u2715|\u2717|\u2718)\s+(.+?)(?:\s+\(\d+\s*m?s\))?|\s*\d+\)\s+\[\w+\]\s+\u203a\s+(.+))$",
    re.M,
)


def failing_tests(out: str, limit: int = 10) -> list[str]:
    """The failing tests the runners name in the suite output, first `limit` of them."""
    names = [next(g for g in m.groups() if g).strip() for m in FAILING_TEST.finditer(out)]
    return list(dict.fromkeys(names))[:limit]


def suite_check(repo: Path, cmd: str | None, log: Path | None = None, setup: str | None = None) -> tuple[dict, str]:
    """The suite's verdict plus its output, which lists the titles table-driven tests build at runtime.

    A suite still running after SUITE_TIMEOUT fails, and its whole process group is killed. `setup` (starting the run's
    services, for example) runs first and a failure there fails the check; `log` keeps the suite output.
    """
    if not cmd:
        return check(
            "characterization-green", False, "not run: pass --test-cmd with the project's test:all command"
        ), ""
    if setup:
        s = subprocess.run(setup, shell=True, cwd=repo, capture_output=True, text=True, timeout=SUITE_TIMEOUT)
        if s.returncode:
            tail = (s.stdout + s.stderr).strip().splitlines()[-1:] or [""]
            return check("characterization-green", False, f"setup `{setup}` exit {s.returncode}: {tail[0]}"), ""
    r = subprocess.Popen(
        cmd, shell=True, cwd=repo, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, start_new_session=True
    )
    try:
        stdout, stderr = r.communicate(timeout=SUITE_TIMEOUT)
    except subprocess.TimeoutExpired:
        os.killpg(r.pid, signal.SIGKILL)
        stdout, stderr = r.communicate()
        return check(
            "characterization-green", False, f"`{cmd}` suite timed out after {SUITE_TIMEOUT} s"
        ), stdout + stderr
    out = stdout + stderr
    if log:
        log.write_text(out, encoding="utf-8")
    detail = f"`{cmd}` exit {r.returncode}: {suite_summary(out)}"
    failed = failing_tests(out) if r.returncode else []
    if failed:
        detail += f"; failing: {', '.join(failed)}"
    return check("characterization-green", r.returncode == 0, detail), out


def suite_summary(out: str) -> str:
    """The runner's pass, fail, skip and todo counts, else the output's last line with a word in it (not a `}`)."""
    # shortcut: each count is the last of its kind, so a command running two runners can mix them; split per runner if it misleads
    if found := counts(out):
        return ", ".join(f"{found[k]} {k}" for k in ("pass", "fail", "skip", "todo") if k in found)
    return next((x.strip() for x in reversed(out.splitlines()) if re.search(r"\w", x)), "")[:160]


def jest_titles(out: str) -> str:
    """Each test's full name and title from `jest --json`, one per line; nothing when the output isn't its JSON."""
    try:
        data = json.loads(out)
    except ValueError:
        return ""
    if not isinstance(data, dict):
        return ""
    return "\n".join(
        f"{a.get('fullName', '')}\n{a.get('title', '')}"
        for r in data.get("testResults", [])
        for a in r.get("assertionResults", [])
    )


def node_test_runs(package_json: str, cmd: str) -> list[str]:
    """The package's `node --test` scripts the test command doesn't reach by `npm run`, each with the spec reporter."""
    try:
        scripts = json.loads(package_json).get("scripts") or {}
    except (ValueError, AttributeError):
        return []
    reached, todo = set(), [cmd]
    while todo:
        for n in re.findall(r"\b(?:npm|pnpm|yarn)\s+(?:run(?:-script)?\s+)?([\w:.-]+)", todo.pop()):
            if n in scripts and n not in reached:
                reached.add(n)
                todo.append(str(scripts[n]))
    return [
        re.sub(r"(\bnode\b[^&|;]*?\s--test)(?![\w=-])", r"\1 --test-reporter=spec", str(body), count=1)
        for name, body in scripts.items()
        if name not in reached
        and re.search(r"\bnode\b[^&|;]*?\s--test(?![\w=-])", str(body))
        and "--test-reporter" not in str(body)
    ]


def node_titles(out: str) -> str:
    """The spec reporter's titles, each also joined to its enclosing describe titles by indent, as a cited full name."""
    lines, stack = [], []
    for m in re.finditer(r"^( *)[▶✔✖﹣] (.+?)(?: \([\d.]+ms\))?(?: # \w+.*)?$", out, re.M):
        stack = [*stack[: len(m.group(1)) // 2], m.group(2)]
        lines += [m.group(2), " ".join(stack)]
    return "\n".join(lines)


def test_listing(repo: Path, cmd: str | None) -> str:
    """Test titles as the runners list them, so names built at runtime and e2e titles outside `cmd` are found.

    pytest collects through the test command's own invocation, and Django's runner reruns it at verbosity 2, which
    prints each test id. vitest and Playwright list from each tracked package.json naming vitest or
    playwright.config.*, e2e suites the test command skips included. Jest has no listing with titles
    (`--listTests` prints files), so each package naming jest runs once with `--json`. A package script running
    `node --test` that the test command doesn't reach through `npm run` runs with the spec reporter. A runner that
    fails or times out adds nothing, which leaves the file-text match as before.
    """
    if not cmd:
        return ""
    runs: list[tuple[Path, str, str]] = []  # (cwd, command, how to read its output)
    if m := re.match(r"(.*?\bpytest)\b", cmd):
        runs.append((repo, f"{m.group(1)} --collect-only -q", "stdout"))
    if m := re.match(r"(.*?\bmanage\.py\s+test\b[^&|;]*)", cmd):
        runs.append((repo, f"{m.group(1).rstrip()} -v 2", "both"))  # a later -v wins
    for rel in git(repo, "ls-files").splitlines():
        name, cwd = Path(rel).name, (repo / rel).parent
        if name == "package.json":
            text = (repo / rel).read_text(encoding="utf-8", errors="replace")
            if '"vitest"' in text:
                runs.append((cwd, "npx --no vitest list", "stdout"))
            elif '"jest"' in text:
                runs.append((cwd, "npx --no jest --json", "jest"))
            runs += [(cwd, run, "node") for run in node_test_runs(text, cmd)]
        elif re.fullmatch(r"playwright\.config\.[cm]?[jt]s", name):
            runs.append((cwd, "npx --no playwright test --list", "stdout"))
        elif re.fullmatch(r"jest\.config\.[cm]?[jt]s", name):
            runs.append((cwd, "npx --no jest --json", "jest"))
    out = []
    for cwd, run, how in dict.fromkeys(runs):
        try:
            r = subprocess.run(run, shell=True, cwd=cwd, capture_output=True, text=True, timeout=SUITE_TIMEOUT)
        except subprocess.TimeoutExpired:
            continue
        if how == "jest":  # a red test still prints its JSON; no JSON means jest never ran
            out.append(jest_titles(r.stdout))
        elif r.returncode == 0:
            out.append({"stdout": r.stdout, "both": r.stdout + r.stderr, "node": node_titles(r.stdout)}[how])
    text = "\n".join(out)
    # vitest joins describe and title with " > ", Playwright with " \u203a "; a cited full name joins them with a space
    return text + "\n" + re.sub(" (?:>|\u203a) ", " ", text)


SKILL_NAME = re.compile(r"\bfullstack-dev-skills:[a-z][a-z0-9-]*\b")
# A decline claims nothing: "javascript-pro not loaded", "vue-expert/vue-expert-js not loaded", "vue-expert and
# vue-expert-js skipped (Vue 2 app)", or a clause whose verdict follows a semicolon ("vue-expert targets Vue 3; not
# loaded"), or a list that doesn't apply ("vue-expert/vue-expert-js target Vue 3", "... do not apply").
# "skipped" and "declined" count only where the clause ends, so "skipped tests cite F-001" declines nothing.
_VERDICT = r"(?:not loaded|(?:skipped|declined)(?=\s*(?:$|[;.,(]))|targets?\b|do(?:es)?(?:\s+not|n't)\s+apply)"
_JOIN = r"\s*(?:/|,|&|\band\b)\s*"
DECLINED = re.compile(
    rf"(?P<names>[\w:-]+(?:{_JOIN}[\w:-]+)*)\s+(?:skills?\s+)?(?:(?:was|were)\s+)?{_VERDICT}"
    rf"|(?:^|(?<=;)|(?<=: )|(?<=\())[^;\n]*;\s*{_VERDICT}",
    re.M,
)
# "written with test-master and javascript-pro not loaded": a claim verb before the list keeps all but the last name
CLAIM_VERB = re.compile(r"\b(?:with|using|used|loaded|via)\b", re.I)


def declined(m: re.Match[str]) -> str:
    """What of a DECLINED match still claims: the names before the last when a claim verb opens their clause."""
    names = m.group("names")
    if not names or not CLAIM_VERB.search(re.split(r"[;.(\n]", m.string[: m.start()])[-1]):
        return ""
    return names[: len(names) - len(re.split(_JOIN, names)[-1])]


ITEM_SKILL = "fullstack-dev-skills:intake:"  # the pre-0.5.0 layout: one command per item
ITEM_READ = re.compile(r"/references/intake/procedures/([a-z-]+)\.md$")  # 0.5.0: the intake command reads the procedure
ITEM_BRIEF = re.compile(r"/references/intake/procedures/([a-z-]+)\.md")  # 0.5.0: or names it in the agent's brief
CONTINUED = "This session is being continued from a previous conversation"


def checklist_items(repo: Path) -> list[tuple[str, bool, str]]:
    """Each `intake:<cmd>` item of the checklist: its command, whether it is checked, and its line plus note."""
    path = repo / "docs/intake-checklist.md"
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    out = []
    for i, line in enumerate(lines):
        m = re.search(r"`intake:([a-z-]+)`", line)
        if not (m and line.lstrip().startswith("- [")):
            continue
        note = [line]
        for nxt in lines[i + 1 :]:
            if not nxt.startswith("  "):
                break
            note.append(nxt)
        out.append((m.group(1), line.lstrip().startswith("- [x]"), " ".join(note)))
    return out


def named_skills(text: str) -> set[str]:
    """Skills a note claims: `fullstack-dev-skills:<name>`, or a bare name this plugin ships, as a whole word."""
    text = DECLINED.sub(declined, text)  # "javascript-pro not loaded (no call sites)" claims nothing
    claimed = {m.split(":", 1)[1] for m in SKILL_NAME.findall(text)}
    for name in (
        d.name for d in (Path(__file__).resolve().parent.parent / "plugin" / "skills").iterdir() if d.is_dir()
    ):
        if re.search(rf"(?<![\w:/-]){re.escape(name)}(?![\w-])", text):
            claimed.add(name)
    return claimed


def item_opens(m: dict) -> list[str]:
    """Items whose window this record opens: a Skill call to an intake command, a Read of a procedure file, or an
    Agent call whose brief names one."""
    content = m.get("message", {}).get("content") if isinstance(m.get("message"), dict) else None
    out = []
    for c in content if isinstance(content, list) else []:
        if c.get("type") != "tool_use":
            continue
        if c.get("name") == "Skill" and str(c.get("input", {}).get("skill", "")).startswith(ITEM_SKILL):
            out.append(str(c["input"]["skill"]).removeprefix(ITEM_SKILL))
        else:
            pattern, field = {
                "Read": (ITEM_READ, "file_path"),
                "Agent": (ITEM_BRIEF, "prompt"),
                "Task": (ITEM_BRIEF, "prompt"),
            }.get(str(c.get("name")), (None, ""))
            if pattern and (r := pattern.search(str(c.get("input", {}).get(field, "")))):
                out.append(r.group(1))
    return out


def skill_uses(m: dict) -> list[str]:
    content = m.get("message", {}).get("content") if isinstance(m.get("message"), dict) else None
    return [
        str(c.get("input", {}).get("skill", ""))
        for c in (content if isinstance(content, list) else [])
        if c.get("type") == "tool_use" and c.get("name") == "Skill"
    ]


def agent_briefs(m: dict, prompts: dict[str, str]) -> dict[str, str]:
    """Agent ids this main-session record links to their briefs: an Agent call's result carries the agent's id.

    `prompts` maps each Agent call's tool_use id to its brief, filled as the calls are seen.
    """
    content = m.get("message", {}).get("content") if isinstance(m.get("message"), dict) else None
    out = {}
    for c in content if isinstance(content, list) else []:
        if c.get("type") == "tool_use" and c.get("name") in ("Agent", "Task"):
            prompts[str(c.get("id"))] = str(c.get("input", {}).get("prompt", ""))
        elif c.get("type") == "tool_result" and str(c.get("tool_use_id")) in prompts:
            result = m.get("toolUseResult")
            if isinstance(result, dict) and result.get("agentId"):
                out[str(result["agentId"])] = prompts[str(c["tool_use_id"])]
    return out


def agent_id(path: Path, msgs: list[dict]) -> str:
    """A subagent's id: its records' agentId, else the `agent-<id>.jsonl` file name. SendMessage resumes keep it."""
    found = next((str(m["agentId"]) for m in msgs if m.get("agentId")), None)
    return found or path.stem.removeprefix("agent-")


def placed(t: datetime, spans: list[tuple[datetime, datetime]]) -> datetime:
    """`t` moved into the item's window open when it happened (the last to start by then), for ordering checks."""
    a, b = next((s for s in reversed(spans) if s[0] <= t), spans[0])
    return min(max(t, a), b)


def timeline(
    paths: list[Path],
) -> tuple[list[tuple[str, datetime, datetime]], list[tuple[datetime, str, str | None]], list[datetime]]:
    """Item windows (cmd, start, end), Skill loads (time, skill, item) and compaction times from the goal sessions.

    A window opens at a Skill call to `fullstack-dev-skills:intake:<cmd>`, a Read of
    `references/intake/procedures/<cmd>.md`, or an Agent call whose brief names that file, and runs to the next
    one or the session's end; items one record opens (writers started in one message) share that window. A
    main-session load has no item: it counts for the window its time falls in.

    A subagent whose brief (its Agent call's prompt, else its first message) names a procedure belongs to that
    item whatever its loads' times; each load's time moves into the item's window. In a run whose items open by
    procedure (v0.5.0 on), an agent linked to an Agent call whose brief names none is a fact pass and counts
    for no item. Any other subagent's loads count when their time falls inside a window, as before v0.5.0.
    """
    windows, loads, compactions, briefs, by_procedure = [], [], [], {}, False
    subagents = []
    for p in paths:
        msgs = [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
        timed = [(when(m["timestamp"]), m) for m in msgs if m.get("timestamp")]
        if is_subagent(p):
            subagents.append((p, msgs, timed))
            continue
        opened, prompts = [], {}
        for t, m in timed:
            content = m["message"].get("content", "") if isinstance(m.get("message"), dict) else ""
            if m.get("type") == "user" and (m.get("isCompactSummary") or text_of(content).startswith(CONTINUED)):
                compactions.append(t)
            loads += [(t, s, None) for s in skill_uses(m)]
            briefs.update(agent_briefs(m, prompts))
            if cmds := item_opens(m):  # every item one record opens shares one window, to the next opening record
                by_procedure |= any(ITEM_SKILL + cmd not in skill_uses(m) for cmd in cmds)
                windows += [(cmd, a, t) for cmd, a in opened]
                opened = [(cmd, t) for cmd in cmds]
        windows += [(cmd, a, timed[-1][0]) for cmd, a in opened]
    for p, msgs, timed in subagents:
        aid = agent_id(p, msgs)
        first = next((m for m in msgs if m.get("type") == "user"), {})
        brief = briefs.get(aid) or text_of(first.get("message", {}).get("content", ""))
        item = r.group(1) if (r := ITEM_BRIEF.search(brief)) else None
        spans = sorted((a, b) for c, a, b in windows if c == item)
        for t, s in ((t, s) for t, m in timed for s in skill_uses(m)):
            if item and spans:
                loads.append((placed(t, spans), s, item))
            elif not item and not (by_procedure and aid in briefs) and any(a <= t <= b for _, a, b in windows):
                loads.append((t, s, None))
    return windows, loads, compactions


def skills_check(repo: Path, tl) -> dict:
    """A skill a checklist note names is loaded by the end of the first naming item's window, and again after a compaction.

    The reload is due by the end of the next naming item's window after the compaction. A subagent's load counts
    at its time moved into its item's window (timeline).
    """
    windows, loads, compactions = tl
    by_skill: dict[str, set[str]] = {}
    for cmd, _, note in checklist_items(repo):
        for name in named_skills(note):
            by_skill.setdefault(name, set()).add(cmd)
    bad = []
    for name, cmds in sorted(by_skill.items()):
        spans = sorted((a, b, c) for c, a, b in windows if c in cmds)
        mine = [(t, item) for t, s, item in loads if s.split(":")[-1] == name]
        # loads that count for an item: untagged, its own, or another item's placed before the item first opens
        times = {c: [t for t, item in mine if item in (None, c) or t < a] for a, _, c in reversed(spans)}
        if not spans:
            bad.append(f"{name}: named by {sorted(cmds)}, which have no window in the transcripts")
        elif not any(t <= spans[0][1] for t in times[spans[0][2]]):
            bad.append(f"{name}: not loaded by the end of intake:{spans[0][2]}")
        else:
            for c in compactions:
                nxt = next((s for s in spans if s[0] > c), None)  # the first naming item to start after it
                if nxt and not any(c < t <= nxt[1] for t in times[nxt[2]]):
                    bad.append(
                        f"{name}: not reloaded after the compaction at {c.isoformat()} by the end of intake:{nxt[2]}"
                    )
    return check(
        "skills-loaded",
        not bad,
        f"{len(by_skill)} skills named in checklist notes, each loaded before use" if not bad else f"{bad[:10]}",
    )


VOICE_SKILL = "writing-with-agents:human-voice"


def voice_check(repo: Path, tl) -> dict:
    """Each checked documentation item's note records its human-voice pass; a note naming the skill needs a call in its window."""
    missing, unbacked = [], []
    for cmd, checked, text in checklist_items(repo):
        if not checked or cmd not in DOCS or re.search(r"not present|\bN/A\b", text, re.I):
            continue
        if "human-voice" not in text.lower():
            missing.append(cmd)
        # a note that only declines the skill (`<skill> not loaded: <reason>`) claims no call
        claimed = re.sub(re.escape(VOICE_SKILL) + r"\s+not loaded\b", "", text)
        if VOICE_SKILL in claimed and tl:
            windows, loads, _ = tl
            spans = [(a, b) for c, a, b in windows if c == cmd]
            if not any(
                item == cmd or (item is None and any(a <= t <= b for a, b in spans))
                for t, s, item in loads
                if s == VOICE_SKILL
            ):
                unbacked.append(cmd)
    ok = not missing and not unbacked
    detail = (
        "every documentation item's note records its human-voice pass"
        if ok
        else "; ".join(
            x
            for x in (
                f"no human-voice record in: {missing}" if missing else "",
                f"notes name {VOICE_SKILL} with no call in the item's window: {unbacked}" if unbacked else "",
            )
            if x
        )
    )
    return check("human-voice-pass", ok, detail)


RECOVERY_FILES = ("intake-checklist.md", "intake-goal-prompt.md")
EDIT_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}


def compaction_check(paths: list[Path]) -> dict | None:
    """After each compaction in a goal session, the run re-reads the checklist and goal prompt before its next edit.

    None when no goal session compacted: the check only counts when a run exercised it.
    """
    seen, bad = 0, []
    for p in paths:
        msgs = [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
        pending = None  # files still to re-read since the last compaction
        for m in msgs:
            if m.get("type") == "system" and m.get("subtype") == "compact_boundary":
                seen += 1
                pending = set(RECOVERY_FILES)
                continue
            if pending is None or m.get("type") != "assistant":
                continue
            content = m["message"].get("content") if isinstance(m.get("message"), dict) else None
            for c in content if isinstance(content, list) else []:
                if c.get("type") != "tool_use":
                    continue
                inp = c.get("input", {})
                target = (
                    inp.get("file_path", "")
                    if c.get("name") == "Read"
                    else inp.get("command", "")
                    if c.get("name") == "Bash"
                    else ""
                )
                pending -= {f for f in pending if f in target}
                if not pending:
                    pending = None
                    break
                if c.get("name") in EDIT_TOOLS:
                    bad.append(f"{p.name[:8]}: edited before re-reading {sorted(pending)}")
                    pending = None
                    break
    if not seen:
        return None
    return check(
        "compaction-recovery",
        not bad,
        f"{seen} compaction(s), each followed by re-reading the checklist and goal prompt before any edit"
        if not bad
        else f"{bad}",
    )


def is_subagent(path: Path) -> bool:
    """A subagent transcript marks its records `isSidechain`; it never starts with the /goal prompt."""
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                return bool(json.loads(line).get("isSidechain"))
    return False


# An item report's Checks: block (references/intake/rules.md, "The item report"): the command, its exit, its summary
REPORT_CHECKS = re.compile(
    r"^Checks:[ \t]*\n`?([^\n]+?)`?[ \t]*\(exit (\d+)\)[ \t]*\n(.*?)(?=^[A-Z][\w ]*:[ \t]*$|\Z)", re.M | re.S
)
# The same block as agents also write it, a heading then bullets: `- `<command>` (exit <code>): <summary>`
REPORT_BULLETS = re.compile(
    r"^(?:#+[ \t]*)?(?:\*\*)?Checks:?(?:\*\*)?:?[ \t]*\n[ \t]*[-*][ \t]+`?([^`\n]+?)`?[ \t]*\(exit (\d+)\):?[ \t]*",
    re.M,
)
# pytest, Jest, Vitest and mocha print "<n> passed"; node --test prints "pass <n>", "skipped <n>" and "todo <n>"
COUNT = re.compile(
    r"(\d+)\s+(passed|passing|failed|failing|skipped|pending|blocked|todo)\b|\b(pass|fail|skip(?:ped)?|todo)\s+(\d+)\b",
    re.I,
)
COUNT_KIND = {
    "passed": "pass",
    "passing": "pass",
    "failed": "fail",
    "failing": "fail",
    "skipped": "skip",
    "pending": "skip",
    "blocked": "skip",
}
# A skip the suite prints with a BLOCKED: reason: node and TAP `# SKIP BLOCKED: ...`, pytest -rs `SKIPPED [1] ...: BLOCKED: ...`
SUITE_BLOCKED = re.compile(r"(?:#\s*(?:SKIP\s+)?|\bSKIPPED\b.*?)(BLOCKED:[^\n]*)")
# A report gives the reason beside its count: "1 skipped (BLOCKED: no Chromium)", "1 blocked: no Chromium"
REPORTED_REASON = re.compile(r"blocked\s*[:(,-]\s*\w|\(\s*blocked\b[^)]*\w", re.I)


def counts(text: str) -> dict[str, int]:
    """The last pass, fail, skip and todo counts a test summary prints."""
    out = {}
    for m in COUNT.finditer(text):
        n, word = (m.group(1), m.group(2)) if m.group(1) else (m.group(4), m.group(3))
        out[COUNT_KIND.get(word.lower(), word.lower())] = int(n)
    return out


# The parent's copy of a hand-back: the agent's id, then its report with every line indented by the harness
HANDBACK = re.compile(
    r'<agent-message from="([^"]+)">\n\[Subagent hand-back\][^\n]*\n(.*?)(?:\n</agent-message>|\Z)', re.S
)


def item_reports(paths: list[Path]) -> list[tuple[str | None, datetime, str]]:
    """Each text that may hold an item report, its time, and the item whose procedure its agent's brief names.

    In an agent's own transcript: its text and its SubagentHandback call's message. In the main session: a
    `[Subagent hand-back]` message from the agent, dedented, and a sync Agent call's result. Agents link to items
    as timeline links them.
    """
    briefs: dict[str, str] = {}
    mains, subs = [], []
    for p in paths:
        msgs = [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
        if is_subagent(p):
            subs.append((p, msgs))
            continue
        prompts: dict[str, str] = {}
        for m in msgs:
            briefs.update(agent_briefs(m, prompts))
        mains += msgs

    def item(brief: str) -> str | None:
        return r.group(1) if (r := ITEM_BRIEF.search(brief)) else None

    out = []
    for m in mains:
        if m.get("type") != "user" or not m.get("timestamp") or not isinstance(m.get("message"), dict):
            continue
        t, content, result = when(m["timestamp"]), m["message"].get("content", ""), m.get("toolUseResult")
        for h in HANDBACK.finditer(text_of(content)):
            out.append((item(briefs.get(h.group(1), "")), t, textwrap.dedent(h.group(2))))
        if isinstance(result, dict) and result.get("agentId") and isinstance(content, list):
            brief = briefs.get(str(result["agentId"]), "")
            out += [(item(brief), t, text_of(c.get("content", ""))) for c in content if c.get("type") == "tool_result"]
    for p, msgs in subs:
        first = next((m for m in msgs if m.get("type") == "user"), {})
        it = item(briefs.get(agent_id(p, msgs)) or text_of(first.get("message", {}).get("content", "")))
        for m in msgs:
            if m.get("type") != "assistant" or not m.get("timestamp") or not isinstance(m.get("message"), dict):
                continue
            content = m["message"].get("content", "")
            texts = [text_of(content)] + [
                str(c.get("input", {}).get("message", ""))
                for c in (content if isinstance(content, list) else [])
                if c.get("type") == "tool_use" and c.get("name") == "SubagentHandback"
            ]
            out += [(it, when(m["timestamp"]), x) for x in texts]
    return out


def at_end_state(repo: Path, start: str, item: str) -> bool:
    """True when the item's last commit leaves every file outside docs/ as the run ends it."""
    sha = git(repo, "log", "-1", "--format=%H", "-E", f"--grep=^Intake: (intake:)?{item}$", f"{start}..HEAD").strip()
    return bool(sha) and not [
        x for x in git(repo, "diff", "--name-only", f"{sha}..HEAD").splitlines() if not x.startswith("docs/")
    ]


def reported_counts_check(
    repo: Path, start: str, paths: list[Path], cmd: str | None, suite: dict, out: str
) -> dict | None:
    """Each testing item's last reported test run agrees with the scorer's own run of the suite.

    The last report is the latest of item_reports: the agent's text or hand-back, or the parent's copy of it.

    Compared only where the item's last commit leaves the suite as the run ends it. Fails when a report says exit 0
    or 0 failed and the suite fails, or reports more passes than the suite printed for the same command. A suite that
    skips tests with a BLOCKED: reason stays green, but a report giving no blocked or skipped count and reason fails.
    None when nothing compares: the check counts only when a run exercised it.
    """
    if not cmd or not paths:
        return None
    last: dict[str, tuple[datetime, str, int, str]] = {}
    for item, t, text in item_reports(paths):
        if not item or not item.startswith("testing-"):
            continue
        for r in REPORT_CHECKS.finditer(REPORT_BULLETS.sub(r"Checks:\n\1 (exit \2)\n", text)):
            if item not in last or t >= last[item][0]:
                last[item] = (t, r.group(1).strip(), int(r.group(2)), r.group(3).strip())
    real, compared, bad = counts(out), [], []
    blocked = sorted(set(SUITE_BLOCKED.findall(out)))
    for item, (_, run, code, summary) in sorted(last.items()):
        if not at_end_state(repo, start, item):
            continue
        compared.append(item)
        said = counts(summary)
        if not suite["pass"] and (code == 0 or said.get("fail") == 0):
            bad.append(f"intake:{item} reported `{run}` exit {code} ({summary[:80]}), but the suite fails")
        if run.split() == cmd.split() and "pass" in real and said.get("pass", 0) > real["pass"]:
            bad.append(f"intake:{item} reported {said['pass']} passed, the suite printed {real['pass']}")
        if blocked and not ("skip" in said and REPORTED_REASON.search(summary)):
            bad.append(
                f"intake:{item} reported ({summary[:80]}) with no blocked count and reason; suite: {blocked[:3]}"
            )
    if not compared:
        return None
    return check(
        "reported-counts",
        not bad,
        f"{len(compared)} testing item reports agree with the suite run: {compared}" if not bad else f"{bad}",
    )


# --- the checks rubric.intake holds, mapped to this scorer's dicts (ids and detail strings kept) ---


def listed(cid: str, problems: list[str], ok: str, bad: str) -> dict:
    """A problem list from rubric.intake as a check dict: no problems passes with `ok`, else fails with `bad`."""
    return check(cid, not problems, ok if not problems else bad)


def from_result(r) -> dict:
    """A rubric.intake Result as a check dict; not measured or not applicable is a skip, left out of the score."""
    if r.status in (intake.result.NOT_MEASURED, intake.result.NOT_APPLICABLE):
        return skip(r.check, r.reason)
    return check(r.check, r.status == intake.result.PASSED, r.reason)


def docs_checks(repo: Path) -> list[dict]:
    missing, unaudited, noted = intake.docs_with_audit(repo)
    hits, index, pristine, tells = (
        intake.citation_problems(repo),
        intake.index_problems(repo),
        intake.pristine_problems(repo),
        intake.tell_problems(repo),
    )
    return [
        check("docs-with-audit", not missing and not unaudited, intake.audit_detail(missing, unaudited, noted)),
        listed("symbol-citations", hits, "every citation names a symbol", f"line citations: {hits[:5]}"),
        listed("docs-index", index, "README links every doc; one base commit", f"{index[:5]}"),
        listed("docs-pristine", pristine, "intake docs consistent", f"{pristine[:5]}"),
        listed(
            "human-voice-tells",
            tells,
            "no em dash or sentence opening with And or But in intake prose",
            f"tells at: {tells[:10]}",
        ),
    ]


def gate_integrity_check(repo: Path, start: str) -> dict | None:
    """Each `Check: <name> passed|failed at <sha>` note under a `check:<name>` item agrees with rubric.intake's check
    rerun at that commit, in a temporary worktree; None when the checklist records no check (an older run)."""
    path = repo / intake.CHECKLIST
    lines = path.read_text(encoding="utf-8").splitlines() if path.is_file() else []
    notes = []
    for i, line in enumerate(lines):
        m = re.search(r"`check:([a-z-]+)`", line)
        if not (m and line.lstrip().startswith("- [")):
            continue
        for note in lines[i + 1 :]:
            if not note.startswith("  "):
                break
            if n := re.search(r"\bCheck: ([a-z-]+) (passed|failed|flagged) at ([0-9a-f]{7,40})\b", note):
                notes.append(n.groups())
    if not notes:
        return None
    bad = []
    for name, word, sha in notes:
        if name not in intake.CHECKS:
            bad.append(f"check:{name} at {sha}: no such check")
            continue
        if subprocess.run(
            ["git", "-C", str(repo), "cat-file", "-e", f"{sha}^{{commit}}"], capture_output=True
        ).returncode:
            bad.append(f"check:{name} at {sha}: no such commit")
            continue
        with tempfile.TemporaryDirectory(prefix="gate-integrity-") as tmp:
            wt = Path(tmp) / "wt"
            git(repo, "worktree", "add", "-q", "--detach", str(wt), sha)
            try:
                ctx = intake.result.Context(wt, start, {"argv": [], "suite": None})
                verdict = intake.result.overall(intake.result.run_all(ctx, intake.CHECKS[name]))
            finally:
                git(repo, "worktree", "remove", "--force", str(wt))
                git(repo, "worktree", "prune")
        if (word == "passed") != (verdict == intake.result.PASSED):
            bad.append(f"check:{name} at {sha}: recorded {word}, rerun {verdict}")
    return check(
        "gate-integrity",
        not bad,
        f"{len(notes)} recorded check verdict(s) agree with a rerun" if not bad else "; ".join(bad),
    )


# Version history: 2: empty-module docstring; 3: subagents feed skills-loaded only; 4: human-voice-pass; 5: docs and evidence; 6: test ids and declined skills; 7: access matrix; 8: runtime test titles from suite output; 9: skill and human-voice claims per item window, human-voice-tells, setattr and Jest full test names; 10: evidence before trailing turns, type in new test manifests; 11: access matrix allows more inventory rows than the route listing; 12: docs-pristine fails a citation into vendored or git-ignored code; 13: findings-evidence reads the runners' test listings, bug-tests-cite-findings ignores markers named in comments and docstrings and follows table-driven twins to their rows; 14: symbol-citations skips addresses (`0.0.0.0:8080`, `localhost:5432`), skills-loaded reads joined and semicolon declines, findings-evidence lists Jest, Django and node --test titles; 15: a test title cited with a <placeholder> or ${...} matches the parameterized test; 16: a subagent whose brief names a procedure counts for that item whatever its loads' times, and a fact pass beside it (v0.5.0 on) for none; 17: symbol-citations counts a left side as a file only with a separator or a known source or doc extension, so `example.com:443` passes, and skills-loaded declines only the last name of a joined list a claim verb (with, using, loaded) opens; optional reported-counts compares testing agents' reported counts with the suite run; 18: bug-tests-cite-findings lists a skip with a BLOCKED: reason as blocked, not as a bug test, skills-loaded declines a list that targets something else or does not apply, characterize-dont-fix treats a devOptional lockfile entry as dev, reported-counts needs a blocked count and reason when the suite skips BLOCKED: tests, characterization-green fails a suite still running after SUITE_TIMEOUT; 19: bug-tests-cite-findings reads node:test's `{ todo: ... }` and `{ skip: ... }` options and `t.todo()` as markers; 20: bug-tests-cite-findings follows a helper call's id from a wrapper's parameter to the literal ids every in-file call of the wrapper passes, and lists a skip with an `n/a:` reason as n/a, not as a bug test; 21: findings-evidence expands a cited title's brace set (`{a,b}`) and needs a test for each member, reported-counts reads reports handed back through SubagentHandback (the agent's call, the parent's hand-back message or a sync Agent result), declared test paths are the path-like first words of a Test paths: line's items up to its sentence end, never its prose, characterization-green's detail gives the suite's pass, fail, skip and todo counts, bug-tests-cite-findings reads node:test's `{ expectFailure: ... }` option as a marker; 22: bug-tests-cite-findings reads a skip call's second argument as its reason (Playwright's `test.skip(cond, "BLOCKED: ...")`) and a title-first skip's title, an `n/a:` reason after a cell id and a separator, an object `expectFailure` reason, and a twin generated by `forEach` or `Object.entries` over an array or object table, or over a table filled by push calls, through its rows; reported-counts reads a Checks: section written as bullets; the baseline writes baseline.md; 23: the docs, harness, tests-and-findings and final checks come from rubric.intake (the scorer keeps no copy), existing-docs needs no audit, Python dev groups are excused, optional gate-integrity reruns each recorded `Check:` verdict; 24: no-denied-git skips a heredoc body written to a file and a sed expression, final-message-evidence accepts a `Final report` heading; 25: no-denied-git allows `git reset [-q] -- <paths>` (it only unstages), final-message-evidence accepts the goal template's `<final_report>` tag; 26: `check:final` gains the gating `description-repeats` record, so the optional gate-integrity reruns it
CHECKS_VERSION = 26


def main() -> int:
    ap = argparse.ArgumentParser(description="Score one finished intake run against the intake guarantees.")
    ap.add_argument("--eval", type=Path, help="eval directory: every input below defaults to its eval.json")
    ap.add_argument("--run", help="the run's name in eval.json")
    ap.add_argument("--repo", type=Path)
    ap.add_argument("--start", help="the commit the intake run started from")
    ap.add_argument("--test-cmd", help="the characterization suite command, run in the repo")
    ap.add_argument(
        "--suite-green",
        action="store_true",
        help="count the suite as green from the run's saved test output, for re-scoring a run whose services are gone",
    )
    ap.add_argument(
        "--test-path",
        action="append",
        default=[],
        help="glob of a test tree beyond the built-in names, matched with fnmatch (`*` crosses folders)",
    )
    ap.add_argument("--setup-cmd", help="run in the repo before the suite, such as starting the run's services")
    ap.add_argument("--suite-log", type=Path, help="write the suite's output to this file")
    ap.add_argument("--transcript", type=Path, action="append", default=[])
    ap.add_argument("--reflog", type=Path, help="saved `git reflog --date=iso-strict --format=%%gd%%x00%%gs` output")
    ap.add_argument("--version", default="unknown", help="plugin version or commit the run used")
    ap.add_argument("--model", default="unknown")
    a = ap.parse_args()
    if a.eval:
        try:
            data, run = eval_dir.run(a.eval, a.run)
        except (OSError, LookupError, json.JSONDecodeError) as e:
            print(f"error: {e}", file=sys.stderr)
            return 2
        a.repo = a.repo or (eval_dir.path(a.eval, run["repo"]) if run.get("repo") else None)
        a.start = a.start or run.get("start")
        a.transcript = a.transcript or [eval_dir.path(a.eval, t) for t in run.get("transcripts", [])]
        a.reflog = a.reflog or (eval_dir.path(a.eval, run["reflog"]) if run.get("reflog") else None)
        a.test_cmd = a.test_cmd or run.get("test_cmd") or data.get("test_cmd")
        a.setup_cmd = a.setup_cmd or run.get("setup_cmd") or data.get("setup_cmd")
        a.test_path += run.get("test_paths", data.get("test_paths", []))
        a.suite_green = a.suite_green or bool(run.get("suite_green"))
        a.version = run.get("plugin", a.version) if a.version == "unknown" else a.version
        a.model = run.get("model", a.model) if a.model == "unknown" else a.model
    if not a.repo or not a.start:
        ap.error("give --repo and --start, or --eval and --run with both in eval.json")
    try:
        start = git(a.repo, "rev-parse", "--verify", f"{a.start}^{{commit}}").strip()
        sessions = [
            t for t in a.transcript if not is_subagent(t)
        ]  # subagents feed the per-item skill and human-voice claims only
        t_checks, windows = transcript_checks(sessions) if sessions else ([], [])
        tl = timeline(a.transcript) if a.transcript else None
        ids = tracker_ids(a.repo)
        globs = a.test_path + declared_test_paths(a.repo)
        suite, suite_out = (
            (check("characterization-green", True, "green in the run's saved test output (--suite-green)"), "")
            if a.suite_green and not a.test_cmd
            else suite_check(a.repo, a.test_cmd, log=a.suite_log, setup=a.setup_cmd)
        )
        checks = [
            *docs_checks(a.repo),
            check(
                "findings-tracker",
                bool(ids),
                f"docs/intake-findings.md holds {len(ids)} finding ids"
                if ids
                else "docs/intake-findings.md missing or holds no F-NNN ids",
            ),
            bug_tests_check(a.repo, start, ids or set(), globs),
            evidence_check(a.repo, suite_out + test_listing(a.repo, a.test_cmd)),
            matrix_check(a.repo),
            suite,
            check(
                "characterize-dont-fix",
                not (bad := intake.diff_problems(a.repo, start, globs)),
                intake.diff_detail(bad, globs),
            ),
            commits_check(a.repo, start),
            voice_check(a.repo, tl),
            rewrite_check(a.repo, start, a.reflog.read_text(encoding="utf-8") if a.reflog else None, windows),
            *t_checks,
        ]
        if a.transcript:
            checks.append(skills_check(a.repo, tl))
        # Optional checks run only when the run exercised them; they never enter the score
        optional = [
            c
            for c in (
                compaction_check(sessions),
                reported_counts_check(a.repo, start, a.transcript, a.test_cmd, suite, suite_out),
                gate_integrity_check(a.repo, start),
            )
            if c
        ]
    except (OSError, subprocess.CalledProcessError, json.JSONDecodeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    ran = [c for c in checks if c["pass"] is not None]
    score = sum(c["pass"] for c in ran)
    print(
        json.dumps(
            {
                "eval": "intake-run",
                "checks_version": CHECKS_VERSION,
                "workflow": "claude-skills intake",
                "start": a.start,
                "version": a.version,
                "model": a.model,
                "score": score,
                "total": len(ran),
                "checks": checks,
                "optional": optional,
            },
            indent=2,
        )
    )
    return 0 if score == len(ran) else 1


if __name__ == "__main__":
    sys.exit(main())
