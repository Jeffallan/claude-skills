"""Intake observations and verdicts (references/intake/observations.md): the five `rubric intake-*` commands that
check and file them, and the `rubric intake-check` records that read them.

A writer records observations, an adjudicator judges each one, and these commands file the verdicts: defects into
the tracker, debt into `debt.md`, and each doc's Gotchas between its markers. Every write is a pure function of the
files under `docs/intake-observations/`, so a second run with the same inputs changes nothing.
Standard library only: the archive ships without dependencies.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
from typing import Any

from rubric import docs, result
from rubric.errors import BadInput

DIR = "docs/intake-observations"
TRACKER = "docs/intake-findings.md"
OWN = ("ids.json", "routes.json", "readjudicate.json")
TESTING = ("testing-features", "testing-authorization", "testing-owasp", "testing-user-flows")
EVIDENCE_KINDS = ("code", "probe", "test", "config", "flow")
INTENT_KINDS = ("test", "flow", "config", "comment", "doc", "ui")
FIELDS = {"id", "doc", "where", "does", "reach", "evidence", "intent", "hint", "surprise"}
VERDICTS = ("defect", "intended", "debt", "unknown")
NEEDS = {
    "defect": ("title", "severity", "area", "row", "impact", "recommendation", "confidence", "test_needed"),
    "intended": ("reason",),
    "debt": ("reason",),
    "unknown": ("question", "best_guess"),
}
SEVERITIES = ("Critical", "High", "Medium", "Low")
OUTCOMES = ("confirms", "contradicts", "blocked")
BEGIN, END = "<!-- gotchas:begin -->", "<!-- gotchas:end -->"
FINDING_NUM = re.compile(r"(?<![A-Za-z0-9])F-?(\d{3})(?!\d)")

Observation = dict[str, Any]


def slug_of(doc: str) -> str:
    """`docs/security/security.md` is `security__security`; a testing item's slug is its name."""
    return doc.removeprefix("docs/").removesuffix(".md").replace("/", "__")


def doc_of(slug: str) -> str:
    return slug if slug in TESTING else f"docs/{slug.replace('__', '/')}.md"


def present(cwd: Path) -> bool:
    return (cwd / DIR).is_dir()


def _rel(slug: str, suffix: str = ".json") -> str:
    return f"{DIR}/{slug}{suffix}"


def slugs(cwd: Path) -> list[str]:
    """The observation files' slugs: every `<slug>.json` in the folder but verdicts and the commands' own files."""
    return sorted(
        p.name.removesuffix(".json")
        for p in (cwd / DIR).glob("*.json")
        if p.name not in OWN and not p.name.endswith(".verdicts.json")
    )


def _load(path: Path) -> tuple[Any, str | None]:
    try:
        return json.loads(path.read_text(encoding="utf-8")), None
    except OSError:
        return None, "missing"
    except ValueError as exc:
        return None, f"not JSON ({exc})"


def _write(path: Path, content: str) -> None:
    """Write only a change, so a rerun leaves every file as it was."""
    if not path.is_file() or path.read_text(encoding="utf-8") != content:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")


def _dump(data: Any) -> str:
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


# --- observations ---


def _cited(items: Any, kinds: tuple[str, ...], name: str, oid: str) -> list[str]:
    if not isinstance(items, list):
        return [f"{oid}: {name} must be a list"]
    out = []
    for n, item in enumerate(items):
        if not isinstance(item, dict):
            out.append(f"{oid}: {name}[{n}] must be an object")
            continue
        if item.get("kind") not in kinds:
            out.append(f"{oid}: {name}[{n}] kind {item.get('kind')} is not one of {', '.join(kinds)}")
        out += [f"{oid}: {name}[{n}] needs {k}" for k in ("ref", "outcome") if not _text(item.get(k))]
    return out


