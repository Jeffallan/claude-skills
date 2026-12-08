---
command: intake:document-authorization
verified: 3c1d7c0
sources: [runtime/ticket_guard/cli.py, runtime/ticket_guard/marker.py, runtime/ticket_guard/hooks.py, runtime/ticket_guard/decisions.py, runtime/ticket_guard/boundary.py, runtime/ticket_guard/batches.py]
related: [architecture/api-reference.md, domain/user-model.md, domain/features.md, security/security.md, architecture/data-model.md, system-description.md]
---
# Authorization and Access Control

Who may run which guard operation. Every caller is a local process with the user's own rights, so the only access decisions are the few the guard makes from the state of its marker.

The authorization model is **attribute-based on the marker**. A decision reads the marker's `mode`, its `session_id` or its `branch`. Four checks also read the caller: the refusal of owner decisions, of a resume as attended, of a clear and of a fresh start of a committed ticket each compare the session id in the caller's environment with the sessions the evidence records for goal-mode markers.

> There is no role-based access control: no roles, no accounts, no ownership of objects by a user, no admin tier. Nobody authenticates. Where the workflow's documents say "the owner", the code means "a caller with no goal-mode marker in place whose session is known and never held one".

**Sources of truth (read these if this doc and the code disagree):**
- `runtime/ticket_guard/marker.py::for_hook`: which session a hook acts for.
- `runtime/ticket_guard/decisions.py::_refuse_goal`, `runtime/ticket_guard/marker.py::refuse_goal_session`, `runtime/ticket_guard/marker.py::_refuse_committed`, `runtime/ticket_guard/runs.py::red`, `runtime/ticket_guard/boundary.py::tamper_scan`, `runtime/ticket_guard/boundary.py::summary` and `runtime/ticket_guard/files.py::set_patterns`: the places a command decides on the mode.
- `runtime/ticket_guard/hooks.py::pre_tool_use`: deny or ask on an edit.
- `runtime/ticket_guard/batches.py::DENY`: the tool rules Claude Code enforces on headless sessions, outside the guard.

