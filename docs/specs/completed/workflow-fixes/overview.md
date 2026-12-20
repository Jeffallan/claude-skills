# Workflow fixes

**Spec:** workflow-fixes
**Discovery:** none
**After:** none
**Feature areas:** runtime, spec workflow, tracker adapters, goal run
**Status:** Approved 2026-12-18
**Branch:** spec/workflow-fixes, base main at 423e1cf
**Created:** 2026-12-18

---

## Readiness

Every ticket the tracker groups under this spec, checked against the code before planning.

| Ticket | Readiness | Evidence or question |
|--------|-----------|----------------------|
| #569 | Ready | Owner decision 2026-12-18: the goal-prompt template's `<finish>` step compiles the current state in its own commit; `runtime/rubric/currentstate.py::check` and its pinned test stay |
| #570 | Ready | `runtime/rubric/plan.py::sections` toggles on a line starting with three backticks; `plan.py::fenced` already applies the full fence rule |
| #571 | Ready | `runtime/rubric/plan.py::add_question` numbers the new row from the line count, not the largest `#` cell |
| #572 | Ready | Owner decision 2026-12-18 (revised in planning: a merge-base walk lists the same commits as `verified..HEAD`): when `verified` is not an ancestor of HEAD, `runtime/rubric/docs.py::drift` takes code reasons from the tree diff `git diff <verified> HEAD`, treats the commit that lands the audited copy as no hand edit, and prints a warning naming the doc |
| #573 | Ready | `runtime/rubric/docs.py::_code_reasons` loops over `citations(text)` with no dedupe |
| #574 | Ready | Owner decision 2026-12-18: the triage proposal shows `Base:`, Step 5 cuts from it, and `spec:create` Setup rebases onto the branch the spec was cut from; `spec:complete` keeps the default branch as PR target |
| #576 | Ready | The config wizard in `plugin/references/adapters/operations.md` has no signal for a repo that ships the plugin it runs; `runtime/rubric/batches.py::claude_args` needs no change |
| #577 | Ready | Owner decision 2026-12-18: `discovery:approve` Step 2 and `spec:complete` Step 7 ask once per run (assign me, a label, both, neither); the GitHub adapters map it, the others skip it |
| #578 | Ready | `docs/GOAL_RUNS.md` stops at "apply the patch"; the intake-rubric spec's ir-3 rerun is the precedent to document |
| #579 | Ready | `runtime/rubric/block.py::save_and_restore` restores `assumptions.md` from `plan.keep_added_rows` and saves no copy; the copy is named `<ticket>-assumptions.md` beside the patch |
| #585 | Ready | Owner answer 2026-12-18: keep the pass proof removed; add `rubric plan-check` warnings for never-pass patterns as they are seen. This spec records the answer; no pattern is pending |
| #586 | Ready | Owner decision 2026-12-18: `runtime/rubric/plan.py::_red_files` refuses `RED files: none` for `test-gap` as for `test` |
| #587 | Ready | Owner decision 2026-12-18: `runtime/rubric/plan.py::commit` refuses an `assumptions.md` whose planning table differs from HEAD, with a `GuardError` naming the row |
| #588 | Ready | `runtime/rubric/tally.py::_lines` blanks fenced lines but not HTML-comment lines |

Only Ready tickets enter the plan and the goal prompt. Already done tickets are closed by `spec:complete`.

## 1. Purpose