def observation_problems(slug: str, item: Any) -> list[str]:
    """What keeps one observation from matching the schema."""
    if not isinstance(item, dict):
        return [f"{slug}: an observation must be an object"]
    oid = item.get("id") if _text(item.get("id")) else f"{slug}[?]"
    out = [
        f"{oid}: missing {k}" for k in ("id", "doc", "where", "does", "reach", "evidence", "intent") if k not in item
    ]
    out += [f"{oid}: unknown field {k}" for k in sorted(set(item) - FIELDS)]
    if "id" in item and not re.fullmatch(rf"{re.escape(slug)}-\d+", str(item["id"])):
        out.append(f"{oid}: id must be {slug}-<n>")
    if "doc" in item and (not _text(item["doc"]) or slug_of(item["doc"]) != slug):
        out.append(f"{oid}: doc {item['doc']} does not match the file {slug}.json")
    if "where" in item and not re.fullmatch(r"\S+::\S.*", str(item["where"])):
        out.append(f"{oid}: where must be path::symbol")
    if "does" in item and not _text(item["does"]):
        out.append(f"{oid}: does is empty")
    if "reach" in item and item["reach"] is not None and not _text(item["reach"]):
        out.append(f"{oid}: reach must be text or null")
    if "evidence" in item:
        if isinstance(item["evidence"], list) and not item["evidence"]:
            out.append(f"{oid}: evidence needs at least one item")
        out += _cited(item["evidence"], EVIDENCE_KINDS, "evidence", oid)
    if "intent" in item:
        out += _cited(item["intent"], INTENT_KINDS, "intent", oid)
    if "hint" in item and not isinstance(item["hint"], str):
        out.append(f"{oid}: hint must be text")
    if "surprise" in item and not isinstance(item["surprise"], bool):
        out.append(f"{oid}: surprise must be true or false")
    return out


def load_observations(cwd: Path) -> tuple[dict[str, list[Observation]], list[str]]:
    """({slug: its observations}, the schema problems across the run, ids repeated included)."""
    found: dict[str, list[Observation]] = {}
    problems: list[str] = []
    seen: set[str] = set()
    for slug in slugs(cwd):
        data, err = _load(cwd / _rel(slug))
        if err or not isinstance(data, list):
            problems.append(f"{_rel(slug)}: {err or 'must be a JSON array'}")
            continue
        found[slug] = [o for o in data if isinstance(o, dict)]
        for item in data:
            problems += observation_problems(slug, item)
            oid = item.get("id") if isinstance(item, dict) else None
            if isinstance(oid, str):
                problems += [f"{oid}: id repeated"] if oid in seen else []
                seen.add(oid)
    return found, problems


def citation_problems(texts: dict[str, str], found: dict[str, list[Observation]]) -> list[str]:
    """Each `path::symbol` a doc cites that no observation of that doc names in its `where` or an evidence `ref`."""
    out = []
    for rel, text in sorted(texts.items()):
        named = [
            str(x)
            for o in found.get(slug_of(rel), [])
            for x in [o.get("where", ""), *(e.get("ref", "") for e in o.get("evidence") or [] if isinstance(e, dict))]
        ]
        for path, symbol in dict.fromkeys(docs.citations(text)):
            cite = f"{path}::{symbol}"
            if not any(re.search(rf"{re.escape(cite)}(?![\w])", n) for n in named):
                out.append(f"{rel}: `{cite}` is in no observation")
    return out


def _intake_docs(cwd: Path) -> dict[str, str]:
    from rubric import intake  # intake registers the records below, so it imports this module first

    return intake.intake_docs(cwd)


def _require(cwd: Path, slug: str | None) -> None:
    if not present(cwd):
        raise BadInput(f"no {DIR}/ folder")
    if slug is not None and not (cwd / _rel(slug)).is_file():
        raise BadInput(f"no {_rel(slug)}")


def check_observations(cwd: Path, slug: str | None = None) -> tuple[list[str], list[str]]:
    """`rubric intake-observations`: (schema problems, uncited symbols, which never fail)."""
    _require(cwd, slug)
    found, problems = load_observations(cwd)
    texts = _intake_docs(cwd)
    if slug is not None:
        problems = [p for p in problems if p.startswith((f"{slug}-", f"{slug}[", f"{slug}:", _rel(slug)))]
        texts = {rel: t for rel, t in texts.items() if slug_of(rel) == slug}
    return problems, citation_problems(texts, found)


# --- verdicts ---


def test_needed_problems(oid: str, need: Any) -> list[str]:
    if not isinstance(need, dict):
        return [f"{oid}: test_needed must be an object"]
    layer = need.get("layer")
    if layer == "evidence":
        return [f"{oid}: test_needed needs {k}" for k in ("command", "expect") if not _text(need.get(k))]
    if layer not in ("unit", "integration", "e2e"):
        return [f"{oid}: test_needed layer {layer} is not unit, integration, e2e or evidence"]
    out = [] if _text(need.get("assert")) else [f"{oid}: test_needed needs assert"]
    if need.get("item") not in TESTING:
        out.append(f"{oid}: test_needed item {need.get('item')} is not one of {', '.join(TESTING)}")
    return out


