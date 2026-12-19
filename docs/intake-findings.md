# Intake Findings

Issues found while running intake on 2026-11-28, at intake/2026-11-28 a8be463. Found by reading code to
document and test it, not by a dedicated audit, so the list is a starting backlog. Findings are suspected
until triaged.

Statuses were checked against `main` at a5d98bc on 2026-12-03, by running the test named in each entry or
reading the file it names, and again at 4025e2d for F-006. All 13 findings are fixed, F-006 and F-007 each with one stated limit. Each entry describes the behavior as intake found it,
and its Status line says what changed.

**Status values:** `open` (default), `ticketed: <ref>`, `accepted-risk`, `fixed`, `invalid`.

## Summary

| ID | Finding | Severity | Area | Status | Surfaced by |
|----|---------|----------|------|--------|-------------|
| F-001 | `CLAUDE.md` lists what ships in `plugin/` and leaves out `agents/` | Low | docs | fixed | intake:existing-docs |
| F-002 | A malformed end-of-support date from endoflife.date stops the whole baseline check | Low | scripts | fixed | intake:document-codebase |
| F-003 | Generated Astro type files are tracked in a root `.astro/` folder nothing reads | Low | repo layout | fixed | intake:document-file-tree |
| F-004 | The docs site imports a script from a CDN by major version with no integrity check | Low | site | fixed | intake:document-integrations |
| F-005 | The guard builds file names from the spec and ticket arguments without checking them | Low | guard | fixed | intake:document-security |
| F-006 | The guard's refusal to record owner decisions in a goal run rests on a marker field the same caller can change | Medium | guard | fixed | intake:document-security |
| F-007 | `guard run red` records a valid RED for a failing command that never ran the ticket's tests | Low | guard | fixed | intake:document-authorization |
| F-008 | A corrupt marker or evidence file makes guard commands end in a traceback and makes the hooks stand down | Low | guard | fixed | intake:document-authorization |
| F-009 | A docstring says owner decisions come from the shared git directory; each linked worktree has its own store | Low | guard | fixed | intake:document-authorization |
| F-010 | The docs site's sidebar lists three guides twice | Low | site | fixed | intake:document-user-flow |
| F-011 | The commit hook and the site pin different prettier versions | Low | tooling | fixed | intake:document-config |
| F-012 | A refused owner decision in a goal run leaves no record | Low | guard | fixed | intake:testing-owasp |
| F-013 | CI runs three of the shell suites and none of the pytest suites or the archive check | Low | ci | fixed | intake:create-system-description |

## Open questions

| # | Command | Question | Draft decision |
|---|---------|----------|----------------|
| 1 | intake:existing-docs | The 550 Markdown files under `plugin/` are both the product and prose. Should intake list and claim-check them as owner docs? | No: they are the source the plugin ships, checked by `skill-linter`. Only `plugin/README.md` is listed |
| 2 | intake:document-codebase | `make guard-check` compares `plugin/runtime/guard.pyz` byte for byte with a build of `runtime/`, so a docstring added under `runtime/` fails `make test` until the archive is rebuilt, and the archive is a shipped runtime file intake may not change. (Since 111c923 the check compares the files inside the archive, not its bytes; a changed docstring still makes it stale.) Should intake document `runtime/ticket_guard/` and rebuild the archive? | No: `runtime/` is left as it is (96 of its 217 modules, classes and functions have docstrings). The owner can rerun `intake document-codebase runtime/` and run `make guard` in the same commit |
| 3 | intake:document-codebase | The docstring pass covered the three scripts CI and the build run (`eol_check.py`, `skill_baselines.py`, `build-guard.py`). The eval scorers under `scripts/eval_*.py` still have 54 undocumented functions, nested helpers included (counted before ticket 513 removed a one-off migration script, whose functions are in that figure). Finish them? | Not in this run: the scorers are maintainer tools with module docstrings; 120 of the 174 units under `scripts/` are documented after this pass, up from 102. Rerun `intake document-codebase scripts/` to finish. After the merge with `main` on 2026-12-03 only the `skill_baselines.py` docstrings remain: `eol_check.py` and `build-guard.py` are `main`'s files |
| 4 | intake:document-api | The repository has no network API. The procedure's failure condition says to state that and stop; its definition of an operation ("anything a caller or event can invoke and the backend runs") fits the guard's 30 subcommands and hooks. Which applies? | The command line is inventoried as OP-001 to OP-030, so the access matrix and its tests have rows to work with. Drop the inventory if the owner reads the guard as a tool and not a backend |
| 5 | intake:document-security | F-006 is rated on what the repository shows: sessions that `guard run-batches` starts are denied the `decide` commands by `runtime/rubric/batches.py::DENY`. Are goal runs ever started without that deny list (a plain session given `/goal`)? | Assumed no: the owner's `docs/GOAL_RUNS.md` gives a launch command with the denies. |
| 6 | intake:testing-setup | The procedure asks for `test:unit`, `test:integration`, `test:e2e` and `test:all` scripts and an e2e driver. This project runs tests through `make`, and installing Playwright needs the site's `npm ci` and a browser download. Add Makefile targets per layer, and install a browser driver for the docs site? | No targets added: `make guard-test` and `make scripts-test` are the unit and integration layers and `make test` is the aggregate. The e2e layer is one scaffolded test that skips as BLOCKED. If the owner wants the site tested in a browser, install Playwright under `site/` and replace the scaffold |

