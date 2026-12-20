"""`rubric ...` subcommands."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import shlex
import sys

from rubric import (
    actions,
    batches,
    block,
    checks,
    currentstate,
    decisions,
    docs,
    gitutil,
    intake,
    metrics,
    observations,
    plan,
    result,
    specindex,
    specstatus,
    tally,
    tracker,
)
from rubric.errors import BadInput, GuardError, NotARepo
from rubric.gitutil import branch, git, git_dir, guard_dir, top
from rubric.metrics import base_ref, default_base

EXIT_PASSED, EXIT_FAILED, EXIT_USAGE, EXIT_FLAGGED = 0, 1, 2, 3
EXIT_HARD_STOP = 4  # rubric intake-check: a hard stop, before and above every other exit
EXIT_NO_METRICS = 3  # rubric metrics: code changed, but no metric tool that reads it is installed
EXITS = {result.PASSED: EXIT_PASSED, result.FAILED: EXIT_FAILED, result.FLAGGED: EXIT_FLAGGED}


def add_parser(sub: argparse._SubParsersAction) -> None:
    ck = sub.add_parser("check", help="run every check against the merge base; exit 0 passed, 1 failed, 3 flagged")
    ck.add_argument(
        "--base",
        help="the ref the delta checks compare against, a commit on the recorded specBase, else on origin/HEAD, main or master (default: the merge base with that ref)",
    )
    ck.add_argument("--json", action="store_true", help="print the overall result and every record as JSON")
    ck.add_argument("--spec", help="the spec whose plan the ticket checks read (default: from a spec/<name> branch)")
    ck.add_argument(
        "--allow", action="append", default=[], help="a test the plan lets the branch remove or skip; repeats"
    )
    ck.add_argument("--test", action="append", default=[], help="TICKET=TEST, a ticket's named test for RED; repeats")
    ck.add_argument("--allow-break", action="append", default=[], help="text of an API break the plan allows; repeats")
    ck.add_argument("--docs", action="store_true", help="run the docs group instead: links, lint, removed names")
    ck.add_argument("--no-cache", action="store_true", help="run every suite again, overwriting the kept results")
    ck.add_argument("--skip", action="append", default=[], help="a check to leave out, with no record; repeats")
    ck.set_defaults(func=cmd_check)
    ca = sub.add_parser("cached", help="run a command, or replay its kept run on the same code; exit with its code")
    ca.add_argument("--no-cache", action="store_true", help="run it again, overwriting the kept run")
    ca.add_argument("command", nargs=argparse.REMAINDER, help="-- then the command and its arguments")
    ca.set_defaults(func=cmd_cached)
    dc = sub.add_parser("docs-check", help="one-sided or missing related: links, citations that no longer resolve")
    dc.set_defaults(func=cmd_docs_check)
    dd = sub.add_parser("docs-drift", help="docs whose cited code changed since their verified commit")
    dd.add_argument("--json", action="store_true")
    dd.set_defaults(func=cmd_docs_drift)
    cs = sub.add_parser("current-state", help="compile docs/current-state.json from the system description")
    cs.add_argument("--check", action="store_true", help="write nothing; exit 1 unless the compiled file is fresh")
    cs.set_defaults(func=cmd_current_state)
    ss = sub.add_parser("spec-status", help="where every spec stands, read from each spec branch")
    ss.add_argument("--all", action="store_true", help="include completed specs")
    ss.add_argument("--json", action="store_true", help="print JSON rows instead of a table")
    ss.set_defaults(func=cmd_spec_status)
    si = sub.add_parser("spec-index", help="write <specsRoot>/INDEX.md from the overviews")
    si.add_argument("--check", action="store_true", help="write nothing; exit 1 if stale or a name link is broken")
    si.set_defaults(func=cmd_spec_index)
    bk = sub.add_parser("block", help="save the ticket's work, reset to HEAD, write and commit the Blocked row")
    bk.add_argument("ticket")
    bk.add_argument("reason")
    bk.add_argument("--spec", help="default: the one plan under todo/ that lists the ticket")
    bk.add_argument("--start", help="the commit to restore to; it must be HEAD (the default)")
    bk.add_argument("--question", help="also add this to the plan's Open questions table, in the same commit")
    bk.set_defaults(func=cmd_block)
    ic = sub.add_parser(
        "intake-check", help="one intake phase check on committed HEAD; exit 0 passed, 1 failed, 3 flagged, 4 hard stop"
    )
    ic.add_argument("name", choices=list(intake.CHECKS))
    ic.add_argument("--out", help="write the suite's output here; refused inside the repository")
    ic.add_argument("command", nargs="*", help="-- then the suite command (default: npm's test:all)")
    ic.set_defaults(func=cmd_intake_check)
    _add_observations(sub)
    _add_moved(sub)
    _add_launcher(sub)


def _add_launcher(sub: argparse._SubParsersAction) -> None:
    """The commands outside callers read: their JSON is pinned by the schemas in plugin/runtime/schemas/."""
    tk = sub.add_parser("tickets", help="print a snapshot of the tracker's open tickets and spec groups (reads only)")
    tk.add_argument("--json", action="store_true", required=True, help="print tickets.v1 JSON (required)")
    tk.set_defaults(func=cmd_tickets)
    nx = sub.add_parser("next", help="print what can run next in this repo, offline (reads only)")
    nx.add_argument("--json", action="store_true", required=True, help="print next.v1 JSON (required)")
    nx.add_argument("--tickets", type=Path, help="a `rubric tickets --json` file: adds create and triage actions")
    nx.set_defaults(func=cmd_next)


def cmd_next(args) -> int:
    cwd = Path.cwd()
    if git_dir(cwd) is None:
        raise NotARepo(f"{cwd} is not inside a git repository")
    data = actions.run(cwd, args.tickets)
    print(json.dumps(data, indent=2, sort_keys=True))
    return EXIT_PASSED


def cmd_tickets(args) -> int:
    try:
        snap = tracker.read(Path.cwd())
    except GuardError as exc:  # a failed read means no snapshot, like a config problem: one exit code for both
        raise BadInput(str(exc)) from None
    print(json.dumps(snap, indent=2, sort_keys=True))
    return EXIT_PASSED


def _add_observations(sub: argparse._SubParsersAction) -> None:
    """The observe-then-judge commands (references/intake/observations.md): exit 0 clean, 1 problems, 2 bad input."""
    io = sub.add_parser("intake-observations", help="check observation files: schema, unique ids, citations (flagged)")
    io.add_argument("slug", nargs="?", help="one observation file's slug (default: every file)")
    io.set_defaults(func=cmd_intake_observations)
    iv = sub.add_parser("intake-verdicts", help="check verdict files: one complete verdict per observation id")
    iv.add_argument("slug", nargs="?", help="one observation file's slug (default: every file)")
    iv.set_defaults(func=cmd_intake_verdicts)
    for name, fn, text in (
        ("intake-file", observations.file, "file the verdicts: tracker, ids.json, debt.md and each doc's Gotchas"),
        ("intake-route-tests", observations.routes, "write routes.json: each testing item's defect ids"),
        ("intake-test-results", observations.test_results, "apply the testing items' results to the verdicts"),
    ):
        sub.add_parser(name, help=text).set_defaults(func=cmd_observations, run=fn)


def _add_moved(sub: argparse._SubParsersAction) -> None:
    """The guard commands the workflow still calls, with the guard's arguments and output."""
    tl = sub.add_parser("tally", help="count a table's verdict rows; refuse a missing, repeated or unknown one")
    tl.add_argument("file", type=Path, help="a Markdown file whose first table with ID and verdict columns is counted")
    tl.add_argument("--allowed", required=True, help="the verdicts a row may carry, comma-separated")
    tl.add_argument("--column", default="Verdict", help="the verdict column (default: Verdict)")
    ids = tl.add_mutually_exclusive_group()
    ids.add_argument("--sequence", help="IDs must run <prefix>1, <prefix>2, ... with none skipped")
    ids.add_argument("--expected", type=Path, help="a file naming every expected ID, one per line")
    tl.add_argument("--count", type=int, help="the number of rows the table must hold")
    tl.add_argument("--decisions", action="store_true", help="also refuse a Decision cell its verdict does not allow")
    tl.add_argument("--kinds", help="also refuse a Kind cell outside these kinds, comma-separated")
    tl.set_defaults(func=cmd_tally, usage_error=tl.error)
    pc = sub.add_parser("plan-check", help="Pending plan sections that lack a required line or name a missing skill")
    pc.add_argument("spec")
    pc.add_argument("--skills-dir", help="default: the skills folder of the plugin this archive ships in")
    pc.set_defaults(func=cmd_plan_check)
    mt = sub.add_parser("metrics", help="write review/metrics.md for the spec diff")
    mt.add_argument("spec")
    mt.add_argument(
        "--base",
        help="a commit on the recorded specBase, else on origin/HEAD, main or master (default: the merge base with that ref)",
    )
    mt.add_argument("--json", action="store_true", help="print each tool's outcome: ran, missing or no-files")
    mt.set_defaults(func=cmd_metrics)
    mt.epilog = "exit 3: code changed but no metric tool that reads it is installed"
    la = sub.add_parser("launch", help="print the command that starts a goal run, with the flags run-batches passes")
    la.add_argument("spec")
    la.add_argument("--batch", action="store_true", help="the next batch instead of the whole spec")
    la.add_argument("--batch-size", type=int, help="default: goal.batchSize, else 3")
    la.add_argument("--claude", default="claude", help="the claude binary")
    la.set_defaults(func=cmd_launch)
    rb = sub.add_parser("run-batches", help="headless next-batch goal runs until every ticket is Done or Blocked")
    rb.add_argument("spec")
    rb.add_argument("--batch-size", type=int, help="default: goal.batchSize, else 3")
    rb.add_argument("--claude", default="claude", help="the claude binary")
    rb.set_defaults(func=cmd_run_batches)
    dec = sub.add_parser("decide", help="record an owner decision (attended only)")
    dec.add_argument("row", help="finding or ticket ID, such as F3 or T2")
    dec.add_argument("status", help=", ".join(decisions.STATUSES))
    dec.add_argument("--spec")
    dec.add_argument("--round", help="the PR-feedback round, when more than one round's file holds the id")
    dec.add_argument("--session", help="session id (default: the environment's)")
    dec.set_defaults(func=cmd_decide)
    dl = sub.add_parser("decisions", help="carry owner decisions between clones through the spec's review/ folder")
    dlsub = dl.add_subparsers(dest="decisions_command", required=True)
    ex = dlsub.add_parser("export", help="write the spec's decisions to review/decisions.jsonl, or to --out")
    ex.add_argument("spec")
    ex.add_argument("--out", type=Path, help="write here instead, leaving review/decisions.jsonl as it is")
    ex.set_defaults(func=cmd_decisions_export)
    im = dlsub.add_parser("import", help="add review/decisions.jsonl records to this clone's store (attended only)")
    im.add_argument("spec")
    im.set_defaults(func=cmd_decisions_import)


