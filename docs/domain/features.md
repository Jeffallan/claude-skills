---
command: intake:document-features
verified: 606a0ea
sources: [runtime/ticket_guard/*.py, runtime/rubric/*.py, scripts/build-guard.py, scripts/eol_check.py, scripts/skill_baselines.py, scripts/eval_*.py, scripts/test-*.sh, site/scripts/sync-content.mjs, site/src/components/cta-text.ts, Makefile]
related: [architecture/api-reference.md, architecture/data-model.md, domain/user-model.md, domain/glossary.md, security/authorization.md, flows/user-flow.md, system-description.md]
---
# Features

What the repository's own code does today: rubric (the checks a spec branch gets, and the workflow helpers moved from the ticket guard), the `guard` shim left for v0.5.4 callers, the maintainer scripts, and the docs site. The ticket guard itself (the marker, the hooks, RED and GREEN evidence, frozen tests, the completion checks and the review gate) was removed in v0.6.0. The 71 skills and the workflow commands are Markdown instructions for Claude; the owner's `README.md`, `SKILLS_GUIDE.md` and `docs/WORKFLOW_COMMANDS.md` describe them, and they are not repeated here.

**Sources of truth:** `runtime/rubric/cli.py::add_parser` (rubric's subcommands), `runtime/ticket_guard/cli.py::main` (the shim), `Makefile` (every maintainer entry point), `site/scripts/sync-content.mjs` and `site/astro.config.mjs` (the site).

## Summary

| Feature | Area | Key files |
|---|---|---|
| Branch checks | Rubric | `runtime/rubric/cli.py`, `runtime/rubric/result.py` |
| Blocking a ticket | Rubric | `runtime/rubric/block.py`, `runtime/rubric/plan.py` |
| Owner decisions | Rubric | `runtime/rubric/decisions.py` |
| Metrics | Rubric | `runtime/rubric/metrics.py` |
| Doc drift and consistency | Rubric | `runtime/rubric/docs.py`, `runtime/rubric/currentstate.py` |
| Spec status and index | Rubric | `runtime/rubric/specstatus.py`, `runtime/rubric/specindex.py` |
| Headless batches | Rubric | `runtime/rubric/batches.py` |
| Launch command | Rubric | `runtime/rubric/batches.py` |
| Plan check | Rubric | `runtime/rubric/plan.py` |
| Table tallies | Rubric | `runtime/rubric/tally.py` |
| Guard shim | Guard | `runtime/ticket_guard/cli.py` |
| Guard build and staleness check | Scripts | `scripts/build-guard.py` |
| Baseline end-of-support check | Scripts | `scripts/skill_baselines.py`, `scripts/eol_check.py` |
| Eval scorers | Scripts | `scripts/eval_*.py` |
| Repository test suites | Scripts | `scripts/test-*.sh` |
| Content sync | Site | `site/scripts/sync-content.mjs` |
| Call-to-action placement | Site | `site/src/components/cta-text.ts`, `site/src/middleware.ts` |
| Social cards and structured data | Site | `site/src/pages/og/[...route].ts`, `site/src/routeData.ts` |

## Rubric

The operations behind each feature are listed by id in [api-reference.md](../architecture/api-reference.md).

### Branch checks
`rubric check` runs the gating checks on the committed branch against the merge base, or the ref `--base` names. The result is failed when a gating check failed, flagged when a gating check was not measured, and passed otherwise (exit 0, 1 or 3). The archive `rubric.pyz` also carries the commands below and `intake-check`, the phase check runner of an intake run (exit 4 on a hard stop, `back to:` and `blocked:` lines on a fail; `runtime/rubric/cli.py::cmd_intake_check`). `spec:review` runs it (and `rubric check --docs` for the docs step), `spec:complete` reruns it, before the PR, only when code changed since the review's result, and the goal run calls it through `spec:review` in its `<finish>` steps. `make rubric-tools` installs the analysis tools at the versions rubric pins, for its tests (`scripts/install-rubric-tools.sh`). Implemented in `runtime/rubric/cli.py::cmd_check` and `runtime/rubric/result.py::overall`.

### Blocking a ticket
`rubric block` saves the ticket's uncommitted work as a patch and a tarball under `<git-dir>/rubric/blocked/`, resets the tree to HEAD (a `--start` that is not HEAD refuses), marks the ticket Blocked in the plan with the reason, and commits the Blocked row. The plan is kept through the reset. Of the spec's `assumptions.md`, when the file exists at HEAD, only the changed-assumption rows the ticket added are kept and the rest of the file is restored; a file the ticket created is kept whole (`runtime/rubric/plan.py::keep_added_rows`). A `marker.json` the v0.5.4 guard left does not stop it. When the commit fails, the error names the saved files and says the row is staged. Implemented in `runtime/rubric/block.py::block`.

### Owner decisions
`rubric decide <id> <status> --spec <spec-name>` records an owner's ruling on a finding, a PR-feedback row, a Blocked ticket or a changed assumption in the decisions store, which every worktree of the repository shares. It refuses without `--spec`, and refuses an id the spec does not hold. A `revoke` is recorded without that lookup. Every ruling it records is bound to a kind and a digest of what the owner ruled on; a `revoke` carries neither and withdraws the id's earlier decisions (`runtime/rubric/decisions.py::subjects`). A finding's digest leaves out its status, verdict, evidence and cost. `rubric decisions export` writes a spec's records to its `review/decisions.jsonl`, or with `--out` to another path, and `rubric decisions import` adds the committed records this clone's store lacks. No rubric check reads the store: `spec:review` shows the exported records beside the committed file, flag-only. Goal runs are kept out of `decide` and `decisions import` by the deny rules of a goal launch, not by the code. Implemented in `runtime/rubric/decisions.py::decide`, `runtime/rubric/decisions.py::export` and `runtime/rubric/decisions.py::import_`.

### Metrics
`rubric metrics` runs whichever of jscpd, knip, vulture and lizard are installed on the files the spec branch changed and writes `review/metrics.md`; it exits 3 when code changed and none ran. Implemented in `runtime/rubric/metrics.py::report`.

### Doc drift and consistency
For docs with intake frontmatter, rubric lists the docs with a cited symbol whose definition changed since their `verified:` commit (a file that only matches a `sources:` pattern is printed as a note, not as drift), and broken `related:` links or citations. A citation the doc lists under `example-citations:` in its frontmatter is skipped by the consistency check as an illustration. `rubric current-state` compiles the system description's components, the open findings and the docs drift into `current-state.json`. Implemented in `runtime/rubric/docs.py::drift`, `runtime/rubric/docs.py::check` and `runtime/rubric/currentstate.py::build`.

### Spec status and index
`rubric spec-status`, which `spec:status` calls, reports where each spec stands by reading each spec branch, with a Gate column read from each spec's `review/result.md` (`runtime/rubric/specstatus.py::review_gate`). When the v0.5.4 guard's `marker.json` is still in the git directory, it warns once and prints the `rm` command that deletes it (`runtime/rubric/cli.py::cmd_spec_status`). `rubric spec-index` writes the specs index from the spec overviews, or with `--check` reports a stale one. Implemented in `runtime/rubric/specstatus.py::collect` and `runtime/rubric/specindex.py::build`.

### Headless batches
`rubric run-batches` works a spec's tickets a few at a time, each batch in a fresh headless Claude session, with a fixed list of denied tools and the edit rules that keep the decision store and the text tracker's ticket files out of reach. It stops when every ticket is Done or Blocked, on a `BLOCKED:` message, or when a batch settles nothing. Implemented in `runtime/rubric/batches.py::run_batches`.

### Launch command
`rubric launch` prints the shell command that starts a goal run over a spec, whole spec or next batch, with the flags `rubric run-batches` passes, so nobody fills one in by hand. It starts no session. Implemented in `runtime/rubric/batches.py::launch`.

### Plan check
`rubric plan-check` reads a spec's plan before a run. It reports a ticket section that lacks a required line, a `RED files:` path the test patterns (`rubric.testPatterns`) do not match, a dependency that runs later in the Execution Order, a ticket that only one of the two tables has, and a goal prompt whose ticket list differs from the plan. It no longer asks for a `Proved:` line. It writes nothing. Implemented in `runtime/rubric/plan.py::check`.

### Table tallies
`rubric tally` counts the verdict rows of a Markdown table and refuses a table with a missing, repeated or unknown ID or verdict. With `--sequence`, which requires `--count` (exit 2 without it), it also refuses a table it did not read whole: one with no rows, a numbered row outside the table it counted, a numbered id in another table's ID column, or a row count that differs from `--count`. An id that differs only in letter case or leading zeros is the same id. With `--sequence`, a table inside a code fence is not counted; without it, the first matching table is counted wherever it sits. The fence rule (backticks or tildes at any indentation, closed only by a line of the same character at least as long) is `runtime/rubric/plan.py::fenced`, shared with the component compile. The workflow commands quote their counts from it. Implemented in `runtime/rubric/tally.py::rows` and `runtime/rubric/tally.py::unread`.

## Guard

### Guard shim
`guard.pyz` stays in the plugin for one release so that a goal prompt or a settings file saved under v0.5.4 still gets an answer. A removed command prints `the ticket guard was removed in v0.6.0` and exits 0, `guard gate` also names `spec:review` and exits 1, `guard hook` prints nothing, and a moved command prints `moved to rubric <cmd>` on stderr and runs the rubric command with the same arguments and exit code. Implemented in `runtime/ticket_guard/cli.py::main`.

## Scripts

### Guard build and staleness check
`make guard` packs `runtime/` into two runnable archives with fixed timestamps: `guard.pyz` and `rubric.pyz`, each with its own entry point (`--entry`) and packages (`--package`). With no `--package`, the script bundles `ticket_guard` and `rubric`, since the shim forwards moved commands to the `rubric` package in the same process. `make guard-check` fails when the files inside either committed archive differ from the source. Implemented in `scripts/build-guard.py::build` and `scripts/build-guard.py::current`.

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
| INV-9 | Owner decisions are never recorded during a goal run | the `decide` and `decisions import` entries of `runtime/rubric/batches.py::DENY`, and the edit rule on the store from `runtime/rubric/batches.py::_edit_denies` | OP-007, OP-009, OP-025, OP-033 | F-006; since v0.6.0 the deny rules are the only control |
| INV-11 | The shipped archives always match `runtime/` | `scripts/build-guard.py::main` with `--check`, run first by `make test` | the build | none |
| INV-12 | One product's fetch or payload error does not stop the baseline check | the comment in `scripts/eol_check.py::check` | the weekly job | none (F-002, fixed in #402) |

## Gotchas for implementers

- INV-9 holds only for sessions a goal launch starts. A session started by hand gets no deny rules, and a Bash write to the store is not covered by the edit rule.
- The decisions store lives under `.git`, so nothing in it survives a fresh clone except what `rubric decisions export` copied out.
- The site pages are built from files elsewhere in the repository. Editing a page under `site/src/content/docs/` is undone by the next sync, except `index.mdx` and `privacy.md`.

## Accuracy audit

- 2026-11-28, follow-up: the `sources:` globs were narrowed. `scripts/*.py` also matched `scripts/tests/`, because `*` crosses folders, so `guard docs-drift` listed this doc as soon as intake added tests there. No claim changed.
- 2026-11-28, at a7f7548. Each feature was matched to a subcommand, a Makefile target or a site file, and each cited symbol was checked to exist. The count of shell suites was taken from the `test` target of `Makefile`. The state fields were found by searching `runtime/ticket_guard/` for status constants and for writers of the plan and the marker. Behavior of `boundary.py`, `review.py`, `docs.py`, `specstatus.py` and `specindex.py` is described from their function names, help text and call sites; their bodies were not traced line by line. Findings raised: none new; INV-12 cites F-002.
- 2026-12-03, at a5d98bc, after the merge with `main`. A partial pass: only the statements that the fixes for the intake findings changed were rewritten (the RED rule, the shared decisions store, the archive check, the count of shell suites and INV-10), each checked against the code or test named. The rest of the doc was not re-verified, so `verified:` still names the earlier commit.
- 2026-12-07, at 606a0ea, ticket 512. A full pass by a read-only agent, whose report was checked against the code before each edit. Each feature paragraph, state machine row and invariant was compared with the symbols it cites, and every citation was resolved. Eleven statements changed: the marker's clean-tree and branch conditions, RED for a `refactor` ticket (the feature paragraph, the transition row and INV-7), the command the stop check reruns, what `guard block` commits and keeps, the gate's refusals, the scope of `example-citations:`, the drift list in the compiled state, the scorers per eval, the owner statuses and `revoke`, and the INV-10 gotcha, which contradicted the INV-10 row. Some of these passages were edited by hand after the first audit and are corrected like any other claim. One feature was added, table tallies (`guard tally`). The paragraph on doc drift carries edits from tickets 509 and 510. Left for the owner, since each is a feature with no section here: `guard commit-plan`, `guard docs-checked` and `guard docs-waivers`, `guard decisions export` and `import`, the spec-level recheck and `guard current-state --check`. Not checked: the site features beyond their wiring files, and what each shell suite checks.
- 2026-12-07, at 3c1d7c0, ticket 528. A partial pass: the Test file listing feature was added, and INV-7 follows ticket 532. Nothing else in the doc was re-checked.
- 2026-12-08, ticket current-state-and-drift-rv-13, on the working tree after 595001e. A partial pass: the decision sentences of the review gate paragraph and the Review row state field, read against `decide` of the guard's decisions module, `KINDS` of the guard's decisions module, `standing` of the guard's decisions module and `gate` of the guard's review module. The owner statuses now cite `KINDS` of the guard's decisions module. The rest of the doc was not re-verified, so `verified:` still names the earlier commit.
- 2026-12-12, spec guard-removal, on the working tree after 3771aa3. The guard features that went with the ticket guard (the marker, RED and GREEN evidence, frozen tests, the stop check, compaction recovery, the completion checks, the review gate and rollup, and the test file listing) were removed, with the Ticket evidence state machine and INV-7, INV-8 and INV-10. The features moved to rubric were rewritten against `runtime/rubric/cli.py::_add_moved` and their handlers; the Guard shim feature was read against `runtime/ticket_guard/cli.py::main`. The suite count was taken again from the `test` target of `Makefile` (twelve), and the skill count from `plugin/skills/` (71). The site features were not re-checked.