## Findings

### F-001 CLAUDE.md's list of what the plugin ships leaves out agents/
- **Severity:** Low (docs). Row: Low, drift; no adjustment
- **Status:** fixed in f0bd7ca: the list in `CLAUDE.md` names `agents/`
- **Location:** `plugin/agents/code-reader.md` (and the seven other files in `plugin/agents/`)
- **What:** `CLAUDE.md` ("Plugin Folder") says "Only what is inside `plugin/` ships (`.claude-plugin/plugin.json`, `skills/`, `commands/`, `references/`, `hooks/`, `runtime/guard.pyz`, `README.md`, `LICENSE`)". `plugin/` also holds `agents/` with eight agent definitions, which `README.md` and `plugin/README.md` describe as shipped.
- **Impact:** A maintainer reading the list would not know the agent files ship and need the same release care.
- **Recommendation:** Add `agents/` to the list in `CLAUDE.md`.
- **Surfaced in:** [intake-existing-docs.md](intake-existing-docs.md)
- **Tests:** none: a sentence in an owner doc, nothing to run; evidence: `grep -n "agents/" CLAUDE.md`

### F-002 A malformed end-of-support date stops the whole baseline check
- **Severity:** Low (scripts). Row: Low, wrong behavior that stores nothing; no adjustment
- **Status:** fixed in #402 (e327b87): a malformed date is reported as not checked and the other products are still listed
- **Location:** `scripts/eol_check.py::evaluate`, `scripts/eol_check.py::check`
- **What:** `check` catches a fetch error per product, and its comment says "One product's network or payload error must not sink the whole run." `evaluate` runs outside that `try`, and it parses `eolFrom` with `date.fromisoformat`. A release whose `eolFrom` is a string that is not an ISO date raises ValueError out of `check`, so no report is written for any product. Confirmed by test; the API has not been seen to send such a value.
- **Impact:** The weekly `baseline-eol.yml` job would fail with a traceback instead of reporting the other products and marking this one "not checked".
- **Recommendation:** Treat an unparsable `eolFrom` as a payload error for that product: return "not checked" with a note.
- **Surfaced in:** `intake:document-codebase`, while reading `scripts/eol_check.py::evaluate` and `scripts/eol_check.py::check`
- **Tests:** `scripts/tests/test_eol_check.py::test_malformed_eol_is_not_checked_and_report_lists_other_products`

### F-003 Generated Astro files tracked at the repository root
- **Severity:** Low (repo layout). Row: Low, dead code; no adjustment
- **Status:** fixed in f0bd7ca: the four files are no longer tracked and `.gitignore` ignores `.astro/` at any depth
- **Location:** `.astro/content.d.ts` (and the three other files in `.astro/`)
- **What:** Four files Astro generates (`content.d.ts`, `types.d.ts`, `content-assets.mjs`, `content-modules.mjs`) are tracked in `.astro/` at the root. The site lives in `site/`, and `.gitignore` ignores `site/.astro/` only. The folder's history is one commit, "WIP adds doc site".
- **Impact:** None at run time. The files are stale and can mislead a reader about where the site is.
- **Recommendation:** Remove the folder from version control and ignore `.astro/` at any depth.
- **Surfaced in:** [architecture/file-tree.md](architecture/file-tree.md)
- **Tests:** none: dead files, nothing to run; evidence: `git ls-files .astro` (prints nothing)