def _tests(pairs: list[str]) -> dict[str, list[str]]:
    named: dict[str, list[str]] = {}
    for pair in pairs:
        ticket, sep, test = pair.partition("=")
        if not sep or not ticket or not test:
            raise GuardError(f"--test {pair}: give TICKET=TEST")
        named.setdefault(ticket, []).append(test)
    return named


def _base(cwd: Path, ref: str | None) -> str:
    """One commit on the default comparison point (`metrics.base_ref`): a range, a name that is not a commit or a
    commit only the branch holds is refused, never passed on to the delta checks. With no such ref, any commit."""
    if ref is None:
        return default_base(cwd)
    sha = git(cwd, "rev-parse", "--verify", "--quiet", "--end-of-options", f"{ref}^{{commit}}", check=False)
    if not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", sha):  # a range prints two lines even as it fails
        raise GuardError(f"--base {ref}: not one commit")
    on = base_ref(cwd)
    if on:
        try:  # git exits 1 when sha is not reachable from on
            git(cwd, "merge-base", "--is-ancestor", sha, on)
        except GuardError:
            raise GuardError(f"--base {ref}: must be on the default branch or the recorded spec base ({on})") from None
    return sha


def cmd_check(args) -> int:
    if git_dir(Path.cwd()) is None:
        raise NotARepo(f"not a git repository: {Path.cwd()}")
    try:  # an error before any check runs is a bad invocation (exit 2), not a failed check
        cwd = top(Path.cwd())
        base = _base(cwd, args.base)
        group = checks.DOCS if args.docs else result.CHECKS
        options = _check_options(args, cwd, group)
    except GuardError as exc:
        print(str(exc), file=sys.stderr)
        return EXIT_USAGE
    gitutil.REUSE, gitutil._kept = not args.no_cache, {}  # each check call reads the disk cache afresh
    results = result.run_all(result.Context(cwd, base, options), [c for c in group if c.name not in args.skip])
    verdict = result.overall(results)
    _print_check(results, verdict, args.json)
    return EXITS[verdict]