def verdict_problems(oid: str, v: dict) -> list[str]:
    """What keeps one verdict (not a `same_as`) from carrying its verdict's required fields."""
    kind = v.get("verdict")
    if kind not in VERDICTS:
        return [f"{oid}: verdict {kind} is not one of {', '.join(VERDICTS)}"]
    out = [f"{oid}: {kind} needs {k}" for k in NEEDS[kind] if k not in v]
    for k in NEEDS[kind]:
        if k in v and k != "test_needed" and not _text(v[k]):
            out.append(f"{oid}: {k} is empty")
    if kind == "defect":
        if "severity" in v and v["severity"] not in SEVERITIES:
            out.append(f"{oid}: severity {v['severity']} is not one of {', '.join(SEVERITIES)}")
        if "confidence" in v and v["confidence"] not in ("confirmed", "suspected"):
            out.append(f"{oid}: confidence {v['confidence']} is not confirmed or suspected")
        if "test_needed" in v:
            out += test_needed_problems(oid, v["test_needed"])
    if kind == "unknown" and _text(v.get("best_guess")) and not re.match(r"(defect|intended|debt)\b", v["best_guess"]):
        out.append(f"{oid}: best_guess must start with defect, intended or debt")
    return out


def load_verdicts(cwd: Path, slug: str) -> tuple[list[dict], list[str]]:
    data, err = _load(cwd / _rel(slug, ".verdicts.json"))
    if err or not isinstance(data, list):
        return [], [f"{_rel(slug, '.verdicts.json')}: {err or 'must be a JSON array'}"]
    return [v for v in data if isinstance(v, dict)], [
        f"{_rel(slug, '.verdicts.json')}: a verdict must be an object" for v in data if not isinstance(v, dict)
    ]


def slug_verdict_problems(cwd: Path, slug: str, found: dict[str, list[Observation]]) -> list[str]:
    """One verdict per observation id of `slug`, no extra ids, each complete, each `same_as` on the same where."""
    verdicts, problems = load_verdicts(cwd, slug)
    if problems:
        return problems
    where = {o.get("id"): o.get("where") for obs in found.values() for o in obs}
    mine = [o.get("id") for o in found.get(slug, [])]
    # every slug's verdicts, so a same_as onto another same_as is caught whichever adjudicator wrote it
    judged = {x.get("id"): x for s in slugs(cwd) for x in load_verdicts(cwd, s)[0] if isinstance(x, dict)}
    seen: set[str] = set()
    for v in verdicts:
        oid = v.get("id")
        if oid not in mine:
            problems.append(f"{oid}: no such observation in {_rel(slug)}")
            continue
        if oid in seen:
            problems.append(f"{oid}: verdict repeated")
        seen.add(oid)
        if "same_as" in v:
            target = v["same_as"]
            if target == oid or target not in where:
                problems.append(f"{oid}: same_as {target} is not another observation")
            elif where[target] != where[oid]:
                problems.append(f"{oid}: same_as {target} has another where")
            elif "same_as" in judged.get(target, {}) and "verdict" not in judged[target]:
                problems.append(f"{oid}: same_as {target} is itself a same_as; point at the verdict it names")
        else:
            problems += verdict_problems(oid, v)
    return problems + [f"{oid}: no verdict" for oid in mine if oid not in seen]


def check_verdicts(cwd: Path, slug: str | None = None) -> list[str]:
    """`rubric intake-verdicts`: every observation file's verdicts, or one slug's."""
    _require(cwd, slug)
    found, _ = load_observations(cwd)
    return [p for s in ([slug] if slug else slugs(cwd)) for p in slug_verdict_problems(cwd, s, found)]


def resolved(cwd: Path) -> tuple[list[tuple[Observation, dict]], list[str]]:
    """Every observation with the verdict it takes (a `same_as` followed to its end), in slug and file order;
    problems when an observation or verdict file is invalid."""
    found, problems = load_observations(cwd)
    problems = problems + [p for s in slugs(cwd) for p in slug_verdict_problems(cwd, s, found)]
    if problems:
        return [], problems
    by_id = {v["id"]: v for s in slugs(cwd) for v in load_verdicts(cwd, s)[0]}
    out = []
    for slug in slugs(cwd):
        for o in found[slug]:
            own = v = by_id[o["id"]]
            hops = 0
            while "same_as" in v and hops <= len(by_id):
                v, hops = by_id.get(v["same_as"], {"same_as": None}), hops + 1
            if "same_as" in v:
                problems.append(f"{o['id']}: same_as leads to no verdict")
            elif own.get("verdict") not in (None, v.get("verdict")):
                # a verdict of its own kind outranks a same_as judged otherwise, so a stated defect is never lost
                v = own
                problems += verdict_problems(o["id"], own)
            out.append((o, v))
    return out, problems


