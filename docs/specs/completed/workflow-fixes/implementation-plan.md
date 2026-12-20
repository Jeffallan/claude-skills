# Workflow fixes implementation plan

**Spec:** workflow-fixes
**Status:** Draft, waiting for owner approval

## Summary

| Metric | Value |
|--------|-------|
| **Tickets** | 14 |
| **Branch** | `spec/workflow-fixes` |
| **Verification** | `make rubric-check`, `make validate`, `python3 plugin/runtime/rubric.pyz cached -- make rubric-test`, `python3 plugin/runtime/rubric.pyz cached -- make scripts-test`, the `scripts/test-*.sh` loop from `.claude/workflow-config.json` `verify` |

Commands used below:

- **runtime test:** `cd runtime && PATH="$HOME/.cache/rubric-tools/bin:$PATH" uv run --no-project --with pytest python -m pytest tests/<file>.py -q -p no:cacheprovider -k "<names>"`. Tests that call `conftest.py::rubric_cli` run the built `plugin/runtime/rubric.pyz`, so run `make rubric` before GREEN.
- **scripts test:** `cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/<file>.py -q -p no:cacheprovider`

Conventions settled at planning, binding on every ticket:

- **Archive:** every ticket that changes `runtime/rubric/` runs `make rubric` and commits the rebuilt `plugin/runtime/rubric.pyz` in the ticket's own commit (one commit per ticket), then `make rubric-check`. Rebuild just before the commit: a `rubric block` during the ticket runs whatever archive is in the tree.
- **Text tests:** each new file under `scripts/tests/` finds its section by heading and asserts short, stable phrases. The phrases each RED line names are the ones the GREEN edit must contain.
- **Docs:** each ticket updates the docs its `Docs:` line names in its own commit; the intake docs that cite a changed `path::symbol` keep their wording true without moving their `verified:` line.

---

## Completion Status

| Ticket | Status | Completed Date | Notes |
|--------|--------|----------------|-------|
| #585 | Done | 2026-12-19 | RED (stand-in) `grep -n "can pass" docs/WORKFLOW_COMMANDS.md`: line 158 found, exit 0; GREEN `! grep -n "can pass" docs/WORKFLOW_COMMANDS.md` exit 0, no match; none |
| #569 | Done | 2026-12-19 | RED `cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/test_goal_prompt_finish_text.py -q -p no:cacheprovider` exit 1 (1 of 1 failed; controls: none); GREEN same command exit 0; none |
| #576 | Done | 2026-12-19 | RED `cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/test_wizard_plugin_dir_text.py -q -p no:cacheprovider` exit 1 (1 of 1 failed; controls: none); GREEN same command exit 0; none |
| #577 | Done | 2026-12-19 | RED `cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/test_new_ticket_owner_text.py -q -p no:cacheprovider` exit 1 (3 of 3 failed; controls: none); GREEN same command exit 0; none |
| #574 | Done | 2026-12-19 | RED `cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/test_triage_base_branch_text.py -q -p no:cacheprovider` exit 1 (2 of 2 failed; controls: none); GREEN same command exit 0; none |
| #586 | Done | 2026-12-19 | RED `cd runtime && uv run --no-project --with pytest python -m pytest tests/test_guard_plan_check.py -q -p no:cacheprovider -k test_plan_check_refuses_none_for_red_files_on_a_test_gap_ticket` exit 1 (1 of 1 failed; controls: none); GREEN same command exit 0; none |
| #573 | Done | 2026-12-19 | RED `cd runtime && uv run --no-project --with pytest python -m pytest tests/test_guard_docs.py -q -p no:cacheprovider -k test_a_symbol_cited_twice_is_one_drift_reason` exit 1 (1 of 1 failed; controls: none); GREEN same command exit 0; none |
| #572 | Done | 2026-12-19 | RED `cd runtime && uv run --no-project --with pytest python -m pytest tests/test_guard_docs.py -q -p no:cacheprovider -k squash_merged_audit` exit 1 (2 of 3 failed; controls: test_a_squash_merged_audit_still_counts_a_cited_change_the_audit_never_read); GREEN same command exit 0; docs-drift on this repo: no drift, 14 squash warnings |
| #588 | Done | 2026-12-19 | RED `cd runtime && uv run --no-project --with pytest python -m pytest tests/test_guard_tally.py -q -p no:cacheprovider -k test_an_example_table_inside_an_html_comment_is_never_the_table_counted` exit 1 (1 of 1 failed; controls: none); GREEN same command exit 0; none |
| #570 | Done | 2026-12-19 | RED `cd runtime && uv run --no-project --with pytest python -m pytest tests/test_guard_plan_check.py -q -p no:cacheprovider -k four_backtick` exit 1 (1 of 1 failed; controls: none); GREEN same command exit 0; none |
| #571 | Done | 2026-12-19 | RED `cd runtime && uv run --no-project --with pytest python -m pytest tests/test_rubric_block.py -q -p no:cacheprovider -k largest_number` exit 1 (1 of 1 failed; controls: none); GREEN same command exit 0; none |
| #579 | Done | 2026-12-19 | RED `cd runtime && uv run --no-project --with pytest python -m pytest tests/test_guard_block.py -q -p no:cacheprovider -k saves_the_assumptions_file` exit 1 (1 of 1 failed; controls: none); GREEN same command exit 0; RED test fixed to assert, not FileNotFoundError |
| #587 | Done | 2026-12-19 | RED `cd runtime && uv run --no-project --with pytest python -m pytest tests/test_guard_block.py -q -p no:cacheprovider -k planning_row_changed` exit 1 (1 of 1 failed; controls: none); GREEN same command exit 0; none |
| #578 | Done | 2026-12-19 | RED `cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/test_reopen_blocked_text.py -q -p no:cacheprovider` exit 1 (2 of 2 failed; controls: none); GREEN same command exit 0; none |
| workflow-fixes-rv-1 | Done | 2026-12-19 | refactor: `make rubric-test` green before and after; plan.py::commit CCN 17 to 8; none |
| workflow-fixes-rv-2 | Done | 2026-12-19 | RED (stand-in) `jq -e '.hooks.SessionStart[].hooks[].command \| select(contains("rubric-tools"))' .claude/settings.json`: exit 5, no hooks; GREEN exit 0, prints the hook; none |

