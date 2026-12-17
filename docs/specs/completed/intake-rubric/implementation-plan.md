# Intake rubric implementation plan

**Spec:** intake-rubric
**Status:** Draft, waiting for owner approval

## Summary

| Metric | Value |
|--------|-------|
| **Tickets** | 14 |
| **Branch** | `spec/intake-rubric` |
| **Verification** | `make guard-check`, `make validate`, `python3 plugin/runtime/rubric.pyz cached -- make guard-test`, `python3 plugin/runtime/rubric.pyz cached -- make scripts-test`, the `scripts/test-*.sh` loop from `.claude/workflow-config.json` `verify` |

Commands used below:

- **scripts test:** `cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/<file>.py -q -p no:cacheprovider`
- **runtime test:** `cd runtime && PATH="$HOME/.cache/rubric-tools/bin:$PATH" uv run --no-project --with pytest python -m pytest tests/<file>.py -q -p no:cacheprovider`. Tests that call `conftest.py::rubric_cli` run the built `plugin/runtime/rubric.pyz`, so run `make guard` before GREEN.

Conventions settled at planning, binding on every ticket:

- **Start SHA:** the last commit touching `docs/intake-goal-prompt.md` (`git log -1 --format=%H -- docs/intake-goal-prompt.md`), the same commit the scorer's `--start` names.
- **Suite command for a check:** the argv after `--` when given; else `npm run --silent test:all` when `package.json` has a `test:all` script; else the suite is not measured.
- **Check output:** `_print_check` record lines, then `check <name>: <passed|failed|flagged|hard stop> at <short sha>`, then `back to: intake:<cmd>`, `blocked: intake:<cmd>` and `hard stop: <reason>` lines as they apply.
- **Check notes:** under each `- [ ] \`check:<name>\`` item the session writes `  Check: <name> <passed|failed> at <short sha>`; the second-fail rule and gate-integrity read these lines.
- **Every runtime ticket** rebuilds and commits both `plugin/runtime/rubric.pyz` and `plugin/runtime/guard.pyz` (`make guard`, then `make guard-check`).
- **Each ticket updates the shell-suite lines its own text change breaks** (`scripts/test-plugin-tree.sh`, `scripts/test-command-rules.sh`, `scripts/test-severity-rules.sh`), and only those.

---

## Completion Status

| Ticket | Status | Completed Date | Notes |
|--------|--------|----------------|-------|
| ir-1 | Done | 2026-12-11 | RED `scripts test tests/test_eval_intake_waves.py` exit 1 (2 of 2 failed; controls: none); GREEN same exit 0; none |
| ir-2 | Done | 2026-12-11 | RED `scripts test tests/test_intake_waves_text.py` exit 1 (4 of 4 failed; controls: none); GREEN same exit 0; none |
| ir-4 | Done | 2026-12-11 | RED `scripts test tests/test_intake_suite_runs_text.py` exit 1 (3 of 3 failed; controls: none); GREEN same exit 0; fixed ir-2's missing period in document-codebase |
| ir-5 | Done | 2026-12-11 | RED `scripts test tests/test_intake_overlap_text.py` exit 1 (2 of 2 failed; controls: none); GREEN same exit 0; none |
| ir-6 | Done | 2026-12-11 | RED `scripts test tests/test_intake_trims_text.py` exit 1 (4 of 4 failed; controls: none); GREEN same exit 0; RED test fixed: "stays serial" lookup errored, not asserted |
| ir-3 | Done | 2026-12-11 | RED `scripts test tests/test_intake_agent_context.py` exit 1 (2 of 2 failed; controls: none); GREEN same exit 0; BUDGET 53,248, measured max 52,733 (11 procedures tie); patch conflicts resolved to later text |
| ir-7 | Done | 2026-12-11 | RED `runtime test tests/test_rubric_intake_gate.py` exit 1 (4 of 4 failed; controls: none); GREEN same exit 0; fixture gained `.gitignore` for `__pycache__/` |
| ir-8 | Done | 2026-12-11 | RED `runtime test tests/test_rubric_docs_gate.py` exit 1 (3 of 3 failed; controls: none); GREEN same exit 0; ir-7 fixture now a valid minimal intake |
| ir-9 | Done | 2026-12-11 | RED `runtime test tests/test_rubric_harness_gate.py` exit 1 (2 of 2 failed; controls: none); GREEN same exit 0; Python manifests also join the ir-7 hard stop |
| ir-10 | Done | 2026-12-11 | RED `runtime test tests/test_rubric_tests_gate.py` exit 1 (2 of 2 failed; controls: none); GREEN same exit 0; code drafted before RED was set aside, then reapplied |
| ir-11 | Done | 2026-12-11 | RED `scripts test tests/test_intake_tech_debt_text.py` exit 1 (2 of 2 failed; controls: none); GREEN same exit 0; none |
| ir-12 | Done | 2026-12-11 | RED runtime `tests/test_rubric_final_gate.py` exit 1, scripts `tests/test_intake_finish_text.py` exit 1 (3 of 3 failed; controls: none); GREEN both exit 0; ir-11 test reads next intake item |
| ir-13 | Done | 2026-12-11 | RED scripts `test_intake_judgment_text.py`, `test_eval_judgment_items.py` exit 1 (2 of 2 failed; controls: none); GREEN exit 0; none |
| intake-rubric-rv-1 | Done | 2026-12-11 | refactor: suite green before (3393aae) and after; jscpd 0 clones in intake.py; none |
| intake-rubric-rv-2 | Done | 2026-12-11 | refactor: suite and test-eval-intake.sh (214) green before and after; lizard: none over CCN 15; none |
| intake-rubric-rv-3 | Done | 2026-12-11 | RED review's changed-line-coverage failed at 3393aae; GREEN new tests exit 0, diff-cover on the tree: intake.py 80.0%, others above; none |
| ir-14 | Done | 2026-12-11 | RED `scripts test tests/test_eval_intake_imports.py` exit 1 (2 of 2 failed; controls: none); GREEN same exit 0; rewrite_check gained snapshot/windows args; AC39 rebaseline is the owner's |
| intake-rubric-rv-4 | Done | 2026-12-11 | RED `runtime test tests/test_rubric_structure.py -k committed_review_check_json` exit 1 (1 of 1 failed; controls: none); GREEN `runtime test tests/test_rubric_structure.py` exit 0; none |
| intake-rubric-rv-5 | Done | 2026-12-11 | RED `scripts test tests/test_eval_intake_adapters.py -k does_not_resolve` exit 1 (1 of 1 failed, CalledProcessError; controls: none); GREEN `scripts test tests/test_eval_intake_adapters.py` exit 0; none |
| intake-rubric-rv-6 | Done | 2026-12-11 | RED `runtime test tests/test_rubric_harness_gate.py -k "dev_only or still_hard"` exit 1 (1 of 2 failed; controls: test_a_runtime_dependency_still_hard_stops); GREEN `runtime test tests/test_rubric_harness_gate.py` exit 0; pyproject_ok also fixed, assumption R1 |
| intake-rubric-rv-7 | Done | 2026-12-11 | RED `runtime test tests/test_rubric_coverage.py -k tool_config_file` exit 1 (1 of 1 failed; controls: none); GREEN `runtime test tests/test_rubric_coverage.py` exit 0; external-integrations.md diff-cover row updated |

`ticket:complete` updates a row and commits it with the ticket, so the table holds no SHAs; `git log --grep "Ticket: <ID>"` finds the commit. Notes are one line: the RED and GREEN commands with their exit codes, the RED count with its controls (RED tests that passed) named, and any deviation in ten words or fewer. `rubric block` writes Blocked rows and commits each one on its own.

---

## Execution Order

| # | Ticket | Summary | Risk | Dependencies |
|---|--------|---------|------|--------------|
| 1 | ir-1 | Scorer gives each Agent call in one record its own item window | Medium | None |
| 2 | ir-2 | Phase 1 in five waves; `Tracker edits:` from every writer; `F-P<slot>-<n>` ids | High | ir-1 |
| 3 | ir-4 | One fresh-output rule; session and check suites through `rubric cached` | Medium | ir-2 |
| 4 | ir-5 | Next writer before the commit; explicit staging; background suites and scanners | High | ir-2, ir-4 |
| 5 | ir-6 | Checkpoints per wave; no skill-redo loop; existing-docs inventory; trims | Medium | ir-2, ir-5 |
| 6 | ir-3 | Session-only rules into intake.md; access-control.md split; byte cap; W1 fact pass | Medium | ir-2, ir-4, ir-6 |
| 7 | ir-7 | `rubric intake-check` runner, hard stops, check items | High | ir-2, ir-4 |
| 8 | ir-8 | Docs check | Medium | ir-6, ir-7 |
| 9 | ir-9 | Harness check, Python dev-group excuses | Medium | ir-4, ir-7 |
| 10 | ir-10 | Tests and findings check | Medium | ir-2, ir-7 |
| 11 | ir-11 | `intake:tech-debt` procedure | Medium | ir-6, ir-7 |
| 12 | ir-12 | Tech debt check, final check, `<finish>` | High | ir-4, ir-7, ir-9, ir-11 |
| 13 | ir-13 | One grader per check, J1 to J15 anchors, second pass removed, scorer item sets | Medium | ir-8, ir-9, ir-10, ir-12 |
| 14 | ir-14 | Scorer imports the moved checks, gate-integrity, `CHECKS_VERSION` 23 | High | ir-8, ir-9, ir-10, ir-11, ir-12, ir-13 |
| 15 | intake-rubric-rv-1 | Review fix: the clone in `runtime/rubric/intake.py` | Low | ir-14 |
| 16 | intake-rubric-rv-2 | Review fix: functions over CCN 15 | Medium | intake-rubric-rv-1 |
| 17 | intake-rubric-rv-3 | Review fix: changed-line coverage | Medium | intake-rubric-rv-2 |
| 18 | ir-3 | Rerun with the AC8 cap at 53,248 (owner, 2026-12-11) | Medium | ir-2, ir-4, ir-6 |
| 19 | intake-rubric-rv-4 | Review fix: duplication leaves out committed `review/check.json` | Low | intake-rubric-rv-3 |
| 20 | intake-rubric-rv-5 | Review fix: gate-integrity on a SHA that does not resolve | Low | intake-rubric-rv-3 |
| 21 | intake-rubric-rv-6 | Review fix: no hard stop on dev-only manifests | Medium | intake-rubric-rv-3 |
| 22 | intake-rubric-rv-7 | Review fix: changed-line coverage leaves out files no suite measures | Medium | intake-rubric-rv-3 |

---

## Tickets