def cmd_cached(args) -> int:
    """Run the command, or replay the run kept for the same command on the same working-tree code."""
    argv = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not argv:
        print("rubric cached: give -- and a command", file=sys.stderr)
        return EXIT_USAGE
    gitutil.REUSE = not args.no_cache
    got, ran = gitutil.cached_run(Path.cwd(), argv)
    sys.stdout.write(got["stdout"])
    sys.stderr.write(got["stderr"])
    if not ran:
        print(f"rubric cached: reused a run from {got['at']}", file=sys.stderr)
    return got["exit_code"]


def _check_options(args, cwd: Path, group: list) -> dict:
    """The checks' options from the flags; a flag that makes no sense raises GuardError (a bad invocation)."""
    on = branch(cwd)
    spec = args.spec or (on.removeprefix("spec/") if on.startswith("spec/") else None)
    if any(not text.strip() for text in args.allow_break):
        raise GuardError("--allow-break needs the text of the break it allows; an empty one would allow every break")
    names = [c.name for c in group]
    if unknown := [name for name in args.skip if name not in names]:
        raise GuardError(f"--skip {unknown[0]}: not a check (one of: {', '.join(names)})")
    return {"spec": spec, "allow": args.allow, "tests": _tests(args.test), "allow_break": args.allow_break}


