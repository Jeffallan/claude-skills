---
command: intake:document-authorization
verified: 57c998f5
sources: [runtime/rubric/cli.py, runtime/rubric/batches.py, runtime/rubric/decisions.py, runtime/rubric/observations.py, runtime/rubric/tracker.py, runtime/rubric/actions.py]
related: [architecture/api-reference.md, domain/user-model.md, domain/features.md, security/security.md, architecture/data-model.md, system-description.md]
---
# Authorization and Access Control

Who may run which rubric operation. Every caller is a local process with the user's own rights. Since v0.6.0 removed the ticket guard, its marker and its hooks, rubric makes no access decision of its own: no handler reads a mode, a session or a marker to refuse a caller. The one access control left sits outside rubric, in the deny rules a goal launch hands to Claude Code.

The authorization model is **tool rules on the goal session**. `rubric launch` prints, `rubric run-batches` passes, and `rubric next` puts in each goal action's `args` the `--disallowedTools` rules that Claude Code enforces on the headless session (`runtime/rubric/batches.py::claude_args`, `runtime/rubric/actions.py::_spec_actions`). A session started any other way has none of them.

> There is no role-based access control: no roles, no accounts, no ownership of objects by a user, no admin tier. Nobody authenticates. Where the workflow's documents say "the owner", the code means "a caller whose session was not started with the goal deny rules".

