# Plan checks

**Spec:** plan-checks
**Discovery:** none
**After:** current-state-and-drift
**Feature areas:** ticket-guard, workflow-commands, planning
**Status:** Approved 2026-12-07
**Branch:** spec/plan-checks, base spec/current-state-and-drift at a2311df
**Created:** 2026-12-07

---

## Readiness

Every ticket the tracker groups under this spec, checked against the code before planning.

| Ticket | Readiness | Evidence or question |
|--------|-----------|----------------------|
| 524 | Ready | `plan.py` parses the two tables and has no section parser or check; no `plan-check` command exists in `cli.py::add_parser` |
| 525 | Ready | Dependencies are written twice, in each section's `Depends on:` line and in the Execution Order table, and nothing compares them or the order |
| 526 | Ready | The nine sections of the last plan name their test file in five different ways. A separate `RED files:` line makes it readable |
| 527 | Ready | Owner decision 2026-12-07: the check validates the goal prompt against the plan, and the batch kickoff line the guard generates says a check needing a ticket outside the batch counts as skipped |
| 528 | Ready | Owner decision 2026-12-07: `spec:create` shows the matched files whenever `guard.testPatterns` is unset, and confirming writes the patterns to the config |
| 529 | Ready | Owner decision 2026-12-07: the guard records a duration on every run; `runs.py::execute` records only `started_at` today |
| 530 | Ready | Owner decision 2026-12-07: a planning agent may write inside its own temporary worktree, shows the planned test failing and then passing, and discards the worktree |
| 531 | Ready | `batches.py::claude_args` and `kickoff` build the flags and the batch line; the whole-spec line exists only as prose in `launch.md` |
| 532 | Ready | `runs.py::red` accepts any non-zero exit that is not a failure to start; nothing lists which tests failed |

Only Ready tickets enter the plan and the goal prompt. Already done tickets are closed by `spec:complete`.

## 1. Purpose

The first spec this repository ran through its own workflow needed four goal runs, and every ticket that was blocked traced back to something a script could have caught while the plan was being written: a failing check in a file the guard does not treat as a test, a planned test that could never pass, command files the guard mistook for tests, a goal prompt a batch could not finish, and verify commands that took four minutes each time. This spec adds those checks to planning, so a plan that would block a run is refused before the run starts.

## 2. Scope

**In:**
- 524: `guard plan-check <spec>` refuses a plan whose sections lack a required line or name a skill that does not exist, and `spec:create` runs it before the plan commit
- 526: the plan gains a `RED files:` line, and `plan-check` refuses a failing check in a file the guard's test patterns do not match
- 525: `plan-check` refuses an execution order that breaks a dependency, a dependency on a ticket outside the plan, and a cycle
- 527: `plan-check` refuses a goal prompt that lists a ticket the plan does not have as Pending, and the batch kickoff line treats a check that needs a ticket outside the batch as skipped
- 531: `guard launch <spec>` prints the launch command, whole spec or next batch, from the same flags `guard run-batches` uses
- 532: `guard run red` refuses a failing run in which a test the ticket did not add or change is among the failures
- 528: a guard command lists the files the test patterns match, and `spec:create` shows it and asks while `guard.testPatterns` is unset
- 529: the guard records how long each run took, and `spec:create` warns when the verify commands are slow
- 530: `spec:create` has each planning agent prove its test fails and then passes, in a temporary worktree

**Out:**
- Checks made while a run executes: one commit per ticket, acceptance criteria as commands, a computed "run finished". They belong to a later spec, `run-evidence`
- Triage, goal-prompt wording and documentation gaps the first run found. They belong to `workflow-friction`
- Running tickets in parallel lanes (issue 519)
- Speeding up `scripts/test-eval-intake.sh`. This spec only measures and warns
- Parsing failed-test lists for runners other than pytest and unittest. For any other output, 532 records that the check was not made

## 3. Success criteria

