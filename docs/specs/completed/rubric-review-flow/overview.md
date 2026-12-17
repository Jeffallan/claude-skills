# Rubric review flow

**Spec:** rubric-review-flow
**Discovery:** none
**Design notes (kept outside git):** rubric-review-workflow-2026-12-08.md, rubric-review-migration-2026-12-08.md, intake-rubric-review-2026-12-08.md
**After:** rubric-runtime-core
**Feature areas:** spec workflow, goal run, code review, docs review, system description, evals
**Status:** Approved 2026-12-10 (first approved 2026-12-08 against the design notes only; revised after the code check and the owner's interview)
**Tracker group:** none (local tickets from the design notes)
**Branch:** spec/rubric-review-flow, base spec/rubric-runtime-core at c02d17c (the predecessor is completed but merges into the default branch only with the release stack, by the owner's decision)
**Created:** 2026-12-08

---

## Readiness

Every ticket comes from the design notes. "Workflow note" is `rubric-review-workflow-2026-12-08.md` and "row N" is a row of its Decision log. Readiness was checked against the code on 2026-12-10; the owner settled each open decision in an interview the same day ("Owner decisions 2026-12-10" in section 4).

| Ticket | Readiness | Evidence or question |
|--------|-----------|----------------------|
| rrf-1 | Ready | Template and `spec:create` changes only; no parser depends on overview section numbers, and `runtime/rubric/plan.py::REQUIRED` accepts AC-ID citations |
| rrf-10 | Ready | Mechanical: the plugin's `guard docs-check`, `current-state`, `spec-index`, `spec-status` and `docs-drift` calls become `rubric` calls; `runtime/rubric/cli.py::add_parser` already has each one (rrc-10 deferred the switch to this spec) |
| rrf-2 | Ready | Owner decision 2: rrf-2 rewrites `ticket:execute` and `ticket:complete`, `unattended.md`, `launch.md`, the goal kickoff strings and the `goal.allow` default (`runtime/ticket_guard/batches.py::kickoff`, `::whole_kickoff`, `runtime/rubric/settings.py::DEFAULTS`) and the plan template's RED rules |
| rrf-3 | Ready | `rubric block` exists (`runtime/rubric/block.py::block`, rrc-12); only the wiring is left. It refuses while a guard marker exists, so it follows rrf-2 |
| rrf-11 | Ready | Owner decision 8: `spec:review` passes `--test` from rrf-1's AC table and `--allow`/`--allow-break` from the plan to `runtime/rubric/cli.py::cmd_check`; the plan gains a `Files:` line for `runtime/rubric/tickets.py::outside_plan`; `specsRoot` is read at HEAD in ticket-status (rubric-runtime-core follow-up 15) |
| rrf-12 | Ready | Owner decision 7: a `rubric check --docs` group of rubric `Check`s with the usual not-measured lookup (`runtime/rubric/result.py::lookup`, `::missing`); `docs_check` moves out of the code group (`runtime/rubric/checks.py::CHECKS`) |
| rrf-9 | Ready | Owner decisions 5 and 6: one anchor file per judgment item, each shipped flag-only; the scorer reads saved grader runs like every eval (`scripts/eval_dir.py`, `scripts/eval_intake_severity.py::agreement`) |
| rrf-4 | Ready | Owner decisions 1 and 5: the rewritten `spec:review` hosts it; the grader reads rrf-9's anchor files and their status lines |
| rrf-5 | Ready | Owner decisions 3 and 4: a full `rubric check` rerun with only the failing rows reopened; one goal-run fix round with a second fail recorded in `review/result.md`; rubric's `spec-status` gate column reads that file (`runtime/rubric/cli.py::cmd_spec_status`) |
| rrf-6 | Ready | Owner decisions 1 and 7: the doc writer step in `spec:review`, checked by rrf-12's docs group |
| rrf-7 | Ready | Owner decisions 1 and 5: a separate agent in `spec:review` scores the five docs items against rrf-9's anchors; item 5 takes over `docs:verify`'s absolute-claims pass |
| rrf-8 | Ready | `rubric current-state` exists (`runtime/rubric/currentstate.py::check`); the plan picks the writer agent (`architect`, which writes the description today) and where `mmdc` runs |

Only Ready tickets enter the plan and the goal prompt.

## 1. Purpose

Today the goal run grades its own work through the in-run ticket guard, docs waivers and one-at-a-time finding triage. This spec builds the workflow that replaces it: the run only writes tests, code and commits, and independent agents grade the finished branch afterwards against written rubrics, with deterministic checks first and scored judgment second. The owner held v0.6.0 for this redesign (row 1, and again on 2026-12-10), so it ships in the same release as the other three rubric specs.

## 2. Scope

**In:**
- rrf-1: `spec:create` writes an "Acceptance and flows" section: one named test per acceptance criterion, edge cases as criteria, a user-facing names table and a user flows table; the plan's per-ticket acceptance criteria cite the AC IDs
- rrf-10: the plugin's commands call `rubric` instead of `guard` for `docs-check`, `current-state`, `spec-index`, `spec-status` and `docs-drift`
- rrf-2: the goal run does test, code and commit per ticket with a `Ticket:` trailer, and runs no guard, writes no docs and files no waivers. It rewrites `ticket:execute` and `ticket:complete`, `unattended.md`, `launch.md`, the goal kickoff strings and the `goal.allow` default, and the plan template's RED rules; it takes rubric-runtime-core's follow-up 7 (the goal stop condition accepts a normal finish with blocked tickets)
- rrf-3: the goal prompt marks a ticket Blocked through `rubric block`, which writes the Blocked row and restores the tree
- rrf-11: `spec:review` passes `--test` from the AC table and `--allow`/`--allow-break` from the plan to `rubric check`; the plan gains a `Files:` line for the outside-plan check; the ticket-status check reads `specsRoot` at HEAD (follow-up 15)
- rrf-12: the step 7 doc checks become a `rubric check --docs` group, and `docs-check` moves into it
- rrf-9: anchors (one file per judgment item, shipped flag-only), the eval scorer for saved grader runs, and the gold-set manifest format; a separate subagent builds the gold sets in the private `claude-skills-eval-results` repo (row 28)
- rrf-4: in the rewritten `spec:review`, a separate agent scores the twelve code review items 0, 1 or 2 against rrf-9's anchors; gating items stay flag-only until their eval passes
- rrf-5: the pass or fail decision, fix rounds, the goal-run fix round and `review/result.md`, the rerun rule, rubric's `spec-status` gate column, and plugin/README's network sentence (follow-up 16)
- rrf-6: the doc writer step in `spec:review`, after the code passes, checked by rrf-12's docs group
- rrf-7: an agent other than the writer scores the five docs review items, starting with "each user flow can be completed from the docs alone"
- rrf-8: `spec:complete` updates the system description and diagrams without a per-section stop, checks their citations and Mermaid blocks, lists each changed section as a PR checkbox, and drops `docs:verify`; then the PR

**Out:**
- The small uv Python tool, the JUnit reader, RED from git and every step 3 deterministic code check (coverage, complexity, duplication, secrets, security, dependencies, API breaks): rubric-runtime-core, completed
- Intake gates and `intake:tech-debt`: intake-rubric
- Deleting the ticket guard, its hooks, the `ticket-guard` skill, the warning shims and the release notes for v0.5.4 users (migration C): guard-removal
- Running the Timekeeper pilot and calibrating the unmeasured thresholds (row 10)
- Gold sets for the six flag-only code items, and the gold sets themselves (built in the private repo)
- Context7 for the language skills (row 8, deferred)

## 3. Success criteria

The plan step turns each line into a command.

- A spec created after rrf-1 has an "Acceptance and flows" section with an AC table (each row naming a test file and test name in a form `rubric check --test` accepts), a user-facing names table and a user flows table, and its plan's acceptance criteria cite AC IDs instead of restating them.
- No plugin command or reference calls `guard docs-check`, `guard current-state`, `guard spec-index`, `guard spec-status` or `guard docs-drift`; each calls the `rubric` equivalent.
- A goal run that cannot finish a ticket calls `rubric block`; the plan's Completion Status table shows the ticket Blocked and the working tree is clean afterwards.
- The goal-prompt template, `ticket:execute` and `ticket:complete` contain no `guard` command, no docs step and no waiver step, and keep the "reread after compaction" line; every commit a run makes carries a `Ticket:` trailer; the goal stop condition accepts a normal finish with a Blocked ticket.
- `spec:review` runs `rubric check` with `--test`, `--allow` and `--allow-break` taken from the spec's files, and a plan's `Files:` line scopes the outside-plan check.
- `rubric check --docs` fails on a seeded broken internal link, a Markdown lint error, a doc naming a symbol the diff removed and a user-facing name from step 1 that no doc mentions; external links and duplicated paragraphs are shown and never fail; a missing tool reports "not measured" and flags the spec; `rubric check` without `--docs` no longer runs `docs-check`.
- Each judgment item has an anchor file with anchors for 0, 1 and 2, one short example each, and a status line; every item ships flag-only; the eval scorer reports the catch rate, the false-flag rate and Cohen's kappa over three saved runs, checked here on a synthetic fixture.
- The step 4 agent writes one 0, 1 or 2 score per item with the anchor it matched; an item whose status line is flag-only is reported as flag-only and cannot fail the spec. Where a `decisions.jsonl` exists, its old rulings appear beside the scores, flag-only.
- On a branch where a gating item scores 0, the spec fails; the gating total is shown beside the result and never decides it until the pilot calibrates the 75% bar.
- Attended, a code review fail gets at most two fix rounds, then the owner chooses to bound the check, document the limit or stop. Under a goal, `spec:review` runs one fix round itself; a second fail is recorded in `review/result.md` (gate, finding, both runs), never on a done ticket's row, the run continues, and the final report lists it first. `rubric spec-status` shows that result in its gate column. plugin/README no longer says the plugin sends nothing anywhere.
- After a fix, the whole `rubric check` reruns; only the failing rows reopen, and a passed judgment score stands unless the fix commit touched its files.
- The step 8 agent is never the step 6 writer, and it scores each user flow from step 1's list against the docs alone.
- `spec:complete` updates the system description without a per-section question; the PR body has one checkbox per changed section with its source citation and the check results; `rubric current-state --check` passes; a Mermaid syntax error fails the check, and a machine without `puppeteer` reports "not measured". `spec:complete` no longer runs `docs:verify`.

## 4. Design

| Area | Decision |
|------|----------|
| Ownership of the checks | The agent that writes never grades. The step 4 and step 8 agents are separate from the code and doc writers (workflow note, steps 4 and 8; intake note, opening paragraph). |
| Commands (owner decision 1) | `spec:review` is rewritten to run steps 3 to 8 (rubric check, judgment scoring, doc writer, doc checks, docs review); `spec:complete` keeps steps 9 and 10. No new command; guard-removal's "new review command" is the rewritten `spec:review`. |
| Overview template (rrf-1) | Add "## 4. Acceptance and flows" after "## 3. Success criteria", as the workflow note's Settled item 4 proposes, and renumber the later sections. Steps 3, 7 and 8 check against its lists, which keeps them language-agnostic. |
| Goal run (rrf-2, owner decision 2) | Per ticket: test, code, commit with a `Ticket:` trailer. `ticket:execute` writes the test and code; `ticket:complete` sets the Done row and commits; neither calls the guard. A ticket whose deliverable is a doc stays a ticket and is reviewed like code. The kickoff strings and the `goal.allow` default change in the guard's code, a small `guard.pyz` rebuild. |
| Blocked tickets (rrf-3) | The goal prompt calls `rubric block`, which writes the Blocked row and restores the tree; checks read ticket status from the plan's Completion Status table (row 16). |
| Plan feeds the check (rrf-11, owner decision 8) | `spec:review` builds `--test TICKET=TEST` from the AC table, `--allow` and `--allow-break` from the plan, and the outside-plan check reads each ticket's `Files:` line. |
| Judgment scoring (rrf-4, rrf-7) | Scores of 0, 1 or 2 against written anchors. A gating item fails the spec on any 0; a flag-only item is shown and never fails it. |
| Anchors and eval status (rrf-9, owner decision 5) | One committed file per judgment item under `plugin/references/review/`: anchors for 0, 1 and 2 with one example each, and a status line (flag-only, or gating with the eval run that proved it). Every item ships flag-only; the review command reads the status line. rrf-9 is built before rrf-4 and rrf-7. |
| Eval scorer (rrf-9, owner decision 6) | Like every eval: a maintainer runs the grader three times against the private gold sets with a documented command, and the scorer reads the saved outputs (catch rate, false-flag rate, Cohen's kappa). This repo checks the scorer on a synthetic fixture and the gold manifest's format. |
| Code review items (rrf-4) | Gating: each test checks what its criterion means; each criterion is met in substance; permission checks on changed paths; input validation at trust boundaries; error handling for the domain; work outside the plan is warranted. Flag-only: mocks of the project's own code; a missed edge case; names; fit with codebase patterns; new dependencies between components; each security scanner warning real or noise. |
| Old decision records | During the shim release, `decide` and `decisions import` keep recording, and the step 4 agent shows the old `decisions.jsonl` rulings beside its scores, flag-only (row 14). |
| Pass rule (rrf-5) | Pass: no deterministic gate failed and no gating judgment item scored 0. The 75% gating total is shown, not gating, until the Timekeeper pilot calibrates it (Settled item 1, row 10). The random-order suite run is shown, never gating (row 20). |
| Fix rounds (rrf-5, owner decision 4) | Attended: at most two fix rounds, then the owner decides to bound the check, document the limit or stop. Under a goal, `spec:review` writes a fix ticket per failure, runs it, and reruns the checks; a second fail is recorded in `review/result.md` (gate, finding, both runs), the run continues with work that does not depend on it, and the final report lists it first. Docs review follows the same count. |
| Rerun rule (rrf-5, owner decision 3) | After a fix, the whole `rubric check` reruns (it is cheap and every gate stays honest); only the failing rows reopen, and a passed judgment score stands unless the fix commit's diff touched its files. |
| Doc writer (rrf-6) | One agent updates code docs and user docs against the code that passed, after step 5 passes, so a BLOCKED code gate leaves its dependent docs unwritten. |
| Doc checks (rrf-12, owner decision 7) | A `rubric check --docs` group of rubric `Check`s with the not-measured lookup. Gating: citations resolve (`docs-check`, moved here from the code group); `lychee --offline <changed docs>`; `markdownlint-cli2 <changed docs>` clean; no doc names something the diff removed or renamed (the grep `docs:verify` runs today); every user-facing name from step 1 appears in a doc. Shown only: `lychee` without `--offline`; `jscpd --format markdown` on the docs root. A fail goes back to the writer. |
| Unmeasured tools | A tool that is not installed reports "not measured". A gating check that was not measured flags the spec and never passes it. |
| Docs review items (rrf-7) | All gating once their eval passes: each user flow can be completed from the docs alone; each feature is documented where a user would look; errors and limits are stated; examples match the passed code; absolute claims ("only", "never", "no credentials") still hold, which takes over `docs:verify`'s claims pass. |
| System description (rrf-8) | No per-section question (row 3). The `architect` agent updates the description and diagrams; the doc checks run on them, every Mermaid block must parse with `mmdc -i <doc>.md -o <scratch>/out.md`, and `rubric current-state --check` must pass. The PR body lists each changed section as a checkbox with its source citation and the check results; the owner ticks each at PR review. `spec:current` run on its own keeps per-section approval. `docs:verify` leaves `spec:complete`. |
| PR (rrf-8) | Step 10: owner review, then merge. |
| How it is built | Through the spec workflow (owner, 2026-12-10), as rubric-runtime-core was, replacing row 13's hand-written goal prompt. |
| Plugin pin (owner decision 9) | This spec rewrites the commands its own build runs on, so it is built and reviewed with the plugin as it stands at the plan commit: a detached worktree of that commit at `.claude/worktrees/plugin-pin`, which `goal.extraArgs` names (`--plugin-dir .claude/worktrees/plugin-pin/plugin`) and this spec's attended `spec:review` and `spec:complete` start with. Every ticket, rrf-2 onward included, runs today's test-first commands and guard hooks, and the spec gets today's review panel, verifiers and gate. `spec:complete` resets `goal.extraArgs` to `plugin` and removes the pin; the new workflow first runs for intake-rubric. |

### Thresholds

| Threshold | Value | Status |
|-----------|-------|--------|
| Fix rounds, attended | at most 2, then the owner | owner rule, row 17 |
| Fix rounds, goal run | 1; a second fail goes to `review/result.md` | owner decision 4 |
| Docs review fails before the owner or BLOCKED | 2 | workflow note step 8, row 4 |
| Gating judgment item | any 0 fails (once its eval passes) | settled |
| Gating total | at least 75% | unmeasured; shown, not gating, until the pilot |
| Eval catch rate | at least 90% of seeded defects, over three runs | unmeasured; waits for the pilot |
| Eval false-flag rate | at most 10% of controls, over three runs | unmeasured; waits for the pilot |
| Gold set size per item | at least 10 seeded defects and 10 controls | settled; built in the private repo |

### Owner decisions 2026-12-10

1. Host: rewrite `spec:review` for steps 3 to 8; `spec:complete` keeps steps 9 and 10.
2. rrf-2 rewrites both ticket commands, `unattended.md`, `launch.md`, the kickoff strings, the `goal.allow` default and the plan template's RED rules.
3. Rerun: the whole `rubric check`; only failing rows reopen; passed judgment scores stand unless the fix touched their files.
4. Goal-run fix round: one round run by `spec:review`; a second fail goes to `review/result.md`, never onto a done ticket's row.
5. Anchors: one committed file per judgment item with a status line, every item flag-only at first; rrf-9 before rrf-4 and rrf-7.
6. Eval scorer: scores saved runs; this repo checks it on a synthetic fixture and the gold manifest's format.
7. Doc checks: a `rubric check --docs` group; `docs-check` moves into it; `docs:verify` leaves `spec:complete` (its removed-name grep becomes a doc check, its claims pass becomes rrf-7's item 5).
8. Hand-offs from rubric-runtime-core: rrf-10 (callers to rubric), rrf-11 (plan feeds the check, with follow-up 15), the gate column and follow-up 16 in rrf-5, follow-up 7 in rrf-2; build order rrf-1, rrf-10, rrf-2, rrf-3, rrf-11, rrf-12, rrf-9, rrf-4, rrf-5, rrf-6, rrf-7, rrf-8.
9. Plugin pin: build and review this spec with the plugin pinned at the plan commit (`.claude/worktrees/plugin-pin`); the new workflow takes over only after it is implemented.

## 5. Reuse

- The overview and plan templates, `plugin/references/specs/templates/overview.md` and `implementation-plan.md` (rrf-1, rrf-2)
- The goal prompt's "re-read this file after a compaction" instruction, `<context_hygiene>` (rrf-2)
- The `rubric` tool: `runtime/rubric/cli.py::cmd_check` (`--test`, `--allow`, `--allow-break`, `--json`), `::cmd_block`, `::cmd_docs_check`, `::cmd_current_state`, `::cmd_spec_status`; `runtime/rubric/result.py::Check`, `::lookup`, `::missing`, `::overall`; `runtime/rubric/block.py::block`; `runtime/rubric/tickets.py::status_check`, `::outside_plan`; `runtime/rubric/docs.py::check`; `runtime/rubric/currentstate.py::check`
- The `reviewer` agent (writes one file) for the graders, the `code-reader` agent for blind reads, the `verifier` agent's reproduce pattern, and the `doc-writer` and `architect` agents
- `plugin/commands/spec/complete.md` Step 2 item 8 (`docs:verify`): its removed-name grep and its claims pass move into rrf-12 and rrf-7
- The eval scaffolding: `scripts/eval_dir.py`, `scripts/eval_common_ground_run.py::score`, `scripts/eval_intake_severity.py::agreement`
- The command-text test suites: `scripts/test-command-rules.sh` (`assert_contains`, `assert_not_contains`), `scripts/test-review-wiring.sh`, `scripts/test-plugin-tree.sh`
- The private `Jeffallan/claude-skills-eval-results` repo for gold data and transcripts (rrf-9)

## 6. Debt in scope

- The run grading its own work through the in-run guard: rrf-2 takes the guard, docs and waiver steps out of the run's commands. Deleting the guard code, hooks and skill stays with guard-removal.
- Docs waivers and their rulings: rrf-6, rrf-7 and rrf-12 replace them with a writer after the code passes, deterministic doc checks and an independent review.
- One-at-a-time triage of every finding: rrf-5 replaces it with the pass rule and bounded fix rounds.
- Step 9 section approval as an attended stop per spec: rrf-8 moves it into the PR review.
- Overviews with no user flows and no user-facing names: rrf-1.
- The plugin calling the guard for commands that moved to rubric: rrf-10.
- `runtime/rubric/tickets.py::outside_plan`'s substring match: rrf-11's `Files:` line.

## 7. Risks

| Risk | Likelihood | Impact | Covered by |
|------|------------|--------|------------|
| The spec's own later tickets and its review run on the commands it rewrites, so the biggest change gets the weakest review | High | High | Owner decision 9: the plugin is pinned at the plan commit for the goal runs and this spec's review and completion |
| Judgment graders gate before anyone knows their error rate | High | Medium | Every item ships flag-only until its eval passes (rrf-9's status lines) |
| Until rrf-9's evals pass, steps 4 and 8 cannot fail a spec, so the flow gates on deterministic checks alone | High | Medium | The reports show flag-only scores to the owner at PR review; rrf-9 and the pilot |
| rrf-2 lands without rrf-3 or with half the ticket commands changed, and every ticket in a goal run blocks | Medium | High | rrf-2 rewrites both ticket commands; rrf-3 follows it directly in the build order |
| A goal run stalls or ends on a second gate fail | High | High | Owner decision 4: `review/result.md`, the run continues, the final report lists it first (rrf-5) |
| System description edits buried in a large PR get approved by merge unread | Medium | High | One checkbox per changed section with its citation and check results (rrf-8) |
| Required tools are missing (lychee, markdownlint-cli2, mmdc and its headless browser) | Medium | Medium | "Not measured" flags the spec and never passes it (rrf-12, rrf-8) |
| Gold sets are far beyond the gold that exists today | High | Medium | Built in the private repo; the bar stays unmeasured until the pilot |
| A gold row leaks into shipped anchors | Low | High | Anchors never quote a gold row; gold stays in the private repo (rrf-9) |
| `guard gate`, `guard decide` and the docs waiver functions in the shared core stay during the shim release while the new flow writes `review/result.md` instead of a rollup | Medium | Medium | The plan step decides what `spec:complete` Step 1 checks during the shim release; guard-removal deletes the rest |

## 8. Linked tickets

Tracker group: none (local tickets from the design notes and the 2026-12-10 interview).

- rrf-1: spec:create acceptance criteria with named tests, edge cases, user-facing names and user flows
- rrf-10: the plugin calls rubric for docs-check, current-state, spec-index, spec-status and docs-drift
- rrf-2: goal run with test, code and a `Ticket:` trailer commit; no guard, no docs, no waivers
- rrf-3: Blocked tickets through `rubric block`
- rrf-11: the plan feeds `rubric check` (`--test`, `--allow`, `--allow-break`, `Files:`), `specsRoot` at HEAD
- rrf-12: the `rubric check --docs` group
- rrf-9: anchors, the eval scorer and the gold manifest format
- rrf-4: judgment code review, scored 0 to 2
- rrf-5: pass or fail, fix rounds, `review/result.md`, rerun rule, the gate column, the README network sentence
- rrf-6: the doc writer step
- rrf-7: docs judgment review by a separate agent
- rrf-8: system description and diagrams with a PR section checklist; the PR

## Completion report

**Result:** every ticket Done (rrf-1 to rrf-12 and fix tickets rubric-review-flow-rv-1 to rv-26), none Blocked. The review passed at round 15 (`review/result.md`); the owner accepted on 2026-12-11.

**Per ticket.** The goal runs delivered the twelve planned tickets: rrf-1 (spec:create writes "Acceptance and flows"), rrf-10 (the plugin calls `rubric` for the moved commands), rrf-2 (the goal run does test, code and a `Ticket:` commit, with no guard), rrf-3 (`rubric block`), rrf-11 (the plan feeds `rubric check`), rrf-12 (the `rubric check --docs` group), rrf-9 (anchors, the grader procedure and the eval scorer), rrf-4 (the anchored code grader), rrf-5 (pass rule, fix rounds, `review/result.md`, the Gate column), rrf-6 (the doc writer step), rrf-7 (the docs graders) and rrf-8 (spec:complete folds the system description, with a PR checklist). The review added 26 fix tickets:

- rv-1 to rv-4, rv-14: the scorer's empty-manifest checks, review text, complexity in this spec's own functions, copied test helpers.
- rv-5, rv-6: the duplication check skips Markdown (owner ruling); changed-line coverage counts a file the coverage report names.
- rv-7, rv-8, rv-13: stale review text, the docs graders' findings, `doc-removed-names` treating the root README.md as a doc, mmdc's own browser.
- rv-9 to rv-12: review time from 1 h 45 to about 3 minutes (parallel suites, named tests only at each parent, one run per commit, a disk cache, red once at the end of `spec:review`, `spec:complete` trusting the result).
- rv-15 to rv-24: goal-run speed (one verify, one GREEN and one summary per ticket, fewer re-reads, no guard-era text, a lean `<finish>`, human-voice after the doc writer, faster end-to-end tests, a fresh process per `run-batches` batch, an LRU-bounded cache keyed by the code tree with `rubric cached`, three flaky tests).
- rv-25, rv-26: every RED test counted and named, a left-out test needs the owner's ruling; rrf-10's vacuous RED test given a real one.

**Deviations.** The owner ruled on 2026-12-10 that the review grades only this spec's commits (`--base c02d17c`), and moved the review's plugin pin three times (to c245513, 9e67ce5 and 1e80b70) so the review ran the rubric this spec built. Decision 17 (RED tests in new files) was Claude's proposal, approved afterwards. Twelve RED-file tests are left out of the red check with the owner's ruling, listed in `review/result.md`.

**Debt paid:** the full-suite-per-parent and separate-coverage-run shortcuts in rubric-runtime-core's red and coverage checks; the goal run's duplicate checks and stop loop; three flaky tests.

**Debt found, and follow-ups** (the plan's Proposed tracker changes): 6, nine semgrep findings in rubric-runtime-core code, must be fixed before v0.6.0; 7, eight functions over CCN 15; 9, the spec-complete-docs eval scorer still scores docs:verify; 10, rubric's cache keeps a run that failed on a flake; 11, retrying a git child killed by a signal (owner decision); 1 and 2, the guard evals and the plugin pin, which guard-removal and this completion take. Docs items on the final head scored D1 1, D2 1, D3 2, D4 2, D5 1, all flag-only. Plan briefs for the next two specs are in the owner's notes (`rubric-review-specs/intake-rubric/` and `guard-removal/`, `plan-brief-2026-12-11.md`).

**Docs at completion.** `guard docs-affected` listed seven docs as pending. `docs/security/authorization.md` gained the OP-043 row (`rubric cached`) and `docs/architecture/data-model.md` the run cache store. The other five need no change: `architecture/file-tree.md` (its rubric claims still hold; the Makefile's xdist flags change none), `domain/user-model.md` (its one rubric claim, `rubric block` refusing under a marker, is unchanged code), `flows/user-flow.md` and `operations/analytics-events.md` (site docs, pending only through `related:`), and `intake-findings.md` (the symbols it cites are unchanged). The system description was folded in its own commit (sections 2 to 8). The plugin pin comes down in this commit: `goal.extraArgs` goes back to the shipped plugin, and the pin worktree is removed after.