# --- the tracker ---


def _section(lines: list[str], heading: str) -> tuple[int, int]:
    """(the heading's line, the next `## ` heading's line or the end); BadInput when the tracker lacks it."""
    try:
        start = lines.index(f"## {heading}")
    except ValueError:
        raise BadInput(f"{TRACKER} has no ## {heading} section") from None
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    return start, end


def _row_cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def _put_row(
    lines: list[str], heading: str, key: str, row: str, column: int = 0, keep: bool = False, status: int | None = None
) -> None:
    """Replace the table row of `heading` whose `column` cell is `key`, keeping its `status` cell (or the whole row
    with `keep`), else add the row after the table's last."""
    start, end = _section(lines, heading)
    rows = [i for i in range(start + 1, end) if lines[i].startswith("|")]
    for i in rows[2:]:
        cells = _row_cells(lines[i])
        if len(cells) > column and cells[column] == key:
            if not keep:
                new = _row_cells(row)
                if status is not None and len(cells) > status:
                    new[status] = cells[status]
                lines[i] = "| " + " | ".join(new) + " |"
            return
    if len(rows) < 2:
        raise BadInput(f"{TRACKER}: ## {heading} has no table")
    lines.insert(rows[-1] + 1, row)


def _block_at(lines: list[str], fid: str) -> tuple[int, int] | None:
    start, end = _section(lines, "Findings")
    for i in range(start + 1, end):
        if re.match(rf"### {fid}\b", lines[i]):
            stop = next((j for j in range(i + 1, end) if lines[j].startswith("### ")), end)
            while stop > i + 1 and not lines[stop - 1].strip():
                stop -= 1
            return i, stop
    return None


def _field(block: list[str], name: str) -> str | None:
    return next((ln.split(":**", 1)[1].strip() for ln in block if ln.startswith(f"- **{name}:**")), None)


def items(value: str) -> list[str]:
    """A field's issues: `(1) a (2) b` is [a, b]; a field with no numbers is one issue."""
    # shortcut: an issue whose own text holds ` (n) ` splits there; number with a marker no text can hold if one does
    return re.split(r" \(\d+\) ", value.removeprefix("(1) ")) if value.startswith("(1) ") else [value]


def numbered(values: list[str]) -> str:
    return values[0] if len(values) == 1 else " ".join(f"({n}) {v}" for n, v in enumerate(values, 1))


def _put_block(lines: list[str], fid: str, block: list[str]) -> None:
    """Replace the finding's block, keeping its Status line and each issue's Tests item (later steps own them),
    matched to its issue by the issue's What, else append it."""
    at = _block_at(lines, fid)
    if at is None:
        _, end = _section(lines, "Findings")
        while end > 0 and not lines[end - 1].strip():
            end -= 1
        lines[end:end] = ["", *block] + ([""] if end < len(lines) else [])
        return
    old = lines[at[0] : at[1]]
    if (status := _field(old, "Status")) is not None:
        block = [f"- **Status:** {status}" if ln.startswith("- **Status:**") else ln for ln in block]
    if (tests := _field(old, "Tests")) is not None:
        was = dict(zip(_whats(old), items(tests), strict=False))
        new = [was.get(w, t) for w, t in zip(_whats(block), items(_field(block, "Tests") or ""), strict=False)]
        block = [f"- **Tests:** {numbered(new)}" if ln.startswith("- **Tests:**") else ln for ln in block]
    lines[at[0] : at[1]] = block


def _whats(block: list[str]) -> list[str]:
    from rubric import intake

    return items((_field(block, "What") or "").removesuffix(intake.POINTER).rstrip())


def _command(doc: str) -> str:
    """The intake item that wrote the doc (`intake:document-features`), or the doc itself when none did."""
    from rubric import intake

    if doc in TESTING:
        return f"intake:{doc}"
    plain = doc.removesuffix("-intake.md") + ".md" if doc.endswith("-intake.md") else doc
    return next((f"intake:{c}" for c, rel in intake.DOCS.items() if rel == plain), doc)


def _surfaced(doc: str) -> str:
    return f"[{doc.removeprefix('docs/')}]({doc.removeprefix('docs/')})" if doc not in TESTING else f"intake:{doc}"


def _tests_line(need: dict) -> str:
    if need["layer"] == "evidence":
        return f"none: no test can show it, the output shows {need['expect']}; evidence: `{need['command']}`"
    return f"none yet: routed to {need['item']}"