### F-004 Docs site loads mermaid from a CDN without a pinned version or integrity check
- **Severity:** Low (site). Row: Low, a hardening gap with no exploit path shown; no adjustment
- **Status:** fixed in #417 (95d81a4): mermaid is a dependency of the site at an exact version and is bundled with it
- **Location:** `site/astro.config.mjs` (the inline module script in the Starlight `head` option)
- **What:** Every page of the docs site imports the mermaid library from a public CDN. The address names the major version only, so the file served can change without a change here, and the import has no integrity check. The site would run whatever the CDN serves under that address.
- **Impact:** A compromised or mistaken CDN release would run in every visitor's browser on the docs site. The site holds no accounts or sessions, so the reach is the page itself and the contact form.
- **Recommendation:** Pin an exact version and bundle the library with the site, or load it with an integrity hash.
- **Surfaced in:** [architecture/external-integrations.md](architecture/external-integrations.md)
- **Tests:** `scripts/tests/test_intake_owasp.py::test_A03_F004_site_bundles_mermaid_at_an_exact_version_and_imports_no_script_by_url`

### F-005 Spec and ticket names reach file paths unchecked
- **Severity:** Low (guard). Row: Low, a hardening gap with no exploit path shown; no adjustment
- **Status:** fixed in #405 (22ffd79): a spec or ticket name that is not a single path segment is refused before it is joined into a path. Superseded in guard-removal (v0.6.0) for the guard's own files, which are gone; `rubric block` and the spec folder lookup keep the check
- **Location:** `runtime/rubric/block.py::save_and_restore`, `runtime/rubric/settings.py::spec_dir`
- **What:** At the time of intake the guard joined the `ticket` argument into the names of its evidence, log and saved-work files, and the `spec` argument into the spec folder path, as given. A name that holds path parts makes the guard write outside its own folder. Confirmed by running the guard in a throwaway repository. The caller already has the user's rights on the machine, so nothing is gained that the caller could not do directly; no path from untrusted input to these arguments was shown.
- **Impact:** A malformed ticket id (from a plan file or a tracker) puts guard files in unexpected places, and the hooks then read evidence from there.
- **Recommendation:** Reject a spec or ticket name that is not a single path segment.
- **Surfaced in:** [security/security.md](security/security.md)
- **Tests:** `runtime/tests/test_guard_input_validation.py::test_spec_dir_rejects_path_parts`, `runtime/tests/test_guard_input_validation.py::test_block_rejects_names_with_path_parts_before_changing_anything`

### F-006 Goal-mode refusal of owner decisions depends on a field the caller controls
- **Severity:** Medium (guard). Row: High, someone gains another role's powers; one down, a control stops it first (the tool deny list, now `runtime/rubric/batches.py::DENY`)
- **Status:** fixed in 8a00bf8, f230624, f95b992 and 4025e2d. Superseded in guard-removal (v0.6.0): the ticket guard was removed. The goal-mode marker and its refusal are gone, so the control this finding hardened no longer exists. By the owner's decision the launch deny list is now the only control that keeps a goal run from `rubric decide` and `rubric decisions import`, and since launcher-interface (#593) goal launches no longer deny edit-tool writes to the decision store, which no check reads since v0.6.0. A shell write to the store stays outside every rule
- **Location:** `runtime/rubric/batches.py::DENY`, `runtime/rubric/batches.py::_edit_denies`
- **What:** At the time of intake this concerned OP-001, OP-003 and OP-006 in the `goal` column and, through them, OP-007, OP-009 and OP-012 (INV-4, INV-9). Owner decisions are meant to be recorded only by a person (INV-9 in `docs/domain/features.md`). At the time of intake the guard enforced this by refusing `decide` and `decisions import` only while the marker's mode was `goal`. The marker's mode could then be changed, and the marker removed, through other guard commands that had no caller check, after which the refusal no longer applied. Confirmed then by running the guard in a throwaway repository. Sessions started by `guard run-batches` were also denied the decide commands by Claude Code's tool rules. The fixes made the refusal outlast the marker, denied goal-mode edits to the guard's own files and refused a goal session's attempt to lift its own mode; all of that went with the guard.
- **Impact:** An unattended session not covered by the deny list could record a `wontfix` or `accepted` on a review row and have it counted as the owner's.
- **Recommendation:** Start goal runs only through `rubric launch` or `rubric run-batches`, which pass the deny list.
- **Surfaced in:** [security/security.md](security/security.md), [security/authorization.md](security/authorization.md)
- **Tests:** `runtime/tests/test_rubric_moved_guard_commands.py::test_deny_set_blocks_every_rubric_decide_form`, `runtime/tests/test_rubric_goal_write_denies.py::test_goal_launch_denies_edits_to_the_ticket_files`