`ticket:complete` updates a row and commits it with the ticket, so the table holds no SHAs; `git log --grep "Ticket: <ID>"` finds the commit. Notes are one line, in the form `ticket:complete` gives for the ticket's `Type:`. `rubric block` writes Blocked rows and commits each one on its own.

---

## Execution Order

Text-only tickets first, then runtime code the run never calls, then the tools the run itself uses (`rubric check` reads plan sections; `rubric block` and the plan commit save a failed ticket's work), so a regression can hurt the fewest later tickets.

| # | Ticket | Summary | Risk | Dependencies |
|---|--------|---------|------|--------------|
| 1 | #585 | Drop the stale "can pass" wording from `docs/WORKFLOW_COMMANDS.md` | Low | None |
| 2 | #569 | The goal-prompt `<finish>` compiles the current state in its own commit when it is stale | Low | None |
| 3 | #576 | The config wizard proposes `--plugin-dir` for a repo that ships its plugin | Low | None |
| 4 | #577 | New tickets: ask once per run to assign or label; GitHub Create maps it (after #576: same `operations.md`) | Medium | None |
| 5 | #574 | `spec:triage` cuts from an approved `Base:`; `spec:create` rebases onto it | Medium | None |
| 6 | #586 | `plan-check` refuses `RED files: none` on `test-gap` | Low | None |
| 7 | #573 | One drift reason per cited symbol | Low | None |
| 8 | #572 | `docs-drift` after a squash merge compares the audited tree with HEAD | Medium | #573 |
| 9 | #588 | `tally --sequence` skips tables inside HTML comments | Low | None |
| 10 | #570 | Plan sections use the full fence rule (after #588: both build on `plan.fenced`) | Medium | None |
| 11 | #571 | `block --question` numbers from the largest number | Low | None |
| 12 | #579 | `rubric block` saves the `assumptions.md` it restores | High | None |
| 13 | #587 | The plan commit refuses a changed planning row | Medium | #579 |
| 14 | #578 | The guide and `spec:create` say how to reopen a blocked ticket | Low | #579, #574 |
| 15 | workflow-fixes-rv-1 | Bring `plan.py::commit` back under CCN 15 (review fix round 1) | Low | #587 |
| 16 | workflow-fixes-rv-2 | Put the rubric tools on every session's PATH (review fix round 2) | Low | None |

---

## Tickets

### #585: spec:create: decide whether to prove planned tests can pass

**Skill:** none
**Docs:** docs/WORKFLOW_COMMANDS.md (Agents table, `test-writer` row)
**Depends on:** none
**Type:** stand-in
**Files:** docs/WORKFLOW_COMMANDS.md
**Allow:** none
**Allow break:** none

Owner answer (2026-12-18): keep the pass proof removed; add a `rubric plan-check` warning beside `plan.py::grep_warnings` for each never-pass pattern as one is seen. No pattern is pending, so the only change is the stale Agents-table row: "for a plan, proves each planned test can pass" becomes "for a plan, shows each planned test failing in a worktree it discards". Keep the row's last cell exactly `| \`intake\`, \`spec:create\` |` (`scripts/test-command-rules.sh` pins it).

**RED:** `grep -n "can pass" docs/WORKFLOW_COMMANDS.md` finds line 158 today; after the change `! grep -n "can pass" docs/WORKFLOW_COMMANDS.md` exits 0
**RED files:** none

**Acceptance criteria:**
- [ ] AC20

### #569: `rubric current-state --check` reports stale right after a ticket commits

**Skill:** none
**Docs:** docs/GOAL_RUNS.md ("After the last ticket"); check plugin/references/specs/launch.md and docs/domain/features.md where they describe `<finish>`
**Depends on:** none
**Type:** test
**Files:** plugin/references/specs/templates/goal-prompt.md, docs/GOAL_RUNS.md, scripts/tests/test_goal_prompt_finish_text.py
**Allow:** none
**Allow break:** none

Owner decision (2026-12-18): a template change, not runtime; `currentstate.py::check` and `test_check_says_stale_once_the_drift_list_changes` stay.

1. In the template's `<finish>`, add a step after the Blocked-row step and before the checks: "When `rubric current-state --check` prints `stale` (its first word), run `rubric current-state` and commit only `<docs root>/current-state.json` as `docs(system): compile current state`. `missing` and `fresh` skip this step. A failure is reported, never fixed here." Renumber the later steps. It runs before `spec:review`, whose Step 0 skip needs no commit after `review/result.md`.
2. `<hard_rules>`: "plus the Blocked-row and `review/` commits" becomes "plus the Blocked-row, current-state and `review/` commits".
3. `docs/GOAL_RUNS.md` "After the last ticket": say the run compiles `docs/current-state.json` in its own commit when it is stale.
4. Keep the strings other text tests pin in `<finish>` and the template: `spec:review <spec-name>`, `PushNotification`, `review/result.md`, "the checks `rubric check` does not run", "the verify commands that are not the test suite"; never use `docs-check`, `ticket-guard`, `human-voice`, `triage`, `rollup`, `verifiers`, "the panel", "blocking findings", or `guard` outside "the ticket guard".

**RED:** `scripts/tests/test_goal_prompt_finish_text.py::test_finish_compiles_the_current_state_in_its_own_commit` slices `<finish>` from the tag line `\n<finish>\n` and asserts `rubric current-state` and `docs(system): compile current state` in it; scripts test. Fails today: `<finish>` has neither.
**RED files:** scripts/tests/test_goal_prompt_finish_text.py

**Acceptance criteria:**
- [ ] AC1

### #576: The config wizard never proposes `goal.extraArgs` for a repository that ships the plugin it runs

**Skill:** none
**Docs:** docs/TRACKER_SETUP.md ("The setup wizard" item 2, the `goal.extraArgs` row)
**Depends on:** none
**Type:** test
**Files:** plugin/references/adapters/operations.md, docs/TRACKER_SETUP.md, scripts/tests/test_wizard_plugin_dir_text.py
**Allow:** none
**Allow break:** none

1. `operations.md` "Config wizard" step 2 (signals): add a bullet. "A plugin manifest committed in the repo (`git ls-files '.claude-plugin/plugin.json' '*/.claude-plugin/plugin.json'`; a root `marketplace.json` alone is not one): a headless goal run without `--plugin-dir` loads the installed release, not this branch's plugin. Recommend `goal.extraArgs: [\"--plugin-dir\", \"<the folder holding .claude-plugin/>\"]`."
2. Step 3 (ask): name `goal.extraArgs` beside `setup` and `rubric.testPatterns` as asked when step 2 found a reason, and say `rubric launch` then prints a `warning:` line for it, which is expected.
3. `docs/TRACKER_SETUP.md`: the same signal in "The setup wizard" item 2.
4. Keep the strings `scripts/test-command-rules.sh` pins in the wizard section. `runtime/rubric/batches.py::claude_args` needs no change.

**RED:** `scripts/tests/test_wizard_plugin_dir_text.py::test_wizard_proposes_plugin_dir_for_a_shipped_manifest` asserts `.claude-plugin/plugin.json`, `--plugin-dir` and `goal.extraArgs` in the `## Config wizard` section; scripts test. Fails today on `.claude-plugin/plugin.json`.
**RED files:** scripts/tests/test_wizard_plugin_dir_text.py

**Acceptance criteria:**
- [ ] AC9

### #577: New tickets are filed public and unassigned

**Skill:** none
**Docs:** docs/workflow/discovery-approve.md, docs/workflow/spec-complete.md ("7. Closing"), docs/WORKFLOW_COMMANDS.md (discovery:approve bullet), docs/TRACKER_SETUP.md ("GitHub Issues")
**Depends on:** none
**Type:** test
**Files:** plugin/commands/discovery/approve.md, plugin/commands/spec/complete.md, plugin/references/adapters/operations.md, plugin/references/adapters/github-issues.md, docs/workflow/discovery-approve.md, docs/workflow/spec-complete.md, docs/WORKFLOW_COMMANDS.md, docs/TRACKER_SETUP.md, scripts/tests/test_new_ticket_owner_text.py
**Allow:** none
**Allow break:** none

Owner decision (2026-12-18): ask once per run; mapped in the GitHub adapters, skipped elsewhere. Planning default: the label offered is `planned`, and the owner may name another.

1. `discovery/approve.md` Step 2, after the edits are applied: "Then ask once per run, with `AskUserQuestion`: assign the new tickets to you, add a label marking them as planned work (`planned` unless you name another), both, or neither. The answer holds for every ticket this run creates." Skip it when every ticket was dropped. Step 3 passes the choice to `create`.
2. `spec/complete.md` Step 7, the paragraph that files Proposed tracker changes through `create`: before the first, ask the same once (assign, label, both or neither) and pass it to every `create`. Keep "filed them in Step 2".
3. `operations.md` `create` row: inputs gain "optional assignee (the owner) and label"; "Rules for every adapter" gains "An adapter with no mapping for the assignee or label skips it and says so, as GitHub skips points."
4. `github-issues.md` Create row: `gh issue create --repo <repo> --title "<title>" --body-file <file> [--assignee @me] [--label <label>]`, with the note "Create the label first when it is missing (`gh label create <label> --repo <repo>`), as Ensure group does for `spec`." `github-projects.md` inherits it.
5. The four docs on the `Docs:` line say the same in one sentence each.

**RED:** `scripts/tests/test_new_ticket_owner_text.py`: `::test_approve_offers_assignee_or_label` (approve.md Steps 2 and 3 hold `once per run`, `assign`, `label`), `::test_complete_offers_assignee_or_label` (complete.md Step 7 holds `assign`, `label`), `::test_github_create_row_names_assignee_and_label` (the `| Create |` row holds `--assignee`, `--label`, `missing`); scripts test. All three fail today.
**RED files:** scripts/tests/test_new_ticket_owner_text.py

**Acceptance criteria:**
- [ ] AC10
- [ ] AC11
- [ ] AC12

### #574: `spec:triage` always cuts the spec branch from the default branch

**Skill:** none
**Docs:** docs/workflow/spec-triage.md (Outputs, step 5), docs/WORKFLOW_COMMANDS.md (spec:triage paragraph)
**Depends on:** none
**Type:** test
**Files:** plugin/commands/spec/triage.md, plugin/commands/spec/triage.yaml, plugin/commands/spec/create.md, docs/workflow/spec-triage.md, docs/WORKFLOW_COMMANDS.md, scripts/tests/test_triage_base_branch_text.py
**Allow:** none
**Allow break:** none

Owner decision (2026-12-18): the base reaches `spec:create`'s rebase; `spec:complete` keeps the default branch as PR target. Planning default: triage records the base on the local branch as `git config branch.spec/<spec-name>.specBase <base>` (the branch is local until `spec:complete` pushes it; a tracking upstream would be overwritten by that push).

1. `triage.md` intro: the branch is cut "from its approved base branch (the default branch unless the owner names another)".
2. Step 4: each spec shows `Base: <branch>`; the edit list gains "base"; the exact writes name the base beside the branch.
3. Step 5 item 6: "Cut the branch from the spec's approved `Base:`, never from the current branch, record it, and push nothing", with `git fetch origin <base> 2>/dev/null; git branch spec/<spec-name> origin/<base> || git branch spec/<spec-name> <base>; git config branch.spec/<spec-name>.specBase <base>`. Keep the Step 5 preamble strings `scripts/test-command-rules.sh` pins (`.claude/settings.json`, "first triage", "its own `AskUserQuestion`", "before making it").
4. `triage.yaml` `spec-branches` description: "cut from the approved base branch". Leave `argument-hint` unchanged.
5. `create.md` Setup item 4: when the predecessor has merged, rebase onto the branch the spec was cut from: `base=$(git config --get branch.spec/<spec-name>.specBase || echo <default-branch>)`, then `git fetch origin && git rebase origin/$base` (or `$base` with no remote branch). The condition stays (workflow-fixes:A7); keep the Setup list on its own lines.
6. The docs on the `Docs:` line follow.

**RED:** `scripts/tests/test_triage_base_branch_text.py`: `::test_write_step_cuts_from_the_approved_base` (Step 4 holds `Base:`; Step 5 holds the word "base" and not `origin/<default-branch>`), `::test_spec_create_rebases_onto_the_spec_base` (create.md Setup holds the word "base" and not `git rebase origin/<default-branch>`); scripts test. Both fail today. "rebase" does not count as the word "base".
**RED files:** scripts/tests/test_triage_base_branch_text.py

**Acceptance criteria:**
- [ ] AC7
- [ ] AC8

### #586: `rubric plan-check` holds a `test-gap` ticket to no rule

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** docs/architecture/api-reference.md (OP-032, the `RED files: none` rule); check docs/domain/features.md ("Plan check")
**Depends on:** none
**Type:** test
**Files:** runtime/rubric/plan.py, runtime/tests/test_guard_plan_check.py, plugin/runtime/rubric.pyz, docs/architecture/api-reference.md
**Allow:** none
**Allow break:** none

Owner decision (2026-12-18): `test-gap` is refused `RED files: none` as `test` is. In `plan.py::_red_files`, the `none` branch returns `[f"{ticket}: a {_type(section)} ticket needs RED files"]` when `_type(section) in ("test", "test-gap")`; update the docstring. The `test` message is unchanged.

**RED:** `runtime/tests/test_guard_plan_check.py::test_plan_check_refuses_none_for_red_files_on_a_test_gap_ticket`: `red_files_plan` with T1 `test`/`none`, T2 `test-gap`/`none`, T3 `test-gap`/`tests/test_app.py`; `main(["plan-check", "demo"]) == 1` and stderr lines exactly `["T1: a test ticket needs RED files", "T2: a test-gap ticket needs RED files"]`; runtime test. Fails today: T2's line is missing.
**RED files:** runtime/tests/test_guard_plan_check.py

**Acceptance criteria:**
- [ ] AC16
- [ ] AC19

### #573: `rubric docs-drift` repeats a reason when a doc cites the same symbol twice

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** none (docs/domain/features.md and docs/domain/glossary.md cite `runtime/rubric/docs.py::drift`; check their wording still holds)
**Depends on:** none
**Type:** test
**Files:** runtime/rubric/docs.py, runtime/tests/test_guard_docs.py, plugin/runtime/rubric.pyz
**Allow:** none
**Allow break:** none

In `docs.py::_code_reasons`, loop over `dict.fromkeys(citations(text))` instead of `citations(text)`: dedupes in order at the source for both `drift` and `affected`. Keep `drift`'s `not in reasons` filter, which dedupes across commits.

**RED:** `runtime/tests/test_guard_docs.py::test_a_symbol_cited_twice_is_one_drift_reason`: `drift_repo`, rewrite `docs/architecture/api.md` as `FULL` plus a second `` `src/app.py::add` `` citation (with `Intake:`), change `add`, and assert `drift` gives `[["cites src/app.py::add"]]` for that doc; runtime test. Fails today with the reason twice.
**RED files:** runtime/tests/test_guard_docs.py

**Acceptance criteria:**
- [ ] AC6
- [ ] AC19

### #572: `rubric docs-drift` counts unrelated commits when the audit commit was squash-merged

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** docs/domain/features.md and docs/domain/glossary.md (`runtime/rubric/docs.py::drift`: add the squash case); CLAUDE.md (Release Checklist §1: drop the sentence ending "until #572 is fixed")
**Depends on:** #573
**Type:** test
**Files:** runtime/rubric/docs.py, runtime/tests/test_guard_docs.py, plugin/runtime/rubric.pyz, docs/domain/features.md, docs/domain/glossary.md, CLAUDE.md
**Allow:** none
**Allow break:** none

Owner decision (2026-12-18, revised in planning because a merge-base walk lists the same commits as `verified..HEAD`): compare the audited tree with HEAD. In `docs.py::drift`, when `verified` is a commit (`_is_commit`) but not an ancestor of HEAD:

1. Add `_on_branch(cwd, rev) -> bool` beside `_is_commit`: `git merge-base --is-ancestor <rev> HEAD` through `subprocess.run`, returncode 0, as `currentstate.py::check` does.
2. Print `warning: <doc>: audit commit <verified> is not on this branch; comparing its tree with HEAD` to stderr once per doc. It never enters the drift rows, so `docs-drift --json` and `current-state.json` keep their shape.
3. Code reasons: from `git diff <verified> HEAD` over the doc's cited paths, run through the same `_code_reasons` logic, instead of per-commit diffs. Code the audit read never counts; a cited change it never read still does.
4. Hand edits: walk `verified..HEAD` as today for commits touching the doc. The first one whose copy of the doc has a `verified:` equal to the doc's own is the landing commit and is no hand edit (like `added`); later untrailered commits touching the doc still are.
5. The ancestor case is unchanged. Remove the stray comment above `drift` that has no code under it; add one docstring line on the squash case.
6. Existing squash tests must stay green: `test_the_squash_commit_that_adds_a_doc_is_not_an_edit_outside_the_workflow`, `test_a_hand_edit_after_the_squash_commit_is_still_reported`, `test_docs_drift_names_the_fix_when_the_audit_commit_is_missing_from_the_clone`, `test_docs_check_refuses_with_one_line_when_the_audit_commit_is_missing_from_the_clone`, and `runtime/tests/test_guard_subfolder.py::test_docs_drift_from_a_subfolder_lists_the_drift_the_root_lists`.
7. After GREEN, `rubric docs-drift` on this repo should no longer list the 13 intake docs verified at 87782b6; report what it prints in the ticket's Notes.

**RED:** in `runtime/tests/test_guard_docs.py`, fixture `squashed_release(git_repo, main_change)`, the real release case: `src/app.py` rewritten in a spaced layout (`total = ...` on line 2, `return ...` on line 4) so both branches can change `add` without a conflict; `docs/guide.md` committed on main with `Intake:`; the audit branch changes cited `add` line 2 (`Ticket: T1`) and re-audits the doc (`verified:` = that commit, `Intake:`); main commits `main_change`; the branch is squash-merged with no trailer, so the squash commit modifies the existing doc. `::test_a_squash_merged_audit_does_not_count_main_commits_from_before_the_audit` asserts no `guide.md` row (fails today on "edited outside the workflow since its audit"); `::test_a_squash_merged_audit_warns_that_its_commit_is_not_on_this_branch` asserts a stderr `warning:` line naming `guide.md` and the sha (fails today: none); control `::test_a_squash_merged_audit_still_counts_a_cited_change_the_audit_never_read` (main changes cited `add` line 4 before the merge) asserts the `cites src/app.py::add` reason and passes today, which the fix must keep. The AC5 test asserts the exact stderr line `warning: guide.md: audit commit <sha> is not on this branch; comparing its tree with HEAD`. Runtime test. Proven at 48c0660: 3 failed, 1 passed (the control).
**RED files:** runtime/tests/test_guard_docs.py

**Acceptance criteria:**
- [ ] AC4
- [ ] AC5
- [ ] AC19

### #588: An example table inside an HTML comment satisfies `rubric tally --sequence`

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** plugin/references/specs/assumptions.md ("The check": the fence sentence gains HTML comments); docs/architecture/api-reference.md (OP-031); docs/domain/features.md ("Table tallies")
**Depends on:** none
**Type:** test
**Files:** runtime/rubric/plan.py, runtime/rubric/tally.py, runtime/tests/test_guard_tally.py, plugin/runtime/rubric.pyz, plugin/references/specs/assumptions.md, docs/architecture/api-reference.md, docs/domain/features.md
**Allow:** none
**Allow break:** none

1. Add `plan.py::uncommented(lines) -> list[str]` beside `fenced`: join with `\n`, replace each `re.compile(r"<!--.*?(?:-->|\Z)", re.DOTALL)` match with only the newlines it held, split back; `[]` gives `[]`. Line numbers and text outside the comment are kept; an unclosed `<!--` runs to the end. `intake.py::_strip_markup` shifts line numbers and is not reused.
2. `tally.py::_lines` with `fenced=False`: blank fenced lines as today, then pass the result through `plan.uncommented`, so a `<!--` inside a fence opens nothing. With `fenced=True` (no `--sequence`) lines are unchanged. `rows` and `unread` both read through it. Docstring: "fenced code block or HTML comment".
3. `# shortcut: a <!-- inside an inline code span opens a comment; upgrade if a real doc trips on it.`

**RED:** `runtime/tests/test_guard_tally.py::test_an_example_table_inside_an_html_comment_is_never_the_table_counted`: a two-row example table in a comment above a real header with no rows is refused with `["the table has no rows", "0 rows were counted, --count says 2"]`; a comment opened after text, holding blank lines and an example table and closed before text, hides it and the real one-row table counts as `1 rows: 0 holds, 1 conflicts, 0 unknown`; runtime test. Fails today: `exit 0: 2 rows: 2 holds`.
**RED files:** runtime/tests/test_guard_tally.py

**Acceptance criteria:**
- [ ] AC18
- [ ] AC19

### #570: `rubric plan-check` misreads a four-backtick fence that holds a three-backtick one

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** docs/architecture/api-reference.md (OP-032, "Lines inside a code fence are not read": cite `runtime/rubric/plan.py::fenced`)
**Depends on:** none
**Type:** test
**Files:** runtime/rubric/plan.py, runtime/tests/test_guard_plan_check.py, plugin/runtime/rubric.pyz, docs/architecture/api-reference.md
**Allow:** none
**Allow break:** none

In `plan.py::sections`, read the text into `lines` and loop `for line, fence in zip(lines, fenced(lines), strict=True):`, skipping fenced lines, as `plan.py::_commands` does. Remove the local flag that shadows `fenced` and the comment admitting the misread. Tilde and indented fences now hide lines too (overview §8). This changes how `rubric check` reads plan sections for the tickets after it; its own `ticket:complete` runs `rubric check` on this plan with the rebuilt archive.

**RED:** `runtime/tests/test_guard_plan_check.py::test_plan_check_reads_the_section_line_after_a_four_backtick_fence_that_holds_a_three_backtick_one`: insert `"````markdown\n### T9: An example heading\n```python\n````\n"` before T2's RED line (an odd count of inner three-backtick lines, so the toggle stays fenced); assert `plan_check("demo") == 0` with out `plan consistent\n` and empty err; runtime test. Fails today with `T2: missing the RED: line` and `T3: no section under ## Tickets`.
**RED files:** runtime/tests/test_guard_plan_check.py

**Acceptance criteria:**
- [ ] AC2
- [ ] AC19

### #571: `rubric block --question` repeats a number when the Open questions table doesn't start at 1

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** none
**Depends on:** none
**Type:** test
**Files:** runtime/rubric/plan.py, runtime/tests/test_rubric_block.py, plugin/runtime/rubric.pyz
**Allow:** none
**Allow break:** none

In `plan.py::add_question`, replace `str(len(table) - 1)` with the largest numeric `#` cell plus one: `numbers = [int(row[0]) for row in question_rows(lines) if row[0].isdigit()]`, `str(max(numbers, default=0) + 1)`. Non-numeric cells are skipped. Keep the `questions_table` refusal and the insert point; an empty table still gives 1.

**RED:** `runtime/tests/test_rubric_block.py::test_a_question_numbers_from_the_largest_number_cell`: append rows numbered 3 and 4 to the plan's Open questions table, commit, `_block("T1", "why", "--spec", "demo", "--question", "Which unit?") == 0`, and assert the new `| rubric block |` row is numbered `5`; runtime test. Fails today with `3`.
**RED files:** runtime/tests/test_rubric_block.py

**Acceptance criteria:**
- [ ] AC3
- [ ] AC19

### #579: `rubric block` drops edits to `assumptions.md` other than added rows, with no saved copy

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** docs/architecture/data-model.md ("Blocked save"), docs/architecture/api-reference.md (OP-041), docs/domain/features.md ("Blocking a ticket"), plugin/references/specs/unattended.md (the `rubric block` paragraph), plugin/references/specs/assumptions.md (the bullet on rows kept when blocked); docs/GOAL_RUNS.md is left to #578
**Depends on:** none
**Type:** test
**Files:** runtime/rubric/block.py, runtime/rubric/cli.py, runtime/tests/test_guard_block.py, plugin/runtime/rubric.pyz, docs/architecture/data-model.md, docs/architecture/api-reference.md, docs/domain/features.md, plugin/references/specs/unattended.md, plugin/references/specs/assumptions.md
**Allow:** none
**Allow break:** none

1. `block.py::save_and_restore`: for `assumptions.md` present at the start SHA, compute `restored = plan.keep_added_rows(...)`; when `restored != text`, write the working `text` to `out / f"{ticket}-assumptions.md"` before writing `restored` back. A retry that drops nothing keeps the earlier copy, as the patch does. Return `"assumptions": str(copy)` or `None` in the result dict.
2. `block.py::block`: the error text's list of kept files includes the copy when set.
3. `cli.py::cmd_block`: the `saved:` line lists the patch, the untracked tarball and the assumptions copy, those that are set, comma-joined.

**RED:** `runtime/tests/test_guard_block.py::test_block_saves_the_assumptions_file_it_restores_beside_the_patch`: `recorded(git_repo)`, a ticket edit to `src/app.py`, `A_FILE` rewritten with a flipped verdict and its Changed section gone; `main(["block", "T2", "tamper scan"]) == 0`; assert `<git-dir>/rubric/blocked/T2-assumptions.md` holds the working text, the `saved:` line names it, and `A_FILE` is restored to `A_TABLE + A_ROW`; runtime test. Fails today: no copy, `saved:` names only the patch.
**RED files:** runtime/tests/test_guard_block.py

**Acceptance criteria:**
- [ ] AC15
- [ ] AC19

### #587: Committing the plan keeps a planning row whose verdict was flipped

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** docs/architecture/api-reference.md (OP-025, OP-041: the refusal), plugin/references/specs/launch.md ("Blocked rows left uncommitted"), plugin/references/specs/assumptions.md (the "Never change the planning table" bullet says the plan commit refuses it)
**Depends on:** #579
**Type:** test
**Files:** runtime/rubric/plan.py, runtime/tests/test_guard_block.py, plugin/runtime/rubric.pyz, docs/architecture/api-reference.md, plugin/references/specs/launch.md, plugin/references/specs/assumptions.md
**Allow:** none
**Allow break:** none

Owner decision (2026-12-18): refuse with `GuardError`.

1. Add `plan.py::planning_rows(text) -> dict[str, list[str]]` beside `changed_rows`: the first table outside code fences whose header cells include `ID` and `Verdict` (the Changed table has no `Verdict` column), mapping each row's first cell to `cells(line)`.
2. In `plan.py::commit`, inside the `assumptions.md`-is-dirty block after the lost-row check: compare `planning_rows` of the HEAD copy (the `git show HEAD:` call the lost-row check already makes; `{}` when HEAD has no file) with the working copy; a row whose id is in either map with different cells is changed (edited, deleted or added). Raise `GuardError(f"{rel} changes planning row {', '.join(changed)} that HEAD has; nothing was committed")`, ids in HEAD order then added ones.
3. Through `rubric block` it cannot fire, since `save_and_restore` restores the planning table before the commit; it fires in `batches.py::run_batches`' end commit and for direct callers. The existing block tests that flip a verdict must stay green.

**RED:** `runtime/tests/test_guard_block.py::test_commit_plan_refuses_an_assumptions_file_whose_planning_row_changed`: `before = recorded(git_repo)`, write `(A_TABLE + A_ROW)` with `| holds |` flipped to `| conflicts |`; `pytest.raises(GuardError, match="demo:A1")` on `plan.commit(git_repo.root, "demo")`; then HEAD is `before`, status shows `M` for `A_FILE`, and the file is unchanged; runtime test. Fails today: DID NOT RAISE.
**RED files:** runtime/tests/test_guard_block.py

**Acceptance criteria:**
- [ ] AC17
- [ ] AC19

### #578: Nothing documents how to reopen a blocked ticket

**Skill:** none
**Docs:** docs/GOAL_RUNS.md ("When something goes wrong"); docs/workflow/spec-create.md (the rerun sentence); check plugin/references/specs/unattended.md (`git apply` becomes `git apply -3`)
**Depends on:** #579, #574
**Type:** test
**Files:** docs/GOAL_RUNS.md, plugin/commands/spec/create.md, docs/workflow/spec-create.md, plugin/references/specs/unattended.md, scripts/tests/test_reopen_blocked_text.py
**Allow:** none
**Allow break:** none

The documented route follows the intake-rubric spec's ir-3 rerun (its goal prompt's hard rule and plan Execution Order row 18).

