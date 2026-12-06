---
command: intake:document-api
verified: 7aaea08
sources: [runtime/ticket_guard/cli.py, runtime/ticket_guard/hooks.py, plugin/hooks/hooks.json]
related: [architecture/data-model.md, domain/user-model.md, domain/features.md, security/security.md, security/authorization.md, flows/user-flow.md, system-description.md]
---
# API Reference

The repository has no network API: no HTTP server, no GraphQL schema, no RPC service and no queue consumer. The one programmatic surface is the guard's command line, `guard <subcommand>`, which the workflow commands and four Claude Code hooks call on the user's machine. This doc inventories those subcommands as operations, since a caller or an event invokes each one and the guard runs it.

**Sources of truth (read these if this doc and the code disagree):**
- `runtime/ticket_guard/cli.py::add_parser` registers every subcommand and its arguments
- `runtime/ticket_guard/cli.py::HOOKS` maps the hook names to their handlers
- `plugin/hooks/hooks.json` binds Claude Code events to the hook subcommands

## Runtime

| Property | Value | Source |
|---|---|---|
| API style(s) | Command line (RPC by process) and event-driven hooks | `runtime/ticket_guard/cli.py::add_parser` |
| Runtime | Python 3.11 or newer, standard library only | the `uv run --python ">=3.11"` call in `plugin/hooks/hooks.json` |
| Entry module | `runtime/__main__.py`, packed into `plugin/runtime/guard.pyz` | `scripts/build-guard.py::build` |
| Deploy | `make guard`, then the archive ships inside `plugin/` | `Makefile` |

## Operations

Route listing: the snippet below, run from `runtime/` (30 subcommands at 7aaea08, 31 since `guard tally` was added).

```bash
python3 -c "
import argparse
from ticket_guard import cli
p = argparse.ArgumentParser(); cli.add_parser(p.add_subparsers())
def walk(q, path):
    subs = [a for a in q._actions if isinstance(a, argparse._SubParsersAction)]
    if not subs: print(' '.join(path)); return
    for name, sp in subs[0].choices.items(): walk(sp, path + [name])
walk(p, [])"
```

Authentication is `none` on every row: the guard is a local process, and its caller is whoever can run a program in the repository. `Method` is `RPC` for a subcommand a person or a workflow command runs, and `EVENT` for one a Claude Code hook runs.

