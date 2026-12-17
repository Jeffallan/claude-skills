# Current state and drift

**Spec:** current-state-and-drift
**Discovery:** none
**After:** none
**Feature areas:** ticket-guard, documentation, intake, workflow-commands
**Status:** Approved 2026-12-07
**Branch:** spec/current-state-and-drift, base feat/common-ground-in-planning at 3dbc1bc
**Created:** 2026-12-07

---

## Readiness

Every ticket the tracker groups under this spec, checked against the code before planning.

| Ticket | Readiness | Evidence or question |
|--------|-----------|----------------------|
| 505 | Ready | `currentstate.py::check` compares one SHA only. Owner decision 2026-12-07: warn on commits since the build that touch a file matching the system description's `sources:` patterns |
| 506 | Ready | `boundary.py::TEST_CASE` matches `test(` after a dot; a test for the no-match case already exists to extend |
| 507 | Ready | The procedure's section 2 template is prose with no table; `currentstate.py::components` already compiles a four-column table, so only the template and a test change |
| 508 | Ready | `docs.py::drift` uses the range `verified..HEAD` with no ancestry test; all 14 drifted docs here have an audit commit that is not an ancestor of HEAD |
| 509 | Ready | `docs.py::_code_reasons` flags on any pattern match. Owner decision 2026-12-07: pattern-only matches go in a separate `notes` list, a doc with only notes is not drift, the compiled state moves to schema 2, and `docs-affected` stays as it is |
| 510 | Ready | `docs.py::check` reads every `path::symbol` as a citation; `guard docs-check` exits 1 here on three examples. Owner decision 2026-12-07: a frontmatter list of example citations |
| 511 | Ready | The four gaps are at `plugin/commands/spec/current.md` lines 35, 38, 45 and 61; `scripts/test-command-rules.sh` pins the Step 2 strings |
| 512 | Ready | Runs last: it depends on #508 and #509, and it reruns the docs every other ticket touches |
| 513 | Ready | Nothing runs the script. Owner decision 2026-12-07: remove it and update the four docs and the test that name it |

Only Ready tickets enter the plan and the goal prompt. Already done tickets are closed by `spec:complete`.

## 1. Purpose

Running `spec:current` on this repository for the first time showed that the freshness check, the drift check and the citation check report things that are not true here: a compiled state called fresh while the code moved, every doc flagged as drifted by its own creation, and correct docs failing the citation check. This spec makes those three checks say what is the case, fixes the command and template text that led to them, and then brings the docs they flag up to date. It is also the first spec this repository runs through its own workflow.

## 2. Scope

**In:**
- #505: `guard current-state --check` warns when commits since the build touch the description's sources, and prints `stale` when the compiled drift list or findings no longer match
- #506: the tamper scan stops reading a regular expression's `.test()` call as a test case
- #507: the system description template writes a component table the compile step accepts
- #508: `docs-drift` no longer flags a doc by the commit that created it, and a missing audit commit gives one clear line
- #509: `docs-drift` separates pattern-only matches from changed cited symbols, and a cited symbol matches only its own definition
- #510: a doc can list example citations in frontmatter, and `guard docs-check` exits 0 on this repository
- #511: `spec:current` states the four steps it left out
- #512: the ten docs that cite changed guard code are rerun through intake
- #513: `scripts/migrate-frontmatter.py` is removed, with the docs and the test that name it

**Out:**
- The triage rule that cuts a spec branch from the default branch. This spec's branch was cut from the feature branch by hand; the rule has no ticket yet
- Exporting guard evidence for CI to check a contributor's run
- `built_at.head` in the compiled state, which will stop being an ancestor after a squash merge, the same fault #508 fixes for docs. Noted as debt, not fixed here
- Any change to `guard docs-affected`, the per-ticket check

## 3. Success criteria

- `guard docs-check` exits 0 on this repository
- `guard docs-drift` lists no doc for the commit that created it, and no doc for a pattern match alone
- `guard current-state --check` prints `fresh` right after `spec:current`, and a warning line after a commit to a file under the description's sources
- `make guard-check`, `make validate` and `make test` pass on the spec branch
- `plugin/runtime/guard.pyz` is rebuilt in every ticket that changes guard source

## 4. Design