Fix the workflow bugs and gaps the v0.6.x specs and releases left open before the launcher interface builds on them. Two of them (#569, #572) make `rubric current-state --check` and `rubric docs-drift` report stale or drifted docs that are current, which an outside caller would read as work to do.

## 2. Scope

**In:**
- #569: a finished goal run leaves the current state fresh
- #570: a four-backtick fence holding a three-backtick one no longer hides a plan section line
- #571: `rubric block --question` numbers from the largest existing number
- #572: `rubric docs-drift` after a squash merge compares the audited tree with HEAD instead of walking commits, and warns
- #573: a symbol cited twice gives one drift reason
- #574: `spec:triage` cuts from an approved base branch, and `spec:create` rebases onto it
- #576: the config wizard proposes `goal.extraArgs: ["--plugin-dir", "<folder>"]` for a repo that ships the plugin it runs
- #577: new tickets can be assigned to the owner or labelled, asked once per run
- #578: the guide says how to reopen a blocked ticket
- #579: `rubric block` saves the `assumptions.md` it restores
- #585: the answer is recorded and the ticket closed by `spec:complete`
- #586: `test-gap` tickets must name RED files
- #587: the plan commit refuses a flipped planning row
- #588: an example table inside an HTML comment is never the table `rubric tally --sequence` counts

**Out:**
- The launcher interface (#590 to #598), which comes after this spec
- Re-auditing the 13 intake docs whose `verified:` names the dropped commit 87782b6; #572 makes `docs-drift` read them correctly, and their reruns stay with each doc's owner
- `intake.py::tell_problems`' own fence toggle (same flaw as #570), noticed only
- Jira, Linear and text mappings of #577's assignee and label choice

## 3. Success criteria

- Every bug ticket's case is pinned by a test that fails before the fix and passes after: `make rubric-test` and `make scripts-test` pass
- `rubric docs-drift` on this repo no longer reports the 13 intake docs as edited outside the workflow because of the squash merge: `rubric docs-drift`
- The shipped archive matches the source: `make rubric-check`
- Skills and commands still validate: `make validate`

## 4. Acceptance and flows

| AC | Criterion | Test |
|----|-----------|------|
| AC1 | The goal-prompt template's `<finish>` step runs `rubric current-state` and commits it alone as `docs(system): compile current state` (#569) | scripts/tests/test_goal_prompt_finish_text.py::test_finish_compiles_the_current_state_in_its_own_commit |
| AC2 | A plan section whose line follows a four-backtick fence holding a three-backtick one is read (#570) | runtime/tests/test_guard_plan_check.py::test_plan_check_reads_the_section_line_after_a_four_backtick_fence_that_holds_a_three_backtick_one |
| AC3 | `rubric block --question` on a table numbered from 3 adds the row after the largest number (#571) | runtime/tests/test_rubric_block.py::test_a_question_numbers_from_the_largest_number_cell |
| AC4 | With an audit commit that is not an ancestor of HEAD, the squash commit that lands the audit is neither drift nor a hand edit, and code the audit read is not drift (#572) | runtime/tests/test_guard_docs.py::test_a_squash_merged_audit_does_not_count_main_commits_from_before_the_audit |
| AC5 | That case prints a `warning:` line naming the doc and its audit commit (#572) | runtime/tests/test_guard_docs.py::test_a_squash_merged_audit_warns_that_its_commit_is_not_on_this_branch |
| AC6 | A symbol cited twice in one doc gives one drift reason (#573) | runtime/tests/test_guard_docs.py::test_a_symbol_cited_twice_is_one_drift_reason |
| AC7 | `spec:triage` Step 4 shows `Base:` and Step 5 cuts from it, with no hardcoded default branch (#574) | scripts/tests/test_triage_base_branch_text.py::test_write_step_cuts_from_the_approved_base |
| AC8 | `spec:create` Setup rebases onto the branch the spec was cut from (#574) | scripts/tests/test_triage_base_branch_text.py::test_spec_create_rebases_onto_the_spec_base |
| AC9 | The config wizard names `.claude-plugin/plugin.json` and `--plugin-dir` as a signal and proposal (#576) | scripts/tests/test_wizard_plugin_dir_text.py::test_wizard_proposes_plugin_dir_for_a_shipped_manifest |
| AC10 | `discovery:approve` asks once per run to assign, label, both or neither, and passes it to `create` (#577) | scripts/tests/test_new_ticket_owner_text.py::test_approve_offers_assignee_or_label |
| AC11 | `spec:complete` Step 7 asks the same before filing tracker changes (#577) | scripts/tests/test_new_ticket_owner_text.py::test_complete_offers_assignee_or_label |
| AC12 | The GitHub Issues adapter's Create row maps assignee and label, creating a missing label first (#577) | scripts/tests/test_new_ticket_owner_text.py::test_github_create_row_names_assignee_and_label |
| AC13 | `docs/GOAL_RUNS.md` says how a Blocked row returns to Pending: unpack, `git apply -3`, rerun `spec:create` (#578) | scripts/tests/test_reopen_blocked_text.py::test_goal_runs_says_how_a_blocked_row_returns_to_pending |
| AC14 | `spec:create` names the rerun of a blocked ticket (#578) | scripts/tests/test_reopen_blocked_text.py::test_spec_create_names_the_rerun_of_a_blocked_ticket |
| AC15 | `rubric block` saves the working `assumptions.md` as `<ticket>-assumptions.md` beside the patch and names it (#579) | runtime/tests/test_guard_block.py::test_block_saves_the_assumptions_file_it_restores_beside_the_patch |
| AC16 | `rubric plan-check` refuses `RED files: none` on a `test-gap` ticket (#586) | runtime/tests/test_guard_plan_check.py::test_plan_check_refuses_none_for_red_files_on_a_test_gap_ticket |
| AC17 | Committing the plan refuses an `assumptions.md` whose planning row changed, naming the row (#587) | runtime/tests/test_guard_block.py::test_commit_plan_refuses_an_assumptions_file_whose_planning_row_changed |
| AC18 | An example table inside an HTML comment is never the table `tally --sequence` counts (#588) | runtime/tests/test_guard_tally.py::test_an_example_table_inside_an_html_comment_is_never_the_table_counted |
| AC19 | The archive is rebuilt from the changed source | stand-in: make rubric-check |
| AC20 | `docs/WORKFLOW_COMMANDS.md` no longer says the test-writer proves planned tests can pass, matching the #585 answer | stand-in: ! grep -n "can pass" docs/WORKFLOW_COMMANDS.md |

| Name | Where the user meets it |
|------|-------------------------|
| `warning: <doc>: audit commit <sha> is not on this branch; comparing its tree with HEAD` | `rubric docs-drift`, `rubric current-state` |
| `Base: <branch>` | `spec:triage` proposal |
| Assign or label question | `discovery:approve` Step 2, `spec:complete` Step 7 |
| `<ticket>-assumptions.md` under `<git-dir>/rubric/blocked/` | `rubric block` output |
| Refusal naming a changed planning row | `rubric block`, `rubric run-batches` end commit |
| `--plugin-dir` proposal | config wizard |

| Flow | Steps | AC |
|------|-------|----|
| Goal run finishes | last ticket commits, `<finish>` compiles the state, `current-state --check` says fresh | AC1 |
| Drift after a squash merge | release branch audits docs, squash merge to main, `docs-drift` on main | AC4, AC5 |
| Reopen a blocked ticket | `rubric block`, owner unpacks the saved files, `git apply -3`, reruns `spec:create`, goal run picks it up | AC13, AC14, AC15 |
| Triage onto a feature branch | triage proposal shows Base, owner edits it, branch cut from it, `spec:create` rebases onto it | AC7, AC8 |

## 5. Design

| Area | Decision |
|------|----------|
| #569 | Template change, not runtime: the `<finish>` step of `plugin/references/specs/templates/goal-prompt.md` compiles and commits the state; `test_check_says_stale_once_the_drift_list_changes` keeps pinning `check` |
| #572 | Not-an-ancestor check by `git merge-base --is-ancestor`, as `currentstate.py::check` does for its build commit. Code reasons come from `git diff <verified> HEAD` over the cited paths, so code the audit read never counts and a cited change it never read still does. The first commit touching the doc whose copy carries the same `verified:` is the landing commit and is no hand edit; later untrailered edits still are. The warning goes to stderr, never into the drift rows, so `current-state.json` and `--json` keep their shape |
| #574 | The base reaches `spec:create`'s rebase only, which keeps its condition (it runs when the `After:` predecessor has merged, per workflow-fixes:A7); `spec:complete` keeps the default branch as PR target. No new argument: `scripts/test-command-rules.sh` pins triage's `argument-hint` |
| #577 | Asked once per run, mapped in `github-issues.md` (and inherited by `github-projects.md`); other adapters skip it, as GitHub skips points today. Private visibility is impossible for a GitHub issue |
| #579 | Saved as `<ticket>-assumptions.md` under `<git-dir>/rubric/blocked/`, listed in the `saved:` line |
| #585 | Keep the pass proof removed. Future never-pass patterns become warnings beside `runtime/rubric/plan.py::grep_warnings`, which never change the exit code |
| #586 | `test-gap` joins `test` in `_red_files`' refusal |
| #587 | Refuse with `GuardError`, the existing pattern in `plan.py::commit` |
| #588 | Line-preserving blanking of `<!-- ... -->` spans beside `plan.py::fenced`; `intake.py::_strip_markup` shifts line numbers and is not reused |
| Archive | Every runtime ticket rebuilds `plugin/runtime/rubric.pyz` with `make rubric` in its own commit |

## 6. Reuse

- `runtime/rubric/plan.py::fenced`: the one fence rule, for #570 (as `plan.py::_commands` uses it) and #588
- `runtime/rubric/plan.py::cells`, `question_rows`: #571
- `runtime/rubric/plan.py::read_changed`, `keep_added_rows`: #579, #587
- `runtime/rubric/currentstate.py::check`'s `git merge-base --is-ancestor` warning: #572
- `runtime/tests/test_guard_docs.py`'s `squashed()` fixture, extended with a main commit before the merge: #572
- `scripts/tests/test_triage_flag_verdict_text.py` and `scripts/test-command-rules.sh` (`assert_contains`, section capture): the text tests
- `plugin/references/adapters/github-issues.md` "Ensure group" row's create-the-label-first note: #577
- `docs/specs/completed/intake-rubric/goal-prompt.md` ir-3 rerun: #578

## 7. Debt in scope

- `runtime/rubric/plan.py::sections`' comment admitting the fence misread: removed by #570
- `runtime/rubric/docs.py`'s stray comment before `drift` with no code under it: removed by #572
- `docs/WORKFLOW_COMMANDS.md` says the test-writer "proves each planned test can pass", stale since v0.6.0: fixed by #585
- `CLAUDE.md` Release Checklist note "until #572 is fixed": removed by #572
- `plugin/commands/spec/complete.md` Step 7 files tickets with no assignee or label: fixed by #577

## 8. Risks

| Risk | Likelihood | Impact | Covered by |
|------|-----------|--------|-----------|
| #572's tree diff misses a hand edit made in the landing commit itself | Low | One untrailered edit squashed with the audit goes unreported | AC4; the release checklist requires `docs-drift` clean on the release branch before the merge |
| #570 also starts honouring tilde and indented fences in plan sections | Low | A plan that relied on the misread changes | AC2, the existing plan-check tests |
| #587's refusal stops a headless run whose ticket rightly rewrote a planning row | Low | The run ends with an error instead of a commit | AC17; the rule already sends such changes to `## Changed during the run` |
| #579 and #587 both change how `assumptions.md` survives block and commit | Medium | Conflicting edits in `block.py` and `plan.py` | Execution order puts them back to back, one test file |
| #572 and #573 both edit `docs.py` | Medium | Merge friction inside the run | Execution order puts them back to back |
| Each runtime ticket rebuilds `rubric.pyz` | High | `make rubric-check` fails on a missed rebuild | AC19 |

## 9. Linked tickets

Group: workflow-fixes (#599). Tickets: #569, #570, #571, #572, #573, #574, #576, #577, #578, #579, #585, #586, #587, #588.

## Completion report

All 14 planned tickets and both review fix tickets are Done, from one goal run on 2026-12-19. None was Blocked, and no assumption changed during the run.

| Ticket | Result |
|--------|--------|
| #585 | `docs/WORKFLOW_COMMANDS.md` no longer says the test-writer proves a planned test can pass |
| #569 | The goal prompt's `<finish>` compiles a stale current state in a commit of its own |
| #576 | The config wizard proposes `goal.extraArgs: ["--plugin-dir", "plugin"]` for a repo that ships its plugin |
| #577 | `discovery:approve` and `spec:complete` ask once per run whether to assign or label new tickets; the GitHub `create` row takes `--assignee` and `--label` |
| #574 | `spec:triage` cuts a spec branch from the approved base and records it as `branch.spec/<name>.specBase`; `spec:create` rebases onto it |
| #586 | `plan-check` refuses `RED files: none` on a `test-gap` ticket |
| #573 | `docs-drift` gives one reason for a symbol cited twice |
| #572 | `docs-drift` compares a squash-merged audit's tree with HEAD and warns on stderr that the audit commit is not on the branch |
| #588 | `tally --sequence` skips tables inside HTML comments |
| #570 | Plan sections use the shared fence rule, so a four-backtick fence holding a three-backtick one no longer hides the line after it |
| #571 | `block --question` numbers a new question past the largest number in the table |
| #579 | `rubric block` saves the `assumptions.md` it restores beside the patch |
| #587 | The plan commit refuses an `assumptions.md` whose planning row changed |
| #578 | `docs/GOAL_RUNS.md` and `spec:create` say how a blocked ticket returns to Pending |
| workflow-fixes-rv-1 | Review round 1: the gating `complexity` record failed on `plan.py::commit` (CCN 17); the refusals moved to a helper, CCN 8 |
| workflow-fixes-rv-2 | Owner review: a SessionStart hook in `.claude/settings.json` puts `${RUBRIC_TOOLS:-$HOME/.cache/rubric-tools}/bin` on PATH, so goal runs measure `doc-links` and `mermaid` |

**Deviations:** #579's RED test was corrected to assert on the saved file instead of failing with `FileNotFoundError`. No other.

**Review:** passed at round 2. The owner left #572's control test (it passes before the ticket by design) and the 229 tests that predate the spec in shared RED files out of `red`. Flag-only items C1, C5, C6, C8, C9, D1 and D3 scored 1; `shuffled` is not measured because `rubric.testShuffled` is unset.

**Debt paid:** the five items under Debt in scope.

**Debt found and follow-ups:** the six Proposed tracker changes in the plan:
- `intake.py::tell_problems` has its own fence bug
- `currentstate._tables` splits table cells on a bare pipe
- `rubric metrics` measures against `origin/HEAD` for a non-default base
- `spec:review`'s docs commit has no `Intake:` trailer
- close #585 as answered
- `test_tech_debt_check_reruns_cheap_tools_at_measured_head` failed once under load

The review also noted C5's refusal says "HEAD has" for a row HEAD lacks, and D3's missing doc line for a clone without the `specBase` config.
