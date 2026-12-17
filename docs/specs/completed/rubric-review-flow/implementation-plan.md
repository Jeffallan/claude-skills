# Rubric review flow implementation plan

**Spec:** rubric-review-flow
**Status:** Draft, waiting for owner approval

## Summary

| Metric | Value |
|--------|-------|
| **Tickets** | 12 |
| **Branch** | `spec/rubric-review-flow` |
| **Verification** | `make guard-check`, `make validate`, `make guard-test`, `make scripts-test`, the `scripts/test-*.sh` loop from `verify` |

Built and reviewed on the plugin pinned at this plan's commit (overview, owner decision 9): every ticket runs today's `ticket:execute` and `ticket:complete`, so each section keeps the `Docs:`, `RED files:` and `Proved:` lines the pinned guard needs.

**The pin moved for review round 5.** On 2026-12-11 the owner moved the review's plugin pin (`.claude/worktrees/plugin-pin`) from 06061d5 to c245513, the rv-6 commit, so `rubric check` runs with rv-5 (the duplication check skips Markdown) and rv-6 (a file the coverage report names is measured). Rounds 0 to 4 ran on 06061d5. On 2026-12-11 the owner moved it again, from c245513 to 9e67ce5, the rv-8 commit, for review round 7, so the review runs rv-8's `doc-removed-names` fix (the root README.md counts as a doc). Before round 7 ran, the owner moved it once more, to 1e80b70, the rv-11 commit, so round 7 runs rubric with rv-10 and rv-11: only the named tests at each parent, one cached run per commit, and red once at the end.

**Test files across tickets.** RED freezes every test file a ticket changed before its RED, and a later ticket may only add lines to it. So each ticket's RED tests go in new files of its own (listed on its `RED files:` line), and its edits to the shared suites (`scripts/test-command-rules.sh`, `scripts/test-review-wiring.sh`, `scripts/test-plugin-tree.sh` and the existing `runtime/tests` files named below) are made after RED, as part of the implementation, so no ticket freezes a file a later one must change. List each such edit in the ticket's summary under Tests added after RED, with "owner decision 17" as the reason.

Note on decision 17: Claude proposed this rule while the goal prompt was being written, and the owner approved it afterwards, on 2026-12-10. It was not an owner decision at planning time, although the goal prompt numbers it with the owner decisions and the Completion Status notes cite it as "owner decision 17".

**A test removed outside every ticket.** Commit 5b2461f (the goal hand-off rework, no `Ticket:` trailer) removed `runtime/tests/test_guard_batches.py::test_kickoff_says_a_check_that_needs_a_ticket_outside_the_batch_counts_as_skipped` when the kickoff stopped on the Completion Status table alone. Review round 4 passes it to `rubric check` with `--allow`. Judgment item C6 flagged this commit as belonging to no ticket.

**Archives.** Any change under `runtime/` needs `make guard` in the same commit: it rebuilds both `plugin/runtime/guard.pyz` and `plugin/runtime/rubric.pyz`, and `make guard-check` fails otherwise.

---

## Completion Status