1. `docs/GOAL_RUNS.md`, replace "To pick a blocked ticket back up later, apply the patch with `git apply` and unpack the tarball." with: rerun `spec:create <spec-name>` attended, which sets the ticket's row back to Pending, keeps every Done row, adds a rerun Execution Order row, rewrites its section when its steps or planned failing test were wrong, and names the saved work in the goal prompt's hard rules; the run starts from that work: unpack what it needs from `<ticket>-untracked.tar.gz`, run RED, then `git apply -3 <git-dir>/rubric/blocked/<ticket>.patch`, resolving conflicts toward later tickets' text; `<ticket>-assumptions.md` beside the patch holds the `assumptions.md` the ticket had (#579). Do not apply the patch before launching: `ticket:execute` needs a clean tree.
2. `plugin/commands/spec/create.md` intro, after "Rerunning picks up at the plan...": one sentence on one source line containing `Blocked`, `Pending` and "rerun", for example "A rerun is also how a Blocked ticket reopens: the regenerated plan sets its row back to Pending, keeps every Done row, adds a rerun Execution Order row and names its saved work under `<git-dir>/rubric/blocked/` (`git apply -3`) in the goal prompt's hard rules." Never write "throwaway", `Proved:` or `guard.testPatterns` in create.md.
3. `docs/workflow/spec-create.md` gets the same sentence; `unattended.md` says `git apply -3`.