def _numbers(text: str, ids: dict) -> list[int]:
    return [int(m) for m in FINDING_NUM.findall(text)] + [
        int(e["finding"][2:]) for e in ids.values() if isinstance(e, dict) and "finding" in e
    ]


Issues = dict[str, list[tuple[Observation, dict]]]


def functions(judged: list[tuple[Observation, dict]]) -> dict[str, Issues]:
    """Every defect by the `path::symbol` of its `where`, then by title: one issue per distinct title, in the order
    first seen."""
    out: dict[str, Issues] = {}
    for o, v in judged:
        if v["verdict"] == "defect":
            out.setdefault(o["where"].split()[0], {}).setdefault(v["title"], []).append((o, v))
    return out


def assign(judged: list[tuple[Observation, dict]], ids: dict, tracker: str) -> dict[str, str]:
    """Each function's defects to one `F-NNN`: one a member already holds in ids.json, matched by `where` and `does`,
    else the next free number. Updates `ids` for every member."""
    top = max(_numbers(tracker, ids), default=0)
    out = {}
    for key, issues in functions(judged).items():
        members = [o for pairs in issues.values() for o, _ in pairs]
        known = [
            e["finding"]
            for o in members
            for oid, e in [(o["id"], ids.get(o["id"])), *ids.items()]
            if isinstance(e, dict) and e.get("where") == o["where"] and e.get("does") == o["does"]
        ]
        if known:
            fid = known[0]
        else:
            top += 1
            fid = f"F-{top:03d}"
        out[key] = fid
        for o in members:
            ids[o["id"]] = {"finding": fid, "where": o["where"], "does": o["does"]}
    return out


def _finding(fid: str, issues: Issues, restricted: bool) -> tuple[str, list[str]]:
    """(the Summary row, the Findings block) of one function's finding: one issue per distinct defect, each field a
    numbered list when there are several, at the highest issue's severity."""
    firsts = [pairs[0] for pairs in issues.values()]
    first = firsts[0][0]
    top = min((v for _, v in firsts), key=lambda v: SEVERITIES.index(v["severity"]))
    title = firsts[0][1]["title"]
    if len(firsts) > 1:
        more = len(firsts) - 1
        title = f"{first['where'].split()[0].split('::', 1)[1]}: {title} and {more} more issue{'s' * (more > 1)}"
    docs_ = list(dict.fromkeys(o["doc"] for pairs in issues.values() for o, _ in pairs))
    by = ", ".join(dict.fromkeys(_command(d) for d in docs_))
    row = f"| {fid} | {title} | {top['severity']} | {top['area']} | open | {by} |"
    from rubric import intake  # a local import: intake imports this module first

    # security-what needs a security finding's What: to point at the restricted file, where its detail lives
    pointer = f" {intake.POINTER}" if restricted or any(s in by for s in intake.SECURITY_SOURCES) else ""
    block = [
        f"### {fid} {title}",
        f"- **Severity:** {top['severity']} ({top['area']}). Row: {top['row']}",
        "- **Status:** open",
        f"- **Location:** `{first['where']}`",
        f"- **What:** {numbered([o['does'] for o, _ in firsts])}{pointer}",
        f"- **Impact:** {numbered([v['impact'] for _, v in firsts])}",
        f"- **Recommendation:** {numbered([v['recommendation'] for _, v in firsts])}",
        f"- **Surfaced in:** {', '.join(_surfaced(d) for d in docs_)}",
        f"- **Tests:** {numbered([_tests_line(v['test_needed']) for _, v in firsts])}",
    ]
    return row, block


def _tracker(cwd: Path) -> Path:
    path = cwd / TRACKER
    if not path.is_file():
        raise BadInput(f"no {TRACKER}")
    return path


def _restricted(cwd: Path) -> set[str]:
    """The finding ids the restricted file holds: security-what wants their What: to point there too."""
    from rubric import intake

    path = cwd / intake.RESTRICTED
    return set(re.findall(r"^###\s+(F-\d{3})\b", path.read_text(encoding="utf-8"), re.M)) if path.is_file() else set()


def _ids(cwd: Path) -> dict:
    data, err = _load(cwd / DIR / "ids.json")
    if err == "missing":
        return {}
    if err or not isinstance(data, dict):
        raise BadInput(f"{DIR}/ids.json: {err or 'must be a JSON object'}")
    return data