| Area | Decision |
|------|----------|
| Freshness (#505) | The warning never changes the exit code or the first word, so `cmd_current_state` and the commands that read `fresh` keep working. `stale` is added for a compiled drift list or findings that differ from the live ones (code map: `cli.py::cmd_current_state` lines 443 to 446 test for the exact word) |
| Drift row shape (#509) | A drift row gains a `notes` list beside `reasons`. `currentstate.validate` and the schema version move to 2. A doc with only notes is left out of the drift rows |
| Symbol matching (#509) | `_word` is shared by `check` and `_code_reasons`. It is split, so tightening the drift match does not change which citations resolve in `docs-check` |
| Audit commit (#508) | The doc's own adding commit is excluded from the range. `docs-check` still exits 1 on a missing audit commit; only the message changes |
| Example citations (#510) | A frontmatter list of exact citation strings that `check` skips. Nothing is added to the prose, so nothing renders on the docs site |
| Template (#507) | The procedure shows a table with a Status column holding one exact word and a separate call-path column. The test reads the table out of the procedure file and compiles it |
| Order | One ticket at a time: #506, #507, #508, #509, #510, #505, #511, #513, #512. The five guard tickets each rebuild the archive, which always conflicts if two run together. #505 follows #509 because it compares drift rows. #512 is last so its reruns cover every earlier doc edit |

## 5. Reuse

- Temporary git repositories in tests: the `git_repo` fixture and `GitRepo.write/commit/git/head` in `runtime/tests/conftest.py`
- The shipped archive as a process: `guard_cli` in `runtime/tests/conftest.py`
- Description and findings fixtures: `SD`, `FINDINGS`, `with_state` in `runtime/tests/test_guard_current_state.py`
- Docs with an audit commit: `with_docs`, `FULL`, `drift_repo`, `drift` in `runtime/tests/test_guard_docs.py`
- A ticket in goal mode: `marker.start` and `last` in `runtime/tests/test_guard_boundary.py`
- Frontmatter, patterns and citations: `frontmatter`, `sources`, `citations`, `CITE`, `HUNK` in `runtime/ticket_guard/docs.py`
- Commit and ancestry checks: `_is_commit` in `docs.py`, `git` and `top` in `gitutil.py`
- Live state for the freshness comparison: `build`, `findings`, `LAST_UPDATED` in `currentstate.py`
- Tests that read repository files: `ROOT = parents[2]` in `runtime/tests/test_intake_features.py`

## 6. Debt in scope

- `docs.py::_word` serves two callers with different needs; #509 splits it
- The "is not a commit" text is written twice in `docs.py`; #508 leaves one
- `test_guard_docs.py` asserts wording that #508 and #509 change; each ticket updates its tests
- `plugin/commands/spec/diff.md`, `spec/triage.md` and `common-ground.md` repeat the freshness rule in prose; #505 updates them
- The procedure's Phase 3 contradicts the no-completed-spec path; #511 fixes it with the command

## 7. Risks

- **A guard change breaks a live goal run** (medium likelihood, high impact): this spec changes the guard that enforces its own run. Covered by rebuilding the archive in each guard ticket and by `make test` in every ticket's checks
- **#512 cannot finish unattended** (medium, medium): intake procedures have owner checkpoints. Covered by running it last, so a block there leaves the other eight Done
- **The schema change strands an old compiled state** (low, medium): a state built at schema 1 is read by a guard at schema 2. Covered by #509's test for an old file, which must report it as stale, not crash
- **Docs touched by many tickets conflict** (high, low): `features.md`, `glossary.md` and `api-reference.md` are each affected by five tickets. Covered by one ticket at a time and by #512's reruns at the end

## 8. Linked tickets

Group: #514 `current-state-and-drift`. Tickets: #505, #506, #507, #508, #509, #510, #511, #512, #513.

## Completion report

Completed on 2026-12-08. 36 tickets are Done and none is Blocked. Each had its own commit on the spec's working branch, which the owner keeps; the release carries the work as one squashed commit, and the plan's Completion Status rows hold each ticket's evidence.

### What happened

- **The nine planned tickets and #520** (2026-12-06 and 2026-12-07, in goal runs): #506, #507, #508, #509, #510, #505, #511, #513 and #512 as planned. #520 (`guard block` and `guard rerun` keep a patch's last line) was found by the first run and done attended between runs. #505 and #511 were blocked in a run, by a tamper-scan false positive and by a RED the replay could not rerun, and were finished afterwards.
- **Fix tickets rv-1 to rv-25** (2026-12-07 and 2026-12-08): the fixes the owner picked from three reviews, of this spec, of `plan-checks` and of the branch below it, and from the rechecks of those fixes. They cover the saved patch's bytes, test detection, test patterns fixed when a ticket starts, docs waivers that reach the gate, the gate's reading of changed-assumption rows, owner decisions bound to what was ruled on, the tally's reading of tables and fences, the freshness check, the two planning eval scorers, git commands run from any folder, the add-only rule for a frozen test file, and the refusal to start a committed ticket again in a goal run.
- **rv-26** (2026-12-07, attended): the doc corrections the owner ruled at triage, and five entries in the Known limits of `docs/security/security.md`.

### Deviations

- After two rounds in which fixes kept reopening, the owner ended the fix passes on 2026-12-08: regressions were fixed, and what a recheck still found was written into Known limits. rv-23's flag for a test change between tickets was removed again by rv-24.
- The blocking finding F1 (test detection by pattern) is `wontfix` as a documented limit. The other open warnings of the review are `wontfix` by the owner's ruling, except the four rv-26 corrected.
- The review's working files are not in this folder. `review/` keeps the rollup, the docs waivers with their rulings, the docs verify table and the exported decisions; the plan's `red/` notes and the reviewers' files are kept by the owner outside the repository.

### Debt

- **Paid:** the five items of section 6, and `scripts/migrate-frontmatter.py`, removed with #513.
- **Found:** the guard reads Markdown that the session it constrains writes, and keeps its state in files that session can reach. The limits this leaves are listed in the Known limits of `docs/security/security.md`. Guard-owned records and pinned settings are planned as the first spec after the v0.6.0 release.

### Follow-ups

The plan's Proposed tracker changes table lists 42 follow-ups; none is filed yet. The owner files them after the merge.

### Docs

`flows/user-flow.md` and `operations/analytics-events.md` are related to docs this spec changed and needed no change: both describe the docs site, which the spec does not touch. Docs verify found 22 stale sentences; 19 were corrected and 3 declined, as `review/docs-verify.md` records.
