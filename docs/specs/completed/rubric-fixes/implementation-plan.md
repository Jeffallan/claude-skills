# Rubric fixes implementation plan

**Spec:** rubric-fixes
**Status:** Approved 2026-12-19

## Summary

| Metric | Value |
|--------|-------|
| **Tickets** | 6 |
| **Branch** | `spec/rubric-fixes` |
| **Verification** | `make rubric-check`, `make validate`, `python3 plugin/runtime/rubric.pyz cached -- make rubric-test`, `python3 plugin/runtime/rubric.pyz cached -- make scripts-test`, the shell suites |

Runtime tests run as `cd runtime && PATH="$HOME/.cache/rubric-tools/bin:$PATH" PYTHONPATH=. uv run --no-project --with pytest --with jsonschema python -m pytest tests/<file>.py -q -p no:cacheprovider`.

**RED tests.** Every planned test was written and run at 256a6b94 in a throwaway worktree, and each failed on an assertion about the behaviour. The proven code is in `red/` beside this plan: `.py.txt` files for a new test file (copy it to the path the `RED files:` line names, dropping `.txt`) and `.diff.txt` files for a shared one (`git apply` it). Change a RED test only to fix a mistake in it, and name the change in the ticket's Notes.

**Archive.** Every ticket changes `runtime/rubric/`, so each runs `make rubric` before GREEN and commits `plugin/runtime/rubric.pyz` in the ticket's commit.

---

## Completion Status

| Ticket | Status | Completed Date | Notes |
|--------|--------|----------------|-------|
| #604 | Done | 2026-12-19 | RED `cd runtime && PATH="$HOME/.cache/rubric-tools/bin:$PATH" PYTHONPATH=. uv run --no-project --with pytest --with jsonschema python -m pytest tests/test_rubric_intake_tells.py -q -p no:cacheprovider` exit 1 (6 of 10 failed; controls: the four single-fence cases of test_a_tell_inside_a_fence_is_not_reported); GREEN same command exit 0; none |
| #605 | Done | 2026-12-19 | RED `cd runtime && PATH="$HOME/.cache/rubric-tools/bin:$PATH" PYTHONPATH=. uv run --no-project --with pytest --with jsonschema python -m pytest tests/test_guard_current_state.py tests/test_rubric_docs_group.py -q -p no:cacheprovider -k "escaped_pipe or commented"` exit 1 (3 of 3 failed; controls: none); GREEN same command exit 0; current-state recompiled, stale before the ticket |
| #607 | Done | 2026-12-19 | RED `cd runtime && PATH="$HOME/.cache/rubric-tools/bin:$PATH" PYTHONPATH=. uv run --no-project --with pytest --with jsonschema python -m pytest tests/test_guard_docs.py -q -p no:cacheprovider -k review_line` exit 1 (1 of 1 failed; controls: none); GREEN same command exit 0; none |
| #611 | Done | 2026-12-19 | RED `cd runtime && PATH="$HOME/.cache/rubric-tools/bin:$PATH" PYTHONPATH=. uv run --no-project --with pytest --with jsonschema python -m pytest tests/test_rubric_launcher_coverage.py -q -p no:cacheprovider -k linear_team` exit 1 (2 of 2 failed; controls: none); GREEN same command exit 0; none |
| #606 | Done | 2026-12-19 | RED `cd runtime && PATH="$HOME/.cache/rubric-tools/bin:$PATH" PYTHONPATH=. uv run --no-project --with pytest --with jsonschema python -m pytest tests/test_rubric_spec_base.py -q -p no:cacheprovider` exit 1 (3 of 3 failed; controls: none); GREEN same command exit 0; cmd_metrics validates --base, keeps the ref's name |
| #609 | Done | 2026-12-19 | RED `cd runtime && PATH="$HOME/.cache/rubric-tools/bin:$PATH" PYTHONPATH=. uv run --no-project --with pytest --with jsonschema python -m pytest tests/test_rubric_coverage.py -q -p no:cacheprovider -k "base_excludes or added_on_the_branch or refused_exclusion"` exit 1 (2 of 3 failed; controls: test_an_exclusion_added_on_the_branch_is_ignored); GREEN same command exit 0; none |
| rubric-fixes-rv-1 | Done | 2026-12-19 | refactor: `python3 plugin/runtime/rubric.pyz cached -- make rubric-test` green before and after; lizard CCN of _changed_lines 19 to 11; none |