- `guard plan-check` exits 0 on a plan no run has started, and exits 1 on a copy with any one defect this spec names
- On a plan whose tickets have finished, `guard plan-check` reports each settled ticket the goal prompt still lists
- `guard launch plan-checks` prints a command with the same flags as `guard run-batches` passes
- `make guard-check`, `make validate` and `make test` pass on the spec branch

## 4. Design

| Area | Decision |
|------|----------|
| One command, four checks | 524 builds the section parser and the `plan-check` command; 526, 525 and 527 each add one check to it. The parser reads sections outside code fences, since a plan quotes test code |
| Skill names (524) | The valid names are the folder names under the plugin's `skills/` folder, prefixed with the plugin name. The guard runs from an archive inside that plugin folder; tests run from source, so the command takes the skills folder as an option with the archive's sibling as its default. A `Skill:` line naming another plugin's skill is reported as a warning, not refused, because the guard cannot see other plugins |
| `RED files:` line (526) | A new line in each plan section listing repo paths, or `none` for a stand-in or refactor ticket. It joins 524's required lines when 526 lands |
| Batches (527) | One goal prompt serves every batch. The plan check compares the prompt's ticket list with the plan. The skip rule for out-of-batch checks goes in `batches.py::kickoff` and in the goal prompt template |
| Launch command (531) | `guard launch` composes `claude_args` with a kickoff line. The whole-spec line moves from `launch.md` prose into `batches.py`, and `launch.md` keeps a fenced example that `scripts/test-launch-command.sh` still parses |
| Failed tests (532) | Read from pytest `FAILED path::name` lines and unittest `FAIL: name (module.Class)` lines, with paths taken relative to the folder the command ran in. Any other output records "not checked" and is accepted as today. The refusals `red` already makes stay: a collection error, and output that names none of the changed test files |
| Test file list (528) | Tracked files only, grouped by folder with counts. `files.py::all_tests` also lists untracked files, so the lister filters them out or reads `git ls-files` itself. Shown while `guard.testPatterns` is unset; the owner's confirmation writes the patterns |
| Durations (529) | `runs.py::execute` records a duration in seconds on every run record. The limit is a config key with a default; the warning never blocks |
| Proving a pass (530) | A change to `spec:create` Step 4 and its Rules: planning agents may write only inside a temporary worktree they discard. The plan section records the failing and the passing result |
| Docs | Three tickets add a guard command, which moves the operation count in four docs from 31 to 34. Each of 524, 528 and 531 adds its own operation row and updates the count in its own commit |
| Order | One ticket at a time: 524, 526, 525, 527, 531, 532, 528, 529, 530. Eight of the nine rebuild `plugin/runtime/guard.pyz`, which conflicts if two build it together |
| Lessons applied to this plan | Every failing check lives in a file matched by `guard.testPatterns`. Every planner proves its test fails and passes. The per-ticket verify commands leave out the slow intake eval suite; `make test` runs once at the end |

## 5. Reuse

- Table parsing and plan path: `cells`, `_table_lines`, `status_rows`, `execution_order`, `plan_path` in `runtime/ticket_guard/plan.py`
- Test patterns: `test_matcher` and `all_tests` in `runtime/ticket_guard/files.py`
- Config and spec folder: `get` and `spec_dir` in `runtime/ticket_guard/settings.py`
- Settled states and launch flags: `SETTLED`, `_state`, `claude_args`, `DENY`, `kickoff` in `runtime/ticket_guard/batches.py`
- Refusals and exit codes: `cli.py::run` with `GuardError`
- Test fixtures: `git_repo`, `PLAN`, `guard_cli` in `runtime/tests/conftest.py`; `fake_claude` and `goal_prompt` in `test_guard_batches.py`; `started` and `_exits_1` in `test_guard_hooks.py`
- Shell assertions: `assert_contains` and `assert_not_contains` in `scripts/test-command-rules.sh`
- Sample input: the plan and goal prompt of `current-state-and-drift`

## 6. Debt in scope

- `plan.py::_table_lines` ignores code fences; 524's section parser handles them
- `plan.py::execution_order` raises on a short row; 525 turns that into a refusal that names the row
- The test fixture `conftest.py::PLAN` has no ticket sections; 524 adds them
- The kickoff text and deny set are written in both `launch.md` and `batches.py`; 531 leaves one source
- The last plan writes "None" and "none" and uses a non-numeric order value; 525 accepts both spellings and reads order by row position

