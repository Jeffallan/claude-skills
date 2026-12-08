---
command: intake:document-features
verified: 606a0ea
sources: [runtime/ticket_guard/*.py, scripts/build-guard.py, scripts/eol_check.py, scripts/skill_baselines.py, scripts/eval_*.py, scripts/test-*.sh, site/scripts/sync-content.mjs, site/src/components/cta-text.ts, Makefile]
related: [architecture/api-reference.md, architecture/data-model.md, domain/user-model.md, domain/glossary.md, security/authorization.md, flows/user-flow.md, system-description.md]
---
# Features

What the repository's own code does today: the guard that enforces test-first ticket work, the maintainer scripts, and the docs site. The 72 skills and the workflow commands are Markdown instructions for Claude; the owner's `README.md`, `SKILLS_GUIDE.md` and `docs/WORKFLOW_COMMANDS.md` describe them, and they are not repeated here.

**Sources of truth:** `runtime/ticket_guard/cli.py::add_parser` (every guard feature has a subcommand), `Makefile` (every maintainer entry point), `site/scripts/sync-content.mjs` and `site/astro.config.mjs` (the site).

## Summary

| Feature | Area | Key files |
|---|---|---|
| Ticket marker | Guard | `runtime/ticket_guard/marker.py` |
| RED and GREEN evidence | Guard | `runtime/ticket_guard/runs.py`, `runtime/ticket_guard/evidence.py` |
| Frozen tests | Guard | `runtime/ticket_guard/hooks.py`, `runtime/ticket_guard/files.py` |
| Stop check in goal mode | Guard | `runtime/ticket_guard/hooks.py` |
| Compaction recovery | Guard | `runtime/ticket_guard/hooks.py` |
| Blocking a ticket | Guard | `runtime/ticket_guard/block.py`, `runtime/ticket_guard/plan.py` |
| Completion checks | Guard | `runtime/ticket_guard/boundary.py` |
| Review gate, rollup and metrics | Guard | `runtime/ticket_guard/review.py`, `runtime/ticket_guard/metrics.py`, `runtime/ticket_guard/decisions.py` |
| Doc drift and consistency | Guard | `runtime/ticket_guard/docs.py`, `runtime/ticket_guard/currentstate.py` |
| Spec status and index | Guard | `runtime/ticket_guard/specstatus.py`, `runtime/ticket_guard/specindex.py` |
| Headless batches | Guard | `runtime/ticket_guard/batches.py` |
| Launch command | Guard | `runtime/ticket_guard/batches.py` |
| Plan check | Guard | `runtime/ticket_guard/plan.py` |
| Table tallies | Guard | `runtime/ticket_guard/tally.py` |
| Test file listing | Guard | `runtime/ticket_guard/files.py`, `runtime/ticket_guard/settings.py` |
| Guard build and staleness check | Scripts | `scripts/build-guard.py` |
| Baseline end-of-support check | Scripts | `scripts/skill_baselines.py`, `scripts/eol_check.py` |
| Eval scorers | Scripts | `scripts/eval_*.py` |
| Repository test suites | Scripts | `scripts/test-*.sh` |
| Content sync | Site | `site/scripts/sync-content.mjs` |
| Call-to-action placement | Site | `site/src/components/cta-text.ts`, `site/src/middleware.ts` |
| Social cards and structured data | Site | `site/src/pages/og/[...route].ts`, `site/src/routeData.ts` |

## Guard

The operations behind each feature are listed by id in [api-reference.md](../architecture/api-reference.md).

### Ticket marker
Records that one ticket is in progress in this repository. Starting it needs a clean tree (the spec's plan aside). While it exists the hooks are active, on the marker's branch, for the session that claims it. Implemented in `runtime/ticket_guard/marker.py::start`, `runtime/ticket_guard/marker.py::for_hook` and `runtime/ticket_guard/marker.py::clear`.

### RED and GREEN evidence
`guard run red` runs the ticket's new tests and records the run as RED only when it really failed: a passing run, a missing test runner and a collection error do not count. A `refactor` ticket is the exception: its RED is the full suite passing before the change. On a `test` ticket the command or its output must also name a changed test file; a failure that names none is recorded as unverified, and a goal run refuses it. `guard run green` runs the check after the implementation and records whether it passed and whether the frozen tests changed. Each run's output is saved as a log, and its hash goes in the record. Implemented in `runtime/ticket_guard/runs.py::red` and `runtime/ticket_guard/runs.py::green`.

### Frozen tests
After a valid RED, the test files it covered are frozen. An edit tool aimed at one is denied in goal mode. In attended mode the user is asked, and an edit that ran is recorded as an amendment by file name. The record is not tied to the request or to what was written. Tests frozen by an earlier ticket on the same branch are protected too, by a narrower rule: a later ticket may add lines to such a file, and an edit that changes or removes a line of the recorded tests is denied or asked. The recorded version is the file as the later ticket's start commit holds it, compared line by line with blank lines and trailing spaces left out (`runtime/ticket_guard/hooks.py::lost_line`). The tamper scan applies the same comparison to the working file and raises `frozen-test-changed`, which catches a shell write. The rule holds the recorded lines only: an added line that disables a recorded test (an early return, a second definition with the same name, quote marks around a test) is not caught by it. Implemented in `runtime/ticket_guard/hooks.py::pre_tool_use` and `runtime/ticket_guard/hooks.py::post_tool_use`. A test file is recognized by folder or name (`runtime/ticket_guard/files.py::test_matcher`).

### Stop check in goal mode
When a goal-mode session tries to stop, the guard reruns the last GREEN command (the RED command when no GREEN was recorded yet). While it fails, the stop is blocked with the end of the log, up to `guard.greenFailLimit` times. A final message that starts with `BLOCKED:` always passes. Implemented in `runtime/ticket_guard/hooks.py::stop`.

### Compaction recovery
After a compaction the guard prints the ticket, the mode, the branch and the next step, so the session rebuilds its state from files. Implemented in `runtime/ticket_guard/hooks.py::session_start`.

### Blocking a ticket
`guard block` saves the ticket's uncommitted work as a patch and a tarball, restores the tree to the ticket's start commit, marks the ticket Blocked in the plan with the reason, clears the marker, and commits the Blocked row when no ticket is in progress (otherwise `guard commit-plan` does it later). The plan is kept through the restore. Of the spec's `assumptions.md`, when the file exists at the start commit, only the changed-assumption rows added since then are kept and the rest of the file is restored; a file the ticket created is kept whole (`runtime/ticket_guard/plan.py::keep_added_rows`). Implemented in `runtime/ticket_guard/block.py::block`.

### Completion checks
Four checks run before a ticket is committed: the checks rerun in a clean worktree, the new tests replayed against the start commit (they must fail there), a scan for deleted tests, added skips, changed snapshots, tests with no assertion, a test-pattern list changed since the ticket started and a changed or removed line of a test an earlier ticket recorded, and an evidence summary that lists anything missing. Implemented in `runtime/ticket_guard/boundary.py::rerun`, `runtime/ticket_guard/boundary.py::red_replay`, `runtime/ticket_guard/boundary.py::tamper_scan` and `runtime/ticket_guard/boundary.py::summary`.

The scan finds test cases with a pattern (`runtime/ticket_guard/boundary.py::TEST_CASE`), and a pattern cannot tell every form apart without parsing the language, so it has accepted limits. A namespaced declaration (`Deno.test`, `t.test`, `lab.it`) is seen when its first argument opens a string, a template literal or an object, or starts with the word `function` or `async`. It is not seen when the title is held in a variable or built by an expression, when a line break comes before `.test`, when a comment comes before the title, or with optional chaining or type arguments. One thing is flagged although it is no test: a named pattern called on a literal (`pattern.test('abc')`) in a changed test file with no assertion.

### Review gate, rollup and metrics
`guard rollup` writes the review table from verifier verdicts. `guard metrics` runs whichever of jscpd, knip, vulture and lizard are installed on the changed files. `guard gate` refuses while a blocking row, a PR feedback row, an unfinished or Blocked ticket, a changed assumption or a docs waiver is open; the owner can accept a Blocked ticket or a changed assumption with `guard decide <id> accepted --spec <spec-name>`. `guard decide` needs a spec, named with `--spec` or taken from the marker, and refuses a ruling on an id the spec does not hold. A `revoke` is recorded without that lookup. Every ruling it records is bound to a kind and a digest of what the owner ruled on; a `revoke` carries neither and withdraws the id's earlier decisions (`runtime/ticket_guard/decisions.py::subjects`), so content edited after the ruling is refused until the owner rules again, and a decision for one kind never closes a row of another. A finding's digest leaves out its status, verdict, evidence and cost, so a recheck keeps a `wontfix`. A decision an older guard recorded, with neither a kind nor a digest, still closes a finding, a PR-feedback row or a Blocked ticket, and the gate prints a warning for it. Rows only an owner can close are read from the decisions store, which every worktree of the repository shares. Implemented in `runtime/ticket_guard/review.py::gate`, `runtime/ticket_guard/review.py::rollup`, `runtime/ticket_guard/metrics.py::report` and `runtime/ticket_guard/decisions.py::decide`.

### Doc drift and consistency
For docs with intake frontmatter, the guard lists the docs a diff affects, the docs with a cited symbol whose definition changed since their `verified:` commit (a file that only matches a `sources:` pattern is printed as a note, not as drift), and broken `related:` links or citations. A citation the doc lists under `example-citations:` in its frontmatter is skipped by the consistency check as an illustration. `guard current-state` compiles the system description's components, the open findings and the docs drift into `current-state.json`. Implemented in `runtime/ticket_guard/docs.py::affected`, `runtime/ticket_guard/docs.py::drift`, `runtime/ticket_guard/docs.py::check` and `runtime/ticket_guard/currentstate.py::build`.

### Spec status and index
`guard spec-status` reports where each spec stands by reading each spec branch. `guard spec-index` writes the specs index from the spec overviews, or with `--check` reports a stale one. Implemented in `runtime/ticket_guard/specstatus.py::collect` and `runtime/ticket_guard/specindex.py::build`.

### Headless batches
`guard run-batches` works a spec's tickets a few at a time in one headless Claude session, compacting between batches, with a fixed list of denied tools. It stops when every ticket is Done or Blocked, on a `BLOCKED:` message, or when a batch settles nothing. Implemented in `runtime/ticket_guard/batches.py::run_batches`.

### Launch command
`guard launch` prints the shell command that starts a goal run over a spec, whole spec or next batch, with the flags `guard run-batches` passes, so nobody fills one in by hand. It starts no session. Implemented in `runtime/ticket_guard/batches.py::launch`.

### Plan check

`guard plan-check` reads a spec's plan before a run. It reports a ticket section that lacks a required line, a dependency that runs later in the Execution Order, a ticket that only one of the two tables has, and a goal prompt whose ticket list differs from the plan. It writes nothing. Implemented in `runtime/ticket_guard/plan.py::check`.

### Table tallies
`guard tally` counts the verdict rows of a Markdown table and refuses a table with a missing, repeated or unknown ID or verdict. With `--sequence`, which requires `--count` (exit 2 without it), it also refuses a table it did not read whole: one with no rows, a numbered row outside the table it counted, a numbered id in another table's ID column, or a row count that differs from `--count`. An id that differs only in letter case or leading zeros is the same id. With `--sequence`, a table inside a code fence is not counted; without it, the first matching table is counted wherever it sits. The fence rule (backticks or tildes at any indentation, closed only by a line of the same character at least as long) is `runtime/ticket_guard/plan.py::fenced`, shared with the gate's reader and the component compile. The workflow commands quote their counts from it. Implemented in `runtime/ticket_guard/tally.py::tally` and `runtime/ticket_guard/tally.py::unread`.

### Test file listing
`guard test-files` lists the tracked files the guard's test patterns match, by folder with a count, so the owner can see a folder that is not tests before the first plan. With `--set` it writes `guard.testPatterns` to the workflow config, which it refuses while a ticket runs in goal mode. Implemented in `runtime/ticket_guard/files.py::tracked_tests` and `runtime/ticket_guard/files.py::set_patterns`.

## Scripts

### Guard build and staleness check
`make guard` packs `runtime/` into one runnable archive with fixed timestamps. `make guard-check` fails when the files inside the committed archive differ from the source. Implemented in `scripts/build-guard.py::build` and `scripts/build-guard.py::current`.

### Baseline end-of-support check
`scripts/skill_baselines.py::read_baselines` collects the product versions skills name in their `baseline:` metadata. `scripts/eol_check.py::check` rates each against endoflife.date as supported, inside a 90-day warning window, past end of support, or not checked, and writes a Markdown report. The weekly workflow turns the result into one tracking issue.

### Eval scorers
Each eval in `evals/` has one or more scorers. A scorer reads a finished run (a repository, transcripts, a gold set) and prints pass or fail per check. `scripts/eval_intake_run.py` scores an intake run like the one that wrote this doc. `scripts/eval_dir.py` reads an eval directory's `eval.json`.

### Repository test suites
Thirteen shell suites check the things no unit test can: that the Makefile targets exist, that the plugin tree is complete, that each command links its doc, that doc links resolve, that the command files keep their rules, that each scorer passes and fails on synthetic runs, and that the prettier commit hook pins the site's prettier version. `make test` runs them after the two pytest suites, locally and in CI.

## Site

### Content sync
Before every build, the root docs, the workflow pages and each skill's `SKILL.md` are copied into Starlight's content folder, with the docs backlink and the credit line stripped. Configured in `site/scripts/sync-content.mjs`; the copying is done by the handbook's `site-sync` piece.

### Call-to-action placement
Each page gets the contact call to action in the hero, before the first second-level heading, at the end, or nowhere, by its path. Reference pages get none. Implemented in `site/src/components/cta-text.ts::ctaFor`, `site/src/middleware.ts::onRequest` and `site/src/components/Footer.astro`.

### Social cards and structured data
Every docs page gets an og:image card and a JSON-LD graph, both built by the handbook's `site-seo` piece and wired in `site/src/pages/og/[...route].ts` and `site/src/routeData.ts`.

## State machines

### Ticket evidence
State is derived from the ticket's evidence records and has no stored field: no RED, RED recorded, GREEN passing. `runtime/ticket_guard/hooks.py::next_step` reads it.

| From | To | Trigger | Routes | Who may call | Mechanism |
|------|----|---------|--------|--------------|-----------|
| started | RED recorded | a failing run of new tests (refactor: the passing suite) | OP-004 | any caller with a marker | `runtime/ticket_guard/runs.py::red` |
| RED recorded | GREEN passing | a passing run with frozen tests unchanged | OP-005, OP-030 | any caller; the stop hook | `runtime/ticket_guard/runs.py::green` |
| any | started again | a new `marker_start` | OP-001 after OP-006 | any caller | `runtime/ticket_guard/evidence.py::current` |

### Ticket status in the plan
State field: the Status cell of the ticket's row in the plan's Completion Status table. The guard itself writes one value, Blocked (`runtime/ticket_guard/plan.py::set_status`, called from OP-006). Done and Already done (`runtime/ticket_guard/review.py::FINISHED`) are written by the workflow commands editing the plan, not by guard code.

### Review row
State field: the status of a row in `review/rollup.md`. Verifier statuses are `open`, `fixed-verified` and `reopened`; owner statuses are `wontfix`, `rejection-accepted` and, for PR feedback, `answered` (`runtime/ticket_guard/decisions.py::KINDS`, which lists the statuses that close each kind of row). An owner status counts at the gate only when it is the latest record for that kind and row in the decisions store (a later `revoke` withdraws it; a record for a PR-feedback row counts for the round it names, and one from an older version that names no round counts for every round), written through OP-007 or OP-009, and its digest equals the row's as it reads now. A record an older guard wrote, with no kind and no digest, counts by id alone and draws a warning.

The marker's own states are in [user-model.md](user-model.md).

## Project invariants

INV-1 to INV-6 are the intake defaults; the project's own start at INV-7.

| Id | Invariant | Evidence of intent | Operations that must uphold it | Findings |
|----|-----------|--------------------|-------------------------------|----------|
| INV-7 | A run counts as RED only when the new tests ran and failed, and no failing test the output names sits in a file the ticket left unchanged; a run whose command is not a plain pytest or unittest call, or whose failing test the guard cannot place, is accepted and recorded as `not checked` (a `refactor` ticket records the passing suite instead) | `runtime/ticket_guard/runs.py::red` (the reasons it records) | OP-004 | F-007, fixed with one stated limit |
| INV-8 | Test files frozen at RED do not change before GREEN without a recorded, owner-approved amendment. A file an earlier ticket froze may gain lines in a later ticket; no recorded line changes or goes without one | `runtime/ticket_guard/hooks.py::pre_tool_use`, `runtime/ticket_guard/runs.py::_changed_and_amended` | OP-005, OP-027, OP-028, OP-030 | none; one accepted limit, under "Amendments to frozen tests" in the Known limits of [security.md](../security/security.md) |
| INV-9 | Owner decisions are never recorded during a goal run | `runtime/ticket_guard/decisions.py::_refuse_goal`, the `decide` entries of `runtime/ticket_guard/batches.py::DENY` | OP-007, OP-009, OP-025 | F-006, fixed with one stated limit |
| INV-10 | A hook exits 0, and on unreadable guard state, or on any error of its own in a goal run, it blocks through its own output | the docstring of `runtime/ticket_guard/cli.py::cmd_hook` | OP-027 to OP-030 | none |
| INV-11 | The shipped archive always matches `runtime/` | `scripts/build-guard.py::main` with `--check`, run first by `make test` | the build | none |
| INV-12 | One product's fetch or payload error does not stop the baseline check | the comment in `scripts/eol_check.py::check` | the weekly job | none (F-002, fixed in #402) |

## Gotchas for implementers

- The frozen-test rule is enforced on the four edit tools only. A shell command that rewrites a test file is caught later, by the digest comparison at GREEN and by the tamper scan (for an earlier ticket's file, its `frozen-test-changed` flag), not at the time of the write. The GREEN comparison accepts a changed file that has an amendment on record.
- INV-10 means that in an attended session a hook that hits an error of its own lets the edit through: the guard prefers a working session over a blocked one. A goal run and unreadable guard state are the exceptions: the edit is denied and a stop is blocked once.
- The guard's state lives under `.git`, so nothing here survives a fresh clone except what `guard decisions export` copied out.
- The site pages are built from files elsewhere in the repository. Editing a page under `site/src/content/docs/` is undone by the next sync, except `index.mdx` and `privacy.md`.

## Accuracy audit

- 2026-11-28, follow-up: the `sources:` globs were narrowed. `scripts/*.py` also matched `scripts/tests/`, because `*` crosses folders, so `guard docs-drift` listed this doc as soon as intake added tests there. No claim changed.
- 2026-11-28, at a7f7548. Each feature was matched to a subcommand, a Makefile target or a site file, and each cited symbol was checked to exist. The count of shell suites was taken from the `test` target of `Makefile`. The state fields were found by searching `runtime/ticket_guard/` for status constants and for writers of the plan and the marker. Behavior of `boundary.py`, `review.py`, `docs.py`, `specstatus.py` and `specindex.py` is described from their function names, help text and call sites; their bodies were not traced line by line. Findings raised: none new; INV-12 cites F-002.
- 2026-12-03, at a5d98bc, after the merge with `main`. A partial pass: only the statements that the fixes for the intake findings changed were rewritten (the RED rule, the shared decisions store, the archive check, the count of shell suites and INV-10), each checked against the code or test named. The rest of the doc was not re-verified, so `verified:` still names the earlier commit.
- 2026-12-07, at 606a0ea, ticket 512. A full pass by a read-only agent, whose report was checked against the code before each edit. Each feature paragraph, state machine row and invariant was compared with the symbols it cites, and every citation was resolved. Eleven statements changed: the marker's clean-tree and branch conditions, RED for a `refactor` ticket (the feature paragraph, the transition row and INV-7), the command the stop check reruns, what `guard block` commits and keeps, the gate's refusals, the scope of `example-citations:`, the drift list in the compiled state, the scorers per eval, the owner statuses and `revoke`, and the INV-10 gotcha, which contradicted the INV-10 row. Some of these passages were edited by hand after the first audit and are corrected like any other claim. One feature was added, table tallies (`guard tally`). The paragraph on doc drift carries edits from tickets 509 and 510. Left for the owner, since each is a feature with no section here: `guard commit-plan`, `guard docs-checked` and `guard docs-waivers`, `guard decisions export` and `import`, the spec-level recheck and `guard current-state --check`. Not checked: the site features beyond their wiring files, and what each shell suite checks.
- 2026-12-07, at 3c1d7c0, ticket 528. A partial pass: the Test file listing feature was added, and INV-7 follows ticket 532. Nothing else in the doc was re-checked.
- 2026-12-08, ticket current-state-and-drift-rv-13, on the working tree after 595001e. A partial pass: the decision sentences of the review gate paragraph and the Review row state field, read against `runtime/ticket_guard/decisions.py::decide`, `runtime/ticket_guard/decisions.py::KINDS`, `runtime/ticket_guard/decisions.py::standing` and `runtime/ticket_guard/review.py::gate`. The owner statuses now cite `runtime/ticket_guard/decisions.py::KINDS`. The rest of the doc was not re-verified, so `verified:` still names the earlier commit.