### F-007 RED is recorded for a failing command unrelated to the new tests
- **Severity:** Low (guard). Row: Low, depends on an unstated rule (the code never says the command must run the changed tests); no adjustment
- **Status:** fixed in 6658dc1 and 272ee25. Superseded in guard-removal (v0.6.0): the ticket guard was removed. The guard no longer records RED during a run. `rubric check`'s `red` record reruns each test the plan names at the parent of its ticket's commit and requires it to fail there and pass at HEAD, so a RED can no longer rest on an unrelated failing command
- **Location:** `runtime/rubric/red.py::check`
- **What:** OP-004 as `attended` and `goal`: INV-7. With type `test`, a run counted as RED when a test file changed since the start commit, no other file did, and the command exited non-zero without looking like a missing runner or a collection error. Nothing tied the command to the changed test files, so any failing command was recorded as a valid RED for them. The `stand-in` type needed only a non-zero exit. Confirmed by running the guard in a throwaway repository.
- **Impact:** The evidence could say a ticket was built test first when its tests never failed.
- **Recommendation:** None now: the review's `red` record runs the named tests themselves.
- **Surfaced in:** [security/authorization.md](security/authorization.md)
- **Tests:** none of the guard's remain; the `red` record runs in every `spec:review`

### F-008 A corrupt guard file is not handled
- **Severity:** Low (guard). Row: Low, an error answered without harm; no adjustment
- **Status:** fixed in #405 (22ffd79), b46181f and f95b992. Superseded in guard-removal (v0.6.0): the ticket guard was removed. The marker and evidence files are gone and nothing reads them. A settings file that is not JSON still gives a one-line error naming the file
- **Location:** `runtime/rubric/settings.py::load`, `runtime/rubric/gitutil.py::read_jsonl`
- **What:** At the time of intake a marker that was not valid JSON, or one bad evidence line, raised an exception the guard's command line did not catch, so it printed a Python traceback and exited 1, and its hooks stood down until the file was repaired. Confirmed by running the guard in a throwaway repository.
- **Impact:** A half-written or hand-edited guard file turned enforcement off without saying so in the session.
- **Recommendation:** None now for the guard; keep one-line errors for the settings file.
- **Surfaced in:** [security/authorization.md](security/authorization.md)
- **Tests:** `runtime/tests/test_intake_features.py::test_a_config_that_is_not_json_is_refused_with_exit_1`

### F-009 Docstring says decisions come from the shared git directory
- **Severity:** Low (guard). Row: Low, drift; no adjustment
- **Status:** fixed in #407 (315dbad): decisions are stored in the common git directory and shared by every worktree. Superseded in guard-removal (v0.6.0): the ticket guard was removed. The store stays where it was, read and written by `rubric decide` and `rubric decisions`
- **Location:** `runtime/rubric/decisions.py::decide`, `runtime/rubric/gitutil.py::common_guard_dir`
- **What:** At the time of intake a docstring of the guard's spec status said "owner decisions come from the shared git dir", while the store's folder came from the worktree's own git directory, so each linked worktree had its own decisions and a decision recorded in one was not seen by the gate in another.
- **Impact:** An owner who worked in worktrees could record a decision the gate elsewhere never read.
- **Recommendation:** None now.
- **Surfaced in:** [security/authorization.md](security/authorization.md)
- **Tests:** `runtime/tests/test_guard_decisions.py::test_decisions_are_shared_across_worktrees_via_common_git_dir`