def file(cwd: Path) -> list[str]:
    """`rubric intake-file`: the tracker, ids.json, debt.md and each doc's Gotchas from every verdict."""
    _require(cwd, None)
    path = _tracker(cwd)
    judged, problems = resolved(cwd)
    if problems:
        return problems
    text, ids = path.read_text(encoding="utf-8"), _ids(cwd)
    lines = text.splitlines()
    fids, held = assign(judged, ids, text), _restricted(cwd)
    for key, issues in functions(judged).items():
        fid = fids[key]
        row, block = _finding(fid, issues, fid in held)
        _put_block(lines, fid, block)
        _put_row(lines, "Summary", fid, row, status=4)
    for o, v in judged:
        if v["verdict"] == "unknown":
            _put_unknown(lines, o, v)
    _write(path, "\n".join(lines) + "\n")
    _write(cwd / DIR / "ids.json", _dump(dict(sorted(ids.items()))))
    _write(cwd / DIR / "debt.md", debt_md(judged))
    return gotchas(cwd, judged, ids)


def _put_unknown(lines: list[str], o: Observation, v: dict) -> None:
    start, end = _section(lines, "Open questions")
    taken = [c[0] for i in range(start + 1, end) if lines[i].startswith("|") for c in [_row_cells(lines[i])]]
    n = sum(1 for c in taken[2:] if c.isdigit()) + 1
    row = f"| {n} | {_command(o['doc'])} | {v['question']} | {v['best_guess']} |"
    _put_row(lines, "Open questions", v["question"], row, column=2, keep=True)


def debt_md(judged: list[tuple[Observation, dict]]) -> str:
    items = [
        f"- `{o['where']}`: {o['does'].rstrip('.')}. {v['reason'].rstrip('.')}. ({o['id']}, {o['doc']})"
        for o, v in judged
        if v["verdict"] == "debt"
    ]
    head = "# Debt verdicts\n\nWritten by `rubric intake-file` from every `debt` verdict, for `intake:tech-debt`.\n\n"
    return head + ("\n".join(items) if items else "None.") + "\n"


# a run of characters a name can hold, so the punctuation around it stays outside its backticks
NAME_RUN = re.compile(r"[\w./*-]*[\w*]")


def _code_like(word: str) -> bool:
    """snake_case, `__dunder__`, a name with `*`, a path, or a dotted.name (`e.g` is not one)."""
    return bool(
        ("_" in word and word.strip("_"))
        or "*" in word
        or re.search(r"\w/\w", word)
        or (re.fullmatch(r"[A-Za-z_]\w*(?:\.\w+)+", word) and max(map(len, word.split("."))) > 1)
    )


def code_spans(text: str) -> str:
    """Backticks around each bare name in `text` that markdown would read as emphasis or prose, outside any span."""
    parts = text.split("`")
    for n in range(0, len(parts), 2):  # the even parts are outside backticks
        parts[n] = NAME_RUN.sub(lambda m: f"`{m[0]}`" if _code_like(m[0]) else m[0], parts[n])
    return "`".join(parts)


def gotchas(cwd: Path, judged: list[tuple[Observation, dict]], ids: dict) -> list[str]:
    """Regenerate each doc's Gotchas between its markers: every defect, linked to its finding, and every surprise."""
    by_doc: dict[str, list[str]] = {}
    for o, v in judged:
        by_doc.setdefault(o["doc"], [])
        if v["verdict"] != "defect" and not o.get("surprise"):
            continue
        line = f"- `{o['where']}`: {code_spans(o['does'].rstrip('.'))}."
        if v["verdict"] == "defect":
            fid = ids[o["id"]]["finding"]
            link = os.path.relpath(TRACKER, os.path.dirname(o["doc"]) or ".")
            line += f" Finding: [{fid}]({link})."
        by_doc[o["doc"]].append(line)
    problems = []
    for doc, bullets in by_doc.items():
        path = cwd / doc
        if doc in TESTING or not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        start, end = text.find(BEGIN), text.find(END)
        if start < 0 or end < start:
            if bullets:
                problems.append(f"{doc}: no {BEGIN} and {END} markers; its gotchas were not written")
            continue
        body = "\n".join(bullets or ["None."])
        _write(path, f"{text[: start + len(BEGIN)]}\n{body}\n{text[end:]}")
    return problems


# --- testing ---


def routes(cwd: Path) -> list[str]:
    """`rubric intake-route-tests`: routes.json, each testing item's defect ids; an evidence defect goes to none."""
    _require(cwd, None)
    judged, problems = resolved(cwd)
    if problems:
        return problems
    found: dict[str, list[str]] = {item: [] for item in TESTING}
    for o, v in judged:
        # a same_as shares its target's test, so only the observation whose own verdict is taken is routed
        if v["verdict"] == "defect" and v["id"] == o["id"] and v["test_needed"]["layer"] != "evidence":
            found[v["test_needed"]["item"]].append(o["id"])
    _write(cwd / DIR / "routes.json", _dump(found))
    return []