`ticket:complete` updates a row and commits it with the ticket, so the table holds no SHAs; `git log --grep "Ticket: <ID>"` finds the commit. Notes are one line, in the form `ticket:complete` gives for the ticket's `Type:`. `rubric block` writes Blocked rows and commits each one on its own.

---

## Execution Order

| # | Ticket | Summary | Risk | Dependencies |
|---|--------|---------|------|--------------|
| 1 | #604 | `human-voice-tells` reads fences with `plan.fenced` | Low | None |
| 2 | #605 | `_tables` keeps escaped pipes and skips commented tables | Medium | None |
| 3 | #607 | `Review: <spec-name>` marks the review's docs commit | Low | None |
| 4 | #611 | An unmatched `linear.team` exits 2 | Low | None |
| 5 | #606 | The default base follows `specBase`; goal runs denied `git config` | Medium | None |
| 6 | #609 | `rubric.coverageExclude` read at the merge base | Medium | None |
| 7 | rubric-fixes-rv-1 | `coverage._changed_lines` back under CCN 15 (spec:review fix round 1) | Low | #609 |

No ticket depends on another; the order is by risk. #605 goes early because it can change `docs/current-state.json`. #607 must land before this spec's own `spec:review` so success criterion 3 can hold. Every ticket rebuilds `plugin/runtime/rubric.pyz`, so they run one at a time.

---

## Tickets

### #604: `human-voice-tells` reads fences with `plan.fenced`

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** none
**Depends on:** none
**Type:** test
**Files:** runtime/rubric/intake.py, runtime/tests/test_rubric_intake_tells.py, plugin/runtime/rubric.pyz
**Allow:** none
**Allow break:** none

1. In `runtime/rubric/intake.py::tell_problems`, replace the `fence = not fence` toggle with `inside = plan.fenced(lines)`, computed once per doc with the frontmatter lines blanked first, then skip a line when `inside[n-1]` or when it starts with `|`. Keep the frontmatter skip.
2. Add `plan` to the module's `from rubric import ...` line (no cycle: `plan.py` imports `files`, `settings`, `errors`, `gitutil`).
3. Update the docstring: prose is the text outside frontmatter, fences (by the `plan.fenced` rule) and table rows.
4. `make rubric`.

**RED:** copy `red/test_rubric_intake_tells.py.txt` to `runtime/tests/test_rubric_intake_tells.py`; run it with the runtime test command. At 256a6b94: 6 failed, 4 passed (controls: the four single-fence cases of `test_a_tell_inside_a_fence_is_not_reported`: three backticks, four backticks, tildes, an info string).
**RED files:** runtime/tests/test_rubric_intake_tells.py

**Acceptance criteria:**
- [ ] AC1
- [ ] AC2
- [ ] AC16

---

### #605: `_tables` keeps escaped pipes and skips commented tables

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** docs/workflow/spec-current.md, plugin/references/intake/procedures/create-system-description.md
**Depends on:** none
**Type:** test
**Files:** runtime/rubric/currentstate.py, runtime/tests/test_guard_current_state.py, runtime/tests/test_rubric_docs_group.py, plugin/runtime/rubric.pyz
**Allow:** none
**Allow break:** none

1. Rewrite `runtime/rubric/currentstate.py::_tables` in the order `runtime/rubric/tally.py::_lines` uses: blank the lines `plan.fenced(lines)` marks, then `plan.uncommented(...)`, then split each `|` row with `plan.cells(line)` instead of `str.split("|")`. Keep the separator-row drop and the trailing sentinel.
2. No change in `docgate.py`: one fix reaches `components`, `findings` and `docgate._user_names`.
3. `make rubric`, then `python3 plugin/runtime/rubric.pyz current-state --check` must still print `fresh`; when it doesn't, recompile with `current-state` in this ticket's commit and name it in Notes.

