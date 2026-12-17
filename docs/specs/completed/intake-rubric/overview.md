# Intake rubric: faster intake, checked once per phase by someone else

**Spec:** intake-rubric
**Discovery:** none
**After:** rubric-review-flow
**Feature areas:** intake command, intake eval, the new runtime tool
**Status:** Approved 2026-12-11 (replaces the overview approved 2026-12-08)
**Tracker group:** none (local tickets from the plan brief of 2026-12-11)
**Branch:** spec/intake-rubric, base spec/rubric-review-flow at a884002 (the stack merges into the default branch only at release, by the owner's decision)
**Created:** 2026-12-08; rewritten 2026-12-11

---

## Readiness

Every ticket comes from the plan brief of 2026-12-11 (kept outside git), which renumbers the tickets of the 2026-12-08 overview. Readiness was checked against the code at d945d43 on 2026-12-11 by five read-only agents; the owner settled ten decisions the same day (section 5, "Owner decisions").

| Ticket | Readiness | Evidence or question |
|--------|-----------|----------------------|
| ir-1 | Ready | `scripts/eval_intake_run.py::timeline` ties each subagent to the item its brief names (v16 cases in `scripts/test-eval-intake.sh`), but several Agent calls in one assistant record give every item but the last a zero-length window (`::item_opens`); no case starts ten in one message |
| ir-2 | Ready | The one-writer rule is in `plugin/commands/intake.md` "Per item" 5, "Read-only work in parallel", "Rules", `rules.md` "Agents and commits", "In a goal run", `goal-prompt.md` `<context_hygiene>` and the four writer agents' "Writing" line; F-901/931/961 exist only in intake.md "Parallel testing writers"; owner decisions 3 and 7 settle the id form |
| ir-3 | Ready | Measured: `rules.md` 21,824 + `findings.md` 13,117 + `severity.md` 13,304 = 48,245 bytes every agent reads, plus `access-control.md` 15,876 for eleven procedures; no W1 fact-pass brief exists |
| ir-4 | Ready | `rubric cached [--no-cache] -- <argv>` exists (`runtime/rubric/cli.py::cmd_cached`, rv-23, tested in `runtime/tests/test_rubric_cache_lru.py`); 12 suite runs are written in intake text (listed in section 5); its key leaves out untracked files (`runtime/rubric/gitutil.py::worktree_tree`), settled by owner-approved design row "Cache use" |
| ir-5 | Ready | intake.md "Read-only work in parallel" says "Start the next writer only after the current item is committed"; step 6 compares the whole `git status`, which breaks once the next writer is writing |
| ir-6 | Ready | Owner decisions 4 and 5 settle the existing-docs line and the agents' skill line; the seven checkpoints, testing-features' uncapped "confirm each test would fail" and testing-owasp's two scanner runs are in their procedures |
| ir-7 | Ready | No intake check runner exists (no `intake` in `runtime/rubric/cli.py::add_parser`, no `runtime/rubric/intake.py`); owner decision 1 settles placement and name; the restricted file is guarded by prose only (intake.md "Per item" 7) |
| ir-8 | Ready | The docs checks exist in the scorer (`::docs_check`, `::citations_check`, `::index_check`, `::pristine_check`, `::tells_check`, `::comment_only`) and the tools in `runtime/rubric/docgate.py`; doc coverage and glob breadth do not exist; owner answer 4 makes coverage shown only |
| ir-9 | Ready | `::diff_check` excuses only npm and `requirements-dev*.txt` entries, so `uv add --dev pytest-cov` fails `characterize-dont-fix`; `testing-setup.md` names no JUnit or coverage output |
| ir-10 | Ready | `::bug_tests_check`, `::evidence_check`, `::matrix_check` exist; `runtime/rubric/shuffle.py::check` gives the seeded random order; no `git check-ignore` check in code |
| ir-11 | Ready | No `procedures/tech-debt.md` and no `quality/` category; `testing-owasp.md` uses `gitleaks detect --log-opts="--all"` with no `--redact`, while `runtime/rubric/security.py::_secrets` uses `gitleaks git --redact` |
| ir-12 | Ready | `::commits_check`, `::rewrite_check`, `::diff_check` exist; `runtime/rubric/structure.py` measures lizard and jscpd on a change only, so a whole-tree entry is new; owner decision 5 folds intake's `<finish>` in |
| ir-13 | Ready | Anchor format exists (`plugin/references/review/anchors/*.md`, `**Status:** flag-only`); owner answers 1 and 2 settle one grader per check and dropping the second pass, whose text sits in nine places (section 5, Authorization); reworked for intake-rubric:A21 (owner decision 11): `scripts/eval_judgment_run.py` is fixed to C1-C12 and D1-D5, so ir-13 extends it |
| ir-14 | Ready | `CHECKS_VERSION = 22`; the scorer already imports `rubric` from source (`sys.path.insert` to `runtime/`, `from rubric import docs`), so it can import `rubric.intake`; no gate-integrity check exists |

Only Ready tickets enter the plan and the goal prompt.

## 1. Purpose

An intake goal run takes 149 to 259 minutes today (seven measured runs, Timekeeper the slowest). This spec aims to halve that by writing Phase 1 docs in dependency waves, starting the next agent while the session commits the last, and running the target's suite about 4 times instead of 12. It also replaces the stacked per-item self-checks with one check per phase, graded by code and by an agent that did not write the work, and adds `intake:tech-debt`, a measured baseline that the spec review's "no new duplication, complexity or vulnerabilities" checks compare against.

## 2. Scope

**In:**
- ir-1: the intake scorer credits each of several writers started in one message to its own item
- ir-2: Phase 1 in five waves (width cap 5); every writer reports `Tracker edits:` and `Restricted:` blocks with provisional ids `F-P<slot>-<n>`; the session assigns real ids at the end of each wave
- ir-3: session-only rules move into intake.md and access-control.md's owner sections move into their procedures, so agents read about 45 KB of shared rules instead of 48 to 64 KB (cap measured, at most 53,248 bytes); one shared code-reader fact pass before W1
- ir-4: one fresh-output rule in `rules.md`; the session's and the checks' suite runs go through `rubric cached` on committed HEAD; about 4 suite runs per goal run
- ir-5: the next writer starts once the last report is in; commits stage only the item's `Changed files:`; check suites and OWASP scanners start in the background
- ir-6: checkpoints batched per wave, seven turned into notes; no skill-redo loop; existing-docs is inventory and topic map; capped samples; testing-user-flows joins the testing batch
- ir-7: `rubric intake-check <name>`, the phase check runner, with the second-fail and hard-stop rules; check items in the checklist at the end of each phase
- ir-8: the docs check, with doc coverage shown and glob breadth gating
- ir-9: the harness check; `test:all` writes JUnit XML and coverage; Python dev groups excused
- ir-10: the tests and findings check
- ir-11: the `intake:tech-debt` item and `docs/quality/tech-debt.md`
- ir-12: the tech debt check, the final check, and `<finish>` in intake's goal prompt
- ir-13: one judgment grader per check, all flag-only; document-authorization's blind second pass removed; `scripts/eval_judgment_run.py` takes an item set and anchor folder, so it scores intake's items J1 to J15
- ir-14: the scorer imports the moved checks, gains gate-integrity, `CHECKS_VERSION` bump and rebaseline; EVAL.md and changelog entries

**Out:**
- Shrinking the writer's accuracy audit (waits until judgment item 1 passes its eval) and an incremental `docs-drift`: Proposed tracker changes.
- Parallel goal-run tickets in git worktrees: later, by the owner's order.
- Deleting the ticket guard and intake's ticket-marker rule: spec `guard-removal`.
- The spec commands' own skill reruns (`spec:review`, `spec:create`): unchanged (owner decision 5).
- The Timekeeper eval itself: run after this spec, by the brief's 12-step plan, against owner answer 5's bar.
- The gold sets for judgment items: built in the private `claude-skills-eval-results` repo by a separate subagent, never in this repo.

## 3. Success criteria

- Ten W1 writers started in one message each get credit for their own item in `skills-loaded` and `human-voice-pass`.
- The intake command and rules name five waves and their members, and require `Tracker edits:` from every writing item, with provisional ids that one grep finds.
- No intake agent is told to read more than the measured cap (at most 53,248 bytes) of shared reference files.
- The fresh-output rule appears once, in `rules.md`; every session or check suite run in intake text goes through `rubric cached --`; `<finish>` never reruns `test:all`.
- The command stages only the item's `Changed files:` and starts the next writer before the commit.
- Seven procedures have no attended checkpoint, no intake text asks to resume an agent to load a skill, and existing-docs writes an inventory and topic map only.
- `rubric intake-check <name>` returns 0 on pass, 1 on fail, 3 on a gating check not measured, 4 on a hard stop, and names the items to send back.
- The docs check fails a `path:line` citation, a whole-tree glob and a broken Mermaid block, shows coverage without failing on it, and reports a missing tool as not measured.
- The harness check passes `uv add --dev pytest-cov` and reuses its suite run at the same tree.
- The tests and findings check fails a skipped test naming no finding and an unexamined matrix cell.
- `intake:tech-debt` writes `docs/quality/tech-debt.md` with pinned tools run from outside the repo, a `measured:` line and counts only for security tools.
- The final check fails a commit with two `Intake:` trailers or a code change outside the allowed set; the intake goal run stops on the checklist alone.
- Each check starts one grader that is not the writer; document-authorization has no second pass.
- The scorer holds no copy of a check that lives in `runtime/rubric/intake.py`, and fails gate-integrity when a recorded verdict disagrees with the rerun.

## 4. Acceptance and flows

| AC | Criterion | Test |
|----|-----------|------|
| AC1 | Ten Agent calls in one assistant record, each brief naming one W1 procedure, give ten item windows; each agent's skill loads count for its own item | scripts/tests/test_eval_intake_waves.py::test_agents_started_in_one_message_each_get_their_own_item |
| AC2 | A W1 agent's human-voice call counts for its own item and not for another wave member | scripts/tests/test_eval_intake_waves.py::test_a_wave_writers_voice_pass_counts_only_for_its_item |
| AC3 | intake.md names waves W0 to W4 with exactly the brief's members, and a wave width cap of 5 | scripts/tests/test_intake_waves_text.py::test_intake_names_the_five_waves_and_their_members |
| AC4 | `rules.md` "The item report" requires `Tracker edits:` (or `Tracker edits: none`) from every writing item, with `Restricted:` blocks for security detail | scripts/tests/test_intake_waves_text.py::test_every_writer_reports_tracker_edits |
| AC5 | Provisional ids are `F-P<slot>-<n>` (`FP<slot>_<n>` in identifiers), and the one leftover check is `git grep -nE 'F-?P[0-9]{2}[-_][0-9]+'`; no F-901/931/961 range remains | scripts/tests/test_intake_waves_text.py::test_provisional_ids_and_their_leftover_check |
| AC6 | No intake text or writer agent file says one writing agent runs at a time | scripts/tests/test_intake_waves_text.py::test_no_one_writer_at_a_time_rule |
| AC7 | Merging three wave reports' tracker edits gives real ids in checklist order | stand-in: bash scripts/test-eval-intake.sh |
| AC8 | The shared reference files any intake brief tells an agent to read sum to at most the budget, set after the moves and the access-control.md split to the measured maximum rounded up to the next 1,024 bytes, and never above 53,248 (owner decision 12, raised 2026-12-11) | scripts/tests/test_intake_agent_context.py::test_shared_agent_context_fits_the_budget |
| AC9 | intake.md has the W1 fact-pass brief, given to every W1 writer | scripts/tests/test_intake_agent_context.py::test_w1_fact_pass_brief_exists |
| AC10 | The fresh-output rule appears once, in `rules.md`, and names a `rubric cached` hit on committed HEAD as fresh | scripts/tests/test_intake_suite_runs_text.py::test_fresh_rule_is_stated_once |
| AC11 | Every suite command the session or a check runs in intake text is wrapped in `rubric cached --` and captured with `2>&1`; writers' own runs are not | scripts/tests/test_intake_suite_runs_text.py::test_session_suite_runs_go_through_rubric_cached |
| AC12 | The goal prompt quotes `test-all.txt` from the final check and never reruns `test:all` | scripts/tests/test_intake_suite_runs_text.py::test_goal_prompt_never_reruns_test_all |
| AC13 | The next writer starts once the last report is in; the commit stages only the paths in that item's `Changed files:` and checks the staged list is a subset of them | scripts/tests/test_intake_overlap_text.py::test_next_writer_starts_before_the_commit |
| AC14 | Check suites start in the background, OWASP scanners start at the batch's start, and the final check's suite starts during create-system-description | scripts/tests/test_intake_overlap_text.py::test_background_work_is_named |
| AC15 | file-tree, glossary, integrations, analytics, user-flow, onboarding and existing-docs have no attended checkpoint, and checkpoints are batched once per wave | scripts/tests/test_intake_trims_text.py::test_seven_procedures_have_no_checkpoint |
| AC16 | No intake text or agent file asks to resume or rerun an agent to load a skill; agents report `<skill> not loaded: <reason>` | scripts/tests/test_intake_trims_text.py::test_no_skill_redo_loop |
| AC17 | existing-docs writes an inventory and topic map only, its checklist line says so, and the scorer no longer requires its accuracy audit | scripts/tests/test_intake_trims_text.py::test_existing_docs_is_inventory_only |
| AC18 | testing-features caps its would-fail check to a named sample; testing-owasp reruns scanners only on a lockfile or config change; testing-user-flows is in the batch | scripts/tests/test_intake_trims_text.py::test_procedure_trims |
| AC19 | A declined skill still passes `skills-loaded` | stand-in: bash scripts/test-eval-intake.sh |
| AC20 | A failing check exits 1 and prints `back to: intake:<cmd>` for the implicated item | runtime/tests/test_rubric_intake_gate.py::test_a_failed_check_sends_the_item_back |
| AC21 | A second failed verdict for the same check, read from the checklist's `Check:` notes, prints `blocked: intake:<cmd>` | runtime/tests/test_rubric_intake_gate.py::test_a_second_fail_blocks_the_implicated_item |
| AC22 | A red suite, a restricted findings file that is tracked, not ignored or in the branch's history, or a changed runtime dependency exits 4 | runtime/tests/test_rubric_intake_gate.py::test_hard_stops_exit_four |
| AC23 | The check refuses a dirty tree outside the checklist with exit 2 | runtime/tests/test_rubric_intake_gate.py::test_a_dirty_tree_is_refused |
| AC24 | A `path:line` citation, a `src/**` glob and a broken Mermaid block each fail the docs check; a clean fixture passes | runtime/tests/test_rubric_docs_gate.py::test_docs_check_fails_each_seeded_defect |
| AC25 | Doc coverage below 90% is shown with the unmatched files and never fails the docs check | runtime/tests/test_rubric_docs_gate.py::test_coverage_is_shown_never_gating |
| AC26 | A docs tool missing from PATH reports not measured | runtime/tests/test_rubric_docs_gate.py::test_missing_tool_is_not_measured |
| AC27 | `uv add --dev pytest-cov` passes `characterize-dont-fix`; a runtime dependency change fails it | runtime/tests/test_rubric_harness_gate.py::test_python_dev_group_is_excused |
| AC28 | A second harness check at the same tree reuses the suite run | runtime/tests/test_rubric_harness_gate.py::test_second_call_at_same_tree_is_a_cache_hit |
| AC29 | A skipped test naming no finding, or an unexamined matrix cell, fails the tests and findings check | runtime/tests/test_rubric_tests_gate.py::test_unnamed_skip_and_unexamined_cell_fail |
| AC30 | A security finding whose `What:` lacks `Reproduction: restricted file.` fails the tests and findings check | runtime/tests/test_rubric_tests_gate.py::test_security_finding_must_point_to_restricted_file |
| AC31 | The tech-debt procedure pins tool versions, runs them from outside the repo on committed HEAD, writes counts only for security tools, a `measured:` line and no `sources:` | scripts/tests/test_intake_tech_debt_text.py::test_tech_debt_procedure_rules |
| AC32 | testing-owasp's gitleaks example uses `--redact` and a report path outside the repo | scripts/tests/test_intake_tech_debt_text.py::test_gitleaks_example_redacts |
| AC33 | At the measured HEAD the tech debt check reruns only lizard and jscpd | runtime/tests/test_rubric_final_gate.py::test_tech_debt_check_reruns_cheap_tools_at_measured_head |
| AC34 | A commit with two `Intake:` trailers, or a code change outside the allowed set, fails the final check | runtime/tests/test_rubric_final_gate.py::test_final_check_fails_two_trailers_or_code_change |
| AC35 | Intake's goal prompt has `<finish>` and no `<done_when>`; the kickoff stops on the checklist alone, a blocked item needs no `BLOCKED:` line, and `human-voice: no changes` counts as the voice pass's evidence | scripts/tests/test_intake_finish_text.py::test_intake_goal_prompt_finishes_on_the_checklist |
| AC40 | `scripts/eval_judgment_run.py` scores intake items J1 to J15 from `plugin/references/intake/judgment/` when given that item set, and C1-C12 and D1-D5 stay the default | scripts/tests/test_eval_judgment_items.py::test_intake_item_set_is_scored |
| AC36 | Each check starts one grader that is not the writer; every intake anchor file has a flag-only status line; no intake text names a second pass | scripts/tests/test_intake_judgment_text.py::test_one_grader_per_check_and_no_second_pass |
| AC37 | No check body in `scripts/` duplicates one in `runtime/rubric/intake.py` | scripts/tests/test_eval_intake_imports.py::test_scorer_imports_the_moved_checks |
| AC38 | A recorded check verdict that disagrees with the rerun fails gate-integrity | scripts/tests/test_eval_intake_imports.py::test_gate_integrity_fails_on_disagreement |
| AC39 | The eval baseline is rerun under the new `CHECKS_VERSION` | stand-in: make eval-baseline EVAL=evals/intake |

**Names the user meets**

| Name | Where the user meets it |
|------|-------------------------|
| `rubric intake-check <name>` | intake.md, the check items, the goal prompt |
| `hard stop: <reason>` | `rubric intake-check` output (exit 4); the goal run's `<stops>` |
| `back to: intake:<cmd>` | `rubric intake-check` output |
| `blocked: intake:<cmd>` | `rubric intake-check` output |
| `check <name>:` | `rubric intake-check` output: passed, failed, flagged or hard stop, then `at <short sha>` |
| `check:<name>` | `docs/intake-checklist.md` items |
| `Check:` | `docs/intake-checklist.md` notes |
| `intake:tech-debt` | the checklist |
| `docs/quality/tech-debt.md` | the docs index |
| `Tracker edits:` | every writer's item report |
| `Restricted:` | every writer's item report |
| `F-P<slot>-<n>` | every writer's item report |
| `<skill> not loaded: <reason>` | item reports, checklist notes |
| `<finish>` | `docs/intake-goal-prompt.md` |

**Flows**

| Flow | Steps | AC |
|------|-------|----|
| Phase 1 in waves | W0 existing-docs; fact pass; W1 writers in one message (cap 5); session reviews and commits each as its report lands while the next starts; ids assigned at wave end; W2, W3, W4; `check:docs` | AC1 to AC9, AC13, AC24 to AC26 |
| A check fails | `rubric intake-check` exits 1, `back to:` item reruns; second fail prints `blocked:`, the session writes `BLOCKED:` and an Open questions row, the run goes on | AC20, AC21 |
| A hard stop | exit 4, the goal run stops with `BLOCKED:` naming it | AC22 |
| End of a goal run | `check:final` runs `test:all` once into `test-all.txt`; the run stops when every item through `check:final` is checked or BLOCKED | AC12, AC34, AC35 |

## 5. Design

| Area | Decision |
|------|----------|
| Waves | W0 existing-docs; W1 document-codebase, file-tree, data-model, integrations, api, glossary, security, user-flow, config, analytics; W2 user-model, features; W3 authorization; W4 create-onboarding. Width cap 5 writers at once, tunable after the eval (brief, risk 1) |
| Tracker edits | Every writer reports `Tracker edits:` (`New:`, `Row:`, `Replace:`/`With:` pairs, `Restricted:`), with provisional ids; only the session writes the tracker and the restricted file, at the end of each wave (security reader: direct appends would race) |
| Check runner | `rubric intake-check <name>` in a new `runtime/rubric/intake.py`, registered in `cli.py::add_parser`, standard library only. Read-only: it prints the verdict, `back to:` and `blocked:` lines; the session writes the `Check:` note, `BLOCKED:` and the Open questions row (architecture reader: no store for a fail count; `block.py` writes spec plans, not checklists). Second fail counted from the checklist's `Check: <name> failed` notes |
| Exit codes | 0 passed, 1 failed, 2 usage (unknown check, dirty tree outside the checklist, no start SHA), 3 a gating check not measured (`result.py::overall`), 4 hard stop (new; takes precedence) |
| Check items | No `intake:` token, so the scorer's item checks skip them; each commit carries `Intake: check:<name>`; placed after the last item each grades (owner decision 1) |
| Cache use | Only the session and the checks run suites through `rubric cached`, always on committed HEAD (checks refuse a dirty tree). Writers run their own new tests directly: `worktree_tree` leaves untracked files out of the key, so a writer's run would replay an older tree. Doc checks never go through the cache: `code_key` leaves out `docs/` and `*.md` |
| Fresh output | One rule in `rules.md`: a `rubric cached` hit on committed HEAD is fresh; capture `2>&1` and quote the `reused a run from` line; `--no-cache` after a change the key does not see (`.env`, ports, a Markdown fixture) |
| Suite runs | About 4: harness, tests and findings, final, plus document-codebase's baseline. Today's 12: document-codebase twice, its boundary run, testing-setup and its boundary run, the batch run and its boundary run, testing-user-flows, the end-of-run run, `<done_when>` 3, the `test-all.txt` capture, the `<done_when>` rerun |
| Staging | `git add -- <Changed files:>`, never `-A`, `.` or `-f`; the restricted path dropped; `git diff --cached --name-only` must be a subset of the item's list; a path in two writers' lists or in none falls back to serial |
| Agent context | Session-only parts of `rules.md` and `findings.md` move into intake.md (`severity.md` is all agent guidance and stays); each owner section of `access-control.md` moves into the procedure that owns it; budget set after measuring, at most 53,248 bytes (owner decision 12, raised from 46,080 on 2026-12-11; 24,576 was out of reach: `severity.md` plus `access-control.md` alone are 29,180) |
| Docs check | Moved checks (docs-pristine with the 12-word repeated-sentence rule, symbol-citations, docs-with-audit, docs-index, human-voice-tells, document-codebase comment-only) plus `docgate.py`'s lychee, markdownlint-cli2 and mmdc on the intake docs (not `checks.py::DOCS`, which compares against a spec base); doc coverage shown (owner answer 4); glob breadth gating |
| Harness check | `test:all` writes JUnit XML and coverage where the runner has it; manifest excuses gain Python dev groups (`pyproject.toml`, `uv.lock`, `poetry.lock`) for the JUnit reporter and coverage plugin only |
| Tests and findings check | bug-tests-cite-findings, findings-evidence, access-matrix, restricted file ignored, security `What:` ends `Reproduction: restricted file.`, opt-in seeded random order (`shuffle.py::check`). `reported-counts` stays in the scorer: it reads transcripts, which a goal run is denied |
| Tech debt | New procedure; lizard, jscpd, the project's linter and type checker, semgrep, coverage; pinned, run from outside the repo on committed HEAD (a `prepared_head` worktree), raw output in a deleted temp folder; counts only for security tools; a whole-tree entry beside `structure.py`'s change-only checks; the gitleaks history count reuses `security.py::_secrets`' redaction |
| Final check and finish | One `Intake:` trailer per commit, a commit per checked item, no history rewrite, diff within the allowed set, system description citations and diagrams; runs `test:all` once into `test-all.txt` outside the repo. Intake's goal prompt moves to `<finish>` as the spec template did (owner decision 5) |
| Judgment | One grader agent per check scores that check's items (owner answer 1); the verifier on a sample for item 10; anchors under `plugin/references/intake/judgment/`, all flag-only, never quoting a gold row; the grader brief gets no restricted file and cites finding ids and `path::symbol` only |
| Authorization | Blind second pass removed from `document-authorization.md`, `access-control.md`, `rules.md`, intake.md, `goal-prompt.md`, the shell tests and the workflow page (owner answer 2); restore before release if the Timekeeper eval finds fewer authorization gold rows |
| Eval | Scorer imports `rubric.intake`'s checks and maps `Result` to its check dicts; gate-integrity reruns each check at the recorded SHA; new items optional for old checklists; `CHECKS_VERSION` 23; transcripts, bundles and full gold never go into the results repo (pilot findings stay local) |
| Archives | Every runtime ticket rebuilds and commits both `plugin/runtime/rubric.pyz` and `guard.pyz` (`guard.pyz` bundles `rubric`; `make guard-check`) |

**Owner decisions 2026-12-11**

1. One grader agent per check, plus the verifier on a sample for item 10.
2. Drop document-authorization's blind second pass; restore before release if the eval finds fewer authorization gold rows.
3. Provisional ids `F-P<slot>-<n>`, identifier form `FP<slot>_<n>`, leftover check `git grep -nE 'F-?P[0-9]{2}[-_][0-9]+'`.
4. Doc coverage 90% shown, never gating, until the eval measures it; glob breadth gating.
5. Eval bar: every procedure check the old run passes, gold rows no fewer than the old run's minus one, wall time at most 60% of the old run's.
6. Check items at the end of each phase, named `check:<name>`, command `rubric intake-check <name>`.
7. Leftover regex widened to the identifier form (refines decision 3).
8. existing-docs' template checklist line is reworded; the never-reword rule binds a run's own checklist, not the template.
9. The skill line changes in intake text; all nine agent files get a neutral line ("say `<skill> not loaded: <reason>`; the command decides what follows"); spec commands keep their reruns.
10. Intake's goal prompt moves to `<finish>` in ir-12, carrying the two lessons of the unmerged commit 12a04c7: a blocked item needs no `BLOCKED:` line, and `human-voice: no changes` is the voice pass's evidence.
11. Assumption intake-rubric:A21 conflicts: ir-13 extends `scripts/eval_judgment_run.py` with an item set and anchor folder argument instead of only reusing it.
12. ir-3: the 24,576-byte budget is out of reach; besides moving the session-only parts, each owner section of `access-control.md` moves into the procedure that owns it, and the cap is the measured maximum rounded up to the next 1,024 bytes, never above 46,080. Raised to 53,248 on 2026-12-11: the planned moves measured 52,408.

## 6. Reuse

- Check plumbing: `runtime/rubric/result.py::Check`, `::Result`, `::Context`, `::lookup`, `::missing`, `::run_all`, `::overall`; `runtime/rubric/cli.py::_print_check`.
- Cache: `runtime/rubric/gitutil.py::kept`, `::code_key`, `::worktree_tree`, `::prepared_head`; `cli.py::cmd_cached`.
- Docs: `runtime/rubric/docs.py::check`, `::frontmatter`, `::related`, `::sources`, `::citations`; `runtime/rubric/docgate.py::_lychee`, `::_lint`, `::_mermaid`.
- Tests: `runtime/rubric/junit.py::read`, `::suite_run`; `runtime/rubric/shuffle.py::check`.
- Tools: `runtime/rubric/structure.py::LIZARD`, `::JSCPD`; `runtime/rubric/security.py::GITLEAKS`, `::_secrets`, `::_scratch`.
- Scorer checks moved, not rewritten: `scripts/eval_intake_run.py::docs_check`, `::citations_check`, `::index_check`, `::pristine_check`, `::tells_check`, `::diff_check`, `::comment_only`, `::package_json_ok`, `::lockfile_ok`, `::bug_tests_check`, `::evidence_check`, `::matrix_check`, `::commits_check`, `::rewrite_check`.
- Batch mechanics to generalise: intake.md "Parallel testing writers" steps 2 to 6.
- Anchors: `plugin/references/review/anchors/c01.md`, `scripts/tests/test_review_anchors.py`; `scripts/eval_judgment_run.py`, extended by ir-13 to take an item set and anchor folder (it is fixed to C1-C12 and D1-D5 today).
- Tests: `runtime/tests/conftest.py::GitRepo`, `::rubric_cli`; the `scripts/test-eval-intake.sh` helpers; `scripts/tests/test_goal_verify_once_text.py` as the text-test pattern.

## 7. Debt in scope

- The one-writer rule in about eight places, already contradicted by the testing batch: ir-2.
- The fresh-output rule in at least six places: ir-4.
- `::pristine_check` duplicates `rubric/docs.py::check` with different symbol matching: ir-8.
- `testing-owasp.md`'s deprecated `gitleaks detect`: ir-11.
- `characterize-dont-fix` ignores Python dev groups: ir-9.
- The orphaned `CHECKS_VERSION` comment in the scorer: ir-14.
- `scripts/test-plugin-tree.sh`, `test-command-rules.sh` and `test-severity-rules.sh` pin today's wording: each ticket updates the lines its text changes.
- `docs/workflow/intake-*.md`, `docs/INTAKE.md`, `docs/WORKFLOW_COMMANDS.md` and `evals/intake/EVAL.md` mirror the procedures: each ticket updates its pages (the plan's `Docs:` lines).

## 8. Risks

| Risk | Likelihood | Impact | Covered by |
|------|-----------|--------|------------|
| Five writers at once hit rate limits and the run gets slower | Medium | Medium | ir-2 width cap; the eval measures it |
| Two W1 docs contradict each other | Medium | Medium | Cross-doc corrections at wave end; docs check repeated-sentence rule |
| A commit picks up the next writer's half-written files | High | High | ir-5 staged-subset check, explicit paths |
| Restricted detail races between parallel writers or leaks into git, the cache or the results repo | Medium | High | ir-2 `Restricted:` blocks, ir-7 hard stop with history check, ir-10 `What:` check, ir-14 transcripts stay local |
| A cached run replays an older tree | Medium | High | Design row "Cache use": committed HEAD only, writers uncached |
| The scorer misreads overlapping windows | High | Medium | ir-1 lands first |
| Dropping the authorization second pass loses accuracy | Medium | Medium | Owner answer 2; eval counts authorization gold rows apart |
| Splitting `access-control.md` drops a rule an agent needs | Medium | Medium | ir-3 moves sections whole into their owning procedure, never trims; the shell suites pin the moved strings |
| Every runtime ticket leaves the archives stale | High | Low | Design row "Archives"; `make guard-check` in every ticket's check |
| `rubric-tools` absent on a fresh machine fails the runtime tests | Low | Low | `make guard-test` installs them |

## 9. Linked tickets

Tracker group: none (local tickets from the plan brief of 2026-12-11).

- ir-1: The scorer credits writers started in one message to their own items
- ir-2: Phase 1 in waves, tracker edits from every writer
- ir-3: Lean agent context and one shared fact pass
- ir-4: One suite rule, `rubric cached` for the session and checks, fewer runs
- ir-5: Overlap and background work
- ir-6: Checkpoints, skill line and procedure trims
- ir-7: The check runner, `rubric intake-check`
- ir-8: Docs check
- ir-9: Harness check
- ir-10: Tests and findings check
- ir-11: `intake:tech-debt`
- ir-12: Tech debt check, final check and `<finish>`
- ir-13: Judgment, one grader per check; second pass removed
- ir-14: Eval and changelog

## Completion report

**Result:** every ticket Done (ir-1 to ir-14 and fix tickets intake-rubric-rv-1 to rv-7), none Blocked. The review passed at round 2 (`review/result.md`); the owner refined and accepted on 2026-12-11.

**Per ticket.** The goal run delivered the fourteen planned tickets: ir-1 (the scorer credits writers started in one message to their own items), ir-2 (Phase 1 in five waves, `Tracker edits:` from every writer, provisional `F-P<slot>-<n>` ids), ir-4 (one fresh-output rule, session and check suites through `rubric cached`), ir-5 (the next writer starts before the commit, background suites and scanners), ir-6 (seven procedures lose their checkpoint, no skill-redo loop, procedure trims), ir-3 (lean agent context under a 53,248-byte budget and one shared W1 fact pass), ir-7 (`rubric intake-check` and its hard stops), ir-8 (docs check), ir-9 (harness check), ir-10 (tests and findings check), ir-11 (`intake:tech-debt`), ir-12 (tech debt and final checks, `<finish>` in intake's goal prompt), ir-13 (one grader per check, the second pass removed, intake items in the judgment scorer) and ir-14 (the scorer imports the moved checks, gate-integrity). The review added seven fix tickets:

- rv-1, rv-2: the clone and the functions over CCN 15 in `runtime/rubric/intake.py`.
- rv-3: changed-line coverage, with the intake check scenarios run in-process.
- rv-4: duplication leaves out committed `review/check.json` files (Proposed change 7).
- rv-5: gate-integrity fails a `Check:` note whose SHA does not resolve, where it used to crash (Proposed change 8).
- rv-6: no hard stop on dev-only manifests (Proposed change 9, assumption R1, accepted).
- rv-7: changed-line coverage leaves out tool config files.

**Deviations.** ir-3 was blocked mid-run at 52,408 bytes against the 46,080 cap; the owner raised the cap to 53,248 (owner decision 12) and the saved patch was applied as is. The review grades only this spec's commits (`--base a884002`), as rubric-review-flow's did. rv-6's control test `test_a_runtime_dependency_still_hard_stops` is left out of the red check with the owner's ruling (`review/result.md`). The overview's names table was split to one name per cell, by the owner's ruling, so `doc-user-names` could read it; the verdict line and command names there now match the docs.

**Debt paid:** the scorer's copies of the intake checks (they now live in `runtime/rubric/intake.py`), the attended checkpoints and skill-redo loop that slowed intake, intake's second judgment pass, and the duplication and coverage false positives rv-4 and rv-7 removed.

**Debt found, and follow-ups** (the plan's Proposed tracker changes): 1, shrink the writer's accuracy audit once J1 passes its eval; 2, incremental `docs-drift`; 3, parallel goal-run tickets; 4, remove the `claude-skills-goal-fix` worktree and its branch; 5, a `poetry.lock` case for the harness excuse; 6, who tests findings no testing item covers now that testing-user-flows writes in the batch; 10, `rubric cached` replays a stale result after a markdown-only edit; 11, `doc-user-names` reads a whole cell as one name; 12, gate-integrity reruns a check without suite output; 13, `rubric intake-check` runs the suite before refusing a dirty tree; 14, the harness excuses `pytest-cov` but not `pytest`. Also found: `rubric spec-status` counts the `## Left out of red` table's rows as Blocked rows (`runtime/rubric/specstatus.py::review_gate`), so this spec shows `blocked 2` under a passed result. AC39 (the intake eval baseline under the new `CHECKS_VERSION`) is the owner's, run after the spec. Judgment items, all flag-only: code C8 0, C1, C2, C5, C7, C9, C10 1, the rest 2; docs D3 0, D1, D2, D5 1, D4 2.

**Docs at completion.** `guard docs-affected --base a884002` listed six docs as pending. `docs/architecture/data-model.md` now cites `runtime/rubric/gitutil.py::cached_run`, where the `rubric cached` run moved, and says `rubric intake-check` shares its entries. `docs/README.md`'s API reference line counts rubric's nine operations (OP-043 and OP-044 added). The other five need no change: `security/security.md` (rv-7 only filters tool config files out of the unmatched list; coverage still runs `_measure` in a plain worktree at HEAD, and `duplication_check` still deletes its folder), and `architecture/file-tree.md`, `domain/user-model.md`, `flows/user-flow.md` and `operations/analytics-events.md` (pending only through `related:`). The new `workflow/intake-tech-debt.md` is covered by the index's line for the pages under `workflow/`. The system description was folded in its own commit (sections 2 to 6 and 8).