def _print_check(results: list, verdict: str, as_json: bool) -> None:
    if as_json:
        print(json.dumps({"overall": verdict, "records": [r.to_dict() for r in results]}, indent=2))
        return
    _print_records(results)
    print(f"overall: {verdict}")


def _print_records(results: list) -> None:
    for r in results:
        gate = "gating" if r.gating else "shown"
        print(f"{r.status:<14} {r.check} ({gate}){': ' + r.reason if r.reason else ''}")
        for item in r.items:
            print(f"  - {item}")


def _intake_suite(cwd: Path, name: str, argv: list[str], out: Path | None):
    """The check's suite run through the shared cache, its output saved to `out`: (the run, a red-suite stop)."""
    if name not in intake.RUNS_SUITE:
        return None, None
    suite = intake.run_suite(cwd, argv)
    if suite and not suite[2]:
        print(f"rubric cached: reused a run from {suite[1]['at']}", file=sys.stderr)
    if suite and out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(suite[1]["stdout"] + suite[1]["stderr"], encoding="utf-8")
    return suite, intake.suite_stop(suite)


def _intake_refusal(start: str, changed: list[str]) -> str | None:
    """Why the check can't run (exit 2): no start SHA, or changes outside the checklist."""
    if not start:
        return f"no start SHA (no commit touches {intake.GOAL_PROMPT})"
    if changed:
        return f"commit first; changed outside the checklist: {', '.join(changed)}"
    return None


def _print_sendbacks(cwd: Path, name: str, results: list) -> None:
    """`back to:` each item a failing record names, or `blocked:` when the checklist already notes a fail."""
    again = intake.failed_before(cwd, name)
    for item in intake.implicated(results):
        print(f"{'blocked' if again else 'back to'}: {item}")


