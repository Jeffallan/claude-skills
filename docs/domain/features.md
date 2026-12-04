---
command: intake:document-features
verified: a7f7548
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
Records that one ticket is in progress in this repository. Starting it needs a clean tree. While it exists the hooks are active for the session that claims it. Implemented in `runtime/ticket_guard/marker.py::start`, `runtime/ticket_guard/marker.py::for_hook` and `runtime/ticket_guard/marker.py::clear`.

### RED and GREEN evidence
`guard run red` runs the ticket's new tests and records the run as RED only when it really failed: a passing run, a missing test runner and a collection error do not count. On a `test` ticket the command or its output must also name a changed test file; a failure that names none is recorded as unverified, and a goal run refuses it. `guard run green` runs the check after the implementation and records whether it passed and whether the frozen tests changed. Each run's output is saved as a log, and its hash goes in the record. Implemented in `runtime/ticket_guard/runs.py::red` and `runtime/ticket_guard/runs.py::green`.

### Frozen tests
After a valid RED, the test files it covered are frozen. An edit tool aimed at one is denied in goal mode. In attended mode the user is asked, and an approved edit is recorded as an amendment. Tests frozen by an earlier ticket on the same branch are protected too. Implemented in `runtime/ticket_guard/hooks.py::pre_tool_use` and `runtime/ticket_guard/hooks.py::post_tool_use`. A test file is recognized by folder or name (`runtime/ticket_guard/files.py::test_matcher`).

### Stop check in goal mode
When a goal-mode session tries to stop, the guard reruns the last GREEN command. While it fails, the stop is blocked with the end of the log, up to `guard.greenFailLimit` times. A final message that starts with `BLOCKED:` always passes. Implemented in `runtime/ticket_guard/hooks.py::stop`.

### Compaction recovery
After a compaction the guard prints the ticket, the mode, the branch and the next step, so the session rebuilds its state from files. Implemented in `runtime/ticket_guard/hooks.py::session_start`.

### Blocking a ticket
`guard block` saves the ticket's uncommitted work as a patch and a tarball, restores the tree to the ticket's start commit, marks the ticket Blocked in the plan with the reason, and clears the marker. Implemented in `runtime/ticket_guard/block.py::block`.

### Completion checks
Four checks run before a ticket is committed: the checks rerun in a clean worktree, the new tests replayed against the start commit (they must fail there), a scan for deleted tests, added skips, changed snapshots and tests with no assertion, and an evidence summary that lists anything missing. Implemented in `runtime/ticket_guard/boundary.py::rerun`, `runtime/ticket_guard/boundary.py::red_replay`, `runtime/ticket_guard/boundary.py::tamper_scan` and `runtime/ticket_guard/boundary.py::summary`.

### Review gate, rollup and metrics
`guard rollup` writes the review table from verifier verdicts. `guard metrics` runs whichever of jscpd, knip, vulture and lizard are installed on the changed files. `guard gate` refuses while a blocking row or a Blocked ticket is open; rows only an owner can close are read from the decisions store, which every worktree of the repository shares. Implemented in `runtime/ticket_guard/review.py::gate`, `runtime/ticket_guard/review.py::rollup`, `runtime/ticket_guard/metrics.py::report` and `runtime/ticket_guard/decisions.py::decide`.

### Doc drift and consistency
For docs with intake frontmatter, the guard lists the docs a diff affects, the docs whose cited code changed since their `verified:` commit, and broken `related:` links or citations. `guard current-state` compiles the system description's components and the open findings into `current-state.json`. Implemented in `runtime/ticket_guard/docs.py::affected`, `runtime/ticket_guard/docs.py::drift`, `runtime/ticket_guard/docs.py::check` and `runtime/ticket_guard/currentstate.py::build`.

### Spec status and index
`guard spec-status` reports where each spec stands by reading each spec branch. `guard spec-index` writes the specs index from the spec overviews, or with `--check` reports a stale one. Implemented in `runtime/ticket_guard/specstatus.py::collect` and `runtime/ticket_guard/specindex.py::build`.

### Headless batches
`guard run-batches` works a spec's tickets a few at a time in one headless Claude session, compacting between batches, with a fixed list of denied tools. It stops when every ticket is Done or Blocked, on a `BLOCKED:` message, or when a batch settles nothing. Implemented in `runtime/ticket_guard/batches.py::run_batches`.

## Scripts

### Guard build and staleness check
`make guard` packs `runtime/` into one runnable archive with fixed timestamps. `make guard-check` fails when the files inside the committed archive differ from the source. Implemented in `scripts/build-guard.py::build` and `scripts/build-guard.py::current`.

### Baseline end-of-support check
`scripts/skill_baselines.py::read_baselines` collects the product versions skills name in their `baseline:` metadata. `scripts/eol_check.py::check` rates each against endoflife.date as supported, inside a 90-day warning window, past end of support, or not checked, and writes a Markdown report. The weekly workflow turns the result into one tracking issue.

