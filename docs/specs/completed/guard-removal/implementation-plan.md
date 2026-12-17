# Guard removal implementation plan

**Spec:** guard-removal
**Status:** Ready for the goal run

## Summary

| Metric | Value |
|--------|-------|
| **Tickets** | 11 |
| **Branch** | `spec/guard-removal` |
| **Verification** | `make guard-check`, `make validate`, `python3 plugin/runtime/rubric.pyz cached -- make guard-test`, `python3 plugin/runtime/rubric.pyz cached -- make scripts-test`, the `scripts/test-*.sh` loop from `.claude/workflow-config.json` `verify` |

Commands used below:

- **runtime test:** `cd runtime && PATH="$HOME/.cache/rubric-tools/bin:$PATH" PYTHONPATH=. uv run -q --no-project --with pytest python -m pytest tests/<file>.py -q -p no:cacheprovider`. Tests that call `conftest.py::rubric_cli` or `guard_cli` run the built `plugin/runtime/*.pyz`, so run `make guard` before GREEN.
- **scripts test:** `cd scripts && uv run -q --no-project --python 3.11 --with pytest python -m pytest tests/<file>.py -q -p no:cacheprovider`

Conventions settled at planning, binding on every ticket:

- **Base:** the review grades this spec's own commits, `--base b65d1ca`.
- **One copy:** `rubric` never imports `ticket_guard` (`rubric.pyz` bundles only `rubric`). Moved modules go with `git mv` plus edits; the old `ticket_guard/<module>.py` becomes `from rubric.<module> import *` until gr-5 deletes it. After a `git mv`, a throwaway restore needs `git restore --source=HEAD --staged --worktree -- .`.
- **Every runtime ticket** rebuilds and commits both `plugin/runtime/rubric.pyz` and `plugin/runtime/guard.pyz` (`make guard`, then `make guard-check`).
- **Allow entries** are written the way `rubric check --allow` matches them: relative to the suite folder (`tests/<file>.py::<name>`), never prefixed with `runtime/` or `scripts/`.
- **Proved drafts:** each ticket's proved RED test is kept in the owner's notes (`rubric-review-specs/guard-removal/red-proofs-2026-12-11/`) (`gr-<n>.md` and the test files beside it). Start from it; the plan text wins where they differ.
- **Each ticket updates the shell-suite lines its own text change breaks**, and only those.

---

## Completion Status

| Ticket | Status | Completed Date | Notes |
|--------|--------|----------------|-------|
| gr-8 | Done | 2026-12-11 | RED `cd scripts && uv run -q --no-project --python 3.11 --with pytest python -m pytest tests/test_eval_shared_helpers.py -q -p no:cacheprovider` exit 1 (1 of 1 failed; controls: none); GREEN same command exit 0; three final-message-evidence cases ported after RED |
| gr-1 | Done | 2026-12-11 | RED runtime test command with `tests/test_rubric_moved_guard_commands.py tests/test_rubric_prior_rulings.py` exit 1 (7 of 7 failed; controls: none); GREEN same exit 0; AC1 pinned as text; guard keeps marker spec fallback (R1) |
| gr-11 | Done | 2026-12-11 | RED runtime test command with `tests/test_rubric_test_patterns_key.py` exit 1 (3 of 3 failed; controls: none); GREEN same exit 0; one guard plan-check test now commits rubric key |
| gr-12 | Done | 2026-12-11 | RED runtime test command with `tests/test_rubric_goal_write_denies.py` exit 1 (1 of 1 failed; controls: none); GREEN same exit 0; gr-1 AC5 comparison leaves out Edit rules |
| gr-2 | Done | 2026-12-11 | RED scripts test command with `tests/test_no_guard_calls_text.py` exit 1 (3 of 3 failed; controls: none); GREEN same exit 0; three unnamed text tests' selectors updated |
| gr-3 | Done | 2026-12-11 | RED scripts test command with `tests/test_no_ticket_marker_text.py` exit 1 (1 of 1 failed; controls: none); GREEN same exit 0; test also allows the store-folder deny rule (decision 15) |
| gr-7 | Done | 2026-12-11 | RED scripts test command with `tests/test_prior_rulings_text.py` exit 1 (1 of 1 failed; controls: none); GREEN same exit 0; carries gr-3's template wording fix (Open question 1) |
| gr-4 | Done | 2026-12-12 | RED runtime test command with `tests/test_guard_shims.py` exit 1 (37 of 37 failed; controls: none); GREEN same exit 0; attended rerun, moved-command tests reworded to rubric (owner) |
| gr-5 | Done | 2026-12-12 | RED runtime test command with `tests/test_rubric_settings_keys.py` exit 1 (1 of 1 failed; controls: none); GREEN same exit 0; owner approved test repoints past the Allow list |
| gr-6 | Done | 2026-12-12 | RED runtime test command with `tests/test_rubric_marker_warning.py` exit 1 (1 of 1 failed; controls: none); GREEN same exit 0; none |
| gr-9 | Done | 2026-12-12 | RED scripts test command with `tests/test_changelog_guard_removal.py` exit 1 (1 of 1 failed; controls: none); GREEN same exit 0; added the planned `edited after its decision` pattern before RED |
| guard-removal-rv-1 | Done | 2026-12-12 | RED stand-in `rubric check --base b65d1ca --skip red` duplication exit 1 (4 new clones); GREEN suites exit 0; scorer usage lines dropped, owner ruling |
| guard-removal-rv-2 | Done | 2026-12-12 | RED stand-in `rubric check --base b65d1ca --skip red` complexity exit 1 (3 functions); GREEN suites exit 0; test kept whole, loops moved to helpers |
| guard-removal-rv-3 | Done | 2026-12-12 | RED stand-in `rubric check --base b65d1ca --skip red` overall-coverage exit 1 (92.2% to 89.1%); GREEN suites exit 0; none |
| guard-removal-rv-4 | Done | 2026-12-12 | RED runtime test command with `tests/test_rubric_goal_write_denies.py` exit 1 (6 of 7 failed; controls: the existing AC25 test); GREEN same exit 0; empty ticketsDir still reads as unset |
| guard-removal-rv-5 | Done | 2026-12-12 | RED none (test-gap: 2 edge-case tests pass at once; 3 tests tightened); GREEN suites exit 0; goal.* refusal names the config file (owner) |
| guard-removal-rv-6 | Done | 2026-12-12 | RED none (test-gap: 11 shell-suite cases ported to pytest); GREEN suites exit 0; none |

`ticket:complete` updates a row and commits it with the ticket, so the table holds no SHAs; `git log --grep "Ticket: <ID>"` finds the commit. Notes are one line: the RED and GREEN commands with their exit codes, the RED count with its controls (RED tests that passed) named, and any deviation in ten words or fewer. `rubric block` writes Blocked rows and commits each one on its own.

---

## Execution Order

| # | Ticket | Summary | Risk | Dependencies |
|---|--------|---------|------|--------------|
| 1 | gr-8 | Shared eval helpers to `scripts/eval_common.py`; workflow and spec-complete-docs evals retired | Medium | None |
| 2 | gr-1 | `tally`, `plan-check`, `metrics`, `launch`, `run-batches`, `decide`, `decisions` move to `rubric`; deny and ask rules cover the `rubric` forms | High | gr-8 |
| 3 | gr-11 | `rubric.testPatterns` with the old key warned; no refusal on a leftover marker | Medium | gr-1 |
| 4 | gr-12 | Goal launches deny edits to the decision store and the ticket folder | Medium | gr-1 |
| 5 | gr-2 | Callers switch to `rubric`; `Proved:`, rollup path and `docs-affected` leave the commands | High | gr-1, gr-11 |
| 6 | gr-3 | Ticket-marker and `ticket-guard` text out of shipped files | Low | gr-2 |
| 7 | gr-7 | spec:review shows prior rulings without overwriting the committed file | Low | gr-1, gr-2 |
| 8 | gr-4 | `guard.pyz` becomes a shim table; tests that drive removed commands go | High | gr-1, gr-2, gr-3 |
| 9 | gr-5 | Delete the in-run guard, its skill, hooks and three defaults; stamp | High | gr-4, gr-11, gr-12 |
| 10 | gr-6 | `rubric spec-status` warns about a leftover `marker.json` | Low | gr-5 |
| 11 | gr-9 | Changelog `[Unreleased]` for v0.5.4 users | Low | gr-1, gr-4, gr-5, gr-6, gr-7, gr-11, gr-12 |
| 12 | guard-removal-rv-1 | Review fix: new clones in the spec diff | Medium | gr-4 |
| 13 | guard-removal-rv-2 | Review fix: new functions over CCN 15 | Medium | None |
| 14 | guard-removal-rv-3 | Review fix: overall coverage fell | Medium | gr-5 |
| 15 | guard-removal-rv-4 | Review fix: grader findings C2, C4, C9 | Small | None |
| 16 | guard-removal-rv-5 | Review fix: grader findings C1, C8, C10 | Small | rv-4 |
| 17 | guard-removal-rv-6 | Review fix: overall coverage back to the base | Medium | rv-5 |

---

## Tickets

