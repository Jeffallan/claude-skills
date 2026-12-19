# Rubric fixes from the last two specs

**Spec:** rubric-fixes
**Discovery:** none
**After:** launcher-interface
**Feature areas:** runtime, spec review checks, docs drift, tracker adapters
**Status:** Approved 2026-12-19
**Branch:** spec/rubric-fixes, base main at 2861c1a
**Created:** 2026-12-19

---

## Readiness

| Ticket | Readiness | Evidence or question |
|--------|-----------|----------------------|
| #604 | Ready | `runtime/rubric/intake.py::tell_problems` flips a fence flag on any backtick or tilde line; `runtime/rubric/plan.py::fenced` already holds the length-aware rule `tally.py::_lines` uses |
| #605 | Ready | `runtime/rubric/currentstate.py::_tables` splits with `str.split("\|")` and keeps commented tables; `plan.py::cells` and `plan.py::uncommented` already do both right |
| #606 | Ready | Owner decision 2026-12-19: `metrics.py::default_base` reads `branch.<current>.specBase` and the goal deny set adds `Bash(git config:*)`; today no runtime code reads specBase |
| #607 | Ready | Owner decision 2026-12-19: `docs.py::drift` also accepts a `Review: <spec-name>` line, and `spec:review`'s docs commit writes it; today the commit has no trailer |
| #609 | Ready | Owner decisions 2026-12-19: a `rubric.coverageExclude` list read at the merge base, leaving out only changed files no suite measures, as `coverage.py::TOOL_CONFIG` does |
| #611 | Ready | `tracker.py::_linear_connection` turns an empty `teams.nodes` into `{}`, so `tracker.py::linear` exits 0 with no tickets; the check needs no API key when it sits in a pure helper |

## 1. Purpose

Fix six faults the workflow-fixes and launcher-interface runs found in rubric. Each one makes a check say the wrong thing: an intake prose check that stops reading at a nested fence, a table reader that splits escaped pipes, metrics measured against the wrong base, docs-drift flagging the review's own docs commit, a coverage gate with no way to exempt a file no suite runs, and a Linear typo that reads as "no work".

## 2. Scope

**In:**
- #604: `human-voice-tells` reads every prose line outside fences, with nested fences handled
- #605: `_tables` keeps escaped pipes in their cell and skips tables inside HTML comments, for the components, findings and user-facing names readers
- #606: `rubric metrics` and `rubric check` default to the merge base with the spec's recorded base branch; goal runs can't change it
- #607: a `Review: <spec-name>` line marks the review's docs commit as a workflow update
- #609: `rubric.coverageExclude` lists files the changed-line gate leaves out when no suite measures them, read from the merge base
- #611: an unmatched `linear.team` exits 2 naming the key and the value