| Id | Method | Path | Source | Handler | Authentication | Permission (resolved) |
|----|--------|------|--------|---------|----------------|------------------------|
| OP-001 | RPC | `guard marker start` | app | `runtime/ticket_guard/cli.py::cmd_marker_start` | none | none; refuses a dirty tree, another ticket's marker, a spec or ticket name that is not a single path segment, and a resume as attended from the session that runs the ticket in goal mode |
| OP-002 | RPC | `guard marker status` | app | `runtime/ticket_guard/cli.py::cmd_marker_status` | none | none |
| OP-003 | RPC | `guard marker clear` | app | `runtime/ticket_guard/cli.py::cmd_marker_clear` | none | refuses the session that runs the ticket in goal mode until the ticket's commit exists |
| OP-004 | RPC | `guard run red` | app | `runtime/ticket_guard/cli.py::cmd_run_red` | none | none; needs a marker |
| OP-005 | RPC | `guard run green` | app | `runtime/ticket_guard/cli.py::cmd_run_green` | none | none; needs a marker and a valid RED |
| OP-006 | RPC | `guard block` | app | `runtime/ticket_guard/cli.py::cmd_block` | none | none; refuses when HEAD moved past the start SHA |
| OP-007 | RPC | `guard decide` | app | `runtime/ticket_guard/cli.py::cmd_decide` | none | refuses a goal run, and a session that ran in goal mode after its marker ended (`runtime/ticket_guard/decisions.py::_refuse_goal`) |
| OP-008 | RPC | `guard decisions export` | app | `runtime/ticket_guard/cli.py::cmd_decisions_export` | none | none |
| OP-009 | RPC | `guard decisions import` | app | `runtime/ticket_guard/cli.py::cmd_decisions_import` | none | the same refusal as OP-007 |
| OP-010 | RPC | `guard rerun` | app | `runtime/ticket_guard/cli.py::cmd_rerun` | none | none |
| OP-011 | RPC | `guard red-replay` | app | `runtime/ticket_guard/cli.py::cmd_red_replay` | none | none |
| OP-012 | RPC | `guard tamper-scan` | app | `runtime/ticket_guard/cli.py::cmd_tamper_scan` | none | `--reason` is not accepted in goal mode |
| OP-013 | RPC | `guard summary` | app | `runtime/ticket_guard/cli.py::cmd_summary` | none | none |
| OP-014 | RPC | `guard metrics` | app | `runtime/ticket_guard/cli.py::cmd_metrics` | none | none |
| OP-015 | RPC | `guard rollup` | app | `runtime/ticket_guard/cli.py::cmd_rollup` | none | none |
| OP-016 | RPC | `guard gate` | app | `runtime/ticket_guard/cli.py::cmd_gate` | none | none |
| OP-017 | RPC | `guard docs-affected` | app | `runtime/ticket_guard/cli.py::cmd_docs_affected` | none | none |
| OP-018 | RPC | `guard docs-checked` | app | `runtime/ticket_guard/cli.py::cmd_docs_checked` | none | none |
| OP-019 | RPC | `guard docs-waivers` | app | `runtime/ticket_guard/cli.py::cmd_docs_waivers` | none | none |
| OP-020 | RPC | `guard docs-drift` | app | `runtime/ticket_guard/cli.py::cmd_docs_drift` | none | none |
| OP-021 | RPC | `guard docs-check` | app | `runtime/ticket_guard/cli.py::cmd_docs_check` | none | none |
| OP-022 | RPC | `guard current-state` | app | `runtime/ticket_guard/cli.py::cmd_current_state` | none | none |
| OP-023 | RPC | `guard spec-status` | app | `runtime/ticket_guard/cli.py::cmd_spec_status` | none | none |
| OP-024 | RPC | `guard spec-index` | app | `runtime/ticket_guard/cli.py::cmd_spec_index` | none | none |
| OP-025 | RPC | `guard run-batches` | app | `runtime/ticket_guard/cli.py::cmd_run_batches` | none | none |
| OP-026 | RPC | `guard commit-plan` | app | `runtime/ticket_guard/cli.py::cmd_commit_plan` | none | none |
| OP-027 | EVENT | `guard hook pre-tool-use` (PreToolUse on Write, Edit, MultiEdit, NotebookEdit, Bash) | app | `runtime/ticket_guard/hooks.py::pre_tool_use` | none | acts only for the session that claimed the marker, on the marker's branch |
| OP-028 | EVENT | `guard hook post-tool-use` (PostToolUse on Write, Edit, MultiEdit, NotebookEdit) | app | `runtime/ticket_guard/hooks.py::post_tool_use` | none | same as OP-027 |
| OP-029 | EVENT | `guard hook session-start` (SessionStart, matcher `compact`) | app | `runtime/ticket_guard/hooks.py::session_start` | none | same as OP-027 |
| OP-030 | EVENT | `guard hook stop` (Stop) | app | `runtime/ticket_guard/hooks.py::stop` | none | same as OP-027 |
| OP-031 | RPC | `guard tally` | app | `runtime/ticket_guard/cli.py::cmd_tally` | none | none |

## Shared policy constants