**RED:** `scripts/tests/test_reopen_blocked_text.py`: `::test_goal_runs_says_how_a_blocked_row_returns_to_pending` (the "When something goes wrong" section holds `Pending`, `git apply -3`, `spec:create`), `::test_spec_create_names_the_rerun_of_a_blocked_ticket` (one create.md line holds `Blocked`, `Pending` and a word starting "rerun"); scripts test. Both fail today.
**RED files:** scripts/tests/test_reopen_blocked_text.py

**Acceptance criteria:**
- [ ] AC13
- [ ] AC14

### workflow-fixes-rv-1: `plan.py::commit` is over the complexity limit

**Skill:** fullstack-dev-skills:python-pro
**Docs:** none
**Depends on:** #587
**Type:** refactor
**Files:** runtime/rubric/plan.py, plugin/runtime/rubric.pyz
**Allow:** none
**Allow break:** none

Review fix round 1. `rubric check`'s gating `complexity` record failed: `runtime/rubric/plan.py::commit (line 772, CCN 17)`, after #587 added the planning-row refusal. Move the `assumptions.md` refusals (deleted file, lost changed-assumption row, changed planning row) into one helper beside `commit`, keeping every message and the order of the checks. No behaviour change and no test file changes.

**RED:** refactor: `make rubric-test` green before and after; `lizard runtime/rubric/plan.py` shows `commit` at CCN 17 before and at most 15 after
**RED files:** none

