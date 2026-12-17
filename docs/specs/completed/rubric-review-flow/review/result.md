# Review result

**Result:** passed
**Head:** ac97392
**Round:** 15

Rounds 1 to 4 ran on the owner's ruling of 2026-12-10: `rubric check` and `guard metrics` take `--base c02d17c`, so they grade only this spec's commits. Rounds 3 and 4 ran with `rubric.test` and `rubric.coverageCommand` set (322848b, 00867f2), so the suite, red and coverage checks were measured for the first time. Round 3 also named each ticket's RED tests by their full repo path; rounds 0 to 2 passed file paths, which match no test. Round 4 passed `--allow` for the three tests the spec removed on purpose (14b5946). All four rounds ran on the plugin pinned at 06061d5. Judgment items were not rescored. All twelve are flag-only, and round 0's scores stand.

Round 4 printed `failed`:

- **duplication:** 24 new clones, all in Markdown. The owner ruled them wontfix (Proposed tracker change 8), and rubric-review-flow-rv-5 makes the check skip Markdown.
- **red:** 5 of the 76 named tests passed at the parent of their ticket's first commit. Each checks that text already in place stays there, so it could never fail before its ticket. The plan's RED text names all five, which this spec reads in place of an AC table, since it introduced the AC table.
- **changed-line-coverage:** diff-cover exited 0, so changed lines reach 80%. Rubric still printed not measured, because diff-cover names no line of `runtime/tests/test_intake_features.py`. That file's one changed line continues a dict literal, which coverage.py counts on the statement's first line.

The suite, tests-removed and overall coverage (88.4% at head, 87.6% at the base) passed.

