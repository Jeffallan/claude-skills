# Rubric runtime core implementation plan

**Spec:** rubric-runtime-core
**Status:** Draft, waiting for owner approval

Planned against `main` at a9c76ea. Sources: the approved overview, decision log rows 1 to 36 in `rubric-review-workflow-2026-12-08.md`, and six read-only code reads (tool and moved commands; JUnit, RED and status; external-tool checks; two RED test designs; order and build risks). Built from a hand-written `/goal` prompt, not the plugin's goal runner (row 13).

## Summary

| Metric | Value |
|--------|-------|
| **Tickets** | 44 (rrc-1 to rrc-14, plus rubric-runtime-core-rv-1 to rv-30 from spec:review) |
| **Branch** | `spec/rubric-runtime-core` |
| **Verification** | `make guard-check`, `make validate`, `make guard-test`, `make scripts-test`, `bash scripts/test-plugin-tree.sh`, the config's shell-suite loop |

---

## Completion Status

| Ticket | Status | Completed Date | Notes |
|--------|--------|----------------|-------|
| rrc-1 | Done | 2026-12-08 | test_rubric_core.py 13 passed (RED: 13 ModuleNotFoundError); guard.pyz byte-identical; guard-test 1415, scripts-test 288 green |
| rrc-14 | Done | 2026-12-08 | Refactor stand-in: guard-test 1415 and scripts-test 288 green before and after, 0 test files edited; rubric imports no guard-state module; 94 citations moved, docs-check consistent |
| rrc-2 | Done | 2026-12-08 | test_rubric_docs_check.py 9 passed (RED: exit 2 invalid choice, no rubric.checks); parity with guard on 6 trees and this repo; outside a repo guard exits 1 not 2, so the test asserts parity |
| rrc-13 | Done | 2026-12-08 | test_rubric_moved_commands.py 16 passed (RED: exit 2 invalid choice); spec-index, current-state, docs-drift identical to guard on this repo; either-wording --check both ways |
| rrc-11 | Done | 2026-12-08 | test_rubric_tickets.py 10 passed (RED: no rubric.tickets, checks absent from rubric check); status and outside-plan checks in rubric check, spec from --spec or the spec/ branch |
| rrc-12 | Done | 2026-12-08 | test_rubric_block.py 14 passed (RED: exit 2 invalid choice); test_guard_block.py 39 passed unchanged; refuses on any guard marker and a --start that is not HEAD |
| rrc-3 | Done | 2026-12-08 | test_rubric_junit.py 24 passed (RED: no rubric.junit); pytest XML captured from pytest 8.3.4; jest-junit, gotestsum, Surefire, Vitest literals; suite and tests-removed checks in rubric check with --allow |
| rrc-4 | Done | 2026-12-08 | test_rubric_red.py 10 passed (RED: no rubric.red, no --test); first Ticket: commit's parent with HEAD's tests overlaid; pytest collection failures no longer match a test name |
| rrc-9 | Done | 2026-12-08 | test_rubric_shuffle.py 8 passed (RED: no rubric.shuffle); seed recorded, gating false, pytest hint names pytest-random-order only |
| rrc-5 | Done | 2026-12-08 | test_rubric_coverage.py 13 passed (RED: no rubric.coverage); stubs replay diff-cover 12.0.0 captures; lcov input confirmed; no --json-report in 12.0.0, so the console report is parsed (the plan made that flag conditional) |
| rrc-6 | Done | 2026-12-08 | test_rubric_structure.py 10 passed (RED: no rubric.structure); stubs replay lizard 1.26.1 and jscpd 5.4.3 captures; --baseline-from-ref and --fail-on-new-clones confirmed; guard metrics tests pass |
| rrc-7 | Done | 2026-12-08 | test_rubric_security.py 11 passed (RED: no rubric.security); stubs replay gitleaks 8.30.1, semgrep 1.186.0 and osv-scanner 2.7.1 captures; osv from the one online scan the owner allowed (question 1); osv exits 128 with no lockfile |
| rrc-8 | Done | 2026-12-08 | test_rubric_api.py 12 passed (RED: no rubric.api, no --allow-break); stubs replay oasdiff 1.42.0, buf 1.76.0 and graphql-inspector 8.0.0 captures; buf exits 100 on a break, parsed from its JSON lines |
| rrc-10 | Done | 2026-12-08 | test_rubric_lint.py 11 passed (RED: no rubric.lint); stubs replay pre-commit 4.2.0 (local pygrep hook) and semgrep 1.186.0 layer-rule captures; both checks run in a worktree at HEAD |
| rubric-runtime-core-rv-1 | Done | 2026-12-08 | RED `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_security.py -q -p no:cacheprovider` exit 1 (3 failed); GREEN same command exit 0 (14 passed); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated architecture/external-integrations.md; checked operations/analytics-events.md (grep for osv, vulnerab and dependenc finds no line; it describes events, not the dependency check's keying), operations/configuration.md (its only dependency line (141] is about lint installs; no rubric key changed, osv keying is described in external-integrations.md), security/security.md (grep for osv and vulnerab finds no line; the scratch-folder and redaction claims are untouched by the keying change), system-description.md (the dependency table rows and the supply-chain bullet name tools, not how osv findings are compared; nothing about keying to correct); stub stdout gains `{cwd}` for absolute paths |
| rubric-runtime-core-rv-2 | Done | 2026-12-08 | RED `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_block.py -q -p no:cacheprovider` exit 1 (2 failed); GREEN `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_block.py tests/test_guard_block.py -q -p no:cacheprovider` exit 0 (55 passed); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated architecture/api-reference.md, architecture/data-model.md, domain/features.md; checked domain/user-model.md (line 40 says rubric block refuses while a marker exists; this ticket changes neither the refusal nor the marker), domain/glossary.md (grep finds no rubric block, blocked/ or .patch line; its terms are unchanged), flows/user-flow.md (grep finds no rubric block or saved-patch line; no flow step changes), security/authorization.md (its block-related row (151] is about clearing the marker, which this ticket does not touch), system-description.md (grep finds no rubric block or saved-patch line; component rows are unchanged), security/security.md (line 77 says rubric block resets only to HEAD after proving its patch applies; still true, the retry and commit-failure changes add no control) |
| rubric-runtime-core-rv-3 | Done | 2026-12-08 | RED `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_api.py -q -p no:cacheprovider` exit 1 (4 failed); GREEN same command exit 0 (16 passed); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated architecture/external-integrations.md, operations/configuration.md; checked architecture/file-tree.md (grep for graphql, api.py and api-breaks finds no line; nothing it says covers how schemas are grouped or load errors read), operations/analytics-events.md (grep for graphql, api.py and api-breaks finds no line; nothing it says covers how schemas are grouped or load errors read), security/security.md (grep for graphql, api.py and api-breaks finds no line; nothing it says covers how schemas are grouped or load errors read), system-description.md (grep for graphql, api.py and api-breaks finds no line; nothing it says covers how schemas are grouped or load errors read); new captures from graphql-inspector 8.0.0 in the npx cache, network cut off |
| rubric-runtime-core-rv-4 | Done | 2026-12-08 | RED `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_api.py -q -p no:cacheprovider` exit 1 (3 failed); GREEN same command exit 0 (19 passed); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated operations/configuration.md; checked architecture/external-integrations.md (its tool rows say how each tool runs and reads; a schema removed on the branch runs no tool, and discovery is described in configuration.md), architecture/file-tree.md (grep for apiSchemas, api.py and schema finds no claim about which schemas are discovered; the removed-schema break changes none of its lines), security/security.md (grep for apiSchemas, api.py and schema finds no claim about which schemas are discovered; the removed-schema break changes none of its lines), system-description.md (grep for apiSchemas, api.py and schema finds no claim about which schemas are discovered; the removed-schema break changes none of its lines) |
| rubric-runtime-core-rv-5 | Done | 2026-12-08 | RED `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_core.py -q -p no:cacheprovider` exit 1 (2 failed); GREEN same command exit 0 (15 passed); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated operations/configuration.md, security/security.md; checked architecture/api-reference.md (cites DEFAULTS only for guard.greenFailLimit (line 99]; DEFAULTS is unchanged and that key is not a rubric key), architecture/file-tree.md (cites DEFAULTS for the specsRoot default (line 127]; unchanged, specsRoot is still read from the working tree), domain/glossary.md (cites DEFAULTS for specsRoot (line 45]; unchanged, not a rubric key), architecture/data-model.md (its settings lines (13, 65] cover guard.testPatterns writes and the marker copy; neither reads a rubric key), architecture/external-integrations.md (its rows say how each tool runs; where a rubric key is read from is described in configuration.md), domain/user-model.md (grep finds no claim about where settings are read from), security/authorization.md (its settings rows concern guard.testPatterns and --set (OP-034]; no rubric key), system-description.md (lines 58 and 108 say the guard is configured through workflow-config.json, still true; they say nothing about working tree versus HEAD) |
| rubric-runtime-core-rv-6 | Done | 2026-12-08 | Reopened by the owner. RED `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_security.py -q -p no:cacheprovider` exit 1 (8 failed); GREEN same command exit 0 (24 passed); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated architecture/external-integrations.md, security/security.md; checked system-description.md (line 98 lists the scanners and what breaks without them; suppression handling does not change that), operations/configuration.md (its semgrep rows (57, 59] give the config keys and defaults; neither changed, suppression handling is in external-integrations.md and security.md), architecture/api-reference.md (grep for gitleaks, semgrep, osv, suppress and nosem finds no line), architecture/data-model.md (grep for gitleaks, semgrep, osv, suppress and nosem finds no line), domain/user-model.md (grep for gitleaks, semgrep, osv, suppress and nosem finds no line), operations/analytics-events.md (grep for gitleaks, semgrep, osv, suppress and nosem finds no line), security/authorization.md (grep for gitleaks, semgrep, osv, suppress and nosem finds no line); tests dry-run against the implementation before RED |
| rubric-runtime-core-rv-7 | Done | 2026-12-08 | RED `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_core.py -q -p no:cacheprovider` exit 1 (4 failed); GREEN same command exit 0 (20 passed); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated architecture/api-reference.md; checked architecture/data-model.md (grep for rubric check, --base and exit 2 finds no line on rubric check's arguments or exit codes; OP-035's rows are owned by api-reference.md (authorization rows come in rv-20]), domain/features.md (grep for rubric check, --base and exit 2 finds no line on rubric check's arguments or exit codes; OP-035's rows are owned by api-reference.md (authorization rows come in rv-20]), domain/user-model.md (grep for rubric check, --base and exit 2 finds no line on rubric check's arguments or exit codes; OP-035's rows are owned by api-reference.md (authorization rows come in rv-20]), flows/user-flow.md (grep for rubric check, --base and exit 2 finds no line on rubric check's arguments or exit codes; OP-035's rows are owned by api-reference.md (authorization rows come in rv-20]), security/authorization.md (grep for rubric check, --base and exit 2 finds no line on rubric check's arguments or exit codes; OP-035's rows are owned by api-reference.md (authorization rows come in rv-20]), security/security.md (grep for rubric check, --base and exit 2 finds no line on rubric check's arguments or exit codes; OP-035's rows are owned by api-reference.md (authorization rows come in rv-20]), system-description.md (grep for rubric check, --base and exit 2 finds no line on rubric check's arguments or exit codes; OP-035's rows are owned by api-reference.md (authorization rows come in rv-20]) |
| rubric-runtime-core-rv-8 | Done | 2026-12-08 | Reopened by the owner. RED `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_api.py -q -p no:cacheprovider` exit 1 (2 failed); GREEN same command exit 0 (27 passed); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated architecture/external-integrations.md; checked operations/configuration.md (its rubric.apiSchemas row names which files are compared, not how the base copy is made), system-description.md (line 98 lists oasdiff among rubric's tools and what breaks without it; unchanged), operations/analytics-events.md (grep for oasdiff and $ref finds no line), security/security.md (grep for oasdiff and $ref finds no line); oasdiff 1.42.0 captures from the first attempt |
| rubric-runtime-core-rv-9 | Done | 2026-12-08 | RED `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_api.py -q -p no:cacheprovider` exit 1 (3 failed); GREEN same command exit 0 (23 passed); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated architecture/api-reference.md; checked architecture/external-integrations.md (grep for allow finds no line; its rows say how each tool runs and is read, while allowed breaks are described in api-reference.md OP-035), architecture/data-model.md (grep for allow-break and allowed break finds no line; how allowed API breaks match is described only in api-reference.md OP-035), domain/features.md (grep for allow-break and allowed break finds no line; how allowed API breaks match is described only in api-reference.md OP-035), domain/user-model.md (grep for allow-break and allowed break finds no line; how allowed API breaks match is described only in api-reference.md OP-035), flows/user-flow.md (grep for allow-break and allowed break finds no line; how allowed API breaks match is described only in api-reference.md OP-035), security/authorization.md (grep for allow-break and allowed break finds no line; how allowed API breaks match is described only in api-reference.md OP-035), security/security.md (grep for allow-break and allowed break finds no line; how allowed API breaks match is described only in api-reference.md OP-035), system-description.md (grep for allow-break and allowed break finds no line; how allowed API breaks match is described only in api-reference.md OP-035); new oasdiff 1.42.0 capture (two breaks) |
| rubric-runtime-core-rv-10 | Done | 2026-12-08 | RED `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_api.py -q -p no:cacheprovider` exit 1 (2 failed); GREEN same command exit 0 (25 passed); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated architecture/api-reference.md; checked architecture/external-integrations.md (its schema-tool rows give each tool's argv and how its exit is read; still true, the record's command and compared list are described in api-reference.md OP-035), architecture/data-model.md (grep for api-breaks, api break and schema finds no line; the api-breaks record is described only in api-reference.md OP-035), domain/features.md (grep for api-breaks, api break and schema finds no line; the api-breaks record is described only in api-reference.md OP-035), domain/user-model.md (grep for api-breaks, api break and schema finds no line; the api-breaks record is described only in api-reference.md OP-035), flows/user-flow.md (grep for api-breaks, api break and schema finds no line; the api-breaks record is described only in api-reference.md OP-035), security/authorization.md (grep for api-breaks, api break and schema finds no line; the api-breaks record is described only in api-reference.md OP-035), security/security.md (grep for api-breaks, api break and schema finds no line; the api-breaks record is described only in api-reference.md OP-035), system-description.md (grep for api-breaks, api break and schema finds no line; the api-breaks record is described only in api-reference.md OP-035) |
| rubric-runtime-core-rv-11 | Done | 2026-12-08 | RED `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_red.py -q -p no:cacheprovider` exit 1 (1 failed); GREEN same command exit 0 (11 passed); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: none affected |
| rubric-runtime-core-rv-12 | Done | 2026-12-08 | RED `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_junit.py -q -p no:cacheprovider` exit 1 (1 failed); GREEN same command exit 0 (25 passed); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: 2 checked |
| rubric-runtime-core-rv-13 | Done | 2026-12-08 | RED `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_structure.py -q -p no:cacheprovider` exit 1 (2 failed); GREEN same command exit 0 (12 passed); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated architecture/external-integrations.md; checked operations/configuration.md (its rubric.ccn row (54] says what the limit is and its default; neither changed), operations/analytics-events.md (grep for lizard and complexity finds no claim on how complexity is compared), security/security.md (grep for lizard and complexity finds no claim on how complexity is compared), system-description.md (grep for lizard and complexity finds no claim on how complexity is compared); new lizard 1.26.1 captures |
| rubric-runtime-core-rv-14 | Done | 2026-12-08 | RED `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_lint.py -q -p no:cacheprovider` exit 1 (2 failed); GREEN same command exit 0 (13 passed); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated architecture/external-integrations.md, operations/configuration.md; checked architecture/file-tree.md (its lint lines are about the repo's own Makefile, ruff and pyright scope, not rubric's lint check), operations/analytics-events.md (its Setup section is about enabling events; nothing about rubric's lint or setup runs), security/security.md (line 53 says setup is checked as a list of strings then run in a shell; still true for the lint run (its citation alias is rv-20's fix]), system-description.md (its lint lines are about skill-linter and CI pre-commit for this repo, not rubric's lint check) |
| rubric-runtime-core-rv-15 | Done | 2026-12-08 | Reopened by the owner (open question 3: yes). RED `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_structure.py tests/test_rubric_api.py -q -p no:cacheprovider` exit 1 (9 failed); GREEN same command exit 0 (48 passed); clean re-run exit 0; RED replay exit 1; tamper scan: TS1 frozen-test-changed test_rubric_api.py:86, owner-approved; docs: updated security/security.md; checked architecture/external-integrations.md (its jscpd, oasdiff and gitleaks rows say reports and copies go to a temporary folder; still true, the deletion is recorded in security.md), architecture/api-reference.md (OP-035 already says tool reports go outside the repository; its temp-folder line (149] is about guard rerun worktrees), operations/configuration.md (cites duplication_check for rubric.minTokens; the key and its default did not change), architecture/data-model.md (line 9 says rubric check writes tool reports to temporary folders outside the repository and persists nothing there; deleting them keeps that true), security/authorization.md (OP-035's fields-written cell says tool reports go to temporary folders outside the repository; still true), domain/user-model.md (grep for temporary and scratch finds no line), system-description.md (grep for temporary and scratch finds no line) |
| rubric-runtime-core-rv-16 | Done | 2026-12-08 | RED `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_coverage.py -q -p no:cacheprovider` exit 1 (1 failed); GREEN same command exit 0 (14 passed); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated architecture/external-integrations.md, operations/configuration.md; checked architecture/file-tree.md (grep for coverage finds no line; how often the coverage command runs is described in configuration.md), operations/analytics-events.md (grep for coverage finds no line; how often the coverage command runs is described in configuration.md), security/security.md (grep for coverage finds no line; how often the coverage command runs is described in configuration.md), system-description.md (grep for coverage finds no line; how often the coverage command runs is described in configuration.md) |
| rubric-runtime-core-rv-17 | Done | 2026-12-08 | RED `cd scripts && uv run --no-project --with pytest python -m pytest tests/test_build_rubric.py tests/test_build_guard.py -q -p no:cacheprovider` exit 1 (1 failed); GREEN same command exit 0 (7 passed); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated domain/features.md; checked architecture/api-reference.md (line 23 says which entry module goes into which archive; unchanged, only the default package list changed), architecture/file-tree.md (line 46 says the script builds and checks both archives; still true), domain/glossary.md (line 23 defines guard.pyz as the packed guard; still true), system-description.md (line 44 says the build packs the guard and rubric and checks both archives; still true), architecture/data-model.md (grep for build-guard, --package and make guard finds no line), domain/user-model.md (grep for build-guard, --package and make guard finds no line), flows/user-flow.md (grep for build-guard, --package and make guard finds no line), security/authorization.md (grep for build-guard, --package and make guard finds no line) |
| rubric-runtime-core-rv-18 | Done | 2026-12-08 | RED `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_lint.py -q -p no:cacheprovider` exit 1 (2 failed); GREEN same command exit 0 (15 passed); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated operations/configuration.md; checked architecture/api-reference.md (OP-035 covers what rubric check runs and records; a malformed setting is a not-measured record like any other, described in configuration.md), architecture/external-integrations.md (its rows give each tool's argv and exit handling; a wrong-typed setting runs no tool, described in configuration.md), domain/glossary.md (cites settings.py::spec_dir for specsRoot; spec_dir is unchanged), intake-findings.md (cites settings.py::spec_dir; spec_dir is unchanged), security/security.md (cites settings.py::get for rubric keys read at HEAD; get is unchanged), architecture/file-tree.md (grep for rubric.lint and apiSchemas finds no line; setting types are described in configuration.md), system-description.md (grep for rubric.lint and apiSchemas finds no line; setting types are described in configuration.md) |
| rubric-runtime-core-rv-19 | Done | 2026-12-08 | RED `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_core.py -q -p no:cacheprovider` exit 1 (2 failed); GREEN same command exit 0 (23 passed); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: none affected; fix is an autouse fixture added to conftest.py, the six tests untouched |
| rubric-runtime-core-rv-20 | Done | 2026-12-08 | RED stand-in `! grep -q 'rubric/result.py::CHECKS' docs/architecture/file-tree.md && ! grep -q '34 operations' docs/security/authorization.md && grep -q -- '--allow-break' docs/architecture/api-reference.md && grep -q -- '--allow NAME' docs/architecture/api-reference.md` exit 1; GREEN same check exit 0; rubric.pyz docs-check exit 0; clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: 7 updated, 7 related checked |
| rubric-runtime-core-rv-21 | Done | 2026-12-08 | RED `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_api.py -q -p no:cacheprovider` exit 1 (2 failed); GREEN same command exit 0 (29 passed); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated architecture/external-integrations.md, operations/configuration.md; checked architecture/api-reference.md (OP-035 describes the check's flags, record and exits; schema grouping is described in configuration.md), security/security.md (cites api.py::check for scratch-folder deletion; still true, grouping does not change it), system-description.md (line 98 lists graphql-inspector among rubric's tools; how schemas are grouped is in configuration.md), architecture/file-tree.md (grep for graphql and apiSchemas finds no line), operations/analytics-events.md (grep for graphql and apiSchemas finds no line) |
| rubric-runtime-core-rv-22 | Done | 2026-12-09 | RED `! grep -qE 'STUB = \|def tools\(\|def no_real_tools' runtime/tests/conftest.py && ! grep -rq 'stub-bin' runtime/tests && grep -q 'osv-scanner' .github/workflows/validate.yml` exit 1; GREEN `! grep -qE 'STUB = \|def tools\(\|def no_real_tools' runtime/tests/conftest.py && ! grep -rq 'stub-bin' runtime/tests && grep -q 'osv-scanner' .github/workflows/validate.yml` exit 0; tests sha256 e3b0c44298fc (0 files); clean re-run exit 0; RED replay exit 1; tamper scan: TS1 to TS73 (frozen-test-changed in conftest.py and 8 rubric test files, 14 in the two kept fixture READMEs; deleted-test for 50 stub-only fixture files), each the owner-approved rewrite of 2026-12-09; docs: updated README.md, architecture/external-integrations.md, architecture/file-tree.md, operations/configuration.md, system-description.md; checked architecture/api-reference.md (its lines on tools (99, 214] cover guard metrics and how rubric check finds a tool at run time; nothing says how rubric's tests install or run the tools), architecture/data-model.md (no line on CI, make test, installs or test stubs; it describes stored files, which this ticket does not change), domain/features.md (its Repository test suites section (106] says make test runs the shell suites after both pytest suites, locally and in CI; still true, the tool install runs before make test), domain/glossary.md (its only CI lines are the Handbook and gate rows (61, 69]; it defines no term for rubric's tool install or the test stubs), domain/user-model.md (its only CI line is the 2026-11-28 note on tokens the handbook workflow mints (82]; nothing on rubric's tests or tool installs), flows/user-flow.md (no line on CI, make test, installs or test stubs; its flows are workflow-command steps, unchanged), operations/analytics-events.md (grep for rubric, tool, test and install finds no line; it describes site analytics events, untouched by how rubric's tests install tools), security/authorization.md (no line on CI, make test, installs or test stubs; no operation or permission changed), security/security.md (grep for network, rubric, osv and semgrep: its rubric lines (72-73, 98] cover runtime report folders, suppressions and HEAD settings, none about how the tests get or run the tools; no claim that the test suite stays offline), workflow/spec-complete.md (cites Makefile::dev only as an example row (line 61]; the dev target is unchanged, the ticket adds rubric-tools and changes guard-test); real-tool rewrite of every stubbed test; F8 case dropped for rv-27 (F67 and F71 had no test); the no-real-tool test removed; gitleaks and jscpd error cases replace the unexpected-exit stubs |
| rubric-runtime-core-rv-23 | Done | 2026-12-09 | RED `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_coverage.py -q -p no:cacheprovider` exit 1; failed tests: not checked; GREEN `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_coverage.py -q -p no:cacheprovider` exit 0; tests amended after RED with approval: runtime/tests/test_rubric_coverage.py; tests sha256 0498fa2cb547 (1 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated architecture/external-integrations.md, operations/configuration.md; checked architecture/file-tree.md (lines 38-51, 103 and 125 name rubric's files and build; rv-23 adds no file and changes only coverage.py inside runtime/rubric/, which line 125's rebuild rule already covers), operations/analytics-events.md (covers the docs site's gtag only; rv-23 changes how rubric's diff-cover reads a coverage report, which sends no telemetry), security/security.md (lines 52-54, 72-73 and 78 cover rubric arguments, temporary reports, suppressions and block; rv-23 rewrites source paths inside the coverage report copy diff-cover already wrote to its worktree and adds a not-measured case, changing none of those claims), system-description.md (line 98 lists diff-cover among rubric's tools with not-measured on a missing tool; rv-23 changes neither the tool list, the pin nor the missing-tool behaviour); rerun attended (open question 5): the ruff-format reflow of _cov_src approved as an amendment |
| rubric-runtime-core-rv-24 | Done | 2026-12-09 | RED `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_api.py -q -p no:cacheprovider` exit 1; failed tests: not checked; GREEN `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_api.py -q -p no:cacheprovider` exit 0; tests sha256 f673128c32f3 (1 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated operations/configuration.md; checked architecture/api-reference.md (its OP-035 text (214] covers allowed breaks, the api-breaks command and the compared list; how a listed glob is expanded is described in configuration.md, and both still hold), architecture/external-integrations.md (its graphql-inspector row (130] says one listed entry is one schema sent as a brace glob; still true, the base copy now takes the base's members, described in configuration.md), architecture/file-tree.md (grep for apiSchemas and graphql finds no line; how listed globs expand is in configuration.md), security/security.md (cites api.py::check (72] for deleting the merge-base copies' temp folder; the base copies of deleted members go to the same folder, deleted the same way), system-description.md (its only graphql line (98] lists graphql-inspector among rubric's tools and what breaks without it; unchanged) |
| rubric-runtime-core-rv-25 | Done | 2026-12-09 | RED `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_core.py -q -p no:cacheprovider` exit 1; failed tests: not checked; GREEN `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_core.py -q -p no:cacheprovider` exit 0; tests sha256 ecada974529a (1 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated operations/configuration.md, security/security.md; checked architecture/api-reference.md (no line names setup; where rubric reads setup from is in configuration.md and security.md), architecture/data-model.md (its setup line (118] is about the guard's run logs of setup commands; the guard still reads setup from the working tree, unchanged), architecture/external-integrations.md (its setup lines are credentials headings and the pre-commit row's 'after the setup commands', still true; which copy of setup is read is in configuration.md), architecture/file-tree.md (no line names setup or settings reads), domain/user-model.md (no line names setup or settings reads), security/authorization.md (no line names setup; no operation or permission changed), system-description.md (no line names setup; its settings lines say the guard is configured through workflow-config.json, still true) |
| rubric-runtime-core-rv-26 | Done | 2026-12-09 | RED `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_security.py -q -p no:cacheprovider` exit 1; failed tests: not checked; GREEN `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_security.py -q -p no:cacheprovider` exit 0; tests sha256 3949744b668c (1 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated architecture/external-integrations.md, security/security.md; checked architecture/api-reference.md (grep for osv, gitignore and lockfile finds no line; how the dependency scan treats .gitignore is in external-integrations.md and security.md), architecture/data-model.md (grep for osv, gitignore and lockfile finds no line; how the dependency scan treats .gitignore is in external-integrations.md and security.md), domain/user-model.md (grep for osv, gitignore and lockfile finds no line; how the dependency scan treats .gitignore is in external-integrations.md and security.md), operations/analytics-events.md (grep for osv, gitignore and lockfile finds no line; how the dependency scan treats .gitignore is in external-integrations.md and security.md), operations/configuration.md (grep for osv, gitignore and lockfile finds no line; how the dependency scan treats .gitignore is in external-integrations.md and security.md), security/authorization.md (grep for osv, gitignore and lockfile finds no line; how the dependency scan treats .gitignore is in external-integrations.md and security.md), system-description.md (its only osv line (98] lists osv-scanner and what breaks without it, and that it queries the online database; unchanged); .gitignore files are removed in the scan worktrees instead of passing --no-ignore, which would change the osv argv rv-22 froze; adds back the F71 case |
| rubric-runtime-core-rv-27 | Done | 2026-12-09 | RED `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_security.py -q -p no:cacheprovider` exit 1; failed tests: not checked; GREEN `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_security.py -q -p no:cacheprovider` exit 0; tests sha256 afebe678928c (1 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated architecture/external-integrations.md, security/security.md; checked architecture/api-reference.md (grep for gitleaks finds no line; which .gitleaksignore gitleaks reads is in external-integrations.md and security.md), architecture/data-model.md (grep for gitleaks finds no line; which .gitleaksignore gitleaks reads is in external-integrations.md and security.md), domain/user-model.md (grep for gitleaks finds no line; which .gitleaksignore gitleaks reads is in external-integrations.md and security.md), operations/analytics-events.md (grep for gitleaks finds no line; which .gitleaksignore gitleaks reads is in external-integrations.md and security.md), operations/configuration.md (grep for gitleaks finds no line; which .gitleaksignore gitleaks reads is in external-integrations.md and security.md), security/authorization.md (grep for gitleaks finds no line; which .gitleaksignore gitleaks reads is in external-integrations.md and security.md), system-description.md (its only gitleaks line (98] lists the tool and what breaks without it; unchanged); adds back the F8 case rv-22 dropped |
| rubric-runtime-core-rv-28 | Done | 2026-12-09 | RED `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_api.py -q -p no:cacheprovider` exit 1; failed tests: not checked; GREEN `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_api.py -q -p no:cacheprovider` exit 0; tests sha256 a377b1bfe193 (1 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated architecture/api-reference.md; checked architecture/data-model.md (grep for api-breaks, exit code and buf finds no line; the api-breaks record is described only in api-reference.md OP-035), domain/features.md (grep for api-breaks, exit code and buf finds no line; the api-breaks record is described only in api-reference.md OP-035), domain/user-model.md (grep for api-breaks, exit code and buf finds no line; the api-breaks record is described only in api-reference.md OP-035), flows/user-flow.md (grep for api-breaks, exit code and buf finds no line; the api-breaks record is described only in api-reference.md OP-035), security/authorization.md (grep for api-breaks, exit code and buf finds no line; the api-breaks record is described only in api-reference.md OP-035), security/security.md (grep for api-breaks, exit code and buf finds no line; the api-breaks record is described only in api-reference.md OP-035), system-description.md (its only buf line (98] lists the tool and what breaks without it; the record's exit code is described in api-reference.md OP-035) |
| rubric-runtime-core-rv-29 | Done | 2026-12-09 | RED `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_api.py -q -p no:cacheprovider` exit 1; failed tests: not checked; GREEN `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_api.py -q -p no:cacheprovider` exit 0; tests sha256 c4e25cf6fdd6 (1 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated operations/configuration.md; checked architecture/external-integrations.md (its graphql-inspector row (130] says operation and fragment documents are skipped; still true, and the exact rule for a client document is in configuration.md), architecture/file-tree.md (grep for graphql and client document finds no line), security/security.md (grep for graphql and client document finds no line; schema discovery carries no security claim), system-description.md (its only graphql line (98] lists graphql-inspector and what breaks without it; unchanged) |
| rubric-runtime-core-rv-30 | Done | 2026-12-09 | RED `grep -q 'OP-041' docs/README.md && grep -q 'rubric/blocked' docs/README.md` exit 1; GREEN `grep -q 'OP-041' docs/README.md && grep -q 'rubric/blocked' docs/README.md` exit 0; tests sha256 e3b0c44298fc (0 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated README.md |
| rubric-runtime-core-rv-31 | Done | 2026-12-09 | RED `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_api.py -q -p no:cacheprovider -k 'refused or plain_openapi'` exit 1; failed tests: not checked; GREEN `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_api.py -q -p no:cacheprovider` exit 0; tests sha256 e50752ac1727 (1 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated operations/configuration.md; checked architecture/api-reference.md (line 214 describes rubric check's base, errors and exit codes; nothing on rubric.apiSchemas entries or globs, and a refused glob is an ordinary not measured record), architecture/external-integrations.md (the oasdiff, buf and graphql-inspector rows (128-130] describe each tool's argv and exit codes, which are unchanged; a refused glob runs no tool, and the key's rules live in operations/configuration.md, updated), architecture/file-tree.md (names folders and build outputs only (lines 38-51, 103, 125-128]; no line describes rubric.apiSchemas or how a glob entry is read), security/security.md (line 72 covers temporary folders and redaction; the refusal returns before any folder is made and changes neither), system-description.md (line 43 summarizes rubric's check statuses at component level; not measured for a refused glob is one of those statuses, and per-key rules live in operations/configuration.md); deviation: the glob is refused (not measured), as the decision allows, so the ticket's 'must fail' for a removed path reads not measured |
| rubric-runtime-core-rv-32 | Done | 2026-12-09 | RED `cd runtime && uv run --no-project --with pytest python -m pytest tests/test_rubric_branch_files.py -q -p no:cacheprovider` exit 1; failed tests: not checked; GREEN `cd runtime && uv run --no-project --with pytest python -m pytest tests/test_rubric_branch_files.py tests/test_rubric_security.py tests/test_rubric_lint.py tests/test_rubric_structure.py -q -p no:cacheprovider` exit 0; tests sha256 ac144b1280ea (1 files); clean re-run exit 0; RED replay exit 1; tamper scan: TS1 frozen-test-changed runtime/tests/test_rubric_lint.py (owner approved the rewrite at 2026-12-10T04:05:30+00:00: owner answer (a), 2026-12-09: layer rules run with --baseline-commit and --disable-nosem; the frozen semgrep argv assertions change to match); TS2 frozen-test-changed runtime/tests/test_rubric_security.py (owner approved the rewrite at 2026-12-10T04:05:30+00:00: owner answer (a), 2026-12-09: layer rules run with --baseline-commit and --disable-nosem; the frozen semgrep argv assertions change to match); docs: updated architecture/external-integrations.md, operations/configuration.md, security/security.md; checked architecture/api-reference.md (its only worktree lines (140-199] describe the guard's boundary rerun and edit hooks in runtime/ticket_guard, not rubric's gating tool worktrees), architecture/data-model.md (cites gitutil's require_path_segment, write_json and read_jsonl only; the preparation step writes into a throwaway worktree, which persists nothing, so line 9's list of what rubric keeps still holds), architecture/file-tree.md (names the runtime/rubric/ folder and the rubric.pyz build; no file was added or moved, and the new step lives in the existing gitutil.py), domain/user-model.md (mentions no rubric check, tool, worktree or suppression; nothing it says depends on which ignore files a gating tool reads), operations/analytics-events.md (mentions no rubric tool, worktree or suppression; the change emits no new record or event), security/authorization.md (row OP-035 says rubric reads HEAD and --base through throwaway worktrees and writes reports outside the repository, which still holds: the preparation edits only the throwaway worktree), system-description.md (line 98 lists the tools rubric check runs and what happens when one is missing; the tool set and that behaviour are unchanged); deviations (owner-approved at the checkpoint): the frozen layer tests in test_rubric_lint.py gained a base commit and pass it to layers_check, and the shared step also covers .ignore, whitelizard.txt and jscpd's other config files |
| rubric-runtime-core-rv-33 | Done | 2026-12-09 | RED `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_coverage.py -q -p no:cacheprovider -k 'cannot_match or does_not_hide'` exit 1; failed tests: not checked; GREEN `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_coverage.py -q -p no:cacheprovider` exit 0; tests sha256 b3c1888d3ad2 (1 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated architecture/external-integrations.md, operations/configuration.md; checked architecture/file-tree.md (grep for coverage and diff-cover finds no line; it names folders and build outputs only), operations/analytics-events.md (grep for coverage and diff-cover finds no line; it covers analytics events, not rubric checks), security/security.md (grep for coverage and diff-cover finds no line; the unmatched-file rule is not a suppression or a trust boundary it describes), system-description.md (line 98 says a missing tool leaves its check not measured, still true; per-check rules live in external-integrations.md, updated); tests added after RED: none; the second RED test (an unmatched file beside an uncovered line still fails) passed at RED as a guard that failure outranks not measured |
| rubric-runtime-core-rv-34 | Done | 2026-12-09 | RED `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_red.py tests/test_rubric_docs_check.py -q -p no:cacheprovider -k 'uncommitted'` exit 1; failed tests: not checked; GREEN `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_red.py tests/test_rubric_docs_check.py -q -p no:cacheprovider` exit 0; tests sha256 33373f688986 (2 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated operations/configuration.md, security/security.md; checked architecture/api-reference.md (line 217: rubric docs-check still matches OP-021 on the working tree, unchanged; where the gate reads its roots is one fact kept in operations/configuration.md, updated), architecture/data-model.md (lines 13 and 65 cover the guard writing guard.testPatterns and the marker's copy from the working tree, both unchanged; rubric's HEAD read is a read path, documented in configuration.md), architecture/external-integrations.md (grep for testPatterns, docsRoot, specsRoot and committed at HEAD finds no line; it lists external tools, none of which this change touches), architecture/file-tree.md (line 128 names the default specsRoot from DEFAULTS, still docs/specs; which config rubric's gate reads is not a file-tree fact), domain/features.md (line 73 describes what docs-check reports, unchanged; which config the gate reads lives in operations/configuration.md), domain/glossary.md (line 50 defines the docs root as a term; the docs commands still read it from the working tree, only rubric's gate reads it at HEAD, as configuration.md says), domain/user-model.md (grep for the three keys and committed at HEAD finds no line; it describes users and roles), security/authorization.md (OP-034 (line 113] is guard test-files writing guard.testPatterns, OP-040 (line 119] spec-index writing INDEX.md under specsRoot; neither command's mode rules or reads change), system-description.md (line 72 covers where guard data lives and line 130 is a history entry; no line says which config rubric's gates read); rubric docs-check (the standalone command) keeps the working tree, to match guard docs-check (rrc-2); only the gate in rubric check reads the roots at HEAD |
| rubric-runtime-core-rv-35 | Done | 2026-12-10 | RED `cd runtime && uv run --no-project --with pytest python -m pytest tests/test_rubric_branch_files.py -q -p no:cacheprovider -k branch_path_in_the_way` exit 1; failed tests: not checked; GREEN `cd runtime && uv run --no-project --with pytest python -m pytest tests/test_rubric_branch_files.py -q -p no:cacheprovider` exit 0; tests amended after RED with approval: runtime/tests/test_rubric_branch_files.py; tests sha256 0a8453bb30f6 (1 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated architecture/external-integrations.md, security/security.md; checked architecture/api-reference.md (its worktree lines (140-199] cover the guard's boundary rerun and edit hooks; rubric check's contract at line 214 (statuses, exit codes] is unchanged), architecture/data-model.md (lines 9, 46, 98, 122 cover guard files and rubric block's saves; the step's skips and checks persist nothing), domain/user-model.md (no line mentions rubric's tools, worktrees, symlinks or ignore files), operations/analytics-events.md (no line mentions rubric's tools, worktrees or ignore files; no record or event changes), operations/configuration.md (lines 47-50 describe setup and suite runs in throwaway worktrees, unchanged; no key changes, and the step's path rules live in external-integrations.md), security/authorization.md (OP-035 (line 114] says rubric reads HEAD and --base through throwaway worktrees and writes reports outside the repository, which now holds more strictly), system-description.md (line 43 lists the check statuses and line 98 the tools rubric check runs; both unchanged); deviations (owner-approved): a folder or symlink at .jscpd.json fails duplication and one named osv-scanner.toml fails dependencies (first set to not measured, changed to failed on the F90 standard; the two RED rows amended) |
| rubric-runtime-core-rv-36 | Done | 2026-12-10 | RED `cd runtime && uv run --no-project --with pytest python -m pytest tests/test_rubric_api.py -q -p no:cacheprovider -k 'buf_ignore or oasdiff_config or uncommitted_revert'` exit 1; failed tests: not checked; GREEN `cd runtime && uv run --no-project --with pytest python -m pytest tests/test_rubric_api.py tests/test_rubric_branch_files.py -q -p no:cacheprovider` exit 0; tests sha256 ae05d2f0ccc7 (1 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated architecture/external-integrations.md, operations/configuration.md, security/security.md; checked architecture/api-reference.md (line 214 covers api.py::check's allow-break matching, the record's command (each tool argv] and exit code; the argv and codes are unchanged, only where the files are read moved to HEAD), architecture/data-model.md (its working-tree lines (65, 146, 156] are about the guard's marker and decision store; rubric's API check persists nothing), architecture/file-tree.md (line 129 is about the installed plugin copy; no file was added or moved), domain/user-model.md (no line mentions the API check, its tools or the working tree), operations/analytics-events.md (no line mentions the API check or its tools; no record or event changes), security/authorization.md (lines 126 and 190 cover the guard's mode rules and a history entry; OP-035 already says rubric reads HEAD and --base through throwaway worktrees, now true of the API check too), system-description.md (line 98 lists the tools rubric check runs and the missing-tool behaviour; both unchanged); deviation (owner-approved): oasdiff runs with an empty OASDIFF_CONFIG, so no repository .oasdiff.* applies, the base's included |
| rubric-runtime-core-rv-37 | Done | 2026-12-10 | RED `cd runtime && uv run --no-project --with pytest python -m pytest tests/test_rubric_coverage.py -q -p no:cacheprovider -k 'moved_file or non_ascii'` exit 1; failed tests: not checked; GREEN `cd runtime && uv run --no-project --with pytest python -m pytest tests/test_rubric_coverage.py -q -p no:cacheprovider` exit 0; tests sha256 a36d895606ac (1 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated architecture/external-integrations.md; checked operations/analytics-events.md (no line mentions coverage, diff-cover or renames), operations/configuration.md (the rubric.coverageReport row says a changed code file with added lines the report does not match is named as not measured, still true; how added lines are counted lives in the diff-cover row of external-integrations.md, updated), security/security.md (line 105 is about git history the guard trusts (renamed and rewritten files in one commit], not changed-line coverage; no coverage rule is stated there), system-description.md (line 98 lists diff-cover among the tools rubric check runs and the missing-tool behaviour, unchanged) |
| rubric-runtime-core-rv-38 | Done | 2026-12-10 | RED `cd runtime && uv run --no-project --with pytest python -m pytest tests/test_rubric_coverage.py -q -p no:cacheprovider -k 'omit'` exit 1; failed tests: not checked; GREEN `cd runtime && uv run --no-project --with pytest python -m pytest tests/test_rubric_coverage.py -q -p no:cacheprovider` exit 0; tests sha256 fdcd0735321f (1 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated operations/configuration.md, security/security.md; checked architecture/api-reference.md (no line mentions coverage or its config), architecture/data-model.md (no line mentions coverage; the scratch config is a temporary file outside the repository and persists nothing), architecture/external-integrations.md (the diff-cover row (127] describes diff-cover's argv, worktree and report reading, all unchanged; the coverage command is the project's own, so which coverage.py settings it runs under is stated once, in configuration.md's rubric.coverageCommand row), architecture/file-tree.md (no line mentions coverage; no file was added or moved), domain/user-model.md (no line mentions coverage or its config), security/authorization.md (no line mentions coverage; OP-035's read and write columns still hold), system-description.md (no line mentions coverage settings; the tool list at line 98 is unchanged); RED first recorded with a broken import in the sample project's test (the coverage command itself failed), fixed and RED recorded again before any implementation edit |
| rubric-runtime-core-rv-39 | Done | 2026-12-10 | RED `cd runtime && uv run --no-project --with pytest python -m pytest tests/test_rubric_coverage.py -q -p no:cacheprovider -k under_tox` exit 1; failed tests: not checked; GREEN `cd runtime && uv run --no-project --with pytest python -m pytest tests/test_rubric_coverage.py tests/test_rubric_coverage_rc.py -q -p no:cacheprovider` exit 0; tests sha256 7a72ead03aab (1 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated operations/configuration.md, security/security.md; checked architecture/api-reference.md (no line mentions coverage or osv-scanner config; rubric check's statuses and exit codes are unchanged), architecture/data-model.md (no line mentions coverage; the .coveragerc lives in a throwaway worktree and the copy in a temporary folder, so nothing persists), architecture/external-integrations.md (the diff-cover row (127] covers diff-cover's argv, worktree and output reading, all unchanged; the .coveragerc written before the coverage command and the failure for a folder there are stated once, in configuration.md's rubric.coverageCommand row), architecture/file-tree.md (no line mentions coverage; no file was added or moved), domain/user-model.md (no line mentions coverage or osv-scanner), security/authorization.md (OP-035's read and write columns still hold: the .coveragerc is written only inside rubric's throwaway worktree), system-description.md (line 98 lists the tools rubric check runs and the missing-tool behaviour, unchanged; no coverage settings are stated there); tests added after RED: runtime/tests/test_rubric_coverage_rc.py (a folder at .coveragerc fails both coverage checks, the owner-approved rule), failing at the start SHA e275021 with exit 1 (overall-coverage passed 50.0% / 50.0%) |

---

## Execution Order

| # | Ticket | Summary | Risk | Dependencies |
|---|--------|---------|------|--------------|
| 1 | rrc-1 | Skeleton, result record, tool lookup, "not measured", `rubric check`, two-archive build | High | None |
| 2 | rrc-14 | Move the shared core into `runtime/rubric/`, cut from marker, evidence and batches; `ticket_guard` imports it; doc citations follow | High | rrc-1 |
| 3 | rrc-2 | `rubric docs-check` | Medium | rrc-14 |
| 4 | rrc-13 | `spec-index`, `current-state`, `spec-status`, `docs-drift` in rubric; either-wording `--check` | Medium | rrc-14 |
| 5 | rrc-11 | Ticket status and files-outside-the-plan checks | Low | rrc-14 |
| 6 | rrc-12 | `rubric block` (save, check, reset, commit) | High | rrc-11 |
| 7 | rrc-3 | JUnit reader, suite at head, removed or skipped tests | High | rrc-1 |
| 8 | rrc-4 | RED rebuilt from git | High | rrc-3, rrc-11 |
| 9 | rrc-9 | Random-order run, shown only | Low | rrc-3 |
| 10 | rrc-5 | Changed-line and overall coverage | Medium | rrc-3 |
| 11 | rrc-6 | Complexity and new duplication | Medium | rrc-1 |
| 12 | rrc-7 | gitleaks, semgrep, osv-scanner deltas | High | rrc-1 |
| 13 | rrc-8 | API breaking changes | Medium | rrc-1 |
| 14 | rrc-10 | Lint, format, types, layer rules | Low | rrc-7 |
| 15 | rubric-runtime-core-rv-1 | Dependency check compares by package and vulnerability id (F1) | High | None |
| 16 | rubric-runtime-core-rv-2 | `rubric block` is safe to retry and says what it did (F2, F4) | High | None |
| 17 | rubric-runtime-core-rv-3 | GraphQL load errors are not breaks (F3) | High | None |
| 18 | rubric-runtime-core-rv-4 | A schema deleted or renamed on the branch is compared (F11) | High | None |
| 19 | rubric-runtime-core-rv-5 | Gating settings come from the commit, not the working tree (F7) | High | None |
| 20 | rubric-runtime-core-rv-6 | Suppressions added on the branch cannot hide security findings (F8, F9, F10) | High | None |
| 21 | rubric-runtime-core-rv-7 | `--base` names one commit; invocation errors exit 2 (F5, F6) | Medium | None |
| 22 | rubric-runtime-core-rv-8 | OpenAPI specs with external `$ref` load at the base (F12) | Medium | None |
| 23 | rubric-runtime-core-rv-9 | Allowed API breaks match exactly (F13) | Medium | None |
| 24 | rubric-runtime-core-rv-10 | The API record names the commands run and only compared schemas (F14, F15) | Low | None |
| 25 | rubric-runtime-core-rv-11 | A RED failure outranks another ticket's not measured (F25) | Medium | None |
| 26 | rubric-runtime-core-rv-12 | Command output that is not UTF-8 does not unmeasure a check (F26) | Medium | None |
| 27 | rubric-runtime-core-rv-13 | Complexity compares renamed files and methods with the same name correctly (F31, F32) | Medium | None |
| 28 | rubric-runtime-core-rv-14 | Lint runs the setup commands first (F35) | Medium | None |
| 29 | rubric-runtime-core-rv-15 | Scratch folders are removed after each check (F27) | Medium | None |
| 30 | rubric-runtime-core-rv-16 | Coverage runs once at HEAD (F28) | Low | None |
| 31 | rubric-runtime-core-rv-17 | The build script's defaults build a guard that starts (F30) | Low | None |
| 32 | rubric-runtime-core-rv-18 | List settings reject a string (F34) | Low | None |
| 33 | rubric-runtime-core-rv-19 | The unit suite never finds a real tool (F23, F24) | Medium | None |
| 34 | rubric-runtime-core-rv-20 | Docs match the rubric code (F16, F17, F18, F19, F20, F21, F22) | Low | None |
| 35 | rubric-runtime-core-rv-21 | A listed `rubric.apiSchemas` entry names one GraphQL schema (open question 2, option a) | Low | rubric-runtime-core-rv-3 |
| 36 | rubric-runtime-core-rv-22 | Every rubric test runs the pinned real tool; the stubs go; CI installs the tools (owner decision 2026-12-09) | High | None |
| 37 | rubric-runtime-core-rv-23 | Changed-line coverage compares the report in the tree that wrote it (F67) | High | rubric-runtime-core-rv-22 |
| 38 | rubric-runtime-core-rv-24 | A member file of a listed GraphQL glob deleted on the branch is compared (F68) | High | rubric-runtime-core-rv-22 |
| 39 | rubric-runtime-core-rv-25 | `setup` is read as committed at HEAD (F69) | High | rubric-runtime-core-rv-22 |
| 40 | rubric-runtime-core-rv-26 | A branch `.gitignore` cannot hide a lockfile from osv-scanner (F71) | High | rubric-runtime-core-rv-22 |
| 41 | rubric-runtime-core-rv-27 | A `.gitleaksignore` added on the branch cannot hide a secret (F8) | High | rubric-runtime-core-rv-22 |
| 42 | rubric-runtime-core-rv-28 | The api-breaks record keeps each tool's real exit code (F14) | Low | rubric-runtime-core-rv-22 |
| 43 | rubric-runtime-core-rv-29 | A valid SDL schema is never classed as a client document (F70) | Medium | rubric-runtime-core-rv-22 |
| 44 | rubric-runtime-core-rv-30 | The docs index names rubric's operations and folder (F72) | Low | None |
| 45 | rubric-runtime-core-rv-31 | Every listed `rubric.apiSchemas` glob is compared, or refused (F84) | High | None |
| 46 | rubric-runtime-core-rv-32 | No gating tool reads an ignore or config file the branch controls (F85, F86, F87, F90) | High | None |
| 47 | rubric-runtime-core-rv-33 | A changed code file the coverage report cannot match is never passed (F88) | Medium | None |
| 48 | rubric-runtime-core-rv-34 | Gating checks read guard.testPatterns, docsRoot and specsRoot at HEAD (F89) | Medium | None |
| 49 | rubric-runtime-core-rv-35 | The shared preparation step never writes through a symlink or crashes on a type clash (F96, F97) | High | None |
| 50 | rubric-runtime-core-rv-36 | The API gate compares HEAD under the base's tool config (F100, F101) | High | None |
| 51 | rubric-runtime-core-rv-37 | The unmatched-file guard reads renames and non-ASCII names correctly (F98) | Medium | None |
| 52 | rubric-runtime-core-rv-38 | Coverage runs use the base's coverage config (F102) | Medium | rubric-runtime-core-rv-37 |
| 53 | rubric-runtime-core-rv-39 | The base's coverage.py settings reach coverage.py whatever runner wraps it (F106) | High | None |

---

## Shared decisions for every ticket

These come from the planners' reads and the owner's rows; each ticket follows them.

| Area | Decision |
|------|----------|
| Layout (row 30) | Source in `runtime/rubric/`, tests in `runtime/tests/test_rubric_*.py`, sharing `conftest.py::git_repo`. `plugin/runtime/rubric.pyz` bundles `rubric`; `guard.pyz` bundles `ticket_guard` and `rubric`, because `ticket_guard` imports the moved core from it. |
| Result record | `rubric/result.py::Result(check, command, exit_code, status, reason, gating, items)`; `status` is `passed`, `failed`, `not measured` or `not applicable`; `items` names what failed. `overall(results)`: any gating `failed` gives `failed`; else any gating `not measured` gives `flagged`; else `passed`. Shown checks and `not applicable` never change it. |
| Every check runs (row 25) | `run_all(ctx, checks)` runs each check in the `CHECKS` order (cheap first); an exception in one check becomes `not measured` for it and the rest still run. |
| Tool lookup (row 33) | Binary on PATH (`shutil.which`); else `uvx --offline <pkg>@<pin>` for Python tools or npx with its no-download flag for Node tools; else `not measured` with the install hint. Pins are fixed in each ticket from the tool's release page. |
| `rubric check` | `rubric check [--base REF] [--json]`; exit 0 passed, 1 failed, 3 flagged. `--base` defaults to the merge base (the moved `default_base`). |
| Config keys | Read through the moved settings reader from `.claude/workflow-config.json`: `rubric.test` (shell string), `rubric.junit` (report path or glob), `rubric.testShuffled` (with `{seed}`), `rubric.coverageCommand`, `rubric.coverageReport` (default `coverage.xml`), `rubric.changedLineCoverage` (80), `rubric.ccn` (15), `rubric.minTokens` (50), `rubric.semgrepConfig` (default `p/default`, row 32), `rubric.apiSchemas`, `rubric.lint`, `rubric.layerRules`. Each is added to `docs/operations/configuration.md`. |
| Missing setup | No `rubric.test`: suite, RED and removed-test checks are `not measured` with the per-runner JUnit hint. No coverage command: `not measured`. No lint config or layer rules: `not applicable`. No schema file: `not applicable`. No lockfile for osv-scanner: `not applicable`. No changed code file for lizard: `passed`, reason "no changed code files". |
| Caller-supplied names | The tool never parses the plan's prose. RED gets `--test NAME` per ticket, the removed-test check gets `--allow NAME`, the API check gets `--allow-break TEXT`. `rubric-review-flow` supplies them from the plan. |
| Raw output | Scanner output goes to a `tempfile.mkdtemp()` folder outside the repo; the record keeps counts, rule IDs, files and lines, never a secret or a match. |
| Test stubs | `conftest.py` gains a `tools` fixture (the existing `test_guard_review.py::fake_tool` moved and extended): stubs on a PATH that holds only the stub folder and git, each logging its argv and answering per case. Real tools, `uvx` and `npx` can never be found in the unit suite. |
| Recorded outputs | Every stub answer is captured once from the pinned real tool on the seeded fixture and stored in `runtime/tests/fixtures/rubric/<tool>-<version>/`. A flag the capture shows does not exist (candidates: diff-cover `--json-report` and lcov input, jscpd `--baseline-from-ref` and `--fail-on-new-clones`, buf's exit code, osv-scanner's no-packages code, `buf --error-format json`) blocks that ticket with a question instead of guessing. |
| Wording (row 35) | rubric writes its own name in INDEX.md and current-state.json; both tools' `--check` accept either wording until `guard-removal`. |

---

## Tickets

### rrc-1: Tool skeleton, result record and the "not measured" rule

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:cli-developer
**Docs:** docs/architecture/file-tree.md, docs/architecture/api-reference.md, docs/system-description.md, docs/domain/features.md (Guard build, INV-11), docs/domain/glossary.md, docs/operations/configuration.md, docs/README.md
**Depends on:** none
**Type:** test

Generalise `scripts/build-guard.py::sources`, `::build`, `::current` and `::main` with `--entry` (stored as the archive's `__main__.py`) and a repeatable `--package`; the defaults keep `guard.pyz` byte-identical until rrc-14 adds `rubric` to it. `make guard` and `make guard-check` build and check both archives in the same targets, so neither can go stale alone. Add `runtime/rubric/__init__.py`, `__main__.py` (the `ticket_guard/__main__.py::main` pattern, `prog="rubric"`), `cli.py`, `result.py` (record, `Check`, `Context`, `CHECKS`, `run_all`, `overall`, tool lookup) and `rubric check`. Add `rubric_cli()` and `RUBRIC_PYZ` to conftest, the `tools` stub fixture, `scripts/test-plugin-tree.sh` assertions (rubric.pyz ships and runs `--help`; `runtime/rubric` is not shipped), and widen the stdlib-only check in `scripts/tests/test_intake_owasp.py` to `runtime/rubric`.

**RED:** `runtime/tests/test_rubric_core.py`: no command prints `usage: rubric` and exits 2; a command exiting 0 or 3 records `passed` or `failed` with its code; a tool missing from PATH is `not measured` with its hint and changes nothing in the repo; gating `not measured` flags; shown `not measured` and `not applicable` change nothing; `failed` outranks `flagged`; a failing check does not stop later ones; the archive runs `--help` through uv with nothing else on PATH. `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_core.py -q -p no:cacheprovider` fails with `ModuleNotFoundError: No module named 'rubric'` inside each test body.

**Acceptance criteria:**
- [ ] The RED file passes: command above
- [ ] `rubric check --json` prints `overall` and records with `check, command, exit_code, status, reason, gating, items`, exiting 0, 1 or 3: same command
- [ ] Both archives are current: `make guard-check`
- [ ] Two-package build works and `guard.pyz` is unchanged: `make scripts-test`
- [ ] The archive ships and runs: `bash scripts/test-plugin-tree.sh`
- [ ] Linter accepts the extra archive: `make validate`

### rrc-14: Move the shared core into rubric

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:legacy-modernizer
**Docs:** every doc citing a moved module (23 docs under docs/; about 260 citations of gitutil, settings, docs, plan, specindex, specstatus, currentstate, block, files, metrics and boundary). The citation paths are rewritten in this ticket and `rubric docs-check` proves they resolve.
**Depends on:** rrc-1
**Type:** refactor

Move into `runtime/rubric/` the modules the rubric commands need, cut loose from the guard's state: `errors`, `gitutil`, `settings`, `docs` (without its `evidence` and `files` imports), the Completion Status, plan-path, set-status, commit, questions and assumption-row parts of `plan` (without `_settled`'s lazy `batches` import), `specindex`, `currentstate`, `specstatus` (the "Live ticket" column and the gate check become hooks the guard passes in; rubric leaves them empty), the tree save and restore of `block` (marker and evidence calls become guard-side hooks), `files::test_matcher` and `test_patterns`, `boundary::worktree`, `metrics::default_base`, `CODE` and the tool table. `ticket_guard` imports these from `rubric`; its own behaviour does not change. `scripts/eval_intake_run.py` and `scripts/eval_spec_current_diff_run.py` import from `rubric`. `tally` stays in `ticket_guard` (no rrc ticket uses it; `guard-removal` decides its home).

**RED:** stand-in. Before: `make guard-test` and `make scripts-test` green, test files unchanged by digest. After: both still green with the same test files (no test edited), `grep -rn "import.*\b\(marker\|evidence\|batches\|review\|decisions\|hooks\|runs\)\b" runtime/rubric` prints nothing, and `rubric docs-check` passes on this repository.

**Acceptance criteria:**
- [ ] Guard behaviour unchanged, no test edited: `make guard-test && make scripts-test`, and `git diff --stat <start>..HEAD -- runtime/tests` lists only new `test_rubric_*` files
- [ ] rubric imports no guard-state module: the grep above prints nothing
- [ ] Every moved citation resolves: `uv run -q --no-project --python ">=3.11" plugin/runtime/rubric.pyz docs-check` (after rrc-2) or `python3 plugin/runtime/guard.pyz docs-check` now
- [ ] Both archives current: `make guard-check`

### rrc-2: docs-check in the new tool

**Skill:** fullstack-dev-skills:python-pro
**Docs:** docs/architecture/api-reference.md (a `rubric docs-check` row)
**Depends on:** rrc-14
**Type:** test

Register `docs-check` in `runtime/rubric/cli.py` on the moved `docs.check`. Add `rubric/checks.py::docs_check`, a gating `Check` wrapping it, so `rubric check` runs it and the scorer can import it.

**RED:** `runtime/tests/test_rubric_docs_check.py`: `rubric docs-check` returns 0 and `docs consistent` on `with_docs`; matches `guard docs-check` (code, stdout, stderr, tree unchanged) on the consistent, broken-related and broken-citation, `verified: 0000000`, vendored-citation, stale `example-citations` and squashed-audit trees; outside a repo both exit 2. Fails with argparse "invalid choice: 'docs-check'" (exit 2).

**Acceptance criteria:**
- [ ] RED file passes: `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_docs_check.py -q -p no:cacheprovider`
- [ ] Parity on this repository: `diff <(python3 plugin/runtime/guard.pyz docs-check 2>&1; echo $?) <(python3 plugin/runtime/rubric.pyz docs-check 2>&1; echo $?)`
- [ ] Existing docs tests pass: `... pytest tests/test_guard_docs.py ...`

### rrc-13: spec-index, current-state, spec-status, docs-drift in rubric

**Skill:** fullstack-dev-skills:python-pro
**Docs:** docs/architecture/api-reference.md (rubric rows), docs/system-description.md (component row)
**Depends on:** rrc-14
**Type:** test

Register `spec-index [--check]`, `spec-status [--all] [--json]`, `current-state [--check]` and `docs-drift [--json]` on the moved functions. rubric writes "Generated by `rubric spec-index`" and `"source": "rubric docs-drift"`; both tools' `--check` accept either wording (row 35). rubric's `spec-status` has no gate or live-ticket column until `rubric-review-flow` gives it the new review result. `run-batches` is not registered. Plugin command files keep calling `guard.pyz` (they switch in `rubric-review-flow`).

**RED:** `runtime/tests/test_rubric_moved_commands.py`: each command matches guard's code and stdout on the spec-index, spec-status (config `codeHost.type: none`), current-state and docs-drift fixtures, except the tool name in written files and the gate and live-ticket columns; a file written by one tool passes the other's `--check`; `rubric run-batches` exits 2. Fails with "invalid choice".

**Acceptance criteria:**
- [ ] RED file passes: `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_moved_commands.py -q -p no:cacheprovider`
- [ ] On this repository, without writing files: `for c in "spec-index --check" "current-state --check" "docs-drift --json"; do diff <(python3 plugin/runtime/guard.pyz $c 2>&1; echo $?) <(python3 plugin/runtime/rubric.pyz $c 2>&1; echo $?) || exit 1; done`
- [ ] `make guard-test`

### rrc-11: Ticket status and files outside the plan

**Skill:** fullstack-dev-skills:python-pro
**Docs:** none
**Depends on:** rrc-14
**Type:** test

`runtime/rubric/tickets.py`. Gating `status_check(cwd, spec, base)`: reads rows with the moved `plan.status_rows`; Done needs a commit in `base..HEAD` with a line `^Ticket: <id>$` (a line match, since a Co-Authored-By paragraph after a blank line hides git trailers); Blocked and Already done pass without one; any other status fails and is named; a row `status_problems` cannot read fails. The commit-finding helper is shared with rrc-4. Shown `outside_plan(cwd, spec, base)`: changed paths (`git diff --name-only --no-renames`) the plan never mentions, minus the spec folder; `shortcut: substring match, upgrade when rubric-review-flow adds a Files line to the plan`.

**RED:** `runtime/tests/test_rubric_tickets.py`: Pending tickets named; Done with commits plus Blocked and Already done pass; Done without a commit named; a commit before the merge base does not count; `T10` does not satisfy `T1`; a broken row fails; an unmentioned `notes.txt` is shown, not gating. Fails with `No module named 'rubric.tickets'`.

**Acceptance criteria:**
- [ ] `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_tickets.py -q -p no:cacheprovider`

### rrc-12: The `block` command

**Skill:** fullstack-dev-skills:python-pro
**Docs:** docs/architecture/api-reference.md, docs/architecture/data-model.md, docs/security/authorization.md, docs/security/security.md, docs/domain/features.md, docs/domain/user-model.md (the reset now defaults to HEAD in rubric)
**Depends on:** rrc-11
**Type:** test

`rubric block <ticket> <reason> [--spec] [--start] [--question]` on the moved save-and-restore: save the patch and an untracked-files tarball under `.git/rubric/blocked/`, check the patch applies on a throwaway index, reset to `--start` or HEAD (row 36), keep the plan and the rows the ticket added to assumptions.md, write the Blocked row, add the question row when given, commit `docs(<spec>): record Blocked rows in the plan`. Refuses, changing nothing, when the ticket has no row, the Open questions table is missing for `--question`, the patch does not apply, or a guard marker is held by another ticket. The message never says `guard commit-plan`. `guard block` keeps its current behaviour (the shim release forwards it, `guard-removal`).

**RED:** `runtime/tests/test_rubric_block.py`: dirty tracked and untracked files give the row `| T1 | Blocked | - | why |`, a clean tree, one new commit with that subject, and a patch that re-applies; the status check then reads T1 as Blocked; unknown ticket refuses with the tree untouched; pipes and line breaks stay on one row; `--question` lands in the same commit; the `BYTE_EXACT` cases restore exact bytes; a patch that will not apply refuses with "nothing was reset". Fails with "invalid choice: 'block'".

**Acceptance criteria:**
- [ ] `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_block.py -q -p no:cacheprovider`
- [ ] `guard block` unchanged: `... pytest tests/test_guard_block.py ...`

### rrc-3: JUnit reader, suite at head, removed or skipped tests

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** docs/operations/configuration.md (`rubric.test`, `rubric.junit`)
**Depends on:** rrc-1
**Type:** test

`runtime/rubric/junit.py`. `read(paths)` with stdlib ElementTree: `<testsuites>` or `<testsuite>`, one file, folder or glob; `<failure>` failed, `<error>` error, `<skipped>` skipped with its message, `type="pytest.xfail"` xfail. `suite_run(cwd, sha)` runs `setup` then `rubric.test` in a temporary worktree (the moved `worktree`), deletes stale reports first, caches per SHA so rrc-4, rrc-5 and rrc-9 reuse it. Gating "suite passes at head" (exit 0). Gating "no test removed or skipped silently": base against head; a removed or newly skipped or xfail test fails and is named with its message, unless passed with `--allow`. Names match `classname.name` after normalising `path.py::name`; a bare name matches when unique, else "ambiguous"; a name without `[` matches its parametrised cases. A command that wrote no report still gates on exit code, and the removed-test check is `not measured`.

**RED:** `runtime/tests/test_rubric_junit.py` with literal XML for pytest (captured from real pytest), jest-junit, gotestsum, a Surefire folder and Vitest: each outcome read; a test missing at head fails and is named; a rename counts as removed; a new skip or xfail fails unless allowed; identical reports pass; unreadable XML is `not measured` naming the file; missing `rubric.test` gives the add-on hint per runner; on `git_repo`, a broken `add` fails the head check, and a deleted test is named against the merge base with HEAD, status and worktree list unchanged. Fails with `No module named 'rubric.junit'`.

**Acceptance criteria:**
- [ ] `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_junit.py -q -p no:cacheprovider`

### rrc-4: RED rebuilt from git

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** none
**Depends on:** rrc-3, rrc-11
**Type:** test

`runtime/rubric/red.py::check(cwd, ticket, tests, base)`. Commits in `base..HEAD` with the ticket's `Ticket:` line (rrc-11's helper), first one in order (row 26). Worktree at `<first>^`, overlay every test file changed in `<first>^..HEAD` from HEAD (the step `boundary.py::red_replay` did, which the overview left out), run `setup` and `rubric.test`. Head side reuses rrc-3's cached run. Every named test must match a case in both runs, fail or error at the parent and pass at head; each name that breaks this is reported. A name absent from the parent's report fails with "did not run at the parent" (row 31). `shortcut: full suite at the parent, upgrade to a per-runner select template if run time hurts`.

**RED:** `runtime/tests/test_rubric_red.py`: one T1 commit whose test fails at the parent passes; a named test already passing at the parent fails and is named; a test failing at head fails; no T1 commit fails with "Ticket: T1"; two T1 commits use the first's parent; a `Ticket:` line above a Co-Authored-By paragraph counts; `T10` is not `T1`; a test that cannot be collected at the parent fails "did not run at the parent"; no report is `not measured` and flags; HEAD, status and worktree list unchanged. Fails with `No module named 'rubric.red'`.

**Acceptance criteria:**
- [ ] `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_red.py -q -p no:cacheprovider`

### rrc-9: Random-order run, shown only

**Skill:** fullstack-dev-skills:python-pro
**Docs:** docs/operations/configuration.md (`rubric.testShuffled`)
**Depends on:** rrc-3
**Type:** test

`runtime/rubric/shuffle.py::check(cwd, seed=None)`: substitute a seed (random if none) into `rubric.testShuffled`, run it in rrc-3's head worktree, record the seed; `gating=False` always (row 20). Unset key or a runner without shuffle (nextest, NUnit, xUnit within a class) is `not measured` with the hint; it flags nothing. The pytest hint names the opt-in `pytest-random-order` run, never `pytest-randomly`.

**RED:** `runtime/tests/test_rubric_shuffle.py`: the seed reaches the command and the reason; a failing run is `failed`, `gating` false, and `overall` stays `passed`; no seed gives a recorded random one; unset key is `not measured` and changes nothing; `randomly` never appears and no manifest changes. Fails with `No module named 'rubric.shuffle'`.

**Acceptance criteria:**
- [ ] `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_shuffle.py -q -p no:cacheprovider`

### rrc-5: Changed-line and overall coverage

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** docs/operations/configuration.md, docs/architecture/external-integrations.md
**Depends on:** rrc-3
**Type:** test

`runtime/rubric/coverage.py`, two gating checks. Runs `rubric.coverageCommand` at head (reusing rrc-3's run when it is the same command) and at the merge base in a worktree. Changed lines: `diff-cover <report> --compare-branch=<merge-base sha> --fail-under=<rubric.changedLineCoverage>`, with the JSON report flag if capture confirms it; exit 0 passed, 1 failed naming uncovered `file:line`, other codes `not measured`. Overall: Cobertura root `line-rate` or lcov `sum(LH)/sum(LF)`, head below base fails naming both rates; a failing base-side command is `not measured`. lcov input to diff-cover is confirmed at capture.

**RED:** `runtime/tests/test_rubric_coverage.py`: an uncovered changed line fails and is named, with the exact argv and never `origin/main`; a clean control passes; the threshold is configurable; no diff-cover is `not measured` and flags; overall drop fails naming 80.0% and 70.0% (Cobertura and lcov); no base report is `not measured`. Fails with `No module named 'rubric.coverage'`.

**Acceptance criteria:**
- [ ] `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_coverage.py -q -p no:cacheprovider`

### rrc-6: Complexity and new duplication

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** docs/operations/configuration.md
**Depends on:** rrc-1
**Type:** test

`runtime/rubric/structure.py`, two gating checks, reusing the moved `CODE`, tool table hints and changed-file query. Complexity: `lizard -C <ccn> -w <changed code files>` at head and at the base (only files that exist there); the exit code never gates; a (file, function) warning only at head fails naming file:line, function and CCN; non-zero exit with nothing parsed is `not measured`. Duplication: `jscpd --min-tokens <n> --baseline-from-ref <merge-base> --fail-on-new-clones --reporters json --output <scratch> --silent .`, never `--threshold`; exit 1 fails naming both clone locations. `guard metrics` keeps working (it now imports the moved pieces).

**RED:** `runtime/tests/test_rubric_structure.py`: a new function over CCN 15 fails as `src/app.py::tangled`, with `-C 15 -w`, only changed files and two runs; a function already over 15 at the base passes; thresholds override; a new clone fails with the exact argv and no `--threshold`; clean controls pass; each tool missing is `not measured` and the other still runs. Fails with `No module named 'rubric.structure'`.

**Acceptance criteria:**
- [ ] `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_structure.py -q -p no:cacheprovider`
- [ ] `guard metrics` unchanged: `... pytest tests/test_guard_review.py -q -k metrics ...`

### rrc-7: Security deltas

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:security-reviewer
**Docs:** docs/architecture/external-integrations.md, docs/security/security.md (redaction and scratch folder)
**Depends on:** rrc-1
**Type:** test

`runtime/rubric/security.py`. Secrets (gating): `gitleaks git --log-opts="<merge-base>..HEAD" --redact --report-format json --report-path <scratch>/gitleaks.json --exit-code 1`; never `detect` or `protect`; findings named by file, line and rule, never the value. Static (gating): `semgrep scan --baseline-commit <merge-base> --severity ERROR --error --metrics=off --json --config <rubric.semgrepConfig or p/default>` (row 32); a second run without `--severity` and `--error` is shown only. Dependencies (gating): `osv-scanner scan source -r --format json .` at head and in a merge-base worktree, new vulnerability IDs fail and are named; no lockfile is `not applicable`. Planted secrets in tests are built by concatenation so this repo's scanners never flag the test file.

**RED:** `runtime/tests/test_rubric_security.py`: a planted secret fails naming `src/config.py:1 aws-access-token`, the value never appears in the record, argv is exact, and the repo stays clean; an ERROR finding gates and a WARNING is shown only; a warning alone never fails `overall`; a new osv ID fails and one present at both passes; each tool missing is `not measured` and the others still run; no raw report lands under the repo root. Fails with `No module named 'rubric.security'`.

**Acceptance criteria:**
- [ ] `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_security.py -q -p no:cacheprovider`

### rrc-8: API breaking changes

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:api-designer
**Docs:** docs/operations/configuration.md (`rubric.apiSchemas`), docs/architecture/external-integrations.md
**Depends on:** rrc-1
**Type:** test

`runtime/rubric/api.py`, gating. Search tracked files (row 21): `openapi*` and `swagger*` `.yaml/.yml/.json` for oasdiff, each folder with `buf.yaml` for buf, `*.graphql` and `*.graphqls` for graphql-inspector; `rubric.apiSchemas` replaces the search; none found is `not applicable`; the record lists every file compared, and one added on the branch is "added, not compared". Base side from `git show <merge-base>:<path>` into scratch. `oasdiff breaking --fail-on ERR <base> <head>`; `buf breaking <dir> --against '.git#ref=<merge-base sha>,subdir=<dir>' --error-format json` where a parsed break fails whatever the exit code; `graphql-inspector diff <base> <head>`. Breaks matching `--allow-break` pass with a note.

**RED:** `runtime/tests/test_rubric_api.py`: discovery finds the usual names, skips a decoy and `.git/`; the config list replaces the search; no schema is `not applicable` with no tool called; a removed OpenAPI path fails naming `GET /pets` and lists the file; an added path passes; an allowed break passes; a buf break with exit 0 still fails; graphql removal fails; each tool missing is `not measured` with the file still listed. Fails with `No module named 'rubric.api'`.

**Acceptance criteria:**
- [ ] `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_api.py -q -p no:cacheprovider`

### rrc-10: Lint, format, types and layer rules

**Skill:** fullstack-dev-skills:python-pro
**Docs:** docs/operations/configuration.md (`rubric.lint`, `rubric.layerRules`)
**Depends on:** rrc-7
**Type:** test

`runtime/rubric/lint.py`. Lint (gating): each `rubric.lint` command runs, every one even after a failure, each failure named; without the key and with `.pre-commit-config.yaml`, `pre-commit run --from-ref <merge-base> --to-ref HEAD` in a head worktree so fixer hooks never touch the owner's tree; neither is `not applicable`. Layer rules (gating): `semgrep scan --config <rubric.layerRules> --error --metrics=off --json` with rrc-7's lookup, naming `path:line` and the rule; unset is `not applicable`.

**RED:** `runtime/tests/test_rubric_lint.py`: a pre-commit failure names hook and file with exact argv; a clean control passes; project commands replace pre-commit and all run; neither configured is `not applicable`; a layer violation names the rule; no rules file is `not applicable`; semgrep missing with rules present is `not measured`; the owner's tree stays clean. Fails with `No module named 'rubric.lint'`.

**Acceptance criteria:**
- [ ] `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_lint.py -q -p no:cacheprovider`

### rubric-runtime-core-rv-1: Dependency check compares by package and vulnerability id

**Skill:** fullstack-dev-skills:python-pro
**Docs:** docs/architecture/external-integrations.md (osv row)
**Depends on:** None
**Type:** test
**RED files:** `runtime/tests/test_rubric_security.py`
**Proved:** not run (fix round: the frozen reproduction in review/repro shows the failure at head)
**From review:** F1; frozen evidence in `review/repro/` (F1.repro.tar.gz)

`security.py::_vulns` keys each finding by osv-scanner's `source.path`, which is absolute and differs between the head and base worktrees, plus the package version. Key by lockfile path relative to the scanned root and package name and vulnerability id, so an id present at both commits is never new and a version bump that keeps the same advisory is not new either.

**RED:** A stub osv-scanner that reports `source.path` as `$PWD/requirements.txt` (the real tool's form) on a branch that touches no dependency: `deps_check` returns failed today; it must pass. A bump of a pinned version keeping the same advisory id also passes.

**Acceptance criteria:**
- [ ] `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_security.py -q -p no:cacheprovider`
- [ ] A new vulnerability id on the branch still fails and is named.
- [ ] `make guard-check`, `make guard-test` and `make scripts-test` exit 0

### rubric-runtime-core-rv-2: `rubric block` is safe to retry and says what it did

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:cli-developer
**Docs:** docs/architecture/api-reference.md (OP-041)
**Depends on:** None
**Type:** test
**RED files:** `runtime/tests/test_rubric_block.py`
**Proved:** not run (fix round: the frozen reproduction in review/repro shows the failure at head)
**From review:** F2, F4; frozen evidence in `review/repro/` (F2.repro.py.txt, F4.repro.py.txt)

A second `rubric block <ticket>` overwrites `.git/rubric/blocked/<ticket>.patch` with an empty diff and exits 0. When the plan commit fails after the reset, the command prints only git's error. Never replace a non-empty saved patch with an empty one; when a commit fails after the reset, the error names the saved patch and tarball, says the tree was reset, and says the Blocked row is staged.

**RED:** Two `rubric block T1` calls in a row leave T1.patch non-empty and byte-identical to the first save; a failing `git commit` (a pre-commit hook that exits 1) gives exit 1 with stderr naming the patch path and the reset.

**Acceptance criteria:**
- [ ] `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_block.py -q -p no:cacheprovider`
- [ ] `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_block.py -q -p no:cacheprovider` stays green.
- [ ] `make guard-check`, `make guard-test` and `make scripts-test` exit 0

### rubric-runtime-core-rv-3: GraphQL load errors are not breaks

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:api-designer
**Docs:** docs/architecture/external-integrations.md
**Depends on:** None
**Type:** test
**RED files:** `runtime/tests/test_rubric_api.py`
**Proved:** not run (fix round: the frozen reproduction in review/repro shows the failure at head)
**From review:** F3; frozen evidence in `review/repro/` (F3.repro.py.txt)

Each tracked `.graphql` file is compared alone, so a schema split across files or a client operation file makes graphql-inspector exit 1 on a load error, which reads as a break. Tell a load error (no `✖` break line) from a break and report it as not measured with the tool's message; compare the files of one schema together (graphql-inspector accepts a glob) and skip operation documents.

**RED:** A split schema (types.graphql plus query.graphql referencing it) with an additive change: `api.check` returns failed today; it must pass. A stub answering with graphql-inspector 8.0.0's load-error text and exit 1 gives not measured, not failed.

**Acceptance criteria:**
- [ ] `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_api.py -q -p no:cacheprovider`
- [ ] A removed field in a split schema still fails.
- [ ] `make guard-check`, `make guard-test` and `make scripts-test` exit 0

### rubric-runtime-core-rv-4: A schema deleted or renamed on the branch is compared

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:api-designer
**Docs:** docs/operations/configuration.md (`rubric.apiSchemas`)
**Depends on:** None
**Type:** test
**RED files:** `runtime/tests/test_rubric_api.py`
**Proved:** not run (fix round: the frozen reproduction in review/repro shows the failure at head)
**From review:** F11; frozen evidence in `review/repro/` (F11.repro.py.txt)

`api.discover` reads only the head tree, so a branch that deletes or renames `openapi.yaml` gets not applicable, which passes. Discover from the base tree too; a schema present at the base and gone at head is a break naming the file, unless the allow list covers it.

**RED:** Base has openapi.yaml; the branch deletes it, or renames it to api.yaml: `api.check` returns not applicable today; it must fail naming openapi.yaml.

**Acceptance criteria:**
- [ ] `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_api.py -q -p no:cacheprovider`
- [ ] `make guard-check`, `make guard-test` and `make scripts-test` exit 0

### rubric-runtime-core-rv-5: Gating settings come from the commit, not the working tree

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:security-reviewer
**Docs:** docs/operations/configuration.md, docs/security/security.md
**Depends on:** None
**Type:** test
**RED files:** `runtime/tests/test_rubric_core.py`
**Proved:** not run (fix round: the frozen reproduction in review/repro shows the failure at head)
**From review:** F7; frozen evidence in `review/repro/` (F7.repro.py.txt)

Every check reads `rubric.*` keys from the working-tree `.claude/workflow-config.json`, so an uncommitted edit can lower a gate without showing in the diff. Read `rubric.*` keys as committed at HEAD (`settings.load(cwd, sha)` exists), the way `files.py` reads test patterns.

**RED:** Committed `rubric.lint: ["false"]` with the working-tree file changed to `["true"]`: `lint_check` passes today; it must fail.

**Acceptance criteria:**
- [ ] `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_core.py -q -p no:cacheprovider`
- [ ] `make guard-check`, `make guard-test` and `make scripts-test` exit 0

### rubric-runtime-core-rv-6: Suppressions added on the branch cannot hide security findings

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:security-reviewer
**Docs:** docs/security/security.md, docs/architecture/external-integrations.md
**Depends on:** None
**Type:** test
**RED files:** `runtime/tests/test_rubric_security.py`
**Proved:** not run (fix round: the frozen reproduction in review/repro shows the failure at head)
**From review:** F8, F9, F10; frozen evidence in `review/repro/` (F8.repro.py.txt, F9.repro.py.txt, F10.repro.tar.gz)

gitleaks honours `gitleaks:allow`, `.gitleaksignore` and `.gitleaks.toml`, semgrep honours `nosemgrep` and `.semgrepignore`, and osv-scanner honours `osv-scanner.toml` from the reviewed branch. Suppressions that exist at the merge base keep working; ones the branch adds no longer hide a finding (for example: run with the base's config and ignore files, or `--ignore-gitleaks-allow` and semgrep `--disable-nosem` with the base's ignore file restored). Pick the mechanism per tool from its pinned version's `--help`; block with a question when a tool has none.

**RED:** Three cases, each passing today and failing after: a planted secret (built by concatenation) with `gitleaks:allow` added on the branch; an ERROR match with `# nosemgrep` added on the branch; a vulnerable pin with an `osv-scanner.toml` IgnoredVulns entry added on the branch.

**Acceptance criteria:**
- [ ] `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_security.py -q -p no:cacheprovider`
- [ ] A suppression already present at the merge base still suppresses.
- [ ] `make guard-check`, `make guard-test` and `make scripts-test` exit 0

### rubric-runtime-core-rv-7: `--base` names one commit; invocation errors exit 2

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:cli-developer
**Docs:** docs/architecture/api-reference.md (OP-035)
**Depends on:** None
**Type:** test
**RED files:** `runtime/tests/test_rubric_core.py`
**Proved:** not run (fix round: the frozen reproduction in review/repro shows the failure at head)
**From review:** F5, F6; frozen evidence in `review/repro/` (F5.repro.tar.gz, F6.repro.py.txt)

`cmd_check` resolves `--base` with a bare `rev-parse`, so a range yields a two-line base and the secrets gate false-passes; a malformed `--test`, an unknown `--base` or a repository with no commits exits 1, the failed-check code. Resolve `--base` with `rev-parse --verify <ref>^{commit}`, and map errors raised before any check runs to exit 2.

**RED:** `rubric check --base HEAD~1..HEAD`, `--test foo`, `--base nosuchref` and a repo with no commits each exit 2 with no check record.

**Acceptance criteria:**
- [ ] `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_core.py -q -p no:cacheprovider`
- [ ] `make guard-check`, `make guard-test` and `make scripts-test` exit 0

### rubric-runtime-core-rv-8: OpenAPI specs with external `$ref` load at the base

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:api-designer
**Docs:** None
**Depends on:** None
**Type:** test
**RED files:** `runtime/tests/test_rubric_api.py`
**Proved:** not run (fix round: the frozen reproduction in review/repro shows the failure at head)
**From review:** F12; frozen evidence in `review/repro/` (F12.repro.tar.gz)

`_at_base` copies only the root OpenAPI file, so a relative `$ref` to a sibling cannot resolve and oasdiff exits 102 (not measured). Compare against the base through a worktree or a copy of the schema's folder at the base.

**RED:** openapi.yaml referencing ./schemas/pet.yaml, both at the base, with a non-breaking change: not measured today; it must pass, and removing a path still fails.

**Acceptance criteria:**
- [ ] `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_api.py -q -p no:cacheprovider`
- [ ] `make guard-check`, `make guard-test` and `make scripts-test` exit 0

### rubric-runtime-core-rv-9: Allowed API breaks match exactly

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:api-designer
**Docs:** docs/architecture/api-reference.md (OP-035 `--allow-break`)
**Depends on:** None
**Type:** test
**RED files:** `runtime/tests/test_rubric_api.py`
**Proved:** not run (fix round: the frozen reproduction in review/repro shows the failure at head)
**From review:** F13; frozen evidence in `review/repro/` (F13.repro.py.txt)

`--allow-break` matches by substring, so `GET /pets` also allows `GET /pets/{id}` and an empty value allows everything. Match the break's operation (`METHOD /path`) or its whole item exactly, and reject an empty value as a usage error.

**RED:** Two breaks, GET /pets and GET /pets/{id}, with `--allow-break 'GET /pets'`: today both pass; after, GET /pets/{id} fails. `--allow-break ''` exits 2.

**Acceptance criteria:**
- [ ] `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_api.py -q -p no:cacheprovider`
- [ ] `make guard-check`, `make guard-test` and `make scripts-test` exit 0

### rubric-runtime-core-rv-10: The API record names the commands run and only compared schemas

**Skill:** fullstack-dev-skills:python-pro
**Docs:** None
**Depends on:** None
**Type:** test
**RED files:** `runtime/tests/test_rubric_api.py`
**Proved:** not run (fix round: the frozen reproduction in review/repro shows the failure at head)
**From review:** F14, F15; frozen evidence in `review/repro/` (F14.repro.tar.gz, F15.repro.py.txt)

The api-breaks record keeps a prose sentence as its command, and lists a schema under `compared:` when its tool was missing or errored. Record the joined argv of each tool run (as `lint.py` does) and list under `compared:` only schemas whose comparison finished.

**RED:** A buf break: the record's command holds `buf breaking`. A missing oasdiff: openapi.yaml is not under `compared:`.

**Acceptance criteria:**
- [ ] `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_api.py -q -p no:cacheprovider`
- [ ] `make guard-check`, `make guard-test` and `make scripts-test` exit 0

### rubric-runtime-core-rv-11: A RED failure outranks another ticket's not measured

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** None
**Depends on:** None
**Type:** test
**RED files:** `runtime/tests/test_rubric_red.py`
**Proved:** not run (fix round: the frozen reproduction in review/repro shows the failure at head)
**From review:** F25; frozen evidence in `review/repro/` (F25.repro.py.txt)

`red._all` checks not measured before failed, so one unmeasured ticket hides another ticket's failure and the run is flagged instead of failed. Failed takes precedence and every failed ticket's items stay in the record.

**RED:** T1 not measured, T2 with no commit: the red record is failed and lists `T2: no commit`; overall is failed.

**Acceptance criteria:**
- [ ] `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_red.py -q -p no:cacheprovider`
- [ ] `make guard-check`, `make guard-test` and `make scripts-test` exit 0

### rubric-runtime-core-rv-12: Command output that is not UTF-8 does not unmeasure a check

**Skill:** fullstack-dev-skills:python-pro
**Docs:** None
**Depends on:** None
**Type:** test
**RED files:** `runtime/tests/test_rubric_junit.py`
**Proved:** not run (fix round: the frozen reproduction in review/repro shows the failure at head)
**From review:** F26; frozen evidence in `review/repro/` (F26.repro.py.txt)

`subprocess.run(text=True)` decodes the suite's output strictly though nothing reads it, so a non-UTF-8 byte raises and the suite becomes not measured and reruns. Capture bytes, or decode with `errors="replace"`, wherever output from a project or setup command is captured (junit, coverage, shuffle, lint).

**RED:** A suite that prints byte 0xff and writes a passing JUnit report: suite is passed and the suite command runs once.

**Acceptance criteria:**
- [ ] `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_junit.py -q -p no:cacheprovider`
- [ ] `make guard-check`, `make guard-test` and `make scripts-test` exit 0

### rubric-runtime-core-rv-13: Complexity compares renamed files and methods with the same name correctly

**Skill:** fullstack-dev-skills:python-pro
**Docs:** None
**Depends on:** None
**Type:** test
**RED files:** `runtime/tests/test_rubric_structure.py`
**Proved:** not run (fix round: the frozen reproduction in review/repro shows the failure at head)
**From review:** F31, F32; frozen evidence in `review/repro/` (F31.repro.py.txt, F32.repro.py.txt)

A renamed file has no base copy under its new name, so its old over-limit functions count as new; results keyed by file and bare name let a new over-limit `B.check` hide behind `A.check`. Map renames to their base path (`git diff -M --name-status`) and compare by (file, name) counts or by name plus line span, so a second over-limit function with the same name is new.

**RED:** A pure rename of a file holding a CCN 21 function passes; adding class B with an over-limit `check` next to class A's over-limit `check` fails naming the new one.

**Acceptance criteria:**
- [ ] `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_structure.py -q -p no:cacheprovider`
- [ ] `make guard-check`, `make guard-test` and `make scripts-test` exit 0

### rubric-runtime-core-rv-14: Lint runs the setup commands first

**Skill:** fullstack-dev-skills:python-pro
**Docs:** docs/operations/configuration.md (`setup`, `rubric.lint`)
**Depends on:** None
**Type:** test
**RED files:** `runtime/tests/test_rubric_lint.py`
**Proved:** not run (fix round: the frozen reproduction in review/repro shows the failure at head)
**From review:** F35; frozen evidence in `review/repro/` (F35.repro.py.txt)

`lint_check` runs `rubric.lint` in a fresh worktree without the `setup` commands, so lint needing installed dependencies fails. Run setup first, as junit, coverage and shuffle do; a failed setup is not measured.

**RED:** `setup: ["touch .ready"]`, `rubric.lint: ["test -f .ready"]`: passes. A failing setup gives not measured.

**Acceptance criteria:**
- [ ] `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_lint.py -q -p no:cacheprovider`
- [ ] `make guard-check`, `make guard-test` and `make scripts-test` exit 0

### rubric-runtime-core-rv-15: Scratch folders are removed after each check

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:security-reviewer
**Docs:** docs/security/security.md (scratch folder)
**Depends on:** None
**Type:** test
**RED files:** `runtime/tests/test_rubric_structure.py`
**Proved:** not run (fix round: the frozen reproduction in review/repro shows the failure at head)
**From review:** F27; frozen evidence in `review/repro/` (F27.repro.tar.gz)

`structure.duplication_check`, `security.secrets_check` and `api.check` create `mkdtemp` folders (a jscpd report quoting code, the gitleaks report, base schema copies) and never delete them. Remove each on every return path (`tempfile.TemporaryDirectory`).

**RED:** With TMPDIR set to a test folder, after each of the three checks (pass, fail and not measured) no `rubric-*` folder remains.

**Acceptance criteria:**
- [ ] `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_structure.py -q -p no:cacheprovider`
- [ ] `make guard-check`, `make guard-test` and `make scripts-test` exit 0

### rubric-runtime-core-rv-16: Coverage runs once at HEAD

**Skill:** fullstack-dev-skills:python-pro
**Docs:** None
**Depends on:** None
**Type:** test
**RED files:** `runtime/tests/test_rubric_coverage.py`
**Proved:** not run (fix round: the frozen reproduction in review/repro shows the failure at head)
**From review:** F28; frozen evidence in `review/repro/` (F28.repro.py.txt)

The coverage cache key includes `base`, so `changed_lines_check` and `overall_check` each run the full coverage command at HEAD. Key the instrumented run by commit only and run diff-cover against the cached report.

**RED:** A coverage command that counts its runs: after both checks, HEAD ran once and the base once.

**Acceptance criteria:**
- [ ] `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_coverage.py -q -p no:cacheprovider`
- [ ] `make guard-check`, `make guard-test` and `make scripts-test` exit 0

### rubric-runtime-core-rv-17: The build script's defaults build a guard that starts

**Skill:** fullstack-dev-skills:python-pro
**Docs:** None
**Depends on:** None
**Type:** test
**RED files:** `scripts/tests/test_build_rubric.py`
**Proved:** not run (fix round: the frozen F30 evidence in the rollup shows the failure at head)
**From review:** F30; frozen evidence in `review/repro/` (F30 (no file: command evidence in the rollup))

`scripts/build-guard.py` defaults to packaging only `ticket_guard`, which now imports `rubric`, so a default build exits 0 and writes an archive that fails with ModuleNotFoundError. Default to both packages for guard.pyz (or refuse a build whose packages import one not bundled).

**RED:** `build(src)` with defaults yields an archive whose `--help` exits 0.

**Acceptance criteria:**
- [ ] `cd scripts && uv run --no-project --with pytest python -m pytest tests/test_build_rubric.py tests/test_build_guard.py -q -p no:cacheprovider`
- [ ] `make guard-check`, `make guard-test` and `make scripts-test` exit 0

### rubric-runtime-core-rv-18: List settings reject a string

**Skill:** fullstack-dev-skills:python-pro
**Docs:** docs/operations/configuration.md
**Depends on:** None
**Type:** test
**RED files:** `runtime/tests/test_rubric_lint.py`
**Proved:** not run (fix round: the frozen reproduction in review/repro shows the failure at head)
**From review:** F34; frozen evidence in `review/repro/` (F34.repro.py.txt)

`rubric.lint` and `rubric.apiSchemas` are iterated without a type check, so a string runs one shell command per character. Check both are lists of strings, as `settings.setup_commands` does; a wrong type is a not measured record naming the key.

**RED:** `rubric.lint: "true"` gives not measured naming `rubric.lint` and runs nothing; `rubric.apiSchemas: "ab"` likewise.

**Acceptance criteria:**
- [ ] `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_lint.py -q -p no:cacheprovider`
- [ ] `make guard-check`, `make guard-test` and `make scripts-test` exit 0

### rubric-runtime-core-rv-19: The unit suite never finds a real tool

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** None
**Depends on:** None
**Type:** test-gap
**RED files:** `runtime/tests/test_rubric_core.py`
**Proved:** not applicable (test-gap)
**From review:** F23, F24; frozen evidence in `review/repro/` (F23.repro.tar.gz, F24.repro.tar.gz)

The `result._found` lookup cache survives between tests, so results depend on order; six tests (tickets 125 and 137, red 117 and 126, junit 318, shuffle 91) run `rubric check` without the `tools` stub PATH and start real scanners, semgrep with its online `p/default` rules. Clear the cache in the `tools` fixture (or an autouse fixture) and give those six tests the stub PATH. New tests only; existing assertions are not weakened.

**RED:** A test with a logging shim named semgrep first on PATH runs the six tests' scenario and finds the shim never called; the F23 order (red test, then the lizard-missing test) passes. Mutant for RED: drop the cache reset.

**Acceptance criteria:**
- [ ] `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_core.py -q -p no:cacheprovider`
- [ ] `make guard-check`, `make guard-test` and `make scripts-test` exit 0

### rubric-runtime-core-rv-20: Docs match the rubric code

**Skill:** fullstack-dev-skills:code-documenter
**Docs:** docs/architecture/file-tree.md, docs/security/authorization.md, docs/system-description.md, docs/architecture/api-reference.md, docs/security/security.md, docs/architecture/data-model.md
**Depends on:** None
**Type:** stand-in
**RED files:** none
**Proved:** not applicable (stand-in)
**From review:** F16, F17, F18, F19, F20, F21, F22; frozen evidence in `review/repro/` (rollup rows F16 to F22 (read and ran evidence))

Seven doc defects: file-tree.md:102 names result.py as where checks are added (checks.py replaces that list); authorization.md:75 and system-description.md:77 claim all 34 operations while OP-035 to OP-041 have no access rows; system-description.md section 5 omits the rubric commands; its dependency table omits rubric's tools (semgrep `p/default` and osv-scanner go online by default); api-reference.md OP-035 omits `--test`, `--allow`, `--allow-break`; security.md:53 cites an import alias instead of `runtime/rubric/settings.py::setup_commands`; data-model.md:9 says only the guard persists data.

**RED:** Stand-in check, failing before: `grep -c 'rubric/result.py::CHECKS' docs/architecture/file-tree.md` is non-zero, `grep -c '34 operations' docs/security/authorization.md` is non-zero, and `grep -c -- '--allow-break' docs/architecture/api-reference.md` is 0.

**Acceptance criteria:**
- [ ] `uv run -q --no-project --python ">=3.11" plugin/runtime/rubric.pyz docs-check` exits 0.
- [ ] `make guard-check`, `make guard-test` and `make scripts-test` exit 0

### rubric-runtime-core-rv-21: A listed `rubric.apiSchemas` entry names one GraphQL schema

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:api-designer
**Docs:** docs/operations/configuration.md (`rubric.apiSchemas`), docs/architecture/external-integrations.md (graphql-inspector row)
**Depends on:** rubric-runtime-core-rv-3
**Type:** test
**RED files:** `runtime/tests/test_rubric_api.py`
**Proved:** not run (owner decision on open question 2)
**From review:** open question 2, owner chose option (a) on 2026-12-08

rv-3 groups every non-operation `.graphql` file in one folder into one schema, so a schema split across subfolders does not load and two unrelated schemas in one folder are merged. With `rubric.apiSchemas` set, each entry is one schema: a glob (`graph/**/*.graphql`, matched as a git pathspec glob) makes every tracked, non-operation file it matches one schema, and a plain `.graphql` file stands alone. With nothing listed, per-folder grouping stays the default.

**RED:** `rubric.apiSchemas: ["graph/**/*.graphql"]` over `graph/types/user.graphql` and `graph/query.graphql` with an additive change: one graphql-inspector call holds both files and the check passes (today: one call per folder, the query file alone fails to load and the check is not measured). Listing `web/a.graphql` and `web/b.graphql` gives two calls, one file each.

**Acceptance criteria:**
- [ ] `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_api.py -q -p no:cacheprovider`
- [ ] With nothing listed, the existing per-folder tests still pass.
- [ ] `make guard-check`, `make guard-test` and `make scripts-test` exit 0

### rubric-runtime-core-rv-22: Every rubric test runs the pinned real tool

**Skill:** fullstack-dev-skills:test-master, fullstack-dev-skills:python-pro
**Docs:** docs/architecture/external-integrations.md (CI rows)
**Depends on:** None
**Type:** stand-in
**RED files:** none
**Proved:** not applicable (stand-in; owner decision 2026-12-09)
**From review:** recheck of 2026-12-09: F8, F67 and F71 passed their tests because the stubs behaved unlike the real tools (gitleaks reads `<cwd>/.gitleaksignore`, diff-cover matches Cobertura `<source>`, osv-scanner honours `.gitignore`)

The owner ruled on 2026-12-09: no stubs and no offline rule; rubric's checks are tested against the actual tools. Rewrite every test in `runtime/tests/test_rubric_*.py` that uses the `tools` fixture so it runs the pinned real tool (gitleaks 8.30.1, semgrep 1.186.0, osv-scanner 2.7.1, diff-cover 12.0.0, lizard 1.26.1, jscpd 5.4.3, oasdiff 1.42.0, buf 1.76.0, graphql-inspector 8.0.0, pre-commit 4.2.0), keeping each test's scenario and assertions on rubric's record. Remove the stub framework from `runtime/tests/conftest.py` (the `tools` fixture, `STUB`, `when`/`when_flag`/`when_env`/`when_near`, and `no_real_tools`, which rv-19 added to hide real tools) and the captured outputs under `runtime/tests/fixtures/rubric/` that only stubs read; keep fixtures that are test input (the pytest JUnit XML captures). Network use is allowed: osv-scanner may scan online and semgrep may use a registry config. A test whose tool is not installed fails; it is never skipped. Install the pinned tools in `.github/workflows/validate.yml` for the job that runs `make test`, pinned by version, and put the same install commands in one place the Makefile or a script also uses locally. `safety_guard` still guards the pytest process itself. `conftest.py` puts the pinned tools folder (`$RUBRIC_TOOLS`, default `~/.cache/rubric-tools/bin`) first on PATH, so a direct pytest run uses the pins as `make guard-test` does.

Three cases fail on the real tools until their fix tickets land, so rv-22 drops them and lists them in its notes (owner decision 2026-12-09, open question 4): the branch `.gitleaksignore` case (F8, added back by rv-27), the `--cov=src` changed-line case (F67, rv-23) and the branch `.gitignore` lockfile case (F71, rv-26). Each fix ticket adds its case back as its real-tool RED test. rv-22 runs only after the guard can accept the owner-approved rewrite of frozen tests in goal mode (Proposed tracker change 6); a goal run blocks it until then.

**RED:** Stand-in check, failing before: `! grep -qE 'STUB = |def tools\(|def no_real_tools' runtime/tests/conftest.py && ! grep -rq 'stub-bin' runtime/tests && grep -q 'osv-scanner' .github/workflows/validate.yml`.

**Acceptance criteria:**
- [ ] The stand-in check above exits 0.
- [ ] `make guard-test` exits 0 with the real tools on PATH, and every rubric check test that names a tool runs it (no `not measured` record from a missing tool in the suite's output).
- [ ] Each rewritten test keeps the case it had, except the F8, F67 and F71 cases above, which the notes list with the fix ticket that adds each back; any other test rewrite that loses a case is listed in the ticket's notes with the reason.
- [ ] A direct `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests -q -p no:cacheprovider`, with no PATH change, runs the pinned versions.
- [ ] `make guard-check`, `make guard-test` and `make scripts-test` exit 0

### rubric-runtime-core-rv-23: Changed-line coverage compares the report in the tree that wrote it

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** docs/architecture/external-integrations.md (diff-cover row), docs/operations/configuration.md (`rubric.coverage`)
**Depends on:** rubric-runtime-core-rv-22
**Type:** test
**RED files:** `runtime/tests/test_rubric_coverage.py`
**Proved:** not run (fix round: the frozen reproduction in review/repro shows the failure at head)
**From review:** F67; frozen evidence in `review/repro/` (F67.recheck.repro.py.txt)

diff-cover runs in a second worktree on a Cobertura report written in the first, already removed one. When the coverage source sits below the repository root (`--cov=src`), the report's `<source>` path matches no changed file, diff-cover prints "No lines with coverage information" and exits 0, so the changed-line gate passes on an empty comparison. Run diff-cover where its `<source>` paths resolve to the changed files (the tree that wrote the report, or a report whose sources are rewritten to the comparison tree), and treat a comparison that matched no changed source file while changed source files exist as not measured, never passed.

**RED:** With the real diff-cover 12.0.0, a repo with code under `src/`, a coverage command `--cov=src` and a changed, uncovered line: changed-line coverage passes today; it must fail. A `--cov=.` case still fails as before.

**Acceptance criteria:**
- [ ] `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_coverage.py -q -p no:cacheprovider`
- [ ] Changed source lines that the report cannot match never yield `passed`.
- [ ] `make guard-check`, `make guard-test` and `make scripts-test` exit 0

### rubric-runtime-core-rv-24: A member file of a listed GraphQL glob deleted on the branch is compared

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:api-designer
**Docs:** docs/operations/configuration.md (`rubric.apiSchemas`)
**Depends on:** rubric-runtime-core-rv-22
**Type:** test
**RED files:** `runtime/tests/test_rubric_api.py`
**Proved:** not run (fix round: the frozen reproduction in review/repro shows the failure at head)
**From review:** F68; frozen evidence in `review/repro/` (F68.recheck.repro.py.txt)

With a glob listed in `rubric.apiSchemas` (rv-21), `_gone` tests the glob string itself as a blob, `_units` expands the glob only at HEAD, and the base schema is built from HEAD paths. A member file the branch deletes is never compared, and deleting every member passes with no tool run. Expand each listed glob at the base and at HEAD: the base schema is every member at the base, the head schema every member at HEAD, and a glob with members at the base and none at HEAD is a removed schema, as rv-4 made it for plain files.

**RED:** With the real graphql-inspector 8.0.0 and `rubric.apiSchemas: ["graph/**/*.graphql"]`: deleting `graph/b.graphql` (which defines a type the base exposes) passes today; it must fail. Deleting every matched file passes with "no tool ran" today; it must fail as a removed schema.

**Acceptance criteria:**
- [ ] `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_api.py -q -p no:cacheprovider`
- [ ] rv-4's unlisted removed-schema case and rv-21's listed-glob cases still pass.
- [ ] `make guard-check`, `make guard-test` and `make scripts-test` exit 0

### rubric-runtime-core-rv-25: `setup` is read as committed at HEAD

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:security-reviewer
**Docs:** docs/operations/configuration.md, docs/security/security.md
**Depends on:** rubric-runtime-core-rv-22
**Type:** test
**RED files:** `runtime/tests/test_rubric_core.py`
**Proved:** not run (fix round: the frozen reproduction in review/repro shows the failure at head)
**From review:** F69; frozen evidence in `review/repro/` (F69.recheck.repro.py.txt)

rv-5 reads `rubric.*` keys as committed at HEAD, but `setup` is still read from the working-tree `.claude/workflow-config.json`. It runs in the HEAD worktree before the gated lint, coverage, shuffle and suite commands, so an uncommitted setup entry changes what those gates measure. Read `setup` at HEAD the same way (`settings.load(cwd, sha)`).

**RED:** Committed lint that fails on a committed file `bad`, with an uncommitted `"setup": ["rm bad"]` in the working tree: lint passes today; it must fail.

**Acceptance criteria:**
- [ ] `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_core.py -q -p no:cacheprovider`
- [ ] A committed `setup` entry still runs before lint (rv-14's cases pass).
- [ ] `make guard-check`, `make guard-test` and `make scripts-test` exit 0

### rubric-runtime-core-rv-26: A branch `.gitignore` cannot hide a lockfile from osv-scanner

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:security-reviewer
**Docs:** docs/architecture/external-integrations.md (osv-scanner row), docs/security/security.md
**Depends on:** rubric-runtime-core-rv-22
**Type:** test
**RED files:** `runtime/tests/test_rubric_security.py`
**Proved:** not run (fix round: the frozen reproduction in review/repro shows the failure at head)
**From review:** F71; frozen evidence in `review/repro/` (F71.recheck.repro.tar.gz)

osv-scanner 2.7.1's source scan skips files that `.gitignore` matches, and rubric passes no `--no-ignore`. A branch can commit a `.gitignore` naming a tracked lockfile and hide the vulnerabilities it adds; the dependencies gate then passes, or says not applicable when osv exits 128 with no lockfile left. Every tracked lockfile is scanned at the base and at HEAD whatever `.gitignore` says (for example `--no-ignore`; confirm the flag against the pinned version's `--help`).

**RED:** With the real osv-scanner 2.7.1, a tracked lockfile gaining a vulnerable pin plus a branch `.gitignore` naming it: the dependencies check passes or is not applicable today; it must fail.

**Acceptance criteria:**
- [ ] `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_security.py -q -p no:cacheprovider`
- [ ] Without the `.gitignore`, the same branch still fails; an untracked, ignored lockfile is still not scanned.
- [ ] `make guard-check`, `make guard-test` and `make scripts-test` exit 0

### rubric-runtime-core-rv-27: A `.gitleaksignore` added on the branch cannot hide a secret

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:security-reviewer
**Docs:** docs/security/security.md, docs/architecture/external-integrations.md (gitleaks row)
**Depends on:** rubric-runtime-core-rv-22
**Type:** test
**RED files:** `runtime/tests/test_rubric_security.py`
**Proved:** not run (fix round: the frozen reproduction in review/repro shows the failure at head)
**From review:** F8 (reopened, round 2); frozen evidence in `review/repro/` (F8.repro.py.txt, F8.recheck.repro.py.txt)

rv-6 closed `gitleaks:allow` comments and `.gitleaks.toml`, but gitleaks 8.30.1 reads `<cwd>/.gitleaksignore` in addition to `--gitleaks-ignore-path`, so a `.gitleaksignore` the branch adds still suppresses a new secret. Run gitleaks so only the merge base's `.gitleaksignore` can apply (for example from a working folder that holds no branch copy, or with the branch copy replaced by the base's in the scan tree).

**RED:** With the real gitleaks 8.30.1, a planted secret (built by concatenation) plus a branch `.gitleaksignore` holding its fingerprint: the secrets check passes today; it must fail.

**Acceptance criteria:**
- [ ] `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_security.py -q -p no:cacheprovider`
- [ ] A fingerprint already in the base's `.gitleaksignore` still suppresses (rv-6's case passes).
- [ ] `make guard-check`, `make guard-test` and `make scripts-test` exit 0

### rubric-runtime-core-rv-28: The api-breaks record keeps each tool's real exit code

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:api-designer
**Docs:** docs/architecture/api-reference.md (OP-035)
**Depends on:** rubric-runtime-core-rv-22
**Type:** test
**RED files:** `runtime/tests/test_rubric_api.py`
**Proved:** not run (fix round: the frozen reproduction in review/repro shows the failure at head)
**From review:** F14 (reopened, round 2); frozen evidence in `review/repro/` (F14.repro.tar.gz)

rv-10 made the api-breaks command the argv of each tool run, but `exit_code` is still a fixed 1, 0 or None (`api.py` near lines 268-269), so a buf break that exits 100 is recorded as 1. The owner chose to fix it: the record keeps the exit code the tools returned. With one tool run, that tool's exit code; with several, the first non-zero exit code in run order, else 0; None only when no tool ran.

**RED:** With the real buf 1.76.0 and a breaking change: the record's exit code is 1 today; it must be 100.

**Acceptance criteria:**
- [ ] `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_api.py -q -p no:cacheprovider`
- [ ] The record's status (`failed`, `passed`, `not measured`) is unchanged by this ticket.
- [ ] `make guard-check`, `make guard-test` and `make scripts-test` exit 0

### rubric-runtime-core-rv-29: A valid SDL schema is never classed as a client document

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:graphql-architect
**Docs:** docs/operations/configuration.md (`rubric.apiSchemas`)
**Depends on:** rubric-runtime-core-rv-22
**Type:** test
**RED files:** `runtime/tests/test_rubric_api.py`
**Proved:** not run (fix round: the frozen reproduction in review/repro shows the failure at head)
**From review:** F70; frozen evidence in `review/repro/` (F70.recheck.repro.tar.gz)

The `OPERATION` regex (`api.py:27`) marks a file as a client document when any line starts with `{` or with `query`, `mutation`, `subscription` or `fragment`. A valid schema with a brace on its own line, or a description line that starts with one of those words, is dropped from discovery and its breaks are never compared. A file is a client document only when it holds an operation or fragment definition and no type system definition; text inside description strings and comments never counts.

**RED:** With the real graphql-inspector 8.0.0, two schemas that drop a field, one with `type Query` and its `{` on separate lines, one with a `"""query the users"""` description line: the check is not applicable today; it must fail. A plain operation file is still left out.

**Acceptance criteria:**
- [ ] `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_api.py -q -p no:cacheprovider`
- [ ] `make guard-check`, `make guard-test` and `make scripts-test` exit 0

### rubric-runtime-core-rv-30: The docs index names rubric's operations and folder

**Skill:** fullstack-dev-skills:code-documenter
**Docs:** docs/README.md
**Depends on:** None
**Type:** stand-in
**RED files:** none
**Proved:** not applicable (stand-in)
**From review:** F72; frozen evidence in `review/repro/` (rollup row F72 (read evidence))

`docs/README.md:40-42` says the API reference covers the guard's 34 subcommands (OP-001 to OP-034) and the data model only `.git/ticket-guard/`. `api-reference.md` also lists rubric's OP-035 to OP-041, and `data-model.md` covers `<git-dir>/rubric/blocked/`. Update the two index lines to match the linked docs.

**RED:** Stand-in check, failing before: `grep -q 'OP-041' docs/README.md && grep -q 'rubric/blocked' docs/README.md`.

**Acceptance criteria:**
- [ ] The stand-in check above exits 0.
- [ ] `uv run -q --no-project --python ">=3.11" plugin/runtime/rubric.pyz docs-check` exits 0.
- [ ] `make guard-check`, `make guard-test` and `make scripts-test` exit 0

### rubric-runtime-core-rv-31: Every listed `rubric.apiSchemas` glob is compared, or refused

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:api-designer
**Docs:** docs/operations/configuration.md (`rubric.apiSchemas`)
**Depends on:** None
**Type:** test
**RED files:** `runtime/tests/test_rubric_api.py`
**Proved:** not run (fix round: the frozen reproduction in review/repro shows the failure at head)
**From review:** F84; frozen evidence in `review/repro/` (F84.repro.py.txt)

A glob in `rubric.apiSchemas` that does not end in `.graphql` (`api/*.yaml`, `graph/**`) is classed by suffix, never expanded, and looked up as a literal file at the base, so it is reported "(added, not compared)" and passes with no tool run. Every listed glob must either be expanded at the base and at HEAD and compared per member (OpenAPI files and buf modules as rv-24 did for GraphQL), or be refused as a configuration error that leaves the check not measured. It must never pass without a tool run.

**RED:** With the real oasdiff 1.42.0 and `rubric.apiSchemas: ["api/*.yaml"]`: deleting `api/one.yaml` passes today; it must fail or be not measured. Removing a path from `api/one.yaml` passes today; it must fail. `["graph/**"]` with `graph/b.graphql` deleted passes today; it must not pass.

**Acceptance criteria:**
- [ ] `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_api.py -q -p no:cacheprovider`
- [ ] No listed glob yields `passed` with "no tool ran"; a plain listed path and a `.graphql` glob behave as before.
- [ ] `make guard-check`, `make guard-test` and `make scripts-test` exit 0

### rubric-runtime-core-rv-32: No gating tool reads an ignore or config file the branch controls

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:security-reviewer
**Docs:** docs/security/security.md (rubric suppressions, Known limits), docs/architecture/external-integrations.md (gitleaks, semgrep, jscpd, osv-scanner rows)
**Depends on:** None
**Type:** test
**RED files:** `runtime/tests/test_rubric_branch_files.py`
**Proved:** not run (fix round: the frozen reproductions in review/repro show the failure at head)
**From review:** F85, F86, F87, F90 (owner ruling 2026-12-09: one shared fix for the class); frozen evidence in `review/repro/` (F85.repro.py.txt, F86.repro.py.txt, F87.repro.py.txt, F90.repro.py.txt, F90.cli.repro.py.txt)

Earlier rounds closed this class one tool at a time (gitleaks, semgrep's static run, osv-scanner), and each recheck found the next tool. Close it once: every gating check that runs a tool in a HEAD worktree prepares that worktree through one shared step, so the ignore and config files the tool reads are the merge base's: `.gitignore` files removed (directories named `.gitignore` included, without raising), `.gitleaksignore` and `.gitleaks.toml` with any relative `[extend] path` target taken from the base, `.semgrepignore`, `osv-scanner.toml`, `.jscpd.json` and other jscpd config files; and every semgrep run passes `--disable-nosem`. The test file holds one parametrized case per gating check and suppression route, so a new tool or route is one more row.

**RED:** With the real tools: a branch that adds a banned cross-layer import with `# nosemgrep` or a `.semgrepignore` entry passes layer-rules today (F85); a branch that allowlists its new secret in the file the base `.gitleaks.toml` extends passes the secrets check today (F86); a branch that adds a clone plus a `.gitignore` line or a `.jscpd.json` ignore passes duplication today (F87); a branch that tracks `sub/.gitignore/keep.txt` leaves dependencies not measured today (F90). Each must fail (F90: measured, and failed when it adds a vulnerability).

**Acceptance criteria:**
- [ ] `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_branch_files.py tests/test_rubric_security.py tests/test_rubric_lint.py tests/test_rubric_structure.py -q -p no:cacheprovider`
- [ ] Each gating tool run goes through the one shared preparation step; suppressions already in the base still apply (rv-6 and rv-27 cases pass).
- [ ] `make guard-check`, `make guard-test` and `make scripts-test` exit 0

### rubric-runtime-core-rv-33: A changed code file the coverage report cannot match is never passed

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** docs/operations/configuration.md (`rubric.coverageReport`), docs/architecture/external-integrations.md (diff-cover row)
**Depends on:** None
**Type:** test
**RED files:** `runtime/tests/test_rubric_coverage.py`
**Proved:** not run (fix round: the frozen reproduction in review/repro shows the failure at head)
**From review:** F88; frozen evidence in `review/repro/` (F88.repro.py.txt)

rv-23 made a report that matches no changed code file not measured, but a changed code file the report does not cover is still dropped whenever another changed file matches. Compare the changed code files with the files diff-cover reported; when any is missing, the check is not measured and names each unmatched file, never passed.

**RED:** With the real diff-cover 12.0.0 and `--cov=src`: a branch that changes covered `src/app.py` and uncovered `scripts/tool.py` passes today; it must be not measured, naming `scripts/tool.py`.

**Acceptance criteria:**
- [ ] `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_coverage.py -q -p no:cacheprovider`
- [ ] rv-23's cases still pass.
- [ ] `make guard-check`, `make guard-test` and `make scripts-test` exit 0

### rubric-runtime-core-rv-34: Gating checks read guard.testPatterns, docsRoot and specsRoot at HEAD

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** docs/operations/configuration.md (which keys rubric reads at HEAD), docs/security/security.md (Known limits: guard state is ordinary files)
**Depends on:** None
**Type:** test
**RED files:** `runtime/tests/test_rubric_red.py`, `runtime/tests/test_rubric_docs_check.py`
**Proved:** not run (fix round: the frozen reproduction in review/repro shows the failure at head)
**From review:** F89; frozen evidence in `review/repro/` (F89.repro.py.txt)

rv-5 and rv-25 moved `rubric.*` and `setup` to HEAD, but the red check reads `guard.testPatterns` and docs-check reads `docsRoot` and `specsRoot` from the uncommitted working tree. Read those three as committed at HEAD in rubric's gates. Docs-check keeps reading doc text from the tree, and the guard's own reads stay as documented.

**RED:** An uncommitted `"guard": {"testPatterns": ["*"]}` makes the red overlay copy `src/app.py` onto the parent today; it must copy only the tests HEAD's patterns name. An uncommitted `"docsRoot": "empty-dir"` turns a committed docs problem into a pass today; it must still report it.

**Acceptance criteria:**
- [ ] `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_red.py tests/test_rubric_docs_check.py -q -p no:cacheprovider`
- [ ] The guard's own commands still read the working-tree config.
- [ ] `make guard-check`, `make guard-test` and `make scripts-test` exit 0

### rubric-runtime-core-rv-35: The shared preparation step never writes through a symlink or crashes on a type clash

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:security-reviewer
**Docs:** docs/security/security.md (rubric suppressions), docs/architecture/external-integrations.md (the shared-step paragraph)
**Depends on:** None
**Type:** test
**RED files:** `runtime/tests/test_rubric_branch_files.py`
**Proved:** not run (fix round: the frozen reproductions in review/repro show the failure at head)
**From review:** F96, F97; frozen evidence in `review/repro/` (F96.repro.py.txt, F97.repro.sh.txt)

`gitutil.prepare` puts the base's ignore and config files back with `_put`, which follows a parent folder the branch turned into a symlink, and raises when HEAD has a folder where the base has a file or a file where the base has a folder. Keep every write and delete of the step on real paths inside the worktree. When HEAD has a symlink, a file or a folder in the way of a base copy or its parent folder, leave that path as HEAD has it and skip the copy: the base suppression was for a folder that no longer exists, and replacing the branch's file would take it out of the scan. The check still runs.

**RED:** With the real tools: a base `gen/.semgrepignore` of `*` and a branch symlink `gen -> src` beside a new `eval` in `src/app.py` passes static-security today; it must fail. A branch symlink to a folder outside the repository makes the step write there today; it must not. A tracked folder `.gitleaksignore/` over a base file, or a file `sub` over a base `sub/.semgrepignore`, makes every prepared gate not measured today; each must be measured.

**Acceptance criteria:**
- [ ] `cd runtime && uv run --no-project --with pytest python -m pytest tests/test_rubric_branch_files.py -q -p no:cacheprovider`
- [ ] No write or delete of the preparation step lands outside the worktree or through a symlink; the rv-32 rows still pass.
- [ ] `make guard-check`, `make guard-test` and `make scripts-test` exit 0

### rubric-runtime-core-rv-36: The API gate compares HEAD under the base's tool config

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:security-reviewer
**Docs:** docs/architecture/external-integrations.md (oasdiff, buf and graphql-inspector rows), docs/security/security.md (rubric suppressions), docs/operations/configuration.md (`rubric.apiSchemas`)
**Depends on:** None
**Type:** test
**RED files:** `runtime/tests/test_rubric_api.py`
**Proved:** not run (fix round: the frozen reproduction in review/repro shows the failure at head)
**From review:** F100, F101; frozen evidence in `review/repro/` (F100.repro.py.txt)

The API gate runs buf, oasdiff and graphql-inspector in the owner's working tree, so it compares uncommitted files (F101), and the tools take their rules from the branch: buf from the input module's `buf.yaml`, oasdiff from `.oasdiff.*` in its working folder (F100). Run the head side against the committed tree at HEAD, through the shared preparation step, and give each tool the merge base's rule config: buf's breaking rules from the base's `buf.yaml`, oasdiff's from the base's `.oasdiff.*` or none, never from an `OASDIFF_CONFIG` the environment sets.

**RED:** With the real buf 1.76.0 and oasdiff 1.42.0: a branch that adds `breaking: {ignore: [...]}` to its `buf.yaml` beside a deleted field passes today; it must fail. A branch `.oasdiff.yaml` with `err-ignore` or `severity-levels` beside a removed path passes today; it must fail. A committed removed path with an uncommitted revert in the working tree passes today; it must fail. Rules the base's `buf.yaml` already set still apply.

**Acceptance criteria:**
- [ ] `cd runtime && uv run --no-project --with pytest python -m pytest tests/test_rubric_api.py -q -p no:cacheprovider`
- [ ] Uncommitted changes never change the API result; rv-31's refusal and the plain-path and GraphQL cases behave as before.
- [ ] `make guard-check`, `make guard-test` and `make scripts-test` exit 0

### rubric-runtime-core-rv-37: The unmatched-file guard reads renames and non-ASCII names correctly

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** docs/architecture/external-integrations.md (diff-cover row), docs/operations/configuration.md (`rubric.coverageReport`)
**Depends on:** None
**Type:** test
**RED files:** `runtime/tests/test_rubric_coverage.py`
**Proved:** not run (fix round: the frozen reproductions in review/repro show the failure at head)
**From review:** F98; frozen evidence in `review/repro/` (F98.rename.repro.py.txt, F98.nonascii.repro.py.txt)

`coverage._unmatched` lists the files with added lines from `git diff --numstat --no-renames` without `-z`: a moved file counts as wholly added though diff-cover sees no added line in it, and a non-ASCII name comes back C-quoted and never matches the changed code files. Read the added lines the way diff-cover does (renames detected) and the names unquoted.

**RED:** With the real diff-cover 12.0.0: `git mv src/a.py src/b.py` with no edit, or with lines deleted only, is not measured today, naming `src/b.py`; it must pass. An uncovered `scripts/café.py` outside `--cov=src` passes today; it must be not measured, naming it.

**Acceptance criteria:**
- [ ] `cd runtime && uv run --no-project --with pytest python -m pytest tests/test_rubric_coverage.py -q -p no:cacheprovider`
- [ ] rv-33's cases still pass.
- [ ] `make guard-check`, `make guard-test` and `make scripts-test` exit 0

### rubric-runtime-core-rv-38: Coverage runs use the base's coverage config

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:security-reviewer
**Docs:** docs/operations/configuration.md (`rubric.coverageCommand`), docs/security/security.md (rubric suppressions, Known limits), docs/architecture/external-integrations.md
**Depends on:** rubric-runtime-core-rv-37
**Type:** test
**RED files:** `runtime/tests/test_rubric_coverage.py`
**Proved:** not run (fix round: the review's read-level verdict; no frozen reproduction)
**From review:** F102

The coverage runs use a plain worktree at HEAD, so coverage.py reads the branch's own `.coveragerc`, `setup.cfg`, `tox.ini` or `pyproject.toml` `[tool.coverage]` settings, and a branch that adds `omit` for old low-coverage files raises its overall rate. Run both coverage runs with the merge base's coverage.py settings, passed through `COVERAGE_RCFILE` as a file outside the repository, so the branch's coverage config never applies. Other coverage tools' config files (jest, nyc) stay a documented limit, listed under Known limits.

**RED:** With real coverage.py through `rubric.coverageCommand`: a branch that adds `omit = src/legacy/*` beside an uncovered change raises overall coverage and passes today; it must fail. A base `omit` still applies at both runs.

**Acceptance criteria:**
- [ ] `cd runtime && uv run --no-project --with pytest python -m pytest tests/test_rubric_coverage.py -q -p no:cacheprovider`
- [ ] rv-23, rv-33 and rv-37 cases still pass.
- [ ] `make guard-check`, `make guard-test` and `make scripts-test` exit 0

### rubric-runtime-core-rv-39: The base's coverage.py settings reach coverage.py whatever runner wraps it

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:security-reviewer
**Docs:** docs/operations/configuration.md (`rubric.coverageCommand`), docs/security/security.md (Known limits: add F105, a gitlink at `osv-scanner.toml` holds dependencies at not measured)
**Depends on:** None
**Type:** test
**RED files:** `runtime/tests/test_rubric_coverage.py`
**Proved:** not run (fix round: the frozen reproduction in review/repro shows the failure at head)
**From review:** F106; frozen evidence in `review/repro/` (F106.repro.sh.txt)

rv-38 hands the merge base's coverage.py settings to coverage.py only through `COVERAGE_RCFILE`. tox 4 does not pass that variable into its environments, so a coverage command run through tox reads the branch's own `.coveragerc`, `setup.cfg`, `tox.ini` or `pyproject.toml` again. Also write the base's settings into each coverage worktree as `.coveragerc`, which coverage.py reads before the other files whatever runner wraps it: the base's `.coveragerc` as it is, settings the base keeps in `setup.cfg` or `tox.ini` (`[coverage:...]` sections) or in `pyproject.toml` (`[tool.coverage...]` tables) converted to `.coveragerc` form, and an empty `.coveragerc` when the base has none. Keep `COVERAGE_RCFILE` as well. Use the shared preparation rules for the write: a symlink, file or folder the branch put at `.coveragerc` must not redirect it.

**RED:** With real tox 4 and coverage.py 7.6.10: a coverage command `tox -e cov` (the env unchanged from the base) and a branch that adds `.coveragerc` with `omit` beside an uncovered change passes overall-coverage today; it must fail. The same with the branch's omit in `pyproject.toml` `[tool.coverage.run]` must fail. A base `omit` kept in `pyproject.toml` still applies at both runs under tox.

**Acceptance criteria:**
- [ ] `cd runtime && uv run --no-project --with pytest python -m pytest tests/test_rubric_coverage.py -q -p no:cacheprovider`
- [ ] rv-23, rv-33, rv-37 and rv-38 cases still pass.
- [ ] `make guard-check`, `make guard-test` and `make scripts-test` exit 0

---

## Definition of done (owner, 2026-12-09)

The spec is done when rv-31 to rv-34 are Done, the next `spec:review` recheck marks their rows (F84 to F90) `fixed-verified`, and `guard rerun --spec rubric-runtime-core` passes. That recheck checks only those rows and the fixes' own changed lines. Anything else it finds is split off: `wontfix` with a follow-up in Proposed tracker changes and a line under Risks. No further fix round follows it.

Owner ruling at that recheck, 2026-12-09: it raised F96 and F100 (blocking) and F97, F98, F101 and F102 (warning); the owner chose to fix all six in one more round, rv-35 to rv-38, and accepted the rejections of F103 and F104. The spec is done when rv-35 to rv-38 are Done, the next recheck marks F96 to F98 and F100 to F102 `fixed-verified`, and `guard rerun --spec rubric-runtime-core` passes.

Owner rule for that recheck, 2026-12-10: it is the last round. Only a false pass in the lines rv-35 to rv-38 changed gets a fix ticket. Anything else it confirms is split off: `wontfix` with a follow-up in Proposed tracker changes, a line under Risks and, where it is a gap a branch can use, a Known limits entry in `docs/security/security.md`.

Owner ruling at that recheck, 2026-12-10: it raised F106 (blocking, a false pass in rv-38's lines), fixed as rv-39; F105 (a gitlink at `osv-scanner.toml` holds dependencies at not measured) split off as `wontfix`, with its Known limits entry written in rv-39; F107 and F108 rejected, F107's rejection accepted. The spec is done when rv-39 is Done, the next recheck marks F106 `fixed-verified` under the same last-round rule, and `guard rerun --spec rubric-runtime-core` passes.

Owner ruling at the fifth recheck, 2026-12-10: F106 is `fixed-verified` and the rerun passed. F109 (the branch's runner config names its own coverage settings) is split off as `wontfix` with a Known limits entry, a Risks line and Proposed tracker change 14. Advisory F110 (the base's coverage file picked by a byte marker) stays open and does not gate. No further fix round: the spec goes to `spec:complete`.

---

## Risks

| Risk | Likelihood | Impact | Covered by |
|------|------------|--------|------------|
| The branch's own runner config or test code points coverage.py at its own settings, so the coverage gate can pass falling coverage (F109, split off at the fifth recheck) | Medium | Medium | Known limits entry; the owner reads runner-config changes in the diff; Proposed tracker change 14 |
| A submodule gitlink named `osv-scanner.toml` holds dependencies at not measured (F105, split off at the fourth recheck) | Low | Medium | Overall result is flagged, never passed; Known limits entry; Proposed tracker change 13 |
| The core move (rrc-14) changes guard behaviour that v0.5.4 users rely on | Medium | High | rrc-14 is a refactor with no test edited; the full guard suite is the stand-in |
| Two archives from one source go stale independently | Medium | Medium | rrc-1: both built and checked in the same Make targets |
| `rubric block` resets the tree by default and loses work if a later edit drops the save or the apply check | Low | High | rrc-12 tests the save, the throwaway-index check and the refusal |
| Stub outputs differ from the real tools, so checks pass in tests and fail in use | High | Medium | Captured outputs from pinned real tools; a missing flag blocks with a question. Real-tool tests are skipped in CI, which installs none |
| `uvx --offline` and npx no-download make every never-fetched tool `not measured` on a fresh machine | High | Low | The install hint names the fetch command; row 33 accepts this |
| RED runs the full suite at each ticket's parent | High | Medium | Shortcut comment; reuse the cached head run |
| `ticket_guard` now depends on `rubric`, so `guard-removal` must delete only guard-state modules | Medium | Medium | rrc-14's grep keeps rubric free of guard-state imports; the boundary is one direction |
| `tally` has no home after `guard-removal` | Medium | Low | Proposed tracker change below |
| `spec-status` in rubric has no gate column until `rubric-review-flow` | High | Low | rrc-13 states it; plugin commands keep using `guard spec-status` until then |

---

## Proposed tracker changes

| # | Change | Plain example | Files | Duplicate check |
|---|--------|---------------|-------|-----------------|
| 1 | Add to `guard-removal`: decide where `tally` lives (two eval scorers import it) | `scripts/eval_spec_create_gate_run.py` imports `ticket_guard.tally` | runtime/ticket_guard/tally.py | Not in any rrc or gr ticket |
| 2 | Add to `rubric-review-flow`: give rubric's `spec-status` the new review result for its gate column, and pass `--test`, `--allow`, `--allow-break` from the plan | `rubric check --test T1=tests/test_x.py::test_y` | runtime/rubric/specstatus.py, the goal prompt | Not in rrf-1 to rrf-9 |
| 3 | Debt found: `metrics.py::report` runs tools with no timeout; the `runtime/` tree is never linted or type-checked | a hung tool hangs the run | runtime/ticket_guard/metrics.py, Makefile | None |
| 4 | Tamper scan reads prose in non-code test fixtures as test code: a `README.md` under `runtime/tests/fixtures/` whose text holds `it (` matches `TEST_CASE`, gets a `no-assertion` flag, and a goal run must block the ticket (found in rubric-runtime-core-rv-8) | the fixture line `beside it (stderr; stdout was empty)` flagged TS1 no-assertion | runtime/ticket_guard/boundary.py (`TEST_CASE`, the `no-assertion` branch of `scan`) | open issues searched for `tamper no-assertion`: none |
| 5 | Tighten how rubric groups GraphQL files into one schema: rubric-runtime-core-rv-3 treats every non-operation `.graphql` file in one folder as one schema, a rule the ticket did not state (owner asked to tighten it, 2026-12-08; option (a) chosen, ticket rubric-runtime-core-rv-21) | a schema split over `graph/types/` and `graph/query.graphql` is not measured; two unrelated schemas in `web/` are merged into one comparison | runtime/rubric/api.py (`_units`, `_graphql`, `discover`), docs/operations/configuration.md (`rubric.apiSchemas`) | open issues searched for `graphql schema`: none |
| 6 | Let the guard accept an owner-approved rewrite of frozen tests in goal mode (owner decision 2026-12-09, open question 4) | rv-22 must change test lines earlier tickets froze; in goal mode the hook denies the edit (`test_rubric_security.py:76`, frozen by rv-6) and ticket:complete blocks on `frozen-test-changed`, ignoring `--reason` | runtime/ticket_guard/hooks.py (`_frozen_by`, the PreToolUse deny), runtime/ticket_guard/boundary.py (`_frozen_flags`), plugin/commands/ticket/complete.md | open issues searched for `frozen goal amendment`: none |
| 7 | Make the goal stop condition accept a normal finish with blocked tickets | this run's stop hook rejected about twenty correct final reports: it demanded a `BLOCKED:` line for a single-ticket block, which `<stops>` reserves for spec-wide stops, and skill output for a human-voice pass that changed nothing | the `/goal` condition spec:create prints, references/specs/launch.md, the goal prompt template | open issues searched for `goal stop condition`: none |
| 8 | spec:create settles, before launch, a ticket step that conflicts with another acceptance criterion | rv-22 had to move tests onto the real tools and keep `make guard-test` green, but three cases (F8, F67, F71) fail on the real tools until later tickets fix them | plugin/commands/spec/create.md | open issues searched for `spec create conflict criteria`: none |
| 9 | A gitleaks or jscpd error is recorded as a gating failure, not as not measured (found in rubric-runtime-core-rv-22, on the real tools) | gitleaks 8.30.1 exits 1 and writes no report when the merge base's `.gitleaks.toml` is not valid TOML, and the secrets record reads "gitleaks found secrets; its report could not be read"; jscpd 5.4.3 exits 1 with no report on a baseline ref it cannot read, recorded as "new clones" | runtime/rubric/security.py (`_secrets`), runtime/rubric/structure.py (`_duplication`) | open issues searched for `gitleaks exit` and `jscpd report`, and the open specs for both reasons: none |
| 10 | Leave changed test files out of the changed-line coverage match (found in rubric-runtime-core-rv-33) | with `--cov=src`, a branch that changes `src/app.py` and `tests/test_app.py` is not measured, naming `tests/test_app.py`, because the report never covers test files; nearly every ticket branch adds tests | runtime/rubric/coverage.py (`_unmatched`), runtime/rubric/files.py (`test_matcher`) | open issues searched for `coverage test files`: none |
| 11 | The layer rules file and a local `rubric.semgrepConfig` file are read from the HEAD worktree, so the branch can edit the rules that gate it (found while reading for rubric-runtime-core-rv-32) | a branch that deletes the `domain-imports-web` rule from `layers.yml` and adds a banned import passes layer-rules | runtime/rubric/lint.py (`layers_check`), runtime/rubric/security.py (`_semgrep`) | open issues searched for `layerRules`: none; not in rv-32's file list |
| 12 | jscpd and lizard honour suppression comments the branch writes into code, with no flag to turn them off (found in rubric-runtime-core-rv-32) | a branch wraps a new clone in `jscpd:ignore-start` / `jscpd:ignore-end`, or puts `#lizard forgives` on a new CCN-21 function, and duplication or complexity passes | runtime/rubric/structure.py (`_duplication`, `complexity_check`) | open issues searched for `jscpd ignore` and `lizard forgives`: none; not in rv-32's file list, which names ignore and config files |
| 13 | `not_files` also reports a submodule gitlink (mode 160000) named `osv-scanner.toml`, so dependencies fails on it instead of being held at not measured (F105, split off at the fourth recheck) | a branch adds `git update-index --add --cacheinfo 160000,<sha>,osv-scanner.toml` beside a vulnerable lockfile; dependencies is not measured (osv-scanner exits 130) and the run is flagged | runtime/rubric/gitutil.py (`not_files`) | open issues searched for `osv-scanner gitlink`: none |
| 14 | Decide how far the coverage gate trusts branch runner config: flag a branch that changes `tox.ini`, the pytest sections of `pyproject.toml` or `setup.cfg`, `pytest.ini` or `conftest.py`, or run coverage under rubric's own command (F109, split off at the fifth recheck) | a branch adds `addopts = "--cov-config=ci.rc"` with `omit = src/legacy/*`; overall-coverage passes at 88.9% against 54.5% though real coverage fell | runtime/rubric/coverage.py (`_measure`) | open issues searched for `coverage config runner`: none |
| 15 | Read `specsRoot` as committed at HEAD in rubric's ticket-status and outside-plan checks, as rv-34 did for the red and docs gates (found by `spec:complete`'s docs verify) | an uncommitted `"specsRoot": "elsewhere"` makes `rubric check`'s gating ticket-status check read another plan | runtime/rubric/tickets.py (`status_check`), runtime/rubric/settings.py (`spec_dir`) | open issues searched for `specsRoot ticket-status`: none |
| 16 | Correct `plugin/README.md`'s "the plugin itself sends nothing anywhere" when a workflow command starts calling rubric, whose semgrep `p/default` and osv-scanner reach the network (found by `spec:complete`'s docs verify) | a user reads the README, runs a command that calls `rubric check`, and semgrep fetches rules from the registry | plugin/README.md | open issues searched for `plugin README network`: none |

---

## Open questions

| # | Ticket | Question | Asked by |
|---|--------|----------|----------|
| 1 | rrc-7 | rrc-7: may one osv-scanner run reach the network to capture its output (an online scan of the seeded lockfile, or --download-offline-databases once), or should the dependency check ship with a hand-written stub answer marked as not captured? Answered 2026-12-08: one online scan | rubric block |
| 2 | rubric-runtime-core-rv-3 | Which rule should group GraphQL files into one schema? (a) each `rubric.apiSchemas` entry may be a glob or folder naming one schema, with per-folder grouping kept only as the default (recommended); (b) files join one schema when one uses a type another defines; (c) both, (b) as the default. The run kept per-folder grouping, committed in rv-3. Answered 2026-12-08: (a), as rubric-runtime-core-rv-21 | owner, during the run |
| 3 | rubric-runtime-core-rv-15 | rv-15 must delete api.check's scratch folder, but the frozen rrc-8 assertion at runtime/tests/test_rubric_api.py:86 reads the base copy after the check returns. May that assertion change (for example, the oasdiff stub saves a copy of the file it was given and the test reads that), or should the API base copies stay until the process exits? | goal Answered 2026-12-08: yes, the stub saves a copy of the file it was given and the test reads that |
| 4 | rubric-runtime-core-rv-22 | rv-22 must change recorded lines in the rubric test files earlier tickets froze (every test taking the tools fixture). In goal mode the guard denies those edits and ticket:complete blocks on frozen-test-changed, ignoring --reason. Should rv-22 (and so rv-23 to rv-29, which depend on it) run in an attended session, where each amendment is approved and the flags are explained with --reason, or should the guard first gain a way to accept an owner-approved rewrite in goal mode? The blocked patch already holds scripts/install-rubric-tools.sh (all ten pins verified installing), the Makefile rubric-tools target and the validate.yml install step. | goal Answered 2026-12-09: change the guard first, so it can accept an owner-approved rewrite in goal mode (tracker change 6); rv-22 waits for it. Also answered: the F8, F67 and F71 cases, which fail on the real tools until rv-27, rv-23 and rv-26, are dropped from rv-22 and listed in its notes, and each fix ticket adds its case back as its real-tool RED test; conftest.py puts the pinned tools folder (`$RUBRIC_TOOLS`, default `~/.cache/rubric-tools/bin`) first on PATH, so direct pytest runs use the pins too |
| 5 | rubric-runtime-core-rv-23 | rv-23's fix is done and green, but the repo's ruff-format hook reflows one line of its frozen RED test (_cov_src's chained .replace calls), so GREEN refuses the commit. May the owner re-run rv-23 attended and approve that formatting amendment, or should the test be rewritten in ruff's format and RED recorded again? Answered 2026-12-09: re-run rv-23 attended and approve the formatting amendment | goal |
| 6 | rubric-runtime-core-rv-32 | rv-32 requires --disable-nosem on every semgrep run, but layer rules scan all of HEAD with no baseline, so the flag also stops nosemgrep comments the merge base already had from hiding a layer violation (against rv-6: base suppressions keep working), and the frozen rrc-10 assertion runtime/tests/test_rubric_lint.py:127 pins the layer-rules argv without it (test_rubric_security.py:151 pins the shown-only warnings argv the same way). Which should rv-32 do for layer rules: (a) run semgrep with --baseline-commit <base> plus --disable-nosem, so only violations new since the base count and base nosemgrep comments sit on baseline findings, amending lint.py:127; (b) pass --disable-nosem on the full HEAD scan and accept that base nosemgrep comments stop hiding layer violations, amending lint.py:127; or (c) keep layer rules as they are and close F85 by restoring the base .semgrepignore only? And may the goal run amend those frozen argv lines, or must rv-32 run attended? | goal Answered 2026-12-09: (a), layer rules run semgrep with `--baseline-commit <base>` and `--disable-nosem`, so only violations new since the base count; rv-32 runs attended, with the owner approving the rewrite of the frozen argv lines (`test_rubric_lint.py:127`, and `test_rubric_security.py:151` if the warnings run gets the flag) through `guard allow-rewrite` |