def _routes(cwd: Path) -> dict[str, list[str]]:
    data, err = _load(cwd / DIR / "routes.json")
    if err or not isinstance(data, dict):
        raise BadInput(f"{DIR}/routes.json: {err or 'must be a JSON object'}; run rubric intake-route-tests")
    return data


def result_problems(cwd: Path, routed: dict[str, list[str]]) -> tuple[dict[str, dict], list[str]]:
    """({id: its result}, problems): each routed id has one valid result in its item's file; an id routed elsewhere
    or nowhere is taken only when its outcome is contradicts."""
    got: dict[str, dict] = {}
    problems: list[str] = []
    for item, ids in routed.items():
        data, err = _load(cwd / DIR / "results" / f"{item}.json")
        if not ids and err == "missing":
            continue
        if err or not isinstance(data, list):
            problems.append(f"{DIR}/results/{item}.json: {err or 'must be a JSON array'}")
            continue
        for r in data:
            if not isinstance(r, dict) or r.get("outcome") not in OUTCOMES:
                problems.append(f"{item}: result {r} needs an outcome of {', '.join(OUTCOMES)}")
            elif r["outcome"] == "blocked" and not _text(r.get("note")):
                problems.append(f"{item}: {r.get('id')} is blocked with no note")
            elif r["outcome"] != "blocked" and not _text(r.get("test")):
                problems.append(f"{item}: {r.get('id')} {r['outcome']} with no test")
            elif r.get("id") in ids or (r["outcome"] == "contradicts" and _verdict(cwd, str(r.get("id")))):
                got[r["id"]] = r
            else:
                problems.append(f"{item}: {r.get('id')} was not routed to {item}")
        problems += [f"{item}: no result for {oid}" for oid in ids if oid not in got]
    return got, problems


def _verdict(cwd: Path, oid: str) -> dict | None:
    return next((v for v in load_verdicts(cwd, oid.rsplit("-", 1)[0])[0] if v.get("id") == oid), None)


def test_results(cwd: Path) -> list[str]:
    """`rubric intake-test-results`: confirms marks the verdict confirmed and names the test in the finding;
    contradicts goes to readjudicate.json with the verdict it had; writes nothing while a result is missing."""
    _require(cwd, None)
    got, problems = result_problems(cwd, _routes(cwd))
    if problems:
        return problems
    path, ids = _tracker(cwd), _ids(cwd)
    lines = path.read_text(encoding="utf-8").splitlines()
    old, _ = _load(cwd / DIR / "readjudicate.json")
    kept = {r["id"]: r for r in old or [] if isinstance(r, dict) and "id" in r}
    again = []
    for oid, r in sorted(got.items()):
        if r["outcome"] == "confirms":
            problems += _confirm(cwd, lines, ids, oid, r["test"])
        elif r["outcome"] == "contradicts":
            again.append(
                kept.get(oid) or {"id": oid, "test": r["test"], "note": r.get("note", ""), "was": _verdict(cwd, oid)}
            )
    _write(path, "\n".join(lines) + "\n")
    _write(cwd / DIR / "readjudicate.json", _dump(again))
    return problems


def _confirm(cwd: Path, lines: list[str], ids: dict, oid: str, test: str) -> list[str]:
    slug = oid.rsplit("-", 1)[0]
    verdicts, _ = load_verdicts(cwd, slug)
    for v in verdicts:
        if v.get("id") == oid and v.get("verdict") == "defect" and v.get("confidence") != "confirmed":
            v["confidence"] = "confirmed"
            _write(cwd / _rel(slug, ".verdicts.json"), _dump(verdicts))
    fid = (ids.get(oid) or {}).get("finding")
    at = _block_at(lines, fid) if fid else None
    if at is None:
        return [f"{oid}: no filed finding; run rubric intake-file first"]
    judged, _ = resolved(cwd)
    # the position of the oid's issue in its function's finding, the item of the Tests line it fills
    issue = next(
        (
            n
            for f in functions(judged).values()
            for n, pairs in enumerate(f.values())
            if oid in [o["id"] for o, _ in pairs]
        ),
        0,
    )
    for i in range(*at):
        if lines[i].startswith("- **Tests:**"):
            parts = items(lines[i].split(":**", 1)[1].strip())
            now = parts[min(issue, len(parts) - 1)]
            if f"`{test}`" not in now:
                now = f"`{test}`" if now.startswith("none") else f"{now}, `{test}`"
            parts[min(issue, len(parts) - 1)] = now
            lines[i] = f"- **Tests:** {numbered(parts)}"
    return []