**RED:** `git apply docs/specs/todo/rubric-fixes/red/test_605.diff.txt`; run `cd runtime && PATH="$HOME/.cache/rubric-tools/bin:$PATH" PYTHONPATH=. uv run --no-project --with pytest --with jsonschema python -m pytest tests/test_guard_current_state.py tests/test_rubric_docs_group.py -q -p no:cacheprovider -k "escaped_pipe or commented"`. At 256a6b94: 3 failed, 0 passed.
**RED files:** runtime/tests/test_guard_current_state.py, runtime/tests/test_rubric_docs_group.py

**Acceptance criteria:**
- [ ] AC3
- [ ] AC4
- [ ] AC5
- [ ] AC16

---

### #607: `Review: <spec-name>` marks the review's docs commit

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** plugin/references/intake/rules.md, docs/domain/glossary.md, docs/workflow/spec-review.md
**Depends on:** none
**Type:** test
**Files:** runtime/rubric/docs.py, runtime/tests/test_guard_docs.py, plugin/commands/spec/review.md, plugin/commands/spec/complete.md, plugin/references/intake/rules.md, docs/domain/glossary.md, plugin/runtime/rubric.pyz
**Allow:** none
**Allow break:** none

1. In `runtime/rubric/docs.py::drift`, widen the marker regex to `^(Intake|Ticket|Review): \S` and name all three in the docstring.
2. In `plugin/commands/spec/review.md`, "Docs, after a pass": every docs commit (the passed one and the "commit the docs the writer did get right either way" ones) carries a `Review: <spec-name>` line. Keep the subject `docs(<spec-name>): update the docs for the spec` unchanged: `scripts/tests/test_human_voice_after_writer_text.py` indexes it.
3. In `plugin/commands/spec/complete.md`, Step 2: the completion commit carries `Review: <spec-name>`, since item 7 may edit docs; item 6's system description commit keeps its `Intake:` trailer.
4. `plugin/references/intake/rules.md` (the `rubric docs-drift` paragraph) and the Drift row of `docs/domain/glossary.md` name the three markers.
5. `make rubric`.

**RED:** `git apply docs/specs/todo/rubric-fixes/red/test_guard_docs.diff.txt`; run `cd runtime && PATH="$HOME/.cache/rubric-tools/bin:$PATH" PYTHONPATH=. uv run --no-project --with pytest --with jsonschema python -m pytest tests/test_guard_docs.py -q -p no:cacheprovider -k review_line`. At 256a6b94: 1 failed, 0 passed (the no-line control is the existing `test_a_doc_edited_outside_the_workflow_is_reported`).
**RED files:** runtime/tests/test_guard_docs.py

**Acceptance criteria:**
- [ ] AC9
- [ ] AC10
- [ ] AC16

---

### #611: An unmatched `linear.team` exits 2

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** docs/architecture/api-reference.md, docs/operations/configuration.md
**Depends on:** none
**Type:** test
**Files:** runtime/rubric/tracker.py, runtime/tests/test_rubric_launcher_coverage.py, plugin/runtime/rubric.pyz
**Allow:** none
**Allow break:** none

1. Add `runtime/rubric/tracker.py::require_linear_team(reply, team)`: when `data.teams.nodes` is an empty list, raise `BadInput(f"linear.team {repr(team[:64])} matches no Linear team")`; otherwise return None. Leave error and non-object replies to `_linear_connection`.
2. Give `tracker.py::_linear` an optional `first` callback, called on the first page's reply after `_linear_connection`; in `tracker.py::linear`, pass `first=lambda r: require_linear_team(r, team)` on the projects query, so the check runs before the issues query. `_linear_connection` keeps its contract.
3. The OP-051 "Errors" list in `docs/architecture/api-reference.md` and the `linear.team` row in `docs/operations/configuration.md` name the new exit 2.
4. `make rubric`.

