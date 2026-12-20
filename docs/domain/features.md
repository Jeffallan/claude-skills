---
command: intake:document-features
verified: 57c998f5
sources: [runtime/rubric/*.py, scripts/build-rubric.py, scripts/eol_check.py, scripts/skill_baselines.py, scripts/eval_*.py, scripts/test-*.sh, site/scripts/sync-content.mjs, site/src/components/cta-text.ts, Makefile]
related: [architecture/api-reference.md, architecture/data-model.md, domain/user-model.md, domain/glossary.md, security/authorization.md, flows/user-flow.md, system-description.md]
---
# Features

What the repository's own code does today: rubric (the checks a spec branch gets, an intake run's phase checks and observation commands, and the workflow helpers moved from the ticket guard), the maintainer scripts, and the docs site. The ticket guard itself (the marker, the hooks, RED and GREEN evidence, frozen tests, the completion checks and the review gate) was removed in v0.6.0. The `guard` shim that v0.6.0 and v0.6.1 shipped for its callers is gone too, with `runtime/ticket_guard/` (listed under Unreleased in `CHANGELOG.md`). The 71 skills and the workflow commands are Markdown instructions for Claude; the owner's `README.md`, `SKILLS_GUIDE.md` and `docs/WORKFLOW_COMMANDS.md` describe them, and they are not repeated here.

**Sources of truth:** `runtime/rubric/cli.py::add_parser`, `runtime/rubric/cli.py::_add_observations`, `runtime/rubric/cli.py::_add_moved` and `runtime/rubric/cli.py::_add_launcher` (rubric's 23 subcommands), `Makefile` (every maintainer entry point), `site/scripts/sync-content.mjs` and `site/astro.config.mjs` (the site).

## Summary

| Feature | Area | Key files |
|---|---|---|
| Branch checks | Rubric | `runtime/rubric/cli.py`, `runtime/rubric/result.py` |
| Cached runs | Rubric | `runtime/rubric/cli.py`, `runtime/rubric/gitutil.py` |
| Intake observations and verdicts | Rubric | `runtime/rubric/observations.py` |
| Blocking a ticket | Rubric | `runtime/rubric/block.py`, `runtime/rubric/plan.py` |
| Owner decisions | Rubric | `runtime/rubric/decisions.py` |
| Metrics | Rubric | `runtime/rubric/metrics.py` |
| Doc drift and consistency | Rubric | `runtime/rubric/docs.py`, `runtime/rubric/currentstate.py` |
| Spec status and index | Rubric | `runtime/rubric/specstatus.py`, `runtime/rubric/specindex.py` |
| Headless batches | Rubric | `runtime/rubric/batches.py` |
| Launch command | Rubric | `runtime/rubric/batches.py` |
| Plan check | Rubric | `runtime/rubric/plan.py` |
| Table tallies | Rubric | `runtime/rubric/tally.py` |
| Tracker snapshot | Rubric | `runtime/rubric/tracker.py` |
| Next actions | Rubric | `runtime/rubric/actions.py` |
| Version | Rubric | `runtime/rubric/__main__.py`, `runtime/rubric/gitutil.py` |
| Archive build and staleness check | Scripts | `scripts/build-rubric.py` |
| Baseline end-of-support check | Scripts | `scripts/skill_baselines.py`, `scripts/eol_check.py` |
| Eval scorers | Scripts | `scripts/eval_*.py` |
| Repository test suites | Scripts | `scripts/test-*.sh` |
| Content sync | Site | `site/scripts/sync-content.mjs` |
| Call-to-action placement | Site | `site/src/components/cta-text.ts`, `site/src/middleware.ts` |
| Social cards and structured data | Site | `site/src/pages/og/[...route].ts`, `site/src/routeData.ts` |

## Rubric

The operations behind each feature are listed by id in [api-reference.md](../architecture/api-reference.md).

### Branch checks
`rubric check` runs the gating checks on the committed branch against the merge base, or the ref `--base` names. With no `--base`, the merge base is taken with the branch's recorded `specBase` (`git config branch.<branch>.specBase`, which `spec:triage` writes), so a spec stacked on another spec branch is compared with that branch; when it is unset, or names no commit (a stderr note says so), it is taken with `origin/HEAD`, `main` or `master` (`runtime/rubric/metrics.py::default_base`). `rubric metrics` uses the same default. A `--base` that is not one commit, or that is not reachable from that recorded spec base or default branch, is refused with exit 2 by both commands (`runtime/rubric/cli.py::_base`). The changed-lines coverage check leaves out an unmeasured changed file that matches a `rubric.coverageExclude` pattern as committed at the base, never as the branch sets it; an empty, absolute or all-wildcard pattern, or one with a `..` part or a backslash, is ignored with a note (`runtime/rubric/coverage.py::changed_lines_check`, `runtime/rubric/coverage.py::split_exclusions`). The result is failed when a gating check failed, flagged when a gating check was not measured, and passed otherwise (exit 0, 1 or 3). The archive `rubric.pyz` also carries the commands below and `intake-check`, the phase check runner of an intake run (exit 4 on a hard stop, `back to:` and `blocked:` lines on a fail; `runtime/rubric/cli.py::cmd_intake_check`). `spec:review` runs it (and `rubric check --docs` for the docs step), `spec:complete` reruns it, before the PR, only when code changed since the review's result, and the goal run calls it through `spec:review` in its `<finish>` steps. `make rubric-tools` installs the analysis tools at the versions rubric pins, for its tests (`scripts/install-rubric-tools.sh`). Implemented in `runtime/rubric/cli.py::cmd_check` and `runtime/rubric/result.py::overall`.

### Cached runs
`rubric cached -- <command>` runs a command, or replays the run it kept for the same command on the same working-tree code: the kept output, a `rubric cached: reused a run from <time>` line on stderr, and the kept exit code. `--no-cache` runs it again. `rubric intake-check` runs its suite through the same store, so a suite either one ran is the other's hit. Implemented in `runtime/rubric/cli.py::cmd_cached` and `runtime/rubric/gitutil.py::cached_run`.

### Intake observations and verdicts
Five commands carry intake's observe-then-judge flow (`plugin/references/intake/observations.md`). A doc writer records what the code does in `docs/intake-observations/<slug>.json`, an `adjudicator` agent (`plugin/agents/adjudicator.md`) writes one verdict per observation to `<slug>.verdicts.json`, and rubric files the verdicts.

- `rubric intake-observations [slug]` checks the observation files' schema and unique ids. Each code citation a doc makes that no observation of that doc names is printed as a `flag-only:` line, which never fails (`runtime/rubric/observations.py::check_observations`).
- `rubric intake-verdicts [slug]` requires one complete verdict per observation id, no extra ids, and each `same_as` on the same `where` (`runtime/rubric/observations.py::check_verdicts`).
- `rubric intake-file` writes the findings tracker's entry for each defect, one `F-NNN` per cited symbol (the observation's `where`) with one issue per distinct title. It keeps `ids.json`, so a finding keeps its number through reruns, adds each `unknown` verdict to the tracker's Open questions, writes `debt.md` from the `debt` verdicts, and fills each doc's Gotchas between its markers (`runtime/rubric/observations.py::file`).
- `rubric intake-route-tests` writes `routes.json`, each testing item's defect ids, leaving out a defect whose test layer is `evidence` (`runtime/rubric/observations.py::routes`).
- `rubric intake-test-results` applies the testing items' results: `confirms` marks the verdict confirmed and names the test in the finding, and `contradicts` goes to `readjudicate.json` for an adjudicator to rule again. It writes nothing while a routed id has no result (`runtime/rubric/observations.py::test_results`).

Each exits 0 when clean, 1 with one line per problem, and 2 when `docs/intake-observations/` or the named file is missing. Each write depends only on the files under `docs/intake-observations/`, so a second run with the same inputs changes nothing. `rubric intake-check docs` and `rubric intake-check tests-and-findings` read the same files (`runtime/rubric/intake.py::CHECKS`). They are OP-046 to OP-050 in [api-reference.md](../architecture/api-reference.md).

### Blocking a ticket
`rubric block` saves the ticket's uncommitted work as a patch and a tarball under `<git-dir>/rubric/blocked/`, resets the tree to HEAD (a `--start` that is not HEAD refuses), marks the ticket Blocked in the plan with the reason, and commits the Blocked row. The plan is kept through the reset. Of the spec's `assumptions.md`, when the file exists at HEAD, only the changed-assumption rows the ticket added are kept and the rest of the file is restored; a file the ticket created is kept whole (`runtime/rubric/plan.py::keep_added_rows`). When that restore drops another edit, the ticket's copy is saved beside the patch as `<ticket>-assumptions.md`. A `marker.json` the v0.5.4 guard left does not stop it. The commit refuses an `assumptions.md` that is deleted, lacks a changed-assumption row HEAD has, or changes a row of its planning table (`runtime/rubric/plan.py::_refuse_assumptions_edits`). When the commit fails, the error names the saved files and says the row is staged. Implemented in `runtime/rubric/block.py::block`.

### Owner decisions
`rubric decide <id> <status> --spec <spec-name>` records an owner's ruling on a finding, a PR-feedback row, a Blocked ticket or a changed assumption in the decisions store, which every worktree of the repository shares. It refuses without `--spec`, and refuses an id the spec does not hold. A `revoke` is recorded without that lookup. Every ruling it records is bound to a kind and a digest of what the owner ruled on; a `revoke` carries neither and withdraws the id's earlier decisions (`runtime/rubric/decisions.py::subjects`). A finding's digest leaves out its status, verdict, evidence and cost. `rubric decisions export` writes a spec's records to its `review/decisions.jsonl`, or with `--out` to another path, and `rubric decisions import` adds the committed records this clone's store lacks. No rubric check reads the store: `spec:review` shows the exported records beside the committed file, flag-only. Goal runs are kept out of `decide` and `decisions import` by the deny rules of a goal launch, not by the code. Implemented in `runtime/rubric/decisions.py::decide`, `runtime/rubric/decisions.py::export` and `runtime/rubric/decisions.py::import_`.

### Metrics
`rubric metrics` runs whichever of jscpd, knip, vulture and lizard are installed on the files the spec branch changed and writes `review/metrics.md`; it exits 3 when code changed and none ran. Implemented in `runtime/rubric/metrics.py::report`.

### Doc drift and consistency
For docs with intake frontmatter, rubric lists the docs with a cited symbol whose definition changed since their `verified:` commit (a file that only matches a `sources:` pattern is printed as a note, not as drift; when the `verified:` commit is not an ancestor of HEAD, as after a squash merge, it compares that commit's tree with HEAD instead, treats the commit that lands the audited copy as no hand edit, and prints a `warning:` line naming the doc), and broken `related:` links or citations. A citation the doc lists under `example-citations:` in its frontmatter is skipped by the consistency check as an illustration. `rubric current-state` compiles the system description's components, the open findings and the docs drift into `current-state.json`. Implemented in `runtime/rubric/docs.py::drift`, `runtime/rubric/docs.py::check` and `runtime/rubric/currentstate.py::build`.

### Spec status and index
`rubric spec-status`, which `spec:status` calls, reports where each spec stands by reading each spec branch, with a Gate column read from each spec's `review/result.md`: its result word, or `blocked <n>` counting only the rows under its `## Blocked` heading, up to the next `## ` heading (`runtime/rubric/specstatus.py::review_gate`). When the v0.5.4 guard's `marker.json` is still in the git directory, it warns once and prints the `rm` command that deletes it (`runtime/rubric/cli.py::cmd_spec_status`). `rubric spec-index` writes the specs index from the spec overviews, or with `--check` reports a stale one. Implemented in `runtime/rubric/specstatus.py::collect` and `runtime/rubric/specindex.py::build`.

### Headless batches
`rubric run-batches` works a spec's tickets a few at a time, each batch in a fresh headless Claude session, with a fixed list of denied tools (`runtime/rubric/batches.py::DENY`, which includes `git config`, since it sets the recorded spec base) and, when `text.ticketsDir` is set, an edit rule relative to the checkout root that keeps the text tracker's ticket folder out of reach (`runtime/rubric/batches.py::_edit_denies`). A `text.ticketsDir` that is absolute, has a `..` part, holds a pattern character or names the repository root is refused (`runtime/rubric/batches.py::tickets_dir`). It stops when every ticket is Done or Blocked, on a `BLOCKED:` message, or when a batch settles nothing. Like `rubric launch`, it exits 1 before starting a session when `uv` is not on PATH. Implemented in `runtime/rubric/batches.py::run_batches`.

### Launch command
`rubric launch` prints the shell command that starts a goal run over a spec, whole spec or next batch, with the flags `rubric run-batches` passes, so nobody fills one in by hand. The command starts with `cd "$(git rev-parse --show-toplevel)" && `, because the ticket-folder edit rule is relative to where `claude` starts (`runtime/rubric/batches.py::CD_TOP`). It starts no session. It exits 1 without printing a command when `uv` is not on PATH, since the goal run calls rubric through `uv run` (`runtime/rubric/batches.py::_spec_files`). Implemented in `runtime/rubric/batches.py::launch`.

### Plan check
`rubric plan-check` reads a spec's plan before a run. It reports a pending ticket's section that lacks a required line or acceptance criteria, a `Type` other than `test`, `test-gap`, `stand-in` or `refactor`, a `RED files:` path the test patterns (`rubric.testPatterns`) do not match, a `Skill` naming a fullstack-dev-skills skill with no folder in the plugin's skills folder (another plugin's skill is a warning), a dependency that runs later in the Execution Order, a ticket that only one of the two tables has, a Readiness word the spec's overview must not carry, a Ready ticket in that overview with no plan row (`runtime/rubric/plan.py::readiness_problems`), and a goal prompt whose ticket list differs from the plan. It no longer asks for a `Proved:` line. It also warns on stderr, without changing the exit code, about a `grep` or `git grep` that must find nothing (a `!` before it, or a word such as "nothing" on its line) in a pending ticket's section, the plan's Verification row or the goal prompt, when a file in the spec's own folder matches its pattern and the command's paths reach that folder: the spec's docs quote the pattern, so the check can never pass. The warning names the place, the command and one matching file, and suggests scoping the command to the code paths or excluding the specs root (`runtime/rubric/plan.py::grep_warnings`). It writes nothing. Implemented in `runtime/rubric/plan.py::check`.

### Table tallies
`rubric tally` counts the verdict rows of a Markdown table and refuses a table with a missing, repeated or unknown ID or verdict. With `--sequence`, which requires `--count` (exit 2 without it), it also refuses a table it did not read whole: one with no rows, a numbered row outside the table it counted, a numbered id in another table's ID column, or a row count that differs from `--count`. An id that differs only in letter case or leading zeros is the same id. `--decisions` also refuses a Decision cell its verdict does not allow, and `--kinds` a Kind cell outside the listed kinds (`runtime/rubric/tally.py::decisions`, `runtime/rubric/tally.py::kinds`). With `--sequence`, a table inside a code fence or an HTML comment is not counted; without it, the first matching table is counted wherever it sits. The fence rule (backticks or tildes at any indentation, closed only by a line of the same character at least as long) is `runtime/rubric/plan.py::fenced`, shared with the component compile. The workflow commands quote their counts from it. Implemented in `runtime/rubric/tally.py::rows` and `runtime/rubric/tally.py::unread`.

### Tracker snapshot
`rubric tickets --json` prints the configured tracker's open tickets and its spec groups as a `tickets.v1` document (`plugin/runtime/schemas/tickets.v1.json`), with no ticket body and no run time, so two reads of an unchanged tracker print the same bytes. It reads the tracker keys as committed at HEAD. For GitHub, groups are the issues labelled `spec` and tickets are the open issues without it, grouped by their parent issue (`runtime/rubric/tracker.py::github`); Jira gives the open non-Epic issues of `jira.project` with the project's Epics as groups (`runtime/rubric/tracker.py::jira`); Linear gives the open issues of `linear.team` with the team's projects as groups (`runtime/rubric/tracker.py::linear`); the text tracker is read through tiki or Backlog.md, whichever the first word of `text.instructions` names, and needs `text.ticketsDir` (`runtime/rubric/tracker.py::text`). Jira and Linear credentials come from the environment only (`JIRA_EMAIL` and `JIRA_API_TOKEN`, `LINEAR_API_KEY`). It writes nothing. It exits 2 outside a repository, on a config it can't read or a tracker with no reader, and 1 when the tracker read fails. Implemented in `runtime/rubric/cli.py::cmd_tickets` and `runtime/rubric/tracker.py::read`.

### Next actions
`rubric next --json` prints, offline, what can run next in the repository as a `next.v1` document (`plugin/runtime/schemas/next.v1.json`): an `intake` action when HEAD has no `current-state.json`, then each spec's step from its state (`create`, `goal` with `goal-batch`, `review` or `complete`; `runtime/rubric/actions.py::STEP_OF`). Each action carries its prompt, whether it runs attended or unattended, and, for the goal actions, the `claude` flags a goal launch passes, built from the settings committed at HEAD (`runtime/rubric/actions.py::_goal_actions`). With `--tickets <file>`, a file `rubric tickets --json` wrote, it adds a `create` action for each open, kebab-case tracker group with no plan yet, and one `triage` action listing the open tickets of a completed spec and the ungrouped tickets in no active plan (`runtime/rubric/actions.py::_tracker_actions`). A snapshot over 10 MiB, not JSON or not a `tickets.v1` document is refused. It writes nothing, and every refusal exits 2. Implemented in `runtime/rubric/cli.py::cmd_next` and `runtime/rubric/actions.py::build`.

### Version
`rubric --version` prints the `version` in the plugin's `.claude-plugin/plugin.json`, read beside the archive, or from `plugin/` when rubric runs from source, and exits 2 naming the file when it can't read it. Implemented in `runtime/rubric/__main__.py::_Version` and `runtime/rubric/gitutil.py::plugin_version`.

## Scripts

### Archive build and staleness check
`make rubric` packs the `rubric` package under `runtime/` into one runnable archive with fixed timestamps, `rubric.pyz`; `--entry` and `--package` choose another entry point and packages. `make rubric-check` fails when the files inside the committed archive differ from the source. Implemented in `scripts/build-rubric.py::build` and `scripts/build-rubric.py::current`.

### Baseline end-of-support check
`scripts/skill_baselines.py::read_baselines` collects the product versions skills name in their `baseline:` metadata. `scripts/eol_check.py::check` rates each against endoflife.date as supported, inside a 90-day warning window, past end of support, or not checked, and writes a Markdown report. The weekly workflow turns the result into one tracking issue.

### Eval scorers
Each eval in `evals/` has one or more scorers. A scorer reads a finished run (a repository, transcripts, a gold set) and prints pass or fail per check. `scripts/eval_intake_run.py` scores an intake run like the one that wrote this doc. `scripts/eval_dir.py` reads an eval directory's `eval.json`, and `scripts/eval_common.py` holds the helpers the scorers share, the goal-transcript checks among them. `scripts/eval_judgment_run.py` scores saved runs of `spec:review`'s judgment graders instead, as a catch rate, a false-flag rate and Cohen's kappa per item (`scripts/eval_judgment_run.py::score`).

### Repository test suites
Twelve shell suites check the things no unit test can: that the Makefile targets exist, that the plugin tree is complete, that each command links its doc, that doc links resolve, that the command files keep their rules, that each scorer passes and fails on synthetic runs, and that the prettier commit hook pins the site's prettier version. `make test` runs them after the two pytest suites, locally and in CI.

## Site

### Content sync
Before every build, the root docs, the workflow pages and each skill's `SKILL.md` are copied into Starlight's content folder, with the docs backlink and the credit line stripped. Configured in `site/scripts/sync-content.mjs`; the copying is done by the handbook's `site-sync` piece.

### Call-to-action placement
Each page gets the contact call to action in the hero, before the first second-level heading, at the end, or nowhere, by its path. Reference pages get none. Implemented in `site/src/components/cta-text.ts::ctaFor`, `site/src/middleware.ts::onRequest` and `site/src/components/Footer.astro`.

### Social cards and structured data
Every docs page gets an og:image card and a JSON-LD graph, both built by the handbook's `site-seo` piece and wired in `site/src/pages/og/[...route].ts` and `site/src/routeData.ts`.

## State machines

### Ticket status in the plan
State field: the Status cell of the ticket's row in the plan's Completion Status table. rubric writes one value, Blocked (`runtime/rubric/plan.py::set_status`, called from OP-041). Done and Already done (`runtime/rubric/plan.py::FINISHED`) are written by the workflow commands editing the plan, not by rubric code.

### Review row
State field: the status of a row in `review/rollup.md`. Owner statuses are `wontfix`, `rejection-accepted`, `accepted` and, for PR feedback, `answered` (`runtime/rubric/decisions.py::STATUSES`), recorded through OP-007 or OP-009. Since v0.6.0 no rubric command acts on an owner status: the store is exported and shown to the owner.

## Project invariants

INV-1 to INV-6 are the intake defaults; the project's own start at INV-7. INV-7, INV-8 and INV-10 belonged to the ticket guard and went with it in v0.6.0; their ids are not reused.

| Id | Invariant | Evidence of intent | Operations that must uphold it | Findings |
|----|-----------|--------------------|-------------------------------|----------|
| INV-9 | Owner decisions are never recorded during a goal run | the `decide` and `decisions import` entries of `runtime/rubric/batches.py::DENY` | OP-007, OP-009, OP-025, OP-033, OP-052 | F-006; since v0.6.0 the deny rules are the only control |
| INV-11 | The shipped archive always matches `runtime/` | `scripts/build-rubric.py::main` with `--check`, run first by `make test` | the build | none |
| INV-12 | One product's fetch or payload error does not stop the baseline check | the comment in `scripts/eol_check.py::check` | the weekly job | none (F-002, fixed in #402) |

## Gotchas for implementers

- INV-9 holds only for sessions a goal launch starts. A session started by hand gets no deny rules, and since the launcher-interface spec no edit rule covers the store either, so a direct write to `decisions.jsonl` is not denied.
- The decisions store lives under `.git`, so nothing in it survives a fresh clone except what `rubric decisions export` copied out.
- The site pages are built from files elsewhere in the repository. Editing a page under `site/src/content/docs/` is undone by the next sync, except `index.mdx` and `privacy.md`.

## Accuracy audit

- 2026-11-28, follow-up: the `sources:` globs were narrowed. `scripts/*.py` also matched `scripts/tests/`, because `*` crosses folders, so `guard docs-drift` listed this doc as soon as intake added tests there. No claim changed.
- 2026-11-28, at a7f7548. Each feature was matched to a subcommand, a Makefile target or a site file, and each cited symbol was checked to exist. The count of shell suites was taken from the `test` target of `Makefile`. The state fields were found by searching `runtime/ticket_guard/` for status constants and for writers of the plan and the marker. Behavior of `boundary.py`, `review.py`, `docs.py`, `specstatus.py` and `specindex.py` is described from their function names, help text and call sites; their bodies were not traced line by line. Findings raised: none new; INV-12 cites F-002.
- 2026-12-03, at a5d98bc, after the merge with `main`. A partial pass: only the statements that the fixes for the intake findings changed were rewritten (the RED rule, the shared decisions store, the archive check, the count of shell suites and INV-10), each checked against the code or test named. The rest of the doc was not re-verified, so `verified:` still names the earlier commit.
- 2026-12-07, at 606a0ea, ticket 512. A full pass by a read-only agent, whose report was checked against the code before each edit. Each feature paragraph, state machine row and invariant was compared with the symbols it cites, and every citation was resolved. Eleven statements changed: the marker's clean-tree and branch conditions, RED for a `refactor` ticket (the feature paragraph, the transition row and INV-7), the command the stop check reruns, what `guard block` commits and keeps, the gate's refusals, the scope of `example-citations:`, the drift list in the compiled state, the scorers per eval, the owner statuses and `revoke`, and the INV-10 gotcha, which contradicted the INV-10 row. Some of these passages were edited by hand after the first audit and are corrected like any other claim. One feature was added, table tallies (`guard tally`). The paragraph on doc drift carries edits from tickets 509 and 510. Left for the owner, since each is a feature with no section here: `guard commit-plan`, `guard docs-checked` and `guard docs-waivers`, `guard decisions export` and `import`, the spec-level recheck and `guard current-state --check`. Not checked: the site features beyond their wiring files, and what each shell suite checks.
- 2026-12-07, at 3c1d7c0, ticket 528. A partial pass: the Test file listing feature was added, and INV-7 follows ticket 532. Nothing else in the doc was re-checked.
- 2026-12-08, ticket current-state-and-drift-rv-13, on the working tree after 595001e. A partial pass: the decision sentences of the review gate paragraph and the Review row state field, read against `decide` of the guard's decisions module, `KINDS` of the guard's decisions module, `standing` of the guard's decisions module and `gate` of the guard's review module. The owner statuses now cite `KINDS` of the guard's decisions module. The rest of the doc was not re-verified, so `verified:` still names the earlier commit.
- 2026-12-12, spec guard-removal, on the working tree after 3771aa3. The guard features that went with the ticket guard (the marker, RED and GREEN evidence, frozen tests, the stop check, compaction recovery, the completion checks, the review gate and rollup, and the test file listing) were removed, with the Ticket evidence state machine and INV-7, INV-8 and INV-10. The features moved to rubric were rewritten against `runtime/rubric/cli.py::_add_moved` and their handlers; the Guard shim feature was read against the shim's `main`. The suite count was taken again from the `test` target of `Makefile` (twelve), and the skill count from `plugin/skills/` (71). The site features were not re-checked.
- 2026-12-18, on `release/v0.6.2-prep`. A partial pass for the removal of the `guard` shim: the Guard shim feature and its table row went with `runtime/ticket_guard/`, and the archive build feature and INV-11 were read against `scripts/build-rubric.py` and `Makefile`. Nothing else was re-checked.
- 2026-12-18, on `release/v0.6.2-prep`, for #562. The plan-check paragraph gained the warning about a grep that can never pass, read against `runtime/rubric/plan.py::grep_warnings`. Nothing else was re-checked.
- 2026-12-18, at 87782b6, a rerun after `rubric docs-drift` reported the doc as edited outside the workflow since 606a0ea and citing a changed `runtime/rubric/specstatus.py::review_gate`. The commits since 606a0ea that edited the doc were read, with this branch's code commits after v0.6.1 (the shim removal, #562, #563, the overall-coverage, spec-status and check:final fixes). v0.6.0's release commit added `runtime/rubric/` whole, so its code was read at HEAD, not as a diff, and each feature paragraph was read again against the symbols it cites and the parser in `runtime/rubric/cli.py`. The hand edits for the shim removal and #562 hold and were kept. Changed: the intro, which said the shim went "in the release after" v0.6.0 when v0.6.1 still shipped it; the spec status paragraph, for the Blocked count; the launch and batches paragraphs, which now say both refuse without `uv`; the plan check paragraph, which left out the Type, acceptance criteria, skill folder and readiness problems `runtime/rubric/plan.py::check` reports; and the tally paragraph, for `--decisions` and `--kinds`. Added: Cached runs (`rubric cached`) and Intake observations and verdicts (the five `rubric intake-*` commands), two features the doc had no section for. The overall-coverage and `description-repeats` fixes change no claim here. Not checked: the site features beyond their wiring files, and what each shell suite checks. This repository's intake predates observation files, so none was written and `rubric intake-observations` was not run. The five `rubric intake-*` commands are missing from the `## Operations` inventory of `api-reference.md`; that doc is not this command's to edit, so the gap is reported for its owner. Observations recorded: none.
- 2026-12-19, at 57c998f5, a rerun after `rubric docs-drift` reported the doc citing changed definitions since 87782b6 (not an ancestor of this branch, so its tree was compared with HEAD). The diff of `runtime/rubric/` from 87782b6 to HEAD was read whole, with the Makefile, the scripts and `site/scripts/sync-content.mjs`. Changed: the subcommand count in Sources of truth (23, counted from the parser); Branch checks, for the refused `--base` and `rubric.coverageExclude`; Intake observations, whose sentence that the five commands had no operation id was false (they are OP-046 to OP-050); Blocking a ticket, for the planning-table refusal; Headless batches and Launch command, for the removed decision-store edit rule, the `git config` deny, the relative ticket-folder rule and the `cd` prefix; INV-9, which cited an edit rule on the store that `_edit_denies` no longer adds; and the INV-9 gotcha, a hand-written bullet the same change made false. Added: Tracker snapshot (`rubric tickets`), Next actions (`rubric next`) and Version (`rubric --version`), with their summary rows. Checked and unchanged: the default base, the assumptions copy `rubric block` saves, the doc drift paragraph, the tally fence and comment rule, the plan check, and the twelve shell suites in the `test` target. Not checked: the site features beyond their wiring files, and what each shell suite checks. Observations: none written, since this repository's intake predates observation files; the INV-9 control that went with the store edit rule is reported for the owner.