### gr-8: retire the guard evals; shared eval helpers get their own module

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** evals/README.md, evals/intake/EVAL.md; check docs/operations/configuration.md (the count of `eval-*` targets)
**Depends on:** none
**Type:** test
**Files:** scripts/eval_common.py, scripts/eval_workflow_run.py, scripts/eval_spec_complete_docs_run.py, scripts/test-eval-workflow.sh, scripts/eval_intake_run.py, scripts/eval_common_ground_run.py, scripts/eval_discovery_run.py, scripts/eval_goal_guard.py, scripts/eval_intake_accuracy.py, scripts/eval_spec_create_gate_run.py, scripts/eval_spec_current_diff_run.py, scripts/eval_spec_triage_advisory_run.py, scripts/tests/test_eval_spec_triage_advisory.py, scripts/tests/test_eval_shared_helpers.py, scripts/test-eval-loop.sh, Makefile, evals/README.md, evals/intake/EVAL.md, evals/workflow/*, evals/spec-complete-docs/*
**Allow:** none
**Allow break:** none

- Create `scripts/eval_common.py` by moving verbatim from `scripts/eval_workflow_run.py`: `git`, `cells`, `BadInput`, `names`, `read`, `inputs`, `table`, `when`, `check`, `skip`, `report`, `text_of`, `transcript_checks`, and the constants `GIT_COMMIT` and `DENIED_GIT` that `transcript_checks` reads. Keep code, docstrings and error handling unchanged; add a one-line module docstring.
- Repoint every importer by module name only: the nine scorers named in Files, `scripts/tests/test_eval_spec_triage_advisory.py` (the import inside the test body) and the heredoc in `scripts/test-eval-loop.sh` (`from eval_workflow_run import cells`).
- Delete `scripts/eval_workflow_run.py`, `scripts/eval_spec_complete_docs_run.py`, `scripts/test-eval-workflow.sh`, `evals/workflow/` and `evals/spec-complete-docs/`. Keep `eval-goal-guard`: it scores `/goal` refusals in discovery and common-ground (guard-removal:A19).
- Makefile: drop `eval-workflow` and `eval-spec-complete-docs` from `.PHONY` and their targets, and `bash scripts/test-eval-workflow.sh` from `test`.
- `scripts/test-eval-loop.sh`: delete the `spec:complete docs scorer` block (from `echo "spec:complete docs scorer"` to just before `echo "discovery approve-outcome checks"`).
- `evals/README.md`: drop the two eval rows and their running lines; the coverage rows for `spec:review`, `spec:complete` and `ticket:complete` become **gap** (the coverage check in `test-eval-loop.sh` needs every manifest command to keep a row); `ticket:execute` keeps only the spec:create gate part; rewrite the Gaps paragraph and the eval directories section to match.
- `evals/intake/EVAL.md`: drop "The workflow eval lives beside it", give the `launch-delivered` row its four checks' pass conditions from `evals/workflow/EVAL.md` and name `scripts/eval_common.py::transcript_checks`; "the workflow transcript checks" becomes "the transcript checks".
- Port the three `final-message-evidence` cases (trailing evidence, commit after evidence, commit before evidence) from `scripts/test-eval-workflow.sh` into `scripts/tests/test_eval_shared_helpers.py`, so the rule keeps a test.

**RED:** new `scripts/tests/test_eval_shared_helpers.py::test_scorers_import_the_shared_module`: `scripts/eval_common.py` defines every shared name above, no file under `scripts/` imports `eval_workflow_run` (import lines in `.py` and `.sh` files, read as text), and `scripts/eval_workflow_run.py` does not exist. Run: the scripts test command with `tests/test_eval_shared_helpers.py`.
**RED files:** scripts/tests/test_eval_shared_helpers.py
**Proved:** failed 1 of 1 before, passed 1 of 1 with a throwaway implementation (`bash scripts/test-eval-intake.sh` exited 0 with it)

**Acceptance criteria:**
- [ ] AC22
- [ ] AC23
- [ ] `bash scripts/test-eval-loop.sh` passes, its coverage matrix included.

---

### gr-1: the commands the new flow still calls move to `rubric`

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** docs/architecture/api-reference.md, docs/architecture/data-model.md, docs/architecture/external-integrations.md, docs/domain/features.md, docs/domain/glossary.md, docs/domain/user-model.md, docs/security/authorization.md, docs/security/security.md, docs/operations/configuration.md, docs/system-description.md, docs/intake-findings.md
**Depends on:** gr-8
**Type:** test
**Files:** runtime/rubric/tally.py, runtime/rubric/batches.py, runtime/rubric/decisions.py, runtime/rubric/plan.py, runtime/rubric/metrics.py, runtime/rubric/cli.py, runtime/ticket_guard/tally.py, runtime/ticket_guard/batches.py, runtime/ticket_guard/decisions.py, runtime/ticket_guard/plan.py, runtime/ticket_guard/metrics.py, runtime/ticket_guard/cli.py, plugin/references/specs/launch.md, scripts/eval_spec_create_gate_run.py, scripts/eval_spec_triage_advisory_run.py, scripts/test-command-rules.sh, runtime/tests/test_rubric_moved_guard_commands.py, runtime/tests/test_rubric_prior_rulings.py, runtime/tests/test_rubric_moved_commands.py, runtime/tests/test_guard_plan_check.py, runtime/tests/test_guard_decisions.py, runtime/tests/test_guard_review.py, runtime/tests/test_guard_block.py, runtime/tests/test_guard_batches.py, runtime/tests/test_intake_authorization.py, plugin/runtime/guard.pyz, plugin/runtime/rubric.pyz
**Allow:** tests/test_rubric_moved_commands.py::test_run_batches_is_not_a_rubric_command, tests/test_guard_plan_check.py::test_plan_check_names_the_ticket_and_the_missing_line, tests/test_guard_plan_check.py::test_plan_check_names_only_the_pending_test_ticket_with_no_proved_line, tests/test_guard_plan_check.py::test_plan_check_holds_a_test_type_in_backticks_or_capitals_to_the_test_ticket_lines, tests/test_guard_decisions.py::test_decide_stays_refused_after_a_goal_marker_ends, tests/test_guard_decisions.py::test_the_session_the_hooks_claimed_a_goal_marker_for_cannot_decide, tests/test_guard_decisions.py::test_a_session_flag_does_not_replace_the_session_of_the_caller, tests/test_guard_decisions.py::test_decisions_import_stays_refused_after_a_goal_marker_ends, tests/test_guard_decisions.py::test_a_decision_refused_during_a_goal_run_is_recorded_in_the_tickets_evidence, tests/test_guard_decisions.py::test_a_decision_refused_after_the_goal_marker_ended_is_recorded_with_the_session, tests/test_guard_decisions.py::test_a_refused_import_is_recorded, tests/test_guard_decisions.py::test_a_goal_session_cannot_decide_from_another_worktree, tests/test_guard_review.py::test_decisions_import_refuses_in_goal_mode, tests/test_guard_review.py::test_revoke_is_refused_in_goal_mode, tests/test_guard_block.py::test_decide_rejects_unknown_status_and_goal_mode
**Allow break:** none

- **tally:** `git mv runtime/ticket_guard/tally.py runtime/rubric/tally.py`; imports become `from rubric import plan` and `from rubric.errors import GuardError`; `ticket_guard/tally.py` becomes a re-export.
- **batches:** `git mv` to `runtime/rubric/batches.py`; imports from `rubric`; `SETTLED = plan.SETTLED` replaces the `review` import; `ticket_guard/batches.py` re-exports it, `_remaining` included. Leave `_strings` as it is (folding it would change v0.5.4 error text).
- **decisions:** `git mv` to `runtime/rubric/decisions.py`; imports only from `rubric`. Delete `_goal_history` and `_refuse_goal` from the rubric copy (owner decision 7). Add `SESSION_ENV`, `caller_sessions()` (from `ticket_guard/marker.py`) and `now()` (from `ticket_guard/evidence.py`) to it; `decide` loses the marker session and spec fallbacks (owner decision 10). Add a `tool` parameter, default `"guard"`, to `decide`, `_ruling` and `_round` for their messages, as `rubric/specindex.py::build` does. `ticket_guard/decisions.py` re-exports it and keeps its own `_goal_history` and `_refuse_goal` until gr-5, because `ticket_guard/rewrites.py::allow` calls them.
- **decisions export --out:** `rubric decisions export <spec> [--out <path>]` writes the spec's records to `<path>` when given, and leaves `review/decisions.jsonl` untouched (owner decision 14; gr-7 uses it).
- **plan-check:** move `check` from `ticket_guard/plan.py` into `runtime/rubric/plan.py` (with `from rubric import files`) and drop the `Proved` rule (owner decision 3); `ticket_guard/plan.py` becomes a re-export.
- **metrics:** move `MAX_LINES`, `summary` and `report` into `runtime/rubric/metrics.py`; `report` gets a `tool` parameter for "Generated by `<tool> metrics`"; `ticket_guard/metrics.py` becomes a re-export.
- **rubric CLI:** add the parsers and `cmd_*` functions for `tally`, `plan-check`, `metrics`, `launch`, `run-batches`, `decide`, `decisions export` and `decisions import` to `runtime/rubric/cli.py`, passing `tool="rubric"`. `rubric metrics` keeps exit 3 for "no tool ran". Guard's own copies stay until gr-4.
- **Deny and ask rules (AC5, owner decision 11):** the existing `*runtime*` rules already catch `<plugin>/runtime/rubric.pyz`; add only what the AC5 test shows missing (the shell function `rubric decide ...` and a bare `python -m rubric decide ...`, and the same for `decisions import`) to `rubric/batches.py::DENY`, to launch.md's deny table and `# Whole spec` example, and to launch.md's "Shared ask rules" (one rule per status: wontfix, accepted, answered, revoke). Keep the `allow-rewrite` rules until gr-4. Update `scripts/test-command-rules.sh` lines that list the call forms.
- **Eval scorers:** `scripts/eval_spec_create_gate_run.py` and `scripts/eval_spec_triage_advisory_run.py` import `rubric.tally` and `rubric.errors`.
- Delete `runtime/tests/test_rubric_moved_commands.py::test_run_batches_is_not_a_rubric_command`; delete or rewrite the guard tests that pin the goal refusal and the `Proved:` rule (the Allow list). `test_guard_batches.py::test_the_launch_reference_example_matches_what_launch_prints` must keep passing.
- AC1's comparison is written as expected output (`guard` swapped for `rubric`), not a live call into the guard, so it still means something after gr-4 and gr-5.

**RED:** new `runtime/tests/test_rubric_moved_guard_commands.py` with `test_each_moved_command_matches_the_guard`, `test_plan_check_needs_no_proved_line`, `test_metrics_exits_three_when_no_tool_ran`, `test_decide_writes_the_same_store_records` and `test_deny_set_blocks_every_rubric_decide_form`, all in process through `rubric.__main__.main` (no stubs; AC3 puts only a symlink to the real `git` on PATH); and new `runtime/tests/test_rubric_prior_rulings.py::test_old_and_new_rulings_are_exported` (AC20: a v0.5.4-shaped record and a current one in the store both reach `review/decisions.jsonl` through `rubric decisions export`). Each fails today on rubric's exit 2 or the missing `rubric.batches`. Add a plain test in the first file that `--out` writes the records there and leaves `review/decisions.jsonl` as it was. Run: the runtime test command with both files.
**RED files:** runtime/tests/test_rubric_moved_guard_commands.py, runtime/tests/test_rubric_prior_rulings.py
**Proved:** failed 6 of 6 before, passed 6 of 6 with a throwaway implementation (AC20's test proved in the gr-7 worktree with a stand-in export)

**Acceptance criteria:**
- [ ] AC1
- [ ] AC2
- [ ] AC3
- [ ] AC4
- [ ] AC5
- [ ] AC20
- [ ] `rubric decisions export <spec> --out <path>` writes there and leaves `review/decisions.jsonl` untouched.

---

### gr-11: `rubric.testPatterns`, and no refusal on a leftover marker

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** docs/TRACKER_SETUP.md, plugin/references/adapters/operations.md; check docs/architecture/api-reference.md (OP-041), docs/domain/features.md, docs/operations/configuration.md
**Depends on:** gr-1
**Type:** test
**Files:** runtime/rubric/files.py, runtime/rubric/red.py, runtime/rubric/block.py, runtime/rubric/plan.py, runtime/ticket_guard/cli.py, runtime/tests/test_rubric_test_patterns_key.py, runtime/tests/test_rubric_block.py, runtime/tests/test_intake_authorization.py, .claude/workflow-config.json, plugin/references/adapters/operations.md, docs/TRACKER_SETUP.md, plugin/runtime/rubric.pyz, plugin/runtime/guard.pyz
**Allow:** tests/test_rubric_block.py::test_a_guard_marker_refuses_with_nothing_changed
**Allow break:** none

- Add `runtime/rubric/files.py::gate_patterns(cwd)`: reads `rubric.testPatterns` at HEAD through `settings.get`; when the key is absent, reads `guard.testPatterns` at HEAD and prints one stderr line, `warning: guard.testPatterns is read for this release only; rename it to rubric.testPatterns in .claude/workflow-config.json`, through a helper cached per repo root so a whole `rubric check` prints it once (`red.check` reads the patterns more than once). An empty `rubric.testPatterns` counts as set. Validate through `_checked` with a `key` parameter. Leave `files.test_patterns` for the guard's readers until gr-5.
- `runtime/rubric/red.py::_changed` uses `files.gate_patterns(cwd)`; gr-1's `rubric plan-check` (`rubric/plan.py::check`, its `RED files:` rule) uses it too.
- Delete `runtime/rubric/block.py::_marker_ticket` and its call, and the `marker.json` check in `runtime/rubric/plan.py::commit` (owner decision 9), with the imports they leave unused. Move that check into `runtime/ticket_guard/cli.py::cmd_commit_plan` so `guard commit-plan` keeps its v0.5.4 refusal until gr-4 (`test_intake_authorization.py` OP-026 rows stay green).
- This repo's `.claude/workflow-config.json` gains `rubric.testPatterns` with the same patterns and keeps `guard.testPatterns` until gr-5, since the guard's own readers still need it.
- Rename the key in `plugin/references/adapters/operations.md` (example config, the key's row, setup steps 2 and 3) and `docs/TRACKER_SETUP.md`; the row says the key is read as committed and an invalid value leaves the RED check not measured.

**RED:** new `runtime/tests/test_rubric_test_patterns_key.py` with `test_rubric_test_patterns_is_read` (a ticket file under `checks/` counts as a test only through `rubric.testPatterns`, and the new key wins when both are set, with no warning), `test_guard_test_patterns_still_read_with_a_warning` (exactly one `warning:` line naming both keys) and `test_block_ignores_a_leftover_marker` (`rubric block` and `rubric.plan.commit` succeed with a plain `marker.json` planted, and leave it as it was). Run: the runtime test command with that file.
**RED files:** runtime/tests/test_rubric_test_patterns_key.py
**Proved:** failed 3 of 3 before, passed 3 of 3 with a throwaway implementation

**Acceptance criteria:**
- [ ] AC6
- [ ] AC7
- [ ] AC8

---

### gr-12: goal launches deny edits to the decision store and the ticket folder

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** plugin/references/specs/launch.md; check docs/security/security.md, docs/security/authorization.md, docs/operations/configuration.md
**Depends on:** gr-1
**Type:** test
**Files:** runtime/rubric/batches.py, plugin/references/specs/launch.md, runtime/tests/test_rubric_goal_write_denies.py, runtime/tests/test_guard_batches.py, plugin/runtime/rubric.pyz, plugin/runtime/guard.pyz
**Allow:** none
**Allow break:** none

The guard hook blocks goal-mode edits to its own folders and to `text.ticketsDir` (`runtime/ticket_guard/hooks.py::_guard_file`, `::pre_tool_use`); gr-5 deletes it, so the launch deny set takes over before that (owner decision 15).

- `runtime/rubric/batches.py::claude_args` adds, as `--disallowedTools` entries: `Edit(//<abs git-common-dir>/ticket-guard/**)` (from `git rev-parse --path-format=absolute --git-common-dir`, so a linked worktree gets the shared store, never its own `.git` file), and, when `text.ticketsDir` is set, `Edit(//<abs repo top>/<ticketsDir>/**)`. `Edit(...)` rules cover every built-in file-editing tool. `rubric launch` and `rubric run-batches` both take them from `claude_args`.
- `plugin/references/specs/launch.md`: the deny table names both rules and says a shell redirect is not covered (the old hook did not see shell writes either). The `# Whole spec` example shows the store rule as a `<...>` placeholder row, since its path is machine-specific; `test_guard_batches.py::test_the_launch_reference_example_matches_what_launch_prints` (moved with `batches` in gr-1) leaves the `Edit(//` rules out of the printed list before comparing.

**RED:** new `runtime/tests/test_rubric_goal_write_denies.py::test_goal_launch_denies_edits_to_the_store_and_ticket_files`: with `text.ticketsDir` committed, `rubric launch <spec>` exits 0 and its `Edit(` deny entries are exactly the store rule and the tickets rule; a linked worktree gets the same store rule and its own tickets path, and no rule names its `.git` file; with `ticketsDir` unset only the store rule; `rubric.batches.claude_args` gives the same rules. Run: the runtime test command with that file.
**RED files:** runtime/tests/test_rubric_goal_write_denies.py
**Proved:** failed 1 of 1 before, passed 1 of 1 with a throwaway implementation (proved at 1400fba with a stand-in for gr-1)

**Acceptance criteria:**
- [ ] AC25

---

### gr-2: callers switch to `rubric`; guard-only steps leave the commands

**Skill:** fullstack-dev-skills:code-documenter, fullstack-dev-skills:test-master
**Docs:** plugin/README.md, docs/GOAL_RUNS.md, docs/WORKFLOW_COMMANDS.md, docs/TRACKER_SETUP.md, docs/COMMON_GROUND.md, docs/workflow/spec-create.md, docs/workflow/spec-review.md, docs/workflow/spec-complete.md, docs/workflow/spec-triage.md, docs/workflow/common-ground.md; check docs/system-description.md
**Depends on:** gr-1, gr-11
**Type:** test
**Files:** plugin/commands/spec/create.md, plugin/commands/spec/review.md, plugin/commands/spec/complete.md, plugin/commands/spec/triage.md, plugin/commands/common-ground.md, plugin/references/specs/launch.md, plugin/references/specs/unattended.md, plugin/references/specs/layout.md, plugin/references/specs/assumptions.md, plugin/references/specs/templates/implementation-plan.md, plugin/references/specs/templates/overview.md, plugin/references/review/rollup.md, plugin/references/review/verifier.md, plugin/references/adapters/operations.md, plugin/agents/test-writer.md, plugin/README.md, docs/GOAL_RUNS.md, docs/WORKFLOW_COMMANDS.md, docs/TRACKER_SETUP.md, docs/COMMON_GROUND.md, docs/workflow/*, scripts/tests/test_no_guard_calls_text.py, scripts/test-command-rules.sh, scripts/test-plugin-tree.sh, scripts/test-review-wiring.sh, scripts/tests/test_no_guard_era_text.py, scripts/tests/test_review_pass_rule_text.py, scripts/tests/test_review_leftovers_text.py, scripts/tests/test_review_rv8_text.py
**Allow:** tests/test_no_guard_era_text.py::test_the_plan_template_names_a_plain_red_command, tests/test_no_guard_era_text.py::test_spec_create_writes_red_commands_without_the_guard, tests/test_review_pass_rule_text.py::test_complete_step_1_reads_the_result_and_keeps_the_gate
**Allow break:** none

Every `guard <command>` call in the AC9 paths becomes its `rubric` form, or its step goes where the command is removed. The `guard <command>` definitions at the top of the commands become `rubric` ones.

- **spec:create:** delete Setup step 7 (`guard test-files`, `guard.testPatterns`); `rubric tally`; "`spec:complete` reads every Blocked row"; the proof keeps checkout, write-and-fail on an assertion, and restore, and loses the throwaway implementation and the whole `Proved:` paragraph; drop "and a `Proved:` line" and "never through `guard run red` (no ticket command starts a guard marker)"; "failing and then passing" becomes "failing"; delete the `guard rerun --spec` sentence and its `total:`/`warning:` report; `rubric plan-check`, `rubric launch`, `rubric run-batches` (full `runtime/rubric.pyz` path). Keep "each must at least start" (owner decision 3).
- **spec:review:** delete Step 0 item 2 (`guard commit-plan`; `rubric block` already commits) and renumber; `rubric metrics`; `rubric decide`, `rubric launch`; drop the `guard gate` sentences in "Changed assumptions" and keep what `rubric decide` itself refuses. The "Prior rulings" paragraph belongs to gr-7; change only its command name here.
- **spec:complete (AC11):** Step 1 keeps only the no-rollup path, with `rubric decide`; drop the `guard gate` block and the rollup sentences; `rubric decisions import` on another clone; "Stop until every Blocked ticket is accepted or moved out". Step 2 item 7 drops `guard docs-affected` and keeps `rubric check --docs` and the docs-index update, taking added docs from `git diff --name-only --diff-filter=A <merge-base>...HEAD` (owner decision 13). Remaining `guard decide`, `guard decisions` and `guard launch` become `rubric`.
- **triage, common-ground, assumptions.md:** `rubric tally`, its error text `rubric tally: error: ...`; in assumptions.md, gate-only sentences go and `rubric block` and `rubric decide` keep only what they enforce.
- **launch.md, unattended.md, layout.md:** `rubric launch`, `rubric run-batches`, `rubric decide`, `rubric metrics`; `run-batches` "commits Blocked rows left in the plan at the end"; drop the marker refusal (gr-11); rollup.md is "only in specs reviewed before v0.6.0". The deny and ask blocks belong to gr-1.
- **Templates:** implementation-plan.md names `spec:complete` and `rubric run-batches`, drops "never through `guard run red`", the `**Proved:**` line and its rule bullet, `rubric plan-check`; overview.md's Readiness rule says `spec:complete` asks the owner about Blocked rows.
- **rollup.md, verifier.md:** keep the row format and status table (PR-feedback files use them); `rubric decide`; delete "Verdicts file", "Building the rollup" and "The gate" and fit the title and intro; verifier.md drops `guard rollup`/`guard gate`, step 7 (`guard rerun`) and "The gate then passes".
- **operations.md, test-writer.md, plugin/README.md, docs:** `rubric run-batches`; delete the `guard.verifyWarnSeconds` row; the test-writer agent writes tests only and shows them failing; the user docs follow the commands they describe.
- **Shell suites and text tests:** update the asserts the edits break: `scripts/test-command-rules.sh` (`guard metrics`, `guard launch`, `guard plan-check`, the `guard test-files`, `guard rerun`, throwaway and `Proved` asserts, the docs-affected asserts on complete.md), `scripts/test-plugin-tree.sh` (the `guard tally` and `guard decide` asserts), `scripts/test-review-wiring.sh` (the text list, and its "runtime wiring" half, which runs `guard rollup` and `guard gate`), `scripts/tests/test_review_leftovers_text.py` (its paragraph selector) and `scripts/tests/test_review_rv8_text.py` (`run-batches`). Keep the asserts on the `guard` call forms of `decide` in `scripts/test-command-rules.sh` until gr-10.

**RED:** new `scripts/tests/test_no_guard_calls_text.py` with `test_no_shipped_text_calls_a_guard_command` (the overview's gr-2 grep over the AC9 paths prints nothing), `test_spec_create_has_no_proved_step` (no `Proved:`, `throwaway` or `guard.testPatterns` in create.md and the plan template, and "each must at least start" stays) and `test_spec_complete_has_no_rollup_path`. Run: the scripts test command with that file.
**RED files:** scripts/tests/test_no_guard_calls_text.py
**Proved:** failed 3 of 3 before, passed 3 of 3 with a throwaway implementation

**Acceptance criteria:**
- [ ] AC9
- [ ] AC10
- [ ] AC11

---

### gr-3: ticket-marker and `ticket-guard` text out of shipped files

**Skill:** fullstack-dev-skills:code-documenter, fullstack-dev-skills:test-master
**Docs:** plugin/README.md, README.md (the hooks paragraph is gr-5's); check docs/GOAL_RUNS.md
**Depends on:** gr-2
**Type:** test
**Files:** plugin/agents/architect.md, plugin/agents/doc-writer.md, plugin/agents/security-prober.md, plugin/agents/test-writer.md, plugin/commands/intake.md, plugin/commands/spec/complete.md, plugin/commands/spec/create.md, plugin/README.md, plugin/references/adapters/operations.md, plugin/references/intake/goal-prompt.md, plugin/references/review/rollup.md, plugin/references/review/verifier.md, plugin/references/specs/launch.md, plugin/references/specs/unattended.md, plugin/references/specs/templates/goal-prompt.md, scripts/tests/test_no_ticket_marker_text.py
**Allow:** none
**Allow break:** none

- The four writer agents: delete the "While a ticket marker exists ... write nothing" bullet.
- `plugin/commands/intake.md`: delete the marker bullet in "Read-only work in parallel"; the Rules line becomes "Never edit a file an agent is writing while it runs."
- `plugin/README.md`: delete the hooks paragraph's marker text (gr-5 removes the hooks).
- `plugin/references/adapters/operations.md`: the goal `allow` example becomes `["Skill", "Bash(npm test:*)"]`; delete the `guard.markerWarnHours` row and the "refused at `guard marker start`" clause.
- `plugin/references/intake/goal-prompt.md`: delete the `ticket-guard` allow-rule sentence.
- `plugin/references/review/rollup.md`, `commands/spec/complete.md`: "(shared across worktrees)" without the markers clause; `decide` needs `--spec` only. Keep the store path `ticket-guard/decisions.jsonl` (owner decision 2).
- `plugin/references/review/verifier.md`, `commands/spec/create.md`, `references/specs/launch.md`, `references/specs/unattended.md`: drop the remaining marker clauses.
- `plugin/references/specs/templates/goal-prompt.md` ("What never goes in"): reword to "Stops for the ticket guard's hooks (`corrupt marker file`, `uv not found`, `hook error`) and steps that record RED or GREEN through it. The guard was removed in v0.6.0, so those hooks never act during a run, and naming them only makes the run stop to reconcile them." This keeps `test_no_guard_era_text.py`'s "Stops for the ticket guard's hooks" assert and drops "ticket marker".

**RED:** new `scripts/tests/test_no_ticket_marker_text.py::test_no_ticket_marker_text_outside_the_guard`: real `git grep -nE 'ticket marker|ticket-guard'` over `plugin/` without `plugin/runtime`, `plugin/hooks` and `plugin/skills/ticket-guard`; a hit is allowed only when it is the store path `ticket-guard/decisions.jsonl`, or a `plugin/commands/spec/status.md` line naming the leftover marker; a git error fails the test. Run: the scripts test command with that file.
**RED files:** scripts/tests/test_no_ticket_marker_text.py
**Proved:** failed 1 of 1 before, passed 1 of 1 with a throwaway implementation (13 hits in 11 files; the store-path allowance was added after the proof)

**Acceptance criteria:**
- [ ] AC12

---

### gr-7: spec:review shows prior rulings without overwriting the committed file

**Skill:** fullstack-dev-skills:code-documenter, fullstack-dev-skills:test-master
**Docs:** docs/workflow/spec-review.md
**Depends on:** gr-1, gr-2
**Type:** test
**Files:** plugin/commands/spec/review.md, docs/workflow/spec-review.md, scripts/tests/test_prior_rulings_text.py
**Allow:** none
**Allow break:** none

Rewrite the "**Prior rulings.**" paragraph of `plugin/commands/spec/review.md` (owner decision 14): run `rubric decisions export <spec-name> --out <scratch path>` (a path in the session's scratch folder, outside the repository), then print the committed `review/decisions.jsonl` and the exported records under "Prior rulings (flag-only)" beside the scores. Keep "inform the owner and decide nothing" and "Never put them in the grader's brief". Only the Accept step exports over `review/decisions.jsonl`. Mirror it in `docs/workflow/spec-review.md`.

**RED:** new `scripts/tests/test_prior_rulings_text.py::test_review_shows_prior_rulings_flag_only`: the "**Prior rulings.**" paragraph names `rubric decisions export <spec-name> --out`, the committed `review/decisions.jsonl`, "flag-only", and no `guard decisions`. Run: the scripts test command with that file.
**RED files:** scripts/tests/test_prior_rulings_text.py
**Proved:** failed 1 of 1 before, passed 1 of 1 with a throwaway implementation (the `--out` assertion was added after the proof)

**Acceptance criteria:**
- [ ] AC21

---

### gr-4: `guard.pyz` becomes a shim table

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** docs/architecture/api-reference.md, docs/security/authorization.md, docs/security/security.md; check docs/system-description.md
**Depends on:** gr-1, gr-2, gr-3
**Type:** test
**Files:** runtime/ticket_guard/cli.py, runtime/ticket_guard/__main__.py, runtime/rubric/batches.py, plugin/references/specs/launch.md, runtime/tests/test_guard_shims.py, runtime/tests/*, scripts/test-plugin-tree.sh, scripts/test-review-wiring.sh, plugin/runtime/guard.pyz, plugin/runtime/rubric.pyz
**Allow:** tests/test_guard_marker.py::test_start_writes_marker_with_r6_fields, tests/test_guard_marker.py::test_start_refuses_dirty_tree, tests/test_guard_marker.py::test_start_ignores_the_spec_plan, tests/test_guard_marker.py::test_start_refuses_another_ticket_and_resumes_the_same, tests/test_guard_marker.py::test_write_is_atomic_and_leaves_no_temp_files, tests/test_guard_marker.py::test_hook_view_claims_then_stands_down_for_other_sessions, tests/test_guard_marker.py::test_hook_view_stands_down_on_another_branch, tests/test_guard_marker.py::test_hook_view_without_marker_or_repo, tests/test_guard_marker.py::test_claim_clears_blocked_stop, tests/test_guard_marker.py::test_marker_events_go_to_the_evidence_record, tests/test_guard_marker.py::test_age_warning_uses_the_configured_threshold, tests/test_guard_marker.py::test_cli_start_status_clear, tests/test_guard_marker.py::test_cli_start_refusal_exits_1, tests/test_guard_marker.py::test_cli_outside_a_git_repo_exits_2, tests/test_guard_marker.py::test_a_goal_session_cannot_resume_its_ticket_as_attended, tests/test_guard_marker.py::test_the_session_the_hooks_claimed_a_goal_marker_for_cannot_resume_it_as_attended, tests/test_guard_marker.py::test_the_owner_resumes_a_goal_ticket_as_attended, tests/test_guard_marker.py::test_a_goal_session_cannot_clear_its_marker_before_the_ticket_commit, tests/test_guard_marker.py::test_a_goal_session_clears_its_marker_after_the_ticket_commit, tests/test_guard_marker.py::test_the_owner_clears_a_goal_marker_from_another_session, tests/test_guard_marker.py::test_a_goal_run_cannot_start_a_ticket_again_after_its_commit, tests/test_guard_marker.py::test_a_goal_start_from_another_session_is_refused_after_the_ticket_commit_too, tests/test_guard_marker.py::test_a_goal_start_names_the_tickets_first_commit_when_more_followed_it, tests/test_guard_marker.py::test_the_goal_session_cannot_start_its_committed_ticket_again_as_attended, tests/test_guard_marker.py::test_the_session_the_hooks_claimed_a_goal_ticket_for_cannot_start_it_again_as_attended, tests/test_guard_marker.py::test_the_owner_reopens_a_committed_ticket_attended, tests/test_guard_marker.py::test_the_owner_who_resumed_a_goal_ticket_as_attended_reopens_it_after_its_commit, tests/test_guard_marker.py::test_a_blocked_ticket_starts_again_in_goal_mode, tests/test_guard_marker.py::test_a_goal_start_is_not_refused_for_a_commit_older_than_the_tickets_first_start, tests/test_guard_marker.py::test_a_goal_start_is_not_refused_for_a_commit_that_names_a_longer_ticket_id, tests/test_guard_marker.py::test_a_goal_start_searches_the_whole_branch_when_git_no_longer_has_the_first_start, tests/test_guard_marker.py::test_a_ticket_whose_commit_was_reverted_starts_again_in_goal_mode, tests/test_guard_marker.py::test_a_goal_session_that_reverts_its_ticket_commit_restarts_on_a_tree_without_the_tickets_change, tests/test_guard_marker.py::test_a_commit_that_only_says_it_reverts_the_ticket_commit_keeps_the_refusal, tests/test_guard_marker.py::test_a_revert_that_leaves_one_of_the_tickets_files_changed_keeps_the_refusal, tests/test_guard_marker.py::test_a_revert_followed_by_the_same_change_under_the_trailer_keeps_the_refusal, tests/test_guard_marker.py::test_a_revert_that_carries_the_ticket_trailer_itself_still_counts_as_a_revert, tests/test_guard_marker.py::test_a_revert_of_the_trailer_commit_keeps_the_refusal_while_another_commit_of_the_attempt_stands, tests/test_guard_marker.py::test_an_attempt_whose_end_was_never_recorded_runs_to_head_for_the_refusal, tests/test_guard_marker.py::test_a_ticket_id_another_spec_used_is_refused_for_the_goal_session_in_either_mode, tests/test_guard_marker.py::test_the_owner_starts_a_ticket_id_another_spec_used_from_an_attended_session, tests/test_guard_marker.py::test_a_goal_start_under_a_spec_whose_plan_does_not_list_the_ticket_is_refused_like_its_own_spec, tests/test_guard_marker.py::test_a_start_recorded_without_its_spec_counts_for_every_spec, tests/test_guard_marker.py::test_a_committed_ticket_is_refused_under_another_spec_whose_committed_plan_lists_its_id, tests/test_guard_marker.py::test_a_reverted_ticket_starts_in_goal_mode_after_a_later_ticket_set_its_plan_row, tests/test_guard_marker.py::test_a_reverted_ticket_starts_in_goal_mode_after_a_later_ticket_added_its_assumptions_row, tests/test_guard_marker.py::test_a_reverted_ticket_starts_in_goal_mode_after_its_spec_folder_moved_to_completed, tests/test_guard_marker.py::test_a_revert_that_restores_the_code_and_leaves_another_change_of_the_ticket_keeps_the_refusal, tests/test_guard_marker.py::test_a_file_the_scan_reads_as_a_test_or_snapshot_is_never_left_out_of_the_revert_rule, tests/test_guard_hooks.py::test_red_records_a_failing_run_of_new_tests, tests/test_guard_hooks.py::test_red_is_invalid_when_the_tests_pass, tests/test_guard_hooks.py::test_red_is_invalid_after_a_source_change, tests/test_guard_hooks.py::test_red_is_invalid_on_a_collection_error, tests/test_guard_hooks.py::test_red_is_invalid_when_the_runner_is_missing, tests/test_guard_hooks.py::test_red_accepts_a_missing_module_inside_a_test, tests/test_guard_hooks.py::test_red_is_invalid_when_nothing_shows_the_changed_tests_ran, tests/test_guard_hooks.py::test_red_is_tied_to_a_changed_test_file_by_name, tests/test_guard_hooks.py::test_unverified_red_is_refused_in_a_goal_run, tests/test_guard_hooks.py::test_red_from_a_runner_that_names_no_file_is_recorded_as_unverified, tests/test_guard_hooks.py::test_red_accepts_a_run_where_only_the_tickets_test_fails, tests/test_guard_hooks.py::test_red_does_not_check_an_unrelated_failure_when_the_interpreter_is_named_by_path, tests/test_guard_hooks.py::test_red_records_failed_tests_as_not_checked_when_it_cannot_read_the_output, tests/test_guard_hooks.py::test_red_does_not_check_a_run_by_interpreter_path_in_the_folder_the_command_changed_into, tests/test_guard_hooks.py::test_red_does_not_check_an_unrelated_unittest_failure_when_the_interpreter_is_named_by_path, tests/test_guard_hooks.py::test_red_does_not_check_a_unittest_name_that_maps_to_no_file, tests/test_guard_hooks.py::test_red_is_not_checked_when_the_command_changes_folder_in_a_way_the_guard_does_not_read, tests/test_guard_hooks.py::test_red_is_not_checked_when_unittest_discovers_from_another_folder, tests/test_guard_hooks.py::test_red_records_not_checked_instead_of_a_partial_list_when_a_later_command_changes_folder, tests/test_guard_hooks.py::test_red_records_not_checked_instead_of_a_partial_list_when_one_failure_maps_to_no_file, tests/test_guard_hooks.py::test_red_never_maps_a_failure_to_a_file_outside_the_folder_the_command_ran_in, tests/test_guard_hooks.py::test_red_stand_in_needs_only_a_failure, tests/test_guard_hooks.py::test_red_refactor_needs_a_passing_suite_and_freezes_every_test, tests/test_guard_hooks.py::test_green_records_and_flags_changed_tests, tests/test_guard_hooks.py::test_green_needs_a_red_record, tests/test_guard_hooks.py::test_run_refuses_an_unquoted_shell_c_command, tests/test_guard_hooks.py::test_run_accepts_a_quoted_shell_string_and_sh_c_with_one_script, tests/test_guard_hooks.py::test_run_needs_a_marker, tests/test_guard_hooks.py::test_pre_tool_use_exits_0_silently_without_a_marker, tests/test_guard_hooks.py::test_freeze_denies_frozen_tests_in_goal_mode, tests/test_guard_hooks.py::test_freeze_asks_attended_and_records_the_amendment, tests/test_guard_hooks.py::test_freeze_skips_an_earlier_ticket_started_on_another_branch, tests/test_guard_hooks.py::test_freeze_skips_an_earlier_ticket_started_before_the_fork_point, tests/test_guard_hooks.py::test_freeze_skips_an_earlier_tickets_refactor_red, tests/test_guard_hooks.py::test_freeze_skips_an_earlier_ticket_without_a_start_sha, tests/test_guard_hooks.py::test_freeze_keeps_the_current_tickets_refactor_red, tests/test_guard_hooks.py::test_freeze_denies_an_earlier_tickets_red_tests_in_goal_mode, tests/test_guard_hooks.py::test_freeze_asks_attended_for_an_earlier_tickets_tests_and_names_the_owner, tests/test_guard_hooks.py::test_post_tool_use_records_an_applied_amendment_to_the_current_tickets_tests, tests/test_guard_hooks.py::test_post_tool_use_records_an_applied_amendment_to_an_earlier_tickets_tests, tests/test_guard_hooks.py::test_post_tool_use_ignores_files_that_are_not_frozen, tests/test_guard_hooks.py::test_post_tool_use_exits_0_silently_without_a_marker, tests/test_guard_hooks.py::test_no_freeze_before_red, tests/test_guard_hooks.py::test_goal_mode_blocks_the_text_ticket_folder, tests/test_guard_hooks.py::test_hooks_survive_bad_input, tests/test_guard_hooks.py::test_session_start_after_compact_prints_next_step, tests/test_guard_hooks.py::test_session_start_is_silent_for_other_sources_and_no_marker, tests/test_guard_hooks.py::test_a_rerun_after_block_judges_only_its_own_evidence, tests/test_guard_hooks.py::test_green_accepts_a_frozen_test_changed_by_an_approved_amendment, tests/test_guard_hooks.py::test_green_still_refuses_a_frozen_test_changed_without_an_amendment, tests/test_guard_hooks.py::test_green_ignores_an_amendment_recorded_before_red, tests/test_guard_hooks.py::test_green_accepts_a_legacy_red_with_an_attended_amendment_request, tests/test_guard_hooks.py::test_summary_names_the_amended_tests, tests/test_guard_hooks.py::test_a_goal_run_cannot_edit_the_guards_own_files, tests/test_guard_hooks.py::test_a_goal_run_in_a_linked_worktree_cannot_edit_the_shared_guard_files, tests/test_guard_hooks.py::test_an_attended_session_may_edit_the_guards_files, tests/test_guard_hooks.py::test_freeze_denies_a_frozen_test_whatever_characters_its_name_has, tests/test_guard_hooks.py::test_a_later_ticket_may_add_lines_to_a_test_file_an_earlier_ticket_froze, tests/test_guard_hooks.py::test_goal_mode_denies_an_edit_that_changes_or_removes_a_line_an_earlier_ticket_recorded, tests/test_guard_hooks.py::test_goal_mode_denies_an_edit_whose_result_cannot_be_worked_out, tests/test_guard_hooks.py::test_goal_mode_denies_a_notebook_edit_and_a_malformed_multi_edit_of_a_recorded_file, tests/test_guard_hooks.py::test_an_attended_session_is_asked_before_a_recorded_line_changes_and_both_tickets_record_it, tests/test_guard_hooks.py::test_an_edit_is_judged_against_the_recorded_version_not_the_file_on_disk, tests/test_guard_hooks.py::test_a_later_ticket_may_rewrite_the_lines_it_added_itself_before_its_red, tests/test_guard_hooks.py::test_the_current_tickets_own_freeze_still_denies_an_added_line_after_its_red, tests/test_guard_hooks.py::test_post_tool_use_records_no_amendment_when_a_later_ticket_only_added_lines, tests/test_guard_hooks.py::test_post_tool_use_records_an_amendment_for_both_tickets_when_a_recorded_line_changed, tests/test_guard_hooks.py::test_tamper_scan_raises_no_flag_when_a_later_ticket_only_added_lines_with_no_hook_call, tests/test_guard_hooks.py::test_tamper_scan_flags_a_recorded_line_changed_by_writing_the_file_directly, tests/test_guard_hooks.py::test_tamper_scan_flags_a_recorded_line_changed_in_a_commit_since_the_ticket_started, tests/test_guard_hooks.py::test_tamper_scan_still_flags_an_earlier_tickets_line_after_the_current_ticket_froze_the_file_too, tests/test_guard_hooks.py::test_tamper_scan_does_not_hold_a_later_ticket_to_a_file_frozen_on_another_branch, tests/test_guard_hooks.py::test_only_an_attended_session_clears_a_frozen_test_changed_flag_with_a_reason, tests/test_guard_hooks.py::test_a_file_frozen_by_two_earlier_tickets_is_held_to_the_latest_recorded_version, tests/test_guard_boundary.py::test_rerun_runs_the_candidate_in_a_clean_worktree, tests/test_guard_boundary.py::test_rerun_applies_a_diff_that_ends_on_a_blank_line, tests/test_guard_boundary.py::test_rerun_fails_when_the_candidate_fails, tests/test_guard_boundary.py::test_rerun_gives_the_candidate_the_exact_bytes_of_a_crlf_file, tests/test_guard_boundary.py::test_rerun_uses_verify_from_config_then_green, tests/test_guard_boundary.py::test_every_recorded_run_carries_its_duration_in_seconds, tests/test_guard_boundary.py::test_rerun_prints_each_command_with_its_seconds_and_a_total, tests/test_guard_boundary.py::test_the_verify_warning_limit_defaults_to_90_seconds, tests/test_guard_boundary.py::test_rerun_warns_when_verify_takes_longer_than_the_limit_and_still_passes, tests/test_guard_boundary.py::test_rerun_runs_setup_in_the_worktree_before_verify, tests/test_guard_boundary.py::test_rerun_fails_when_setup_fails, tests/test_guard_boundary.py::test_setup_must_be_a_list_of_strings, tests/test_guard_boundary.py::test_red_replay_fails_new_tests_against_the_start_sha, tests/test_guard_boundary.py::test_red_replay_fails_when_the_test_passes_on_the_base, tests/test_guard_boundary.py::test_red_replay_runs_setup_on_the_start_sha, tests/test_guard_boundary.py::test_red_replay_fails_when_setup_fails, tests/test_guard_boundary.py::test_red_replay_is_skipped_for_refactor_tickets, tests/test_guard_boundary.py::test_tamper_scan_flags, tests/test_guard_boundary.py::test_tamper_scan_flags_a_js_test_case_without_assertion, tests/test_guard_boundary.py::test_tamper_scan_skips_a_test_helper_with_no_test_cases, tests/test_guard_boundary.py::test_tamper_scan_does_not_read_a_regex_test_call_as_a_test_case, tests/test_guard_boundary.py::test_tamper_scan_flags_a_real_test_case_with_no_assertion_beside_a_regex_test_call, tests/test_guard_boundary.py::test_tamper_scan_flags_a_namespaced_test_case_with_no_assertion, tests/test_guard_boundary.py::test_tamper_scan_flags_a_namespaced_test_case_declared_with_a_function, tests/test_guard_boundary.py::test_tamper_scan_passes_a_function_declared_test_case_that_asserts, tests/test_guard_boundary.py::test_tamper_scan_reads_only_a_whole_function_or_async_word_as_a_test_declaration, tests/test_guard_boundary.py::test_tamper_scan_does_not_see_the_namespaced_forms_listed_as_accepted_limits, tests/test_guard_boundary.py::test_tamper_scan_still_raises_no_flag_for_a_regex_test_call, tests/test_guard_boundary.py::test_tamper_scan_flags_changed_snapshots_not_new_ones, tests/test_guard_boundary.py::test_tamper_scan_passes_clean_work_and_reasoned_flags, tests/test_guard_boundary.py::test_summary_after_every_check, tests/test_guard_boundary.py::test_summary_says_when_the_red_runs_failed_tests_were_not_checked, tests/test_guard_boundary.py::test_summary_says_not_checked_when_the_red_run_named_the_interpreter_by_path, tests/test_guard_boundary.py::test_summary_tests_digest_follows_the_documented_recipe, tests/test_guard_boundary.py::test_summary_fails_on_missing_evidence, tests/test_guard_boundary.py::test_summary_fails_on_a_lost_marker_unless_accepted_attended, tests/test_guard_boundary.py::test_lost_marker_cannot_be_accepted_in_goal_mode, tests/test_guard_boundary.py::test_boundary_ticket_and_start_come_from_evidence_without_marker, tests/test_guard_boundary.py::test_tamper_scan_refuses_reasons_in_goal_mode, tests/test_guard_boundary.py::test_tamper_scan_records_the_patterns_it_used_and_adds_no_flag_when_they_are_untouched, tests/test_guard_boundary.py::test_tamper_scan_records_default_patterns_when_the_start_sha_has_no_config, tests/test_guard_boundary.py::test_tamper_scan_uses_the_start_patterns_when_the_working_tree_narrows_them, tests/test_guard_boundary.py::test_tamper_scan_uses_the_start_patterns_when_the_ticket_commits_narrower_ones, tests/test_guard_boundary.py::test_tamper_scan_uses_the_start_patterns_when_the_key_is_removed, tests/test_guard_boundary.py::test_tamper_scan_flags_patterns_added_where_the_start_sha_had_none, tests/test_guard_boundary.py::test_boundary_scan_flags_patterns_restored_in_the_working_tree_but_changed_at_head, tests/test_guard_boundary.py::test_attended_tamper_scan_clears_a_patterns_changed_flag_with_a_reason, tests/test_guard_boundary.py::test_rerun_spec_runs_without_a_marker_and_records_under_the_spec, tests/test_guard_boundary.py::test_rerun_spec_fails_when_verify_fails, tests/test_guard_boundary.py::test_rerun_spec_needs_verify_or_a_command, tests/test_guard_boundary.py::test_rerun_spec_refuses_an_unknown_spec, tests/test_guard_boundary.py::test_boundary_scan_flags_a_weakened_test_whatever_characters_its_name_has, tests/test_guard_boundary.py::test_boundary_scan_flags_a_deleted_test_whatever_characters_its_name_has, tests/test_guard_boundary.py::test_boundary_scan_flags_a_new_weak_test_whatever_characters_its_name_has, tests/test_guard_boundary.py::test_tamper_scan_records_the_real_name_of_a_weakened_test, tests/test_guard_boundary.py::test_tamper_scan_raises_nothing_for_a_correct_three_ticket_goal_run, tests/test_guard_boundary.py::test_tamper_scan_raises_nothing_after_the_owner_merges_the_default_branch_between_two_tickets, tests/test_guard_stop.py::test_blocks_while_green_fails_up_to_the_limit_then_allows_and_records, tests/test_guard_stop.py::test_ignores_stop_hook_active, tests/test_guard_stop.py::test_passing_green_allows_and_resets_the_count, tests/test_guard_stop.py::test_changed_tests_block_even_when_green_passes, tests/test_guard_stop.py::test_blocked_message_always_passes_and_is_recorded, tests/test_guard_stop.py::test_reruns_the_latest_green_command, tests/test_guard_stop.py::test_attended_foreign_and_pre_red_stops_pass, tests/test_guard_stop.py::test_limit_comes_from_config, tests/test_guard_rewrites.py::test_an_approval_pins_each_file_and_expands_a_folder, tests/test_guard_rewrites.py::test_an_approval_refuses_a_path_git_does_not_track_at_head, tests/test_guard_rewrites.py::test_a_goal_session_cannot_approve_a_rewrite, tests/test_guard_rewrites.py::test_an_approved_rewrite_of_an_earlier_tickets_test_is_allowed_in_goal_mode, tests/test_guard_rewrites.py::test_an_approval_for_another_ticket_or_file_does_not_apply, tests/test_guard_rewrites.py::test_an_approval_of_an_older_copy_does_not_apply, tests/test_guard_rewrites.py::test_a_revoked_approval_does_not_apply, tests/test_guard_rewrites.py::test_an_approval_never_covers_the_tickets_own_red_tests, tests/test_guard_rewrites.py::test_the_tamper_scan_takes_the_reason_from_the_approval_in_goal_mode, tests/test_guard_rewrites.py::test_an_approval_does_not_clear_an_added_skip, tests/test_guard_rewrites.py::test_without_an_approval_the_goal_scan_still_fails, tests/test_guard_red_folder.py::test_red_is_never_refused_for_a_folder_change_the_guard_did_not_follow, tests/test_guard_red_folder.py::test_red_never_records_an_unrelated_failure_as_checked_after_a_folder_change_it_did_not_follow, tests/test_guard_red_folder.py::test_red_is_not_checked_when_python_changes_folder_itself, tests/test_guard_red_folder.py::test_red_is_not_checked_when_the_command_cannot_be_split_into_words, tests/test_guard_red_folder.py::test_red_is_not_checked_when_punctuation_outside_quotes_may_hide_a_folder_change, tests/test_guard_red_folder.py::test_red_does_not_check_an_unrelated_failure_when_the_interpreter_is_named_by_path, tests/test_guard_red_folder.py::test_red_does_not_check_an_unrelated_failure_under_unittest_discover_from_the_root, tests/test_guard_red_folder.py::test_red_does_not_check_an_unrelated_failure_reached_from_a_folder_by_interpreter_path, tests/test_guard_red_folder.py::test_red_accepts_a_correct_run_unchecked_when_the_interpreter_is_named_by_path, tests/test_guard_red_recognised.py::test_red_checks_a_plain_runner_command_against_the_folder_it_ran_in, tests/test_guard_red_recognised.py::test_red_refuses_an_unrelated_failure_under_a_plain_runner_command, tests/test_guard_red_recognised.py::test_red_refuses_an_unrelated_failure_a_plain_command_reached_outside_the_folder_it_changed_into, tests/test_guard_red_recognised.py::test_red_follows_a_plain_cd_through_a_link_to_a_folder_of_the_repository, tests/test_guard_red_recognised.py::test_red_records_not_checked_when_a_plain_command_names_a_test_the_guard_cannot_place, tests/test_guard_red_recognised.py::test_red_still_refuses_a_placed_stray_when_a_plain_command_names_another_test_it_cannot_place, tests/test_guard_red_recognised.py::test_summary_has_no_failed_tests_part_after_a_plain_runner_command_was_checked, tests/test_guard_red_recognised.py::test_red_is_never_refused_for_a_command_the_guard_does_not_recognise, tests/test_guard_red_recognised.py::test_red_never_records_an_unrelated_failure_as_checked_for_a_command_it_does_not_recognise, tests/test_guard_red_recognised.py::test_red_is_not_checked_when_cdpath_may_send_a_plain_cd_to_another_folder, tests/test_guard_red_recognised.py::test_red_accepts_an_unrelated_failure_unchecked_for_each_way_a_command_is_not_plain, tests/test_guard_red_recognised.py::test_red_accepts_an_unrelated_unittest_failure_unchecked_for_each_way_a_command_is_not_plain, tests/test_guard_red_recognised.py::test_a_uv_or_poetry_prefix_with_an_option_or_a_second_prefix_is_not_recognised, tests/test_guard_red_recognised.py::test_a_bare_uv_or_poetry_run_prefix_is_recognised_in_the_folder_the_command_changed_into, tests/test_guard_red_recognised.py::test_a_word_with_a_character_outside_the_plain_set_is_not_recognised, tests/test_guard_red_recognised.py::test_plain_words_and_a_quoted_k_value_with_spaces_stay_recognised, tests/test_guard_red_recognised.py::test_red_is_not_refused_when_the_shell_expands_a_word_into_unittest_discover, tests/test_guard_test_patterns.py::test_marker_start_records_the_test_patterns_in_the_marker_and_the_evidence, tests/test_guard_test_patterns.py::test_marker_start_records_default_when_no_patterns_are_set, tests/test_guard_test_patterns.py::test_marker_start_records_the_patterns_of_a_gitignored_config, tests/test_guard_test_patterns.py::test_marker_start_refuses_test_patterns_that_are_not_a_list_of_non_empty_strings, tests/test_guard_test_patterns.py::test_a_resumed_ticket_keeps_the_patterns_it_started_with, tests/test_guard_test_patterns.py::test_a_ticket_blocked_and_started_again_reads_a_gitignored_config_as_it_then_stands, tests/test_guard_test_patterns.py::test_tamper_scan_flags_a_weakened_test_when_the_config_is_gitignored, tests/test_guard_test_patterns.py::test_tamper_scan_keeps_the_start_patterns_when_a_gitignored_config_is_narrowed, tests/test_guard_test_patterns.py::test_tamper_scan_says_which_patterns_changed_at_head_and_in_the_working_tree, tests/test_guard_test_patterns.py::test_tamper_scan_raises_no_flag_for_the_same_patterns_reordered_or_repeated, tests/test_guard_test_patterns.py::test_tamper_scan_flags_a_tracked_config_removed_from_git_and_kept_in_the_working_tree, tests/test_guard_test_patterns.py::test_tamper_scan_refuses_invalid_test_patterns_written_during_the_ticket, tests/test_guard_test_patterns.py::test_tamper_scan_takes_the_patterns_from_the_start_record_when_the_marker_is_lost, tests/test_guard_test_patterns.py::test_an_older_marker_scans_with_the_start_commit_patterns_and_says_so, tests/test_guard_test_patterns.py::test_an_older_marker_scans_with_the_working_tree_patterns_when_the_config_is_not_tracked, tests/test_guard_test_patterns.py::test_an_older_marker_runs_red_with_the_start_commit_patterns_and_says_so, tests/test_guard_test_patterns.py::test_run_red_counts_production_files_as_non_tests_when_the_patterns_are_widened_first, tests/test_guard_test_patterns.py::test_run_red_freezes_only_files_the_start_patterns_call_tests, tests/test_guard_test_patterns.py::test_refactor_red_lists_the_tests_by_the_start_patterns, tests/test_guard_test_patterns.py::test_run_red_refuses_a_marker_whose_patterns_are_not_a_list_of_strings, tests/test_guard_test_files.py::test_the_default_patterns_list_tracked_test_files_by_folder_with_a_total, tests/test_guard_test_files.py::test_a_spec_folder_of_markdown_is_listed_under_the_default_patterns, tests/test_guard_test_files.py::test_configured_patterns_replace_the_defaults, tests/test_guard_test_files.py::test_untracked_files_are_left_out, tests/test_guard_test_files.py::test_the_explicit_line_set_as_patterns_matches_the_same_files, tests/test_guard_test_files.py::test_set_writes_the_patterns_and_keeps_every_other_key, tests/test_guard_test_files.py::test_set_refuses_while_a_goal_mode_marker_exists, tests/test_guard_test_files.py::test_set_refuses_a_config_that_does_not_parse, tests/test_guard_test_files.py::test_set_refuses_an_empty_pattern_and_a_missing_config, tests/test_intake_user_flows.py::test_journey_a_ticket_built_test_first_from_start_to_cleared_marker, tests/test_intake_user_flows.py::test_journey_negative_green_is_refused_when_the_frozen_test_was_weakened_on_the_way, tests/test_intake_user_flows.py::test_journey_a_stuck_ticket_is_blocked_and_the_tree_goes_back_to_the_start, tests/test_intake_user_flows.py::test_journey_negative_another_ticket_cannot_start_while_one_is_in_progress, tests/test_guard_review.py::test_rollup_lists_every_finding_with_cost_from_the_transcript, tests/test_guard_review.py::test_rollup_counts_a_shared_verifier_once, tests/test_guard_review.py::test_rollup_takes_owner_statuses_only_from_decisions, tests/test_guard_review.py::test_rollup_rejects_findings_without_an_id, tests/test_guard_review.py::test_gate_refuses_open_blocking_rows, tests/test_guard_review.py::test_gate_passes_fixed_verified_and_logged_owner_statuses, tests/test_guard_review.py::test_gate_ignores_owner_statuses_edited_into_the_markdown, tests/test_guard_review.py::test_gate_refuses_blocked_tickets_until_accepted, tests/test_guard_review.py::test_gate_refuses_unfinished_tickets, tests/test_guard_review.py::test_gate_fails_closed_without_a_rollup, tests/test_guard_review.py::test_gate_lists_readiness_blocked_tickets, tests/test_guard_review.py::test_gate_labels_a_ticket_blocked_during_a_run_as_blocked, tests/test_guard_review.py::test_gate_refuses_pr_feedback_rows_not_fixed_verified, tests/test_guard_review.py::test_gate_accepts_logged_owner_status_on_pr_feedback, tests/test_guard_review.py::test_answered_closes_pr_feedback_questions_but_not_review_findings, tests/test_guard_review.py::test_rollup_reads_transcripts_from_several_folders, tests/test_guard_review.py::test_decisions_import_into_a_fresh_store_makes_the_gate_pass, tests/test_guard_review.py::test_gate_hints_at_import_when_the_committed_decisions_would_satisfy_it, tests/test_guard_review.py::test_gate_gives_no_import_hint_when_the_export_would_not_help, tests/test_guard_review.py::test_revoke_withdraws_an_owner_decision_and_keeps_the_history, tests/test_guard_review.py::test_gate_refuses_an_assumption_the_run_changed_until_the_owner_accepts_it, tests/test_guard_review.py::test_gate_ignores_an_acceptance_written_into_the_assumptions_file, tests/test_guard_review.py::test_gate_passes_when_the_run_changed_no_assumption, tests/test_guard_review.py::test_gate_passes_a_spec_planned_before_the_assumptions_file_existed, tests/test_guard_review.py::test_gate_refuses_a_changed_assumption_row_however_the_section_is_written, tests/test_guard_review.py::test_gate_reads_a_well_formed_changed_table_without_an_unreadable_refusal, tests/test_guard_review.py::test_gate_passes_a_changed_section_that_holds_no_rows, tests/test_guard_review.py::test_gate_refuses_a_changed_row_a_later_commit_deleted_until_the_owner_accepts_it, tests/test_guard_review.py::test_gate_refuses_every_changed_row_of_an_assumptions_file_a_later_commit_deleted, tests/test_guard_review.py::test_gate_refuses_a_changed_row_added_in_one_commit_and_removed_in_the_next, tests/test_guard_review.py::test_gate_refuses_a_committed_changed_row_missing_from_the_working_tree, tests/test_guard_review.py::test_gate_hint_for_a_changed_row_prints_the_full_command_with_the_spec, tests/test_guard_review.py::test_gate_hint_for_a_blocked_ticket_prints_the_full_command_with_the_spec, tests/test_guard_review.py::test_a_ruling_stores_a_digest_of_the_row_that_ignores_cell_whitespace, tests/test_guard_review.py::test_gate_refuses_a_row_rewritten_after_the_owner_ruled_on_it, tests/test_guard_review.py::test_gate_refuses_a_changed_row_that_reuses_a_ruled_id, tests/test_guard_review.py::test_an_accepted_blocked_ticket_never_clears_a_changed_row_with_its_id, tests/test_guard_review.py::test_a_ruling_on_a_changed_row_is_not_an_owner_status_for_any_other_row, tests/test_guard_review.py::test_gate_refuses_a_ruling_recorded_without_the_rows_digest, tests/test_guard_review.py::test_only_accepted_clears_a_changed_row, tests/test_guard_review.py::test_export_and_import_carry_the_digest_and_the_gate_still_checks_it, tests/test_guard_review.py::test_gate_refuses_a_removed_row_restored_with_other_content_after_the_ruling_on_its_removal, tests/test_guard_review.py::test_gate_refuses_a_changed_row_on_a_line_the_reader_used_to_skip, tests/test_guard_review.py::test_gate_reads_a_table_whose_header_spells_id_in_lower_case, tests/test_guard_review.py::test_gate_refuses_a_row_removed_before_the_spec_folder_moved_to_completed, tests/test_guard_review.py::test_gate_refuses_a_row_removed_in_the_commit_that_moves_the_spec_folder, tests/test_guard_review.py::test_gate_asks_for_a_ruling_and_reports_no_removal_when_the_moved_file_keeps_its_row, tests/test_guard_review.py::test_gate_refuses_the_removal_of_a_row_recorded_under_a_decorated_id, tests/test_guard_review.py::test_gate_reports_one_refusal_and_no_removal_when_an_id_is_decorated_in_place, tests/test_guard_review.py::test_gate_refuses_the_removal_of_a_committed_row_line_it_could_never_read, tests/test_guard_review.py::test_the_owner_can_accept_the_removal_of_a_row_line_the_gate_could_never_read, tests/test_guard_review.py::test_gate_refuses_a_removed_row_whose_id_another_rows_cell_still_mentions, tests/test_guard_review.py::test_gate_run_from_a_subdirectory_refuses_a_removed_row, tests/test_guard_review.py::test_gate_refuses_to_run_on_a_shallow_clone, tests/test_guard_review.py::test_a_decision_stores_the_kind_it_was_given_for_and_a_digest_of_the_content, tests/test_guard_review.py::test_gate_refuses_a_pr_feedback_row_rewritten_after_the_owner_ruled_on_it, tests/test_guard_review.py::test_gate_and_decide_read_a_pr_feedback_id_that_a_second_file_reuses_as_a_second_row, tests/test_guard_review.py::test_gate_refuses_a_finding_a_rebuilt_rollup_changed_after_the_owner_ruled_on_it, tests/test_guard_review.py::test_gate_refuses_a_finding_whose_tier_rose_to_blocking_after_the_owner_ruled_on_it, tests/test_guard_review.py::test_a_wontfix_survives_a_rollup_rebuild_that_leaves_claim_tier_and_location_unchanged, tests/test_guard_review.py::test_gate_refuses_a_blocked_ticket_whose_reason_changed_after_it_was_accepted, tests/test_guard_review.py::test_gate_refuses_a_ticket_id_on_two_completion_status_rows, tests/test_guard_review.py::test_decide_takes_the_spec_from_an_active_marker, tests/test_guard_review.py::test_a_decision_never_clears_a_row_of_another_kind_with_its_id, tests/test_guard_review.py::test_an_accepted_on_a_line_the_gate_cannot_read_never_accepts_a_blocked_ticket_with_that_id, tests/test_guard_review.py::test_gate_refuses_a_bound_record_that_lost_its_digest_its_kind_or_its_spec, tests/test_guard_review.py::test_a_decision_given_for_another_spec_never_counts, tests/test_guard_review.py::test_gate_refuses_an_accepted_changed_row_whose_header_was_rewritten, tests/test_guard_review.py::test_export_and_import_carry_kind_and_digest_for_every_kind, tests/test_guard_review.py::test_revoke_withdraws_a_decision_of_every_kind_and_a_new_one_covers_the_new_content, tests/test_guard_review.py::test_a_decision_an_older_guard_recorded_still_clears_its_row_and_the_gate_warns, tests/test_guard_review.py::test_a_decision_an_older_guard_recorded_never_clears_a_changed_assumption_row, tests/test_guard_review.py::test_an_older_record_clears_only_what_its_status_cleared_in_the_older_guard, tests/test_guard_review.py::test_recording_an_older_decision_again_binds_it_and_ends_the_warning, tests/test_guard_review.py::test_an_older_record_appended_after_a_bound_one_does_not_release_the_row_from_its_digest, tests/test_guard_review.py::test_a_bound_record_stripped_of_kind_and_digest_counts_as_an_older_one_and_the_gate_warns, tests/test_guard_review.py::test_a_record_that_names_a_kind_or_a_digest_with_an_empty_value_is_not_an_older_one, tests/test_guard_review.py::test_an_older_record_given_for_another_spec_never_counts, tests/test_guard_review.py::test_a_revoke_withdraws_a_decision_an_older_guard_recorded, tests/test_guard_review.py::test_the_gate_prints_the_older_guard_warning_beside_its_refusals_and_once_per_id, tests/test_guard_review.py::test_the_gate_does_not_warn_about_an_older_record_on_a_row_it_does_not_need_to_clear, tests/test_guard_review.py::test_rollup_shows_a_status_an_older_guard_recorded_as_it_did_before, tests/test_guard_review.py::test_an_imported_older_decision_counts_with_the_warning, tests/test_guard_review.py::test_spec_status_reads_a_spec_cleared_by_an_older_decision_as_ready_to_complete, tests/test_guard_review.py::test_the_same_id_in_two_rounds_is_two_rows_and_a_decision_clears_only_its_round, tests/test_guard_review.py::test_an_id_twice_in_one_round_file_is_refused_for_that_file_only, tests/test_guard_review.py::test_a_decision_an_older_guard_recorded_clears_the_id_in_every_round_with_a_warning_per_round, tests/test_guard_review.py::test_revoking_one_round_leaves_an_older_record_clearing_the_other, tests/test_guard_review.py::test_a_bound_decision_with_no_round_counts_for_the_round_whose_row_it_matches, tests/test_guard_review.py::test_a_bound_decision_with_no_round_that_matches_no_row_is_reported_as_changed_in_each_round, tests/test_guard_review.py::test_a_decision_given_in_one_round_is_refused_once_that_rounds_row_is_rewritten, tests/test_guard_review.py::test_export_and_import_carry_the_round_of_each_decision, tests/test_guard_review.py::test_revoke_with_a_round_withdraws_only_that_rounds_decision, tests/test_guard_review.py::test_a_revoke_with_no_round_still_withdraws_the_decision_on_an_id_in_one_round, tests/test_guard_review.py::test_a_row_moved_to_another_rounds_file_is_open_there_and_the_gate_prints_the_command, tests/test_guard_review.py::test_a_decision_on_a_finding_is_untouched_by_a_feedback_round_that_reuses_its_id, tests/test_guard_review.py::test_spec_status_reads_a_spec_with_one_round_decided_and_one_open_as_in_review, tests/test_guard_review.py::test_a_stored_round_that_is_not_text_names_no_round_so_its_record_clears_nothing, tests/test_guard_docs.py::test_docs_affected_prints_status_per_doc, tests/test_guard_docs.py::test_docs_affected_lists_docs_the_diff_adds_or_changes, tests/test_guard_docs.py::test_summary_lists_affected_docs_still_pending, tests/test_guard_docs.py::test_docs_checked_clears_a_doc_with_its_reason, tests/test_guard_docs.py::test_docs_checked_refuses_an_unknown_doc_or_empty_reason, tests/test_guard_docs.py::test_updating_the_doc_then_requires_its_related_doc, tests/test_guard_docs.py::test_summary_without_docs_root_reports_none_affected, tests/test_guard_docs.py::test_docs_checked_records_the_run_mode, tests/test_guard_docs.py::test_docs_waivers_lists_plan_waivers_and_small_doc_updates, tests/test_guard_docs.py::test_gate_refuses_waivers_without_a_ruling, tests/test_guard_docs.py::test_gate_refuses_a_wrong_ruling_without_its_finding, tests/test_guard_docs.py::test_gate_refuses_plan_waivers_when_docs_waivers_was_never_run, tests/test_guard_docs.py::test_gate_ignores_docs_when_no_ticket_waived, tests/test_guard_docs.py::test_plan_waivers_keeps_a_reason_with_a_semicolon_and_the_waiver_after_it, tests/test_guard_docs.py::test_plan_waivers_reads_back_every_waiver_guard_summary_writes, tests/test_guard_docs.py::test_plan_waivers_ignores_checked_outside_the_docs_part, tests/test_guard_docs.py::test_plan_waivers_counts_every_waiver_in_two_real_status_rows, tests/test_guard_docs.py::test_docs_waivers_writes_a_row_for_each_waiver_in_the_plan, tests/test_guard_docs.py::test_gate_asks_for_a_ruling_on_each_waiver_in_the_plan, tests/test_guard_docs.py::test_every_doc_name_all_docs_returns_reads_back_from_the_summary_text, tests/test_guard_docs.py::test_docs_checked_stores_a_reason_the_plan_reads_back_whole, tests/test_guard_docs.py::test_docs_checked_refuses_a_reason_of_line_breaks_only, tests/test_guard_docs.py::test_a_reason_that_names_a_docs_part_adds_no_waiver, tests/test_guard_docs.py::test_gate_refuses_a_docs_part_it_cannot_read_to_the_end, tests/test_guard_docs.py::test_gate_reads_a_checked_list_that_a_sentence_or_another_part_follows, tests/test_guard_docs.py::test_docs_waivers_refuses_a_docs_part_it_cannot_read_to_the_end, tests/test_guard_docs.py::test_docs_waivers_reads_a_docs_part_typed_by_hand, tests/test_guard_docs.py::test_docs_waivers_lists_an_odd_doc_name_on_one_table_row, tests/test_guard_docs.py::test_gate_refuses_a_status_row_it_cannot_read_and_the_rows_it_hides, tests/test_guard_docs.py::test_block_writes_a_reason_with_a_line_break_on_one_status_row, tests/test_guard_block.py::test_block_saves_work_restores_start_and_clears_marker, tests/test_guard_block.py::test_block_refuses_when_head_moved_past_start, tests/test_guard_block.py::test_block_a_dependent_writes_only_the_row, tests/test_guard_block.py::test_block_without_marker_finds_the_plan, tests/test_guard_block.py::test_block_escapes_pipes_in_the_reason, tests/test_guard_block.py::test_decide_appends_to_the_log, tests/test_guard_block.py::test_block_with_a_lost_marker_saves_and_restores_from_evidence, tests/test_guard_block.py::test_block_with_start_and_no_evidence, tests/test_guard_block.py::test_block_with_a_lost_marker_refuses_when_head_moved, tests/test_guard_block.py::test_block_start_refuses_while_another_ticket_holds_the_marker, tests/test_guard_block.py::test_block_without_marker_commits_the_row, tests/test_guard_block.py::test_block_leaves_the_row_uncommitted_when_other_files_are_dirty, tests/test_guard_block.py::test_block_question_lands_in_the_same_commit, tests/test_guard_block.py::test_block_question_refuses_without_an_open_questions_table, tests/test_guard_block.py::test_block_saves_a_patch_that_restores_the_exact_bytes_of, tests/test_guard_block.py::test_block_refuses_and_leaves_the_tree_when_its_patch_does_not_apply_to_the_start_state, tests/test_guard_block.py::test_block_with_start_restores_the_assumptions_file_of_a_ticket_that_lost_its_marker, tests/test_guard_input_validation.py::test_evidence_path_rejects_path_parts, tests/test_guard_input_validation.py::test_marker_start_rejects_a_spec_with_path_parts, tests/test_guard_input_validation.py::test_marker_start_rejects_a_ticket_with_path_parts, tests/test_guard_input_validation.py::test_execute_rejects_a_ticket_with_path_parts_before_running, tests/test_guard_input_validation.py::test_corrupt_marker_is_a_one_line_guard_error, tests/test_guard_input_validation.py::test_corrupt_evidence_line_is_a_one_line_guard_error, tests/test_guard_input_validation.py::test_pre_tool_use_denies_edits_when_the_marker_is_unreadable, tests/test_guard_input_validation.py::test_stop_blocks_when_the_marker_is_unreadable, tests/test_guard_input_validation.py::test_stop_is_blocked_once_per_unreadable_state_then_let_through, tests/test_guard_input_validation.py::test_pre_tool_use_denies_edits_when_the_workflow_config_does_not_parse, tests/test_guard_input_validation.py::test_stop_blocks_when_green_fails_and_the_workflow_config_does_not_parse, tests/test_guard_input_validation.py::test_a_hook_error_in_a_goal_run_denies_the_edit, tests/test_guard_input_validation.py::test_a_hook_error_in_a_goal_run_blocks_the_stop_once, tests/test_guard_input_validation.py::test_a_hook_error_counts_as_a_goal_run_when_the_marker_cannot_be_read, tests/test_guard_input_validation.py::test_a_hook_error_outside_this_sessions_goal_run_still_lets_the_call_through, tests/test_guard_subfolder.py::test_gate_from_a_subfolder_refuses_a_removed_changed_row_as_it_does_from_the_root, tests/test_guard_subfolder.py::test_tamper_scan_from_a_subfolder_flags_a_new_untracked_weak_test, tests/test_guard_subfolder.py::test_rerun_from_a_subfolder_gives_the_candidate_an_untracked_file_outside_it, tests/test_guard_subfolder.py::test_red_replay_from_a_subfolder_passes_as_it_does_from_the_root, tests/test_guard_subfolder.py::test_summary_from_a_subfolder_names_the_pending_docs_the_root_names, tests/test_guard_subfolder.py::test_docs_affected_from_a_subfolder_lists_the_docs_the_root_lists, tests/test_guard_subfolder.py::test_spec_status_from_a_subfolder_runs_the_gate_of_a_reviewed_spec, tests/test_guard_spec_status.py::test_the_marker_names_the_live_ticket, tests/test_intake_authorization.py::test_route_ratchet_every_subcommand_has_an_operation_id, tests/test_intake_authorization.py::test_access_matrix, tests/test_intake_authorization.py::test_OP_004_attended_F007_a_failing_command_that_runs_no_test_is_not_a_valid_red, tests/test_intake_authorization.py::test_OP_027_claiming_session_goal_mode_denies_an_edit_to_a_frozen_test, tests/test_intake_authorization.py::test_OP_027_claiming_session_attended_mode_asks_and_records_the_request, tests/test_intake_authorization.py::test_OP_027_other_session_stands_down, tests/test_intake_authorization.py::test_OP_028_claiming_session_records_an_applied_amendment_and_another_session_does_not, tests/test_intake_authorization.py::test_OP_029_claiming_session_gets_the_recovery_note_after_a_compaction_and_another_session_gets_nothing, tests/test_intake_authorization.py::test_OP_030_claiming_session_blocked_message_is_recorded_and_another_session_changes_nothing, tests/test_intake_features.py::test_every_hook_the_plugin_registers_is_a_guard_subcommand_and_the_reverse, tests/test_intake_owasp.py::test_A05_shell_command_split_across_arguments_is_refused_before_anything_runs, tests/test_intake_owasp.py::test_A05_ticket_name_is_never_passed_to_a_shell, tests/test_intake_owasp.py::test_A06_INV8_a_frozen_test_rewritten_outside_the_edit_tools_is_caught_at_green, tests/test_intake_owasp.py::test_A06_INV7_skip_a_step_green_without_red_is_refused, tests/test_intake_owasp.py::test_A06_INV7_a_passing_run_is_not_red, tests/test_intake_owasp.py::test_A06_INV7_code_changed_before_the_tests_is_not_red, tests/test_intake_owasp.py::test_A06_replay_a_second_start_for_another_ticket_does_not_replace_the_marker, tests/test_intake_owasp.py::test_A09_the_owner_resuming_and_clearing_a_goal_marker_are_recorded_with_the_mode, tests/test_intake_owasp.py::test_A10_INV10_a_hook_given_a_malformed_payload_exits_0_and_denies_in_a_goal_run, tests/test_intake_owasp.py::test_A10_INV10_a_hook_given_a_malformed_payload_decides_nothing_in_an_attended_session, tests/test_intake_owasp.py::test_A10_a_block_that_cannot_run_changes_nothing, tests/test_rubric_spec_status_gate.py::test_rubric_shows_the_gate_and_the_guard_does_not, tests/test_rubric_moved_commands.py::test_spec_index_writes_its_own_name_and_otherwise_matches_guard, tests/test_rubric_moved_commands.py::test_spec_index_check_accepts_either_wording, tests/test_rubric_moved_commands.py::test_spec_index_check_still_fails_a_stale_index_in_both, tests/test_rubric_moved_commands.py::test_spec_status_matches_guard_without_the_live_ticket_column, tests/test_rubric_moved_commands.py::test_spec_status_json_matches_guard_without_the_ticket_key, tests/test_rubric_moved_commands.py::test_current_state_writes_rubric_as_the_drift_source_and_otherwise_matches_guard, tests/test_rubric_moved_commands.py::test_current_state_check_accepts_either_wording, tests/test_rubric_moved_commands.py::test_current_state_check_matches_guard_when_stale, tests/test_rubric_moved_commands.py::test_docs_drift_matches_guard, tests/test_rubric_docs_check.py::test_rubric_docs_check_matches_guard, tests/test_rubric_docs_check.py::test_outside_a_repo_rubric_refuses_as_guard_does, tests/test_guard_docs.py::test_docs_affected_still_flags_a_cited_name_in_any_changed_line
**Allow break:** none

- `runtime/ticket_guard/cli.py` becomes two tables and a `main(argv)` that looks only at `argv[0]`, with no argparse:
  - **REMOVED:** `marker`, `run`, `rerun`, `red-replay`, `tamper-scan`, `summary`, `rollup`, `docs-affected`, `docs-checked`, `docs-waivers`, `test-files`, `commit-plan`, `allow-rewrite`: print `warning: the ticket guard was removed in v0.6.0: guard <cmd> does nothing now; the rubric review checks the work after the run` on stderr and return 0, without parsing the rest.
  - **gate:** the same warning plus "run spec:review to judge the spec"; return 1 (owner decision 8).
  - **hook:** print nothing, read nothing, return 0.
  - **MOVED:** `tally`, `plan-check`, `metrics`, `launch`, `run-batches`, `decide`, `decisions`, `docs-check`, `docs-drift`, `current-state`, `spec-status`, `spec-index`, `block`: print `moved to rubric <cmd>` on stderr only and return `rubric.__main__.main(argv)` in process.
  - An empty or unknown first argument prints a short usage on stderr and returns 2. `ticket_guard/__main__.py::main(argv=None)` keeps its signature and calls the shim. The shim imports no `ticket_guard` module.
- Deny and ask rules: add the `guard decide ...` and `guard decisions import ...` shell-function forms (a `guard()` function never contains `guard.pyz`) to `rubric/batches.py::DENY` and launch.md's lists; drop the `allow-rewrite` rules with the command.
- Tests that drive a removed command go in this commit, so `make test` stays green between gr-4 and gr-5: whole files `test_guard_marker.py`, `test_guard_hooks.py`, `test_guard_boundary.py`, `test_guard_stop.py`, `test_guard_rewrites.py`, `test_guard_red_folder.py`, `test_guard_red_recognised.py`, `test_guard_test_patterns.py`, `test_guard_test_files.py`, `test_intake_user_flows.py`; the named tests of the mixed files in the Allow list. Tests that exercise a moved command switch to `rubric.__main__.main` or `rubric_cli` with `rubric <cmd>` wording (`test_guard_current_state.py`, `test_guard_spec_index.py`, `test_guard_spec_status.py`, `test_guard_docs.py`'s docs core, `test_guard_review.py`'s 5 metrics and 14 decide/decisions tests, `test_guard_block.py`'s save-and-restore tests through `rubric block`, `test_guard_subfolder.py`'s kept tests, `test_intake_*`'s kept ones). A comparison of `rubric` against `guard` that now compares rubric with itself goes.
- `scripts/test-plugin-tree.sh`: delete the resumed-session and no-uv blocks that run `guard marker start` and `guard run red` against the archive. `scripts/test-review-wiring.sh`: delete its runtime-wiring half if gr-2 left it.

**RED:** new `runtime/tests/test_guard_shims.py` with `test_removed_commands_warn_and_exit_zero` (one case per removed command with v0.5.4 arguments, unshipped commands and an unknown flag: warning on stderr, exit 0, empty stdout), `test_gate_names_spec_review_and_exits_one`, `test_moved_commands_forward_with_the_same_exit_code` (stdout and exit code equal to rubric's, a refused case included, the moved note on stderr only; its table covers every MOVED command once gr-1 has landed) and `test_hook_prints_nothing_and_exits_zero` (four events with an unreadable leftover marker and a compact payload). Run: the runtime test command with that file.
**RED files:** runtime/tests/test_guard_shims.py
**Proved:** failed 27 of 27 before, passed 27 of 27 with a throwaway implementation

**Acceptance criteria:**
- [ ] AC13
- [ ] AC14
- [ ] AC15
- [ ] AC16
- [ ] The deny set blocks `guard decide ...` and `guard decisions import ...` through a `guard()` shell function.

---

### gr-5: delete the in-run guard

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** README.md, plugin/README.md, docs/TRACKER_SETUP.md, plugin/references/adapters/operations.md, SKILLS_GUIDE.md; check docs/architecture/data-model.md, docs/architecture/file-tree.md, docs/domain/features.md, docs/domain/glossary.md, docs/domain/user-model.md, docs/security/security.md, docs/security/authorization.md, docs/operations/configuration.md, docs/system-description.md, docs/intake-findings.md, docs/README.md
**Depends on:** gr-4, gr-11, gr-12
**Type:** test
**Files:** runtime/ticket_guard/*, runtime/rubric/settings.py, runtime/rubric/files.py, plugin/hooks/hooks.json, plugin/skills/ticket-guard/*, runtime/tests/*, scripts/tests/test_no_guard_era_text.py, scripts/test-plugin-tree.sh, pyproject.toml, .claude/workflow-config.json, README.md, plugin/README.md, docs/TRACKER_SETUP.md, plugin/references/adapters/operations.md, SKILLS_GUIDE.md, version.json, the files `uvx skill-linter@0.5.1 stamp` writes, plugin/runtime/guard.pyz, plugin/runtime/rubric.pyz
**Allow:** tests/test_guard_decisions.py::test_decide_from_another_session_is_recorded_after_a_goal_run, tests/test_guard_decisions.py::test_marker_and_evidence_stay_isolated_per_worktree, tests/test_guard_decisions.py::test_the_owner_decides_in_another_worktree_while_a_goal_run_is_active, tests/test_no_guard_era_text.py::test_the_skill_trigger_does_not_say_ticket_execute_uses_it, tests/test_no_guard_era_text.py::test_the_skill_body_does_not_say_ticket_execute_invokes_it
**Allow break:** none

- Preflight: `runtime/ticket_guard/cli.py` imports only `rubric`; list what still imports a module this ticket deletes and settle each hit below.
- `runtime/rubric/settings.py::DEFAULTS`: delete `guard.markerWarnHours`, `guard.verifyWarnSeconds` and `guard.greenFailLimit`; the `get` docstring uses a live key. Remove their rows from `docs/TRACKER_SETUP.md` and `plugin/references/adapters/operations.md`, and update `runtime/tests/test_intake_features.py::test_documented_defaults_are_what_an_empty_config_gives`.
- `git rm` from `runtime/ticket_guard/`: `marker`, `hooks`, `evidence`, `boundary`, `review`, `rewrites`, `runs`, `files`, `block`, `docs`, `specstatus`, the re-exports (`errors`, `gitutil`, `settings`, `plan`, `metrics`, `specindex`, `currentstate`) and gr-1's (`tally`, `decisions`, `batches`). Keep `__init__.py`, `__main__.py`, `cli.py`.
- `runtime/rubric/files.py`: delete the guard-only helpers (`ticket_patterns`, `config_tracked`, `explicit_defaults`, `tracked_tests`, `all_tests`, `digest`, `tree_hash`, `SNAPSHOTS`), `test_patterns` once nothing calls it, and the imports they leave unused; `runtime/rubric/settings.py::write` goes with `set_patterns`.
- `git rm -r plugin/hooks plugin/skills/ticket-guard`. `.claude/workflow-config.json` drops `guard.testPatterns` (gr-11 set `rubric.testPatterns`).
- Tests: delete what imports a deleted module and has no other subject (the Allow list); repoint the rest to `rubric`. `scripts/tests/test_no_guard_era_text.py` loses the two tests that read the skill.
- `scripts/test-plugin-tree.sh` (AC17): the skill assert becomes `assert_not_exists "$OUT/skills/ticket-guard"`, the hooks asserts become `assert_not_exists "$OUT/hooks"`, and the shipped entry list drops `hooks`; `guard.pyz` still ships (the shim).
- `pyproject.toml`: drop `plugin/hooks/hooks.json` and `plugin/skills/ticket-guard/**/*.md` from the stamp paths, and `allow_claude_hooks = true` with its comment.
- `SKILLS_GUIDE.md`: delete the Ticket Guard line. `README.md` and `plugin/README.md`: delete the hooks paragraph.
- `make guard`, `make guard-check`, `uvx skill-linter@0.5.1 stamp`, `uvx skill-linter@0.5.1 stamp --check`, `make validate`. The skill count drops by one.

**RED:** new `runtime/tests/test_rubric_settings_keys.py::test_dropped_guard_keys_are_ignored`: the three keys are not in `rubric.settings.DEFAULTS`, and a committed config that sets them plus an unknown key still loads (`settings.get(root, "rubric.ccn")` and `specsRoot` read back). Run: the runtime test command with that file. AC17's stand-in, `bash scripts/test-plugin-tree.sh`, passes before and after (its asserts flip).
**RED files:** runtime/tests/test_rubric_settings_keys.py
**Proved:** failed 1 of 1 before, passed 1 of 1 with a throwaway implementation

**Acceptance criteria:**
- [ ] AC17
- [ ] AC18
- [ ] `uvx skill-linter@0.5.1 stamp --check` and `make validate` pass with the skill count one lower.

---

### gr-6: `rubric spec-status` warns about a leftover marker

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** docs/workflow/spec-status.md; check docs/architecture/api-reference.md (spec-status)
**Depends on:** gr-5
**Type:** test
**Files:** runtime/rubric/cli.py, plugin/commands/spec/status.md, docs/workflow/spec-status.md, runtime/tests/test_rubric_marker_warning.py, plugin/runtime/rubric.pyz, plugin/runtime/guard.pyz
**Allow:** none
**Allow break:** none

At the top of `runtime/rubric/cli.py::cmd_spec_status`, when `guard_dir(Path.cwd()) / "marker.json"` is a file, print on stderr: `warning: <path> is left over from the v0.5.4 ticket guard and nothing reads it; delete it with: rm <shlex-quoted path>`. Once per run, whatever `--all` or `--json`; nothing is deleted; the exit code is unchanged; `--json` stdout stays valid JSON. `plugin/commands/spec/status.md` step 1 adds: "When it warns about a leftover `marker.json`, pass on the warning and its `rm` command; the command itself deletes nothing." (gr-3's AC12 test allows that line.)

**RED:** new `runtime/tests/test_rubric_marker_warning.py::test_spec_status_warns_about_a_leftover_marker`: no warning without the file; with `<absolute-git-dir>/ticket-guard/marker.json` planted, exactly one warning line containing `rm <path>`, and the file still exists. Run: the runtime test command with that file.
**RED files:** runtime/tests/test_rubric_marker_warning.py
**Proved:** failed 1 of 1 before, passed 1 of 1 with a throwaway implementation

**Acceptance criteria:**
- [ ] AC19

---

### gr-9: changelog and release notes for v0.5.4 users

**Skill:** fullstack-dev-skills:code-documenter, fullstack-dev-skills:test-master
**Docs:** none
**Depends on:** gr-1, gr-4, gr-5, gr-6, gr-7, gr-11, gr-12
**Type:** test
**Files:** CHANGELOG.md, scripts/tests/test_changelog_guard_removal.py
**Allow:** none
**Allow break:** none

- Remove the `[Unreleased]` "Changed" entry that describes `guard decide` and the gate refusing a row "edited after its decision" (the gate goes).
- Rewrite the `[Unreleased]` entries that call `guard tally`, `guard current-state --check`, `guard docs-drift`, `guard run-batches`, `guard launch`, `guard decide`, `guard block` and `guard commit-plan` to their `rubric` forms; drop the `guard gate` clauses and the `guard rerun` half of the patch fix.
- Add `### Removed` under `[Unreleased]`: the ticket guard (hooks, skill, marker, RED/GREEN evidence, tamper scan, waivers, rollup and gate) and that the stamped skill count drops by one; every removed command, with the one-release warning and exit 0, `guard hook` silent and `guard gate` exiting 1; every moved command as `rubric <cmd>`, forwarded for one release (`rubric metrics` keeps exit 3; `plan-check` no longer wants `Proved:`; `rubric decide` relies on the deny set); what in-flight specs lose; that `.git/ticket-guard/` and `review/` stay on disk and old rulings stay readable; the leftover `marker.json` warning; the three dropped keys and `rubric.testPatterns`; that goal launches deny edits to the decision store and the ticket folder, and that a shell redirect is not covered; the shims end in the release after v0.6.0.
- Run `uvx skill-linter@0.5.1 check --only changelog`.

