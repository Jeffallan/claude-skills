# Rubric runtime core

**Spec:** rubric-runtime-core
**Discovery:** none
**Design notes (kept outside git):** rubric-review-workflow-2026-12-08.md, rubric-review-migration-2026-12-08.md, intake-rubric-review-2026-12-08.md
**After:** none
**Tracker group:** none (local tickets from the design notes)
**Feature areas:** runtime, spec review checks
**Status:** Approved 2026-12-08
**Branch:** spec/rubric-runtime-core, not created yet (this draft makes no git changes)
**Created:** 2026-12-08

---

## Readiness

Every ticket in this spec, checked against the three design notes. "Workflow" is `rubric-review-workflow-2026-12-08.md`, "Migration" is `rubric-review-migration-2026-12-08.md`, "Intake" is `intake-rubric-review-2026-12-08.md`. "Owner decision row N" is row N of the Decision log in Workflow.

| Ticket | Readiness | Evidence or question |
|--------|-----------|----------------------|
| rrc-1 | Ready | Owner decision row 15: a new uv tool with its own name; `guard.pyz` lives one release, for the shims only. Decision row 9: one small Python tool through uv for parsing. The name is `rubric` (owner decision row 24). |
| rrc-2 | Ready | Owner decision row 15 puts `docs-check` in the new tool; Migration "Proposed end state" item 3 names citations and frontmatter; Workflow step 7 gates on it ("Citations resolve"). Depends on rrc-1. |
| rrc-3 | Ready | Workflow step 3 rows "Suite passes at head" (exit 0) and "No test removed or skipped silently" (JUnit XML diff, merge base against head); Workflow "Test runners" table gives each runner's JUnit XML form; Intake "Tests and findings gate" needs skip and expected-fail messages read from JUnit XML. Depends on rrc-1. |
| rrc-4 | Ready | Workflow step 2 (one commit per ticket with a `Ticket:` trailer) and step 3 row "Each ticket's tests failed on its parent" (every test the plan names fails at the parent, passes at head); Workflow "JUnit XML replaces today's pytest/unittest allow-list". Depends on rrc-3. |
| rrc-5 | Ready | Workflow step 3 rows "Changed-line coverage" (`diff-cover coverage.xml --compare-branch=<merge-base ref> --fail-under=80`) and "Overall coverage not lower"; Workflow "Settled" item 1 keeps 80% as a configurable default; owner decision row 15 puts the coverage diff in the tool. Depends on rrc-1. |
| rrc-6 | Ready | Workflow step 3 rows "No new duplication" (`jscpd --min-tokens 50 --baseline-from-ref <merge-base> --fail-on-new-clones`) and "No new complexity" (`lizard -C 15 -w` on changed files against the same run at the merge base); Workflow "Settled" item 1 keeps CCN 15 and 50 tokens. Depends on rrc-1. |
| rrc-7 | Ready | Workflow step 3 rows "No new secrets" (`gitleaks git --log-opts="<merge-base>..HEAD"`), "No new security findings" (`semgrep scan --baseline-commit <merge-base> --severity ERROR --error`, plus a WARNING run shown only) and "No new vulnerable dependency" (`osv-scanner scan source -r .` at head and merge base, compared by vulnerability ID); Workflow "Settled" item 2. Depends on rrc-1. |
| rrc-8 | Ready | Owner decision row 21: search the tree for the usual schema file names and list what was compared; an optional config list overrides the search. Commands from Workflow step 3 row "No API break". Depends on rrc-1. |
| rrc-9 | Ready | Owner decision row 20: the random-order run is shown, not gating. Runner flags from Workflow "Test runners". Depends on rrc-3. |
| rrc-10 | Ready | Workflow step 3 rows "Lint, format, types" (project's own commands, or `pre-commit run --from-ref <merge-base> --to-ref HEAD`, clean on changed files) and "Layer rules" (optional `semgrep` import rules the project writes, zero violations). Depends on rrc-1. |
| rrc-11 | Ready | Owner decision row 16: checks read ticket status from the plan's Completion Status table. Workflow step 3 rows "Every ticket Done or Blocked, each with a commit" and "Files outside the plan" (shown, not gating). Depends on rrc-1. |
| rrc-12 | Ready | Owner decision row 16: a `block` command in the new tool writes the Blocked row and restores the tree. This spec owns the command; `rubric-review-flow` calls it from the goal run. Depends on rrc-1. |
| rrc-13 | Ready | Owner decision row 15: `spec-index`, `current-state`, `spec-status` and `docs-drift` move into the new tool; `run-batches` is dropped. Depends on rrc-1. |

Readiness was checked against the design notes only; the code check happens at the plan step.

Only Ready tickets enter the plan and the goal prompt.

## 1. Purpose

The rubric review replaces the in-run ticket guard with checks run after the goal run, deterministic checks first (Workflow, introduction). This spec builds the runtime that replaces `guard.pyz`: one new Python tool run through uv that holds the parsing and spec bookkeeping commands (owner decision rows 9 and 15), the code checks of Workflow step 3, each reporting passed, failed or not measured, and the `block` command a goal run uses to mark a ticket Blocked (row 16). The other three specs build on it: `rubric-review-flow` calls these commands, `intake-rubric` reuses them in intake's gates, and `guard-removal` deletes the guard and ships the one-release shims once nothing needs it.

## 2. Scope

**In:**
- rrc-1: the tool's skeleton under its new name, its result record, the "not measured" rule and the check order
- rrc-2: `docs-check` (citations and frontmatter) in the new tool
- rrc-3: a JUnit XML reader giving the suite result, each test's outcome, and skip and expected-fail messages; the "suite passes at head" and "no test removed or skipped silently" checks
- rrc-4: RED rebuilt from git: each ticket's named tests fail at the parent of its `Ticket:` commit and pass at head
- rrc-5: changed-line coverage through diff-cover, and overall coverage no lower than at the merge base
- rrc-6: no new function over CCN 15 (lizard) and no new clone of 50 tokens or more (jscpd against the merge base)
- rrc-7: security deltas from semgrep, gitleaks and osv-scanner against the merge base
- rrc-8: API breaking-change checks with oasdiff, buf and graphql-inspector on schema files found by name search, with an optional config list
- rrc-9: the random-order suite run, shown and never gating
- rrc-10: lint, format and type checks on changed files, and optional layer rules
- rrc-11: the shell and git checks on tickets (status from the plan's Completion Status table) and on files outside the plan
- rrc-12: the `block` command: writes the Blocked row and restores the tree
- rrc-13: `spec-index`, `current-state`, `spec-status` and `docs-drift` moved into the new tool

**Out:**
- Changes to `spec:create`, the goal run without the guard, the judgment reviews of steps 4 and 8, fix rounds, the doc writer, the doc checks of step 7 other than `docs-check`, step 9, the PR and judgment evals: `rubric-review-flow`
- Intake's gates, doc coverage, glob breadth, `git check-ignore` on the restricted findings file and `intake:tech-debt`: `intake-rubric`
- Deleting the ticket guard, its hooks, skill and gate, the one-release shims in `guard.pyz` (owner decision rows 2, 14, 22 and 23) and the release notes: `guard-removal`
- `run-batches`: dropped (owner decision row 15)
- The links, Markdown and Mermaid checks (`lychee`, `markdownlint-cli2`, `mmdc`): Workflow steps 7 and 9, in `rubric-review-flow`
- Severity filtering of osv-scanner output: Workflow step 3 says the script is not built, so it is not proposed yet
- Optional per-language dead code and mutation tools (`vulture`, `knip`, `mutmut`, Stryker, `cargo-mutants`, PIT): Workflow "Tools" lists them as optional with no agnostic tool
- Context7: deferred by the owner (decision row 8)

## 3. Success criteria

- The tool's own test suite passes through uv on a checkout with no other tool installed, and every check it skips reports `not measured` with an install hint (Workflow "Tools"; Migration "Proposed end state" item 4).
- A gating check that reports `not measured` makes the overall result "flagged", never "passed", shown by a test that removes the check's tool from PATH (Workflow "Tools").
- `rubric docs-check`, `rubric spec-index`, `rubric spec-status`, `rubric current-state` and `rubric docs-drift` give the same results as their `guard` counterparts on this repository (rrc-2, rrc-13).
- On a fixture repository with one ticket commit whose test fails at the parent and passes at head, the RED check passes; on a fixture where the test passes at the parent, it fails and names the test (rrc-4).
- On fixture branches with a seeded defect per check (a new clone, a function over CCN 15, a planted secret, an uncovered changed line, a removed test, a breaking OpenAPI change), each check fails and names the item; on a clean control branch, each passes (rrc-3, rrc-5, rrc-6, rrc-7, rrc-8).
- `rubric block <ticket>` on a fixture with uncommitted changes writes the ticket's Blocked row in the plan's Completion Status table and leaves a clean tree; the rrc-11 check then reads that ticket as Blocked (rrc-11, rrc-12).

## 4. Design

| Area | Decision |
|------|----------|
| Tool name | `rubric`. Source: owner decision row 24. |
| Runtime | A new uv tool with its own name holds `docs-check`, the JUnit XML reader, the coverage diff, `spec-index`, `current-state`, `spec-status` and `docs-drift`. `run-batches` is dropped. `guard.pyz` lives one release, for the shims only. Trivial checks (commit trailers, files outside the plan) are a few lines of shell or git. Source: owner decision rows 9 and 15; Migration "Proposed end state" items 2 and 3. |
| Location | Anything the run executes lives under `plugin/`, since only `plugin/` ships. Source: Intake risk 3. |
| Importable checks | The check code is importable so the eval scorer imports it instead of copying it, as the scorer already imports `ticket_guard.docs`. Source: Intake "What this removes or changes"; Intake risk 3. |
| Result record | Each check records its command, exit code, status (passed, failed, not measured) and reason, and whether it gates or is only shown. Source: Workflow "Pilot plan" (ran, passed, failed, or not measured, with the reason); Intake "Tech debt gate" (command and exit code recorded). |
| Not measured | A tool that is not installed reports "not measured" with its install hint. A gating check that was not measured flags the spec and never passes it. A missing uv means the tool itself cannot start, so the caller's shell line reports "not measured" with the uv install hint. Source: Workflow "Tools"; Migration "Proposed end state" item 4. |
| Check order | Cheap checks first, and every check runs: the result lists every failure, so a single fix round sees all of them. Source: owner decision row 25. |
| Not applicable | The API checks run only where a schema exists, and layer rules only where the project wrote them; otherwise the check is listed as not applicable, which is neither a pass nor "not measured". Source: Workflow step 3 rows "No API break" and "Layer rules". |
| Tool installs | Analysis tools run from outside the repository (`uvx`, `npx`, binaries) and are never written to a project manifest; only the JUnit reporter and the coverage plugin may become test dev dependencies. Source: owner decision row 7; Intake risk 1. |
| Merge base | Every delta check compares head against the merge base: diff-cover's `--compare-branch` is set to the merge-base ref, because its default is `origin/main`. Source: Workflow step 3; Workflow "Tools" row `diff-cover`. |
| JUnit XML | JUnit XML replaces the pytest/unittest allow-list for the RED check. Runners without built-in output need an add-on: Jest `jest-junit`, Go `gotestsum --junitfile`, .NET `JUnitXml.TestLogger`; cargo nextest needs a `[profile.ci.junit]` entry. Source: Workflow "Test runners". |
| RED | The ticket's commit is found by its `Ticket:` trailer. Its named tests run at the commit's parent and must fail, then pass at head. The test names come in as input, so the tool does not parse the plan's acceptance criteria (their format belongs to `rubric-review-flow`). When a ticket has more than one commit with its trailer (fix rounds), the tests must fail at the parent of its first commit and pass at head. Source: Workflow steps 2 and 3; owner decision row 26. |
| Random order | One run with the runner's shuffle flag and its seed recorded; shown, never gating. Runners with no shuffle (cargo nextest, NUnit, xUnit within a class) report "not measured", which flags nothing because the check does not gate. Source: owner decision row 20; Workflow "Test runners". |
| Coverage | The project's coverage command emits Cobertura or lcov; `diff-cover coverage.xml --compare-branch=<merge-base ref> --fail-under=80` gates changed lines at 80%, configurable. Overall coverage must not drop against the merge base. Source: Workflow step 3; Workflow "Settled" item 1. |
| Complexity | `lizard -C 15 -w` on changed files at head and the same run at the merge base; the tool compares the two warning lists, since `-w` exits non-zero on any warning. Fails on a new function over CCN 15. Source: Workflow step 3; Workflow "Tools" row `lizard`. |
| Duplication | `jscpd --min-tokens 50 --baseline-from-ref <merge-base> --fail-on-new-clones`. Never `--threshold`, which measures the whole tree. If the pilot shows noise, the minimum moves to 100 tokens to match SonarQube. Source: Workflow step 3; Workflow "Settled" items 1 and 2. |
| Secrets | `gitleaks git --log-opts="<merge-base>..HEAD"`, zero findings in the range; never the deprecated `detect` or `protect`. Source: Workflow step 3; Workflow "Settled" item 2. |
| Static security | `semgrep scan --baseline-commit <merge-base> --severity ERROR --error` gates on zero new ERROR findings; a second run without `--severity` and `--error` shows WARNING findings and never gates. Source: Workflow step 3. |
| Dependencies | `osv-scanner scan source -r .` at head and at the merge base, compared by vulnerability ID; zero new IDs. Source: Workflow step 3; Workflow "Settled" item 2. |
| API breaks | The tool searches the tree for the usual schema file names, or takes the optional config list instead, and lists every file it compared. Commands: `oasdiff breaking --fail-on ERR base.yaml head.yaml`, `buf breaking --against '.git#branch=<base>'`, `graphql-inspector diff old.graphql new.graphql`; breaks are allowed only where the plan names them. Source: owner decision row 21; Workflow step 3; Workflow "Tools". |
| Lint and layers | The project's own lint, format and type commands, or `pre-commit run --from-ref <merge-base> --to-ref HEAD`; clean on changed files. Layer rules are optional `semgrep` import rules the project writes. Source: Workflow step 3; Workflow "Settled" item 2. |
| Ticket status | Checks read each ticket's status from the plan's Completion Status table. `block` writes the Blocked row there and restores the tree. Source: owner decision row 16; Migration option C (what `guard block` does today). |
| Thresholds | 80% changed-line coverage, CCN 15 and 50 tokens are settled defaults, each configurable. None of this spec's thresholds is among the unmeasured ones (75% gating total, 90/10 eval bar, 10-claim sample) that wait for the Timekeeper pilot; the pilot may still move 50 tokens to 100. Source: Workflow "Settled" item 1; owner decision row 10; Workflow decision log "Still open". |

## 5. Reuse

- `docs-check`, `spec-index`, `current-state`, `spec-status`, `docs-drift` and `block` in `runtime/ticket_guard/` (shipped as `plugin/runtime/guard.pyz`), including the `ticket_guard.docs` module the intake scorer imports. Source: Migration "Today" and "Guard commands the shipped commands call"; Intake risk 3.
- The runtime's pytest suite (23 test files) for the commands that carry over; Migration "Why not a bash rewrite" warns that a rewrite discards it.
- uv as the only runtime requirement: it fetches Python 3.11 itself and runs the same on Linux, macOS and Windows. Source: Migration "Today" and "Windows blast radius of bash".
- The plan step confirms each path against the code.

## 6. Debt in scope

- The pytest/unittest-only RED allow-list: rrc-3 and rrc-4 replace it with JUnit XML, which covers every runner in the Workflow "Test runners" table. Deleting the old allow-list belongs to `guard-removal`. Source: Workflow "Test runners"; Workflow "What this removes".

## 7. Risks

| Risk | Likelihood | Impact | Covered by |
|------|------------|--------|------------|
| buf's exit code on a breaking change is not stated in its official docs, so the check may pass a break | Medium | Medium | rrc-8: a fixture with a known break; parse buf's output if the exit code proves unreliable (Workflow "Settled" item 2) |
| The name search misses a schema file with an unusual name, so a break goes unchecked | Medium | Medium | rrc-8: the record lists every file compared, and the optional config list overrides the search (owner decision row 21) |
| Runners without built-in JUnit XML (Jest, Go, .NET) leave the suite, RED and skip checks unmeasured | High | High | rrc-3: install hint names the add-on per runner; a gating check that is not measured flags (Workflow "Test runners") |
| Network-bound tools fail in sandboxed or offline runs: semgrep loads rules and sends metrics from its registry, osv-scanner queries an online database, `uvx` and `npx` download | Medium | Low | rrc-7: report "not measured", pin versions, prefer local rule packs (Intake risk 9c) |
| gitleaks output carries the secret value and semgrep output is close to a recipe, so raw output could reach git or the eval results repository | Medium | High | rrc-7: always pass `--redact`; raw output goes to a scratch folder outside the repository and the results folder; the record keeps counts only (Intake risk 6) |
| Running the suite at each ticket's parent and again at the merge base multiplies run time | High | Medium | rrc-4, rrc-5: run only the named tests at the parent; reuse one instrumented run per HEAD for JUnit XML and coverage (Intake risk 2) |
| `pytest-randomly` shuffles every run once installed, changing the owner's suite and CI | Medium | Medium | rrc-9: prefer the opt-in `pytest-random-order` (`--random-order`) run ephemerally (Intake risk 1) |
| 50-token clones prove noisy on real branches | Medium | Low | rrc-6: the threshold is configurable; the Timekeeper pilot decides whether to move it to 100 (Workflow "Settled" item 1) |
| The moved bookkeeping commands drift from their `guard` versions during the shim release, when both ship | Medium | Medium | rrc-13: tests compare each moved command's output with the `guard` command on the same tree |

## 8. Linked tickets

Tracker group: none (local tickets from the design notes).

- rrc-1: Tool skeleton, result record and the "not measured" rule
- rrc-2: docs-check (citations and frontmatter) in the new tool
- rrc-3: JUnit XML reader: suite result, removed or skipped tests, skip and expected-fail messages
- rrc-4: RED rebuilt from git by `Ticket:` trailer
- rrc-5: Changed-line and overall coverage with diff-cover (Cobertura or lcov)
- rrc-6: Complexity (lizard) and new duplication (jscpd against the merge base)
- rrc-7: Security deltas: semgrep, gitleaks, osv-scanner
- rrc-8: API breaking changes: oasdiff, buf breaking, graphql-inspector
- rrc-9: Random-order suite run, shown only
- rrc-10: Lint, format, types and optional layer rules
- rrc-11: Ticket status and plan-scope checks in shell and git
- rrc-12: The `block` command
- rrc-13: spec-index, current-state, spec-status and docs-drift moved into the new tool

## Completion report

Completed on 2026-12-10. 53 tickets are Done and none is Blocked. Each had its own commit on the spec's working branch, which the owner keeps; the release carries the work as one squashed commit, and the plan's Completion Status rows hold each ticket's evidence.

### What happened

- **The 14 planned tickets** (rrc-1 to rrc-14, 2026-12-08, in a goal run with no ticket guard): rrc-1 built the `rubric` skeleton, its result record, the tool lookup and the not-measured rule; rrc-14 moved the shared core from `runtime/ticket_guard/` into `runtime/rubric/`; rrc-2, rrc-11, rrc-12 and rrc-13 added `rubric docs-check`, the ticket status and outside-the-plan checks, `rubric block` and the moved `spec-index`, `current-state`, `spec-status` and `docs-drift`; rrc-3 to rrc-10 added the gating checks: the suite and removed tests from JUnit, RED rebuilt from git, the random-order run, changed-line and overall coverage, complexity and duplication, secrets, static findings and dependencies, API breaks, and lint with the optional layer rules.
- **Fix tickets rv-1 to rv-20** (2026-12-08): the first review's picks, among them dependencies compared by vulnerability id, a safe `rubric block` retry, gate settings read as committed, branch-added suppressions that cannot hide a security finding, exact allowed API breaks, scratch folders removed, and the docs brought in line with the code.
- **Fix tickets rv-21 to rv-30** (2026-12-09): the GraphQL schema rule the owner chose, every rubric test on the pinned real tools with the stubs removed and CI installing the tools (rv-22), and the rechecked fixes for coverage paths, deleted GraphQL members, `setup` at HEAD, a branch `.gitignore` or `.gitleaksignore`, tool exit codes and SDL detection.
- **Fix tickets rv-31 to rv-34** (2026-12-09): non-GraphQL `apiSchemas` globs refused, one shared step that gives every worktree tool the merge base's ignore and config files (rv-32), unmatched coverage files never passed, and `guard.testPatterns`, `docsRoot` and `specsRoot` read at HEAD in the red and docs gates.
- **Fix tickets rv-35 to rv-39** (2026-12-10, attended): the shared step kept on real paths inside its worktree, the API check run at HEAD under the base's buf and oasdiff rules, renames and non-ASCII names read as diff-cover reads them, and the base's coverage.py settings applied to both coverage runs, written into the worktree as `.coveragerc` so tox cannot drop them.

### Deviations

- rv-22 replaced every stubbed tool in rubric's tests with the pinned real tool, by the owner's decision of 2026-12-09; the cases that failed on the real tools moved to the fix tickets that fixed them.
- The owner's definition of done set rv-31 to rv-34 as the last fix round; at the third and fourth rechecks the owner chose to fix the false passes found in the fixes' own lines (rv-35 to rv-39) and split the rest off.
- rv-31 refuses a non-GraphQL glob as not measured instead of expanding it. rv-35 fails duplication or dependencies on a folder the branch puts at `.jscpd.json` or `osv-scanner.toml`, the F90 standard that a branch must not hold a gate at flagged. rv-36 runs oasdiff with no repository config, the base's included.
- The review's working files are not in this folder. `review/` keeps a short rollup (with location and claim only for the eight rows the owner ruled on, which `guard gate` checks), the docs waivers with their rulings, the docs verify table and the exported decisions; the reviewers' files, verdicts and reproductions are kept by the owner outside the repository.

### Review

110 findings over the first review and five rechecks: 15 blocking and 38 warning findings are `fixed-verified`; F105 and F109 are `wontfix`, split off with Known limits entries in `docs/security/security.md`, Risks lines and Proposed tracker changes 13 and 14; F29, F33, F91, F103, F104 and F107 are rejections the owner accepted; 49 advisories stay open and do not gate (F36 to F66, F73 to F83, F92 to F95, F99, F108, F110).

### Debt

- **Paid:** the shared core now has one home, `runtime/rubric/`, which the guard imports.
- **Found:** a coverage gate that runs the branch's own runner config and test code (F109); a gitlink that holds dependencies at flagged (F105); the base's coverage file picked by a byte marker (F110); the ticket-status check reading `specsRoot` from the working tree; the plugin README's network sentence once rubric is wired in. Each is in the plan's Proposed tracker changes.

### Follow-ups

The plan's Proposed tracker changes table lists 16 follow-ups; none is filed yet. The owner files them at the release.

### Docs

`workflow/spec-complete.md` cites `Makefile::dev` only in an illustrative docs-verify table, and the spec changed the guard, rubric-tools and guard-test targets, not that example. `flows/user-flow.md` and `operations/analytics-events.md` are linked through `related:` only and describe the docs site and analytics, which the spec did not touch. Docs verify checked 313 claims in 18 docs: 250 hold, 7 are unknown (tool behaviour the code does not settle), and of the 56 stale, 54 were corrected and 2 declined as dated records, as `review/docs-verify.md` records.