**RED:** `git apply docs/specs/todo/rubric-fixes/red/test_rubric_launcher_coverage.diff.txt`; run `cd runtime && PATH="$HOME/.cache/rubric-tools/bin:$PATH" PYTHONPATH=. uv run --no-project --with pytest --with jsonschema python -m pytest tests/test_rubric_launcher_coverage.py -q -p no:cacheprovider -k linear_team`. At 256a6b94: 2 failed, 0 passed (both on the missing helper).
**RED files:** runtime/tests/test_rubric_launcher_coverage.py

**Acceptance criteria:**
- [ ] AC14
- [ ] AC15
- [ ] AC16

---

### #606: The default base follows `specBase`; goal runs denied `git config`

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** docs/architecture/api-reference.md, docs/GOAL_RUNS.md, docs/security/authorization.md, docs/domain/features.md
**Depends on:** none
**Type:** test
**Files:** runtime/rubric/metrics.py, runtime/rubric/cli.py, runtime/rubric/batches.py, plugin/references/specs/launch.md, runtime/tests/test_rubric_spec_base.py, plugin/runtime/rubric.pyz
**Allow:** none
**Allow break:** none

1. `runtime/rubric/metrics.py::default_base`: on a branch (`gitutil.branch`), read `git config --get branch.<branch>.specBase`; try the value, then `origin/<value>`, with `rev-parse --verify --quiet --end-of-options <ref>^{commit}` (the form `cli._base` uses); on a hit return `git merge-base HEAD <sha>`. A recorded value that resolves to neither prints one stderr line naming `specBase` and the value, then falls through to the existing `origin/HEAD`, `main`, `master` loop. Update the docstring.
2. `runtime/rubric/cli.py::cmd_metrics` routes `--base` through `cli._base` and returns `EXIT_USAGE` on its `GuardError`, as `cmd_check` does.
3. Update the `--base` help text of `check` and `metrics` in `runtime/rubric/cli.py::add_parser` to name the recorded spec base and its fallback.
4. `runtime/rubric/batches.py::DENY`: add `"Bash(git config:*)"` right after `"Bash(git commit --amend:*)"`, with a one-line comment (it sets the review base). In the same commit, `plugin/references/specs/launch.md` gets a deny-set table row and the `--disallowedTools 'Bash(git config:*)'` line in the whole-spec example: `runtime/tests/test_guard_batches.py::test_the_launch_reference_example_matches_what_launch_prints` compares the two.
5. `make rubric`.

**RED:** copy `red/test_rubric_spec_base.py.txt` to `runtime/tests/test_rubric_spec_base.py`; run it with the runtime test command. At 256a6b94: 3 failed, 0 passed.
**RED files:** runtime/tests/test_rubric_spec_base.py

**Acceptance criteria:**
- [ ] AC6
- [ ] AC7
- [ ] AC8
- [ ] AC16

---

### #609: `rubric.coverageExclude` read at the merge base

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** docs/operations/configuration.md, docs/architecture/external-integrations.md, docs/security/security.md
**Depends on:** none
**Type:** test
**Files:** runtime/rubric/coverage.py, runtime/tests/test_rubric_coverage.py, plugin/runtime/rubric.pyz
**Allow:** none
**Allow break:** none

1. In `runtime/rubric/coverage.py`, a small pure helper beside `TOOL_CONFIG` splits the patterns into usable and refused: empty, absolute (a leading `/` or a drive), a `..` part, a backslash, or only wildcards and `/` are refused. Match with `fnmatch.fnmatchcase` on the repo-relative path.
2. In `runtime/rubric/coverage.py::changed_lines_check`, after `measure()` (so the cache key is unchanged), read `settings.strings(cwd, "rubric.coverageExclude", base)` with the base sha passed explicitly. Next to the `TOOL_CONFIG` filter, drop each unmatched file a usable pattern matches and add `left out: <file> (matched '<pattern>', rubric.coverageExclude at the base)`. Never drop diff-cover's uncovered lines. A malformed key raises as `settings.strings` does, so the check stays not measured.
3. Add `ignored pattern: '<p>'` (the `repr` of the pattern) for each refused one, and, when the key at HEAD differs from the base, an item saying it changed on this branch and takes effect after merge. Attach these items to every result the check returns, the not-measured one included (AC13 reads them there).
4. Add a `rubric.coverageExclude` row to `docs/operations/configuration.md` citing `runtime/rubric/coverage.py::changed_lines_check`: read at the merge base, unmeasured files only, the refused forms.
5. `make rubric`.