| Constant | Value | Meaning |
|---|---|---|
| `runtime/ticket_guard/cli.py::EXIT_OK`, `EXIT_REFUSED`, `EXIT_USAGE` | 0, 1, 2 | Success; the guard refused or a check failed; not a repository, or a gate usage error |
| `runtime/ticket_guard/cli.py::EXIT_NO_METRICS` | 3 | `guard metrics`: code changed and no metric tool is installed |
| `guard.greenFailLimit` | 3 | Stop-hook blocks per ticket before it lets the session end (`runtime/ticket_guard/settings.py::DEFAULTS`) |
| `guard.markerWarnHours` | 24 | Age after which marker commands print a warning |
| `goal.batchSize` | 3 | Tickets per headless batch |

Every RPC operation runs through `runtime/ticket_guard/cli.py::run`: a `NotARepo` error prints and exits 2, any other `GuardError` prints and exits 1.

## Operation details

Each entry gives what `runtime/ticket_guard/cli.py` and the handler it calls prove. The state the operations write is described in [data-model.md](data-model.md).

### OP-001 `guard marker start <spec> <ticket> [--mode attended|goal]`
- **Steps:** `runtime/ticket_guard/marker.py::start`. With no marker: refuse a dirty tree (the spec's plan file is exempt), then write the marker. With a marker for the same ticket on the same branch: clear the session claim, set the mode given and append `marker_resume`. With any other marker: refuse.
- **Returns:** the marker as JSON, exit 0. An age warning goes to stderr.
- **Side effects:** writes `marker.json`; appends `marker_start` or `marker_resume`.
- **Errors:** exit 1 with the reason.

### OP-002 `guard marker status`
- **Returns:** the marker as JSON, exit 0; `no marker` on stderr, exit 1. Writes nothing.

### OP-003 `guard marker clear`
- **Side effects:** appends `marker_clear` and deletes the marker. Exit 0 with or without a marker, with one exception: the session that runs the ticket in goal mode gets exit 1 and a `marker_refused` record until a commit since the ticket started carries its `Ticket:` trailer.

### OP-004 `guard run red [--type test|stand-in|refactor] -- <command>`
- **Steps:** `runtime/ticket_guard/runs.py::red`. For type `test`, refuse to count the run when a non-test file changed since the start SHA or no test file did. Otherwise run the command from the repository root and judge it: a pass, a runner that never started, and (for `test`) a collection error are not RED. With type `test`, the command or its output must also name a changed test file. A failure that names none is recorded as unverified and refused in goal mode, and a failure with no sign of a test run is not RED.
- **Request read:** the command after `--`. One argument is run as a shell string; several are run as an argument list. `runtime/ticket_guard/cli.py::_command` refuses `sh -c` followed by more than one word.
- **Returns:** exit 0 when a valid RED was recorded, exit 1 with the reason otherwise. The record is appended either way.
- **Side effects:** runs the caller's command; writes a log; appends a `run` record with the frozen test files and their digests.

### OP-005 `guard run green -- <command>`
- **Steps:** `runtime/ticket_guard/runs.py::green`. Needs a valid RED. Runs the command, then compares the frozen test files with their RED digests, leaving out files an approved amendment covers.
- **Returns:** exit 0 when the command passed and no frozen test changed; exit 1 otherwise.
- **Side effects:** runs the caller's command; writes a log; appends a `run` record.

### OP-006 `guard block <ticket> <reason> [--spec] [--start] [--question]`
- **Steps:** `runtime/ticket_guard/block.py::block`. Find the start SHA (the marker's, `--start`, or the evidence of a lost marker). Refuse when HEAD is not that SHA. Save the diff and untracked files, reset the tree hard to the start SHA, delete the untracked files, set the ticket's row to Blocked in the plan, optionally add an Open question, clear the marker, and commit the plan when no marker remains. The plan and the spec's `assumptions.md` are left out of the saved diff and keep their working-tree text through the reset, and both go in that commit.
- **Side effects:** the most destructive operation here: `git reset --hard` and file deletion, after the save.
- **Errors:** exit 1 when HEAD moved, when another ticket holds the marker and `--start` is given, or when the ticket has no row in the plan.

### OP-007 `guard decide <row> <status> [--spec] [--session]`
- **Steps:** `runtime/ticket_guard/decisions.py::decide`. Check the status against the allowed list, refuse a goal run, then append the decision to the store all worktrees share. A refusal is appended to the ticket's evidence as `decision_refused`.
- **Auth:** the refusal is the only control. It holds while a goal-mode marker exists and, after that marker ends, for the session that held it. Once the repository has run in goal mode, a caller with no session id is refused too. The session ids are taken as given.

### OP-008 `guard decisions export <spec>` and OP-009 `guard decisions import <spec>`
- **Steps:** export overwrites `<spec>/review/decisions.jsonl` with the store's records for the spec. Import checks every incoming record first, then appends the ones the store lacks, each marked `imported_from`.
- **Auth:** import is refused as `decide` is; export has no check.

### OP-010 `guard rerun`, OP-011 `guard red-replay`, OP-012 `guard tamper-scan`, OP-013 `guard summary`
- **Steps:** the boundary checks `ticket:complete` runs, all in `runtime/ticket_guard/boundary.py`: rerun the checks in a clean worktree; replay the new tests against the start SHA, where they must fail; flag deleted tests, skips, snapshot changes and tests with no assertion; print the evidence summary line.
- **Returns:** exit 0 when the check passed, exit 1 otherwise. `summary` prints the missing evidence on stderr.
- **Side effects:** `rerun` and `red-replay` create and remove a temporary git worktree and append `boundary` records. `tamper-scan` appends a `tamper_scan` record.

### OP-014 `guard metrics <spec>`, OP-015 `guard rollup <spec> --verdicts`, OP-016 `guard gate <spec>`
- **Steps:** review support. `metrics` runs the installed metric tools on the files the spec branch changed and writes `review/metrics.md`. `rollup` writes `review/rollup.md` from the verifier verdicts. `gate` refuses while a blocking review row or a Blocked ticket is open, or while a row under `## Changed during the run` in the spec's `assumptions.md` has no `accepted` decision, reading owner decisions from the guard's store only, never from the committed copy.
- **Returns:** `metrics` exits 3 when code changed and no tool ran. `gate` exits 1 when refused and 2 on a `GateError`.

### OP-017 to OP-022 the docs commands
- `docs-affected` lists the docs a diff touches through a cited symbol or a `related:` link. `docs-checked` records a waiver in the ticket's evidence. `docs-waivers` writes `review/docs-waivers.md`. `docs-drift` lists docs whose code changed since their `verified:` commit. `docs-check` lists broken `related:` links and citations and exits 1 when it lists any. `current-state` writes `current-state.json` under the docs root. All live in `runtime/ticket_guard/docs.py` and `runtime/ticket_guard/currentstate.py`.

### OP-031 `guard tally <file> --allowed <verdicts> [--column] [--sequence <prefix> | --expected <file>]`
- **Steps:** reads the first table in the file that has an `ID` column and the verdict column, and writes nothing. It prints `<n> rows: <count> <verdict>, ...` and exits 0, or lists the problems on stderr and exits 1: an ID that repeats, an ID missing from the sequence or the expected list, an ID outside them, or a verdict outside the allowed set. `common-ground`, `spec:create` and `spec:triage` quote their assumption counts from this output.
- `guard current-state --check` (OP-022) writes nothing either: it prints `fresh`, `stale` or `missing`, with what to run on a second line, and exits 1 unless fresh.

### OP-023 `guard spec-status`, OP-024 `guard spec-index [--check]`, OP-026 `guard commit-plan <spec>`
- `spec-status` prints where each spec stands, read from each spec branch. `spec-index` writes `<specsRoot>/INDEX.md`; with `--check` it writes nothing and exits 1 when the index is stale. `commit-plan` commits the Blocked rows `guard block` left in the plan, with the spec's `assumptions.md` when it changed; it refuses when any other file is dirty.

### OP-025 `guard run-batches <spec> [--batch-size] [--claude]`
- **Steps:** `runtime/ticket_guard/batches.py::run_batches`. Loop: take the next unsettled tickets, start `claude -p` with the kickoff prompt and the deny list, read its final message, and stop on `BLOCKED:` or when no ticket in the batch settled.
- **Side effects:** starts headless Claude sessions with `--permission-mode` from `goal.permissionMode` (default `auto`); commits the plan at the end.
- **Returns:** 0 when every ticket is Done or Blocked, 1 on a stop.

### OP-027 `guard hook pre-tool-use`
- **Triggers when:** Claude Code is about to run an edit tool or Bash and a marker file exists (the shell line in `plugin/hooks/hooks.json` exits first when it does not).
- **Event read:** `session_id`, `tool_name`, `tool_input.file_path` or `notebook_path`, `cwd`.
- **Steps:** act only on the four edit tools. In goal mode, deny edits to the guard's own folders (the worktree's `ticket-guard/` and the shared one) and edits under `text.ticketsDir`. When the target is a test file frozen by a RED run: deny in goal mode, ask in attended mode and append `amendment_requested`.
- **Returns:** a permission decision as JSON, or nothing. A Bash call is not judged in normal operation: its payload has no file path key. On unreadable guard state it is denied, as an edit is.

### OP-028 `guard hook post-tool-use`
- **Steps:** when an edit to a frozen file ran, append `amendment_applied` to the editing ticket and to the ticket that owns the file.

### OP-029 `guard hook session-start`
- **Steps:** after a compaction only, print the ticket, the mode, the next step and the files to re-read.

### OP-030 `guard hook stop`
- **Steps:** a final message starting with `BLOCKED:` is recorded and passes. In goal mode, rerun the last GREEN command; while it fails, block the stop with the log tail, up to `guard.greenFailLimit` times, then let the session end and record `green_failure`.

All four hooks go through `runtime/ticket_guard/cli.py::cmd_hook`, which catches every exception, prints it to stderr and exits 0. Unreadable guard state is handled before that: PreToolUse denies the edit, Stop blocks once, and the other two hooks print a warning.

## Gotchas for implementers

- In an attended session the hooks fail open on an internal error, which lets the tool call through with a message on stderr. In a goal run they fail safe on it, and in either mode on unreadable guard state.
- When `uv` is missing, the shell line in `plugin/hooks/hooks.json` blocks edits (exit 2) and blocks one stop per ticket, then lets the next stop through.
- `guard run red` and `guard run green` execute whatever command they are given, as a shell string when it is one argument.
- The hooks depend on the marker. The session that runs a ticket in goal mode cannot resume it as attended, or clear it before the ticket's commit; the owner does either from another session or a terminal.
- The Bash matcher on PreToolUse starts the guard, but the handler judges no Bash call unless the guard's state is unreadable.

## Accuracy audit

- 2026-11-28, at 7aaea08. The listing snippet was run from `runtime/` and printed 30 lines; the table has 30 rows and each has a detail entry (several share one). Arguments, exit codes and messages were read from `runtime/ticket_guard/cli.py`; the marker, run, block, decision, batch and hook behavior from the handler modules. The boundary, review, docs, spec-status and spec-index entries give only what their help text and `cli.py` show; their modules were not traced line by line. Findings raised: none here; the access questions go to `intake:document-authorization`.
- 2026-12-03, at a5d98bc, after the merge with `main`. A partial pass: only the statements that the fixes for the intake findings changed were rewritten (OP-001, OP-004, OP-007 to OP-009, OP-016, OP-027 and the hook error handling), each checked against the code or test named. The rest of the doc was not re-verified, so `verified:` still names the earlier commit.
- 2026-12-03, at 4025e2d, after a second merge with `main`. A partial pass again: OP-001, OP-003 and the Bash notes on OP-027. Checked by running the shipped archive in a throwaway repository and against `runtime/tests/test_guard_marker.py`.