**RED:** new `scripts/tests/test_changelog_guard_removal.py::test_unreleased_tells_v054_users_what_changed`: the `[Unreleased]` section names every removed and moved command as code, `rubric.testPatterns`, the three dropped keys and "in-flight spec", and no longer matches `round-bound|start refusal|RED allow-list|edited after its decision`. Run: the scripts test command with that file.
**RED files:** scripts/tests/test_changelog_guard_removal.py
**Proved:** failed 1 of 1 before, passed 1 of 1 with a throwaway implementation (the `edited after its decision` pattern was added after the proof)

**Acceptance criteria:**
- [ ] AC24

---

### guard-removal-rv-1: review fix, new clones in the spec diff

**Skill:** fullstack-dev-skills:python-pro
**Docs:** none
**Depends on:** gr-4
**Type:** refactor
**Files:** runtime/rubric/cli.py, runtime/ticket_guard/cli.py, scripts/eval_common_ground_run.py, scripts/eval_discovery_run.py, scripts/eval_spec_create_gate_run.py, scripts/eval_spec_triage_advisory_run.py, scripts/eval_common.py, runtime/tests/conftest.py, runtime/tests/test_guard_block.py, runtime/tests/test_rubric_block.py, runtime/tests/test_guard_decisions.py, runtime/tests/test_intake_authorization.py
**Allow:** none
**Allow break:** none