**Out:**
- Unescaping `\|` inside a cell's text (the cell keeps the backslash, as `plan.cells` does today)
- Making `tell_problems` skip HTML comments or indented code blocks
- Exempting lines diff-cover reports as uncovered (`rubric.coverageExclude` only covers unmeasured files)
- A live Linear run (#612)

## 3. Success criteria

- Each ticket's tests pass and fail at the parent of its commit: `rubric check --spec rubric-fixes`
- `make rubric-check`, `make validate` and the shell suites pass
- `rubric docs-drift` on this branch after `spec:review` lists no doc as "edited outside the workflow" because of the review's docs commit

## 4. Acceptance and flows

| AC | Criterion | Test |
|----|-----------|------|
| AC1 | A tell after a four-backtick fence holding a three-backtick fence is reported | runtime/tests/test_rubric_intake_tells.py::test_a_tell_after_a_nested_fence_is_reported |
| AC2 | A tell inside a fence, of any length or with an info string, is not reported | runtime/tests/test_rubric_intake_tells.py::test_a_tell_inside_a_fence_is_not_reported |
| AC3 | A component row with `\|` in a cell keeps its column count and status | runtime/tests/test_guard_current_state.py::test_an_escaped_pipe_stays_in_its_cell |
| AC4 | A component table inside an HTML comment is not compiled | runtime/tests/test_guard_current_state.py::test_a_commented_table_is_not_compiled |
| AC5 | The user-facing names check skips a commented example table | runtime/tests/test_rubric_docs_group.py::test_a_commented_names_table_is_skipped |
| AC6 | On a branch whose `specBase` is another spec branch, the default base is the merge base with that branch | runtime/tests/test_rubric_spec_base.py::test_the_default_base_follows_the_recorded_spec_base |
| AC7 | A `specBase` that names no commit falls back to the default branch and says so on stderr | runtime/tests/test_rubric_spec_base.py::test_an_unknown_spec_base_falls_back_with_a_note |
| AC8 | The goal deny set holds `Bash(git config:*)` in `rubric launch` and `rubric next` | runtime/tests/test_rubric_spec_base.py::test_goal_runs_are_denied_git_config |
| AC9 | A docs commit with a `Review: <spec>` line is not reported as edited outside the workflow | runtime/tests/test_guard_docs.py::test_a_review_line_counts_as_a_workflow_update |
| AC10 | `spec:review` tells the docs commit to carry `Review: <spec-name>` | stand-in: grep -n 'Review: <spec-name>' plugin/commands/spec/review.md |
| AC11 | A changed file no suite measures that matches a `rubric.coverageExclude` pattern at the base is left out and named with its pattern | runtime/tests/test_rubric_coverage.py::test_a_file_the_base_excludes_is_left_out_and_named |
| AC12 | A pattern added only on the branch exempts nothing | runtime/tests/test_rubric_coverage.py::test_an_exclusion_added_on_the_branch_is_ignored |
| AC13 | An empty, absolute, `..` or match-everything pattern exempts nothing and is listed as ignored | runtime/tests/test_rubric_coverage.py::test_a_refused_exclusion_pattern_is_listed_and_ignored |
| AC14 | An unmatched `linear.team` raises `BadInput` naming `linear.team` and the value | runtime/tests/test_rubric_launcher_coverage.py::test_an_unmatched_linear_team_is_refused |
| AC15 | A matched team with no projects still gives an empty snapshot | runtime/tests/test_rubric_launcher_coverage.py::test_a_linear_team_with_no_projects_is_not_refused |
| AC16 | The archive is rebuilt | stand-in: make rubric-check |

| Name | Where the user meets it |
|------|-------------------------|
| `rubric.coverageExclude` | `.claude/workflow-config.json`; the changed-line-coverage record |
| `Review:` | The `spec:review` docs commit; `rubric docs-drift` |
| `specBase` | `rubric metrics` and `rubric check` default base |
| `Bash(git config:*)` | The goal launch deny set |
| `matches no Linear team` | `rubric tickets --json` exit 2 |

| Flow | Steps | AC |
|------|-------|----|
| Exempt a site config file | Commit `rubric.coverageExclude` on main, cut a spec, change the file, run `rubric check` | AC11 to AC13 |
| Review a stacked spec | `spec:triage` records a non-default base, `spec:review` runs `rubric check` and `rubric metrics` with no `--base` | AC6 to AC8 |
| Review docs stay fresh | `spec:review` commits the docs with `Review: <spec-name>`, `rubric docs-drift` lists none of them | AC9, AC10 |

## 5. Design

| Area | Decision |
|------|----------|
| Fences (#604) | Replace the toggle with `plan.fenced(lines)`, keep the frontmatter skip |
| Tables (#605) | `_tables` blanks fenced lines, then `plan.uncommented`, then splits rows with `plan.cells`, as `tally.py::_lines` does; one fix reaches `components`, `findings` and `docgate._user_names` |
| Base (#606, owner) | `metrics.default_base` reads `git config --get branch.<current>.specBase`, verifies it with `rev-parse --verify <ref>^{commit}`, and takes the merge base with it; otherwise the default branch, with a stderr note when a recorded base didn't resolve. `cmd_metrics` validates `--base` through `cli._base`. `batches.DENY` and `launch.md` add `Bash(git config:*)` |
| Trailer (#607, owner) | `docs.drift` accepts `^(Intake\|Ticket\|Review): \S`; `spec:review` and `spec:complete` doc commits carry `Review: <spec-name>`; the docs that state the two-trailer rule name three |
| Coverage exclude (#609, owner) | `settings.strings(cwd, "rubric.coverageExclude", base)`, sha passed explicitly; `fnmatchcase` on the repo-relative path; applied where `TOOL_CONFIG` is, to unmatched files only and after `measure()`; refused patterns (empty, absolute, `..`, backslash, only wildcards and `/`) exempt nothing and show as `ignored pattern:` items; each left-out file shows its pattern; when the branch changes the key, an item says it takes effect after merge |
| Linear team (#611) | A pure helper checks `data.teams.nodes` on the projects reply and raises `BadInput` (`linear.team 'X' matches no Linear team`, value `repr`, capped at 64 characters) before the issues query; `_linear_connection` keeps its contract |

## 6. Reuse

- `runtime/rubric/plan.py::fenced`, `::uncommented`, `::cells` (#604, #605)
- `runtime/rubric/tally.py::_lines` as the model for the fence-then-comment order (#605)
- `runtime/rubric/gitutil.py::git`, `::branch`, `runtime/rubric/cli.py::_base` (#606)
- `runtime/rubric/settings.py::strings` with an explicit sha; `runtime/tests/test_rubric_api.py::_branch_files` for the branch-versus-base test (#609)
- `runtime/tests/test_guard_tally.py::FENCES_THE_OLD_READERS_GOT_WRONG` for fence cases (#604)
- `runtime/tests/test_guard_docs.py::drift_repo` (#607); `runtime/tests/test_rubric_coverage.py::_setup` (#609); `runtime/tests/test_rubric_launcher_coverage.py` pure-reply cases (#611)

## 7. Debt in scope

- `cmd_metrics` passes `--base` unchecked: #606 routes it through `cli._base`
- `docgate` reaches into `currentstate._tables`: left as is, noted

## 8. Risks

| Risk | Likelihood | Impact | Covered by |
|------|------------|--------|------------|
| Denying `git config` blocks a goal run that needs it | Low | A ticket blocks | No ticket step uses `git config`; AC8 |
| `_tables` change shifts a parse the compiled state relies on | Medium | `current-state --check` goes stale | AC3, AC4; `rubric current-state --check` in the verify list |
| `rubric check --base <ref>` lets a caller pick a branch commit as base | Low | Exemptions read from it | Proposed tracker change; same gap as the secrets check |

## 9. Linked tickets

Group #613 `rubric-fixes`: #604, #605, #606, #607, #609, #611.

## Completion report

**Completed:** 2026-12-19. All six tickets are Done, with one review fix ticket (rv-1), also Done. Nothing was Blocked.

| Ticket | Commit | What happened |
|--------|--------|---------------|
| #604 | 11a7f062 | `human-voice-tells` reads fences with `plan.fenced`, so a nested fence no longer hides the prose after it |
| #605 | 6db3e243 | `_tables` keeps escaped pipes in their cell and skips HTML-commented tables; `docs/current-state.json` recompiled in the same commit |
| #607 | c426b596 | `docs-drift` accepts a `Review: <spec-name>` line, and the `spec:review` and `spec:complete` docs commits carry it |
| #611 | f00005d0 | An unmatched `linear.team` exits 2 through `tracker.require_linear_team`, before the issues query |
| #606 | 9001a7e3 | The default base follows the recorded `specBase` (local ref, then `origin/`), with a stderr note on fallback; `rubric metrics --base` is validated; goal runs are denied `git config` |
| #609 | b86cde78 | `rubric.coverageExclude`, read at the merge base, leaves out changed files no suite measures; refused patterns are listed |
| rv-1 | 9eb42f21 | Moved the left-out partition out of `coverage._changed_lines` (CCN 19 to 11) |

**Deviations:** #605 recompiled `docs/current-state.json`, which went stale with the new table reader. #606's `cmd_metrics` keeps the ref name the caller passed after validating it.

**Owner rulings:** two RED controls were left out of the `red` check: #604's `test_a_tell_inside_a_fence_is_not_reported` (four single-fence cases pass before the fix) and #609's `test_an_exclusion_added_on_the_branch_is_ignored`.

**Docs gap fixed here:** the settings intro in `docs/operations/configuration.md` said every `rubric.*` key is read at HEAD; it now names `rubric.coverageExclude` as read at the merge base.

**Debt paid:** `coverage._changed_lines` complexity (rv-1); `cmd_metrics` passed `--base` unchecked (#606).

**Follow-ups:** `rubric check --base <ref>` lets a caller choose the commit whose suppressions and exclusions apply; `tell_problems` reads prose inside HTML comments and indented code blocks; `spec:review`'s docs check uses the default branch's merge base, not the recorded `specBase`. The owner can now add `rubric.coverageExclude` for `site/scripts/sync-content.mjs` on main.