**Acceptance criteria:**
- [ ] `rubric check`'s `complexity` record no longer lists `runtime/rubric/plan.py::commit`
- [ ] The runtime suite passes unchanged

---

### workflow-fixes-rv-2: Goal runs do not find the rubric tools

**Skill:** none
**Docs:** none
**Depends on:** none
**Type:** stand-in
**Files:** .claude/settings.json
**Allow:** none
**Allow break:** none

Review fix round 2, from the owner's review. `rubric check --docs` left `doc-links` (lychee) and `mermaid` (mmdc) not measured in the goal run: `make rubric-tools` installs them in `${RUBRIC_TOOLS:-$HOME/.cache/rubric-tools}/bin`, and `runtime/rubric/result.py::lookup` searches only PATH. Add a project SessionStart hook to `.claude/settings.json` that writes `export PATH="${RUBRIC_TOOLS:-$HOME/.cache/rubric-tools}/bin:$PATH"` to `$CLAUDE_ENV_FILE`, so every session in this repo, goal runs included, runs Bash with the tools on PATH. Keep every existing setting.

**RED:** stand-in: `jq -e '.hooks.SessionStart[].hooks[].command | select(contains("rubric-tools"))' .claude/settings.json` exits non-zero before and 0 after
**RED files:** none

**Acceptance criteria:**
- [ ] The stand-in command exits 0 and prints the hook command
- [ ] The hook command, run with `CLAUDE_ENV_FILE` set, writes a line that puts `lychee` and `mmdc` on PATH in a fresh shell
- [ ] `.claude/settings.json` keeps its `permissions.ask` list unchanged