### ir-1: the scorer credits writers started in one message to their own items

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** evals/intake/EVAL.md (`skills-loaded` and `human-voice-pass` rows); check docs/domain/features.md (eval paragraph)
**Depends on:** none
**Type:** test
**Files:** scripts/eval_intake_run.py, scripts/tests/test_eval_intake_waves.py, scripts/test-eval-intake.sh, evals/intake/EVAL.md
**Allow:** none
**Allow break:** none

Today `scripts/eval_intake_run.py::timeline` loops over `::item_opens` per record, so every item opened in the same assistant record but the last gets a zero-length window `(t, t)`, and `::skills_check` then credits a sibling's load (clamped to `t` by `::placed`) to every zero-length sibling. Fix both:

- `::timeline`: when one record opens several items, open all of them at `t` and end them all at the next opening record (or the session's last record). No window has zero length.
- `::skills_check`: a load tagged with an item counts for naming item `c` only when its item is `c`, or when it was placed before `c`'s first window starts. Main-session loads (`item is None`) keep the time rule.
- `::voice_check` already filters by `item == cmd`; leave it unchanged. AC2's RED comes from the zero-length windows; the rest of it pins today's behaviour.
- Reuse `::placed`, `::item_opens`, `::agent_briefs`, `::item_reports` unchanged. No `CHECKS_VERSION` bump here (ir-14 takes it to 23).
- Update the EVAL.md `skills-loaded` sentence: agents started in one message each own their item and share one window.

**RED:** new `scripts/tests/test_eval_intake_waves.py`, built in `tmp_path` the way the `t_agent`/`s_user`/`s_load` helpers of `scripts/test-eval-intake.sh` build transcripts: one assistant record holding ten Agent `tool_use`s, each brief naming one W1 procedure path, ten tool results with `toolUseResult.agentId` and ten `agent-<id>.jsonl` files. `test_agents_started_in_one_message_each_get_their_own_item` asserts ten windows with `start < end` and that a skill named only by item k, loaded only by sibling j's agent, fails `skills-loaded` naming item k; `test_a_wave_writers_voice_pass_counts_only_for_its_item` asserts a W1 agent's human-voice call counts for its own item only. Run: the scripts test command with `tests/test_eval_intake_waves.py`.
**RED files:** scripts/tests/test_eval_intake_waves.py
**Proved:** failed 2 of 2 before, passed 2 of 2 with a throwaway implementation (AC2 fails only on its zero-length-window precondition; its voice attribution already holds, so it guards the new windows)

**Acceptance criteria:**
- [ ] AC1
- [ ] AC2
- [ ] Every v9 and v16 case in `scripts/test-eval-intake.sh` still passes.

---

### ir-2: Phase 1 in five waves, tracker edits from every writer

**Skill:** fullstack-dev-skills:prompt-engineer, fullstack-dev-skills:python-pro
**Docs:** docs/INTAKE.md (findings-tracker row, "Running it by hand" step 3 and step 5, "Running it as a goal"), docs/workflow/intake-phase.md ("Command": one-writer and "one exception" sentences), docs/workflow/intake-capture-behavior.md, docs/WORKFLOW_COMMANDS.md ("Intake" and "Agents" paragraphs), evals/intake/EVAL.md (`findings-tracker` row, `scripts/test-eval-intake.sh` sentence); check docs/workflow/intake-testing-owasp.md, docs/workflow/intake-testing-user-flows.md
**Depends on:** ir-1
**Type:** test
**Files:** plugin/commands/intake.md, plugin/references/intake/rules.md, plugin/references/intake/findings.md, plugin/references/intake/checklist.md, plugin/references/intake/goal-prompt.md, plugin/references/intake/procedures/document-*.md, plugin/references/intake/procedures/testing-features.md, plugin/references/intake/procedures/testing-authorization.md, plugin/references/intake/procedures/testing-owasp.md, plugin/agents/doc-writer.md, plugin/agents/test-writer.md, plugin/agents/security-prober.md, plugin/agents/architect.md, plugin/README.md, scripts/tests/test_intake_waves_text.py, scripts/test-plugin-tree.sh, scripts/test-command-rules.sh, scripts/test-eval-intake.sh, docs/INTAKE.md, docs/workflow/intake-phase.md, docs/workflow/intake-capture-behavior.md, docs/WORKFLOW_COMMANDS.md, evals/intake/EVAL.md
**Allow:** none
**Allow break:** none

- intake.md: a `### Waves` section with one list item per wave, each starting with its name (`- W0: ...`): W0 existing-docs; W1 document-codebase, document-file-tree, document-data-model, document-integrations, document-api, document-glossary, document-security, document-user-flow, document-config, document-analytics; W2 document-user-model, document-features; W3 document-authorization; W4 create-onboarding; "wave width cap of 5". Generalise "Parallel testing writers" steps 2 to 6 into the per-wave mechanics (batch lines, fall back to serial, ids assigned at wave end in checklist order, commit each item); the testing batch uses the same mechanics.
- Provisional ids: `F-P<slot>-<n>` in text and `FP<slot>_<n>` in identifiers, where `<slot>` is the item's two-digit 1-based position among the template checklist's `- [` lines and `<n>` counts from 1 in report order; the one leftover check is `git grep -nE 'F-?P[0-9]{2}[-_][0-9]+'`. Remove F-901, F-931, F-961, `F901` and `F-?9[0-9]{2}` from all intake text.
- rules.md "The item report": the template gains `Tracker edits:` after `Checks:`; every writing item reports it, `Tracker edits: none` when empty, with `New:`, `Row:`, `Replace:`/`With:` pairs and `Restricted:` blocks for security detail. Drop "In the parallel testing batch, a `Tracker edits:` section follows".
- Only the session writes the tracker and the restricted file, at wave end: rewrite findings.md "Who writes what" and "Security detail stays out of git" ("Whoever appends the finding..."), the procedures' "append ... with the next id" steps (document-codebase, -security, -api, -config, -data-model, -features, -user-model, -authorization) and the three testing procedures' "In a parallel batch" paragraph.
- Remove every one-writer rule: intake.md "Per item" 5, "Read-only work in parallel" ("Writers run one at a time"), "Rules" bullet 1; rules.md "Agents and commits" bullet 1 and "In a goal run"; goal-prompt.md `<context_hygiene>`; the four writer agents' "Another writing agent never runs at the same time as you" line and their restricted-file bullets (every agent reports `Restricted:` blocks); plugin/README.md line 30. The sentence "Start the next writer only after the current item is committed" belongs to ir-5; leave it.
- checklist.md "Rules for working it": the in-order row names the waves.
- Add a `scripts/test-eval-intake.sh` case for AC7: a tracker whose ids were merged from three reports in checklist order scores `findings-tracker`.

**RED:** new `scripts/tests/test_intake_waves_text.py` (pattern: `scripts/tests/test_goal_verify_once_text.py`): `test_intake_names_the_five_waves_and_their_members` (one list item or table row per wave starting `W<n>`, members exact, no W5, "width cap of 5"), `test_every_writer_reports_tracker_edits` (template line after `Checks:`, `Tracker edits: none`, `Restricted:`, old batch-only sentence gone), `test_provisional_ids_and_their_leftover_check` (`F-P<slot>-<n>`, `FP<slot>_<n>` and the grep in intake.md; no old range in intake.md, rules.md, findings.md, goal-prompt.md or the four agents), `test_no_one_writer_at_a_time_rule` (no "one writing agent runs at a time", "never runs at the same time", or writer/agent within 40 characters of "one at a time" in those files). Run: the scripts test command with `tests/test_intake_waves_text.py`.
**RED files:** scripts/tests/test_intake_waves_text.py
**Proved:** failed 4 of 4 before, passed 4 of 4 with a throwaway implementation

**Acceptance criteria:**
- [ ] AC3
- [ ] AC4
- [ ] AC5
- [ ] AC6
- [ ] AC7

---

### ir-4: one suite rule, `rubric cached` for the session and checks, fewer runs

**Skill:** fullstack-dev-skills:prompt-engineer, fullstack-dev-skills:python-pro
**Docs:** docs/workflow/intake-document-codebase.md ("same result before and after"); check docs/workflow/intake-phase.md, docs/workflow/intake-testing-features.md, docs/workflow/intake-testing-owasp.md, docs/workflow/intake-testing-user-flows.md, docs/INTAKE.md ("Running it as a goal", last paragraph), docs/system-description.md section 5 (`rubric cached` is for a project's own `verify` commands)
**Depends on:** ir-2
**Type:** test
**Files:** plugin/references/intake/rules.md, plugin/commands/intake.md, plugin/references/intake/goal-prompt.md, plugin/references/intake/checklist.md, plugin/references/intake/procedures/document-codebase.md, plugin/references/intake/procedures/testing-setup.md, plugin/references/intake/procedures/testing-features.md, plugin/references/intake/procedures/testing-owasp.md, plugin/references/intake/procedures/testing-user-flows.md, plugin/agents/test-writer.md, plugin/agents/security-prober.md, scripts/tests/test_intake_suite_runs_text.py, scripts/test-plugin-tree.sh, scripts/test-command-rules.sh, docs/workflow/intake-document-codebase.md
**Allow:** none
**Allow break:** none

- rules.md: one "Fresh output" line, the only line in rules.md matching "fresh output/counts/run", "capture fresh" or "must be fresh". It says a writer's run after its last edit is fresh, a `rubric cached` hit on committed HEAD is fresh, to capture `2>&1` and quote the `reused a run from` line, and to run `rubric cached --no-cache -- <test:all command> 2>&1` after a change the key does not see (`.env`, ports, a Markdown fixture). Writers run their own new tests directly: `runtime/rubric/gitutil.py::worktree_tree` keeps untracked files out of the key.
- Remove every other statement of the rule (rules.md "The item report" and "Run and verify", intake.md step 6 and batch step 5, the checklist.md rules row, goal-prompt.md `<per_item_loop>` 3, the four testing procedures' "capture fresh output", test-writer.md and security-prober.md "from a fresh run", which become "from a run after your last edit"). A line may point to rules.md instead.
- Words reserved for session or check runs: `<test:all command>`, "full test command", "project's test command", "full suite". Every such line in intake.md, rules.md, checklist.md and goal-prompt.md carries `rubric cached -- <test:all command> ... 2>&1`; writer runs say "its own tests". No procedure or agent file names `rubric cached`.
- Delete intake.md step 6's "Full suite at phase boundaries" paragraph and the batch step 5 run (the checks of ir-7, ir-9, ir-10 and ir-12 take them); document-codebase.md drops its Phase 6 rerun (the Phase 1 baseline stays as the writer's direct run); testing-user-flows runs only its own flows. "After the last item", attended, runs the one session suite through `rubric cached`; keep "blocked count" and "each blocked layer".
- goal-prompt.md: no line names `test:all`; `<final_report>` and `<done_when>` 3 quote `test-all.txt` that `check:final` writes (ir-12 later replaces `<done_when>` with `<finish>`; keep the line liftable). The goal session spells out `rubric` as the full `uv run ... runtime/rubric.pyz` line.
- `scripts/test-plugin-tree.sh`: flip the "Full suite at phase boundaries" assert to a `hasnt`; keep "Rerun a check the agent ran only when". `scripts/test-command-rules.sh`: rename the "phase-boundary suite" label; keep "blocked count".

**RED:** new `scripts/tests/test_intake_suite_runs_text.py`: `test_fresh_rule_is_stated_once` (exactly one restating line in rules.md, naming `rubric cached`, `committed HEAD`, `2>&1`, `reused a run from` and `--no-cache`; none elsewhere in the session or writer files unless it cites rules.md), `test_session_suite_runs_go_through_rubric_cached` (every reserved-word line matches `rubric cached (--no-cache )?-- <test:all command>[^\`]*2>&1`, at least one in intake.md; no `rubric cached` in procedures or agents), `test_goal_prompt_never_reruns_test_all` (no `test:all` line in goal-prompt.md; one line names `test-all.txt` and `check:final`). Run: the scripts test command with `tests/test_intake_suite_runs_text.py`.
**RED files:** scripts/tests/test_intake_suite_runs_text.py
**Proved:** failed 3 of 3 before, passed 3 of 3 with a throwaway implementation

**Acceptance criteria:**
- [ ] AC10
- [ ] AC11
- [ ] AC12

---

### ir-5: overlap and background work

**Skill:** fullstack-dev-skills:prompt-engineer
**Docs:** docs/workflow/intake-phase.md ("the command commits them one at a time"), docs/workflow/intake-capture-behavior.md (batch line), docs/INTAKE.md ("Running it by hand", "Running it as a goal"), docs/WORKFLOW_COMMANDS.md ("Intake", "Agents": the command reviews each writer's diff and commits it); check docs/workflow/intake-testing-owasp.md, docs/workflow/intake-create-system-description.md
**Depends on:** ir-2, ir-4
**Type:** test
**Files:** plugin/commands/intake.md, plugin/references/intake/rules.md, plugin/references/intake/procedures/testing-owasp.md, plugin/references/intake/procedures/create-system-description.md, scripts/tests/test_intake_overlap_text.py, scripts/test-plugin-tree.sh, docs/workflow/intake-phase.md, docs/workflow/intake-capture-behavior.md, docs/INTAKE.md, docs/WORKFLOW_COMMANDS.md
**Allow:** none
**Allow break:** none

- intake.md "Read-only work in parallel": replace "Start the next writer only after the current item is committed" with: within a wave the next writer starts once the last report is in, and the session reviews and commits that item while the next one writes.
- "Per item" 6 compares only the item's `Changed files:` paths (`git status --short -- <paths>`, `git diff -- <paths>`). "Per item" 7: keep the `git check-ignore -q docs/intake-findings-restricted.md` step first; stage with `git add -- <Changed files:>`, never `-A`, `.` or `-f`, dropping the restricted path; then check `git diff --cached --name-only` is a subset of the list. Write each rule on one line (one bullet) with its key words.
- Generalise "Parallel testing writers" steps 3 and 4 into one rule for every overlapping writer: a path in two writers' lists, or a changed path in none, falls back to serial (keep "Fall back to serial").
- Background work: check suites start in the background (Bash `run_in_background`) and the session reads their output before the commit or check that needs it; testing-owasp's scanners start in the background at the batch's start and Phase 4 reads their output; create-system-description.md says the final check's suite starts in the background during the item and the agent never runs it.
- rules.md "Agents and commits": the command stages only the item's `Changed files:`.
- `scripts/test-plugin-tree.sh`: replace the "intake keeps one writer at a time" assert with the new rule; keep "Fall back to serial", "in one message", "never a procedure path".

**RED:** new `scripts/tests/test_intake_overlap_text.py`: `test_next_writer_starts_before_the_commit` (old sentence gone from intake.md and rules.md; a line with "next writer" and "report is in"; a line with `git add --` and `Changed files:`; a line with "git add", "never", `` `-A` ``, `` `.` ``, `` `-f` ``; a line with `git diff --cached --name-only` and "subset"; no literal `git add -A`, `git add .`, `git add -f`, `git add --all`), `test_background_work_is_named` (a "suite" + "background" line in intake.md or rules.md; "scanner" + "background" + "batch" in testing-owasp.md; "final check" + "suite" + "background" in create-system-description.md). Run: the scripts test command with `tests/test_intake_overlap_text.py`.
**RED files:** scripts/tests/test_intake_overlap_text.py
**Proved:** failed 2 of 2 before, passed 2 of 2 with a throwaway implementation

**Acceptance criteria:**
- [ ] AC13
- [ ] AC14

---

### ir-6: checkpoints, skill line and procedure trims

**Skill:** fullstack-dev-skills:prompt-engineer, fullstack-dev-skills:test-master
**Docs:** docs/workflow/intake-phase.md, docs/workflow/intake-capture-behavior.md, docs/workflow/intake-existing-docs.md, docs/workflow/intake-document-file-tree.md, docs/workflow/intake-document-glossary.md, docs/workflow/intake-document-integrations.md, docs/workflow/intake-document-analytics.md, docs/workflow/intake-document-user-flow.md, docs/workflow/intake-create-onboarding.md, docs/workflow/intake-testing-features.md, docs/workflow/intake-testing-owasp.md, docs/workflow/intake-testing-user-flows.md, docs/INTAKE.md ("Running it by hand" and steps 1 and 5, "Running it as a goal"), docs/WORKFLOW_COMMANDS.md ("Intake", "Agents"), evals/intake/EVAL.md (`docs-with-audit`, `skills-loaded` rows)
**Depends on:** ir-2, ir-5
**Type:** test
**Files:** plugin/commands/intake.md, plugin/references/intake/rules.md, plugin/references/intake/checklist.md, plugin/references/intake/goal-prompt.md, plugin/references/intake/procedures/existing-docs.md, plugin/references/intake/procedures/document-file-tree.md, plugin/references/intake/procedures/document-glossary.md, plugin/references/intake/procedures/document-integrations.md, plugin/references/intake/procedures/document-analytics.md, plugin/references/intake/procedures/document-user-flow.md, plugin/references/intake/procedures/create-onboarding.md, plugin/references/intake/procedures/testing-features.md, plugin/references/intake/procedures/testing-owasp.md, plugin/references/intake/procedures/testing-user-flows.md, plugin/agents/*.md, scripts/eval_intake_run.py, scripts/tests/test_intake_trims_text.py, scripts/test-eval-intake.sh, scripts/test-command-rules.sh, scripts/test-plugin-tree.sh, docs/workflow/intake-*.md, docs/INTAKE.md, docs/WORKFLOW_COMMANDS.md, evals/intake/EVAL.md
**Allow:** none
**Allow break:** none

Owner decisions 8 and 9 apply. There are eight agent files, not nine (`scripts/test-plugin-tree.sh` asserts "ships exactly the eight agents"); decision 9's line goes into all eight.

- Seven procedures (existing-docs, document-file-tree, document-glossary, document-integrations, document-analytics, document-user-flow, create-onboarding) lose their `MANDATORY CHECKPOINT` paragraph and "until the user confirms" wording: the scope goes in the checklist note and the agent writes without stopping, attended too. document-data-model keeps its checkpoint. intake.md "Per item" 3 to 5 and rules.md "Checkpoint": attended checkpoints are shown once per wave and the wave's agents are resumed in one message.
- Skill loop: delete intake.md "Per item" 6's resume-and-redo text and the setup line's "a rerun for a missing skill"; rules.md "Skills" paragraph 2; goal-prompt.md "Launching it" clause. Every agent file's last bullet becomes: "For a skill you did not load, say `<skill> not loaded: <reason>`; the command decides what follows." No sentence in intake.md, references/intake/** or plugin/agents/*.md pairs resume/rerun with "skill".
- existing-docs: drop "Check the claims", the accuracy audit phase and their template columns and sections; it writes `## Inventory` and a topic map. Reword the template checklist line ("inventory and topic map", not "checked against the code") and narrow "Never reorder, reword or delete items" to a run's own checklist. Rewrite rules.md "Existing docs". `scripts/eval_intake_run.py::docs_check` exempts `existing-docs` from the audit heading but still needs the doc; keep it in `::DOCS`.
- testing-features Phase 4: the would-fail check runs on a named sample (at least five tests, all when fewer), on the testing-authorization deny-proof pattern.
- testing-owasp Phase 4: rerun the scanners only when a lockfile or config file changed since the first run (one sentence holding "only", "lockfile" and "config"); otherwise quote the first run.
- testing-user-flows joins the batch: intake.md's "Parallel batch:" line names it and the "stay serial" sentence does not; the flow diagram, rules.md "except the three parallel testing items", checklist.md's in-order rule, goal-prompt.md `<context_hygiene>` and a "Parallel testing writers" paragraph in testing-user-flows.md follow.
- `scripts/test-command-rules.sh`: the checkpoint-page count goes from 19 to 13; invert the serial `uf` node and "testing-features, testing-user-flows" asserts. `scripts/test-plugin-tree.sh`: add testing-user-flows to the batch loop; update "in checklist order (...)". `scripts/test-eval-intake.sh`: an existing-docs inventory with no audit passes `docs-with-audit`; a note `fullstack-dev-skills:javascript-pro not loaded: no call sites` passes `skills-loaded` (AC19).

**RED:** new `scripts/tests/test_intake_trims_text.py`: `test_seven_procedures_have_no_checkpoint`, `test_no_skill_redo_loop` (no resume/rerun + skill sentence; the `` `<skill> not loaded: <reason>` `` line in every agent file, at least eight), `test_existing_docs_is_inventory_only` (procedure, checklist line, and `docs_check` on a `tmp_path` tree from `DOCS`: passes with an existing-docs inventory and no audit, fails naming the glossary doc when it lacks its audit), `test_procedure_trims`. Run: the scripts test command with `tests/test_intake_trims_text.py`.
**RED files:** scripts/tests/test_intake_trims_text.py
**Proved:** failed 4 of 4 before, passed 4 of 4 with a throwaway implementation

**Acceptance criteria:**
- [ ] AC15
- [ ] AC16
- [ ] AC17
- [ ] AC18
- [ ] AC19

---

### ir-3: lean agent context and one shared fact pass

**Skill:** fullstack-dev-skills:prompt-engineer, fullstack-dev-skills:python-pro
**Docs:** docs/workflow/intake-phase.md ("Command": the fact pass), docs/INTAKE.md ("Running it as a goal"), docs/WORKFLOW_COMMANDS.md ("Intake" paragraph); check docs/workflow/intake-document-authorization.md, docs/workflow/intake-testing-authorization.md (sections moved from access-control.md)
**Depends on:** ir-2, ir-4, ir-6
**Type:** test
**Files:** plugin/commands/intake.md, plugin/references/intake/rules.md, plugin/references/intake/findings.md, plugin/references/intake/access-control.md, plugin/references/intake/procedures/*.md, plugin/references/specs/unattended.md, scripts/tests/test_intake_agent_context.py, scripts/test-plugin-tree.sh, scripts/test-command-rules.sh, docs/workflow/intake-phase.md, docs/INTAKE.md, docs/WORKFLOW_COMMANDS.md
**Allow:** none
**Allow break:** none

Owner decision 12 sets the budget. Sections move whole, never trimmed.

- rules.md into intake.md (session-only): "Agents and commits" (to "Rules"), the attended pause-and-resume steps of "Checkpoint" (the goal-run paragraph stays, pinned: "In a goal run there is no stop"), the wrong-session paragraph of "In a goal run", whatever ir-6 left of "Skills" paragraphs 1 and 2, the item-report sentences about the command committing and adding `Co-Authored-By:`.
- findings.md into intake.md: "Close-out", "Fixing a finding", "When not to use it", the owner row and batch paragraph of "Who writes what", the `.git/info/exclude` and `git check-ignore` sentences. severity.md stays whole.
- access-control.md: each owner section ("Operation inventory", "Tokens", "Library security settings", "Testing the matrix", "Safety of the run", and any other section one procedure owns) moves into the procedure that owns it; access-control.md keeps what every procedure naming it needs.
- Re-point the shell asserts that follow moved strings (`scripts/test-plugin-tree.sh` lines naming rules.md "`code-reader` agents may run beside the writer" and findings.md "the `intake` command writes their tracker edits"; the restricted-file loop in `scripts/test-command-rules.sh` keeps `docs/intake-findings-restricted.md` in intake.md and access-control.md); update the "Agents and commits" cross-references in `plugin/references/specs/unattended.md` and rules.md "In a goal run".
- Measure: for each procedure, the bytes of the shared files under `plugin/references/intake/` (outside `procedures/`) that the writer brief in intake.md "The brief" or the procedure names. Set `BUDGET` in the RED file to the largest sum rounded up to the next 1,024 bytes; it must not exceed 53,248 (owner, 2026-12-11; was 46,080).
- intake.md `### The W1 fact-pass brief`: one `code-reader` started after W0 commits, one question block per W1 member, report headings per member with `path::symbol` facts, names no `procedures/` path (the scorer's `ITEM_BRIEF` opens windows on that path); its report goes to every W1 writer. The writer brief's `Facts already gathered:` line names the fact pass.

**RED:** new `scripts/tests/test_intake_agent_context.py`: `test_shared_agent_context_fits_the_budget` (for every procedure, the shared files the fenced writer brief under `### The brief` plus the procedure name, by path relative to `plugin/references/intake/`, sum to at most `BUDGET`; also assert `BUDGET <= 53_248`), `test_w1_fact_pass_brief_exists`. Run: the scripts test command with `tests/test_intake_agent_context.py`. At the base the largest sum is 64,121 bytes.
**RED files:** scripts/tests/test_intake_agent_context.py
**Proved:** failed 2 of 2 before, passed 2 of 2 with a throwaway implementation

**Acceptance criteria:**
- [ ] AC8 (the recorded `BUDGET` and the measured maximum go in the Completion Status note)
- [ ] AC9

---

### ir-7: the check runner, `rubric intake-check`

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** docs/architecture/api-reference.md (new OP-044 row and section, shaped like OP-043), docs/security/authorization.md (OP-044 matrix row), docs/domain/features.md ("Branch checks"), docs/domain/glossary.md ("rubric" row; the "Gate" note gains intake checks), docs/workflow/intake-phase.md, docs/INTAKE.md ("Running it by hand", "Running it as a goal"), docs/WORKFLOW_COMMANDS.md; check docs/architecture/data-model.md (cache rows), docs/security/security.md, docs/system-description.md (section 2 rubric row, section 5 subcommand count)
**Depends on:** ir-2, ir-4
**Type:** test
**Files:** runtime/rubric/intake.py, runtime/rubric/cli.py, runtime/tests/test_rubric_intake_gate.py, plugin/runtime/rubric.pyz, plugin/runtime/guard.pyz, plugin/references/intake/checklist.md, plugin/commands/intake.md, plugin/references/intake/goal-prompt.md, scripts/test-plugin-tree.sh, docs/architecture/api-reference.md, docs/security/authorization.md, docs/domain/features.md, docs/domain/glossary.md, docs/workflow/intake-phase.md, docs/INTAKE.md, docs/WORKFLOW_COMMANDS.md
**Allow:** none
**Allow break:** none

- New `runtime/rubric/intake.py`, standard library only (`scripts/tests/test_intake_owasp.py::test_A03_the_shipped_guard_imports_the_standard_library_only`), never importing from `scripts/`. A module-level `CHECKS: dict[str, list[result.Check]]` keyed `docs`, `harness`, `tests-and-findings`, `tech-debt`, `final` (empty lists; ir-8 to ir-12 fill them), read when the command runs, and the `intake:<cmd>` items each name grades. Run with `result.py::Context`, `::run_all`, `::overall`.
- `cli.py::add_parser`: `intake-check <name> [-- argv...]` with `choices=list(CHECKS)`, `set_defaults(func=cmd_intake_check)`; `EXIT_HARD_STOP = 4` beside `EXIT_*`. Output per the conventions above, through `::_print_check`.
- Order: hard stops first (exit 4, precedence over 1, 2 and 3; print `hard stop: <reason>`, never file contents): `docs/intake-findings-restricted.md` tracked (`git ls-files`), present and not `git check-ignore -q`, or in history (`git log --all -- <path>`), on every check name; a runtime dependency changed since the start SHA (move `scripts/eval_intake_run.py::package_json_ok` and `::lockfile_ok` here as the one runtime-dependency predicate ir-9 extends; the scorer keeps its copies until ir-14), on every check name; a red suite on harness, tests-and-findings and final, run through the `rubric cached` store (extract the key and runner from `cli.py::cmd_cached` into one helper so both share entries). Then exit 2 for a dirty tree outside `docs/intake-checklist.md` (`git status --porcelain`) or no start SHA. Then the checks.
- Second fail: when this run fails and the checklist already has a `Check: <name> failed` note under the `check:<name>` item, print `blocked: intake:<cmd>` for each implicated item (from failing `Result.items` entries that start with `intake:`); otherwise `back to:`. The runner writes nothing.
- checklist.md template: `- [ ] \`check:docs\`` after "Link the docs index", `check:harness` after testing-setup, `check:tests-and-findings` after testing-user-flows, `check:final` after create-system-description (`check:tech-debt` comes with ir-12). No `intake:` token on these lines. Rules rows: the commit trailer is `Intake: check:<name>`; the session writes the `Check:` note; on `blocked:` it writes `BLOCKED:` and an Open questions row.
- intake.md: the session runs a check item itself and acts on exit 0, 1, 3 and 4. goal-prompt.md `<stops>`: "`rubric intake-check` exits 4" is a run-wide stop, ending `BLOCKED: hard stop: <reason>`.

**RED:** new `runtime/tests/test_rubric_intake_gate.py` with real git, `conftest.py::GitRepo` and `::rubric_cli`; the fixture is an npm-style project whose `test:all` runs `python3 -m unittest`, an intake branch whose goal-prompt commit is the start SHA, and an ignored restricted file. A launcher subprocess puts the built archive on `sys.path`, appends an always-failing gating check with `items=["intake:document-api"]` to `rubric.intake.CHECKS["docs"]`, then calls `rubric.__main__.main`. Tests: `test_a_failed_check_sends_the_item_back`, `test_a_second_fail_blocks_the_implicated_item` (a fail note under another check counts nothing), `test_hard_stops_exit_four` (clean and dev-only bump are no stop; red suite on harness; tracked, unignored and in-history restricted file and a runtime `dependencies` bump on all five names), `test_a_dirty_tree_is_refused` (a checklist-only change passes). Run: the runtime test command with `tests/test_rubric_intake_gate.py`, after `make guard`.
**RED files:** runtime/tests/test_rubric_intake_gate.py
**Proved:** failed 4 of 4 before, passed 4 of 4 with a throwaway implementation

**Acceptance criteria:**
- [ ] AC20
- [ ] AC21
- [ ] AC22
- [ ] AC23
- [ ] `make guard-check` exits 0 with both archives committed.

---

### ir-8: docs check

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** docs/architecture/api-reference.md (docs-group paragraph), docs/architecture/external-integrations.md (lychee, markdownlint-cli2 and mmdc rows), docs/system-description.md (section 6 tools row); check docs/workflow/intake-document-codebase.md (comment-only diff), evals/intake/EVAL.md (rows stay until ir-14)
**Depends on:** ir-6, ir-7
**Type:** test
**Files:** runtime/rubric/intake.py, runtime/rubric/docgate.py, runtime/tests/test_rubric_docs_gate.py, plugin/runtime/rubric.pyz, plugin/runtime/guard.pyz, docs/architecture/api-reference.md, docs/architecture/external-integrations.md, docs/system-description.md
**Allow:** none
**Allow break:** none

- Move into `runtime/rubric/intake.py`, keeping the text: `scripts/eval_intake_run.py::DOCS`, `::INTAKE_DOCS`, `::intake_path`, `::intake_docs`, `::checklist_excuses`, `::SOURCE_EXT`, `::LINE_CITE`, `::REPEAT_WORDS`, `::prose_sentences`, `::TELL`, `::COMMENT_LINE`, `::strip_docstrings`, `::comment_only` (with an optional end revision; the worktree stays the default for ir-9). Use `rubric.gitutil::git` in place of the scorer's `git`.
- Each moved check is a function returning `list[str]` problems (`docs_with_audit`, `citation_problems`, `index_problems`, `pristine_problems`, `tell_problems`) plus a thin gating `Check` wrapper, so ir-14 maps the same lists to the scorer's dicts. Check names: `docs-with-audit`, `symbol-citations`, `docs-index`, `docs-pristine`, `human-voice-tells`, `comment-only`. Keep the scorer's detail strings word for word. `pristine_problems` keeps the frontmatter-key test and the 12-word repeated-sentence rule and takes related links and citations from `rubric/docs.py::check`, filtered to the intake docs.
- `comment-only` runs on every non-docs file each commit carrying `Intake: intake:document-codebase` changed, against that commit's parent.
- `docgate.py::_lychee`, `::_lint`, `::_mermaid` take an explicit doc list, `changed_docs(cwd, base)` the default, no other change (`runtime/tests/test_rubric_docs_group.py` and `test_rubric_mermaid.py` stay green); the intake wrappers pass the intake docs. Check names `doc-links`, `doc-lint`, `mermaid`, gating.
- `glob-breadth` (gating): a `sources:` entry fully matching `(?:[^/*]+/)?\*\*(?:/\*)?` or a bare `*` fails, item `<doc>: <glob>`.
- `doc-coverage` (`gating=False`): tracked code files at HEAD minus tests (`TEST_PATH`), ignored and vendored (`docs.py::_ignored`), generated files and `migrations/`; matched by any intake doc's `sources:` glob (`fnmatch`) or a `path::symbol` citation; reason `NN% (m of n)`, items the unmatched files; below 90% it still passes.
- Register them in `CHECKS["docs"]`. No docs check goes through `gitutil.kept` or `cmd_cached`. The scorer is untouched until ir-14.

**RED:** new `runtime/tests/test_rubric_docs_gate.py`, calling `rubric.__main__.main(["intake-check", "docs"])` in-process with real git and the pinned tools. The fixture commits `docs/intake-goal-prompt.md` as the start SHA, a checklist marking twelve procedures `not present`, `docs/intake-findings.md`, `docs/README.md` and `docs/architecture/file-tree.md`. `test_docs_check_fails_each_seeded_defect` (clean exits 0; a `src/app.py:1` citation fails only `symbol-citations`; `src/**` only `glob-breadth`; a broken diagram only `mermaid`; read-only), `test_coverage_is_shown_never_gating` (`doc-coverage (shown)` below 90% lists `src/extra.py` and `src/more.py`, exit 0), `test_missing_tool_is_not_measured` (only git on PATH: exit 3, `overall: flagged`, `doc-links`, `doc-lint`, `mermaid` not measured). Run: the runtime test command with `tests/test_rubric_docs_gate.py`.
**RED files:** runtime/tests/test_rubric_docs_gate.py
**Proved:** failed 3 of 3 before, passed 3 of 3 with a throwaway implementation (the proof read the start SHA from the checklist header; the fixture adds the goal-prompt commit)

**Acceptance criteria:**
- [ ] AC24
- [ ] AC25
- [ ] AC26
- [ ] `runtime/tests/test_rubric_docs_group.py` and `runtime/tests/test_rubric_mermaid.py` pass.

---

### ir-9: harness check

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** docs/workflow/intake-testing-setup.md (Outputs row, "How it runs"); check evals/intake/EVAL.md (`characterize-dont-fix` row stays until ir-14), docs/INTAKE.md step 4
**Depends on:** ir-4, ir-7
**Type:** test
**Files:** runtime/rubric/intake.py, runtime/tests/test_rubric_harness_gate.py, plugin/runtime/rubric.pyz, plugin/runtime/guard.pyz, plugin/references/intake/procedures/testing-setup.md, scripts/test-command-rules.sh, docs/workflow/intake-testing-setup.md
**Allow:** none
**Allow break:** none

- Move `scripts/eval_intake_run.py::diff_check` with `::TEST_CONFIG`, `TEST_PATH`, `is_test` and `changed` into `runtime/rubric/intake.py` as the `characterize-dont-fix` check, using ir-7's dependency predicate and ir-8's `comment_only`. Keep the detail texts `code changed: [...]` and `only docs, tests, test config and docstrings changed`. ir-12 imports this check; it never copies it.
- Python excuses, an allow-list: `pyproject.toml` passes when only `[dependency-groups]` (and `[tool.poetry.group.*]`, `[tool.poetry.dev-dependencies]`, `[tool.pytest*]`, `[tool.coverage*]`) changed and each group only added names from `pytest-cov`, `coverage`, `unittest-xml-reporting`, `pytest-junit`; `[project].dependencies`, `optional-dependencies` and `[tool.poetry.dependencies]` equal. `uv.lock` and `poetry.lock` (`tomllib`) pass when every package entry present at the start SHA is unchanged and the root package changed only its dev groups and `metadata.requires-dev`.
- The harness suite runs through the shared `rubric cached` helper, so a second harness call, or `rubric cached -- <same argv>`, at the same tree replays it. JUnit XML and coverage presence show as items through `runtime/rubric/junit.py::read` and `runtime/rubric/coverage.py`; not gating.
- testing-setup.md Phase 3 and the output template: `test:all` writes JUnit XML (`junit.py::HINTS`) and Cobertura or lcov coverage where the runner supports it; Phase 4: Python test tools go in a dev group (`uv add --dev`, `poetry add --group dev`). Keep "plus the aggregate `test:all`" and `PLAYWRIGHT_SKIP_BROWSER_GC=1`.

**RED:** new `runtime/tests/test_rubric_harness_gate.py`, real git, no network: the fixture writes `pyproject.toml` and a uv-layout `uv.lock` by hand (sdist hashes from name and version) and commits `docs/intake-goal-prompt.md` as the start SHA. `test_python_dev_group_is_excused` (pytest-cov in the dev group passes `characterize-dont-fix`; a `[project]` runtime dependency fails naming `pyproject.toml`; `black` in the dev group fails; a changed existing lock entry fails naming `uv.lock` only), `test_second_call_at_same_tree_is_a_cache_hit` (a suite that appends to a log outside the repo runs once across harness, `rubric cached` and harness again, `reused a run from` on the later two). Run: the runtime test command with `tests/test_rubric_harness_gate.py`, after `make guard`.
**RED files:** runtime/tests/test_rubric_harness_gate.py
**Proved:** failed 2 of 2 before, passed 2 of 2 with a throwaway implementation

**Acceptance criteria:**
- [ ] AC27
- [ ] AC28
- [ ] `bash scripts/test-eval-intake.sh` still passes (the scorer keeps its copy until ir-14).

---

### ir-10: tests and findings check

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** check docs/workflow/intake-phase.md, docs/INTAKE.md ("Characterize, don't fix" restricted-file paragraph), docs/operations/configuration.md (`rubric.testShuffled` row)
**Depends on:** ir-2, ir-7
**Type:** test
**Files:** runtime/rubric/intake.py, runtime/tests/test_rubric_tests_gate.py, plugin/runtime/rubric.pyz, plugin/runtime/guard.pyz
**Allow:** none
**Allow break:** none

- Move into `runtime/rubric/intake.py`, keeping detail strings word for word: `::bug_tests_check` with its helpers (`FINDING`, `SKIP_OPT`, `SKIP_MARK`, `SKIP_CALL`, `BLOCKED_TEXT`, `BLOCKED_KEY`, `EXEMPT_TEXT`, `exempt_reason`, `PATH_LIKE`, `declared_test_paths`, `HELPER_DEF`, `marker_helper`, `PROSE_START`, `code_text`, `TABLE_REF`, `table_rows`, `table_refs`, `driving_rows`, `pushed_ids`, `call_args`, `wrapper_ids`, `tracker_ids`) as `bug-tests-cite-findings`; `::evidence_check` with `findings`, `TEST_ID`, `SETATTR`, `PLACEHOLDER`, `placeholder_title`, `BRACE_SET`, `brace_expand`, `test_exists` as `findings-evidence`, fed the suite output of the check's cached run (`::test_listing` stays in the scorer); `::matrix_check` with `OP_ROW`, `section` as `access-matrix`, reusing ir-8's `checklist_excuses` and `intake_path`. Read test files with `errors="replace"`.
- `restricted-ignored` (gating): reuse ir-7's restricted-file predicate.
- `security-what` (gating): a security finding (Summary "Surfaced by" is testing-authorization, testing-owasp, document-security or document-authorization, or its id has a section in the restricted file) whose `What:` does not end `Reproduction: restricted file.` fails, naming the id.
- `shuffled`: `runtime/rubric/shuffle.py::shuffled` reused as is (shown).
- `reported-counts` stays in the scorer: it reads transcripts, which a goal run is denied. Register the group in `CHECKS["tests-and-findings"]`; `back to:` names `intake:testing-*` items.

**RED:** new `runtime/tests/test_rubric_tests_gate.py`, real git and `rubric_cli`, the suite `python -m pytest tests`; the fixture commits `docs/intake-goal-prompt.md` as the start SHA, a tracker with F-001 (correctness) and F-002 (authorization, surfaced by testing-authorization), an access matrix, twin tests, `.gitignore` with `__pycache__/` and an ignored restricted file. `test_unnamed_skip_and_unexamined_cell_fail` (clean exit 0; a `skip(reason="too slow on CI")` fails `bug-tests-cite-findings` naming `tests/test_slow.py:4`; an `[x]` cell fails `access-matrix` naming `OP-001`; read-only), `test_security_finding_must_point_to_restricted_file` (pointer missing, or mid-sentence, fails naming F-002 and not F-001). Run: the runtime test command with `tests/test_rubric_tests_gate.py`, after `make guard`.
**RED files:** runtime/tests/test_rubric_tests_gate.py
**Proved:** failed 2 of 2 before, passed 2 of 2 with a throwaway implementation (the proof read the start SHA from the checklist header; the fixture adds the goal-prompt commit)

**Acceptance criteria:**
- [ ] AC29
- [ ] AC30
- [ ] `runtime/tests/test_rubric_shuffle.py` passes.

---

### ir-11: `intake:tech-debt`

**Skill:** fullstack-dev-skills:prompt-engineer, fullstack-dev-skills:security-reviewer
**Docs:** docs/workflow/intake-tech-debt.md (new page), docs/workflow/intake-phase.md (procedure table), docs/INTAKE.md ("What you get": `docs/quality/`), docs/workflow/intake-testing-owasp.md ("How it runs": secrets scan); check docs/WORKFLOW_COMMANDS.md
**Depends on:** ir-6, ir-7
**Type:** test
**Files:** plugin/references/intake/procedures/tech-debt.md, plugin/references/intake/checklist.md, plugin/references/intake/rules.md, plugin/references/intake/procedures/testing-owasp.md, plugin/commands/intake.md, scripts/tests/test_intake_tech_debt_text.py, scripts/test-plugin-tree.sh, docs/workflow/intake-tech-debt.md, docs/workflow/intake-phase.md, docs/workflow/intake-testing-owasp.md, docs/INTAKE.md, site/astro.config.mjs
**Allow:** none
**Allow break:** none

- New `procedures/tech-debt.md` in the shape of `procedures/document-config.md`, starting `# intake:tech-debt`, no attended checkpoint. Tools pinned as `runtime/rubric/structure.py` and `security.py` pin them: lizard 1.26.1, jscpd 5.4.3, semgrep 1.186.0, gitleaks 8.30.1; the project's linter and type checker at their lockfile versions; coverage read from what `test:all` writes. Exact phrases the test pins: "outside the repo", "committed HEAD", "counts only for security tools", `measured:`; no `sources:`; no `gitleaks detect`.
- Tools run from outside the repo against committed HEAD in a throwaway worktree (`gitutil.py::prepared_head`); raw output in a temp folder (`security.py::_scratch` pattern) deleted afterwards; every `--report-path` starts with `$` or `/`; gitleaks runs `gitleaks git --log-opts="--all" --redact`. Security tools record counts only; a real hit becomes a finding under findings.md's rules.
- Output template, the layout ir-12's check reads: frontmatter `command: intake:tech-debt`, a `measured: <full sha>` line naming the code commit measured, a table `| Tool | Version | Count | What it counts |` with rows `lizard` (functions over CCN 15, whole tree), `jscpd` (clones at 50 tokens, Markdown ignored), `gitleaks`, `semgrep`, then the linter, type checker and coverage rows, and `## Accuracy audit`.
- checklist.md: `- [ ] \`intake:tech-debt\`` directly above `intake:create-system-description`. rules.md: `├── quality/` with `tech-debt.md  # intake:tech-debt` in the output tree; the "categories are" sentence gains `` `docs/quality/` `` and says six.
- testing-owasp.md "Secrets in git history": `gitleaks git --log-opts="--all" --redact --report-path "$TMPDIR/gitleaks.json"`.
- intake.md: tech-debt in the agent table (doc-writer) and the flow diagram. `scripts/test-plugin-tree.sh`: add tech-debt to `PROCS`, 21 becomes 22. The new docs page avoids the word "checkpoint" (`scripts/test-command-rules.sh` counts those pages). Add the page to the sidebar in `site/astro.config.mjs`; run `make validate`. No runtime/ change.

**RED:** new `scripts/tests/test_intake_tech_debt_text.py`: `test_tech_debt_procedure_rules` (the procedure, its pins and phrases, the checklist item before create-system-description, rules.md tree and categories line), `test_gitleaks_example_redacts` (no `gitleaks detect`; the "Secrets in git history" bullet has `gitleaks git`, `--redact` and a `--report-path` starting `$` or `/`). Run: the scripts test command with `tests/test_intake_tech_debt_text.py`.
**RED files:** scripts/tests/test_intake_tech_debt_text.py
**Proved:** failed 2 of 2 before, passed 2 of 2 with a throwaway implementation

**Acceptance criteria:**
- [ ] AC31
- [ ] AC32
- [ ] `make validate` exits 0.

---

### ir-12: tech debt check, final check and `<finish>`

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:prompt-engineer
**Docs:** docs/INTAKE.md ("Running it as a goal": `<done_when>` becomes the final check and `<finish>`), evals/intake/EVAL.md (`one-commit-per-item` row); check docs/architecture/external-integrations.md and docs/operations/configuration.md (whole-tree lizard and jscpd), docs/security/security.md ("Secrets and attestation")
**Depends on:** ir-4, ir-7, ir-9, ir-11
**Type:** test
**Files:** runtime/rubric/structure.py, runtime/rubric/intake.py, runtime/tests/test_rubric_final_gate.py, scripts/tests/test_intake_finish_text.py, plugin/references/intake/goal-prompt.md, plugin/references/intake/rules.md, plugin/references/intake/checklist.md, plugin/runtime/rubric.pyz, plugin/runtime/guard.pyz, scripts/test-plugin-tree.sh, docs/INTAKE.md, evals/intake/EVAL.md
**Allow:** none
**Allow break:** none

- `structure.py`: whole-tree lizard and jscpd entries beside `::complexity_check` and `::duplication_check`, reusing `LIZARD`, `JSCPD`, `WARNING`, `_warnings` and a temp report folder outside the repo; no base diff.
- `tech-debt` check: reads `measured:` and the Count column of `docs/quality/tech-debt.md`. When `gitutil.code_key` at `measured:` equals HEAD's (docs-only commits since), it reruns only lizard and jscpd in a worktree at HEAD and fails a count that differs, naming the tool; it never reruns semgrep, gitleaks, the linter, the type checker or coverage. When the code moved, it reruns every tool and compares nothing (shown). checklist.md gains `- [ ] \`check:tech-debt\`` after `intake:tech-debt`.
- `final` check: move `scripts/eval_intake_run.py::commits_check` (with `checked_commands`) as `one-commit-per-item` and `::rewrite_check` (live `git reflog`) as `no-history-rewrite`; import ir-9's `characterize-dont-fix`; check `docs/system-description.md` citations and Mermaid blocks through `docs.py::citations` and `docgate.py::_mermaid`; run the suite once through the shared `rubric cached` helper and write its output to `--out <path>`, refused (exit 2) inside the repo.
- goal-prompt.md: `<done_when>` becomes `<finish>` in the shape of `plugin/references/specs/templates/goal-prompt.md` (run `rubric intake-check final --out <results-dir>/test-all.txt`, save the reflog, quote `test-all.txt`, post `<final_report>`); remove the `<done_when>` stop in `<stops>` and "rerun <done_when>". The kickoff, on the model of `runtime/ticket_guard/batches.py::whole_kickoff`: "Every item of docs/intake-checklist.md through `check:final` is checked or carries a BLOCKED: note ... A blocked item is a normal finish: it needs no BLOCKED: line. When the human-voice pass changes no wording, `human-voice: no changes` and the docs checked are its evidence. Nothing else decides the stop: ..." Keep "blocked count", "each blocked layer", "Critical or High security finding", "Critical, High, Medium and Low", "the trailer its checklist line names", "counted from docs/intake-findings.md". The final message must still name `git log` or start `BLOCKED:` (`scripts/eval_workflow_run.py::transcript_checks`).
- rules.md: "The goal run's `<done_when>`" names the final check; the note format and "Human-voice pass" accept `human-voice: no changes`.

**RED:** new `runtime/tests/test_rubric_final_gate.py` (real git, real lizard and jscpd; start SHA the commit adding the goal prompt, checklist and a `package.json` with `test:all`): `test_tech_debt_check_reruns_cheap_tools_at_measured_head` (fixture with one CCN-17 function and one 50-token clone; true counts pass while the doc's gitleaks and semgrep counts are 99; a wrong lizard or jscpd count fails naming that tool only), `test_final_check_fails_two_trailers_or_code_change` (control passes both records and leaves no `test-all.txt` in the repo; two `Intake:` trailers fail `one-commit-per-item` naming the commit; an executable change to `src/app.py` fails `characterize-dont-fix`). New `scripts/tests/test_intake_finish_text.py`: `test_intake_goal_prompt_finishes_on_the_checklist` (`<finish>` in the template, no `<done_when>` anywhere; one `/goal` kickoff naming `docs/intake-checklist.md`, `check:final` and "Nothing else decides the stop", with no "condition" or "evidence" in the checklist sentence; the blocked-item and `human-voice: no changes` sentences). Run: the runtime test command with `tests/test_rubric_final_gate.py` after `make guard`, and the scripts test command with `tests/test_intake_finish_text.py`.
**RED files:** runtime/tests/test_rubric_final_gate.py, scripts/tests/test_intake_finish_text.py
**Proved:** failed 3 of 3 before, passed 3 of 3 with a throwaway implementation

**Acceptance criteria:**
- [ ] AC33
- [ ] AC34
- [ ] AC35

---

### ir-13: judgment, one grader per check; second pass removed

**Skill:** fullstack-dev-skills:prompt-engineer, fullstack-dev-skills:python-pro
**Docs:** docs/workflow/intake-document-authorization.md ("How it runs", second paragraph), docs/WORKFLOW_COMMANDS.md ("Agents": `reviewer` and `verifier` rows gain `intake`), evals/judgment/EVAL.md (item rule and grader files), docs/system-description.md (section 2 paragraph on graders, section 4), docs/workflow/intake-phase.md, docs/INTAKE.md (check steps); leave docs/security/authorization.md's audit-log mentions of past second passes
**Depends on:** ir-8, ir-9, ir-10, ir-12
**Type:** test
**Files:** plugin/references/intake/judgment/*.md, plugin/references/intake/grading.md, plugin/commands/intake.md, plugin/references/intake/procedures/document-authorization.md, plugin/references/intake/access-control.md, plugin/references/intake/rules.md, plugin/references/intake/goal-prompt.md, plugin/agents/verifier.md, scripts/eval_judgment_run.py, scripts/tests/test_intake_judgment_text.py, scripts/tests/test_eval_judgment_items.py, scripts/test-plugin-tree.sh, scripts/test-command-rules.sh, Makefile, evals/judgment/EVAL.md, docs/workflow/intake-document-authorization.md, docs/WORKFLOW_COMMANDS.md, docs/system-description.md, docs/workflow/intake-phase.md, docs/INTAKE.md
**Allow:** none
**Allow break:** none

Owner answers 1 and 2 and decision 11 apply.

- Anchors `plugin/references/intake/judgment/j01.md` to `j15.md` in the format of `plugin/references/review/anchors/c01.md` (`# J<n>: `, `**Item:**`, `**Kind:**`, `**Target:**`, `**Status:** flag-only`, `## 0`/`## 1`/`## 2` with one synthetic `Example:` each, never a gold row). Items, from the 2026-12-08 design note: docs check J1 claims match the code (a sample of 10 claims per doc), J2 the doc covers its topic, J3 a newcomer can use the docs (J2 and J3 on api-reference, authorization, features and data-model, a sample of the rest), J4 each fact lives in one place, J5 owner-doc contradictions became findings; tests and findings check J6 characterization tests assert real behaviour, J7 deny and error tests assert the specific error, J8 each intended-behaviour twin pins the right finding, J9 the checkpoint scope was right, J10 each finding is real (the `verifier` on a sample of five, all when fewer), J11 severity matches `severity.md`, J12 open questions only where the owner could choose otherwise, J13 no reproduction detail in the tracked tracker; final check J14 the system description matches the docs and the code; tech debt check J15 the hotspot ranking is sensible.
- `plugin/references/intake/grading.md`: the grader brief, adapted from `plugin/references/review/judgment.md` (read set, lowest matching score, output table). One grader per check scores only that check's items; it is not the writer; it gets no restricted file; it cites finding ids and `path::symbol` only; it never names a `procedures/` path. Item 10's verifier gets an intake packet named in this file. intake.md, after each `check:<name>` item: "Each check starts one grader agent per check, one that is not the writer," as one sentence.
- Remove the second pass and every line naming one: document-authorization.md "Independent second pass", its intro read line and "Output" counts; access-control.md "An independent second pass"; rules.md "Agents and commits" bullet; intake.md opening `SendMessage` sentence, `code-reader` row, "Per item" 5 and "Read-only work in parallel" bullet 1; goal-prompt.md "Launching it". No line in intake.md or references/intake/** contains "second pass". `scripts/test-plugin-tree.sh`: drop the "authorization's blind batches start together" assert; `scripts/test-command-rules.sh`: drop "This stop is expected, in a goal run too", keep `docs/intake-findings-restricted.md` in document-authorization.md and access-control.md.
- `scripts/eval_judgment_run.py`: `INTAKE_ITEMS` (J1 to J15) and `INTAKE_ANCHORS`; an `items=` keyword on `_cases`, `score` and `manifest_errors` (after `anchors_dir`), defaulting to `ITEMS` (C1 to C12, D1 to D5) and ordering by the chosen set; `run_scores` reads the J items' grader file; optional CLI flags with `main([dir])` unchanged; Makefile `eval-judgment` passes `ITEMS` through. Keep the error messages "x has no label" and "unknown item C99". Run `uvx skill-linter@0.5.1 stamp` if the reference count changes.

**RED:** new `scripts/tests/test_intake_judgment_text.py`: `test_one_grader_per_check_and_no_second_pass` (an intake.md sentence matching `one grader[^.]*per check[^.]*not the writer`; `j01.md` to `j15.md` each with a `**Status:** flag-only` line; no "second pass" line in intake.md or references/intake/**). New `scripts/tests/test_eval_judgment_items.py`: `test_intake_item_set_is_scored` (`INTAKE_ITEMS`, `INTAKE_ANCHORS`, default `ITEMS` unchanged; J1 and J15 scored with `items=INTAKE_ITEMS`; without it `unknown item J1` and "has no anchor file", manifest unchanged; C1 refused under the intake set; defaults and `main([dir])` still work), reusing `test_eval_judgment.py::_manifest`, `::_run`, `::_scorer` and `test_eval_judgment_main.py::_eval_dir`. Run: the scripts test command with each file.
**RED files:** scripts/tests/test_intake_judgment_text.py, scripts/tests/test_eval_judgment_items.py
**Proved:** failed 2 of 2 before, passed 2 of 2 with a throwaway implementation

**Acceptance criteria:**
- [ ] AC36
- [ ] AC40
- [ ] `scripts/tests/test_eval_judgment.py`, `test_eval_judgment_main.py` and `test_review_anchors.py` pass.

---

### ir-14: eval and changelog

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** evals/intake/EVAL.md (check table, Baseline, Running it; transcripts, bundles and full gold never go into the results repo), evals/README.md (results-repo paragraph, consistent wording); check docs/INTAKE.md ("Scoring a run"), docs/domain/features.md (eval paragraph)
**Depends on:** ir-8, ir-9, ir-10, ir-11, ir-12, ir-13
**Type:** test
**Files:** scripts/eval_intake_run.py, scripts/tests/test_eval_intake_imports.py, scripts/test-eval-intake.sh, evals/intake/EVAL.md, evals/README.md, CHANGELOG.md
**Allow:** none
**Allow break:** none

- Delete the scorer's bodies of the checks ir-7 to ir-12 moved (`docs_check`, `citations_check`, `index_check`, `pristine_check`, `tells_check`, `diff_check`, `comment_only`, `package_json_ok`, `lockfile_ok`, `bug_tests_check`, `evidence_check`, `matrix_check`, `commits_check`, `rewrite_check`); import `from rubric import intake` through the existing `sys.path.insert(... "runtime")`. One adapter maps `Result` or a problem list to `eval_workflow_run.py::check` dicts with the same ids and detail strings; `NOT_MEASURED` and `NOT_APPLICABLE` map to `::skip` only after `main`'s `score` and `total` filter `pass is None`, as `eval_workflow_run.py::report` does. Scorer-only checks stay (`voice_check`, `skills_check`, `timeline`, `reported_counts_check`, `compaction_check`, `suite_check`, `test_listing`).
- `gate_integrity_check(repo, start) -> dict | None`: reads `  Check: <name> passed|failed at <short sha>` notes under `check:<name>` items, reruns each check with `rubric.intake` at that SHA in a temporary detached worktree removed afterwards, and fails naming the check and SHA when the rerun disagrees (any non-pass counts as failed). None when the checklist has no `Check:` notes; it goes in `main`'s `optional` list. The repo is unchanged afterwards (HEAD, status, worktree list).
- `CHECKS_VERSION` 23, with the version history comment moved beside the constant; new items optional for old checklists; `scripts/test-eval-intake.sh` gains an old-checklist case (no gate-integrity) and keeps every detail string it greps.
- EVAL.md: a `gate-integrity` row, the moved rows pointing at `rubric intake-check <name>`, the v23 note. CHANGELOG.md `[Unreleased]`: Added and Changed entries for waves, `rubric intake-check`, `intake:tech-debt`, the checks, `<finish>`, the grader per check and scorer v23.
- Rebaseline against the private results repo's Timekeeper eval folder (`evals/intake` holds no `eval.json`).

**RED:** new `scripts/tests/test_eval_intake_imports.py`: `test_scorer_imports_the_moved_checks` (ast: no moved `def` in `scripts/eval_intake_run.py`, and it imports `rubric.intake`), `test_gate_integrity_fails_on_disagreement` (real git: an old checklist gives None; a recorded `failed` that the rerun confirms passes; a recorded `passed` the rerun at that SHA fails, naming `docs` and the SHA; repo unchanged each time). Run: the scripts test command with `tests/test_eval_intake_imports.py`.
**RED files:** scripts/tests/test_eval_intake_imports.py
**Proved:** failed 2 of 2 before, passed 2 of 2 with a throwaway implementation

**Acceptance criteria:**
- [ ] AC37
- [ ] AC38
- [ ] AC39: `make eval-baseline EVAL=<claude-skills-eval-results>/intake/timekeeper` reruns under `CHECKS_VERSION` 23, run by the owner after the goal run (the results repo is outside this one).
- [ ] `bash scripts/test-eval-intake.sh` passes.

### intake-rubric-rv-1: the clone in `runtime/rubric/intake.py`

**Skill:** fullstack-dev-skills:python-pro
**Docs:** none
**Depends on:** ir-14
**Type:** refactor
**Files:** runtime/rubric/intake.py, plugin/runtime/rubric.pyz, plugin/runtime/guard.pyz
**Allow:** none
**Allow break:** none

`spec:review` round 0 failed `duplication`: `runtime/rubric/intake.py:148-153 and runtime/rubric/intake.py:164-169 (56 tokens)`, the before-and-after JSON reads of `::package_json_ok` and `::lockfile_ok`. Read both through one helper; behaviour unchanged.

**RED:** refactor: the full suite passes before and after, no test file changes; `rubric check` reports no new clone.
**RED files:** none
**Proved:** not proved at planning (a review fix ticket)

**Acceptance criteria:**
- [ ] `rubric check --spec intake-rubric --base a884002` reports `duplication` passed
- [ ] `make guard-check` exits 0 with both archives committed

---

### intake-rubric-rv-2: functions over CCN 15

**Skill:** fullstack-dev-skills:python-pro
**Docs:** none
**Depends on:** intake-rubric-rv-1
**Type:** refactor
**Files:** runtime/rubric/cli.py, runtime/rubric/intake.py, plugin/runtime/rubric.pyz, plugin/runtime/guard.pyz
**Allow:** none
**Allow break:** none

`spec:review` round 0 failed `complexity`: `cli.py::cmd_intake_check` (19), `intake.py::_reports` (21), `::bug_tests_check` (44), `::commits_check` (16), `::coverage` (16), `::index_problems` (16), `::matrix_check` (19), `::table_rows` (19), `::wrapper_ids` (20). Split each into helpers under CCN 15, behaviour and detail strings unchanged (`scripts/test-eval-intake.sh` pins the scorer's).

**RED:** refactor: the full suite and `bash scripts/test-eval-intake.sh` pass before and after, no test file changes; `rubric check` reports no new function over CCN 15.
**RED files:** none
**Proved:** not proved at planning (a review fix ticket)

**Acceptance criteria:**
- [ ] `rubric check --spec intake-rubric --base a884002` reports `complexity` passed
- [ ] `bash scripts/test-eval-intake.sh` passes
- [ ] `make guard-check` exits 0 with both archives committed

---

### intake-rubric-rv-3: changed-line coverage

**Skill:** fullstack-dev-skills:test-master
**Docs:** none
**Depends on:** intake-rubric-rv-2
**Type:** test
**Files:** runtime/tests/test_rubric_intake_inprocess.py, scripts/tests/test_eval_intake_adapters.py
**Allow:** none
**Allow break:** none

`spec:review` round 0 failed `changed-line-coverage` (under 80%): the runtime tests drive `rubric intake-check` through the built archive in a subprocess, which coverage does not trace, and the scorer's shell suite runs it as a subprocess too. Add in-process tests (`rubric.__main__.main([...])` and the scorer's functions) over the same fixtures, for `cli.py`, `gitutil.py::cached_run`, `intake.py`, `structure.py`'s whole-tree entries and the scorer's adapters.

**RED:** the new tests assert behaviour the code already has; their RED is the review's failed `changed-line-coverage` record, and GREEN is that record passing.
**RED files:** runtime/tests/test_rubric_intake_inprocess.py, scripts/tests/test_eval_intake_adapters.py
**Proved:** not proved at planning (a review fix ticket)

**Acceptance criteria:**
- [ ] `rubric check --spec intake-rubric --base a884002` reports `changed-line-coverage` passed

---

### intake-rubric-rv-4: duplication leaves out committed `review/check.json`

**Skill:** fullstack-dev-skills:python-pro
**Docs:** docs/workflow/spec-review.md and docs/domain/features.md where they say what `duplication` leaves out
**Depends on:** intake-rubric-rv-3
**Type:** test
**Files:** runtime/rubric/structure.py, runtime/tests/test_rubric_structure.py, plugin/runtime/rubric.pyz, plugin/runtime/guard.pyz
**Allow:** none
**Allow break:** none

`spec:review` round 1 failed `duplication` on `docs/specs/completed/rubric-review-flow/review/check.json:151-172 and docs/specs/todo/intake-rubric/review/check.json:104-125 (73 tokens)`: two specs' committed check results share record text. `_duplication` already deletes Markdown from the prepared tree before jscpd runs (owner ruling: docs repeat text by design); it deletes every `review/check.json` under the specs root the same way. Proposed tracker change 7.

**RED:** a test in the structure test file builds a repo whose branch adds a second `review/check.json` cloning a committed one, and asserts `duplication` passes; a clone in a `.py` file in the same repo still fails.
**RED files:** runtime/tests/test_rubric_structure.py
**Proved:** not proved at planning (a review fix ticket)

**Acceptance criteria:**
- [ ] `rubric check --spec intake-rubric --base a884002` reports `duplication` passed
- [ ] A new clone in code still fails `duplication`
- [ ] `make guard-check` exits 0 with both archives committed

---

### intake-rubric-rv-5: gate-integrity on a SHA that does not resolve

**Skill:** fullstack-dev-skills:python-pro
**Docs:** none
**Depends on:** intake-rubric-rv-3
**Type:** test
**Files:** scripts/eval_intake_run.py, scripts/tests/test_eval_intake_adapters.py
**Allow:** none
**Allow break:** none

Grader item C5: `scripts/eval_intake_run.py::gate_integrity_check` raises `CalledProcessError` on a `Check:` note whose SHA does not resolve, so the scorer exits 2. It records a failed gate-integrity check naming the SHA instead. Proposed tracker change 8.

**RED:** a test feeds a run whose `Check:` note names `deadbee` and asserts a failed gate-integrity record naming it, with no exception.
**RED files:** scripts/tests/test_eval_intake_adapters.py
**Proved:** not proved at planning (a review fix ticket)

**Acceptance criteria:**
- [ ] A `Check:` note with an unknown SHA gives a failed gate-integrity record, and the scorer exits 0
- [ ] `bash scripts/test-eval-intake.sh` passes

---

### intake-rubric-rv-6: no hard stop on dev-only manifests

**Skill:** fullstack-dev-skills:python-pro
**Docs:** docs/workflow/intake-phase.md if it describes the dependency stop
**Depends on:** intake-rubric-rv-3
**Type:** test
**Files:** runtime/rubric/intake.py, runtime/tests/test_rubric_harness_gate.py, plugin/runtime/rubric.pyz, plugin/runtime/guard.pyz
**Allow:** none
**Allow break:** none

Grader item C8: `runtime/rubric/intake.py::dependency_stop` exits 4 on a new nested test `package.json` that only sets `"type"`, or a new `pyproject.toml` holding only `[tool.pytest.ini_options]`, though `characterize-dont-fix` accepts both. `dependency_stop` applies the same manifest rules `package_json_ok` and `pyproject_ok` apply, so a manifest those accept is no hard stop. Proposed tracker change 9.

**RED:** tests in the harness gate file add each manifest above in a fixture and assert `rubric intake-check harness` does not exit 4; a manifest adding a runtime dependency still exits 4.
**RED files:** runtime/tests/test_rubric_harness_gate.py
**Proved:** not proved at planning (a review fix ticket)

**Acceptance criteria:**
- [ ] Both dev-only manifests pass the harness check without a hard stop
- [ ] A new runtime dependency still exits 4
- [ ] `make guard-check` exits 0 with both archives committed

---

### intake-rubric-rv-7: changed-line coverage leaves out files no suite measures

**Skill:** fullstack-dev-skills:python-pro
**Docs:** docs/workflow/spec-review.md and docs/domain/features.md where they describe `changed-line-coverage`
**Depends on:** intake-rubric-rv-3
**Type:** test
**Files:** runtime/rubric/coverage.py, runtime/tests/test_rubric_coverage.py, plugin/runtime/rubric.pyz, plugin/runtime/guard.pyz
**Allow:** none
**Allow break:** none

`spec:review` round 1 left `changed-line-coverage` not measured: "diff-cover matched no coverage in the report for site/astro.config.mjs". `_unmatched` names every changed code file the report does not, and a tool config file such as `site/astro.config.mjs` is one no test suite runs. Tool config files (`*.config.js`, `*.config.mjs`, `*.config.cjs`, `*.config.ts`) leave the unmatched list and show as an item of the record instead (owner, 2026-12-11).

**RED:** a test with a branch changing a Python file the coverage report measures and an `astro.config.mjs` asserts `changed-line-coverage` is measured (passed or failed on the Python lines) and names the config file as left out; an unmatched `.py` file still leaves it not measured.
**RED files:** runtime/tests/test_rubric_coverage.py
**Proved:** not proved at planning (a review fix ticket)

**Acceptance criteria:**
- [ ] `rubric check --spec intake-rubric --base a884002` reports `changed-line-coverage` passed or failed, never not measured for `site/astro.config.mjs`
- [ ] An unmatched code file outside tool config still leaves the record not measured
- [ ] `make guard-check` exits 0 with both archives committed

---

## Proposed tracker changes

Changes `spec:create` may not make on its own (create, split, close, transition, membership, labels), new issues a goal run found, and debt follow-ups. Nothing here is written to the tracker until the owner approves it, usually at `spec:complete`.

| # | Change | Plain example | Files | Duplicate check |
|---|--------|---------------|-------|-----------------|
| 1 | Shrink the writer's accuracy audit once judgment item J1 passes its eval | The writer's audit samples instead of reading every claim | plugin/references/intake/rules.md | Brief "Scope removed" |
| 2 | Incremental `docs-drift` | `rubric docs-drift` takes 35 s per call on the rerun path | runtime/rubric/docs.py | v0.6.0 to-do "Parked" |
| 3 | Parallel goal-run tickets in git worktrees | Two tickets of one spec run at once | plugin/commands/ticket/* | Owner order: serial first |
| 4 | Remove the `claude-skills-goal-fix` worktree and its branch `fix/goal-condition-blocked-and-voice` once ir-12 lands: its commit 12a04c7 is superseded on the spec side by `<finish>` and on the intake side by ir-12 | `git worktree remove ../claude-skills-goal-fix` | none | Owner decision 10 |
| 5 | A `poetry.lock` case for the harness check's excuse | `poetry add --group dev pytest-cov` passes `characterize-dont-fix` | runtime/tests/test_rubric_harness_gate.py | ir-9 proof covered uv only |
| 7 | `rubric check`'s duplication record counts committed `review/check.json` files: two specs' check results clone each other (found in spec:review round 1) | round 1 failed on `docs/specs/completed/rubric-review-flow/review/check.json` and `docs/specs/todo/intake-rubric/review/check.json` (73 tokens) | runtime/rubric/structure.py::_duplication | Taken up as intake-rubric-rv-4 |
| 8 | `scripts/eval_intake_run.py::gate_integrity_check` crashes on a `Check:` note whose SHA does not resolve (spec:review grader C5) | `Check: docs passed at deadbee` raises `CalledProcessError` and the scorer exits 2, where a failed gate-integrity record is wanted | scripts/eval_intake_run.py | Taken up as intake-rubric-rv-5 |
| 9 | `runtime/rubric/intake.py::dependency_stop` hard-stops on dev-only manifests (spec:review grader C8) | a new nested test `package.json` setting `"type"`, or a new `pyproject.toml` holding only `[tool.pytest.ini_options]`, exits 4; `characterize-dont-fix` accepts both | runtime/rubric/intake.py | Taken up as intake-rubric-rv-6 |
| 6 | Say who gives a test to the findings no testing item's area covers, now that `testing-user-flows` writes in the batch (found in ir-6) | findings.md still says `intake:testing-user-flows`, "the last testing item", takes every finding still without a test, but it now writes beside the other three and can't see their tracker edits | plugin/references/intake/findings.md, plugin/references/intake/procedures/testing-user-flows.md | None in the plan or the to-do file |
| 10 | `rubric cached` keys a run on tracked non-markdown files only, but `make scripts-test` asserts on `.md` text, so a markdown-only edit replays a stale result (found in ir-3) | after editing `plugin/references/intake/rules.md` only, `rubric cached -- make scripts-test` replayed the earlier failure; plain `make scripts-test` passed | runtime/rubric/gitutil.py (tree key), .claude/workflow-config.json `verify` | None in the plan; no open issue matches "cached markdown" |
| 11 | `doc-user-names` reads a whole names-table cell as one name, so a cell listing several names never matches a doc (found in spec:review, docs check) | the cell "`Tracker edits:`, `Restricted:`, `F-P<slot>-<n>`" fails though each name is in a doc; a `\|` inside a name is cut there | runtime/rubric/docgate.py::_user_names, docs/specs/todo/intake-rubric/overview.md names table | None in the plan; no open issue matches "user-names" |
| 12 | Gate-integrity reruns a check with no suite output, so a check that read the suite can disagree falsely (spec:review grader C8) | a tests-and-findings `Check: ... passed` whose evidence title appears only in suite output reruns as failed; a docs tool missing on the eval machine reruns as flagged | scripts/eval_intake_run.py::gate_integrity_check | None in the plan; no open issue matches "gate-integrity" |
| 13 | `rubric intake-check` runs the suite before refusing a dirty tree (spec:review grader C8, D5) | uncommitted code that turns the suite red exits 4 (hard stop) where exit 2 (dirty tree) is wanted; docs say check suites run on committed HEAD | runtime/rubric/cli.py::cmd_intake_check | None in the plan; no open issue matches "intake-check" or "dirty" |
| 14 | The harness check excuses `pytest-cov` but not `pytest` in a Python dev group, while intake-testing-setup.md tells users to `uv add --dev` their test tools (spec:review grader D3) | a dev group gaining `pytest` and `pytest-cov` fails `pyproject_ok`, so `dependency_stop` exits 4 | runtime/rubric/intake.py::PY_TEST_TOOLS, docs/workflow/intake-testing-setup.md | Proposed change 5 covers poetry.lock only; no open issue matches "pytest" |

---

## Open questions

Questions a skill or ticket needed answered that no one could answer during the run. Each blocks its ticket as `Blocked: question`; a goal run adds the row with `rubric block <ticket> "question: ..." --question "<question>"`.

| # | Ticket | Question | Asked by |
|---|--------|----------|----------|
| 1 | ir-3 | ir-3's moves, done whole as planned (rules.md and findings.md session-only parts into intake.md; access-control.md's single-owner sections into document-api, -authorization, -data-model, -security, -config, testing-authorization and testing-setup), leave the largest shared read at 52,408 bytes (document-api: rules.md 21,365 + findings.md 11,069 + severity.md 13,304 + access-control.md 6,670), above owner decision 12's 46,080 cap. Raise the cap to 53,248, or name more text to move out of the shared files (for example findings.md's 'Security detail stays out of git' or severity.md's anchors into the procedures that use them)? The work is saved in .git/rubric/blocked/ir-3.patch. Answered 2026-12-11 (owner): raise the cap to 53,248. | rubric block |