## 7. Risks

- **The check refuses plans that ran fine** (medium likelihood, medium impact): the last spec's plan predates `RED files:`. Covered by the success criterion that runs the check on that plan with the lines added, and by keeping a missing line an error only for Pending tickets
- **Skill names cannot be resolved from the archive** (medium, medium): where the skills folder sits relative to the archive was inferred, not run. Covered by 524's test through the built archive and by the explicit option
- **`guard run red` starts refusing honest runs** (low, high): a parser that misreads output would block tickets. Covered by accepting any output it cannot parse and by tests on real pytest output
- **This spec changes the guard that runs it** (high, medium): as in the last spec. Covered by one ticket at a time, a rebuild in each guard ticket, and the full suite at the end
- **Docs touched by many tickets conflict** (high, low): `api-reference.md` is touched by all nine. Covered by one ticket at a time

## 8. Linked tickets

Group: issue 533, `plan-checks`. Tickets: 524, 525, 526, 527, 528, 529, 530, 531, 532.

## Completion report

Completed on 2026-12-08. 18 tickets are Done and none is Blocked. Each had its own commit on the spec's working branch, which the owner keeps; the release carries the work as one squashed commit, and the plan's Completion Status rows hold each ticket's evidence.

### What happened

- **The nine planned tickets** (2026-12-07, in goal runs): 524, 525, 526 and 527 built `guard plan-check`; 531 `guard launch`; 532 the refusal of a RED in which an unrelated test fails; 528 `guard test-files` and the question `spec:create` asks while the test patterns are unset; 529 run durations and the slow-verify warning; 530 the proof that each planned test fails and then passes. 531 was blocked in the first run and done in a rerun.
- **Fix tickets rv-2 to rv-8** (2026-12-07 and 2026-12-08): the fixes the owner picked from the review and from the rechecks of those fixes. rv-3 made `plan-check` read every ticket the batch runner will run, and rv-5 refuses a broken goal setting and shows an unusual one before launch. rv-2, rv-4, rv-6, rv-7 and rv-8 all concern the failed-test check on RED, which ended as an allow-list: it runs for a plain pytest or unittest command and records every other run as `failed tests: not checked`.
- **rv-9 and rv-10** (2026-12-07, attended): four doc statements the owner ruled to correct at triage, and an empty `goal.deny` or `goal.allow` read as an empty list again, as released v0.5.4 read it.

### Deviations

- The failed-test check on RED was narrowed instead of widened after its fixes kept reopening. What it does not cover is in the Known limits of `docs/security/security.md`.
- The assumption the run changed (`plan-checks:R1`, the operation and subcommand counts while 531 was blocked) was accepted by the owner; 531 has since landed and the counts are the ones the plan assumed.
- The other open warnings of the review are `wontfix` by the owner's ruling, except the four rv-9 corrected.
- The review's working files are not in this folder. `review/` keeps the rollup, the docs waivers with their rulings, the docs verify table and the exported decisions; the plan's `red/` notes and the reviewers' files are kept by the owner outside the repository.

### Debt

- **Paid:** the five items of section 6.
- **Found:** `plan-check` reports a finished plan's goal prompt as out of step with the plan, and its fence reader handles plain three-backtick fences only. Both are in the plan's Proposed tracker changes.

### Follow-ups

The plan's Proposed tracker changes table lists 11 follow-ups; none is filed yet. The owner files them after the merge.

### Docs

`architecture/external-integrations.md`, `architecture/file-tree.md` and `intake-findings.md` cite symbols this spec changed and needed no change: the guard still starts `claude` in one place, the new subcommands follow the one-concern-per-module layout, and the deny rules the findings cite are unchanged. `flows/user-flow.md` and `operations/analytics-events.md` describe the docs site. Docs verify found 9 stale sentences; 8 were corrected and 1 declined, as `review/docs-verify.md` records.