# --- the intake-check records ---


def _owners(problems: list[str]) -> list[str]:
    """The intake items whose observation files the problems name (a problem starts with an id or a slug path)."""
    items = []
    for slug in slugs_named(problems):
        doc = doc_of(slug)
        item = _command(doc)
        if item.startswith("intake:") and item not in items:
            items.append(item)
    return items


def slugs_named(problems: list[str]) -> list[str]:
    out = []
    for p in problems:
        head = p.split(":", 1)[0].removeprefix(f"{DIR}/").removesuffix(".verdicts.json").removesuffix(".json")
        slug = re.sub(r"(-\d+|\[\?\])$", "", head)
        if slug not in out:
            out.append(slug)
    return out


def _na(check: result.Check) -> result.Result:
    return check.result(result.NOT_APPLICABLE, f"no {DIR}/: a run from an older plugin")


def _listed(check: result.Check, problems: list[str], ok: str, extra: list[str] | None = None) -> result.Result:
    if not problems:
        return check.result(result.PASSED, ok)
    items = [*problems, *(extra if extra is not None else _owners(problems))]
    return check.result(result.FAILED, f"{len(problems)} problem(s): {problems[:5]}", items=items)


def valid_record(ctx: result.Context, check: result.Check) -> result.Result:
    if not present(ctx.cwd):
        return _na(check)
    _, problems = load_observations(ctx.cwd)
    return _listed(check, problems, "every observation file parses and matches the schema, ids unique")


def citations_record(ctx: result.Context, check: result.Check) -> result.Result:
    if not present(ctx.cwd):
        return _na(check)
    found, _ = load_observations(ctx.cwd)
    uncited = citation_problems(_intake_docs(ctx.cwd), found)
    return _listed(check, uncited, "every cited path::symbol is in an observation of its doc", [])


def verdicts_record(ctx: result.Context, check: result.Check) -> result.Result:
    if not present(ctx.cwd):
        return _na(check)
    found, _ = load_observations(ctx.cwd)
    problems = [p for s in slugs(ctx.cwd) for p in slug_verdict_problems(ctx.cwd, s, found)]
    return _listed(check, problems, "every observation has a valid verdict")


def filed_record(ctx: result.Context, check: result.Check) -> result.Result:
    """Every observation whose verdict is a defect has its F-NNN in ids.json, and the tracker holds that finding."""
    if not present(ctx.cwd):
        return _na(check)
    judged, problems = resolved(ctx.cwd)
    if problems:
        return check.result(result.FAILED, "the verdicts are not complete; see verdicts-complete", items=problems)
    try:
        ids = _ids(ctx.cwd)
    except BadInput as exc:
        return check.result(result.FAILED, str(exc))
    tracker = ctx.cwd / TRACKER
    held = (
        set(re.findall(r"^### (F-\d{3})\b", tracker.read_text(encoding="utf-8"), re.M)) if tracker.is_file() else set()
    )
    bad = []
    for o, v in judged:
        if v["verdict"] != "defect":
            continue
        fid = (ids.get(o["id"]) or {}).get("finding")
        if fid is None:
            bad.append(f"{o['id']}: not in ids.json")
        elif fid not in held:
            bad.append(f"{o['id']}: {fid} is not in {TRACKER}")
    return _listed(check, bad, "every defect verdict is filed", ["run rubric intake-file"] if bad else [])


def routed_record(ctx: result.Context, check: result.Check) -> result.Result:
    """Every routed id has a result, and each id readjudicate.json holds was judged again."""
    if not present(ctx.cwd):
        return _na(check)
    try:
        routed = _routes(ctx.cwd)
    except BadInput as exc:
        return check.result(result.FAILED, str(exc))
    _, problems = result_problems(ctx.cwd, routed)
    items = [
        f"intake:{item}" for item in TESTING if any(p.startswith(f"{item}:") or f"/{item}.json" in p for p in problems)
    ]
    old, _ = _load(ctx.cwd / DIR / "readjudicate.json")
    for r in old or []:
        if isinstance(r, dict) and _verdict(ctx.cwd, str(r.get("id"))) == r.get("was"):
            problems.append(f"{r.get('id')}: not judged again")
    return _listed(check, problems, "every routed id has a result; every contradiction was judged again", items)