`rubric check`'s `duplication` record (gating) failed with 9 new clones: seven between `runtime/rubric/cli.py` (the commands gr-1 moved) and the guard's own copies in `runtime/ticket_guard/cli.py`, which gr-4's shim deletes, and two between eval scorers' import headers (`eval_common_ground_run.py`/`eval_discovery_run.py`, `eval_spec_create_gate_run.py`/`eval_spec_triage_advisory_run.py`). Remove them with the full suite green before and after and no test file changed.

Owner decision (2026-12-12, attended review round 2): gr-4 and gr-5 removed the cli.py clones; two new clones sit between test files where gr-5 dropped setup lines (`test_guard_block.py`/`test_rubric_block.py`, `test_guard_decisions.py`/`test_intake_authorization.py`). rv-1 may change those four test files to remove them, keeping every test and assertion.

**RED:** stand-in: `rubric check --spec guard-removal --base b65d1ca --skip red`'s `duplication` record fails before the change
**RED files:** none

**Acceptance criteria:**
- [ ] The `duplication` record of `rubric check --base b65d1ca` passes.

### guard-removal-rv-2: review fix, new functions over CCN 15

**Skill:** fullstack-dev-skills:python-pro
**Docs:** none
**Depends on:** none
**Type:** refactor
**Files:** runtime/rubric/decisions.py, runtime/rubric/tally.py, scripts/eval_common.py, runtime/tests/test_rubric_moved_guard_commands.py
**Allow:** none
**Allow break:** none