Round 5 printed `passed`, exit 0, at ccf2fcf on the plugin pin moved to c245513 (owner, 2026-12-11; the plan's Summary notes it). Before it ran:

- rubric-review-flow-rv-5 made the duplication check skip Markdown, carrying out the owner's wontfix ruling on Markdown clones.
- rubric-review-flow-rv-6 made changed-line coverage count a file the coverage report names, which removed the false not measured.
- The five keep-checks were left out of `--test`. Each asserts that text already in place stays there, so it can never fail at its ticket's parent; the red check proves a test went from failing to passing, which these never could. They still run in the suite, which passed. 74 tests were named, for 15 tickets; rv-2, rv-3 and rv-4 name none (refactor and stand-in).

Every gating record passed: ticket-status, complexity, duplication, secrets, static-security, security-warnings, dependencies, lint, suite, tests-removed (2117 tests), red, changed-line-coverage, and overall coverage (88.4% at head, 87.6% at the base). Flag-only: outside-plan failed (88 files the plan never mentions) and shuffled was not measured (`rubric.testShuffled` unset). api-breaks and layer-rules are not applicable.

Docs, after the pass: the doc writer updated 17 Markdown files (77e2013), and `rubric check --docs --base c02d17c` passed. Shown only: `doc-links-external` failed on one README badge link (reporoster.com). `doc-user-names` is not applicable, since this spec has no names table. The docs graders scored D1 1, D2 2, D3 1, D4 2 and D5 1, all flag-only (`review/judgment-docs.md`). This spec has no user flows table, so the D1 grader walked five flows taken from the overview's success criteria.

After round 5 the owner chose refine. rubric-review-flow-rv-7 and rv-8 fixed stale review text, the docs graders' gaps and a `doc-removed-names` defect (the root README.md now counts as a doc). Round 6 was stopped once rv-8 made it out of date. The owner then ruled that a round must take minutes, not 1 h 45, while keeping red's independent verification:

- rv-9: the suites and the coverage command run in parallel workers (suite 63 s, was about 330 s).
- rv-10: red runs only the named tests at each parent; one run per commit feeds the suite and coverage checks; finished runs are cached on disk across rounds.
- rv-11: rounds run `rubric check --skip red`; red runs once, in the final full run before this result; `spec:complete` trusts this result while only the spec folder changes.

The pin moved to 1e80b70 (rv-11). Round 7, the first run on it with an empty cache, took 189 s and failed on two gates rv-10 and rv-11 added: complexity (`cli.py::cmd_check` CCN 20) and static-security (semgrep's Python 3.7 rule on `importlib.resources`). rv-12 fixed both. Round 8, the final full run with red, passed in 83 s at 46ddbf3, reusing round 7's cached red and base runs. 102 tests were named; two control tests that confirm behaviour from before their ticket were left out for the same reason as the keep-checks (rv-8 `test_a_code_file_naming_the_flag_still_keeps_it_alive`, rv-11 `test_a_completed_run_with_failing_tests_is_still_kept`). Overall coverage 88.7% at head, 87.6% at the base; 2147 tests, none removed. `rubric check --docs` passed (shown only: the reporoster.com badge link).

Docs rescore after rv-8 to rv-12 (`review/judgment-docs.md`): D1 2, D2 1, D3 1, D4 1, D5 0, all flag-only. This grader read more of the docs than the earlier ones and found stale claims in `docs/TRACKER_SETUP.md` from before this spec's rewrite, a puppeteer browser step that installs the wrong Chrome, and `rubric.*` keys documented only on the internals page.

After round 8 the owner chose refine: rubric-review-flow-rv-13 fixed the round 8 docs findings (mmdc's own browser install, the `rubric.*` keys on user pages, stale `TRACKER_SETUP.md` claims). Round 9 (161 s) failed only on duplication, a helper rv-13's text test copied from rv-8's; rv-14 imports it. Round 10, the final full run with red and 111 named tests, passed in 188 s at 34acb42; `rubric check --docs` passed (shown only: the reporoster.com badge link). The docs items were not scored again after rv-13; they are flag-only and the round 8 scores stand.

After round 10 the owner ordered the goal-run speed work (2026-12-11): rv-15 to rv-20 trim the goal run's text (one verify, one GREEN and one summary per ticket, fewer re-reads, no guard-era text, a lean `<finish>`, human-voice after the doc writer), rv-21 speeds up the slowest end-to-end tests, rv-22 runs each `run-batches` batch as one fresh process, rv-23 bounds rubric's cache (LRU) and keys it by the code tree, with `rubric cached` for verify commands, and rv-24 fixes three flaky tests. They were built in parallel worktrees and cherry-picked in order. Round 11 (197 s) failed on red, four control tests that pass before their ticket by design, and on tests-removed, the batch test rv-22 renamed; the controls left `--test` and rv-22 gained an Allow line. Round 12 (87 s) failed when `test_rubric_security.py::test_a_semgrepignore_added_on_the_branch_does_not_hide_an_error` failed once under load (it passed three runs alone) and stopped the coverage command's scripts half, and the cache kept that finished run (Proposed tracker change 10). Round 13, the final run with `--no-cache`, red and 142 named tests, passed in 218 s at 77028cf; `rubric check --docs` passed (shown only: the reporoster.com badge link). The docs items were not scored again after rv-13; they are flag-only and the round 8 scores stand.

After round 13 the owner chose refine: rescore the docs, then, on a side note that tests had been left out of red over the rounds, count every RED test. An independent audit found 19 left out of round 13's 142 named tests, not 11: one WEAK (rrf-10's test held vacuously before rrf-10), six that fail first and were never named (added or moved by later tickets), and twelve controls. rubric-review-flow-rv-25 writes the counting into the procedure (ticket:execute reports the RED count and names controls; spec:review names every RED-file test and needs the owner's ruling to leave one out; rubric's red record lists unnamed RED-file tests) and folds in four docs fixes; rv-26 adds a test for rrf-10's work that fails before it. The owner ruled on each control (below), named the six, and credited rv-1's three inherited tests to rrf-9, which wrote them. Round 14 (172 s) failed only because rv-26's test was named under rv-26 instead of rrf-10, whose work it proves; round 15, the final run with red and 163 named tests, passed in 21 s. Shown only: semgrep crashed (exit -11) in `security-warnings`; the gating `static-security` scan passed. Docs rescored on the final head: D1 1, D2 1, D3 2, D4 2, D5 1, all flag-only (`judgment-docs.md`); rv-25 fixed the four findings named there.

## Left out of red

red: 174 tests in RED files, 163 named, 11 left out (12 entries: rrf-3's test is named by its `[complete.md]` case and left out by its `[execute.md]` case). Every ticket keeps named tests that fail at its parent; no control was edited after its ticket except rv-11's (by rv-21).

| Ticket | Test | Reason | Ruling |
|--------|------|--------|--------|
| rrf-2 | `scripts/tests/test_ticket_commands_text.py::test_complete_keeps_the_ticket_trailer` | control: `Ticket: <id>` was already in complete.md; rrf-2's diff never touches it | owner, 2026-12-11 |
| rrf-2 | `scripts/tests/test_ticket_commands_text.py::test_the_goal_prompt_keeps_the_reread_line` | control: the re-read line predates rrf-2 and its diff keeps it | owner, 2026-12-11 |
| rrf-3 | `scripts/tests/test_rubric_block_text.py::test_the_ticket_commands_define_rubric[execute.md]` | control: rrf-10 added execute.md's rubric definition first; the `[complete.md]` case is named | owner, 2026-12-11 |
| rrf-8 | `scripts/tests/test_complete_description_text.py::test_spec_current_still_asks_the_owner_which_changes_to_apply` | control: rrf-8's diff never touches spec/current.md | owner, 2026-12-11 |
| rrf-10 | `scripts/tests/test_rubric_callers_text.py::test_every_command_calling_rubric_defines_it` | weak: vacuous before rrf-10 (no command called rubric); kept as a regression guard, rv-26's test proves rrf-10 instead | owner, 2026-12-11 |
| rv-8 | `runtime/tests/test_rubric_docs_readme_removed.py::test_a_code_file_naming_the_flag_still_keeps_it_alive` | control: guards that rv-8's README pathspec change left the code-file branch alone | owner, 2026-12-11 |
| rv-11 | `runtime/tests/test_rubric_skip.py::test_a_completed_run_with_failing_tests_is_still_kept` | control: a run with cases was cached before rv-11; naming it would count a false RED, since its file now passes `--skip`, which rv-11 added | owner, 2026-12-11 |
| rv-15 | `scripts/tests/test_goal_verify_once_text.py::test_the_template_loop_has_no_verify_step` | control: rv-15 edited only the spec's own goal prompt; the template was fixed earlier | owner, 2026-12-11 |
| rv-17 | `scripts/tests/test_goal_rereads_text.py::test_the_template_rereads_the_goal_prompt_only_after_a_compaction_or_resume` | control: guards the compaction re-read rv-17 kept; a named test covers the cut | owner, 2026-12-11 |
| rv-18 | `scripts/tests/test_no_guard_era_text.py::test_the_goal_prompt_template_names_no_guard_hook_stop` | control: rv-18's diff leaves `<stops>` unchanged | owner, 2026-12-11 |
| rv-20 | `scripts/tests/test_human_voice_after_writer_text.py::test_the_goal_prompt_finish_has_no_human_voice_pass` | control: rv-20 never touches goal-prompt.md | owner, 2026-12-11 |
| rv-25 | `runtime/tests/test_rubric_red_unnamed.py::test_every_red_file_test_named_lists_nothing` | control: checks that nothing is listed when every test is named | owner, 2026-12-11 |

## Blocked

| Gate | Finding | Run 1 | Run 2 |
|------|---------|-------|-------|
| duplication | 2 new clones in this spec's own tests (`test_rubric_docs_group.py` and `test_rubric_mermaid.py`; `test_eval_judgment.py` and `test_eval_judgment_main.py`) | failed (round 1) | fixed by rubric-review-flow-rv-4 (round 2) |
| duplication | 23 to 24 new clones, all in Markdown: spec docs under `docs/specs/`, and command, agent and workflow-doc text under `plugin/` and `docs/workflow/` | failed (round 1) | passed (round 5) after rubric-review-flow-rv-5 |
| complexity | 8 functions over CCN 15, all in rubric-runtime-core code | failed (round 0) | out of scope (passed at base c02d17c); wontfix, Proposed tracker change 7 |
| static-security | 9 semgrep ERROR findings in `runtime/rubric/coverage.py`, `junit.py`, `lint.py`, `shuffle.py`, all rubric-runtime-core code | failed (round 0) | out of scope (passed at base c02d17c); wontfix, Proposed tracker change 6, must fix before v0.6.0 |
| tests-removed | 3 tests removed: `test_guard_batches.py::test_every_call_allows_the_ticket_guard_skill` (rrf-2), `::test_kickoff_says_a_check_that_needs_a_ticket_outside_the_batch_counts_as_skipped` (5b2461f, no ticket), `test_rubric_moved_commands.py::test_spec_status_has_no_gate_so_a_reviewed_spec_stays_in_review` (rrf-5) | failed (round 3) | passed (round 4) with `--allow`; the plan's Allow lines and Summary name them |
| red | 5 keep-checks passed before their ticket: rrf-10 `test_every_command_calling_rubric_defines_it`, rrf-2 `test_complete_keeps_the_ticket_trailer` and `test_the_goal_prompt_keeps_the_reread_line`, rrf-3 `test_the_ticket_commands_define_rubric`, rrf-8 `test_spec_current_still_asks_the_owner_which_changes_to_apply` | failed (round 3) | passed (round 5) with the five left out of `--test` |
| changed-line-coverage | round 3: the coverage sources left out the test folders; round 4: a false not measured on `runtime/tests/test_intake_features.py`, whose changed line continues a statement | not measured (round 3) | passed (round 5) after rubric-review-flow-rv-6 |
| shuffled | `rubric.testShuffled` unset (flag-only) | not measured | not measured |