| Ticket | Status | Completed Date | Notes |
|--------|--------|----------------|-------|
| rrf-1 | Done | 2026-12-10 | RED `cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/test_spec_acceptance_text.py -q -p no:cacheprovider` exit 1; GREEN `cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/test_spec_acceptance_text.py -q -p no:cacheprovider` exit 0; tests sha256 8d2d054ba80e (1 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated workflow/spec-create.md |
| rrf-10 | Done | 2026-12-10 | RED `cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/test_rubric_callers_text.py -q -p no:cacheprovider` exit 1; GREEN `cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/test_rubric_callers_text.py -q -p no:cacheprovider` exit 0; tests sha256 c8faf2792ed9 (1 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; shared asserts updated after RED (owner decision 17): scripts/test-command-rules.sh, scripts/test-plugin-tree.sh; ruff-format reflowed one line of the RED file at commit, no assertion changed |
| rrf-2 | Done | 2026-12-10 | RED `cd runtime && uv run --no-project --with pytest python -m pytest tests/test_goal_without_guard.py -q -p no:cacheprovider` exit 1; failed tests: not checked; GREEN `cd runtime && uv run --no-project --with pytest python -m pytest tests/test_goal_without_guard.py -q -p no:cacheprovider` exit 0; tests sha256 84045f2868fc (2 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated GOAL_RUNS.md, TRACKER_SETUP.md, WORKFLOW_COMMANDS.md, operations/configuration.md, security/security.md, workflow/ticket-complete.md, workflow/ticket-execute.md; checked architecture/api-reference.md (cites DEFAULTS for guard.greenFailLimit and kickoff only through run-batches steps; no goal.allow default or kickoff wording is quoted, read lines 94-106 and 165-195), architecture/data-model.md (describes the marker and evidence records the guard code still writes; rrf-2 changes no record field, read lines 60-135), architecture/external-integrations.md (names no goal.allow default, ticket-guard skill, marker start or hook behaviour rrf-2 changes; grep found no such claim), architecture/file-tree.md (cites DEFAULTS only for the specsRoot default docs/specs, unchanged), domain/glossary.md (cites DEFAULTS for specsRoot and kickoff for the goal-run definition; neither the default nor the definition changed), domain/user-model.md (describes session claims made by guard marker start and the hooks, which the guard still does; rrf-2 only stops the ticket commands calling it), security/authorization.md (permission matrix for guard operations OP-001 to OP-042, whose code rrf-2 leaves unchanged; read lines 60-130), system-description.md (the Guard component stays wired through spec:review and spec:complete; the guardrails line in section 3 is folded at spec:complete, which updates the description for each spec); shared asserts updated after RED (owner decision 17): runtime/tests/test_guard_batches.py, runtime/tests/test_intake_features.py, scripts/test-command-rules.sh |
| rrf-3 | Done | 2026-12-10 | RED `cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/test_rubric_block_text.py -q -p no:cacheprovider` exit 1; GREEN `cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/test_rubric_block_text.py -q -p no:cacheprovider` exit 0; tests sha256 e010ea1fb7ef (1 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated GOAL_RUNS.md, WORKFLOW_COMMANDS.md, workflow/ticket-complete.md, workflow/ticket-execute.md |
| rrf-11 | Done | 2026-12-10 | RED `cd runtime && uv run --no-project --with pytest python -m pytest tests/test_rubric_files_lines.py -q -p no:cacheprovider` exit 1; failed tests: not checked; GREEN `cd runtime && uv run --no-project --with pytest python -m pytest tests/test_rubric_files_lines.py -q -p no:cacheprovider` exit 0; tests sha256 fddd60885924 (2 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated architecture/api-reference.md, operations/configuration.md, security/security.md, workflow/spec-review.md; checked architecture/data-model.md (cites settings.write for guard.testPatterns; rrf-11 does not change write), architecture/external-integrations.md (related doc only; grep for outside-plan, ticket-status, specsRoot and Files: finds no claim about how the ticket checks read the plan), architecture/file-tree.md (related doc only; grep for outside-plan, ticket-status, specsRoot and Files: finds no claim about how the ticket checks read the plan), domain/features.md (related doc only; grep for outside-plan, ticket-status, specsRoot and Files: finds no claim about how the ticket checks read the plan), domain/glossary.md (cites spec_dir for the Spec term: a folder under todo/ or completed/, still true with the sha argument), domain/user-model.md (related doc only; grep for outside-plan, ticket-status, specsRoot and Files: finds no claim about how the ticket checks read the plan), flows/user-flow.md (related doc only; grep for outside-plan, ticket-status, specsRoot and Files: finds no claim about how the ticket checks read the plan), intake-findings.md (cites spec_dir for the path-segment finding; spec_dir still calls require_path_segment first), security/authorization.md (related doc only; grep for outside-plan, ticket-status, specsRoot and Files: finds no claim about how the ticket checks read the plan), system-description.md (cites settings.get for rubric gate keys read at HEAD; get is unchanged) |
| rrf-12 | Done | 2026-12-10 | RED `cd runtime && uv run --no-project --with pytest python -m pytest tests/test_rubric_docs_group.py -q -p no:cacheprovider` (with `$RUBRIC_TOOLS/bin` on PATH) exit 1, 9 of 9 failed on assertions; GREEN `cd runtime && uv run --no-project --with pytest python -m pytest tests/test_rubric_docs_group.py tests/test_rubric_docs_after_red.py tests/test_rubric_docs_check.py -q -p no:cacheprovider` exit 0; RED run directly, not through `guard run red`, since rrf-2 took the guard out of goal runs; ruff-format dropped one trailing blank line of the RED file after RED, no assertion changed; tests added after RED in runtime/tests/test_rubric_docs_after_red.py: test_a_user_facing_name_no_doc_mentions_fails and test_probe_finds_a_tool_whose_help_exits_nonzero, each exit 1 at 563c49a; `_probe` reads stdout only, since uvx and npx name a missing tool on stderr; shared assert updated after RED (owner decision 17): runtime/tests/test_rubric_docs_check.py; docs: updated architecture/api-reference.md, architecture/external-integrations.md, operations/configuration.md; Proposed tracker change 4 added |
| rrf-9 | Done | 2026-12-10 | RED `cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/test_eval_judgment.py tests/test_review_anchors.py -q -p no:cacheprovider` exit 1; failed tests: not checked; GREEN `cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/test_eval_judgment.py tests/test_review_anchors.py -q -p no:cacheprovider` exit 0; tests sha256 182368e3a717 (2 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated domain/features.md; checked architecture/api-reference.md (related doc only; names no eval scorer, evals/ folder or judgment item), architecture/data-model.md (related doc only; names no eval scorer, evals/ folder or judgment item), domain/glossary.md (grep finds an eval term but no claim about the scorer set or its outputs that rrf-9 changes), domain/user-model.md (related doc only; names no eval scorer, evals/ folder or judgment item), flows/user-flow.md (related doc only; names no eval scorer, evals/ folder or judgment item), security/authorization.md (related doc only; names no eval scorer, evals/ folder or judgment item), system-description.md (the Eval scorers row covers scripts/eval_*.py run through make eval-*, which eval_judgment_run.py and make eval-judgment fit), workflow/spec-complete.md (cites Makefile::dev for make dev; rrf-9 only adds the eval-judgment target); deviations: the clean re-run ran the verify commands after git add -A inside the guard's worktree (Proposed tracker change 3); the manifest_errors and main tests sit in scripts/tests/test_eval_judgment_main.py, added after RED for helpers this ticket created, so no baseline can run them |
| rrf-4 | Done | 2026-12-10 | RED `cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/test_review_judgment_text.py -q -p no:cacheprovider` exit 1; GREEN `cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/test_review_judgment_text.py -q -p no:cacheprovider` exit 0; tests sha256 589afc85b7ec (1 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated WORKFLOW_COMMANDS.md, workflow/spec-review.md; shared asserts updated after RED (owner decision 17): scripts/test-command-rules.sh, scripts/test-review-wiring.sh; README.md and WORKFLOW_COMMANDS.md updated beyond the Docs line |
| rrf-5 | Done | 2026-12-10 | RED `cd runtime && uv run --no-project --with pytest python -m pytest tests/test_rubric_spec_status_gate.py -q -p no:cacheprovider` exit 1; failed tests: not checked; GREEN `cd runtime && uv run --no-project --with pytest python -m pytest tests/test_rubric_spec_status_gate.py -q -p no:cacheprovider` exit 0; tests sha256 a10752bfa87d (2 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated architecture/api-reference.md, architecture/external-integrations.md, domain/features.md, domain/glossary.md, intake-existing-docs.md, workflow/spec-status.md; checked architecture/data-model.md (related doc only; names no spec-status column, review result or README network claim), domain/user-model.md (related doc only; names no spec-status column, review result or README network claim), flows/user-flow.md (related doc only; names no spec-status column, review result or README network claim), operations/analytics-events.md (related doc only; names no network use of the plugin, spec-status gate or review result), operations/configuration.md (its semgrepConfig row already says p/default reaches the network; nothing on spec-status or the review result), security/authorization.md (related doc only; names no spec-status column, review result or README network claim), security/security.md (line 73 already says semgrep and osv-scanner reach the network; rrf-5 changes no security control), system-description.md (No network interface refers to the guard's command line, still true; the description is folded at spec:complete); shared asserts updated after RED (owner decision 17): runtime/tests/test_rubric_moved_commands.py, two spec-status tests and one renamed; ruff-format wrapped one line of runtime/rubric/specstatus.py at commit, archives rebuilt and guard-check exit 0 after it |
| rrf-6 | Done | 2026-12-10 | RED `cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/test_review_doc_writer_text.py -q -p no:cacheprovider` exit 1, 3 of 3 failed on assertions; GREEN `cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/test_review_doc_writer_text.py -q -p no:cacheprovider` exit 0; RED run directly, not through `guard run red`; the writer step is `### Docs, after a pass` at the end of Step 3, so the step numbers `test_goal_handoff_text.py` pins stay; docs: updated workflow/spec-review.md |
| rrf-7 | Done | 2026-12-10 | RED `cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/test_review_docs_grader_text.py -q -p no:cacheprovider` exit 1, 3 of 3 failed on assertions; GREEN `cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/test_review_docs_grader_text.py -q -p no:cacheprovider` exit 0; RED run directly, not through `guard run red`; the D1 grader writes review/judgment-docs-d1.md and the session merges it into review/judgment-docs.md; shared asserts restored after RED (owner decision 17): scripts/test-command-rules.sh; docs: updated workflow/spec-review.md |
| rrf-8 | Done | 2026-12-10 | RED `cd runtime && uv run --no-project --with pytest python -m pytest tests/test_rubric_mermaid.py -q -p no:cacheprovider` (with `$RUBRIC_TOOLS/bin` on PATH) exit 1, 4 of 4 failed on assertions, and `cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/test_complete_description_text.py -q -p no:cacheprovider` exit 1, 4 of 5 failed (the spec:current guard holds before and after); GREEN both commands plus tests/test_rubric_mermaid_after_red.py exit 0; RED run directly, not through `guard run red`; test added after RED in runtime/tests/test_rubric_mermaid_after_red.py: test_a_browser_that_will_not_start_is_not_measured, exit 1 at 85d2119; item 6 commits the description on its own before the completion commit, for its Intake: trailer; shared asserts flipped after RED (owner decision 17): scripts/test-command-rules.sh, the broad-claims block removed with the item it checked; docs: updated workflow/spec-complete.md, WORKFLOW_COMMANDS.md, architecture/external-integrations.md, and architecture/api-reference.md beyond the Docs line |
| rubric-review-flow-rv-1 | Done | 2026-12-10 | RED `cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/test_eval_judgment_main.py -q -p no:cacheprovider -k "no_runs or no_cases"` exit 1, 2 of 2 failed (ZeroDivisionError on no runs, exit 1 on no cases); GREEN `cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/test_eval_judgment_main.py tests/test_eval_judgment.py -q -p no:cacheprovider` exit 0 and `cd runtime && uv run --no-project --with pytest python -m pytest tests/test_rubric_docs_group.py -q -p no:cacheprovider` exit 0; tests added after RED: the two doc-user-names branch tests in runtime/tests/test_rubric_docs_group.py, coverage for branches that already existed, passing at 368e284 |
| rubric-review-flow-rv-2 | Done | 2026-12-10 | RED (stand-in) `! git grep -n "shuffled-tests" -- plugin docs/workflow` exit 1 (review.md:80) and `ls runtime/tests/*_after_red.py` listed 2 files; GREEN the same grep exit 0, no `_after_red.py` file left, and `cd runtime && uv run --no-project --with pytest python -m pytest tests/test_rubric_docs_group.py tests/test_rubric_mermaid.py -q -p no:cacheprovider` (with `$RUBRIC_TOOLS/bin` on PATH) exit 0, 18 passed with the 3 moved tests under their old names; docs/workflow/spec-review.md never named `shuffled-tests`, so it is unchanged |
| rubric-review-flow-rv-3 | Done | 2026-12-10 | RED (stand-in) `lizard -C 15 -w runtime/rubric/plan.py runtime/rubric/specstatus.py scripts/eval_judgment_run.py` exit 1 (read_changed 32, dependency_problems 19, collect 44, score 20); GREEN the same command exit 0, full suite passed before (at 8d78166) and after (1757 passed); helpers extracted in the same modules, public names and signatures unchanged, `make guard` run; tests added after RED: characterization tests runtime/tests/test_guard_tally.py::test_a_same_level_heading_closes_the_changed_section and runtime/tests/test_guard_spec_status.py::test_a_failed_pr_lookup_shows_unknown_and_keeps_the_state, for two branches no test reached, both passing at 8d78166 (no fix, a refactor); test diff removes 0 lines; both test files sit outside the ticket's Files line |
| rubric-review-flow-rv-4 | Done | 2026-12-10 | RED (stand-in) `jscpd --min-tokens 50 --exit-code 1 --silent runtime/tests/test_rubric_docs_group.py runtime/tests/test_rubric_mermaid.py scripts/tests/test_eval_judgment.py scripts/tests/test_eval_judgment_main.py` exit 1 (2 clones); GREEN same command exit 0 (0 clones); test diff only drops the copies and adds two imports |
| rubric-review-flow-rv-5 | Done | 2026-12-11 | RED `cd runtime && PATH="$HOME/.cache/rubric-tools/bin:$PATH" uv run --no-project --with pytest python -m pytest tests/test_rubric_duplication_markdown.py -q -p no:cacheprovider` exit 1; GREEN `cd runtime && PATH="$HOME/.cache/rubric-tools/bin:$PATH" uv run --no-project --with pytest python -m pytest tests/test_rubric_duplication_markdown.py -q -p no:cacheprovider` exit 0; tests/test_rubric_structure.py unchanged and passing (22 passed with the new test) |
| rubric-review-flow-rv-6 | Done | 2026-12-11 | RED `cd runtime && PATH="$HOME/.cache/rubric-tools/bin:$PATH" uv run --no-project --with pytest python -m pytest tests/test_rubric_coverage_continuation.py -q -p no:cacheprovider` exit 1 (2 failed, not measured on src/config.py); GREEN same command exit 0; tests/test_rubric_coverage.py unchanged and passing (29 passed with the new tests) |
| rubric-review-flow-rv-7 | Done | 2026-12-11 | RED `cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/test_review_leftovers_text.py -q -p no:cacheprovider` exit 1 (7 failed); GREEN same command exit 0; tests/test_goal_handoff_text.py unchanged and passing |
| rubric-review-flow-rv-8 | Done | 2026-12-11 | RED `cd runtime && PATH="$HOME/.cache/rubric-tools/bin:$PATH" uv run --no-project --with pytest python -m pytest tests/test_rubric_docs_readme_removed.py -q -p no:cacheprovider` exit 1 (1 failed) and `cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/test_review_rv8_text.py -q -p no:cacheprovider` exit 1 (6 failed); GREEN same commands exit 0; tests/test_rubric_docs_group.py and tests/test_review_leftovers_text.py unchanged and passing; `rubric check --docs --base c02d17c` doc-removed-names passed, no doc mention changed |
| rubric-review-flow-rv-9 | Done | 2026-12-11 | RED `cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/test_suite_parallel_text.py -q -p no:cacheprovider` exit 1 (3 failed); GREEN same command exit 0; make guard-test 1762 passed in 63 s (was about 5.5 min); coverage command in a scratch worktree exit 0 in 72 s, line rate 88.5% |
| rubric-review-flow-rv-10 | Done | 2026-12-11 | RED `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_red_named.py tests/test_rubric_shared_run.py tests/test_rubric_cache.py -q -p no:cacheprovider` exit 1 (4 failed); GREEN same exit 0; updated existing tests: none |
| rubric-review-flow-rv-11 | Done | 2026-12-11 | RED `cd runtime && PATH="$HOME/.cache/rubric-tools/bin:$PATH" PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_skip.py -q -p no:cacheprovider` exit 1 (3 failed) and `cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/test_review_red_at_end_text.py -q -p no:cacheprovider` exit 1 (4 failed); GREEN same commands exit 0; updated existing tests: none |
| rubric-review-flow-rv-12 | Done | 2026-12-11 | RED (stand-in) `lizard -C 15 -w runtime/rubric/cli.py` exit 1 (cmd_check CCN 20) and `semgrep scan --config p/default --severity ERROR --error --disable-nosem --metrics=off -q runtime/rubric/gitutil.py` exit 1; GREEN both exit 0; no test changed (1770 runtime tests pass) |
| rubric-review-flow-rv-13 | Done | 2026-12-11 | RED `cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/test_review_round8_docs_text.py -q -p no:cacheprovider` exit 1 (9 failed); GREEN same exit 0; with an empty `PUPPETEER_CACHE_DIR` the documented `npm exec --prefix` command installed chrome-headless-shell 158.0.8127.88 and mmdc 12.2.0 rendered a diagram, exit 0; tests/test_review_rv8_text.py and scripts/test-command-rules.sh updated to the corrected text |
| rubric-review-flow-rv-14 | Done | 2026-12-11 | RED (stand-in) `jscpd --min-tokens 50 --exit-code 1 --silent scripts/tests/test_review_round8_docs_text.py scripts/tests/test_review_rv8_text.py` exit 1 (1 clone); GREEN same command exit 0; the test diff only drops the copies and adds one import |
| rubric-review-flow-rv-15 | Done | 2026-12-11 | RED tests/test_goal_verify_once_text.py exit 1 (2 failed); GREEN exit 0; none |
| rubric-review-flow-rv-16 | Done | 2026-12-11 | RED tests/test_goal_one_green_text.py exit 1 (4 failed); GREEN exit 0; RED section split fixed |
| rubric-review-flow-rv-17 | Done | 2026-12-11 | RED tests/test_goal_rereads_text.py exit 1 (5 failed); GREEN exit 0; none |
| rubric-review-flow-rv-18 | Done | 2026-12-11 | RED tests/test_no_guard_era_text.py exit 1 (5 failed); GREEN exit 0; RED assertion reworded |
| rubric-review-flow-rv-19 | Done | 2026-12-11 | RED tests/test_finish_checks_text.py exit 1 (3 failed); GREEN exit 0; none |
| rubric-review-flow-rv-20 | Done | 2026-12-11 | RED tests/test_human_voice_after_writer_text.py exit 1 (4 failed); GREEN exit 0; also fixed spec:complete wording |
| rubric-review-flow-rv-21 | Done | 2026-12-11 | RED (stand-in) targets 44/31/28 s; GREEN 18 s or less; floor now other full-check tests |
| rubric-review-flow-rv-22 | Done | 2026-12-11 | RED `tests/test_guard_batches_fresh.py` exit 1 (2 failed); GREEN exit 0; also fixed WORKFLOW_COMMANDS.md |
| rubric-review-flow-rv-23 | Done | 2026-12-11 | RED `tests/test_rubric_cache_lru.py` exit 1 (6 failed); GREEN exit 0; red flip detected via git diff |
| rubric-review-flow-rv-24 | Done | 2026-12-11 | RED (stand-in) 2/300 fail under load; GREEN 0/300; timing flake not reproduced here |
| rubric-review-flow-rv-25 | Done | 2026-12-11 | RED 3 files exit 1 (11 of 12 failed; controls: test_every_red_file_test_named_lists_nothing); GREEN exit 0; docs fixes folded in |
| rubric-review-flow-rv-26 | Done | 2026-12-11 | RED tests/test_rrf10_defines_rubric_text.py exit 1 (10 of 10 failed; controls: none); GREEN exit 0; execute.md excluded, no moved call at HEAD |

`ticket:complete` updates a row and commits it with the ticket, so the table holds no SHAs; `git log --grep "Ticket: <ID>"` finds the commit. Notes carry the evidence summary from `guard summary`. `guard block` writes Blocked rows and commits each one on its own.

---

## Execution Order

| # | Ticket | Summary | Risk | Dependencies |
|---|--------|---------|------|--------------|
| 1 | rrf-1 | Overview template gains "Acceptance and flows"; plan criteria cite AC IDs | Low | None |
| 2 | rrf-10 | Plugin calls `rubric` for docs-check, current-state, spec-index, spec-status, docs-drift | Low | None |
| 3 | rrf-2 | Goal run is test, code and a `Ticket:` commit; no guard, docs or waiver steps | High | rrf-10 |
| 4 | rrf-3 | Blocked tickets through `rubric block` | Medium | rrf-2 |
| 5 | rrf-11 | The plan feeds `rubric check`; `Files:` lines; specsRoot at HEAD | Medium | rrf-1, rrf-10 |
| 6 | rrf-12 | `rubric check --docs` group | High | rrf-1, rrf-10 |
| 7 | rrf-9 | Anchors, judgment grader procedure, eval scorer, gold manifest | Medium | None |
| 8 | rrf-4 | `spec:review` rewritten: rubric check, then the code grader | Medium | rrf-9, rrf-11 |
| 9 | rrf-5 | Pass rule, fix rounds, `review/result.md`, gate column, shim gate, README | High | rrf-4, rrf-11 |
| 10 | rrf-6 | Doc writer step after the code passes | Low | rrf-5, rrf-12 |
| 11 | rrf-7 | Docs graders, D1 on its own | Medium | rrf-1, rrf-5, rrf-6, rrf-9 |
| 12 | rrf-8 | `spec:complete`: description through the architect, Mermaid check, PR checklist, no docs:verify | High | rrf-7, rrf-10, rrf-12 |
| 13 | rubric-review-flow-rv-1 | The judgment scorer exits 2 on a manifest with no runs; doc-user-names branches tested (review C8) | Low | None |
| 14 | rubric-review-flow-rv-2 | review.md names the `shuffled` record; the two `_after_red` test files merge into their topic files (review C9) | Low | None |
| 15 | rubric-review-flow-rv-3 | Four functions this spec changed drop to CCN 15 or less (review complexity gate) | Medium | rubric-review-flow-rv-1 |
| 16 | rubric-review-flow-rv-4 | Two copied test helpers become imports (review duplication gate, round 1) | Low | None |
| 17 | rubric-review-flow-rv-5 | The duplication check skips Markdown (follow-up 8, owner ruling) | Low | None |
| 18 | rubric-review-flow-rv-6 | Changed-line coverage counts a file the report names as measured | Low | None |
| 19 | rubric-review-flow-rv-7 | Stale review text in the goal prompt, spec:status and spec:review, and the docs graders' gaps | Low | None |
| 20 | rubric-review-flow-rv-8 | `doc-removed-names` counts the root README.md as a doc; docs tool installs, the flagged docs branch and stale doc text | Low | None |
| 21 | rubric-review-flow-rv-9 | The suite and the coverage runs use parallel workers | Low | None |
| 22 | rubric-review-flow-rv-10 | RED runs only the named tests, one run per commit, results kept across runs | Medium | None |
| 23 | rubric-review-flow-rv-11 | RED runs once at the end of spec:review; spec:complete trusts the result | Medium | None |
| 24 | rubric-review-flow-rv-12 | cmd_check under CCN 15; the cache's build hash without importlib.resources | Low | None |
| 25 | rubric-review-flow-rv-13 | The browser mmdc needs, rubric keys for users and stale review docs | Low | None |
| 26 | rubric-review-flow-rv-14 | rv-13's text test imports rv-8's helpers instead of copying them | Low | None |
| 27 | rubric-review-flow-rv-15 | Goal prompts run verify once per ticket | Low | None |
| 28 | rubric-review-flow-rv-16 | In goal mode one GREEN run and one summary per ticket | Low | None |
| 29 | rubric-review-flow-rv-17 | Fewer re-reads per ticket; one-line Notes | Low | None |
| 30 | rubric-review-flow-rv-18 | No guard-era text in plans, prompts and skills | Low | None |
| 31 | rubric-review-flow-rv-19 | `<finish>` runs only the checks rubric does not | Low | None |
| 32 | rubric-review-flow-rv-20 | Human-voice after the doc writer | Low | None |
| 33 | rubric-review-flow-rv-21 | End-to-end rubric tests share their real runs | Low | None |
| 34 | rubric-review-flow-rv-22 | `guard run-batches` starts a fresh process per batch | Low | None |
| 35 | rubric-review-flow-rv-23 | One LRU-bounded cache for rubric runs and verify commands | Low | None |
| 36 | rubric-review-flow-rv-24 | Three flaky tests: SIGPIPE under pipefail, elapsed time in a comparison, an unreadable failure | Low | None |
| 37 | rubric-review-flow-rv-25 | Every RED test is counted and named; a left-out test needs the owner's ruling | Medium | None |
| 38 | rubric-review-flow-rv-26 | rrf-10's vacuous RED test fails before rrf-10 | Low | None |

---

## Tickets

### rrf-1: spec:create writes "Acceptance and flows"

**Skill:** fullstack-dev-skills:prompt-engineer
**Docs:** docs/workflow/spec-create.md
**Depends on:** none
**Type:** stand-in

In `plugin/references/specs/templates/overview.md` (`## Template`), add `## 4. Acceptance and flows` after `## 3. Success criteria` and renumber Design to 5, Reuse 6, Debt in scope 7, Risks 8, Linked tickets 9. The section holds three tables, each with one filled example row:
- `| AC | Criterion | Test |`: IDs `AC1`, `AC2`, ...; each edge case is its own row; Test is `<test file>::<test name>` (what `runtime/rubric/junit.py::_normal` turns into a JUnit id), or a JUnit `classname.name` or unique dotted suffix (`::match`); a criterion a non-test check proves writes `stand-in: <command>`.
- `| Name | Where the user meets it |`: commands, flags, config keys and messages a user sees.
- `| Flow | Steps | AC |`: each flow cites the AC IDs that prove it.

Add Rules bullets: every success criterion maps to at least one AC row; each AC row names exactly one test or one `stand-in:` command. In `plugin/references/specs/templates/implementation-plan.md`, the template's acceptance criteria become `- [ ] <AC ID>: <one line>`, and a Rules bullet says a ticket's criteria cite the overview's AC IDs and never restate them (a fix ticket's plan-only criteria may stay plain lines). In `plugin/commands/spec/create.md`, Step 3's section list gains "acceptance and flows" and says AC tests use the form `rubric check --test` takes; Step 4's per-ticket reader returns AC-ID citations and the test-writer names its tests as the AC row's Test cell does. Reuse: the two templates; `junit.py::match` for the name form.

**RED:** new `scripts/tests/test_spec_acceptance_text.py` asserting the overview template holds `## 4. Acceptance and flows`, `| AC | Criterion | Test |`, `| Name | Where the user meets it |`, `| Flow | Steps | AC |`, `stand-in: <command>`, `## 5. Design` and `## 9. Linked tickets` and no `## 4. Design`; the plan template holds `- [ ] <AC ID>:`; create.md holds "acceptance and flows" and "rubric check --test". Run: `guard run red --type stand-in -- "cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/test_spec_acceptance_text.py -q -p no:cacheprovider"`
**RED files:** scripts/tests/test_spec_acceptance_text.py
**Proved:** not applicable (stand-in)

**Acceptance criteria:**
- [ ] The RED command passes.
- [ ] `grep -c '^## [0-9]' plugin/references/specs/templates/overview.md` prints 9.
- [ ] `uvx skill-linter@0.5.1 check --only markdown` exits 0.
- [ ] `grep -rnE '## [0-9]\. (Design|Reuse|Risks)' runtime plugin/commands scripts/*.sh` finds no reader of overview section numbers.

---

### rrf-10: the plugin calls rubric for the moved commands

**Skill:** fullstack-dev-skills:prompt-engineer
**Docs:** none (repo docs that still say `guard <cmd>` for these commands are listed for rrf-6's writer and the completion docs pass)
**Depends on:** none
**Type:** stand-in

Switch every call of `guard docs-check`, `guard current-state`, `guard spec-index`, `guard spec-status` and `guard docs-drift` (and their `.../runtime/guard.pyz" <cmd>` full-path forms) under `plugin/commands`, `plugin/references` and `plugin/agents` to `rubric <cmd>`. Files, from a grep at c02d17c: commands `common-ground.md`, `discovery/approve.md`, `intake.md`, `spec/complete.md` (Step 2 items 7 and 9), `spec/create.md` (Setup 6, Step 3), `spec/current.md`, `spec/diff.md`, `spec/review.md`, `spec/status.md`, `spec/triage.md`, `ticket/execute.md`; references `common-ground/file-management.md`, `intake/procedures/create-system-description.md`, `intake/rules.md`, `specs/assumptions.md`, `specs/layout.md`, `specs/templates/goal-prompt.md`, `specs/templates/overview.md`; agent `doc-writer.md`. Re-grep before editing. Intake files are in scope (owner decision 12); `plugin/skills/ticket-guard/**` is not (it documents the guard's own commands; guard-removal deletes it). `spec:status` moves too, and shows no "Ready to complete" until rrf-5's gate column (owner decision 11).

Define `rubric` the way `guard` is defined: "`rubric <command>` means `uv run -q --no-project --python ">=3.11" "${CLAUDE_PLUGIN_ROOT}/runtime/rubric.pyz" <command>`" with the shell-function sentence. Put it beside the guard line in files that still call other guard commands, and in place of it where none remains (re-grep each file). In `references/specs/launch.md` "The guard", add one sentence naming `runtime/rubric.pyz`. After RED, update the shared asserts: in `scripts/test-command-rules.sh` the spec:current Step 2 checks for `guard docs-check` and `guard current-state --check` become `rubric ...`; in `scripts/test-plugin-tree.sh` the "spec:current compiles the current state" grep accepts `rubric current-state`. Reuse: `runtime/rubric/cli.py::add_parser` already has every command.

**RED:** new `scripts/tests/test_rubric_callers_text.py`: no file under `plugin/commands`, `plugin/references` or `plugin/agents` matches `guard (docs-check|current-state|spec-index|spec-status|docs-drift)` or `guard\.pyz" (docs-check|...)`; every command file that calls one of the five through `rubric` also holds `runtime/rubric.pyz`; launch.md names `runtime/rubric.pyz`. Run: `guard run red --type stand-in -- "cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/test_rubric_callers_text.py -q -p no:cacheprovider"`
**RED files:** scripts/tests/test_rubric_callers_text.py
**Proved:** not applicable (stand-in)

**Acceptance criteria:**
- [ ] The RED command passes.
- [ ] `bash scripts/test-command-rules.sh && bash scripts/test-plugin-tree.sh` exit 0.
- [ ] `! grep -lF 'runtime/guard.pyz' plugin/commands/spec/status.md plugin/commands/spec/current.md plugin/commands/spec/diff.md` exits 0.
- [ ] `make validate` exits 0.

---

### rrf-2: the goal run does test, code and a Ticket: commit

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:prompt-engineer
**Docs:** docs/architecture/api-reference.md, docs/operations/configuration.md, docs/domain/glossary.md, docs/architecture/file-tree.md, docs/security/security.md, docs/GOAL_RUNS.md, docs/TRACKER_SETUP.md, docs/WORKFLOW_COMMANDS.md, docs/workflow/ticket-execute.md, docs/workflow/ticket-complete.md
**Depends on:** rrf-10
**Type:** test

Code: in `runtime/ticket_guard/batches.py::kickoff` and `::whole_kickoff`, delete "or a ticket-guard hook that reported it could not run (unreadable guard state, uv not found, or a hook error)" so the clause ends "...a spec-wide stop from <stops> in that file.", and add after it "A Blocked ticket is a normal finish: it needs no BLOCKED: line." (rubric-runtime-core follow-up 7). Keep the rest word for word, "Read that file first, and again after any compaction" included; `::DENY` is unchanged. In `runtime/rubric/settings.py::DEFAULTS`, `goal.allow` becomes `["Skill"]` (owner decision 15) and the ticket-guard comment goes. Run `make guard`.

Text:
- `plugin/commands/ticket/execute.md`: Step 2 drops `guard marker start`, the ticket-guard skill and the hooks check (keep the clean-tree check and the `Skill:` line). Step 4 writes the tests in the `RED files:` paths, typechecks them, runs them and keeps the failing command and exit code; keep the scratch-path, `review/repro/` and refactor-metrics wording ("did not run", "Not installed, so unmeasured:", "No metric tool ran (not installed:"), drop the freeze and tamper paragraph, and say `rubric check` reruns the named tests at the parent of the ticket's commit (`runtime/rubric/red.py::check`). Step 6 drops the Stop-hook sentence. Delete Step 6a and the summary's `**Docs:**` line. Keep "in one message", "its `RED files:` line", "never a scratch path" and "Changed during the run". Leave the `guard block` calls for rrf-3.
- `plugin/commands/ticket/complete.md` and `complete.yaml`: the ticket ID is required; drop marker status, rerun, red-replay, tamper-scan, summary and marker clear. Step 2 reruns the ticket's tests and the `verify` commands with exit codes and keeps the in-repo script check. The Done row's Notes are "RED `<cmd>` exit <n>; GREEN `<cmd>` exit 0" plus deviations. The commit rules and the `Ticket:` trailer are unchanged.
- `plugin/references/specs/unattended.md`: drop the marker, RED-record and companion-hook lines, the tamper/evidence/marker block bullet, both guard-hook BLOCKED stops, `guard tamper-scan --reason` and `guard summary --accept-lost-marker`, and "tamper flags and lost markers". Leave `guard gate` for rrf-5 and "Blocking a ticket" for rrf-3.
- `plugin/references/specs/templates/goal-prompt.md`: `<done_when>` 1 and `<final_report>` drop the human-voice pass; `<stops>` drops the two guard-hook bullets; `<context_hygiene>` stays word for word; leave `guard block` and `guard commit-plan` for rrf-3.
- `plugin/references/specs/templates/implementation-plan.md`: Notes come from the RED and GREEN commands; RED rule "test files unchanged in the diff"; RED files rule "so `rubric check`'s red gate carries them to the parent of the ticket's commit"; keep the `none` rule, the Proved rule and the `Docs:` line (`runtime/rubric/plan.py::REQUIRED` needs it).
- `plugin/references/specs/launch.md`: update both kickoff lines and the example; the allow rule says `goal.allow` defaults to `["Skill"]`; drop the hooks and marker sentences. `plugin/references/adapters/operations.md`: the `goal.allow` default cell.

After RED, update the shared tests the change breaks: `runtime/tests/test_guard_batches.py` (the `WHOLE` constant; `::test_every_call_allows_the_ticket_guard_skill` becomes a check that the default allows `Skill`; `::test_kickoff_reserves_blocked_for_spec_wide_stops`; the launch-print tests), `runtime/tests/test_intake_features.py::test_documented_defaults_are_what_an_empty_config_gives`, and in `scripts/test-command-rules.sh` drop "ticket:execute says docs-affected lists the docs the diff adds". Keep green: `runtime/tests/test_guard_plan_check.py::test_the_launch_reference_quotes_the_next_batch_kickoff_the_guard_sends`, `scripts/test-plugin-tree.sh`'s changed-assumption checks, `scripts/test-launch-command.sh`. Reuse: `batches.py::claude_args`, `<context_hygiene>`, `red.py::check`.

**RED:** new `runtime/tests/test_goal_without_guard.py` (the proved tests: neither kickoff names "ticket-guard" or "hook"; both end the spec-wide stop clause "in that file. " and say "A Blocked ticket is a normal finish"; `DEFAULTS["goal.allow"] == ["Skill"]`) plus new `scripts/tests/test_ticket_commands_text.py` (execute.md, complete.md and the goal-prompt template contain none of `guard marker`, `guard run `, `guard rerun`, `guard red-replay`, `guard tamper-scan`, `guard summary`, `guard docs-affected`, `guard docs-checked`, `docs-check`, `ticket-guard`, `human-voice`; complete.md holds `Ticket: <id>`; the goal-prompt template holds "re-read this file"; launch.md has no `Skill(fullstack-dev-skills:ticket-guard)`; unattended.md has no "companion skill's hooks"). Run: `guard run red -- cd runtime && uv run --no-project --with pytest python -m pytest tests/test_goal_without_guard.py -q -p no:cacheprovider`. Show the text file failing before the change too (`cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/test_ticket_commands_text.py -q -p no:cacheprovider`, exit 1); `make scripts-test` runs it at GREEN.
**RED files:** runtime/tests/test_goal_without_guard.py, scripts/tests/test_ticket_commands_text.py
**Allow:** runtime/tests/test_guard_batches.py::test_every_call_allows_the_ticket_guard_skill
**Proved:** failed 5 of 5 before, passed 5 of 5 with a throwaway implementation (proved with the `goal.allow` value `[]`; owner decision 15 changed the expected value to `["Skill"]`, which also fails before the change)

**Acceptance criteria:**
- [ ] Both RED files pass.
- [ ] `make guard-check && make guard-test` exit 0.
- [ ] `bash scripts/test-command-rules.sh && bash scripts/test-plugin-tree.sh && bash scripts/test-launch-command.sh` exit 0.
- [ ] `make validate` exits 0.

---

### rrf-3: blocked tickets go through rubric block

**Skill:** fullstack-dev-skills:prompt-engineer
**Docs:** docs/workflow/ticket-execute.md, docs/GOAL_RUNS.md
**Depends on:** rrf-2
**Type:** stand-in

`plugin/references/specs/templates/goal-prompt.md`: `<stops>` uses `rubric block <ticket> "<reason>"` and `rubric block <ticket> "depends on <blocked ticket>"`, and says it saves the changes, resets the tree to HEAD, writes and commits the Blocked row, and that `--question` adds the Open questions row; `<final_report>` replaces `guard commit-plan` with "when `rubric block` said it could not commit, commit the staged plan as `docs(<spec-name>): record Blocked rows in the plan`". `plugin/commands/ticket/execute.md` and `complete.md`: every `guard block` becomes `rubric block`, and the `guard` definition line becomes the `rubric` one where no guard call remains (re-grep). `plugin/references/specs/unattended.md` "Blocking a ticket" describes `runtime/rubric/block.py::block`: the patch `.git/rubric/blocked/<ticket>.patch` and its untracked tarball, the reset to HEAD, the refusal while a guard marker exists, the kept `Changed during the run` rows and its own commit; keep `guard run-batches` and `guard decide`. `plugin/references/specs/templates/implementation-plan.md` intro and notes: `rubric block`. `plugin/references/specs/launch.md` keeps `guard commit-plan` for the batch runner (`runtime/ticket_guard/batches.py::run_batches`). Reuse: `block.py::block`, `cli.py::cmd_block`.

**RED:** new `scripts/tests/test_rubric_block_text.py`: no `guard block` or `guard commit-plan` in the goal-prompt template, `ticket/execute.md`, `ticket/complete.md` or `unattended.md`; no word `guard` in execute.md, complete.md or the goal-prompt template outside prose naming "the ticket guard"; the goal-prompt template holds `rubric block <ticket> "<reason>"`; execute.md and complete.md hold `runtime/rubric.pyz`. Run: `guard run red --type stand-in -- "cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/test_rubric_block_text.py -q -p no:cacheprovider"`
**RED files:** scripts/tests/test_rubric_block_text.py
**Proved:** not applicable (stand-in)

**Acceptance criteria:**
- [ ] The RED command passes.
- [ ] `make guard-test` exits 0 (rubric-runtime-core's block tests prove a Blocked row and a clean tree).
- [ ] `bash scripts/test-command-rules.sh && make validate` exit 0.

---

### rrf-11: the plan feeds rubric check

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:prompt-engineer
**Docs:** docs/workflow/spec-review.md, docs/architecture/api-reference.md
**Depends on:** rrf-1, rrf-10
**Type:** test

Code: `runtime/rubric/settings.py::spec_dir` and `runtime/rubric/plan.py::plan_path` gain `sha: str | None = None`; `runtime/rubric/tickets.py::status_check` and `::outside_plan` read the spec folder and plan at `"HEAD"` (the default stays the working tree for `ticket_guard.plan`, `block.py` and `docs.py::write_waivers`). `::outside_plan` builds its list from every ticket's `Files:` and `RED files:` values through `plan.sections` (split on commas, backticks and spaces stripped, `none` dropped), matched with `fnmatch.fnmatchcase` (a `*` may span folders, owner decision 16); with no `Files:` line in the plan it keeps today's substring match, marked with a `shortcut:` comment. `Files` is not added to `plan.REQUIRED` (owner decision 16). Run `make guard`.

Text: the plan template gains, after `**Type:**`, `**Files:** <repo paths or globs this ticket adds or changes>`, `**Allow:** <tests it may remove or skip, in the rubric check --test form> | none` and `**Allow break:** <each API break it may make, in backticks, as rubric names it> | none`, with Rules bullets. `plugin/commands/spec/review.md` Step 1 adds `rubric check --spec <spec-name> --json` with one quoted `--test <ticket>=<test>` per Done ticket and each AC its criteria cite (from the AC row's Test cell; skip Blocked and Already done tickets and `stand-in:` rows), one `--allow` per `Allow:` entry and one `--allow-break` per `Allow break:` entry; exit 0 passed, 1 failed, 3 flagged, 2 bad invocation. These are the step headings rrf-4 rewrites around. Reuse: `cli.py::cmd_check`, `::_tests`, `settings.get`'s `sha`.

**RED:** new `runtime/tests/test_rubric_files_lines.py` with the four proved tests (outside-plan reads the Files lines, not the plan text; passes when every change is on a Files line; ticket-status and outside-plan read specsRoot as committed) and new `scripts/tests/test_review_check_flags_text.py` (review.md holds `--test <ticket>=<test>` and `--allow-break`; the plan template holds `**Files:**` and `**Allow break:**`). Run: `guard run red -- cd runtime && uv run --no-project --with pytest python -m pytest tests/test_rubric_files_lines.py -q -p no:cacheprovider`
**RED files:** runtime/tests/test_rubric_files_lines.py, scripts/tests/test_review_check_flags_text.py
**Proved:** failed 4 of 4 before, passed 4 of 4 with a throwaway implementation

**Acceptance criteria:**
- [ ] Both RED files pass, and `runtime/tests/test_rubric_tickets.py` still passes.
- [ ] `make guard-check && make guard-test` exit 0.
- [ ] `grep -n "shortcut: substring match" runtime/rubric/tickets.py` finds only the no-Files-line fallback.

---

### rrf-12: the rubric check --docs group

**Skill:** fullstack-dev-skills:python-pro
**Docs:** docs/architecture/external-integrations.md, docs/architecture/api-reference.md, docs/operations/configuration.md
**Depends on:** rrf-1, rrf-10
**Type:** test

New `runtime/rubric/docgate.py` and `checks.DOCS = [docs_check, doc-links, doc-lint, doc-removed-names, doc-user-names, doc-links-external, docs-duplication]`; `docs_check` leaves `checks.CHECKS`; `runtime/rubric/cli.py::add_parser` adds `check --docs` and `::cmd_check` runs `checks.DOCS` with it. The changed docs are `files.changed_since` intersected with `docs.all_docs` plus the root `README.md`, `.md` files that exist; none means not applicable.
- `doc-links` (gating): `lychee --offline --no-progress <changed docs>`; exit 0 passes, 2 fails with `<doc>: <target>` items read from lychee's `[path]:` header and `[ERROR]` lines, anything else is not measured.
- `doc-lint` (gating): `markdownlint-cli2 <changed docs>`; exit 0 passes, 1 fails with the output lines, 2 not measured. Commit `.markdownlint-cli2.jsonc` turning off MD013 and each rule the current docs break wholesale (owner decision 14; check with `markdownlint-cli2 "docs/**/*.md" README.md`).
- `doc-removed-names` (gating): candidates are the old paths of deleted and renamed files (`git diff --name-status -M base HEAD`), names defined on removed lines (`docs.KEYWORDS`) and `--flag` tokens on removed lines, kept when `git grep -wF` finds none at HEAD outside the docs; each doc in the full doc set naming one fails, item `<doc>: names <name>, which the diff since the base removed or renamed`. A `shortcut:` comment notes removals without a keyword are missed.
- `doc-user-names` (gating): reads the spec overview's "User-facing names" table (rrf-1's format) and fails each name no doc mentions; no spec is not measured (`tickets.py::_spec` pattern); no table is not applicable.
- `doc-links-external` (shown): lychee without `--offline`. `docs-duplication` (shown): `structure.JSCPD` with `--format markdown` on the docs root.

`scripts/install-rubric-tools.sh` pins lychee 0.24.2 as a release binary (`lychee-<arch>-unknown-linux-gnu.tar.gz` and the Darwin asset, sha256 checked, `--strip-components=1`, arch and OS mapped like gitleaks) and markdownlint-cli2 0.24.2 in `node_pins`, with its version added to the node stamp key so cached installs refresh. Update the tools comment in `.github/workflows/validate.yml`. After RED, change `runtime/tests/test_rubric_docs_check.py::test_docs_check_is_a_gating_check_rubric_check_runs` to check `checks.DOCS`. `runtime/rubric/result.py::_probe` counts a tool as found when its `--help` exits 0 or prints the tool's name, since markdownlint-cli2 exits 2 after printing its help; add, as a test written after RED, `test_probe_finds_a_tool_whose_help_exits_nonzero`. An earlier attempt at this ticket is saved in `.git/ticket-guard/blocked/rrf-12.patch`: read it for reference, never apply it before RED. Run `make guard`. Reuse: `result.py::Check`, `::Tool`, `::lookup`, `::missing`, `::run_all`; `docs.py::all_docs`, `::KEYWORDS`; `currentstate.py::_section`, `::_tables`; `structure.py::JSCPD`.

**RED:** new `runtime/tests/test_rubric_docs_group.py`, the nine proved tests (a broken internal link fails lychee offline; a lint error fails markdownlint; a doc naming a removed symbol fails, as a citation and as a bare name; a doc naming surviving symbols passes; a missing tool is not measured with its install hint, for both tools; the default group has no docs-check; `check --docs` runs only the docs group). Its group assertion checks that `checks.DOCS` starts with the checks this ticket adds, so rrf-8 can append the Mermaid check. Add, as a test written after RED, `test_a_user_facing_name_no_doc_mentions_fails`. Drop the proof's final `assert os.environ["PATH"]`. Run: `guard run red -- cd runtime && uv run --no-project --with pytest python -m pytest tests/test_rubric_docs_group.py -q -p no:cacheprovider` with `$RUBRIC_TOOLS/bin` on PATH after `make rubric-tools`.
**RED files:** runtime/tests/test_rubric_docs_group.py
**Proved:** failed 9 of 9 before, passed 9 of 9 with a throwaway implementation

**Acceptance criteria:**
- [ ] `make rubric-tools && "$HOME/.cache/rubric-tools/bin/lychee" --version && "$HOME/.cache/rubric-tools/bin/markdownlint-cli2" --help | grep -q "markdownlint-cli2 v0.24.2"` (the pinned markdownlint-cli2 prints its help and exits 2, so the check reads the version line, not the exit code; owner decision 18)
- [ ] The RED file and `test_rubric_docs_check.py` pass.
- [ ] `make guard-check && make guard-test` exit 0.
- [ ] `uv run -q --no-project --python ">=3.11" plugin/runtime/rubric.pyz check --docs --json` prints one record per docs-group check.

---

### rrf-9: anchors, the grader procedure and the eval scorer

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:prompt-engineer
**Docs:** evals/README.md
**Depends on:** none
**Type:** test

Seventeen anchor files under `plugin/references/review/anchors/`: `c01.md` to `c12.md` for the code items (C1 to C6 the gating targets, C7 to C12 flag) and `d01.md` to `d05.md` for the docs items, in the overview's Design order. Each holds `# <ID>: <item>`, `**Item:**`, `**Kind:** code|docs`, `**Target:** gating|flag`, `**Status:** flag-only`, and `## 0`, `## 1`, `## 2` with one anchor paragraph and one `Example:` line each. The status grammar is `flag-only` or `gating (eval <results-repo path>, <date>, catch <r>, false-flag <r>, kappa <k>)`. Examples are invented; none quotes a gold row.

`plugin/references/review/judgment.md` is the grader procedure: score each item by the lowest anchor the evidence matches; write `review/judgment-<code|docs>.md` with `| Item | Score | Anchor | Evidence | Status |` (Evidence as `path::symbol`, Status copied from the anchor file); never read `review/`, decisions or commit messages; the command, not the grader, decides gating from the status line.

`scripts/eval_judgment_run.py::score(manifest, runs, catch_bar=0.90, false_flag_bar=0.10)` is the proved scorer: a score of 0 is a flag (owner decision 16), catch and false-flag rates pooled over the runs, binary Cohen's kappa, and refusals for a case with no label, an unknown item and a case missing from a run. Add `manifest_errors(manifest, anchors_dir)` (unique ids, every item has an anchor file, at least 10 defects and 10 controls per item) and a `main()` reading `eval.json` through `scripts/eval_dir.py` and each run's saved grader files through `scripts/eval_common_ground_run.py::tables`, exiting 0, 1 or 2 like `scripts/eval_workflow_run.py`. Add `evals/judgment/EVAL.md` (the manifest format, the three-run maintainer command; gold data stays in the private repo), the row in `evals/README.md`, and the `eval-judgment` Makefile target.

**RED:** new `scripts/tests/test_eval_judgment.py` (the seven proved tests) and new `scripts/tests/test_review_anchors.py` (17 IDs, the three level headings each with one `Example:`, a `flag-only` status line). Run: `guard run red -- cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/test_eval_judgment.py tests/test_review_anchors.py -q -p no:cacheprovider`. Add the `manifest_errors` and `main` tests after RED.
**RED files:** scripts/tests/test_eval_judgment.py, scripts/tests/test_review_anchors.py
**Proved:** failed 7 of 7 before, passed 7 of 7 with a throwaway implementation (the scorer tests; the anchor test is a file check)

**Acceptance criteria:**
- [ ] `make scripts-test` exits 0.
- [ ] `ls plugin/references/review/anchors/*.md | wc -l` prints 17 and `grep -L '^\*\*Status:\*\* flag-only$' plugin/references/review/anchors/*.md` prints nothing.
- [ ] `uvx skill-linter@0.5.1 stamp --check && make validate` exit 0 (run `stamp` if the reference count moved).

---

### rrf-4: spec:review scores the code against the anchors

**Skill:** fullstack-dev-skills:prompt-engineer
**Docs:** docs/workflow/spec-review.md
**Depends on:** rrf-9, rrf-11
**Type:** stand-in

Rewrite `plugin/commands/spec/review.md` around rrf-11's Step 1: `rubric check --json` saved to `review/check.json`; then one `fullstack-dev-skills:reviewer` agent briefed "Use the fullstack-dev-skills:code-reviewer skill to score the twelve code items" against `references/review/anchors/c01.md` to `c12.md` and `references/review/judgment.md`, given the overview, the plan's criteria and `Files:` lines, the diff without commit messages and `review/check.json`; it writes only `review/judgment-code.md`. Wait for its notification and never schedule a fallback. The session rereads each anchor's status line (the file wins over the grader's copy); a flag-only item never fails the spec. When the spec has records in `review/decisions.jsonl` or the shared store, the session prints them as "Prior rulings (flag-only)" beside the scores, outside the grader's brief (owner decision 16). Remove the panel, verifiers, rollup, triage and Recheck; keep the `Changed during the run` rulings with `guard decide <R-id> accepted --spec <spec-name>`. Update `review.yaml`. `references/review/verifier.md` and `rollup.md` stay for in-flight specs.

After RED, update the shared asserts the rewrite breaks: in `scripts/test-command-rules.sh` the review checks at c02d17c lines 29, 32, 33, 36-37, 72-77, 82-85, 97-102, 135-136, 193-196 and 206-209 (re-read them first), and `scripts/test-review-wiring.sh` lines 46-48.

**RED:** new `scripts/tests/test_review_judgment_text.py`: review.md names `rubric check`, `references/review/judgment.md`, `review/judgment-code.md`, `fullstack-dev-skills:reviewer`, `flag-only` and `decisions.jsonl`; the `rubric check` line comes before the grader line; no `fullstack-dev-skills:verifier` and no `guard rollup`; still holds rrf-11's `--test <ticket>=<test>`. Run: `guard run red --type stand-in -- "cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/test_review_judgment_text.py -q -p no:cacheprovider"`
**RED files:** scripts/tests/test_review_judgment_text.py
**Proved:** not applicable (stand-in)

**Acceptance criteria:**
- [ ] The RED command passes.
- [ ] `bash scripts/test-review-wiring.sh && bash scripts/test-command-rules.sh && bash scripts/test-plugin-tree.sh` exit 0.
- [ ] `make validate` exits 0.

---

### rrf-5: pass rule, fix rounds, review/result.md and the gate column

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:prompt-engineer
**Docs:** docs/workflow/spec-status.md, docs/architecture/external-integrations.md, docs/intake-existing-docs.md, docs/architecture/api-reference.md
**Depends on:** rrf-4, rrf-11
**Type:** test

Text, `plugin/commands/spec/review.md`: a pass is `overall` passed and no gating judgment item at 0; the gating total and the random-order suite run are shown and never decide it; `flagged` is not a pass and gets no fix ticket (attended it goes to the owner, under a goal it is recorded in `review/result.md`; owner decision 16). Attended: at most two fix rounds of `<spec>-rv-<n>` tickets (each with a `Files:` line), then `AskUserQuestion`: bound the check, document the limit or stop. Under a goal: one round, run by `spec:review` through `ticket:execute`, then the whole `rubric check --json` reruns; only rows that failed in `review/check.json` reopen (a newly failing row counts too), and a passed judgment score stands unless the round's diff touches a file in its Evidence cell; a second fail goes to `review/result.md`, never onto a done ticket's row, the run continues and the final report lists it first. Rewrite "Unattended guard", set `review.yaml` `unattended: true`, and narrow the attended-only row in `plugin/references/specs/unattended.md` to the attended fix-round question. `spec:review` always writes and commits `review/result.md` (`docs(<spec>): review result`): `**Result:** passed|failed|flagged`, `**Head:** <sha>`, `**Round:** <n>`, and `## Blocked` with `| Gate | Finding | Run 1 | Run 2 |`.

`plugin/commands/spec/complete.md` Step 1 during the shim release (owner decision 10): with `review/rollup.md`, `guard gate` as today; otherwise require `review/result.md` with `**Result:** passed`, a fresh `rubric check` at HEAD exiting 0, and `guard decide <ticket> accepted --spec <spec-name>` for each Blocked ticket; say that nothing rechecks those decisions on this path. Update the state rows in `plugin/commands/spec/status.md`. Rewrite `plugin/README.md`'s "The plugin itself sends nothing anywhere." to name the network use of `rubric check` (semgrep's rules and osv-scanner's queries, `runtime/rubric/security.py::_semgrep`, `::_vulns`), and the two docs that quote it.

Code: `runtime/rubric/specstatus.py::collect` gains `review_result=False` and sets `row["gate"]` from `<spec>/review/result.md` read through `::_show`: the result word, `blocked <n>` when the Blocked table has rows, `-` with no file, `unreadable` without a whole-line `**Result:**` of exactly `passed`, `failed` or `flagged`. With no rollup and a `passed` result the state is "Ready to complete". `::render` gains `gate_column` (after Live ticket, before PR); `runtime/rubric/cli.py::cmd_spec_status` passes both and drops its "no gate" comment. The guard's output is unchanged. After RED, update `runtime/tests/test_rubric_moved_commands.py::test_spec_status_matches_guard_without_the_live_ticket_column` and `::test_spec_status_json_matches_guard_without_the_ticket_key`, and rename `::test_spec_status_has_no_gate_so_a_reviewed_spec_stays_in_review`. Run `make guard`.

**RED:** new `runtime/tests/test_rubric_spec_status_gate.py` (the eight proved tests, copy in the proof) and new `scripts/tests/test_review_pass_rule_text.py` (review.md holds "review/result.md", "two fix rounds", "bound the check, document the limit or stop", "never on a done ticket's row", "only the failing rows reopen"; complete.md Step 1 names `review/result.md` and keeps `guard gate`; plugin/README has no "sends nothing anywhere"). Run: `guard run red -- cd runtime && uv run --no-project --with pytest python -m pytest tests/test_rubric_spec_status_gate.py -q -p no:cacheprovider`
**RED files:** runtime/tests/test_rubric_spec_status_gate.py, scripts/tests/test_review_pass_rule_text.py
**Allow:** runtime/tests/test_rubric_moved_commands.py::test_spec_status_has_no_gate_so_a_reviewed_spec_stays_in_review
**Proved:** failed 8 of 8 before, passed 8 of 8 with a throwaway implementation

**Acceptance criteria:**
- [ ] Both RED files pass.
- [ ] `make guard-check && make guard-test` exit 0.
- [ ] `bash scripts/test-command-rules.sh && make validate` exit 0.

---

### rrf-6: the doc writer step

**Skill:** fullstack-dev-skills:prompt-engineer
**Docs:** docs/workflow/spec-review.md
**Depends on:** rrf-5, rrf-12
**Type:** stand-in

New `plugin/references/review/doc-writer.md`: from the passed diff, the overview's AC table, user-facing names and user flows, the writer updates code docs and user docs, Markdown only (owner decision 16), runs `rubric check --docs` and reports its output; it never edits code and never commits. In `review.md`, a step after the pass step starts `fullstack-dev-skills:doc-writer` with "Use the fullstack-dev-skills:code-documenter skill to ...", only when the code passed; the session reviews and commits the writer's diff; a `rubric check --docs` fail goes back to the writer once, a second goes to the owner (attended) or `review/result.md` (goal). Say that docs commits fall outside the plan's `Files:` lines and the outside-plan check only shows them. Reuse: the `doc-writer` agent, rrf-12's group, rrf-5's fail count.

**RED:** new `scripts/tests/test_review_doc_writer_text.py`: review.md names `fullstack-dev-skills:doc-writer`, `references/review/doc-writer.md` and `rubric check --docs`; the writer step comes after the pass step; the procedure names the AC table, user-facing names and user flows. Run: `guard run red --type stand-in -- "cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/test_review_doc_writer_text.py -q -p no:cacheprovider"`
**RED files:** scripts/tests/test_review_doc_writer_text.py
**Proved:** not applicable (stand-in)

**Acceptance criteria:**
- [ ] The RED command passes.
- [ ] `bash scripts/test-review-wiring.sh && make validate` exit 0.

---

### rrf-7: docs graders

**Skill:** fullstack-dev-skills:prompt-engineer
**Docs:** docs/workflow/spec-review.md
**Depends on:** rrf-1, rrf-5, rrf-6, rrf-9
**Type:** stand-in

In `review.md`, after the writer step, start two `fullstack-dev-skills:reviewer` agents in one message, each "Use the fullstack-dev-skills:code-documenter skill"; the writer is never one of them. The D1 agent reads only the changed docs and the overview's user flows table, writes `| Flow | Completed from docs | Missing step |` rows and the D1 score (owner decision 16); the other scores D2 to D5 against the code, D5 being the absolute-claims pass `docs:verify` ran. Both follow `judgment.md`, read the anchors `d01.md` to `d05.md` and write `review/judgment-docs.md` (the session merges two files if they write apart). Status lines are read as in rrf-4; a gating fail goes back to the writer once, then to the owner or `review/result.md`. Extend `judgment.md` with the D1 table. After RED, restore in `scripts/test-command-rules.sh` the review checks rrf-4 relaxed ("in one message", "never schedule a fallback" at least twice).

**RED:** new `scripts/tests/test_review_docs_grader_text.py`: the docs review step names `fullstack-dev-skills:reviewer`, `review/judgment-docs.md` and "from the docs alone", and not `doc-writer`; review.md says "in one message"; "never schedule a fallback" appears at least twice. Run: `guard run red --type stand-in -- "cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/test_review_docs_grader_text.py -q -p no:cacheprovider"`
**RED files:** scripts/tests/test_review_docs_grader_text.py
**Proved:** not applicable (stand-in)

**Acceptance criteria:**
- [ ] The RED command passes.
- [ ] `bash scripts/test-review-wiring.sh && bash scripts/test-command-rules.sh && make validate` exit 0.

---

### rrf-8: spec:complete updates the description with a PR checklist

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:prompt-engineer
**Docs:** docs/workflow/spec-complete.md, docs/WORKFLOW_COMMANDS.md, docs/architecture/external-integrations.md
**Depends on:** rrf-7, rrf-10, rrf-12
**Type:** test

Code: a `mermaid` gating check appended to `checks.DOCS` in `runtime/rubric/docgate.py`: `MMDC = Tool("mmdc", ..., npm="@mermaid-js/mermaid-cli", pin="12.2.0")`; for each changed doc with a line `` ```mermaid ``, run `mmdc -i <doc> -o <tmpdir>/out.md` with the temp folder created first and as the working folder; exit 0 passes; exit 1 with "Parse error", "Syntax error" or "Lexical error" fails with the doc as the item; any other failure (a browser that will not start) is not measured; no such doc is not applicable. `scripts/install-rubric-tools.sh` adds `@mermaid-js/mermaid-cli@12.2.0` to `node_pins`, links `bin/mmdc`, adds the version to the node stamp key, and runs `node node_modules/puppeteer/install.mjs` (npm 11 skips puppeteer's postinstall); note in `.github/workflows/validate.yml` that CI may need `--no-sandbox` through `mmdc -p`. Run `make guard`.

Text, `plugin/commands/spec/complete.md`: Step 2 item 6 starts one `fullstack-dev-skills:architect` agent in write mode on the create-system-description procedure's rerun path with the completion report and the diff; it applies the section changes and the Change history row with no per-section question; set `verified:` and `**Last updated:**` as `spec:current` does; run `rubric check --docs --base <merge-base>` (fails go back to the architect), `rubric current-state`, and require `rubric current-state --check` to print `fresh`; commit the description with the trailer `Intake: intake:create-system-description` (owner decision 16). Item 7 runs the `--docs` group instead of `guard docs-check`. Delete item 8 (`docs:verify`) and the report's Docs verify row. Step 3 and `plugin/references/adapters/code-host-github.md` `## PR body` add a `## System description` list, one `- [ ] <section> (<source citation>)` per changed section, then the `rubric check --docs` and `current-state --check` results; the owner ticks each at PR review. Remove `docs-verify` from `complete.yaml` and `review/docs-verify.md` from `plugin/references/specs/layout.md`. `spec:current` keeps its per-section approval. After RED, flip the docs:verify checks in `scripts/test-command-rules.sh` to their absence. The old docs:verify eval stays for guard-removal (owner decision 13).

**RED:** new `runtime/tests/test_rubric_mermaid.py` (the four proved tests, finding the check in `checks.DOCS`, plus a browser-failure test with `PUPPETEER_EXECUTABLE_PATH` pointing nowhere, added after RED) and new `scripts/tests/test_complete_description_text.py` (complete.md Step 2 names `fullstack-dev-skills:architect`, `rubric check --docs`, `rubric current-state --check` and `Intake: intake:create-system-description`, and item 6 has no `AskUserQuestion`; complete.md, complete.yaml and layout.md have no `docs:verify` or `docs-verify`; code-host-github.md's PR body holds `- [ ]` and "citation"; spec/current.md still asks the owner which changes to apply). Run: `guard run red -- cd runtime && uv run --no-project --with pytest python -m pytest tests/test_rubric_mermaid.py -q -p no:cacheprovider` with `$RUBRIC_TOOLS/bin` on PATH.
**RED files:** runtime/tests/test_rubric_mermaid.py, scripts/tests/test_complete_description_text.py
**Proved:** failed 4 of 4 before, passed 4 of 4 with a throwaway implementation

**Acceptance criteria:**
- [ ] `make rubric-tools && "$HOME/.cache/rubric-tools/bin/mmdc" --version`
- [ ] Both RED files pass.
- [ ] `make guard-check && make guard-test && bash scripts/test-command-rules.sh` exit 0.
- [ ] `! grep -n 'docs:verify\|docs-verify' plugin/commands/spec/complete.md plugin/commands/spec/complete.yaml plugin/references/specs/layout.md docs/workflow/spec-complete.md docs/WORKFLOW_COMMANDS.md` exits 0.

---

### rubric-review-flow-rv-1: the judgment scorer refuses a manifest with no runs

**Skill:** fullstack-dev-skills:python-pro
**Docs:** none
**Depends on:** none
**Type:** test
**Files:** scripts/eval_judgment_run.py, scripts/tests/test_eval_judgment_main.py, runtime/tests/test_rubric_docs_group.py
**Allow:** none
**Allow break:** none

Fix ticket from the review at 06061d5 (judgment item C8, score 0). `scripts/eval_judgment_run.py::main` passes an empty `runs` list to `score`, whose `_kappa` divides by `len(pairs)`, so a manifest with `"runs": []` ends in a `ZeroDivisionError` traceback and exit 1, the code the docstring keeps for "an item does not meet a bar". Make `main` refuse a manifest with no runs, and one with no cases, through its existing `ValueError` path: `error: <reason>` on stderr and exit 2. Keep `score` and `_kappa` as they are apart from what the fix needs. Also cover the two untested branches of `runtime/rubric/docgate.py::_user_names`: no spec is not measured, and an overview with no user-facing names table is not applicable. These two tests pass from the start, since the branches exist; list them under Tests added after RED. Run `make guard` only if a file under `runtime/` other than a test changes.

**RED:** in `scripts/tests/test_eval_judgment_main.py`, a test that `main` on an eval folder whose manifest lists no runs returns 2 and prints `error:` on stderr, with no traceback. Run: `cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/test_eval_judgment_main.py -q -p no:cacheprovider`
**RED files:** scripts/tests/test_eval_judgment_main.py
**Proved:** not run (fix ticket added at spec:review)

**Acceptance criteria:**
- [ ] The RED command passes, and the new test failed before the fix with the `ZeroDivisionError`.
- [ ] `cd runtime && uv run --no-project --with pytest python -m pytest tests/test_rubric_docs_group.py -q -p no:cacheprovider` passes with the two `doc-user-names` tests.
- [ ] `make scripts-test && make guard-test` exit 0.

---

### rubric-review-flow-rv-2: review.md names the shuffled record; no tests named for their phase

**Skill:** fullstack-dev-skills:prompt-engineer
**Docs:** docs/workflow/spec-review.md
**Depends on:** none
**Type:** stand-in
**Files:** plugin/commands/spec/review.md, docs/workflow/spec-review.md, runtime/tests/test_rubric_docs_after_red.py, runtime/tests/test_rubric_docs_group.py, runtime/tests/test_rubric_mermaid_after_red.py, runtime/tests/test_rubric_mermaid.py
**Allow:** runtime/tests/test_rubric_docs_after_red.py::test_a_user_facing_name_no_doc_mentions_fails, runtime/tests/test_rubric_docs_after_red.py::test_probe_finds_a_tool_whose_help_exits_nonzero, runtime/tests/test_rubric_mermaid_after_red.py::test_a_browser_that_will_not_start_is_not_measured
**Allow break:** none

Fix ticket from the review at 06061d5 (judgment item C9, score 0). Step 3 of `plugin/commands/spec/review.md` tells the session to show "the `shuffled-tests` record", but `runtime/rubric/shuffle.py` names the check `shuffled`; say `shuffled`, and fix `docs/workflow/spec-review.md` if it repeats the old name. Two test files are named for when they were written, not for what they test: move the tests of `runtime/tests/test_rubric_docs_after_red.py` into `runtime/tests/test_rubric_docs_group.py` and the test of `runtime/tests/test_rubric_mermaid_after_red.py` into `runtime/tests/test_rubric_mermaid.py`, unchanged apart from imports, and delete both `_after_red` files. The moved tests keep their names, so only their file changes; the `Allow:` line lists their old ids for the tests-removed check.

**RED:** stand-in: `git grep -n "shuffled-tests" -- plugin docs/workflow` prints a line, and `ls runtime/tests/*_after_red.py` lists two files.
**RED files:** none
**Proved:** not applicable (stand-in)

**Acceptance criteria:**
- [ ] `! git grep -n "shuffled-tests" -- plugin docs/workflow` exits 0.
- [ ] No file matches `runtime/tests/*_after_red.py`, and `cd runtime && uv run --no-project --with pytest python -m pytest tests/test_rubric_docs_group.py tests/test_rubric_mermaid.py -q -p no:cacheprovider` passes with the three moved tests, with `$RUBRIC_TOOLS/bin` on PATH.
- [ ] `bash scripts/test-command-rules.sh && bash scripts/test-review-wiring.sh && make validate && make guard-test` exit 0.

---

### rubric-review-flow-rv-3: four functions this spec changed drop to CCN 15 or less

**Skill:** fullstack-dev-skills:python-pro
**Docs:** none
**Depends on:** rubric-review-flow-rv-1
**Type:** refactor
**Files:** runtime/rubric/plan.py, runtime/rubric/specstatus.py, scripts/eval_judgment_run.py, plugin/runtime/guard.pyz, plugin/runtime/rubric.pyz
**Allow:** none
**Allow break:** none

Fix ticket from the review at 06061d5 (gating check `complexity`, failed). Split these functions, each in a file this spec changed, until lizard reports none over CCN 15, with behaviour unchanged: `runtime/rubric/plan.py::read_changed` (CCN 32), `::dependency_problems` (19), `runtime/rubric/specstatus.py::collect` (44) and `scripts/eval_judgment_run.py::score` (20). Extract named helpers in the same module, keep every public name and signature, and add no new module. Before changing a function, check that a test reaches each of its branches; where none does, add a characterization test first and list it under Tests added after RED. Run `make guard` in the same commit, since `runtime/` changes. The other eight functions the gate lists belong to rubric-runtime-core and stay out of this ticket.

**RED:** stand-in: `lizard -C 15 -w runtime/rubric/plan.py runtime/rubric/specstatus.py scripts/eval_judgment_run.py` prints the four functions and exits 1.
**RED files:** none
**Proved:** not applicable (refactor)

**Acceptance criteria:**
- [ ] `lizard -C 15 -w runtime/rubric/plan.py runtime/rubric/specstatus.py scripts/eval_judgment_run.py` exits 0.
- [ ] No existing assertion changed: `git diff <start>..HEAD -- runtime/tests scripts/tests` shows only added lines.
- [ ] `make guard-check && make guard-test && make scripts-test && make validate` exit 0.

### rubric-review-flow-rv-4: the copied test helpers become imports

**Skill:** fullstack-dev-skills:python-pro
**Docs:** none
**Depends on:** none
**Type:** stand-in
**Files:** runtime/tests/test_rubric_mermaid.py, scripts/tests/test_eval_judgment_main.py
**Allow:** none
**Allow break:** none

Fix ticket from the review at d4baaec, round 1 (duplication gate). Two of the new clones are in this spec's own tests. `runtime/tests/test_rubric_mermaid.py::test_a_missing_mmdc_is_not_measured_with_its_install_hint` writes out the only-git PATH setup that `runtime/tests/test_rubric_docs_group.py::_only_git_on_path` already holds: import and call the helper. `scripts/tests/test_eval_judgment_main.py` copies `_scorer` and `_manifest` from `scripts/tests/test_eval_judgment.py`: import them and delete the copies. Test modules already import from one another (`runtime/tests/test_guard_subfolder.py`). No assertion changes.

**RED:** stand-in: `jscpd --min-tokens 50 --exit-code 1 --silent runtime/tests/test_rubric_docs_group.py runtime/tests/test_rubric_mermaid.py scripts/tests/test_eval_judgment.py scripts/tests/test_eval_judgment_main.py` finds 2 clones and exits 1.
**RED files:** none
**Proved:** not applicable (stand-in)

**Acceptance criteria:**
- [ ] The RED command exits 0.
- [ ] No test removed or assertion changed: `git diff <start>..HEAD -- runtime/tests scripts/tests` deletes only the copied setup lines and helper definitions.
- [ ] `make guard-check && make guard-test && make scripts-test && make validate` exit 0.

---

### rubric-review-flow-rv-5: the duplication check skips Markdown

**Skill:** fullstack-dev-skills:python-pro
**Docs:** none
**Depends on:** none
**Type:** test
**Files:** runtime/rubric/structure.py, plugin/runtime/rubric.pyz, plugin/runtime/guard.pyz, runtime/tests/test_rubric_duplication_markdown.py
**Allow:** none
**Allow break:** none

Fix ticket from review round 3 (duplication gate), taking Proposed tracker change 8 on the owner's word (2026-12-11). Rounds 1 to 3 failed only on 23 Markdown clones the owner ruled wontfix, and `spec:complete` requires a passed result, so the ruling has to live in the check. `runtime/rubric/structure.py::_duplication` runs jscpd in the throwaway worktree `prepared_head` gives it: delete the head's `*.md` and `*.mdx` files there before the scan, so no clone in Markdown can be new. Clones in code are unchanged. Run `make guard` (both archives).

**RED:** new `runtime/tests/test_rubric_duplication_markdown.py`: at the base `docs/a.md` holds a paragraph of 50 tokens or more; head adds `docs/b.md`, a copy of it; `structure.duplication_check` passes. Run: `cd runtime && PATH="$HOME/.cache/rubric-tools/bin:$PATH" uv run --no-project --with pytest python -m pytest tests/test_rubric_duplication_markdown.py -q -p no:cacheprovider`
**RED files:** runtime/tests/test_rubric_duplication_markdown.py
**Proved:** not run (fix ticket added at spec:review)

**Acceptance criteria:**
- [ ] The RED command passes.
- [ ] `runtime/tests/test_rubric_structure.py` passes unchanged: a code clone still fails.
- [ ] `make guard-check && make guard-test && make scripts-test && make validate` exit 0.

---

### rubric-review-flow-rv-6: a file the coverage report names is measured

**Skill:** fullstack-dev-skills:python-pro
**Docs:** none
**Depends on:** none
**Type:** test
**Files:** runtime/rubric/coverage.py, plugin/runtime/rubric.pyz, plugin/runtime/guard.pyz, runtime/tests/test_rubric_coverage_continuation.py
**Allow:** none
**Allow break:** none

Fix ticket from review round 4 (changed-line-coverage). diff-cover exited 0, but rubric printed not measured for `runtime/tests/test_intake_features.py`, whose one changed line continues a dict literal: coverage.py counts a statement on its first line, so diff-cover lists no line of that file, and `runtime/rubric/coverage.py::_unmatched` reads that as a file the report never measured. `_unmatched` also accepts a file the saved report names: Cobertura `filename` joined to each `<source>` under the tree, or lcov `SF:`. A changed file the report does not name stays not measured (`runtime/tests/test_rubric_coverage.py`, review F88 and F98). Run `make guard` (both archives).

**RED:** new `runtime/tests/test_rubric_coverage_continuation.py`: the report measures `src/config.py` (filename from the root, and from a `src` source); head changes only a continuation line; `coverage.changed_lines_check` passes. Run: `cd runtime && PATH="$HOME/.cache/rubric-tools/bin:$PATH" uv run --no-project --with pytest python -m pytest tests/test_rubric_coverage_continuation.py -q -p no:cacheprovider`
**RED files:** runtime/tests/test_rubric_coverage_continuation.py
**Proved:** not run (fix ticket added at spec:review)

**Acceptance criteria:**
- [ ] The RED command passes.
- [ ] `runtime/tests/test_rubric_coverage.py` passes unchanged: a changed file the report does not name is still not measured.
- [ ] `make guard-check && make guard-test && make scripts-test && make validate` exit 0.

---

### rubric-review-flow-rv-7: stale review text and the docs graders' gaps

**Skill:** fullstack-dev-skills:prompt-engineer
**Docs:** docs/workflow/spec-review.md, docs/workflow/spec-status.md, docs/workflow/spec-complete.md, docs/architecture/external-integrations.md, docs/intake-existing-docs.md, docs/workflow/spec-phase.md
**Depends on:** none
**Type:** test
**Files:** plugin/references/specs/templates/goal-prompt.md, plugin/commands/spec/status.md, plugin/commands/spec/review.md, plugin/commands/spec/review.yaml, plugin/README.md, docs/workflow/spec-review.md, docs/workflow/spec-status.md, docs/workflow/spec-complete.md, docs/architecture/external-integrations.md, docs/intake-existing-docs.md, docs/workflow/spec-phase.md, scripts/tests/test_review_leftovers_text.py
**Allow:** none
**Allow break:** none

Fix ticket from the owner's call after review round 5 (refine, 2026-12-11), on the doc writer's and the docs graders' findings:

- The goal-prompt template's `<finish>` step 3 still says `spec:review` "runs the panel, the verifiers and the rollup ... and stops before the owner's triage", and step 4's notification counts "blocking findings". Step 3 says what `spec:review` does under a goal now (checks, grader, one fix round, docs, `review/result.md`, stop before the owner's call); step 4's line carries the result word.
- `plugin/commands/spec/status.md` lists "the ticket in progress", a column `rubric spec-status` no longer has; it names the review gate instead.
- `review.md`'s description and `review.yaml`'s review-folder output name only the code grader; both name the docs step and `review/result.md`. The description keeps the capability-and-trigger form.
- Docs (D1, D3, D5): `docs/workflow/spec-review.md` says attended fix rounds run inside `spec:review`, which reruns its checks after each; a missing tool flags the spec only for a gating record. `docs/workflow/spec-status.md` says what to do about `unreadable`. `docs/workflow/spec-complete.md` says what happens when the new-path gate refuses. `plugin/README.md`'s network sentence, and the two docs that quote it, add pre-commit in `rubric check`'s lint record (`runtime/rubric/lint.py::lint_check`) and `uv` fetching a Python when none fits.

**RED:** new `scripts/tests/test_review_leftovers_text.py`: the template's `<finish>` has none of "the panel", "verifiers", "rollup", "triage", "blocking findings" and names `review/result.md`; status.md's intro has no "ticket in progress"; review.md's description and review.yaml name the docs; spec-review.md says `spec:review` runs the attended rounds itself and names the shown-only exception; spec-status.md tells the reader to rerun `spec:review` on `unreadable`; spec-complete.md says what the refused new-path gate does; plugin/README.md's network sentence names pre-commit and `uv`. Run: `cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/test_review_leftovers_text.py -q -p no:cacheprovider`
**RED files:** scripts/tests/test_review_leftovers_text.py
**Proved:** not run (fix ticket added at spec:review)

**Acceptance criteria:**
- [ ] The RED command passes.
- [ ] `scripts/tests/test_goal_handoff_text.py` passes unchanged.
- [ ] `make guard-check && make guard-test && make scripts-test && make validate` exit 0, and the `scripts/test-*.sh` loop passes.

---

### rubric-review-flow-rv-8: the root README.md is a doc for doc-removed-names, and the docs graders' gaps

**Skill:** fullstack-dev-skills:python-pro
**Docs:** docs/workflow/spec-review.md, docs/WORKFLOW_COMMANDS.md, docs/GOAL_RUNS.md, docs/domain/features.md, docs/architecture/external-integrations.md, docs/intake-existing-docs.md
**Depends on:** none
**Type:** test
**Files:** runtime/rubric/docgate.py, plugin/runtime/rubric.pyz, plugin/runtime/guard.pyz, plugin/commands/spec/review.md, plugin/README.md, docs/workflow/spec-review.md, docs/WORKFLOW_COMMANDS.md, docs/GOAL_RUNS.md, docs/domain/features.md, docs/architecture/external-integrations.md, docs/intake-existing-docs.md, runtime/tests/test_rubric_docs_readme_removed.py, scripts/tests/test_review_rv8_text.py
**Allow:** none
**Allow break:** none

Fix ticket from the owner's call after review round 5 (owner, 2026-12-11), on the docs graders' findings:

- `runtime/rubric/docgate.py::_removed_names` (the `doc-removed-names` record) keeps a removed name only when no file outside the docs root names it at HEAD, and the root `README.md` counts as outside, although the docs group treats it as a doc. With README.md and `docs/a.md` both naming a removed `--frobnicate`, the check passes; with the README mention gone, it fails on `docs/a.md`. The root README.md counts as a doc there too. Existing `doc-removed-names` tests in `runtime/tests/test_rubric_docs_group.py` pass unchanged. Run `make guard` (both archives). A doc mention on this branch that the fixed check then fails is fixed in this ticket.
- No user-facing page says how to install lychee, markdownlint-cli2 and mmdc (with puppeteer's `chrome-headless-shell`), which `rubric check --docs` needs. `docs/workflow/spec-review.md` and `docs/WORKFLOW_COMMANDS.md`'s "Before you start" give each install command from its `Tool(...)` hint in `runtime/rubric/docgate.py`. `scripts/install-rubric-tools.sh` stays out of `plugin/`.
- `plugin/commands/spec/review.md`, "Docs, after a pass", gains a branch for a `flagged` `rubric check --docs`, in Step 3's form: attended, each not measured record with its install hint and an `AskUserQuestion` (install and rerun, or stop); under a goal, `review/result.md`'s Blocked table with `rubric check --docs` as the gate.
- `docs/GOAL_RUNS.md` offers accept only for a `passed` result (Step 5) and says the final report starts with the Completion Status table, as the goal-prompt template's `<final_report>` does.
- `docs/domain/features.md` no longer says `rubric check` is not wired: `spec:review`, `spec:complete` and the goal run call it.
- The network sentence in `plugin/README.md`, and its copies in `docs/architecture/external-integrations.md` and `docs/intake-existing-docs.md`, name the `claude` process `guard run-batches` starts, which talks to Anthropic.

**RED:** new `runtime/tests/test_rubric_docs_readme_removed.py`: the root README.md and `docs/a.md` name a removed `--frobnicate`; `doc-removed-names` fails and lists both. New `scripts/tests/test_review_rv8_text.py`: spec-review.md and WORKFLOW_COMMANDS.md's "Before you start" give the three install commands and `chrome-headless-shell`; review.md's "Docs, after a pass" has a `flagged` branch with `AskUserQuestion` and the Blocked table; GOAL_RUNS.md ties accept to `passed` and starts the final report with the Completion Status table; features.md has no "not wired"; the three network sentences name `guard run-batches`. Run: `cd runtime && PATH="$HOME/.cache/rubric-tools/bin:$PATH" uv run --no-project --with pytest python -m pytest tests/test_rubric_docs_readme_removed.py -q -p no:cacheprovider` and `cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/test_review_rv8_text.py -q -p no:cacheprovider`
**RED files:** runtime/tests/test_rubric_docs_readme_removed.py, scripts/tests/test_review_rv8_text.py
**Proved:** not run (fix ticket added at spec:review)

**Acceptance criteria:**
- [ ] Both RED commands pass.
- [ ] `runtime/tests/test_rubric_docs_group.py` passes unchanged.
- [ ] `make guard-check && make guard-test && make scripts-test && make validate` exit 0, and the `scripts/test-*.sh` loop passes.

---

### rubric-review-flow-rv-9: the suite and the coverage runs use parallel workers

**Skill:** fullstack-dev-skills:test-master
**Docs:** docs/operations/configuration.md
**Depends on:** none
**Type:** test
**Files:** Makefile, .claude/workflow-config.json, docs/operations/configuration.md, scripts/tests/test_suite_parallel_text.py
**Allow:** none
**Allow break:** none

Fix ticket from the owner's call on review time (2026-12-11). A full `rubric check` took 1 h 45 min, nearly all of it test-suite runs. Measured: `make guard-test` takes 327 s serially and 53 s with pytest-xdist (`-n auto --dist=worksteal`), 1762 passed in three parallel runs with the real tools kept; the tests share no state. `guard-test` and `scripts-test` run with xdist (version pinned). `rubric.coverageCommand` runs both suites through pytest-cov with xdist, keeping rubric's base settings by passing `--cov-config="${COVERAGE_RCFILE:-.coveragerc}"`, and still writes one combined `coverage.xml` with repo-relative file names.

**RED:** new `scripts/tests/test_suite_parallel_text.py`: the Makefile's `guard-test` and `scripts-test` recipes run pytest with `pytest-xdist` and `-n auto`; `rubric.coverageCommand` in `.claude/workflow-config.json` uses `pytest-cov`, `-n auto` and `--cov-config="${COVERAGE_RCFILE`. Run: `cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/test_suite_parallel_text.py -q -p no:cacheprovider`
**RED files:** scripts/tests/test_suite_parallel_text.py
**Proved:** not run (fix ticket added at spec:review)

**Acceptance criteria:**
- [ ] The RED command passes.
- [ ] `make guard-test` passes with the full count, in about a minute on this machine.
- [ ] The coverage command, run in a scratch worktree, exits 0 and writes `coverage.xml` naming `runtime/rubric/`, `runtime/tests/` and `scripts/` files, at a line rate close to the serial run's 88.4%.
- [ ] `make guard-check && make scripts-test && make validate` exit 0, and the `scripts/test-*.sh` loop passes.

---

### rubric-review-flow-rv-10: RED runs only the named tests, one run per commit, results kept across runs

**Skill:** fullstack-dev-skills:python-pro
**Docs:** docs/workflow/spec-review.md, docs/architecture/api-reference.md, docs/operations/configuration.md
**Depends on:** none
**Type:** test
**Files:** runtime/rubric/red.py, runtime/rubric/junit.py, runtime/rubric/coverage.py, runtime/rubric/gitutil.py, runtime/rubric/cli.py, runtime/tests/test_rubric_red_named.py, runtime/tests/test_rubric_shared_run.py, runtime/tests/test_rubric_cache.py, plugin/runtime/rubric.pyz, plugin/runtime/guard.pyz, .claude/workflow-config.json, docs/workflow/spec-review.md, docs/architecture/api-reference.md, docs/operations/configuration.md
**Allow:** none
**Allow break:** none

Fix ticket from the owner's call on review time (owner, 2026-12-11). A full `rubric check` takes 1 h 45 min; about 80 min of it is `runtime/rubric/red.py::check` running the whole `rubric.test` suite at each ticket's parent commit (15 tickets here), though it reads only the named tests. The rubric-runtime-core overview planned otherwise (run only the named tests at the parent; reuse one instrumented run per HEAD for JUnit XML and coverage), and the code left shortcut comments in `red.py` and `coverage.py`. Nothing is kept between runs either: each review round reruns the same parent and base suites. Three changes: a new optional key `rubric.testNamed`, the test command with a `{names}` placeholder that red fills with a pytest `-k` expression of the named tests' function names and runs at the parent instead of `rubric.test`; when `rubric.coverageCommand` also writes the JUnit files `rubric.junit` names, the suite checks take their cases from that run instead of running `rubric.test` again at the same commit; and each finished run is kept under `<git common dir>/rubric/cache/`, keyed by a hash of the commit, the command, the overlay, the report settings and the rubric build, with `rubric check --no-cache` to ignore and overwrite it.

**RED:** new `runtime/tests/test_rubric_red_named.py`, `runtime/tests/test_rubric_shared_run.py` and `runtime/tests/test_rubric_cache.py`: with `rubric.testNamed` set, red runs only the named tests at the parent and still fails a ticket whose named test passed there; the suite checks read the coverage run's JUnit without running `rubric.test`; a second `rubric check` reuses the kept runs and `--no-cache` runs them again. Run: `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_red_named.py tests/test_rubric_shared_run.py tests/test_rubric_cache.py -q -p no:cacheprovider`
**RED files:** runtime/tests/test_rubric_red_named.py, runtime/tests/test_rubric_shared_run.py, runtime/tests/test_rubric_cache.py
**Proved:** not run (fix ticket added at spec:review)

**Acceptance criteria:**
- [ ] The RED command passes.
- [ ] Without `rubric.testNamed`, red runs `rubric.test` at the parent as before, and without a coverage command the suite checks run `rubric.test`.
- [ ] `.claude/workflow-config.json` sets `rubric.testNamed`, and its `coverageCommand` writes `junit.xml` from both pytest runs.
- [ ] `make guard-check`, `make validate`, `make guard-test` and `make scripts-test` exit 0, and the `scripts/test-*.sh` loop passes.

---

### rubric-review-flow-rv-11: RED runs once at the end of spec:review; spec:complete trusts the result

**Skill:** fullstack-dev-skills:prompt-engineer
**Docs:** docs/workflow/spec-review.md, docs/workflow/spec-complete.md, docs/WORKFLOW_COMMANDS.md, docs/architecture/api-reference.md
**Depends on:** none
**Type:** test
**Files:** plugin/commands/spec/review.md, plugin/commands/spec/complete.md, runtime/rubric/cli.py, runtime/rubric/gitutil.py, runtime/tests/test_rubric_skip.py, scripts/tests/test_review_red_at_end_text.py, plugin/runtime/rubric.pyz, plugin/runtime/guard.pyz, docs/workflow/spec-review.md, docs/workflow/spec-complete.md, docs/WORKFLOW_COMMANDS.md, docs/architecture/api-reference.md
**Allow:** none
**Allow break:** none

Fix ticket from the owner's call on review time (owner, 2026-12-11). The red check proves each ticket's named tests failed at its parent commit and pass at HEAD; it is history, and a fix round cannot change it, though `spec:review` reruns the whole `rubric check` every round, and `spec:complete`'s no-rollup gate reruns it once more at HEAD. Four changes: a new `rubric check --skip <check>` flag, repeatable, that leaves the named check out of the run (an unknown name exits 2); every review round runs `rubric check` with `--skip red`, and one full run with the `--test` flags, red included, comes after the fix rounds and the docs step and before `review/result.md`, which records it; `spec:complete` trusts a passed `review/result.md` when the diff since its `**Head:**` touches nothing outside the spec's folder, and runs the full check only when code changed since; and a run with a problem (it crashed or wrote no report) is not kept on disk, so it runs again next time.

**RED:** new `runtime/tests/test_rubric_skip.py` and `scripts/tests/test_review_red_at_end_text.py`: `--skip red` leaves no red record and `overall` stands without it; an unknown `--skip` name exits 2; a run with a problem is not kept; review.md's rounds run `--skip red` and a final full run with `--test` comes before `review/result.md`; complete.md's no-rollup path reruns `rubric check` only when the diff since the result's Head leaves the spec folder; review.md no longer says the rerun is cheap. Run: `cd runtime && PATH="$HOME/.cache/rubric-tools/bin:$PATH" PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_skip.py -q -p no:cacheprovider` and `cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/test_review_red_at_end_text.py -q -p no:cacheprovider`
**RED files:** runtime/tests/test_rubric_skip.py, scripts/tests/test_review_red_at_end_text.py
**Proved:** not run (fix ticket added at spec:review)

**Acceptance criteria:**
- [ ] The RED commands pass.
- [ ] Completed runs, with passing or failing tests, are still kept, and `--no-cache` still runs them again.
- [ ] The Blocked-ticket acceptance text in complete.md's Step 1 is unchanged.
- [ ] `make guard-check`, `make validate`, `make guard-test` and `make scripts-test` exit 0, and the `scripts/test-*.sh` loop passes.

---

### rubric-review-flow-rv-12: cmd_check under CCN 15, and the build hash without importlib.resources

**Skill:** fullstack-dev-skills:python-pro
**Docs:** none
**Depends on:** none
**Type:** stand-in
**Files:** runtime/rubric/cli.py, runtime/rubric/gitutil.py, plugin/runtime/rubric.pyz, plugin/runtime/guard.pyz
**Allow:** none
**Allow break:** none

Fix ticket from review round 7 (3 min 9 s, the first run on the rv-10 and rv-11 rubric). Two gates failed on code rv-10 and rv-11 added: complexity, `runtime/rubric/cli.py::cmd_check` at CCN 20 after `--no-cache` and `--skip`; static-security, semgrep `python.lang.compatibility.python37.python37-compatibility-importlib2` on `from importlib import resources` in `runtime/rubric/gitutil.py`, which `_build` uses to hash rubric's own source. The project needs Python 3.11, so the finding is a false alarm, but rubric runs semgrep with `--disable-nosem`, so a suppression comment cannot answer it. `cmd_check` moves argument checks and printing into helpers, with no change in behaviour; `_build` hashes the `.pyz` archive it runs from, or the `.py` files beside it when run from source.

**RED:** stand-in: `lizard -C 15 -w runtime/rubric/cli.py` exits 1 (cmd_check, CCN 20), and `semgrep scan --config p/default --severity ERROR --error --disable-nosem --metrics=off -q runtime/rubric/gitutil.py` exits 1 (python37-compatibility-importlib2).
**RED files:** none
**Proved:** not applicable (stand-in)

**Acceptance criteria:**
- [ ] Both RED commands exit 0.
- [ ] `runtime/tests/test_rubric_cache.py`, `test_rubric_skip.py` and `test_rubric_core.py` pass unchanged.
- [ ] `make guard-check && make guard-test && make scripts-test && make validate` exit 0, and the `scripts/test-*.sh` loop passes.

---

### rubric-review-flow-rv-13: the browser mmdc needs, rubric keys for users and stale review docs

**Skill:** fullstack-dev-skills:code-documenter
**Docs:** docs/WORKFLOW_COMMANDS.md, docs/workflow/spec-review.md, docs/TRACKER_SETUP.md, docs/operations/configuration.md, docs/workflow/ticket-complete.md, docs/domain/features.md
**Depends on:** none
**Type:** test
**Files:** docs/WORKFLOW_COMMANDS.md, docs/workflow/spec-review.md, docs/TRACKER_SETUP.md, docs/operations/configuration.md, docs/workflow/ticket-complete.md, docs/domain/features.md, plugin/commands/workflow-manifest.yaml, scripts/tests/test_review_round8_docs_text.py, scripts/tests/test_review_rv8_text.py, scripts/test-command-rules.sh
**Allow:** none
**Allow break:** none

Fix ticket from the docs grader, review round 8 (owner, 2026-12-11), all flag-only findings:

- `docs/WORKFLOW_COMMANDS.md` ("Before you start") and `docs/workflow/spec-review.md` give `npx puppeteer browsers install chrome-headless-shell`, which runs the latest puppeteer (26.x) and installs a browser mmdc 12.2.0's puppeteer (25.x) cannot use; with an empty puppeteer cache the pinned mmdc fails and `mermaid` is not measured. Both docs give a command that runs `puppeteer browsers install` from mmdc's own package. `runtime/rubric/docgate.py`'s mmdc hint names no browser command, so it stays.
- `docs/TRACKER_SETUP.md`: the `verify` row says the commands run once per ticket, in `ticket:complete`; the `docsRoot` row says `spec:review`'s doc writer keeps the docs current; the test-file paragraph says the review's `rubric check` (`red` and `tests-removed`) catches a changed test, with no tamper scan.
- `docs/TRACKER_SETUP.md`'s key table and `docs/WORKFLOW_COMMANDS.md`'s "Before you start" name `rubric.test`, `rubric.coverageCommand` and `rubric.testNamed`, say that without `rubric.test` the suite and red checks are not measured so a review is `flagged`, never `passed`, and link `docs/operations/configuration.md`. That page's list of keys this repository sets names `rubric`.
- `docs/workflow/ticket-complete.md` says an attended failed check is reported and the command stops.
- `docs/domain/features.md` says `spec:complete` reruns `rubric check` only when code changed since the review's result.
- `plugin/commands/workflow-manifest.yaml` drops "spec:review blind verifiers" and "spec:complete docs:verify".

**RED:** new `scripts/tests/test_review_round8_docs_text.py`: the two docs hold no bare `npx puppeteer browsers install chrome-headless-shell` and hold the corrected command; TRACKER_SETUP.md's `verify`, `docsRoot` and test-file text; the `rubric.*` keys in TRACKER_SETUP.md and "Before you start"; configuration.md's list names `rubric`; ticket-complete.md's attended stop; features.md's conditional rerun; the manifest's stale comments gone. Run: `cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/test_review_round8_docs_text.py -q -p no:cacheprovider`
**RED files:** scripts/tests/test_review_round8_docs_text.py
**Proved:** not run (fix ticket added at spec:review)

**Acceptance criteria:**
- [ ] The RED command passes.
- [ ] With `PUPPETEER_CACHE_DIR` set to an empty folder, the documented browser command followed by the pinned mmdc renders a one-line diagram with exit 0.
- [ ] `scripts/tests/test_review_rv8_text.py` passes, its install list naming the corrected command.
- [ ] `make guard-check && make guard-test && make scripts-test && make validate` exit 0, and the `scripts/test-*.sh` loop passes.

---

### rubric-review-flow-rv-14: rv-13's text test imports rv-8's helpers

**Skill:** fullstack-dev-skills:python-pro
**Docs:** none
**Depends on:** none
**Type:** stand-in
**Files:** scripts/tests/test_review_round8_docs_text.py
**Allow:** none
**Allow break:** none

Fix ticket from review round 9 (161 s, duplication gate). `scripts/tests/test_review_round8_docs_text.py` copies `ROOT`, `read` and `section` from `scripts/tests/test_review_rv8_text.py` (61 tokens). Import them, as rv-4 did; `scripts/tests/conftest.py` already puts `scripts/` on the path, and test modules import from one another. No assertion changes.

**RED:** stand-in: `jscpd --min-tokens 50 --exit-code 1 --silent scripts/tests/test_review_round8_docs_text.py scripts/tests/test_review_rv8_text.py` finds 1 clone and exits 1.
**RED files:** none
**Proved:** not applicable (stand-in)

**Acceptance criteria:**
- [ ] The RED command exits 0.
- [ ] Both test files pass unchanged in their assertions.
- [ ] `make scripts-test && make validate` exit 0, and the `scripts/test-*.sh` loop passes.

---

### rubric-review-flow-rv-15: Goal prompts run verify once per ticket

**Skill:** fullstack-dev-skills:prompt-engineer
**Docs:** as the change needs
**Depends on:** none
**Type:** test
**Files:** docs/specs/todo/rubric-review-flow/goal-prompt.md, scripts/tests/test_goal_verify_once_text.py
**Allow:** none
**Allow break:** none

From the owner's goal-run speed review (2026-12-11). This spec's goal prompt `<per_ticket_loop>` step 2 runs every `verify` command, and `ticket:complete` runs them again: verify ran twice per ticket (about 90 s each now, about 6 min before rv-9). The template already runs it once. Delete the step here; a text test keeps the template's loop free of a verify step.

**RED:** new tests in the ticket's own new test file, failing on assertions before the change; the command is recorded in the Completion Status row.
**RED files:** scripts/tests/test_goal_verify_once_text.py
**Proved:** not run (fix ticket added at spec:review)

**Acceptance criteria:**
- [ ] The RED tests pass.
- [ ] `make guard-check && make validate && make guard-test && make scripts-test` exit 0, and the `scripts/test-*.sh` loop passes.

---

### rubric-review-flow-rv-16: In goal mode one GREEN run and one summary per ticket

**Skill:** fullstack-dev-skills:prompt-engineer
**Docs:** as the change needs
**Depends on:** none
**Type:** test
**Files:** plugin/commands/ticket/execute.md, plugin/commands/ticket/complete.md, plugin/references/specs/templates/goal-prompt.md, scripts/tests/test_goal_one_green_text.py
**Allow:** none
**Allow break:** none

From the owner's goal-run speed review (2026-12-11). Under a goal, `ticket:complete` reruns GREEN that `ticket:execute` Step 6 just ran with nothing changed, and each ticket prints two summary tables nobody reads. In goal mode, execute's Step 7 summary is skipped and complete's Step 2 runs the verify commands only (GREEN is part of the full suite); attended mode keeps both.

**RED:** new tests in the ticket's own new test file, failing on assertions before the change; the command is recorded in the Completion Status row.
**RED files:** scripts/tests/test_goal_one_green_text.py
**Proved:** not run (fix ticket added at spec:review)

**Acceptance criteria:**
- [ ] The RED tests pass.
- [ ] `make guard-check && make validate && make guard-test && make scripts-test` exit 0, and the `scripts/test-*.sh` loop passes.

---

### rubric-review-flow-rv-17: Fewer re-reads per ticket; one-line Notes

**Skill:** fullstack-dev-skills:prompt-engineer
**Docs:** as the change needs
**Depends on:** none
**Type:** test
**Files:** plugin/commands/ticket/execute.md, plugin/commands/ticket/complete.md, plugin/references/specs/templates/goal-prompt.md, plugin/references/specs/templates/implementation-plan.md, scripts/tests/test_goal_rereads_text.py
**Allow:** none
**Allow break:** none

From the owner's goal-run speed review (2026-12-11). Each ticket re-reads about 24k words before any code: the goal prompt after every ticket, the overview, `unattended.md` twice, the whole plan with paragraph-long Notes. The goal prompt is re-read only after a compaction or resume (`<context_hygiene>`); the overview and `unattended.md` once per session; the Completion Status Notes cell is capped at one line (`RED exit n; GREEN exit 0; <deviation in ten words or fewer>`).

**RED:** new tests in the ticket's own new test file, failing on assertions before the change; the command is recorded in the Completion Status row.
**RED files:** scripts/tests/test_goal_rereads_text.py
**Proved:** not run (fix ticket added at spec:review)

**Acceptance criteria:**
- [ ] The RED tests pass.
- [ ] `make guard-check && make validate && make guard-test && make scripts-test` exit 0, and the `scripts/test-*.sh` loop passes.

---

### rubric-review-flow-rv-18: No guard-era text in plans, prompts and skills

**Skill:** fullstack-dev-skills:prompt-engineer
**Docs:** as the change needs
**Depends on:** none
**Type:** test
**Files:** plugin/references/specs/templates/implementation-plan.md, plugin/references/specs/templates/goal-prompt.md, plugin/commands/spec/create.md, plugin/skills/ticket-guard/SKILL.md, scripts/tests/test_no_guard_era_text.py
**Allow:** none
**Allow break:** none

From the owner's goal-run speed review (2026-12-11). Plan tickets still say `Run: guard run red ...`, goal prompts name guard-hook stops, and the ticket-guard skill's description says ticket:execute uses it, though no command starts a marker; models stop to reconcile them. Remove them from the templates, spec:create and the skill's trigger. `Proved:` stays: `guard plan-check` still requires it, and guard-removal takes it out.

**RED:** new tests in the ticket's own new test file, failing on assertions before the change; the command is recorded in the Completion Status row.
**RED files:** scripts/tests/test_no_guard_era_text.py
**Proved:** not run (fix ticket added at spec:review)

**Acceptance criteria:**
- [ ] The RED tests pass.
- [ ] `make guard-check && make validate && make guard-test && make scripts-test` exit 0, and the `scripts/test-*.sh` loop passes.

---

### rubric-review-flow-rv-19: `<finish>` runs only the checks rubric does not

**Skill:** fullstack-dev-skills:prompt-engineer
**Docs:** as the change needs
**Depends on:** none
**Type:** test
**Files:** plugin/references/specs/templates/goal-prompt.md, scripts/tests/test_finish_checks_text.py
**Allow:** none
**Allow break:** none

From the owner's goal-run speed review (2026-12-11). `<finish>` reruns the full verify set after the last ticket verified it, and spec:review's `rubric check` runs the suites again minutes later. `<finish>` keeps only the checks `rubric check` does not run (in this repo `make guard-check`, `make validate` and the shell suites).

**RED:** new tests in the ticket's own new test file, failing on assertions before the change; the command is recorded in the Completion Status row.
**RED files:** scripts/tests/test_finish_checks_text.py
**Proved:** not run (fix ticket added at spec:review)

**Acceptance criteria:**
- [ ] The RED tests pass.
- [ ] `make guard-check && make validate && make guard-test && make scripts-test` exit 0, and the `scripts/test-*.sh` loop passes.

---

### rubric-review-flow-rv-20: Human-voice after the doc writer

**Skill:** fullstack-dev-skills:prompt-engineer
**Docs:** as the change needs
**Depends on:** none
**Type:** test
**Files:** plugin/references/specs/templates/goal-prompt.md, plugin/commands/spec/review.md, plugin/references/review/doc-writer.md, scripts/tests/test_human_voice_after_writer_text.py
**Allow:** none
**Allow break:** none

From the owner's goal-run speed review (2026-12-11). The goal prompt's `<finish>` runs the human-voice pass before spec:review's doc writer rewrites the docs, so the writer's docs never get it. The pass moves into spec:review's docs step, after the writer and before the docs commit.

**RED:** new tests in the ticket's own new test file, failing on assertions before the change; the command is recorded in the Completion Status row.
**RED files:** scripts/tests/test_human_voice_after_writer_text.py
**Proved:** not run (fix ticket added at spec:review)

**Acceptance criteria:**
- [ ] The RED tests pass.
- [ ] `make guard-check && make validate && make guard-test && make scripts-test` exit 0, and the `scripts/test-*.sh` loop passes.

---

### rubric-review-flow-rv-21: End-to-end rubric tests share their real runs

**Skill:** fullstack-dev-skills:test-master
**Docs:** as the change needs
**Depends on:** none
**Type:** stand-in
**Files:** runtime/tests/test_rubric_cache.py, runtime/tests/test_rubric_security.py, runtime/tests/test_rubric_skip.py, runtime/tests/conftest.py
**Allow:** none
**Allow break:** none

From the owner's goal-run speed review (2026-12-11). Four end-to-end tests that run a whole real-tool `rubric check` take 19 to 34 s each and set `make guard-test`'s floor under xdist (58 to 78 s). Share one real run per module where tests only read its records; same assertions, real tools.

**RED:** stand-in: `--durations=10` on `make guard-test` shows the four end-to-end tests at 19 to 34 s each; after the change the slowest of them is well under that, with every test still passing.
**RED files:** none
**Proved:** not applicable (stand-in)

**Acceptance criteria:**
- [ ] The RED tests pass.
- [ ] `make guard-check && make validate && make guard-test && make scripts-test` exit 0, and the `scripts/test-*.sh` loop passes.

---

### rubric-review-flow-rv-22: `guard run-batches` starts a fresh process per batch

**Skill:** fullstack-dev-skills:python-pro
**Docs:** as the change needs
**Depends on:** none
**Type:** test
**Files:** runtime/ticket_guard/batches.py, runtime/tests/test_guard_batches.py, plugin/runtime/guard.pyz, plugin/runtime/rubric.pyz, docs/GOAL_RUNS.md, runtime/tests/test_guard_batches_fresh.py
**Allow:** runtime/tests/test_guard_batches.py::test_runs_batches_in_one_session_with_compact_between
**Allow break:** none

From the owner's goal-run speed review (2026-12-11). Before each batch after the first, `run_batches` starts a `claude -p "/compact" --resume` process, then the batch with `--resume`: two process starts and a full compaction per batch. State is rebuilt from the plan and `git log` by design. Each batch becomes one fresh `claude -p` process with no resume.

**RED:** new tests in the ticket's own new test file, failing on assertions before the change; the command is recorded in the Completion Status row.
**RED files:** runtime/tests/test_guard_batches_fresh.py
**Proved:** not run (fix ticket added at spec:review)

**Acceptance criteria:**
- [ ] The RED tests pass.
- [ ] `make guard-check && make validate && make guard-test && make scripts-test` exit 0, and the `scripts/test-*.sh` loop passes.

---

### rubric-review-flow-rv-23: One LRU-bounded cache for rubric runs and verify commands

**Skill:** fullstack-dev-skills:python-pro
**Docs:** as the change needs
**Depends on:** none
**Type:** test
**Files:** runtime/rubric/gitutil.py, runtime/rubric/cli.py, runtime/tests/test_rubric_cache_lru.py, plugin/runtime/rubric.pyz, plugin/runtime/guard.pyz, .claude/workflow-config.json, plugin/commands/ticket/complete.md, docs/operations/configuration.md
**Allow:** none
**Allow break:** none

From the owner's goal-run speed review (2026-12-11). rubric's run cache under the git common dir grows without bound. It gets an LRU bound (entries and size, oldest-used evicted on write, atomic writes). Verify commands share it through `rubric cached -- <command>`, keyed by the working tree's content, the command and the rubric build, so a retry or a resumed run on an unchanged tree reuses the result; `--no-cache` works the same everywhere. When red reruns a ticket whose tests changed since a kept run and the result flips, the record says the tests changed after RED.

**RED:** new tests in the ticket's own new test file, failing on assertions before the change; the command is recorded in the Completion Status row.
**RED files:** runtime/tests/test_rubric_cache_lru.py
**Proved:** not run (fix ticket added at spec:review)

**Acceptance criteria:**
- [ ] The RED tests pass.
- [ ] `make guard-check && make validate && make guard-test && make scripts-test` exit 0, and the `scripts/test-*.sh` loop passes.

---

### rubric-review-flow-rv-24: three flaky tests

**Skill:** fullstack-dev-skills:debugging-wizard
**Docs:** none
**Depends on:** none
**Type:** stand-in
**Files:** scripts/test-command-rules.sh, scripts/test-eval-intake.sh, scripts/test-plugin-tree.sh, scripts/test-eval-loop.sh, scripts/test-severity-rules.sh, scripts/test-eval-workflow.sh, scripts/test-launch-command.sh, runtime/tests/test_guard_subfolder.py, runtime/tests/test_guard_red_recognised.py, runtime/tests/test_guard_red_folder.py, runtime/tests/test_guard_hooks.py
**Allow:** none
**Allow break:** none

From the owner's goal-run speed review (2026-12-11), on an investigation of intermittent failures. (1) The shell suites run under `set -o pipefail` and assert with `printf '%s\n' "$x" | grep -q`; grep exits on its first match, printf's later writes hit a closed pipe, SIGPIPE makes the pipeline fail and the assertion reports a fail for a match: `test-command-rules.sh` failed 49 of 300 runs under load. Feed grep a here-string. (2) `test_guard_subfolder.py::test_rerun_from_a_subfolder_gives_the_candidate_an_untracked_file_outside_it` compares output holding elapsed seconds (`took 0.1s` against `0.0s`): 7 of 20 under load. Normalise only the timing values. (3) On an overloaded machine something outside the tests SIGKILLs short-lived git children; the RED test helpers then read the last evidence record and fail with `KeyError: 'valid'`. Assert the record is a run record first, naming the exit code and stderr. A retry inside the runtime is an owner decision, not this ticket.

**RED:** stand-in: under CPU load (16 `yes` processes), `for i in $(seq 300); do bash scripts/test-command-rules.sh >/dev/null 2>&1 || echo FAIL; done | grep -c FAIL` counts failures (49 before), and 20 runs of the subfolder test fail some (7 before).
**RED files:** none
**Proved:** not applicable (stand-in)

**Acceptance criteria:**
- [ ] Both RED loops count 0 failures; every suite's pass count is unchanged.
- [ ] `make guard-check && make validate && make guard-test && make scripts-test` exit 0, and the `scripts/test-*.sh` loop passes.

---

### rubric-review-flow-rv-25: every RED test is counted and named

**Skill:** fullstack-dev-skills:test-master
**Docs:** docs/workflow/spec-review.md, docs/workflow/ticket-execute.md
**Depends on:** none
**Type:** test
**Files:** plugin/commands/ticket/execute.md, plugin/commands/ticket/complete.md, plugin/commands/spec/review.md, plugin/references/specs/templates/implementation-plan.md, runtime/rubric/red.py, runtime/rubric/plan.py, plugin/runtime/rubric.pyz, plugin/runtime/guard.pyz, docs/workflow/spec-review.md, docs/workflow/ticket-execute.md, scripts/tests/test_red_counting_text.py, runtime/tests/test_rubric_red_unnamed.py, scripts/tests/test_docs_graders_fixes_text.py, docs/TRACKER_SETUP.md, docs/WORKFLOW_COMMANDS.md, docs/architecture/external-integrations.md, docs/intake-existing-docs.md, docs/operations/configuration.md, plugin/README.md
**Allow:** none
**Allow break:** none

From the owner, 2026-12-11, after a side note that eleven tests had been left out of the red check over the rounds, six of them without a ruling. Tests must not drop out of the failed-first check unseen. (1) `ticket:execute` Step 4 reports the RED count (tests written, failed, passed) and names every RED test that passed: a control, carried into the Completion Status Notes. (2) `spec:review` Step 1 names every test in each ticket's RED files; the run reports `tests in RED files N, named M, left out K`, and `review/result.md` holds a "Left out of red" table (ticket, test, reason, ruling); a test left out needs the owner's ruling (attended: one `AskUserQuestion` per test or per batch with each test listed; under a goal nothing is left out and controls are listed for the owner). (3) rubric's red record lists, as shown items, every test in a ticket's RED files (from the plan) that no `--test` names, so no round can leave one out silently; it never changes red's status. The owner folded in four docs fixes from the final-head docs graders: `rubric cached` and the rubric call on the setup pages, `rubric.junit` beside `rubric.test`, buf in the network lists, and fifteen `rubric.*` keys.

**RED:** new `scripts/tests/test_red_counting_text.py` (execute.md, complete.md, review.md and the plan template hold the counting and ruling rules) and `runtime/tests/test_rubric_red_unnamed.py` (red lists a RED-file test no `--test` names). Run: `cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/test_red_counting_text.py -q -p no:cacheprovider` and `cd runtime && PATH="$HOME/.cache/rubric-tools/bin:$PATH" PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_red_unnamed.py -q -p no:cacheprovider`
**RED files:** scripts/tests/test_red_counting_text.py, runtime/tests/test_rubric_red_unnamed.py, scripts/tests/test_docs_graders_fixes_text.py
**Proved:** not run (fix ticket added at spec:review)

**Acceptance criteria:**
- [ ] Both RED commands pass.
- [ ] `make guard-check && make validate && make guard-test && make scripts-test` exit 0, and the `scripts/test-*.sh` loop passes.

---

### rubric-review-flow-rv-26: rrf-10's vacuous RED test fails before rrf-10

**Skill:** fullstack-dev-skills:test-master
**Docs:** none
**Depends on:** none
**Type:** test
**Files:** scripts/tests/test_rubric_callers_text.py, scripts/tests/test_rrf10_defines_rubric_text.py
**Allow:** none
**Allow break:** none

From the red-check audit after review round 13 (owner, 2026-12-11). rrf-10's `scripts/tests/test_rubric_callers_text.py::test_every_command_calling_rubric_defines_it` asserts that every command calling `rubric <moved command>` defines `runtime/rubric.pyz`; at rrf-10's parent no command calls `rubric`, so it holds vacuously and cannot prove rrf-10's work. Add a test that names the commands rrf-10 moved to `rubric` (from rrf-10's diff, e.g. `plugin/commands/spec/status.md`) and asserts each defines `runtime/rubric.pyz`: it fails at rrf-10's parent and passes at HEAD. The vacuous test stays as a regression guard.

**RED:** new `scripts/tests/test_rrf10_defines_rubric_text.py`; run at rrf-10's parent (the parent of its first `Ticket: rrf-10` commit) with the file overlaid it fails on assertions, and at HEAD it passes. Run: `cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/test_rrf10_defines_rubric_text.py -q -p no:cacheprovider`
**RED files:** scripts/tests/test_rrf10_defines_rubric_text.py
**Proved:** not run (fix ticket added at spec:review)

**Acceptance criteria:**
- [ ] The new test fails at rrf-10's parent and passes at HEAD.
- [ ] `make scripts-test && make validate` exit 0, and the `scripts/test-*.sh` loop passes.

---

## Proposed tracker changes

Changes `spec:create` may not make on its own (create, split, close, transition, membership, labels), new issues a goal run found, and debt follow-ups. Nothing here is written to the tracker until the owner approves it, usually at `spec:complete`.

| # | Change | Plain example | Files | Duplicate check |
|---|--------|---------------|-------|-----------------|
| 1 | Retire the evals that measure the guard and docs:verify (owner decision 13) | `evals/workflow`, `eval-goal-guard` and `evals/spec-complete-docs` score behaviour this spec removes | `evals/workflow/`, `scripts/test-eval-workflow.sh`, `scripts/eval_workflow_run.py`, `evals/spec-complete-docs/`, `scripts/eval_spec_complete_docs_run.py`, `scripts/test-eval-loop.sh`, `Makefile` | guard-removal (gr-3 deletes the guard) |
| 2 | Take down the plugin pin at `spec:complete` (owner decision 9) | Reset `goal.extraArgs` to `plugin` and remove `.claude/worktrees/plugin-pin`; the pinned `spec:complete` has no step for it, so the owner does it by hand | `.claude/workflow-config.json` | none |
| 3 | `guard rerun` leaves a ticket's new files untracked in its clean worktree, so `make validate` (skill-linter rule P02) fails every ticket that adds a file under `plugin/` | rrf-9 adds `plugin/references/review/anchors/c01.md`; `guard rerun` copies it into the worktree unstaged and `make validate` exits 2 there, though it exits 0 in the checkout once the file is staged | `runtime/ticket_guard/boundary.py::rerun`, `::_copy` | none open; guard-removal deletes the guard, so this may only need a note for the shim release |
| 4 | `plugin/README.md`'s network sentence omits lychee (found in rrf-12) | `rubric check --docs` runs the shown `doc-links-external` check, lychee without `--offline`, which requests every external link in the changed docs; the README names only semgrep, osv-scanner and `gh` | `plugin/README.md`, `runtime/rubric/docgate.py::external` | none open; rrf-5 owned the sentence and is Done |
| 5 | `rubric check --json` records absolute local paths in its command fields (found at spec:review) | the saved `review/check.json` held `$HOME/.cache/rubric-tools/bin/semgrep` and `/tmp/rubric-security-<random>/gitleaks.json`; committing it puts the machine's paths in git, so this run replaced them by hand in a second review commit | `runtime/rubric/result.py::lookup`, `runtime/rubric/security.py::secrets_check`, `runtime/rubric/structure.py::duplication_check`, `plugin/commands/spec/review.md` Step 1 | none open |
| 6 | **Must fix before the v0.6.0 release.** Clear the 9 semgrep ERROR findings in rubric-runtime-core code (found at spec:review round 0, ruled out of this spec's scope by the owner on 2026-12-10) | `subprocess-shell-true` at `runtime/rubric/coverage.py:158`, `:169`, `junit.py:182`, `:187`, `lint.py:37`, `:60`, `shuffle.py:42`, `:47`; `use-defused-xml-parse` at `junit.py:84` | `runtime/rubric/coverage.py`, `junit.py`, `lint.py`, `shuffle.py` | none open |
| 7 | Bring 8 rubric-runtime-core functions to CCN 15 or less (found at spec:review round 0, ruled out of scope by the owner on 2026-12-10) | `runtime/rubric/api.py::_check` (22), `::_compare` (17), `block.py::save_and_restore` (20), `currentstate.py::check` (18), `docs.py::check` (19), `::drift` (18), `red.py::check` (17), `runtime/ticket_guard/hooks.py::pre_tool_use` (16) | the files named | none open; may share a ticket with 8 |
| 8 | Make the duplication check skip Markdown files (owner ruling, 2026-12-10; widened from spec docs to all Markdown after round 1) | round 1 found 23 new clones in Markdown: 11 between goal prompts, plans and overviews under `docs/specs/`, which copy template text by design, and 12 in command, agent and workflow-doc text under `plugin/` and `docs/workflow/` (the `rubric <command>` paragraph each command carries, shared agent rules, Inputs tables), which repeat so each page stands alone | `runtime/rubric/structure.py::duplication_check` | taken by rubric-review-flow-rv-5 (owner, 2026-12-11) |
| 9 | The spec-complete-docs eval scores a step `spec:complete` no longer runs (doc writer, after review round 5) | `scripts/eval_spec_complete_docs_run.py` still scores docs:verify (`verify-recall`, `verify-false-flags`), which `spec:complete` dropped in rrf-8; `evals/spec-complete-docs/EVAL.md` now carries an out-of-date note | `scripts/eval_spec_complete_docs_run.py`, `evals/spec-complete-docs/` | none open |
| 10 | rubric's cache keeps a run whose tests failed on a flake (review round 12) | a finished run with failing tests is kept like any other, so a rerun replays a flaky failure until `--no-cache`; round 12 replayed one semgrep-dependent test failure. Options: keep only passing runs, or keep failing ones for a short time | `runtime/rubric/gitutil.py::kept` | none open |
| 11 | A git child killed by a signal fails the guard and rubric (rv-24 investigation) | on an overloaded machine short-lived git children were SIGKILLed; tests now say so plainly, the runtime does not retry | `runtime/rubric/gitutil.py::git`, `runtime/ticket_guard` git helper | none open; owner decision needed |

---

## Open questions

Questions a skill or ticket needed answered that no one could answer during the run. Each blocks its ticket as `Blocked: question`; a goal run adds the row with `guard block <ticket> "question: ..." --question "<question>"`.

| # | Ticket | Question | Asked by |
|---|--------|----------|----------|