`rubric check`'s `complexity` record (gating) failed with 5 new functions over CCN 15: `runtime/rubric/decisions.py::_ruling` (17), `runtime/rubric/tally.py::tally` (19), `scripts/eval_common.py::inputs` (16) and `::transcript_checks` (33), each moved verbatim by gr-1 or gr-8, and `runtime/tests/test_rubric_moved_guard_commands.py::test_deny_set_blocks_every_rubric_decide_form` (24). Bring each under CCN 15 with the full suite green before and after and no test file changed.

Owner decision (2026-12-12): refactor all five. rv-2 may change `test_rubric_moved_guard_commands.py` to split that test into a parametrised table with the same cases; no other test file changes.

**RED:** stand-in: `rubric check --spec guard-removal --base b65d1ca --skip red`'s `complexity` record fails before the change
**RED files:** none

**Acceptance criteria:**
- [ ] The `complexity` record of `rubric check --base b65d1ca` passes.

---

### guard-removal-rv-3: review fix, overall coverage fell

**Skill:** fullstack-dev-skills:python-pro
**Docs:** none
**Depends on:** gr-5
**Type:** refactor
**Files:** runtime/rubric/docs.py, runtime/rubric/decisions.py, runtime/rubric/plan.py, runtime/rubric/gitutil.py, runtime/rubric/settings.py, runtime/rubric/cli.py, runtime/tests/*, plugin/runtime/rubric.pyz, plugin/runtime/guard.pyz
**Allow:** none
**Allow break:** none

`rubric check`'s `overall-coverage` record (gating) failed: overall coverage fell from 92.2% at the base to 89.1% at head. The commands gr-4 and gr-5 removed left code nothing reaches: in `runtime/rubric/docs.py` the docs-affected statuses, waivers and gate refusals; parts of `decisions.py`, `plan.py`, `gitutil.py` and `settings.py`; and test helpers no test calls any more. Delete what nothing calls (checked with a search for each name across `runtime/`, `scripts/` and `plugin/`), keeping every test and assertion, with the full suite green before and after.

Owner decision (2026-12-12, attended review round 2): rv-3 may delete unused helpers from test files; it deletes no test.

**RED:** stand-in: `rubric check --spec guard-removal --base b65d1ca --skip red`'s `overall-coverage` record fails before the change
**RED files:** none

**Acceptance criteria:**
- [ ] The `overall-coverage` record of `rubric check --base b65d1ca` passes.

### guard-removal-rv-4: review fix, grader findings C2, C4 and C9

**Skill:** fullstack-dev-skills:python-pro
**Docs:** plugin/references/specs/launch.md
**Depends on:** none
**Type:** test
**Files:** runtime/rubric/batches.py, runtime/rubric/decisions.py, runtime/rubric/metrics.py, plugin/references/specs/launch.md, runtime/tests/test_rubric_goal_write_denies.py, runtime/tests/test_guard_batches.py, plugin/runtime/rubric.pyz, plugin/runtime/guard.pyz
**Allow:** tests/test_guard_batches.py::test_deny_set_blocks_every_way_to_approve_a_rewrite
**Allow break:** none

Owner decision (2026-12-12, attended review round 3): fix the code grader's flag-only findings in two batches; this is the first.

- C4: `runtime/rubric/batches.py::_edit_denies` refuses a `text.ticketsDir` that is not a non-empty string, or that holds a character a permission rule reads specially (`(`, `)`, `*`, `?`, `[`, `]`), with a `GuardError` naming the key, as `claude_args` does for the `goal.*` keys.
- C2: drop the three `allow-rewrite` deny rules from `runtime/rubric/batches.py::DENY` and from launch.md's table and example, as gr-4 planned; the test that pins them goes.
- C9: `decisions.py` and `metrics.py` default `tool` to `"rubric"`; the docstrings of `decisions.latest` and `last_records` and the module docstring describe the store as it is now.

**RED:** new `runtime/tests/test_rubric_goal_write_denies.py::test_a_tickets_dir_a_rule_cannot_hold_is_refused`. Run: the runtime test command with that file.
**RED files:** runtime/tests/test_rubric_goal_write_denies.py

**Acceptance criteria:**
- [ ] A `text.ticketsDir` of `5`, `["x"]`, `tickets(1)`, `tick*` or `t?ckets` makes `rubric launch` exit 1 with one line naming `text.ticketsDir`, and prints no command.
- [ ] `DENY` and launch.md hold no `allow-rewrite` rule.
- [ ] No `tool="guard"` default is left in `runtime/rubric/`, and no docstring there names `standing`.

### guard-removal-rv-5: review fix, grader findings C1, C8 and C10

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** none
**Depends on:** guard-removal-rv-4
**Type:** test-gap
**Files:** runtime/tests/test_guard_batches.py, scripts/tests/test_prior_rulings_text.py, scripts/tests/test_eval_shared_helpers.py, scripts/tests/test_changelog_guard_removal.py, runtime/tests/test_rubric_test_patterns_key.py, runtime/tests/test_guard_shims.py, runtime/tests/test_guard_shim_usage.py, runtime/rubric/batches.py, runtime/rubric/settings.py, plugin/runtime/rubric.pyz, plugin/runtime/guard.pyz
**Allow:** none
**Allow break:** none

Owner decision (2026-12-12, attended review round 3): the second batch of the code grader's findings.

- C1: `test_review_shows_prior_rulings_flag_only` also asserts AC21's "never overwrites the committed file" and "only the Accept step exports over it"; `test_scorers_import_the_shared_module` also asserts each scorer imports `eval_common`; the AC24 changelog test checks each removed command is listed under removed and each moved command as `rubric <cmd>`. Each still fails at its ticket's parent, so `red` holds.
- C8: tests for an empty `rubric.testPatterns` (counts as set, default convention) and for `guard` with no arguments (usage on stderr, exit 2).
- C10: `runtime/rubric/batches.py::_strings` keeps v0.5.4's reading of an empty value and hands the rest to `runtime/rubric/settings.py::strings`, so the type check lives in one place.

**RED:** new tests in `runtime/tests/test_rubric_test_patterns_key.py` and `runtime/tests/test_guard_shims.py` for the C8 edge cases; they pass at once (a test gap: the code already handles both). The C1 assertions are checked by running each tightened test at its ticket's parent.
**RED files:** none

**Acceptance criteria:**
- [ ] The three tightened tests pass at HEAD, and `rubric check`'s `red` still passes for gr-7, gr-8 and gr-9.
- [ ] Both edge-case tests pass.
- [ ] `batches.py` has no list-of-strings check of its own; the `goal.*` refusal names the config file, as the owner ruled (2026-12-12), and the `goal.*` tests pass with that text.

---

### guard-removal-rv-6: review fix, overall coverage back to the base

**Skill:** fullstack-dev-skills:test-master
**Docs:** none
**Depends on:** guard-removal-rv-5
**Type:** test-gap
**Files:** scripts/tests/test_eval_intake_severity.py, scripts/tests/test_eval_discovery_run.py, scripts/tests/test_eval_common_ground_run.py
**Allow:** none
**Allow break:** none

Owner decision (2026-12-12, after the round-3 result): add coverage tests rather than change the check. `overall-coverage` failed at 90.4% against 92.2% at the base. The severity, discovery and common-ground scorers were tested only by shell suites, which coverage does not see; their cases move into pytest, in process, with the shell suites' fixtures and assertions.

**RED:** none (test-gap: the scorers already behave as the shell suites assert).
**RED files:** none

**Acceptance criteria:**
- [ ] The `overall-coverage` record of `rubric check --base b65d1ca` passes.

---

## Proposed tracker changes

Changes `spec:create` may not make on its own (create, split, close, transition, membership, labels), new issues a goal run found, and debt follow-ups. Nothing here is written to the tracker until the owner approves it, usually at `spec:complete`.

| # | Change | Plain example | Files | Duplicate check |
|---|--------|---------------|-------|-----------------|
| 1 | `rubric check --allow` accepts a whole test file, and refuses a name that matches no test instead of allowing nothing | `--allow runtime/tests/test_x.py::test_a` matches nothing (ids are `tests.test_x.test_a`), and gr-4 needs about 450 single entries | runtime/rubric/junit.py::match, ::removed_or_skipped | None in the plan; no open issue matches "allow" |
| 2 | Dead code the guard leaves in rubric: `docs.py` `statuses`, `summary_part`, `plan_waivers`, `write_waivers`, `gate_refusals`; `specstatus.py` `collect`'s `live` and `gate` parameters and the rollup branch | spec:review's metrics flag them as unused after gr-5 | runtime/rubric/docs.py, runtime/rubric/specstatus.py | None; overlaps gr-10 |
| 3 | Rename `runtime/tests/test_guard_*.py` files that now test `rubric` | `test_guard_spec_index.py` tests `rubric spec-index` | runtime/tests/ | gr-10 |
| 4 | `rubric spec-status` counts the `## Left out of red` table's rows as Blocked rows | intake-rubric shows `blocked 2` under a passed result | runtime/rubric/specstatus.py::review_gate | Found at intake-rubric completion |
| 5 | The spec-create-gate eval entry and scorer still describe the gate's refusal | `CHANGELOG.md` `[Unreleased]` Added says it "scores ... the gate's refusal" | scripts/eval_spec_create_gate_run.py, evals/ | gr-9 open point |
| 6 | `batches._strings` duplicates `settings.strings` with v0.5.4 semantics | an empty `goal.deny` becomes `[]` in one, refused in the other | runtime/rubric/batches.py | Overview "Debt in scope" |
| 7 | `docs/current-state.json` still names `scripts/eval_workflow_run.py` and `scripts/test-eval-workflow.sh` | rebuilt by `spec:current` after the spec merges | docs/current-state.json | None |

---

## Open questions

Questions a skill or ticket needed answered that no one could answer during the run. Each blocks its ticket as `Blocked: question`; a goal run adds the row with `rubric block <ticket> "question: ..." --question "<question>"`.

| # | Ticket | Question | Asked by |
|---|--------|----------|----------|
| 1 | gr-3 | gr-3 (d6f66cf) was committed with `scripts-test` failing: the plan's goal-prompt template wording "The guard was removed in v0.6.0" broke `scripts/tests/test_rubric_block_text.py::test_no_guard_word_outside_the_ticket_guard[goal-prompt.md]`. The one-line fix ("the ticket guard was removed in v0.6.0") rides in gr-7's commit, since history is never rewritten. Accept that, or want it split out? | goal run, gr-3 |
| 2 | gr-4 | gr-4 needs the moved-command tests (test_guard_review.py's ruling messages, test_guard_tally.py usage lines, test_guard_spec_index.py, test_guard_current_state.py, test_guard_docs.py, test_guard_plan_check.py's archive test) to expect rubric's wording instead of guard's, as the plan's step says; auto mode refused that edit as weakening tests. Allow it (re-apply .git/rubric/blocked/gr-4.patch and the untracked tarball, then finish the switch), or rule another way? | rubric block |