> Related: the [operation inventory](../architecture/api-reference.md#operations), the [blocking states](../domain/user-model.md#blocking-states), the [security mechanisms](./security.md) and the [data model](../architecture/data-model.md).

## Identity model

There is no principal. A command-line call carries no identity beyond the session id Claude Code puts in its environment, which the guard takes as given. A hook call carries the `session_id` Claude Code puts in its payload, which the guard compares with the one in the marker and otherwise trusts. Decisions read five marker fields: `mode`, `session_id`, `branch`, `ticket` and `start_sha`. They never read the operating-system user, an environment credential or a token.

## Authorization primitives

| Helper / primitive | Definition | Meaning |
|---|---|---|
| Marker present | `runtime/ticket_guard/marker.py::read` | A ticket is in progress. The shell line in `plugin/hooks/hooks.json` tests for the file before starting the guard |
| Hook enforces | `runtime/ticket_guard/marker.py::for_hook` | The marker's branch is the current branch and its session is the caller's, or it is unclaimed and the caller claims it |
| Goal mode | `data["mode"] == "goal"` in `runtime/ticket_guard/hooks.py::pre_tool_use` and `runtime/ticket_guard/hooks.py::stop` | Deny where attended mode asks; run the stop check |
| Refuse in goal | `runtime/ticket_guard/decisions.py::_refuse_goal` | `decide` and `decisions import` raise while the marker's mode is `goal`, and afterwards for a session that held a goal-mode marker, or a caller whose session is unknown. Each refusal is appended to the evidence as `decision_refused` |
| Refuse the goal session | `runtime/ticket_guard/marker.py::refuse_goal_session` | A resume as attended and a clear before the ticket's commit raise for the session that runs the ticket in goal mode. Each refusal is appended to the evidence as `marker_refused` |
| Ticket context | `runtime/ticket_guard/boundary.py::context` | The mode and the test patterns come from the marker, or from the ticket's last `marker_start` record when the marker is gone |
| Active marker | `runtime/ticket_guard/runs.py::active` | RED and GREEN need a marker |

## Principals

The intake default columns (`authenticated`, `owner`, roles, blocking states) have nothing to stand on here. The columns below are the distinctions the code makes.

| Column | Who | Credentials held |
|---|---|---|
| anonymous | any caller while no marker exists; every caller is anonymous in the usual sense | none |
| attended | a command-line caller while a marker with mode `attended` exists | none |
| goal | a command-line caller while a marker with mode `goal` exists | none |
| claiming session | hook calls from the session whose id the marker holds (EVENT rows only) | the session id in the payload |
| other session | hook calls from any other session in the same repository (EVENT rows only) | another session id |

## Access invariants

| Id | Invariant | Source |
|---|---|---|
| INV-1 | Anonymous changes nothing, apart from operations listed as public | intake default |
| INV-2 | A blocking state allows no operation | intake default; no blocking state exists |
| INV-3 | A non-owner neither reads nor changes the object | intake default; no object has an owner |
| INV-4 | No principal raises its own privilege or writes its own role, state or ownership fields | intake default |
| INV-5 | The server refuses whatever the UI hides | intake default; no UI exists |
| INV-6 | Every state transition has a named actor allowed to make it | intake default |
| INV-7 to INV-12 | The project's invariants | [features.md](../domain/features.md#project-invariants) |

Deviations with intent evidence:

| Invariant | Operations | Principal | Intent evidence |
|---|---|---|---|
| INV-1 | every RPC operation | anonymous | The guard is a local tool run with the user's rights: `plugin/README.md` ("What the plugin reads, writes and runs") says the hooks run the bundled guard on the user's machine and record under `.git/ticket-guard/`. A caller with a shell in the repository can already change every file the guard changes |
| INV-6 | OP-003 | anonymous, attended | `runtime/ticket_guard/hooks.py::CLEAR` and the deny messages in `runtime/ticket_guard/hooks.py::pre_tool_use` tell the user to clear a stale marker with this command |
| INV-10 over INV-8 | OP-027, OP-028 | claiming session | In an attended session, `runtime/ticket_guard/cli.py::cmd_hook` exits 0 on an error of the hook's own, so such an error lets an edit to a frozen test through; the digest at GREEN is the backstop. In a goal run the same error denies the edit (`runtime/ticket_guard/hooks.py::goal_run`), as unreadable guard state does in either mode |

Deviations without intent evidence were filed as findings: F-006 on OP-001, OP-003, OP-006, OP-007, OP-009 and OP-012 in the `goal` column (INV-4, INV-9), and F-007 on OP-004 in the `attended` and `goal` columns (INV-7). Both are fixed, each with one stated limit; the [tracker](../intake-findings.md) names the changes and the limits.

## Access matrix

Rows: 34 operations from the [inventory](../architecture/api-reference.md#operations) (all of them). Cells: expected outcome, then status. `deny 1` means the command exits 1 with the refusal on stderr.

| Op | anonymous | attended | goal | claiming session | other session | Fields written | List scope |
|----|-----------|----------|------|------------------|---------------|----------------|------------|
| OP-001 | allow [t] | own (same ticket and branch resumes; otherwise deny 1); deny 1 on a fresh start of a ticket that has its commit, from a session that ran it in goal mode [t] | own; deny 1 on a resume as attended from the session that runs the ticket; deny 1 on a fresh start of a ticket that has its commit [t] | n/a | n/a | marker: all fields; on resume `mode`, `session_id`, `claimed_at` | none |
| OP-002 | deny 1 (no marker) [t] | allow [t] | allow [t] | n/a | n/a | none | the one marker |
| OP-003 | allow (nothing to clear) [t] | allow [t] | allow from another session or a terminal; deny 1 from the session that runs the ticket, until the ticket's commit exists [t] | n/a | n/a | deletes the marker | none |
| OP-004 | deny 1 (no marker) [t] | allow [t] | allow [t] | n/a | n/a | evidence `run`, a log | none |
| OP-005 | deny 1 (no marker) [t] | allow [n: only the deny branch is tested; the allow branch needs a valid RED] | allow [n: only the deny branch is tested; the allow branch needs a valid RED] | n/a | n/a | evidence `run`, a log | none |
| OP-006 | allow [n: needs --start or a lost marker's evidence] | own (another ticket: allow without `--start`, deny 1 with it) [n: covered for the goal column only] | own, as attended [t] | n/a | n/a | the plan's status row, evidence `blocked`, saves; resets the tree | none |
| OP-007 | allow; deny 1 for a session that held a goal-mode marker, or an unknown one once the clone ran in goal mode [t] (the unknown-session refusal is tested by `runtime/tests/test_guard_decisions.py::test_decide_stays_refused_after_a_goal_marker_ends`) | allow; deny 1 for a session that held a goal-mode marker, or an unknown one once the clone ran in goal mode [t] (the unknown-session refusal is tested by `runtime/tests/test_guard_decisions.py::test_decide_stays_refused_after_a_goal_marker_ends`) | deny 1 [t] | n/a | n/a | a decision: `row`, `status`, `spec`, `session_id`, `session_source`, `kind`, `digest`, `round` | none |
| OP-008 | allow [t] | allow [t] | allow [t] | n/a | n/a | `<spec>/review/decisions.jsonl` | records of the spec named |
| OP-009 | allow, with OP-007's refusal [n: same code path as the tested column] | allow, with OP-007's refusal [t] (the unknown-session refusal on import has no test of its own) | deny 1 [t] | n/a | n/a | decisions, each with `imported_from` | none |
| OP-010 | allow with `--spec` or `--ticket`; deny 1 otherwise [t] | allow [n: only the deny branch is tested; the allow branch needs a ticket's evidence] | allow [n: only the deny branch is tested; the allow branch needs a ticket's evidence] | n/a | n/a | evidence `boundary` | none |
| OP-011 | allow with `--ticket`; deny 1 otherwise [t] | allow [n: only the deny branch is tested; the allow branch needs a ticket's evidence] | allow [n: only the deny branch is tested; the allow branch needs a ticket's evidence] | n/a | n/a | evidence `boundary` | none |
| OP-012 | allow with `--ticket`; deny 1 otherwise [t] | allow, `--reason` accepted [n: only the deny branch is tested; the allow branch needs a ticket's evidence] | allow, `--reason` ignored [n: only the deny branch is tested; the allow branch needs a ticket's evidence] | n/a | n/a | evidence `tamper_scan` | none |
| OP-013 | allow with `--ticket`; deny 1 otherwise [t] | allow [n: only the deny branch is tested; the allow branch needs a ticket's evidence] | allow [n: only the deny branch is tested; the allow branch needs a ticket's evidence] | n/a | n/a | none | the ticket's evidence |
| OP-014 | allow [n: needs review or spec inputs the harness does not build] | allow [n: needs review or spec inputs the harness does not build] | allow [n: needs review or spec inputs the harness does not build] | n/a | n/a | `review/metrics.md` | none |
| OP-015 | allow [n: needs review or spec inputs the harness does not build] | allow [n: needs review or spec inputs the harness does not build] | allow [n: needs review or spec inputs the harness does not build] | n/a | n/a | `review/rollup.md` | none |
| OP-016 | allow [n: needs review or spec inputs the harness does not build] | allow [n: needs review or spec inputs the harness does not build] | allow [n: needs review or spec inputs the harness does not build] | n/a | n/a | none | the spec's rows |
| OP-017 | allow with `--base` or `--ticket`; deny 1 otherwise [t] | allow [n: only the deny branch is tested; the allow branch needs a ticket's evidence] | allow [n: only the deny branch is tested; the allow branch needs a ticket's evidence] | n/a | n/a | none | all docs under the docs root |
| OP-018 | allow with `--ticket`; deny 1 otherwise [t] | allow [n: only the deny branch is tested; the allow branch needs a ticket's evidence] | allow [n: only the deny branch is tested; the allow branch needs a ticket's evidence] | n/a | n/a | evidence `docs_checked` | none |
| OP-019 | allow [n: needs review or spec inputs the harness does not build] | allow [n: needs review or spec inputs the harness does not build] | allow [n: needs review or spec inputs the harness does not build] | n/a | n/a | `review/docs-waivers.md` | none |
| OP-020 | allow [t] | allow [n: same code path as the tested column, no mode check] | allow [n: same code path as the tested column, no mode check] | n/a | n/a | none | all docs under the docs root |
| OP-021 | allow [t] | allow [n: same code path as the tested column, no mode check] | allow [n: same code path as the tested column, no mode check] | n/a | n/a | none | all docs under the docs root |
| OP-022 | allow [n: needs review or spec inputs the harness does not build] | allow [n: needs review or spec inputs the harness does not build] | allow [n: needs review or spec inputs the harness does not build] | n/a | n/a | `current-state.json` unless `--check` | none |
| OP-023 | allow [n: starts an external program (claude or gh)] | allow [n: starts an external program (claude or gh)] | allow [n: starts an external program (claude or gh)] | n/a | n/a | none | every spec on every spec branch |
| OP-024 | allow [n: needs review or spec inputs the harness does not build] | allow [n: needs review or spec inputs the harness does not build] | allow [n: needs review or spec inputs the harness does not build] | n/a | n/a | `INDEX.md` unless `--check` | none |
| OP-025 | allow [n: starts an external program (claude or gh)] | allow [n: starts an external program (claude or gh)] | allow [n: starts an external program (claude or gh)] | n/a | n/a | starts sessions; commits the plan | none |
| OP-026 | allow [t] | deny 1 (a marker exists) [t] | deny 1 (a marker exists) [t] | n/a | n/a | a commit of the plan | none |
| OP-027 | n/a | n/a | n/a | allow: enforces (ask in attended mode, deny in goal mode on a frozen file, except an edit that only adds lines to a file an earlier ticket froze; deny in goal mode on the guard's own files and on files under `text.ticketsDir`) [t] | n/a: stands down [t] | evidence `amendment_requested`; claims an unclaimed marker | none |
| OP-028 | n/a | n/a | n/a | allow: records [t] | n/a: stands down [t] | evidence `amendment_applied` | none |
| OP-029 | n/a | n/a | n/a | allow: prints the recovery note after a compaction [t] | n/a: stands down [t] | none | none |
| OP-030 | n/a | n/a | n/a | allow: runs the stop check in goal mode [t] | n/a: stands down [t] | marker `green_failures`, `blocked_stop`; evidence | none |
| OP-031 | allow [t] | allow [n: same code path as the tested column, no mode check] | allow [n: same code path as the tested column, no mode check] | n/a | n/a | none | the one file named |
| OP-032 | allow [t] | allow [n: same code path as the tested column, no mode check] | allow [n: same code path as the tested column, no mode check] | n/a | n/a | none | the spec's plan and goal prompt |
| OP-033 | allow [n: no mode check; prints a command and starts nothing] | allow [n: no mode check; prints a command and starts nothing] | allow [n: no mode check; prints a command and starts nothing] | n/a | n/a | none | the spec's plan and goal prompt |
| OP-034 | allow [n: no mode check without `--set`] | allow; `--set` allowed, also while an attended ticket is open [n] | allow; `--set` deny 1 while the goal-mode marker exists [t] | n/a | n/a | with `--set`: `guard.testPatterns` in `.claude/workflow-config.json` | tracked files the test patterns match |

Row notes:

- EVENT rows have no command-line principal: the hook subcommands can be run by hand, but they read their caller from the payload. With no marker every EVENT cell is "stands down".
- OP-001 in the `goal` column takes `mode` from the caller on a resume. The session that runs the ticket in goal mode is refused a resume as attended; the owner resumes from another session or a terminal. Each refusal is recorded in the ticket's evidence as `marker_refused`. A fresh start is refused when a commit since the ticket's first recorded start carries `Ticket: <ticket>` and either the mode given is goal or the caller's session ran this ticket in goal mode (`runtime/ticket_guard/marker.py::_refuse_committed`). Every recorded start of the ticket id counts, whichever spec it was recorded under and whichever spec the command names. An id an earlier spec used in this clone is refused the same way, and the owner starts it from an attended session. A ticket whose commit was reverted is not refused. The trees decide that, not a commit message: the ticket's change is every path that differs between an attempt's start and the HEAD its `marker_clear` recorded (the current HEAD for an attempt with no end recorded, which is a lost marker or a clear by an older guard), with the paths of each commit that carries the trailer, and the refusal lifts when HEAD holds each of those paths as the first recorded start did. Two files are left out of those paths: the `implementation-plan.md` and `assumptions.md` of each spec a start of the ticket recorded, under `todo/` and `completed/`, because later tickets rewrite them (`runtime/ticket_guard/marker.py::_guard_files`). A start record that names no spec gives none, and a path the tamper scan reads as a test or snapshot file is never left out. The message says the ticket already has a commit and the owner reopens it from an attended session; this refusal writes no evidence record. A ticket with no commit, such as one that was Blocked, starts as before, and the owner's attended start from another session or a terminal is unchanged.
- OP-012 takes its mode from the marker when one exists, and the session that runs the ticket in goal mode cannot change that mode itself, so `--reason` stays refused for it. With the marker gone it reads the mode recorded at the ticket's last start. The scan takes its test patterns from the marker, which recorded them when the ticket started, or from the last `marker_start` record when the marker is gone. The lists are compared as sets: a pattern added or removed in the working tree or at HEAD raises `patterns-changed`, which says what changed, which blocks the ticket in goal mode and takes a `--reason` in attended mode. The same holds for `frozen-test-changed`, the flag for a line an earlier ticket recorded that the working file changed or removed.
- OP-006 is the operation with the largest effect. It refuses when HEAD has moved past the start commit, and when `--start` is given while another ticket holds the marker. Blocking the marker's own ticket clears the marker; the refusal of owner decisions outlasts it.
- OP-004 counts a RED for a `test` ticket only when the command or its output names a changed test file. A failure that names none is recorded as unverified in attended mode and refused in goal mode. In both modes it refuses a run in which a failing test the output names sits in a file the ticket did not add or change. That check runs only for a plain pytest or unittest command: `pytest`, `py.test`, `python -m pytest` or `python -m unittest` with a short list of options, after an optional leading `cd <dir> &&` and an optional bare `uv run` or `poetry run`. It accepts every other command, a wrapped one included, output it cannot read, and a plain run in which it cannot place a failing test, and records `not checked`; it still refuses a plain run when another failing test, one it did place, sits in a file the ticket did not add or change.
- The `goal` cells of OP-001, OP-003 and OP-006 are tested by `runtime/tests/test_guard_marker.py::test_a_goal_session_cannot_resume_its_ticket_as_attended` and `runtime/tests/test_guard_marker.py::test_a_goal_run_cannot_start_a_ticket_again_after_its_commit`, `runtime/tests/test_guard_marker.py::test_a_goal_session_cannot_clear_its_marker_before_the_ticket_commit` and `runtime/tests/test_guard_decisions.py::test_decide_stays_refused_after_a_goal_marker_ends`, and the `goal` cell of OP-004 by `runtime/tests/test_guard_hooks.py::test_red_is_invalid_when_nothing_shows_the_changed_tests_ran`. The `anonymous` cell of OP-031 is tested by `runtime/tests/test_guard_tally.py::test_prints_totals_for_a_complete_table`. The other tested cells are rows of `runtime/tests/test_intake_authorization.py`.
- OP-007's `allow` cells hold for a call that names the spec (`--spec`, or the spec of an active marker) and an id the spec holds on one row of one kind, or a PR-feedback id with `--round` when several rounds hold it; any other ruling is `deny 1`, whoever makes it (`runtime/ticket_guard/decisions.py::decide`). A `revoke` needs only the spec and, for a PR-feedback id several rounds hold, the round; it is recorded whether or not the spec holds the id. A changed-assumption id that history holds and the file lacks is ruled on as it last read. The rows of `runtime/tests/test_intake_authorization.py` put finding F1 in the spec's rollup first for that reason.
- OP-013 honours `--accept-lost-marker` unless the ticket's last start was in goal mode, the same rule OP-012 applies to `--reason`.
- The `other session` cells also apply to the claiming session on another branch.

## Channels per protected object

### Owner decisions (`decisions.jsonl`)

| Channel | Operations | Ownership rule holds? |
|---|---|---|
| Record | OP-007 | Yes for a run that follows the commands: refused while a goal-mode marker exists and, afterwards, for the session that held it or a caller whose session is unknown. A recorded decision is bound to a kind and a digest of what was ruled on |
| Import from the committed copy | OP-009 | Same |
| Export | OP-008 | n/a: a read into the spec folder |
| Read by the gate | OP-016, OP-023 | n/a for the caller. The gate accepts a bound decision only while its digest equals the content's now, and only for its own kind. Read only, apart from moving a worktree's legacy store into the shared one (`runtime/ticket_guard/decisions.py::_ensure_shared_store`) |
| Direct file write | OP-027 for the edit tools; none for the shell | In goal mode the edit hook denies edit-tool writes to the folder that holds the store. The hook does not see the shell: a shell write to those files is outside the guard |

The digest binds a decision to content. It does not show who wrote the record, and the store is not authenticated: nothing signs a line, and the gate cannot tell a record `guard decide` appended from one written into the file by other means. Two consequences follow.

- A record with neither a `kind` key nor a `digest` key is read as one an older guard wrote (`runtime/ticket_guard/decisions.py::legacy`). It clears a finding, a PR-feedback row or a Blocked ticket by id, whatever the row reads now, and the gate passes with a `warning:` line on stderr. A bound record stripped of both keys is read the same way, so stripping them undoes the binding. The warning is the only sign. An older record never clears a changed-assumption row.
- A digest is a sha256 of content anyone with the repository can read, so a caller who can write the store can also write a record whose digest matches.

Both need a write to the store outside `guard decide`, which is the Direct file write row above: denied to the edit tools in goal mode, and not seen when a shell command does it.

### Frozen test files

| Channel | Operations | Ownership rule holds? |
|---|---|---|
| Edit tools | OP-027, OP-028 | Yes: deny in goal mode, ask and record in attended mode. A later ticket may add lines to a file an earlier ticket froze; an edit that changes or removes a line of the recorded tests is denied or asked (`runtime/ticket_guard/hooks.py::lost_line`). The rule holds the recorded lines only: an added line that disables a recorded test (an early return, a second definition with the same name, quote marks around a test) is not caught by it. |
| Shell commands | none (PreToolUse fires on Bash, and the handler does not judge the call) | Not at write time; the GREEN digest and the tamper scan catch it afterwards (OP-005, OP-030, OP-012). For a file an earlier ticket froze, the scan raises `frozen-test-changed` when a recorded line was changed or removed. A commit a goal session makes from the shell is not gated either. A goal run is refused a fresh start of a ticket that already has its commit (OP-001). A commit made between two tickets is not checked by the tamper scan |
| Removing the marker | OP-003, OP-006 | From the session that runs the ticket in goal mode, a clear is refused until a commit since the ticket started carries its `Ticket:` trailer, and the refusal is recorded. The owner clears from another session or a terminal. `guard block` clears the marker as before. Hooks stand down once the marker is gone |
| Editing the guard's own files | OP-027 | In goal mode, yes for the edit tools: the hook denies writes to the worktree's `ticket-guard/` folder and to the shared one. Attended mode allows them. The hook does not see the shell: a shell write to those files is outside the guard |

Indirect leaks: none. Nothing here is hidden from a caller who can read the repository.

## Server-only and internal resources

The guard's folders under `.git`. In goal mode the edit hook denies edit-tool writes to them; otherwise they are written by the guard by convention, and file permissions are the user's own.

## Default rule

Allow. An operation refuses only for a reason of its own (no marker, a dirty tree, goal mode on a few commands). A subcommand added to `runtime/ticket_guard/cli.py::add_parser` is callable by everyone until its handler says otherwise.

## Gotchas for implementers

- The session that runs a ticket in goal mode cannot lift that mode through OP-001 or OP-003; the owner can, from another session or a terminal. A check that must outlast the marker reads the evidence, as the refusal of owner decisions does. These checks tell the session apart by the id in its environment, which is taken as given.
- The controls that do not depend on the marker live outside the guard: Claude Code's tool rules from `runtime/ticket_guard/batches.py::DENY`, and the launch command, which `guard launch` (OP-033) prints with those rules and the owner's `docs/GOAL_RUNS.md` describes.
- A new command that must be attended-only needs both a check in its handler and a pattern in the deny list. The existing two have both.

## Accuracy audit

- 2026-11-28, at 5a05808. The matrix has 30 rows, equal to the inventory. Each `deny` cell was traced to the function that raises: `runtime/ticket_guard/runs.py::active` (OP-004, OP-005), `runtime/ticket_guard/boundary.py::context` (OP-010 to OP-013, OP-017, OP-018), `runtime/ticket_guard/decisions.py::_refuse_goal` (OP-007, OP-009), `runtime/ticket_guard/cli.py::cmd_marker_status` (OP-002), `runtime/ticket_guard/marker.py::start` (OP-001). The model was checked against every read of `mode`, `session_id` and `branch` under `runtime/ticket_guard/`; no decision reads a role. Findings raised: F-007, F-008, F-009; F-006 gains OP-006 and OP-012 and the direct-edit channel.
- 2026-11-28, statuses updated by `intake:testing-authorization`: every cell that was unexamined is now tested (a passing row in `runtime/tests/test_intake_authorization.py`) or marked not tested with its reason. 43 cells are tested and 43 are not; the untested ones are the review, docs and spec commands that need inputs the harness does not build, the two that start `claude` or `gh`, and the allow branch of the commands that need a ticket's evidence.
- 2026-11-28, second pass. One fresh read-only agent derived the cells from a copy of `runtime/` and `plugin/hooks/` taken at a8be463, without this doc or the tracker. It returned 86 cells; 4 disagreed with the matrix (OP-006 and OP-026 in the `attended` and `goal` columns) and the code proved the agent right on all 4, so those cells were corrected. Three of its other reports were confirmed by running the guard in a throwaway repository and filed (F-007, F-008, F-009); four more share F-006's root cause and were added to it.
- 2026-12-03, at a5d98bc, after the merge with `main`. A partial pass: only the statements that the fixes for the intake findings changed were rewritten (the refusal of owner decisions, the RED rule, the hook's handling of unreadable state, and the channel rows for the guard's own files), each checked against the code or test named. The rest of the doc was not re-verified, so `verified:` still names the earlier commit.
- 2026-12-03, at 4025e2d, after a second merge with `main`. A partial pass again: the rows and notes on resuming and clearing a goal-mode marker follow 4025e2d, and shell writes to the guard's files are described as outside the guard, as 04ecca2 words it. Checked by running the shipped archive in a throwaway repository and against `runtime/tests/test_guard_marker.py`.
- 2026-12-07, at 606a0ea, ticket 512. A full pass by a read-only agent, whose report was checked against the code and the tests before each edit. The matrix has 31 rows, equal to the inventory and to the subcommands in `runtime/ticket_guard/cli.py::add_parser`, with OP-031 (`guard tally`) among them, and every `deny` cell traces to a function that raises. Changed: the count of checks that read the caller (three), the owner sentence, the places a command decides on the mode, the marker fields decisions read (five), a new primitive row for `runtime/ticket_guard/marker.py::refuse_goal_session`, the OP-005 statuses (its rows in `runtime/tests/test_intake_authorization.py` assert the refusal only), the OP-007 and OP-009 cells, the ticket folder in the OP-027 cell, two row notes, and two channel rows for the decisions store. Some of these passages were edited by hand after the first audit and are corrected like any other claim. 42 cells are now marked tested and 47 not. Findings raised: none.
- 2026-12-07, second pass. One fresh read-only agent derived the cells from a copy of `runtime/` and `plugin/hooks/` taken at 606a0ea, with the inventory, the principal columns and the invariants and without this doc or the tracker; the copy was deleted afterwards. Second pass: 89 cells derived, 4 disagreements, 4 matrix cells corrected, 18 other defects reported, 0 new findings. The four disagreements were the `anonymous` and `attended` cells of OP-007 and OP-009, and `runtime/ticket_guard/decisions.py::_refuse_goal` proved the agent right on all four. They were settled by reading the code and `runtime/tests/test_guard_decisions.py`; the running guard was not probed. The 18 other reports were not probed or filed in this pass, because the run that made it may not open new issues; they wait for the owner.
- 2026-12-07, at 26119c9, ticket 524. A partial pass: the row for OP-032 (`guard plan-check`) was added. It has no mode check and writes nothing, and its anonymous cell is tested by the `OP-032-anonymous` case of `runtime/tests/test_intake_authorization.py::test_access_matrix`. Nothing else in the matrix was re-checked.
- 2026-12-07, at 3c1d7c0, ticket 528. A partial pass: the row for OP-034 (`guard test-files`) was added. Its `--set` refusal in goal mode is tested by `runtime/tests/test_guard_test_files.py::test_set_refuses_while_a_goal_mode_marker_exists`; the refusal reads the marker, so between the tickets of a goal run nothing in the guard stops `--set`. OP-033 is held for `guard launch` (ticket 531, blocked in the plan-checks run) and has no row yet. Nothing else in the matrix was re-checked.
- 2026-12-07, at 828cb62, ticket 531. A partial pass: the row for OP-033 (`guard launch`) was added, so the matrix has 34 rows and no gap in the ids. The command has no mode check, writes nothing and starts no program; `runtime/tests/test_guard_batches.py` tests what it prints, and no row of `runtime/tests/test_intake_authorization.py::test_access_matrix` covers it. Nothing else in the matrix was re-checked.
- 2026-12-08, ticket current-state-and-drift-rv-13, on the working tree after 595001e. A partial pass over owner decisions: the fields OP-007 writes, a new row note on what OP-007 needs, two rows of the Owner decisions channel table and the paragraph under it on the unauthenticated store. Read against `runtime/ticket_guard/decisions.py::decide`, `runtime/ticket_guard/decisions.py::standing`, `runtime/ticket_guard/decisions.py::legacy` and `runtime/ticket_guard/review.py::gate`, and against `runtime/tests/test_guard_review.py::test_a_bound_record_stripped_of_kind_and_digest_counts_as_an_older_one_and_the_gate_warns` and `runtime/tests/test_guard_review.py::test_a_decision_an_older_guard_recorded_never_clears_a_changed_assumption_row`. The statement that a matching digest can be written by hand is read from the code (`runtime/ticket_guard/decisions.py::digest` uses no secret); no test covers it. No matrix cell changed status. The rest of the doc was not re-verified, so `verified:` still names the earlier commit.