**RED:** `git apply docs/specs/todo/rubric-fixes/red/test_rubric_coverage.diff.txt`; run `cd runtime && PATH="$HOME/.cache/rubric-tools/bin:$PATH" PYTHONPATH=. uv run --no-project --with pytest --with jsonschema python -m pytest tests/test_rubric_coverage.py -q -p no:cacheprovider -k "base_excludes or added_on_the_branch or refused_exclusion"`. At 256a6b94: 2 failed, 1 passed (control: `test_an_exclusion_added_on_the_branch_is_ignored`, since nothing reads the key yet).
**RED files:** runtime/tests/test_rubric_coverage.py

**Acceptance criteria:**
- [ ] AC11
- [ ] AC12
- [ ] AC13
- [ ] AC16

---

### rubric-fixes-rv-1: `coverage._changed_lines` back under CCN 15

**Skill:** fullstack-dev-skills:python-pro
**Docs:** none
**Depends on:** #609
**Type:** refactor
**Files:** runtime/rubric/coverage.py, plugin/runtime/rubric.pyz
**Allow:** none
**Allow break:** none

From spec:review round 1: the gating `complexity` record failed on `runtime/rubric/coverage.py::_changed_lines` (line 307, CCN 19; the base's `changed_lines_check` was 15).

1. Move the left-out partition (the `TOOL_CONFIG` filter and the `rubric.coverageExclude` match) out of `_changed_lines` into a helper that returns the `left out:` items and the files still unmatched. Behaviour and items unchanged.
2. `make rubric`.

**RED:** refactor: `python3 plugin/runtime/rubric.pyz cached -- make rubric-test` green before and after; lizard CCN of `_changed_lines` 19 before, 15 or less after.
**RED files:** none

**Acceptance criteria:**
- [ ] The `complexity` record of `rubric check --spec rubric-fixes` passes
- [ ] The runtime suite passes with no test file changed
- [ ] AC16


---

## Proposed tracker changes

Changes `spec:create` may not make on its own, new issues a goal run finds, and debt follow-ups. Nothing here is written to the tracker until the owner approves it, usually at `spec:complete`.

| # | Change | Plain example | Files | Duplicate check |
|---|--------|---------------|-------|-----------------|
| 1 | New issue: `rubric check --base <ref>` lets a caller choose the commit whose suppressions and exclusions apply | `rubric check --base HEAD~1` on a branch that added a `.gitleaksignore` entry reads it as the base's | runtime/rubric/cli.py::_base, runtime/rubric/security.py, runtime/rubric/coverage.py | Found in spec:create's security read; no open issue names it |
| 2 | New issue: `tell_problems` reads prose inside HTML comments and indented code blocks | A tell in `<!-- -->` is reported | runtime/rubric/intake.py::tell_problems | Out of #604's scope; no open issue names it |
| 3 | Fixed in the completion commit (2026-12-19). Was: new issue: the settings-file intro of `docs/operations/configuration.md` says every `rubric.*` key is read as committed at HEAD, while `rubric.coverageExclude` is read at the merge base | A reader of the intro expects a branch edit to `rubric.coverageExclude` to apply | docs/operations/configuration.md, runtime/rubric/coverage.py::changed_lines_check | Found by spec:review's D1 grader; no open issue names it |
| 4 | New issue: `spec:review` runs `rubric check --docs --base <merge-base>` with the default branch's merge base, so a stacked spec's docs check ignores its recorded `specBase` | A spec cut from `spec/pred` gets its docs checked against main | plugin/commands/spec/review.md, runtime/rubric/metrics.py::default_base | Found by spec:review's D1 grader; no open issue names it |

---

## Open questions

| # | Ticket | Question | Asked by |
|---|--------|----------|----------|