**Sources of truth (read these if this doc and the code disagree):**
- `runtime/rubric/batches.py::DENY`: the fixed tool rules for every goal session.
- `runtime/rubric/batches.py::_edit_denies`: the repo-relative edit rule on `text.ticketsDir` (the decision-store rule was dropped in launcher-interface, #593).
- `runtime/rubric/batches.py::claude_args`: how those and `goal.deny` reach the `claude` process.
- `runtime/rubric/tracker.py::read` and `runtime/rubric/actions.py::build`: the settings OP-051 and OP-052 read as committed at HEAD, which an uncommitted edit by a goal session cannot change.

> Related: the [operation inventory](../architecture/api-reference.md#operations), the [blocking states](../domain/user-model.md#blocking-states), the [security mechanisms](./security.md) and the [data model](../architecture/data-model.md).

## Identity model

There is no principal. `rubric decide` records the session id `--session` or the environment gives it (`runtime/rubric/decisions.py::caller_sessions`) and compares it with nothing. No operation reads the operating-system user, an environment credential or a token.

## Authorization primitives

| Helper / primitive | Definition | Meaning |
|---|---|---|
| Goal deny rules | `runtime/rubric/batches.py::DENY` | Claude Code refuses the goal session these tools: `AskUserQuestion`, pushes, tags, history rewrites, `git config` (which would move the recorded `specBase` review base), pull request, issue, release and project writes, `gh api` calls with a method or field flag, `ScheduleWakeup`, `CronCreate`, `RemoteTrigger`, and every call form of `decide` and `decisions import` (the archive path, the `rubric` and `guard` shell functions, `python -m rubric`) |
| Goal edit rules | `runtime/rubric/batches.py::_edit_denies` | Claude Code refuses the goal session's edit tools under `text.ticketsDir` when it is set, as the repo-relative rule `Edit(./<folder>/**)`. The rule resolves against the folder `claude` starts in: `rubric launch` prefixes its command with a `cd` to the checkout root (`runtime/rubric/batches.py::CD_TOP`) and `rubric run-batches` starts `claude` there (`runtime/rubric/batches.py::_claude`). `runtime/rubric/batches.py::tickets_dir` refuses a value the rule can't hold: not text, a pattern character, an absolute path, a `..` part, or the root itself. No rule covers the decision store any more |
| Owner's own rules | `goal.deny` and `goal.allow` in `.claude/workflow-config.json`, read by `runtime/rubric/batches.py::_strings` | Added to the deny and allow flags as written. `rubric launch` and `rubric run-batches` read them from the working tree; `rubric next` reads them, and `text.ticketsDir`, as committed at HEAD |

## Principals

The intake default columns (`authenticated`, `owner`, roles, blocking states) have nothing to stand on here. The columns below are the one distinction left.

| Column | Who | Credentials held |
|---|---|---|
| anonymous | any caller, attended sessions and terminals included; every caller is anonymous in the usual sense | none |
| goal session | a Claude Code session started by `rubric launch`'s command or by `rubric run-batches`, with the goal deny rules | none |

## Access invariants

| Id | Invariant | Source |
|---|---|---|
| INV-1 | Anonymous changes nothing, apart from operations listed as public | intake default |
| INV-2 | A blocking state allows no operation | intake default; no blocking state exists |
| INV-3 | A non-owner neither reads nor changes the object | intake default; no object has an owner |
| INV-4 | No principal raises its own privilege or writes its own role, state or ownership fields | intake default |
| INV-5 | The server refuses whatever the UI hides | intake default; no UI exists |
| INV-6 | Every state transition has a named actor allowed to make it | intake default |
| INV-9, INV-11, INV-12 | The project's invariants; INV-7, INV-8 and INV-10 went with the guard | [features.md](../domain/features.md#project-invariants) |

Deviations with intent evidence:

| Invariant | Operations | Principal | Intent evidence |
|---|---|---|---|
| INV-1 | every operation | anonymous | rubric is a local tool run with the user's rights: `plugin/README.md` ("What the plugin reads, writes and runs") describes what it writes under `.git/`. A caller with a shell in the repository can already change every file rubric changes |

F-006 (owner decisions in a goal run) was fixed in the guard; since v0.6.0 its fix rests on the deny rules alone, which the [tracker](../intake-findings.md) records.

## Access matrix

Rows: the 24 operations of the [inventory](../architecture/api-reference.md#operations). Cells: expected outcome, then status. `deny 1` means the command exits 1 with the refusal on stderr; `denied` means Claude Code refuses the tool call before rubric runs.

| Op | anonymous | goal session | Fields written | List scope |
|----|-----------|--------------|----------------|------------|
| OP-007 | allow, for a call that names `--spec` and an id the spec holds [t] (`runtime/tests/test_rubric_moved_guard_commands.py::test_decide_writes_the_store_records`) | denied in every call form [t] (`runtime/tests/test_rubric_moved_guard_commands.py::test_deny_set_blocks_every_rubric_decide_form`) | a decision: `row`, `status`, `spec`, `session_id`, `session_source`, `at`, `kind`, `digest`, `round`, `removed` | none |
| OP-008 | allow [t] (`runtime/tests/test_rubric_moved_guard_commands.py::test_decisions_export_out_leaves_the_committed_file`) | allow: no rule denies export [t] (the same deny-set test asserts it) | `<spec>/review/decisions.jsonl`, or the `--out` path | records of the spec named |
| OP-009 | allow [t] (`runtime/tests/test_intake_authorization.py::test_OP_009_anonymous_and_attended_import_what_was_exported`) | denied in every call form [t] (the same deny-set test) | decisions, each with `imported_from` | none |
| OP-014 | allow [t] (`runtime/tests/test_rubric_moved_guard_commands.py::test_metrics_exits_three_when_no_tool_ran`) | allow [n: no session check] | `review/metrics.md` | the files the branch changed |
| OP-025 | allow [n: starts an external program (claude)] | allow [n: starts an external program (claude)] | starts sessions; commits the plan's Blocked rows | none |
| OP-031 | allow [t] (`runtime/tests/test_guard_tally.py::test_prints_totals_for_a_complete_table`) | allow [n: no session check] | none | the one file named |
| OP-032 | allow [t] (`runtime/tests/test_rubric_moved_guard_commands.py::test_plan_check_needs_no_proved_line`) | allow [n: no session check] | none | the spec's plan and goal prompt |
| OP-033 | allow [t] (`runtime/tests/test_rubric_goal_write_denies.py::test_goal_launch_denies_edits_to_the_ticket_files`) | allow [n: no session check; prints a command and starts nothing] | none | the spec's plan and goal prompt |
| OP-035 | allow [t] | allow [n: no session check] | none: tool reports go to temporary folders outside the repository | the repository at HEAD and at `--base`, read through throwaway worktrees |
| OP-036 | allow [t] | allow [n: no session check] | none | the docs root |
| OP-037 | allow [t] | allow [n: no session check] | none | the docs root and the code its docs cite |
| OP-038 | allow [t] | allow [n: no session check] | `docs/current-state.json`, unless `--check` | the system description |
| OP-039 | allow [t] | allow [n: no session check] | none | every spec branch's plan |
| OP-040 | allow [t] | allow [n: no session check] | `<specsRoot>/INDEX.md`, unless `--check` | every spec overview |
| OP-041 | allow; a leftover `marker.json` refuses nothing [t] (`runtime/tests/test_rubric_test_patterns_key.py::test_block_ignores_a_leftover_marker`) | allow [n: no session check] | `<git-dir>/rubric/blocked/<ticket>.patch` and its untracked-files tarball; the plan's Blocked row and Open questions row, committed | the ticket's plan and the work since HEAD |
| OP-043 | allow [t] (`runtime/tests/test_rubric_cache_lru.py::test_rubric_cached_replays_a_hit_and_reruns_on_a_code_change_or_no_cache`) | allow [n: no session check] | `<git common dir>/rubric/cache/<sha256>.json`: the command's stdout, stderr, exit code and time, keyed by the working tree's code, the argv, the folder it runs from and the rubric build; evicts the least recently used entries (`runtime/rubric/gitutil.py::kept`) | the tracked files as they are on disk, for the key |
| OP-044 | allow [t] (`runtime/tests/test_rubric_intake_gate.py::test_hard_stops_exit_four`) | allow [n: no session check] | the suite's entry in `<git common dir>/rubric/cache/`, shared with OP-043 (`runtime/rubric/gitutil.py::cached_run`); nothing else | the checklist's `Check:` notes, the restricted file's git status (never its contents), the manifests at the start SHA |
| OP-046 | allow [t] (`runtime/tests/test_rubric_observations.py::test_valid_observations_pass`) | allow [n: no session check] | none | every observation file under `docs/intake-observations/`, or the one slug named, and the intake docs' citations |
| OP-047 | allow [t] (`runtime/tests/test_rubric_observations.py::test_complete_verdicts_pass`) | allow [n: no session check] | none | the observation files and every verdict file |
| OP-048 | allow [t] (`runtime/tests/test_rubric_observations.py::test_file_writes_the_tracker_ids_debt_and_gotchas`) | allow [n: no session check] | `docs/intake-findings.md` (Findings blocks, Summary rows, Open questions rows), `ids.json` and `debt.md` under `docs/intake-observations/`, and each intake doc's text between its Gotchas markers | every observation and verdict file |
| OP-049 | allow [t] (`runtime/tests/test_rubric_observations.py::test_routes_send_each_defect_to_its_item`) | allow [n: no session check] | `docs/intake-observations/routes.json` | every observation and verdict file |
| OP-050 | allow [t] (`runtime/tests/test_rubric_observations.py::test_a_confirming_result_confirms_and_names_the_test`) | allow [n: no session check] | the `Tests:` line of a finding in `docs/intake-findings.md`, a verdict's `confidence`, and `docs/intake-observations/readjudicate.json` | `routes.json` and each testing item's `results/<item>.json` |
| OP-051 | allow [t] (`runtime/tests/test_rubric_tickets_config_at_head.py::test_jira_site_comes_from_head_not_the_working_tree`) | allow [n: no session check; no deny rule names it; reads the tracker keys as committed at HEAD, so a goal session's uncommitted config edit cannot redirect the credential (`runtime/tests/test_rubric_tickets_config_at_head.py::test_tracker_comes_from_head_not_the_working_tree`)] | none: prints the snapshot to stdout | the configured tracker's open tickets and groups in the repository's scope, with the tracker keys as committed at HEAD and the credentials from the caller's environment |
| OP-052 | allow [t] (`runtime/tests/test_rubric_next_at_head.py::test_an_uncommitted_specs_root_leaves_next_unchanged`) | allow [n: no session check; no deny rule names it; prints actions and starts nothing; reads `specsRoot`, the docs root, `goal.*` and the current state as committed at HEAD (`runtime/tests/test_rubric_next_at_head.py::test_intake_follows_the_committed_current_state`)] | none: prints the action list to stdout | every spec's plan and goal prompt on its spec branch or the default branch, and the `--tickets` file when given |

Row notes:

- OP-007's `allow` cell holds for a call that names the spec and an id the spec holds on one row of one kind, or a PR-feedback id with `--round` when several rounds hold it; any other ruling is `deny 1`, whoever makes it (`runtime/rubric/decisions.py::decide`). A `revoke` needs only the spec and, for a PR-feedback id several rounds hold, the round.
- The goal-session cells hold only for a session started with the deny rules. A goal prompt run in a session started by hand gets the anonymous column.
- OP-046 to OP-050 refuse nobody and read no session: a goal session may run them, and OP-048 and OP-050 rewrite the tracker's finding blocks and the verdict files whoever calls them (`runtime/rubric/observations.py::file`, `runtime/rubric/observations.py::test_results`).
- OP-051 and OP-052 refuse nobody and read no session. Neither writes a file; a goal session that edits `.claude/workflow-config.json` without committing changes neither one's output (`runtime/rubric/tracker.py`, `runtime/rubric/actions.py::build`). OP-052's goal and goal-batch actions carry the goal deny rules in `args`, and no action names the folder to start `claude` in, so the `text.ticketsDir` rule matches only for a caller that starts the session at the checkout root (`runtime/rubric/actions.py::_action`).
- OP-039 warns on stderr when this worktree's git directory still holds a v0.5.4 `marker.json` (`runtime/tests/test_rubric_marker_warning.py::test_spec_status_warns_about_a_leftover_marker`); the warning refuses nothing.

## Channels per protected object

### Owner decisions (`decisions.jsonl`)

| Channel | Operations | Ownership rule holds? |
|---|---|---|
| Record | OP-007 | For a goal session only: the deny rules refuse every call form. Any other session may record. A recorded decision is bound to a kind and a digest of what was ruled on |
| Import from the committed copy | OP-009 | Same |
| Export | OP-008 | n/a: a read of the store, written into the spec folder or the `--out` path |
| Direct file write | none for the edit tools in a goal session; none for the shell | Not denied. The edit rule on the store went in launcher-interface (#593), since no check reads the store (`runtime/tests/test_rubric_goal_write_denies.py::test_deny_rules_are_repo_relative_and_name_no_store`); a goal session's edit tools and its shell can both write `decisions.jsonl` |

The digest binds a decision to content. It does not show who wrote the record, and the store is not authenticated: nothing signs a line. Since v0.6.0 no rubric check reads the store to decide anything; `spec:review` shows the exported records to the owner, flag-only, so a forged record misleads a reader and gates nothing.

### Ticket files of the text tracker

| Channel | Operations | Ownership rule holds? |
|---|---|---|
| Edit tools in a goal session | none | Denied under `text.ticketsDir` when that key is set, for a session started at the checkout root (`runtime/rubric/batches.py::_edit_denies`) |
| Shell commands | none | Not denied |

Frozen test files are no longer a protected object: the hooks and the evidence that froze them went with the guard. `rubric check` judges test changes after the run.

Indirect leaks: none. Nothing here is hidden from a caller who can read the repository.

## Server-only and internal resources

The `ticket-guard` and `rubric` folders under `.git`. No tool rule covers either since #593; file permissions are the user's own.

## Default rule

Allow. An operation refuses only for a reason of its own (a missing input, an unknown id, a dirty tree for the plan commit). A subcommand added to `runtime/rubric/cli.py::add_parser` is callable by everyone, a goal session included, until a rule in `runtime/rubric/batches.py::DENY` names it.

## Gotchas for implementers

- A new command that must be attended-only needs a pattern in `runtime/rubric/batches.py::DENY` for every call form, and the same in the ask rules the commands share; no handler check backs it up any more.
- The deny rules match command text. A call form no pattern covers runs in a goal session.
- A goal run the owner starts by pasting the goal prompt into an ordinary session has no deny rules at all.

## Accuracy audit

- 2026-11-28, at 5a05808. The matrix has 30 rows, equal to the inventory. Each `deny` cell was traced to the function that raises: `active` of the guard's runs module (OP-004, OP-005), `context` of the guard's boundary module (OP-010 to OP-013, OP-017, OP-018), the goal-run refusal of the guard's decisions module (OP-007, OP-009), the marker status handler of the guard's cli module (OP-002), `start` of the guard's marker module (OP-001). The model was checked against every read of `mode`, `session_id` and `branch` under `runtime/ticket_guard/`; no decision reads a role. Findings raised: F-007, F-008, F-009; F-006 gains OP-006 and OP-012 and the direct-edit channel.
- 2026-11-28, statuses updated by `intake:testing-authorization`: every cell that was unexamined is now tested (a passing row in `runtime/tests/test_intake_authorization.py`) or marked not tested with its reason. 43 cells are tested and 43 are not; the untested ones are the review, docs and spec commands that need inputs the harness does not build, the two that start `claude` or `gh`, and the allow branch of the commands that need a ticket's evidence.
- 2026-11-28, second pass. One fresh read-only agent derived the cells from a copy of `runtime/` and `plugin/hooks/` taken at a8be463, without this doc or the tracker. It returned 86 cells; 4 disagreed with the matrix (OP-006 and OP-026 in the `attended` and `goal` columns) and the code proved the agent right on all 4, so those cells were corrected. Three of its other reports were confirmed by running the guard in a throwaway repository and filed (F-007, F-008, F-009); four more share F-006's root cause and were added to it.
- 2026-12-03, at a5d98bc, after the merge with `main`. A partial pass: only the statements that the fixes for the intake findings changed were rewritten (the refusal of owner decisions, the RED rule, the hook's handling of unreadable state, and the channel rows for the guard's own files), each checked against the code or test named. The rest of the doc was not re-verified, so `verified:` still names the earlier commit.
- 2026-12-03, at 4025e2d, after a second merge with `main`. A partial pass again: the rows and notes on resuming and clearing a goal-mode marker follow 4025e2d, and shell writes to the guard's files are described as outside the guard, as 04ecca2 words it. Checked by running the shipped archive in a throwaway repository and against the marker tests v0.6.0 removed.
- 2026-12-07, at 606a0ea, ticket 512. A full pass by a read-only agent, whose report was checked against the code and the tests before each edit. The matrix has 31 rows, equal to the inventory and to the subcommands in `add_parser` of the guard's cli module, with OP-031 (`guard tally`) among them, and every `deny` cell traces to a function that raises. Changed: the count of checks that read the caller (three), the owner sentence, the places a command decides on the mode, the marker fields decisions read (five), a new primitive row for the goal-session refusal of the guard's marker module, the OP-005 statuses (its rows in `runtime/tests/test_intake_authorization.py` assert the refusal only), the OP-007 and OP-009 cells, the ticket folder in the OP-027 cell, two row notes, and two channel rows for the decisions store. Some of these passages were edited by hand after the first audit and are corrected like any other claim. 42 cells are now marked tested and 47 not. Findings raised: none.
- 2026-12-07, second pass. One fresh read-only agent derived the cells from a copy of `runtime/` and `plugin/hooks/` taken at 606a0ea, with the inventory, the principal columns and the invariants and without this doc or the tracker; the copy was deleted afterwards. Second pass: 89 cells derived, 4 disagreements, 4 matrix cells corrected, 18 other defects reported, 0 new findings. The four disagreements were the `anonymous` and `attended` cells of OP-007 and OP-009, and the goal-run refusal of the guard's decisions module proved the agent right on all four. They were settled by reading the code and `runtime/tests/test_guard_decisions.py`; the running guard was not probed. The 18 other reports were not probed or filed in this pass, because the run that made it may not open new issues; they wait for the owner.
- 2026-12-07, at 26119c9, ticket 524. A partial pass: the row for OP-032 (`guard plan-check`) was added. It has no mode check and writes nothing, and its anonymous cell is tested by the `OP-032-anonymous` case of its access-matrix test, which v0.6.0 removed of `runtime/tests/test_intake_authorization.py`. Nothing else in the matrix was re-checked.
- 2026-12-07, at 3c1d7c0, ticket 528. A partial pass: the row for OP-034 (`guard test-files`) was added. Its `--set` refusal in goal mode is tested by a test v0.6.0 removed of the test-files tests v0.6.0 removed; the refusal reads the marker, so between the tickets of a goal run nothing in the guard stops `--set`. OP-033 is held for `guard launch` (ticket 531, blocked in the plan-checks run) and has no row yet. Nothing else in the matrix was re-checked.
- 2026-12-07, at 828cb62, ticket 531. A partial pass: the row for OP-033 (`guard launch`) was added, so the matrix has 34 rows and no gap in the ids. The command has no mode check, writes nothing and starts no program; `runtime/tests/test_guard_batches.py` tests what it prints, and no row of its access-matrix test, which v0.6.0 removed of `runtime/tests/test_intake_authorization.py` covers it. Nothing else in the matrix was re-checked.
- 2026-12-08, ticket current-state-and-drift-rv-13, on the working tree after 595001e. A partial pass over owner decisions: the fields OP-007 writes, a new row note on what OP-007 needs, two rows of the Owner decisions channel table and the paragraph under it on the unauthenticated store. Read against `decide` of the guard's decisions module, `standing` of the guard's decisions module, `legacy` of the guard's decisions module and `gate` of the guard's review module, and against a test v0.6.0 removed of `runtime/tests/test_guard_review.py` and a test v0.6.0 removed of `runtime/tests/test_guard_review.py`. The statement that a matching digest can be written by hand is read from the code (`digest` of the guard's decisions module uses no secret); no test covers it. No matrix cell changed status. The rest of the doc was not re-verified, so `verified:` still names the earlier commit.
- 2026-12-11, spec rubric-review-flow, on the working tree after acc4f10. A partial pass: the row for OP-043 (`rubric cached`) was added after OP-041, so the matrix runs to OP-043. The command has no mode check and reads no marker (`runtime/rubric/cli.py::cmd_cached`); what it writes was read against `runtime/rubric/gitutil.py::kept` and `runtime/rubric/gitutil.py::_evict`. Its anonymous cell is tested by `runtime/tests/test_rubric_cache_lru.py::test_rubric_cached_replays_a_hit_and_reruns_on_a_code_change_or_no_cache`, which runs with no marker. Nothing else in the matrix was re-checked, so `verified:` still names the earlier commit.
- 2026-12-12, spec guard-removal, on the working tree after 3771aa3. The marker-based model went with the ticket guard: the attended, goal, claiming-session and other-session columns, the marker primitives, the EVENT rows and the frozen-test channels were removed, and the matrix was rebuilt with two columns over the 18 operations of the inventory. Each goal-session cell was read against `runtime/rubric/batches.py::DENY`, `runtime/rubric/batches.py::_edit_denies` and `runtime/rubric/batches.py::claude_args`; `runtime/rubric/` was searched for reads of a mode, a session or the marker and has none that refuses a caller. The `[t]` cells name the test that covers them. The OP-035 to OP-040, OP-043 and OP-044 cells were carried over from the earlier matrix.
- 2026-12-18, on `release/v0.6.2-prep`. A partial pass for the removal of the `guard` shim: the OP-045 row and its source-of-truth line went with `runtime/ticket_guard/`, so the matrix has 17 rows, equal to the inventory. The OP-007 test citation follows the renamed `runtime/tests/test_rubric_moved_guard_commands.py::test_decide_writes_the_store_records`. Nothing else in the matrix was re-checked.
- 2026-12-18, at 87782b6, a rerun of `intake:document-authorization` after `rubric docs-drift` listed the doc as edited outside the workflow (v0.6.0's release and the removal of the `guard` shim). A full pass: the model, the primitives, every matrix cell and every channel were read against `runtime/rubric/batches.py::DENY`, `runtime/rubric/batches.py::_edit_denies`, `runtime/rubric/batches.py::claude_args` and the handlers in `runtime/rubric/` at 87782b6, and the hand edits since 3c1d7c0 were kept where the code bears them out. The inventory now has 22 operations, so rows for OP-046 to OP-050, the intake observation commands, were added and the matrix has 22 rows. None of the five reads a session, a mode or a marker, and no deny rule names them (`runtime/rubric/cli.py::_add_observations`); each anonymous cell names the test in `runtime/tests/test_rubric_observations.py` that runs it. The deny-rules primitive gained `AskUserQuestion` and the `gh api` write rules, which `runtime/rubric/batches.py::DENY` holds and the row left out. No cell changed outcome. Observations: none recorded, since this repository has no `docs/intake-observations/` folder; the Gotchas section keeps its hand-written bullets and has no markers.
- 2026-12-19, ticket launcher-interface-rv-8, on the working tree after 538962ca. A partial pass: rows for OP-051 `rubric tickets` and OP-052 `rubric next` were added after OP-050, so the matrix has 24 rows, equal to the inventory in `../architecture/api-reference.md`. Both handlers (`runtime/rubric/cli.py::cmd_tickets`, `runtime/rubric/cli.py::cmd_next`) only print JSON, read no session, mode or marker, and no rule in `runtime/rubric/batches.py::DENY` names them. Their HEAD reads were read against `runtime/rubric/tracker.py` and `runtime/rubric/actions.py::build` and cite the rv-6 and rv-7 tests. `tracker.py` and `actions.py` joined `sources:` and the source-of-truth list. Nothing else in the matrix was re-checked, so `verified:` still names the earlier commit.
- 2026-12-19, at 57c998f5, a rerun of `intake:document-authorization` after `rubric docs-drift` listed `runtime/rubric/batches.py::claude_args`, `runtime/rubric/batches.py::DENY`, `runtime/rubric/batches.py::_edit_denies`, `runtime/rubric/batches.py::_strings`, `runtime/rubric/tracker.py::read`, `runtime/rubric/actions.py::build`, `runtime/rubric/cli.py::add_parser`, `runtime/rubric/cli.py::cmd_tickets`, `runtime/rubric/cli.py::cmd_next` and three tests as changed, and the doc as edited outside the workflow. Rechecked: the model, every primitive, every matrix cell, the channels, the server-only section and the default rule, against `runtime/rubric/batches.py` and `runtime/rubric/actions.py` at 57c998f5. Changed: the model now names `rubric next` as the third way the deny rules reach a session; the goal edit rules primitive drops the `ticket-guard` store rule, which #593 removed, and gives the repo-relative ticket rule and what `tickets_dir` refuses; the owner's-rules primitive says where each command reads `goal.deny` and `goal.allow`; the OP-051 and OP-052 row note adds that `next`'s goal actions name no start folder; the direct-write channel of the owner decisions is now not denied; the ticket-files channel holds for a session started at the checkout root; the server-only section no longer claims an edit rule on `ticket-guard`. The source-of-truth line on `_edit_denies`, a hand edit, already said the store rule was dropped and was kept. The matrix still has 24 rows, equal to the inventory; `git config` in `runtime/rubric/batches.py::DENY` was already in the primitive row. No cell changed outcome. Observations: none recorded, as before.
- 2026-12-20, for #621, on `fix/tickets-exit-2`. A partial pass: `runtime/rubric/cli.py::cmd_tickets` now turns a failed tracker read into exit 2, so `rubric tickets` exits 0 or 2 and leaves 1 for a crash. Read the OP-051 row and the audit lines that cite `cmd_tickets` and the HEAD-read tests: they state no exit code, and the exit code changes no access rule, so nothing changed.