def cmd_intake_check(args) -> int:
    """Hard stops (exit 4), then a bad invocation (exit 2), then the check's records; writes nothing."""
    argv = args.command[1:] if args.command[:1] == ["--"] else args.command
    cwd = top(Path.cwd())
    short = git(cwd, "rev-parse", "--short", "HEAD")
    start = intake.start_sha(cwd)
    out = Path(args.out).resolve() if args.out else None
    if out is not None and out.is_relative_to(cwd.resolve()):
        print(f"rubric intake-check: --out {args.out} is inside the repository; write it outside", file=sys.stderr)
        return EXIT_USAGE
    changed = intake.dirty(cwd)  # before the suite runs: its own leftovers (caches, reports) are not the caller's
    stop = intake.restricted_stop(cwd) or intake.dependency_stop(cwd, start)
    suite = None
    if not stop:
        suite, stop = _intake_suite(cwd, args.name, argv, out)
    if stop:
        print(f"check {args.name}: hard stop at {short}")
        print(f"hard stop: {stop}")
        return EXIT_HARD_STOP
    if refusal := _intake_refusal(start, changed):
        print(f"rubric intake-check: {refusal}", file=sys.stderr)
        return EXIT_USAGE
    options = {"argv": argv, "suite": suite[:2] if suite else None}
    results = result.run_all(result.Context(cwd, start, options), intake.CHECKS[args.name])
    verdict = result.overall(results)
    _print_records(results)
    print(f"check {args.name}: {verdict} at {short}")
    if verdict == result.FAILED:
        _print_sendbacks(cwd, args.name, results)
    return EXITS[verdict]


def _problems(problems: list[str], flags: list[str] | None = None) -> int:
    for line in [*problems, *(f"flag-only: {f}" for f in flags or [])]:
        print(line)
    return EXIT_FAILED if problems else EXIT_PASSED


def cmd_intake_observations(args) -> int:
    problems, uncited = observations.check_observations(top(Path.cwd()), args.slug)
    return _problems(problems, uncited)


def cmd_intake_verdicts(args) -> int:
    return _problems(observations.check_verdicts(top(Path.cwd()), args.slug))


def cmd_observations(args) -> int:
    return _problems(args.run(top(Path.cwd())))


def cmd_docs_check(args) -> int:
    problems = docs.check(Path.cwd())
    for problem in problems:
        print(problem, file=sys.stderr)
    if not problems:
        print("docs consistent")
    return EXIT_FAILED if problems else EXIT_PASSED


def cmd_docs_drift(args) -> int:
    found = docs.drift(Path.cwd(), all_rows=True)
    rows = [r for r in found if r["reasons"]]
    if args.json:
        print(json.dumps(rows, indent=2))
    else:
        for r in rows:
            print(f"{r['doc']} ({r['command'] or 'no command'}, verified {r['verified']}): {'; '.join(r['reasons'])}")
        if not rows:
            print("no drift since each doc's verified commit")
        for r in found:
            if not r["reasons"]:
                print(f"note {r['doc']}: {'; '.join(r['notes'])}")
    return EXIT_PASSED


def cmd_current_state(args) -> int:
    if args.check:
        state = currentstate.check(Path.cwd(), "rubric")
        print(state)
        return EXIT_PASSED if state.split("\n", 1)[0] == "fresh" else EXIT_FAILED
    print(f"wrote {currentstate.write(Path.cwd(), 'rubric').relative_to(top(Path.cwd())).as_posix()}")
    return EXIT_PASSED


def cmd_spec_status(args) -> int:
    leftover = guard_dir(Path.cwd()) / "marker.json"
    if leftover.is_file():
        print(
            f"warning: {leftover} is left over from the v0.5.4 ticket guard and nothing reads it; "
            f"delete it with: rm {shlex.quote(str(leftover))}",
            file=sys.stderr,
        )
    every = [
        {k: v for k, v in r.items() if k != "ticket"}
        for r in specstatus.collect(Path.cwd(), include_completed=True, review_result=True)
    ]
    rows = every if args.all else [r for r in every if r["state"] != "Completed"]
    if args.json:
        print(json.dumps(rows, indent=2))
    else:
        print(specstatus.render(rows, len(every) - len(rows), live_column=False, gate_column=True))
    return EXIT_PASSED


def cmd_spec_index(args) -> int:
    path, errors, warnings = specindex.build(Path.cwd(), args.check, "rubric")
    for warning in warnings:
        print(f"warning: {warning}", file=sys.stderr)
    for error in errors:
        print(f"error: {error}", file=sys.stderr)
    if not args.check:
        print(f"wrote {path}")
    return EXIT_FAILED if errors else EXIT_PASSED


def cmd_block(args) -> int:
    rec = block.block(Path.cwd(), args.ticket, args.reason, args.spec, args.start, args.question)
    print(f"{args.ticket} Blocked in {rec['spec']}: {args.reason}")
    if rec["committed"]:
        print(f"committed the Blocked row: docs({rec['spec']}): record Blocked rows in the plan")
    else:
        print("the plan already held this Blocked row; nothing to commit")
    if rec.get("patch"):
        print("saved: " + ", ".join(p for p in (rec["patch"], rec["untracked"], rec.get("assumptions")) if p))
    return EXIT_PASSED