---

## Proposed tracker changes

Changes `spec:create` may not make on its own (create, split, close, transition, membership, labels), new issues a goal run found, and debt follow-ups. Nothing here is written to the tracker until the owner approves it, usually at `spec:complete`.

| # | Change | Plain example | Files | Duplicate check |
|---|--------|---------------|-------|-----------------|
| 1 | New issue: `intake.py::tell_problems` has its own fence toggle with the #570 flaw | A four-backtick fence holding a three-backtick one hides intake lines | runtime/rubric/intake.py | `gh issue list --search "tell_problems fence"`: none |
| 2 | New issue: `currentstate.py::_tables` splits cells on a bare `\|` and reads HTML-commented tables | A components table with an escaped pipe or a commented example misparses | runtime/rubric/currentstate.py | `gh issue list --search "_tables currentstate"`: none |
| 3 | New issue: a spec cut from a non-default base is still measured against `origin/HEAD` by `rubric metrics` and `rubric check`, and `spec:create` Setup 6 still says "run `spec:current` on the default branch" | A spec cut from `release/x` reports the release's own commits as the run's | runtime/rubric/metrics.py, plugin/commands/spec/create.md | `gh issue list --search "metrics base branch"`: none |
| 4 | New issue: `spec:review`'s docs commit has no `Intake:` trailer, so `current-state --check` can go stale again after the review | The run ends fresh, the review's docs commit makes it stale | plugin/commands/spec/review.md | `gh issue list --search "review docs commit stale"`: none |
| 5 | Close #585 as answered | The answer and the WORKFLOW_COMMANDS fix land in this spec | - | - |
| 6 | New issue: `test_rubric_final_gate::test_tech_debt_check_reruns_cheap_tools_at_measured_head` failed once inside `rubric check`'s suite run | The final review check at 947a55c failed `suite` on this one in-process scenario; the test alone and two full `-n auto` runtime suites passed (977 each). Because the suite command chains with `&&`, the scripts suite never ran, so `tests-removed` reported 539 tests and `red` reported five scripts tickets | runtime/tests/test_rubric_final_gate.py, runtime/tests/test_rubric_intake_inprocess.py | No open issue matches the test name or "flaky" |

---

## Open questions

Questions a skill or ticket needed answered that no one could answer during the run. Each blocks its ticket: Status `Blocked`, with Notes starting `question:`. A goal run adds the row with `rubric block <ticket> "question: ..." --question "<question>"`.

| # | Ticket | Question | Asked by |
|---|--------|----------|----------|
