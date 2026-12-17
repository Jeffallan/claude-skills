# Guard removal

**Spec:** guard-removal
**Discovery:** none
**After:** rubric-review-flow, intake-rubric
**Feature areas:** ticket guard, spec workflow, intake, evals, release notes
**Status:** Approved 2026-12-11 (replaces the overview approved 2026-12-08)
**Tracker group:** none (local tickets from the plan brief of 2026-12-11)
**Branch:** spec/guard-removal, base spec/intake-rubric at b65d1ca (the stack merges into the default branch only at release, by the owner's decision)
**Created:** 2026-12-08; rewritten 2026-12-11

---

## Readiness

Every ticket comes from the plan brief of 2026-12-11 (kept outside git), which renumbers the tickets of the 2026-12-08 overview and adds gr-11. Readiness was checked against the code at b65d1ca on 2026-12-11 by five read-only agents; the owner settled fifteen decisions the same day (section 5, "Owner decisions").

| Ticket | Readiness | Evidence or question |
|--------|-----------|----------------------|
| gr-1 | Ready | `tally`, `plan-check`, `metrics`, `launch`, `run-batches`, `decide` and `decisions` are absent from `runtime/rubric/cli.py::add_parser` (argparse exits 2); `ticket_guard/tally.py`, `metrics.py` and `batches.py` depend only on code already in `rubric.plan`, `rubric.metrics`, `rubric.settings` and `rubric.gitutil` (`review.FINISHED` is `plan.FINISHED`); `decisions.py` needs `marker` and `evidence` for `_refuse_goal`, which owner decision 7 drops, and for the session lookup and the record's time; reworked for guard-removal:A3 and guard-removal:A6 (owner decisions 10 and 11); owner decisions 1 to 3 settle what moves |
| gr-2 | Ready | Callers in `plugin/commands/spec/{create,review,complete,triage}.md`, `common-ground.md`, `plugin/references/specs/{launch,unattended,layout,assumptions}.md`, both templates, `references/review/{rollup,verifier}.md`, `references/adapters/operations.md` and `plugin/README.md`; shell suites asserting the old text are named in section 5; the grep's scope is narrowed (section 5, "gr-2 grep") |
| gr-3 | Ready | `ticket marker` or `ticket-guard` sits in `plugin/commands/intake.md`, the four writer agents, `plugin/references/intake/goal-prompt.md`, `plugin/README.md`, `references/adapters/operations.md`, `references/review/{rollup,verifier}.md` and `references/specs/templates/goal-prompt.md`; `references/intake/rules.md` is already clean (intake-rubric) |
| gr-4 | Ready | `runtime/ticket_guard/cli.py` holds every subcommand; the v0.5.4 CLI is read from tag v0.5.4 (c2ab1d0); owner decision 8 settles the exit codes |
| gr-5 | Ready | `plugin/hooks/hooks.json` holds only the four guard hooks and `plugin.json` has no `hooks` key; the modules nothing kept imports are listed in section 5; owner decisions 4 and 5 settle the hooks folder and the keys |
| gr-6 | Ready | `runtime/rubric/specstatus.py::collect` is the hook point; `runtime/rubric/gitutil.py::guard_dir` gives `<git-dir>/ticket-guard`; nothing in rubric deletes the marker |
| gr-7 | Ready | The prior-rulings step is prose in `plugin/commands/spec/review.md` ("Prior rulings"); the store is `<git-common-dir>/ticket-guard/decisions.jsonl` (`decisions.py::path`), its v0.5.4 shape read by `decisions.py::legacy` |
| gr-8 | Ready | `scripts/eval_workflow_run.py` is also the shared helper module of eight other scorers, so its helpers move to a module of their own before the workflow eval goes; `eval-goal-guard` scores `/goal` refusals in discovery and common-ground, not the ticket guard, and stays |
| gr-9 | Ready | `CHANGELOG.md` `[Unreleased]` lists the guard additions that never ship; the inventory of removed and moved commands is section 4 |
| gr-10 | Blocked: needs-spec | Removing the shims belongs to the release after v0.6.0, so it is planned in that release's spec |
| gr-11 | Ready | `runtime/rubric/files.py::test_patterns` reads `guard.testPatterns` for the RED gate (`runtime/rubric/red.py::_changed`); `runtime/rubric/block.py::_marker_ticket` and `runtime/rubric/plan.py::commit` refuse while `marker.json` exists; owner decisions 6 and 9 settle both |
| gr-12 | Ready | `runtime/ticket_guard/hooks.py::pre_tool_use` denies goal-mode edits to the guard's folders (`::_guard_file`) and to `text.ticketsDir`; gr-5 deletes it and nothing else blocks those writes (security review); `rubric/batches.py::DENY` (gr-1) is where launch rules live; owner decision 15 |

Only Ready tickets enter the plan and the goal prompt.

## 1. Purpose

The rubric review replaces the in-run ticket guard. This spec removes the guard from the shipped plugin: its hooks, skill, marker, evidence, tamper scan, waivers, rollup gate and Stop-hook GREEN rerun go, and the guard commands the new flow still calls move to `rubric` first. For one release `guard.pyz` answers every removed command with a warning and forwards every moved one, so no v0.5.4 user is blocked on upgrade.

## 2. Scope

**In:**
- gr-1: `rubric tally`, `rubric plan-check` (without the `Proved:` rule), `rubric metrics`, `rubric launch`, `rubric run-batches`, `rubric decide` and `rubric decisions import/export` exist with the guard's behaviour, and the export reads rulings of the v0.5.4 shape; the goal-run deny set and the shared ask rules cover the `rubric` call forms of `decide` and `decisions import`
- gr-2: no shipped command, reference, template or user doc calls a `guard` command; `spec:create` loses the `Proved:` line, its throwaway-implementation step and its `guard.testPatterns` step; `spec:complete` loses its rollup path and its `guard docs-affected` step
- gr-3: no shipped text outside the guard itself names the ticket marker or the `ticket-guard` skill
- gr-4: `guard.pyz` becomes a shim: removed commands warn and exit 0 (`gate` exits 1), moved commands forward to `rubric` with the same exit code
- gr-5: the hooks folder, the `ticket-guard` skill, the guard modules no shim needs and three `guard.*` defaults are deleted
- gr-6: `spec:status` warns once about a leftover `marker.json`
- gr-7: `spec:review` shows prior rulings flag-only without overwriting the committed `review/decisions.jsonl`
- gr-8: the workflow and spec-complete-docs evals are retired; the helpers other scorers share move to their own module
- gr-9: the changelog's `[Unreleased]` section tells v0.5.4 users what stops, what moved and what in-flight specs lose
- gr-11: the RED gate reads `rubric.testPatterns` (and `guard.testPatterns` with a warning, for one release); rubric no longer refuses on a leftover marker
- gr-12: goal launches deny edit-tool writes to the shared decision store folder and the configured ticket folder, replacing the guard hook's block

**Out:**
- gr-10, removing the shims, in the release after v0.6.0
- Deleting anything a user has on disk: `.git/ticket-guard/` and committed `review/` folders stay
- Rewriting the intake reference docs (`docs/architecture/`, `docs/domain/`, `docs/security/`, `docs/operations/`, `docs/system-description.md`): `spec:review`'s doc writer updates them after the code passes
- rubric-review-flow's Proposed tracker change 6 (semgrep findings in rubric-runtime-core code), a release step of its own
- `eval-goal-guard`, which does not measure the ticket guard

## 3. Success criteria

- Each moved command runs under `rubric` and matches the guard's output with the tool name swapped
- No shipped file outside the guard's own code calls a `guard` command or names the ticket marker
- `guard.pyz` warns for every removed command and forwards every moved one, keeping exit codes
- `plugin/hooks/` and `plugin/skills/ticket-guard/` are gone, and the stamped skill count is one lower
- A goal session cannot call `rubric decide` or `rubric decisions import` in any of the forms the deny set lists
- The RED gate finds test files through `rubric.testPatterns`, or a leftover `guard.testPatterns` with a warning
- `spec:status` warns about a leftover marker and deletes nothing
- The intake eval still scores after the workflow eval is deleted
- `CHANGELOG.md` `[Unreleased]` names every removed and moved command and drops the guard features that never shipped

## 4. Acceptance and flows

| AC | Criterion | Test |
|----|-----------|------|
| AC1 | `rubric tally`, `plan-check`, `metrics`, `launch`, `run-batches`, `decide`, `decisions export` and `decisions import` each give the guard's output on the same fixture, with `guard` replaced by `rubric` in printed command names | runtime/tests/test_rubric_moved_guard_commands.py::test_each_moved_command_matches_the_guard |
| AC2 | `rubric plan-check` accepts a `test` ticket whose section has no `Proved:` line | runtime/tests/test_rubric_moved_guard_commands.py::test_plan_check_needs_no_proved_line |
| AC3 | `rubric metrics` exits 3 when code changed and no metric tool ran, as `guard metrics` did | runtime/tests/test_rubric_moved_guard_commands.py::test_metrics_exits_three_when_no_tool_ran |
| AC4 | `rubric decide` appends to `<git-common-dir>/ticket-guard/decisions.jsonl` with the same fields, digest and `--round` handling as `guard decide`, and a goal-mode marker no longer refuses it | runtime/tests/test_rubric_moved_guard_commands.py::test_decide_writes_the_same_store_records |
| AC5 | The deny set `rubric launch` and `rubric run-batches` pass, and the shared ask rules in `launch.md`, match `rubric decide` and `rubric decisions import` in every call form: `<plugin>/runtime/rubric.pyz`, the shell function `rubric` and `python -m rubric`; patterns are added only for forms the existing rules miss, and `decisions export` still passes | runtime/tests/test_rubric_moved_guard_commands.py::test_deny_set_blocks_every_rubric_decide_form |
| AC6 | The RED gate treats files matching `rubric.testPatterns` as tests | runtime/tests/test_rubric_test_patterns_key.py::test_rubric_test_patterns_is_read |
| AC7 | With only `guard.testPatterns` set, the RED gate uses it and prints one warning naming `rubric.testPatterns` | runtime/tests/test_rubric_test_patterns_key.py::test_guard_test_patterns_still_read_with_a_warning |
| AC8 | `rubric block` and the plan commit run with a leftover `marker.json` present | runtime/tests/test_rubric_test_patterns_key.py::test_block_ignores_a_leftover_marker |
| AC9 | No file under `plugin/` (leaving out `plugin/runtime`, `plugin/hooks` and `plugin/skills/ticket-guard`), `README.md`, `docs/GOAL_RUNS.md`, `docs/WORKFLOW_COMMANDS.md`, `docs/TRACKER_SETUP.md`, `docs/COMMON_GROUND.md` or `docs/workflow/` calls a `guard` command | scripts/tests/test_no_guard_calls_text.py::test_no_shipped_text_calls_a_guard_command |
| AC10 | `spec:create` and the plan template have no `Proved:` line, no throwaway-implementation step and no `guard.testPatterns` step; the rule that every RED command must start at plan time stays | scripts/tests/test_no_guard_calls_text.py::test_spec_create_has_no_proved_step |
| AC11 | `spec:complete` has no rollup path and no `guard gate` step | scripts/tests/test_no_guard_calls_text.py::test_spec_complete_has_no_rollup_path |
| AC12 | No file under `plugin/` outside `plugin/runtime`, `plugin/hooks` and `plugin/skills/ticket-guard` names the ticket marker or the `ticket-guard` skill, except `spec:status`'s leftover-marker warning and the decision store's path `ticket-guard/decisions.jsonl` | scripts/tests/test_no_ticket_marker_text.py::test_no_ticket_marker_text_outside_the_guard |
| AC13 | Every removed command, with v0.5.4 arguments and the unshipped flags, prints the removal warning and exits 0 | runtime/tests/test_guard_shims.py::test_removed_commands_warn_and_exit_zero |
| AC14 | `guard gate <spec>` prints the removal warning, names `spec:review` and exits 1 | runtime/tests/test_guard_shims.py::test_gate_names_spec_review_and_exits_one |
| AC15 | Every moved command forwards to `rubric` with the same exit code, a refused call included, and prints its one-line moved note on stderr only | runtime/tests/test_guard_shims.py::test_moved_commands_forward_with_the_same_exit_code |
| AC16 | `guard hook <event>` with JSON on stdin prints nothing on stdout and exits 0 | runtime/tests/test_guard_shims.py::test_hook_prints_nothing_and_exits_zero |
| AC17 | `plugin/hooks/` and `plugin/skills/ticket-guard/` do not exist, and the shipped entry list has no `hooks` | stand-in: bash scripts/test-plugin-tree.sh |
| AC18 | `guard.markerWarnHours`, `guard.greenFailLimit` and `guard.verifyWarnSeconds` are not defaults, and a config that sets them, or any unknown key, still loads | runtime/tests/test_rubric_settings_keys.py::test_dropped_guard_keys_are_ignored |
| AC19 | With `$(git rev-parse --absolute-git-dir)/ticket-guard/marker.json` planted, `rubric spec-status` prints one warning naming the `rm` command, and the file still exists afterwards | runtime/tests/test_rubric_marker_warning.py::test_spec_status_warns_about_a_leftover_marker |
| AC20 | (gr-1) A v0.5.4-shaped record (no `kind`, no `digest`) and a current one in the store are both written to `review/decisions.jsonl` by `rubric decisions export` | runtime/tests/test_rubric_prior_rulings.py::test_old_and_new_rulings_are_exported |
| AC21 | `spec:review`'s prior-rulings step shows the committed `review/decisions.jsonl` and the store's records exported to a scratch path, flag-only, and never overwrites the committed file; only the Accept step exports over it | scripts/tests/test_prior_rulings_text.py::test_review_shows_prior_rulings_flag_only |
| AC22 | `scripts/eval_intake_run.py` and the other scorers import the shared helpers and the transcript checks from their new module, and `scripts/eval_workflow_run.py` is gone | scripts/tests/test_eval_shared_helpers.py::test_scorers_import_the_shared_module |
| AC23 | The intake eval's shell suite passes after the workflow and spec-complete-docs evals are deleted | stand-in: bash scripts/test-eval-intake.sh |
| AC24 | `CHANGELOG.md` `[Unreleased]` names every removed command, every moved command, what in-flight specs lose and the dropped `guard.*` keys, and no longer lists round-bound decisions, the gate's "edited after its decision" refusal, the start refusal or the RED allow-list as features | scripts/tests/test_changelog_guard_removal.py::test_unreleased_tells_v054_users_what_changed |
| AC25 | `rubric launch` and `rubric run-batches` pass an `Edit` deny rule for `<git-common-dir>/ticket-guard/**`, and one for `text.ticketsDir/**` when that key is set, as resolved for the repository they run in; launch.md's deny table lists them | runtime/tests/test_rubric_goal_write_denies.py::test_goal_launch_denies_edits_to_the_store_and_ticket_files |

**Names the user meets**

| Name | Where the user meets it |
|------|-------------------------|
| `rubric tally` | spec:create, spec:triage, common-ground |
| `rubric plan-check` | spec:create |
| `rubric metrics` | spec:review |
| `rubric launch` | spec:create, spec:complete |
| `rubric run-batches` | spec:create, `docs/GOAL_RUNS.md` |
| `rubric decide` | spec:review, spec:complete |
| `rubric decisions export` | spec:review, spec:complete |
| `--out` | `rubric decisions export` |
| `rubric decisions import` | spec:complete |
| `rubric.testPatterns` | `.claude/workflow-config.json` |
| `the ticket guard was removed in v0.6.0` | every removed `guard` command |
| `moved to rubric` | every moved `guard` command, on stderr |
| `ticket-guard/marker.json` | `rubric spec-status` |

**Flows**

| Flow | Steps | AC |
|------|-------|----|
| Plan and launch a spec | spec:create runs `rubric tally` and `rubric plan-check`, prints `rubric launch` and `rubric run-batches` | AC1, AC2, AC5, AC10 |
| Review and complete | spec:review runs `rubric metrics`, shows prior rulings flag-only; spec:complete records rulings with `rubric decide`, exports them; its docs step keeps `rubric check --docs` and the docs-index update | AC3, AC4, AC11, AC20, AC21 |
| Upgrade mid-spec from v0.5.4 | a saved goal prompt calls a removed `guard` command and gets a warning; a moved one forwards; `guard gate` stops with exit 1; `spec:status` warns about the old marker | AC13 to AC16, AC19 |

## 5. Design

| Area | Decision |
|------|----------|
| Moves | Each moved module goes to `runtime/rubric/` with `git mv` and edits, so there is one copy (rubric must not import `ticket_guard`: `rubric.pyz` does not bundle it). Printed tool names become `rubric`, following `rubric/specindex.py::build`'s `tool` parameter (architecture report) |
| `metrics` exit code | Keeps exit 3 for "no tool ran", though `rubric check` uses 3 for flagged: callers read it per command (API report) |
| `decide` | Moves with its store, fields, digest, legacy reading and `--round`; `_refuse_goal` and `_goal_history` are dropped (owner decision 7); the environment-only session lookup (`marker.caller_sessions`) and the timestamp helper (`evidence.now`) move into rubric, and the marker session fallback goes (owner decision 10) |
| Deny set | `DENY` and the shared ask rules gain patterns for the `rubric` call forms of `decide` and `decisions import` that the existing `*runtime*` rules miss (owner decision 11); `allow-rewrite` rules go with the command (security report) |
| Shims | `ticket_guard/cli.py` looks only at the first argument: a removed command prints the warning on stderr and exits 0 without parsing the rest, `gate` exits 1 (owner decision 8), `hook` prints nothing; a moved command prints `moved to rubric <cmd>` on stderr and returns `rubric.__main__.main(argv)` in process (architecture report) |
| gr-2 grep | `git grep -nE '\bguard (marker|run red|run green|rerun|red-replay|tamper-scan|summary|hook|docs-affected|docs-checked|docs-waivers|rollup|gate|commit-plan|test-files|tally|plan-check|metrics|launch|run-batches|decide|decisions|block)\b'` over the paths in AC9; `\b` after the name keeps prose such as "the guard blocks" out |
| Shell suites | gr-2 updates `scripts/test-command-rules.sh`, `scripts/test-plugin-tree.sh` (the `guard tally` and `guard decide` asserts), `scripts/test-review-wiring.sh` and `scripts/tests/test_no_guard_era_text.py` where they assert old text; gr-5 flips `test-plugin-tree.sh`'s skill and hooks asserts |
| Deleted modules | `marker`, `hooks`, `evidence`, `boundary`, `review`, `rewrites`, `runs`, `files`, `block`, `docs`, `specstatus`, the moved originals and the re-export modules; `ticket_guard/` keeps `__init__.py`, `__main__.py` and the shim `cli.py`. Tests that import them are rewritten against `rubric` or deleted with their subject |
| Eval helpers | The helpers in `scripts/eval_workflow_run.py` that other scorers import, `transcript_checks` included, move to `scripts/eval_common.py`; `evals/workflow/`, `evals/spec-complete-docs/`, their scorers and Makefile targets and the spec-complete-docs block of `scripts/test-eval-loop.sh` go |
| `rubric.testPatterns` | Read at HEAD like every `rubric.*` setting; `guard.testPatterns` is read when the new key is absent, with a `warning:` line, until gr-10 (owner decision 6) |
| Prior rulings | `rubric decisions export <spec> --out <path>` (added by gr-1) writes the store's records for the spec to `<path>`; spec:review's prior-rulings step exports to a scratch path and shows it beside the committed `review/decisions.jsonl`, flag-only (owner decision 14) |
| Leftover marker | `rubric block` and the plan commit stop reading it (owner decision 9); `spec:status` warns with the `rm` command (gr-6) |
| Base for review | `--base b65d1ca`: a stacked spec is judged on its own commits, as the last two were |

**Owner decisions 2026-12-11**

1. `launch` and `run-batches` move to `rubric` (reverses decision row 15).
2. `decide`, `decisions import` and `decisions export` move to `rubric`; `guard` forwards during the shim release.
3. The `Proved:` line, `plan-check`'s rule and `spec:create`'s throwaway step go; every RED command must still start at plan time.
4. `plugin/hooks/hooks.json` is deleted; `scripts/test-plugin-tree.sh` asserts `plugin/hooks/` is gone.
5. The three dead `guard.*` defaults go from the defaults and the config docs; an unknown key is ignored.
6. `guard.testPatterns` becomes `rubric.testPatterns`, with the old key read and warned about for one release.
7. The deny list alone keeps goal runs out of `decide` and `decisions import`; the marker-based refusal goes.
8. `guard gate` warns and exits 1; every other removed command warns and exits 0.
9. rubric no longer refuses on a leftover `marker.json`.
10. guard-removal:A3 reworked: `decide`'s session lookup and timestamp helper move into rubric; the marker session fallback goes.
11. guard-removal:A6 reworked: AC5 tests every call form, and patterns are added only for the forms the existing rules miss.
12. guard-removal:A11 reworked: `guard block` forwarding keeps the v0.5.4 `--start` behaviour (v0.5.4 also refused when HEAD had moved), so no design row or release note for it.
13. `guard docs-affected` is dropped, not moved: spec:complete keeps `rubric check --docs` and the docs-index update, taking added docs from `git diff --diff-filter=A`.
14. spec:review's prior-rulings step shows the committed `review/decisions.jsonl` and the store exported to a scratch path; only the Accept step exports over the committed file.
15. Goal launches deny edit-tool writes to `<git-common-dir>/ticket-guard/**` and the configured `text.ticketsDir` (new ticket gr-12, replacing the hook's block); a shell redirect is not covered and is documented as a known limit, as the hook's own `shortcut:` comment already said.

## 6. Reuse

- `runtime/rubric/plan.py`: `fenced`, `cells`, `status_rows`, `execution_order`, `commit`, `FINISHED`, `BLOCKED`, `warnings`, `table_problems`: everything tally, plan-check, batches and decisions need from the plan.
- `runtime/rubric/files.py::test_matcher`, `::test_patterns`; `runtime/rubric/metrics.py::TOOLS`, `::default_base`; `runtime/rubric/settings.py::get`, `::spec_dir`, `::strings`.
- `runtime/rubric/gitutil.py`: `git`, `top`, `git_dir`, `common_guard_dir`, `guard_dir`, `append_jsonl`, `read_jsonl`, `require_path_segment`.
- `runtime/rubric/cli.py::run`, which maps errors to exit codes as the guard does.
- `runtime/tests/conftest.py`: `git_repo`, `guard_cli`, `rubric_cli`; the in-process `main` pattern of `runtime/tests/test_rubric_moved_commands.py`.
- `runtime/tests/test_guard_batches.py`'s deny-set tests, which move with `batches`.

## 7. Debt in scope

- About 5,000 lines of `runtime/ticket_guard/` and most of its tests, removed by gr-5.
- The near-identical `cmd_docs_check`, `cmd_docs_drift`, `cmd_spec_index`, `cmd_current_state` and `cmd_block` in both CLIs, removed by gr-4.
- `batches.py::_strings` duplicating `settings.py::strings`, folded by gr-1.
- `rubric/files.py` helpers only the guard calls (`ticket_patterns`, `config_tracked`, `explicit_defaults`, `tracked_tests`, `all_tests`, `digest`, `tree_hash`), deleted by gr-5.
- The shim table is debt with a fixed end: gr-10 pays it.

## 8. Risks

| Risk | Likelihood | Impact | Covered by |
|------|------------|--------|------------|
| A command the new flow calls is deleted before it moves, and spec:create or spec:complete breaks mid-spec | Medium | High | gr-1 before gr-2, gr-2 and gr-3 before gr-4, gr-4 before gr-5; AC9 lists every command |
| This spec's own review and completion call a command it moved | Medium | Medium | They run after gr-4, through `rubric` or the forwarders, which keep exit codes (AC15) |
| A goal run records an owner ruling through a `rubric` form the deny set misses | Low | High | AC5 tests every form; the decision store is flag-only, so a forged record gates nothing |
| A goal run writes the decision store or a ticket file with an edit tool once the hook is gone | Low | Medium | gr-12's deny rules land before gr-4 and gr-5; a shell redirect stays a documented limit |
| A removed command exiting 0 is read as success | Medium | Medium | `gate` exits 1 (AC14); the warning says the rubric review checks the rest after the run; gr-9 |
| Projects with custom test patterns lose RED coverage | Low | High | gr-11 reads both keys (AC6, AC7) |
| Deleting the workflow eval breaks the intake eval | Medium | Medium | gr-8 moves the helpers first (AC22, AC23) |
| The skill count drops and the stamped counts go stale | High | Low | gr-5 runs `uvx skill-linter@0.5.1 stamp`; the release step regenerates the social preview |

## 9. Linked tickets

Tracker group: none (local tickets from the plan brief of 2026-12-11).

- gr-1: The commands the new flow still calls move to `rubric`
- gr-2: Callers switch to `rubric`; guard-only steps leave the commands
- gr-3: Ticket-marker and `ticket-guard` text out of shipped files
- gr-4: `guard.pyz` becomes a shim table
- gr-5: Delete the in-run guard
- gr-6: `spec:status` warns about a leftover marker
- gr-7: Prior rulings stay readable and visible, flag-only
- gr-8: Retire the guard evals; shared eval helpers get their own module
- gr-9: Changelog and release notes for v0.5.4 users
- gr-10: Remove the shims (Blocked: needs-spec)
- gr-11: `rubric.testPatterns`, and no refusal on a leftover marker
- gr-12: Goal launches deny edits to the decision store and the ticket folder

## Completion report

Completed 2026-12-12. Review passed in round 4 at d3959c7 (`review/result.md`); every gating record of the final `rubric check --base b65d1ca` passed, overall coverage 92.6% against 92.2% at the base. Owner decisions: `review/decisions.jsonl`.

### Per ticket

| Ticket | Commit | What happened |
|--------|--------|---------------|
| gr-8 | f4e60c5 | Shared eval helpers moved to `scripts/eval_common.py`; the workflow and spec-complete-docs evals retired |
| gr-1 | dcdc012 | tally, plan-check, metrics, launch, run-batches, decide and decisions moved to rubric; `decisions export --out` added |
| gr-11 | 3558636 | rubric reads `rubric.testPatterns` (old key read with a warning) and ignores a leftover marker |
| gr-12 | ee67503 | Goal launches deny `Edit` on the decision store and `text.ticketsDir` |
| gr-2 | cadab07 | Workflow callers switch to `rubric`; guard-only steps leave the commands |
| gr-3 | d6f66cf | Ticket-marker and ticket-guard text out of shipped files |
| gr-7 | 643c715 | `spec:review` shows prior rulings from a scratch export without overwriting the committed file |
| gr-4 | 3d7ad7b | `guard.pyz` becomes the shim table; tests of removed commands go. Finished attended after the goal run blocked it (auto mode refused its test edits) |
| gr-5 | a530ca9 | The in-run guard deleted: modules, hooks, the ticket-guard skill, three `guard.*` defaults. Skill count 72 to 71 |
| gr-6 | 124c805 | `rubric spec-status` warns about a leftover `marker.json` |
| gr-9 | c23ad2f | Changelog `[Unreleased]` tells v0.5.4 users what changed |
| guard-removal-rv-1 | 9159cd2 | Review fix: clones removed (scorer usage lines dropped, shared test helpers into conftest) |
| guard-removal-rv-2 | 81dadf8 | Review fix: moved functions under CCN 15 |
| guard-removal-rv-3 | 3771aa3 | Review fix: code the removed commands left unreachable deleted |
| guard-removal-rv-4 | 74b50c2 | Grader fixes: unusable `text.ticketsDir` refused, `allow-rewrite` deny rules dropped, guard defaults and stale docstrings fixed |
| guard-removal-rv-5 | 0893cbc, aaa901e | Grader fixes: three thin tests tightened, two edge cases tested, `_strings` folded into `settings.strings` |
| guard-removal-rv-6 | d3959c7 | Three eval scorers' cases run under pytest, bringing overall coverage back above the base |

No ticket is Blocked. gr-10 was Blocked at Readiness (needs-spec) and never entered the run; it stays open for a later spec.

### Deviations

- The goal run (2026-12-11) blocked gr-4 when auto mode refused its test edits; gr-4, gr-5, gr-6 and gr-9 were finished attended on 2026-12-12 under the owner's rulings on test changes.
- gr-3 (d6f66cf) was committed with the scripts suite failing; the one-line template fix rode in gr-7's commit (643c715). Accepted as is by the owner (open question 1).
- Four review rounds, past the two-round limit, each on the owner's ruling: round 2 (rv-1 to rv-3), round 3 (rv-4, rv-5, the code grader's flag-only findings), round 4 (rv-6, coverage).
- The goal-run refusal of `decide` is gone by owner decision 7; the launch deny list is the only control (changed assumption R1, accepted).
- A `goal.*` list-of-strings refusal now names the config file (owner ruling, rv-5).
- One `red` control left out for rv-4 (owner ruling, `review/result.md`).

### Debt

- Paid: the guard and its tests (about 12,000 lines removed); rubric dead code (Proposed change 2); `batches._strings` folded (Proposed change 6); the duplicated eval helpers.
- Found: `overall-coverage` has no tolerance, so deleting well-covered code fails it even when uncovered lines fall; the D1 grader's notes (no v0.5.4 upgrade pointer in the root README, no line on calling `rubric` by hand); knip is not installed, so JavaScript dead code is unmeasured.

### Follow-ups

Proposed tracker changes 1, 3, 4, 5 and 7 stay open (2 and 6 are done). Add: the `overall-coverage` tolerance, the README upgrade pointer and the `rubric` call line, the stale module docstring of `runtime/rubric/specstatus.py` (it still says the guard passes in a live ticket), and gr-10.