### Eval scorers
One scorer per eval in `evals/` reads a finished run (a repository, transcripts, a gold set) and prints pass or fail per check. `scripts/eval_intake_run.py` scores an intake run like the one that wrote this doc. `scripts/eval_dir.py` reads an eval directory's `eval.json`.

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
| started | RED recorded | a failing run of new tests | OP-004 | any caller with a marker | `runtime/ticket_guard/runs.py::red` |
| RED recorded | GREEN passing | a passing run with frozen tests unchanged | OP-005, OP-030 | any caller; the stop hook | `runtime/ticket_guard/runs.py::green` |
| any | started again | a new `marker_start` | OP-001 after OP-006 | any caller | `runtime/ticket_guard/evidence.py::current` |

### Ticket status in the plan
State field: the Status cell of the ticket's row in the plan's Completion Status table. The guard itself writes one value, Blocked (`runtime/ticket_guard/plan.py::set_status`, called from OP-006). Done and Already done (`runtime/ticket_guard/review.py::FINISHED`) are written by the workflow commands editing the plan, not by guard code.

### Review row
State field: the status of a row in `review/rollup.md`. Verifier statuses are `open`, `fixed-verified` and `reopened`; owner statuses are `wontfix`, `rejection-accepted` and, for PR feedback, `answered` (`runtime/ticket_guard/review.py::OWNER_STATUSES`). An owner status counts at the gate only when the decisions store holds it, written through OP-007 or OP-009.

The marker's own states are in [user-model.md](user-model.md).

## Project invariants

INV-1 to INV-6 are the intake defaults; the project's own start at INV-7.

| Id | Invariant | Evidence of intent | Operations that must uphold it | Findings |
|----|-----------|--------------------|-------------------------------|----------|
| INV-7 | A run counts as RED only when the new tests ran and failed | `runtime/ticket_guard/runs.py::red` (the reasons it records) | OP-004 | F-007, fixed with one stated limit |
| INV-8 | Test files frozen at RED do not change before GREEN without a recorded, owner-approved amendment | `runtime/ticket_guard/hooks.py::pre_tool_use`, `runtime/ticket_guard/runs.py::_changed_and_amended` | OP-005, OP-027, OP-028, OP-030 | none |
| INV-9 | Owner decisions are never recorded during a goal run | `runtime/ticket_guard/decisions.py::_refuse_goal`, the `decide` entries of `runtime/ticket_guard/batches.py::DENY` | OP-007, OP-009, OP-025 | F-006, fixed with one stated limit |
| INV-10 | A hook exits 0, and on unreadable guard state, or on any error of its own in a goal run, it blocks through its own output | the docstring of `runtime/ticket_guard/cli.py::cmd_hook` | OP-027 to OP-030 | none |
| INV-11 | The shipped archive always matches `runtime/` | `scripts/build-guard.py::main` with `--check`, run first by `make test` | the build | none |
| INV-12 | One product's fetch or payload error does not stop the baseline check | the comment in `scripts/eol_check.py::check` | the weekly job | none (F-002, fixed in #402) |

## Gotchas for implementers

- The frozen-test rule is enforced on the four edit tools only. A shell command that rewrites a test file is caught later, by the digest comparison at GREEN and by the tamper scan, not at the time of the write.
- INV-10 means a hook that hits an error of its own lets the edit through. The guard prefers a working session over a blocked one. Unreadable guard state is the exception: the edit is denied and a stop is blocked once.
- The guard's state lives under `.git`, so nothing here survives a fresh clone except what `guard decisions export` copied out.
- The site pages are built from files elsewhere in the repository. Editing a page under `site/src/content/docs/` is undone by the next sync, except `index.mdx` and `privacy.md`.

## Accuracy audit

- 2026-11-28, follow-up: the `sources:` globs were narrowed. `scripts/*.py` also matched `scripts/tests/`, because `*` crosses folders, so `guard docs-drift` listed this doc as soon as intake added tests there. No claim changed.
- 2026-11-28, at a7f7548. Each feature was matched to a subcommand, a Makefile target or a site file, and each cited symbol was checked to exist. The count of shell suites was taken from the `test` target of `Makefile`. The state fields were found by searching `runtime/ticket_guard/` for status constants and for writers of the plan and the marker. Behavior of `boundary.py`, `review.py`, `docs.py`, `specstatus.py` and `specindex.py` is described from their function names, help text and call sites; their bodies were not traced line by line. Findings raised: none new; INV-12 cites F-002.
- 2026-12-03, at a5d98bc, after the merge with `main`. A partial pass: only the statements that the fixes for the intake findings changed were rewritten (the RED rule, the shared decisions store, the archive check, the count of shell suites and INV-10), each checked against the code or test named. The rest of the doc was not re-verified, so `verified:` still names the earlier commit.