### F-010 Duplicate entries in the docs site sidebar
- **Severity:** Low (site). Row: Low, inconsistency; no adjustment
- **Status:** fixed in f0bd7ca: each guide is listed once
- **Location:** `site/astro.config.mjs` (the `sidebar` option, Guides group)
- **What:** The Guides group lists Workflow Commands, Intake, Tracker Setup, Goal Runs, then Tracker Setup, Intake and Goal Runs again, before Common Ground. Three links appear twice.
- **Impact:** Visitors see repeated entries in the navigation. Nothing breaks.
- **Recommendation:** Remove the second Tracker Setup, Intake and Goal Runs entries.
- **Surfaced in:** [flows/user-flow.md](flows/user-flow.md)
- **Tests:** `scripts/tests/test_intake_user_flows.py::test_F010_guides_group_lists_each_link_once`

### F-011 Two prettier versions format the same files
- **Severity:** Low (tooling). Row: Low, inconsistency; no adjustment
- **Status:** fixed in #411 (d43f4e7): the hook pins the version `site/package-lock.json` resolves, and `scripts/test-prettier-pin.sh` fails when the two differ
- **Location:** `.pre-commit-config.yaml` (the local `prettier` hook), `site/package.json` (`devDependencies.prettier`)
- **What:** The pre-commit hook installs prettier 3.5.3 for files under `site/` and `assets/`. `site/package.json` asks for prettier ^3.10.1, which `make lint`, `make format` and the site workflow use. The owner's `CONTRIBUTING.md` says formatting is enforced by the hooks and by CI, as one rule.
- **Impact:** A file the commit hook formats can fail the CI check, or the reverse, when the two versions differ on a rule.
- **Recommendation:** Pin one version in both places, or have the hook run the site's own prettier.
- **Surfaced in:** [operations/configuration.md](operations/configuration.md)
- **Tests:** none in pytest: a shell suite checks it; evidence: `bash scripts/test-prettier-pin.sh`

### F-012 A refused owner decision leaves no record
- **Severity:** Low (guard). Row: Low, a hardening gap with no exploit path shown; no adjustment
- **Status:** fixed in bbca249. Superseded in guard-removal (v0.6.0): the ticket guard was removed. `decide` and `decisions import` no longer refuse a goal run, so there is no refusal to record; the launch deny list stops the command before it runs (F-006)
- **Location:** `runtime/rubric/batches.py::DENY`
- **What:** At the time of intake, when `decide` or `decisions import` was refused because a goal run was active, the guard printed the refusal and wrote nothing, so a later reader of the ticket's evidence could not see that an unattended session had tried to record an owner decision.
- **Impact:** The attempt that F-006 describes left no trace when it failed at the first step.
- **Recommendation:** None now.
- **Surfaced in:** `intake:testing-owasp`, while mapping the tests to the logging category
- **Tests:** `runtime/tests/test_rubric_moved_guard_commands.py::test_deny_set_blocks_every_rubric_decide_form`

### F-013 Most of `make test` never runs in CI
- **Severity:** Low (ci). Row: Low, a hardening gap with no exploit path shown; no adjustment
- **Status:** fixed in #415 (0ae98f5): a `test` job in `validate.yml` runs `make test` on every pull request
- **Location:** `.github/workflows/validate.yml` (the `validate` job), `Makefile` (the `test` target)
- **What:** `make test` runs the archive check, the guard's pytest suite, the scripts' pytest suite and twelve shell suites. The only workflow that tests, `validate.yml`, runs `skill-linter` and three of the shell suites (`test-plugin-tree.sh`, `test-command-docs.sh`, `test-doc-links.sh`). No workflow runs pytest, `make test` or `make guard-check`, so a pull request that breaks the guard, or changes `runtime/` without rebuilding `plugin/runtime/guard.pyz`, passes CI. The owner's `CLAUDE.md` says `make validate` "is the same check CI runs", which holds for validation and says nothing about the tests.
- **Impact:** The shipped archive can drift from its source, and guard regressions can reach `main`, with CI green. The tests, the ones intake added included, guard only the machine they are run on.
- **Recommendation:** Add `make test` (or at least `make guard-check`, `make guard-test` and `make scripts-test`) to the validate workflow. Phase 4 of intake, the PR gate, covers this.
- **Surfaced in:** [system-description.md](system-description.md)
- **Tests:** none: CI configuration, nothing to run locally; evidence: `grep -n "make test" .github/workflows/validate.yml`

## Test coverage

Every finding is fixed, two of them with a stated limit, so no characterization and expected-fail pair is left. The regression test for each is on its `Tests:` line above; F-001, F-003 and F-013 have none, because nothing can be run for them.