def cmd_tally(args) -> int:
    if args.sequence is not None and args.count is None:
        args.usage_error("--sequence requires --count <n>")
    allowed = [a.strip() for a in args.allowed.split(",") if a.strip()]
    expected = args.expected.read_text(encoding="utf-8").split() if args.expected else None
    found = tally.rows(args.file, args.column, fenced=args.sequence is None)
    counts, problems = tally.tally(found, args.column, allowed, args.sequence, expected)
    if args.sequence is not None:
        problems += tally.unread(args.file, found, args.sequence)
    if args.decisions:
        problems += tally.decisions(args.file, found, args.column)
    if args.kinds:
        problems += tally.kinds(args.file, found, [k.strip() for k in args.kinds.split(",") if k.strip()])
    if args.count is not None and args.count != len(found):
        problems.append(f"{len(found)} rows were counted, --count says {args.count}")
    if problems:
        print(f"{args.file}: the table is not complete, so it has no totals:", file=sys.stderr)
        for problem in problems:
            print(f"  {problem}", file=sys.stderr)
        return EXIT_FAILED
    print(f"{len(found)} rows: " + ", ".join(f"{counts[a]} {a}" for a in allowed))
    return EXIT_PASSED


def cmd_plan_check(args) -> int:
    problems = plan.check(Path.cwd(), args.spec, Path(args.skills_dir) if args.skills_dir else None)
    for warning in plan.warnings(Path.cwd(), args.spec):
        print(f"warning: {warning}", file=sys.stderr)
    for problem in problems:
        print(problem, file=sys.stderr)
    if not problems:
        print("plan consistent")
    return EXIT_FAILED if problems else EXIT_PASSED


def cmd_metrics(args) -> int:
    if args.base is not None:
        try:  # a --base that is not one commit is a bad invocation, as in cmd_check; the report keeps the ref's name
            _base(top(Path.cwd()), args.base)
        except GuardError as exc:
            print(str(exc), file=sys.stderr)
            return EXIT_USAGE
    path, results = metrics.report(Path.cwd(), args.spec, args.base, tool="rubric")
    ran = [n for n, s in results.items() if s == "ran"]
    missing = [n for n, s in results.items() if s == "missing"]
    note = metrics.summary(results)
    if args.json:
        print(json.dumps({"path": str(path), "tools": results, "ran": ran, "missing": missing}, indent=2))
    else:
        print(f"wrote {path}")
    if note:
        print(note, file=sys.stderr)
    return EXIT_NO_METRICS if missing and not ran else EXIT_PASSED


def cmd_launch(args) -> int:
    print(batches.launch(Path.cwd(), args.spec, args.batch, args.batch_size, args.claude))
    return EXIT_PASSED


def cmd_run_batches(args) -> int:
    return batches.run_batches(Path.cwd(), args.spec, args.batch_size, args.claude)


def cmd_decide(args) -> int:
    rec = decisions.decide(Path.cwd(), args.row, args.status, args.spec, args.session, args.round, tool="rubric")
    where = f", round {rec['round']}" if rec.get("round") else ""
    print(f"recorded {rec['row']}: {rec['status']}{where} ({decisions.path(Path.cwd())})")
    return EXIT_PASSED


def cmd_decisions_export(args) -> int:
    out, count = decisions.export(Path.cwd(), args.spec, args.out)
    print(f"wrote {count} decisions to {out}")
    return EXIT_PASSED


def cmd_decisions_import(args) -> int:
    added = decisions.import_(Path.cwd(), args.spec)
    for rec in added:
        print(f"imported {rec['row']}: {rec['status']} ({rec['at']})")
    print(f"imported {len(added)} into {decisions.path(Path.cwd())}" if added else "nothing to import")
    return EXIT_PASSED


def run(args) -> int:
    try:
        return args.func(args)
    except (NotARepo, BadInput) as exc:
        print(str(exc), file=sys.stderr)
        return EXIT_USAGE
    except GuardError as exc:
        print(str(exc), file=sys.stderr)
        return EXIT_FAILED
