# Plan checks implementation plan

**Spec:** plan-checks
**Status:** Approved 2026-12-07

## Summary

| Metric | Value |
|--------|-------|
| **Tickets** | 9 |
| **Branch** | `spec/plan-checks` |
| **Verification** | Per ticket: `verify` in `.claude/workflow-config.json` (everything except `scripts/test-eval-intake.sh`, about 50 seconds). Once at the end of the run: `make test` |

---

## Completion Status

| Ticket | Status | Completed Date | Notes |
|--------|--------|----------------|-------|
| 524 | Done | 2026-12-07 | RED `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_plan_check.py tests/test_intake_authorization.py -q -p no:cacheprovider -k "plan_check or sections or shipped_archive or ratchet or OP-032"` exit 1; GREEN `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_plan_check.py tests/test_intake_authorization.py -q -p no:cacheprovider -k "plan_check or sections or shipped_archive or ratchet or OP-032"` exit 0; tests sha256 164c7addf644 (4 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated README.md, WORKFLOW_COMMANDS.md, architecture/api-reference.md, security/authorization.md, system-description.md, workflow/spec-create.md; checked architecture/data-model.md (cites add_parser or status_rows only as the place subcommands are registered or the plan tables are read; plan-check changes neither claim and the doc states no operation count), architecture/external-integrations.md (listed only through a related: link; it states no operation or subcommand count and says nothing about plan checks or spec:create Step 6 (grep for 31, 27, subcommands, plan.py, spec:create]), architecture/file-tree.md (cites add_parser or status_rows only as the place subcommands are registered or the plan tables are read; plan-check changes neither claim and the doc states no operation count), domain/features.md (no statement in it became false: it names no operation count and none of its feature paragraphs describes plan parsing; it has no row for plan checks, recorded as a proposed tracker change), domain/glossary.md (cites add_parser or status_rows only as the place subcommands are registered or the plan tables are read; plan-check changes neither claim and the doc states no operation count), domain/user-model.md (listed only through a related: link; it states no operation or subcommand count and says nothing about plan checks or spec:create Step 6 (grep for 31, 27, subcommands, plan.py, spec:create]), flows/user-flow.md (listed only through a related: link; it states no operation or subcommand count and says nothing about plan checks or spec:create Step 6 (grep for 31, 27, subcommands, plan.py, spec:create]), operations/analytics-events.md (listed only through a related: link; it states no operation or subcommand count and says nothing about plan checks or spec:create Step 6 (grep for 31, 27, subcommands, plan.py, spec:create]), operations/configuration.md (listed only through a related: link; it states no operation or subcommand count and says nothing about plan checks or spec:create Step 6 (grep for 31, 27, subcommands, plan.py, spec:create]), security/security.md (listed only through a related: link; it states no operation or subcommand count and says nothing about plan checks or spec:create Step 6 (grep for 31, 27, subcommands, plan.py, spec:create]) |
| 526 | Done | 2026-12-07 | RED `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_plan_check.py -q -p no:cacheprovider -k "red_file"` exit 1; GREEN `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_plan_check.py -q -p no:cacheprovider -k "red_file"` exit 0; tests sha256 4bd76438de18 (3 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated architecture/api-reference.md, workflow/spec-create.md; checked architecture/data-model.md (listed through a related: link only; says nothing about the lines a plan section carries), domain/features.md (listed through a related: link only; says nothing about the lines a plan section carries), domain/user-model.md (listed through a related: link only; says nothing about the lines a plan section carries), flows/user-flow.md (listed through a related: link only; says nothing about the lines a plan section carries), security/authorization.md (listed through a related: link only; says nothing about the lines a plan section carries), security/security.md (listed through a related: link only; says nothing about the lines a plan section carries), system-description.md (listed through a related: link only; says nothing about the lines a plan section carries) |
| 525 | Done | 2026-12-07 | RED `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_plan_check.py -q -p no:cacheprovider -k "depends or position or not_a_ticket or cycle or disagrees or done_ticket or too_few_cells"` exit 1; GREEN `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_plan_check.py -q -p no:cacheprovider -k "depends or position or not_a_ticket or cycle or disagrees or done_ticket or too_few_cells"` exit 0; tests sha256 8574f3a5473d (2 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated architecture/api-reference.md; checked architecture/data-model.md (says nothing about execution order or dependency checks; status_rows is unchanged), domain/features.md (says nothing about execution order or dependency checks; status_rows is unchanged), domain/glossary.md (says nothing about execution order or dependency checks; status_rows is unchanged), domain/user-model.md (says nothing about execution order or dependency checks; status_rows is unchanged), flows/user-flow.md (says nothing about execution order or dependency checks; status_rows is unchanged), security/authorization.md (says nothing about execution order or dependency checks; status_rows is unchanged), security/security.md (says nothing about execution order or dependency checks; status_rows is unchanged), system-description.md (says nothing about execution order or dependency checks; status_rows is unchanged); deviation: a missing skills folder is a problem line, not a GuardError, so the dependency checks still report when run from source |
| 527 | Done | 2026-12-07 | RED `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_plan_check.py tests/test_guard_batches.py -q -p no:cacheprovider -k "plan_check or kickoff or launch_reference"` exit 1; GREEN `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_plan_check.py tests/test_guard_batches.py -q -p no:cacheprovider -k "plan_check or kickoff or launch_reference"` exit 0; tests sha256 af8bd312eae5 (2 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated GOAL_RUNS.md, architecture/api-reference.md; checked architecture/data-model.md (says nothing about the goal prompt check or the batch kickoff wording; its kickoff and status_rows citations still resolve), domain/features.md (says nothing about the goal prompt check or the batch kickoff wording; its kickoff and status_rows citations still resolve), domain/glossary.md (says nothing about the goal prompt check or the batch kickoff wording; its kickoff and status_rows citations still resolve), domain/user-model.md (says nothing about the goal prompt check or the batch kickoff wording; its kickoff and status_rows citations still resolve), flows/user-flow.md (says nothing about the goal prompt check or the batch kickoff wording; its kickoff and status_rows citations still resolve), security/authorization.md (says nothing about the goal prompt check or the batch kickoff wording; its kickoff and status_rows citations still resolve), security/security.md (says nothing about the goal prompt check or the batch kickoff wording; its kickoff and status_rows citations still resolve), system-description.md (says nothing about the goal prompt check or the batch kickoff wording; its kickoff and status_rows citations still resolve) |
| 531 | Done | 2026-12-07 | RED `sh -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_batches.py -q -p no:cacheprovider -k "launch"` exit 1; GREEN `sh -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_batches.py -q -p no:cacheprovider -k "launch"` exit 0; tests sha256 ae306c8752e3 (3 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated GOAL_RUNS.md, README.md, WORKFLOW_COMMANDS.md, architecture/api-reference.md, domain/features.md, domain/glossary.md, operations/configuration.md, security/authorization.md, security/security.md, system-description.md, workflow/spec-create.md; checked architecture/data-model.md (its one cli.py::add_parser citation is about the marker mode choices, which guard launch does not touch), architecture/external-integrations.md (run_batches still holds the claude call and its --claude default; guard launch prints a command and starts no program), architecture/file-tree.md (the row on one module per concern wired in cli.py::add_parser still holds; launch lives in the existing batches.py), domain/user-model.md (it names operations only in the marker state table (OP-001, OP-003, OP-006, OP-027 to OP-030]; guard launch reads no marker and is in none of them), flows/user-flow.md (it covers the docs site only and points to features.md and api-reference.md for the guard's commands; it states nothing about them itself), intake-findings.md (it cites cli.py::run for unreadable guard state and batches.py::DENY for the deny list; guard launch changes neither), operations/analytics-events.md (it says nothing about guard commands, launch commands or operation counts); deviation: in `plugin/references/specs/launch.md` only the sentence on `spec:create` was reworded, because the other line the section names is inside the fenced example, which the planning decision keeps as it is; counts are 34 operations and 30 subcommands, `-k launch` 9 passed, whole file 67, `test-command-rules.sh` 268 |
| 532 | Done | 2026-12-07 | RED `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_hooks.py -q -p no:cacheprovider -k "only_the_tickets_test or unrelated or not_checked or changed_into or maps_to_no_file"` exit 1; GREEN `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_hooks.py -q -p no:cacheprovider -k "only_the_tickets_test or unrelated or not_checked or changed_into or maps_to_no_file"` exit 0; tests sha256 3abfb293aad4 (1 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated GOAL_RUNS.md, architecture/api-reference.md, architecture/data-model.md, domain/features.md, domain/glossary.md, security/authorization.md, workflow/ticket-execute.md; checked domain/user-model.md (its statements on RED still hold: the name-match rule F-007 describes is unchanged and the new refusal only adds to it), flows/user-flow.md (its statements on RED still hold: the name-match rule F-007 describes is unchanged and the new refusal only adds to it), intake-findings.md (its statements on RED still hold: the name-match rule F-007 describes is unchanged and the new refusal only adds to it), security/security.md (its statements on RED still hold: the name-match rule F-007 describes is unchanged and the new refusal only adds to it), system-description.md (its statements on RED still hold: the name-match rule F-007 describes is unchanged and the new refusal only adds to it); deviation: the plan's two pytest.skip("needs sh") guards were left out of the tests, because the tamper scan flags an added skip and a goal run cannot give a reason; the tests need sh |
| 528 | Done | 2026-12-07 | RED `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_test_files.py -q -p no:cacheprovider` exit 1; GREEN `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_test_files.py -q -p no:cacheprovider` exit 0; tests sha256 971d2d83288f (3 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated README.md, TRACKER_SETUP.md, architecture/api-reference.md, architecture/data-model.md, domain/features.md, operations/configuration.md, security/authorization.md, system-description.md, workflow/spec-create.md; checked architecture/external-integrations.md (says nothing about listing test files or writing guard.testPatterns; its statement on settings.py::load still holds), architecture/file-tree.md (says nothing about listing test files or writing guard.testPatterns; its statement on settings.py::load still holds), domain/glossary.md (says nothing about listing test files or writing guard.testPatterns; its statement on settings.py::load still holds), domain/user-model.md (says nothing about listing test files or writing guard.testPatterns; its statement on settings.py::load still holds), flows/user-flow.md (says nothing about listing test files or writing guard.testPatterns; its statement on settings.py::load still holds), operations/analytics-events.md (says nothing about listing test files or writing guard.testPatterns; its statement on settings.py::load still holds), security/security.md (says nothing about listing test files or writing guard.testPatterns; its statement on settings.py::load still holds); deviation: counts are 33 operations and 29 subcommands, not the planned 34 and 30, because 531 is Blocked; test-files keeps OP-034 (assumptions R1) |
| 529 | Done | 2026-12-07 | RED `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_boundary.py tests/test_intake_features.py -q -p no:cacheprovider -k "duration or seconds or longer_than or documented_defaults"` exit 1; GREEN `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_boundary.py tests/test_intake_features.py -q -p no:cacheprovider -k "duration or seconds or longer_than or documented_defaults"` exit 0; tests sha256 29887d7a5101 (3 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated TRACKER_SETUP.md, architecture/api-reference.md, architecture/data-model.md, operations/configuration.md, workflow/spec-create.md; checked architecture/external-integrations.md (its statements on execute, DEFAULTS and rerun still hold; it lists no run fields, config keys or rerun output that changed), architecture/file-tree.md (its statements on execute, DEFAULTS and rerun still hold; it lists no run fields, config keys or rerun output that changed), domain/features.md (its statements on execute, DEFAULTS and rerun still hold; it lists no run fields, config keys or rerun output that changed), domain/glossary.md (its statements on execute, DEFAULTS and rerun still hold; it lists no run fields, config keys or rerun output that changed), domain/user-model.md (its statements on execute, DEFAULTS and rerun still hold; it lists no run fields, config keys or rerun output that changed), flows/user-flow.md (its statements on execute, DEFAULTS and rerun still hold; it lists no run fields, config keys or rerun output that changed), intake-findings.md (its statements on execute, DEFAULTS and rerun still hold; it lists no run fields, config keys or rerun output that changed), security/authorization.md (its statements on execute, DEFAULTS and rerun still hold; it lists no run fields, config keys or rerun output that changed), security/security.md (its statements on execute, DEFAULTS and rerun still hold; it lists no run fields, config keys or rerun output that changed), system-description.md (its statements on execute, DEFAULTS and rerun still hold; it lists no run fields, config keys or rerun output that changed); wording per the planning decision: 'at least twice per ticket' in the warning, its test and TRACKER_SETUP.md |
| 530 | Done | 2026-12-07 | RED `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_plan_check.py -q -p no:cacheprovider -k "proved"` exit 1; GREEN `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_plan_check.py -q -p no:cacheprovider -k "proved"` exit 0; tests sha256 7a958ac83351 (3 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated WORKFLOW_COMMANDS.md, architecture/api-reference.md, workflow/spec-create.md; checked architecture/data-model.md (listed through a related: link only; says nothing about the lines a plan section carries or how spec:create plans tests), domain/features.md (listed through a related: link only; says nothing about the lines a plan section carries or how spec:create plans tests), domain/user-model.md (listed through a related: link only; says nothing about the lines a plan section carries or how spec:create plans tests), flows/user-flow.md (listed through a related: link only; says nothing about the lines a plan section carries or how spec:create plans tests), security/authorization.md (listed through a related: link only; says nothing about the lines a plan section carries or how spec:create plans tests), security/security.md (listed through a related: link only; says nothing about the lines a plan section carries or how spec:create plans tests), system-description.md (listed through a related: link only; says nothing about the lines a plan section carries or how spec:create plans tests); added a test for the planning decision that Proved: not run (<reason>) is accepted |
| plan-checks-rv-2 | Done | 2026-12-07 | RED `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_hooks.py tests/test_guard_boundary.py -q -p no:cacheprovider -k "not_checked or outside_the_folder or no_failed_tests_part"` exit 1; GREEN `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_hooks.py tests/test_guard_boundary.py -q -p no:cacheprovider -k "not_checked or outside_the_folder or no_failed_tests_part"` exit 0; tests sha256 20f3a9199236 (2 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated GOAL_RUNS.md, architecture/api-reference.md, architecture/data-model.md, domain/features.md, domain/glossary.md, security/authorization.md, workflow/ticket-execute.md; checked domain/user-model.md (listed as related only; it says nothing about RED, the failed-test check or the summary line), flows/user-flow.md (listed as related only; it says nothing about RED, the failed-test check or the summary line), intake-findings.md (F-007 cites runs.py::red for the test-link rule, which this ticket leaves as it is; the not-checked caveat belongs to the later unrelated-failure check), security/security.md (names boundary.py::summary only as a mechanism ticket:complete runs; the new summary part changes nothing it states), system-description.md (listed as related only; its one RED mention is the guard's component row, which still holds) |
| plan-checks-rv-3 | Done | 2026-12-08 | RED `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_plan_check.py -q -p no:cacheprovider` exit 1; GREEN `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_plan_check.py -q -p no:cacheprovider` exit 0; tests sha256 d441f347b691 (1 files); clean re-run exit 0; RED replay exit 1; tamper scan: TS1 frozen-test-changed runtime/tests/test_guard_plan_check.py (owner-approved plan: the fixture's Skill line named a real skill with no Docs line, so six of ticket 530's tests failed for a reason other than the defect each plants; the plan for rv-3 replaces it); docs: updated architecture/api-reference.md, workflow/spec-create.md; checked architecture/data-model.md (says nothing about which tickets plan-check selects or which statuses and types it accepts), domain/features.md (says nothing about which tickets plan-check selects or which statuses and types it accepts), domain/glossary.md (says nothing about which tickets plan-check selects or which statuses and types it accepts), domain/user-model.md (says nothing about which tickets plan-check selects or which statuses and types it accepts), flows/user-flow.md (says nothing about which tickets plan-check selects or which statuses and types it accepts), security/authorization.md (says nothing about which tickets plan-check selects or which statuses and types it accepts), security/security.md (says nothing about which tickets plan-check selects or which statuses and types it accepts), system-description.md (says nothing about which tickets plan-check selects or which statuses and types it accepts); deviation: executed attended in the planning session; the template's Type line is unchanged |
| plan-checks-rv-5 | Done | 2026-12-08 | RED `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_batches.py -q -p no:cacheprovider` exit 1; GREEN `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_batches.py -q -p no:cacheprovider` exit 0; tests sha256 a5de28fe93ee (2 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated GOAL_RUNS.md, architecture/api-reference.md, operations/configuration.md, security/security.md; checked architecture/data-model.md (does not describe which goal settings are refused or warned about), architecture/external-integrations.md (does not describe which goal settings are refused or warned about), architecture/file-tree.md (does not describe which goal settings are refused or warned about), domain/features.md (does not describe which goal settings are refused or warned about), domain/glossary.md (does not describe which goal settings are refused or warned about), domain/user-model.md (does not describe which goal settings are refused or warned about), flows/user-flow.md (does not describe which goal settings are refused or warned about), intake-findings.md (does not describe which goal settings are refused or warned about), security/authorization.md (does not describe which goal settings are refused or warned about), system-description.md (does not describe which goal settings are refused or warned about); deviation: executed attended in the planning session; a goal.batchSize that v0.5.4 read as a number is still accepted |
| plan-checks-rv-4 | Done | 2026-12-08 | RED `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_red_folder.py -q -p no:cacheprovider` exit 1; GREEN `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_red_folder.py -q -p no:cacheprovider` exit 0; tests sha256 03e97bb17cbe (1 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated architecture/api-reference.md; checked architecture/data-model.md (does not list the command shapes for which the failed-test check is skipped), domain/features.md (does not list the command shapes for which the failed-test check is skipped), domain/glossary.md (does not list the command shapes for which the failed-test check is skipped), domain/user-model.md (does not list the command shapes for which the failed-test check is skipped), flows/user-flow.md (does not list the command shapes for which the failed-test check is skipped), intake-findings.md (does not list the command shapes for which the failed-test check is skipped), security/authorization.md (does not list the command shapes for which the failed-test check is skipped), security/security.md (does not list the command shapes for which the failed-test check is skipped), system-description.md (does not list the command shapes for which the failed-test check is skipped); deviation: executed attended in the planning session |
| plan-checks-rv-6 | Done | 2026-12-08 | RED `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_red_recognised.py tests/test_guard_red_folder.py tests/test_guard_hooks.py tests/test_guard_boundary.py -q -p no:cacheprovider` exit 1; failed tests: not checked; GREEN `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_red_recognised.py tests/test_guard_red_folder.py tests/test_guard_hooks.py tests/test_guard_boundary.py -q -p no:cacheprovider` exit 0; tests sha256 e70d2ad55956 (4 files); clean re-run exit 0; RED replay exit 1; tamper scan: TS1 frozen-test-changed runtime/tests/test_guard_boundary.py (owner decision on 2026-12-08: the failed-test check runs only for a command it recognises; this test names the interpreter by path, so its expectation becomes not checked and it is renamed, with the lost case covered in test_guard_red_recognised.py); TS2 frozen-test-changed runtime/tests/test_guard_hooks.py (owner decision on 2026-12-08: the failed-test check runs only for a command it recognises; this test names the interpreter by path, so its expectation becomes not checked and it is renamed, with the lost case covered in test_guard_red_recognised.py); TS3 frozen-test-changed runtime/tests/test_guard_red_folder.py (owner decision on 2026-12-08: the failed-test check runs only for a command it recognises; this test names the interpreter by path, so its expectation becomes not checked and it is renamed, with the lost case covered in test_guard_red_recognised.py; the refusal helper it used is removed with it); docs: updated GOAL_RUNS.md, architecture/api-reference.md, architecture/data-model.md, domain/features.md, domain/glossary.md, security/authorization.md, security/security.md, workflow/ticket-execute.md; checked architecture/external-integrations.md (read every line that mentions RED or failed tests: it has none about which RED runs are checked), domain/user-model.md (read every line that mentions RED: it names RED evidence only in a list, with nothing about which runs are checked), flows/user-flow.md (read every line that mentions RED or failed tests: it has none about which RED runs are checked), operations/configuration.md (read every line that mentions RED or failed tests: it has none about which RED runs are checked), system-description.md (read every line that mentions RED: it names RED evidence only in a list, with nothing about which runs are checked); deviation: executed attended in the planning session |
| plan-checks-rv-7 | Done | 2026-12-08 | RED `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_red_recognised.py -q -p no:cacheprovider` exit 1; failed tests: not checked; GREEN `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_red_recognised.py -q -p no:cacheprovider` exit 0; tests sha256 40813f037cdf (1 files); clean re-run exit 0; RED replay exit 1; tamper scan: TS1 frozen-test-changed runtime/tests/test_guard_red_recognised.py (owner decision on 2026-12-08: a bare uv run or poetry run before a plain runner is recognised, so the two entries that listed them as not recognised are removed); docs: updated GOAL_RUNS.md, architecture/api-reference.md, security/authorization.md, security/security.md, workflow/ticket-execute.md; checked architecture/data-model.md (read its sentence on the check: it says a plain pytest or unittest command without listing the forms or naming uv run, so it stays true), architecture/external-integrations.md (read every line that mentions RED for rv-6: it has nothing about which RED commands are checked), domain/features.md (read its sentence on the check: it says a plain pytest or unittest command without listing the forms or naming uv run, so it stays true), domain/user-model.md (read every line that mentions RED for rv-6: it has nothing about which RED commands are checked), flows/user-flow.md (read every line that mentions RED for rv-6: it has nothing about which RED commands are checked), operations/configuration.md (read every line that mentions RED for rv-6: it has nothing about which RED commands are checked), system-description.md (read every line that mentions RED for rv-6: it has nothing about which RED commands are checked); deviation: planned and executed attended in the planning session, with no separate planner |
| plan-checks-rv-8 | Done | 2026-12-08 | RED `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_red_recognised.py -q -p no:cacheprovider` exit 1; failed tests: not checked; GREEN `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_red_recognised.py -q -p no:cacheprovider` exit 0; tests sha256 38a5a0880471 (1 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated architecture/api-reference.md; checked architecture/data-model.md (read its sentence on the check: it says plain pytest or unittest commands and names no characters, so it stays true), domain/features.md (read its sentence on the check: it says plain pytest or unittest commands and names no characters, so it stays true), domain/user-model.md (read every line that mentions RED for rv-6: it has nothing about which RED commands are checked), flows/user-flow.md (read every line that mentions RED for rv-6: it has nothing about which RED commands are checked), security/authorization.md (read its sentence on the check: it says plain pytest or unittest commands and names no characters, so it stays true), security/security.md (read its sentence on the check: it says plain pytest or unittest commands and names no characters, so it stays true), system-description.md (read every line that mentions RED for rv-6: it has nothing about which RED commands are checked); deviation: planned and executed attended in the planning session, with no separate planner; one wrong test case of the first RED was removed and RED recorded again before the fix |
| plan-checks-rv-9 | Done | 2026-12-07 | RED `grep -q 'guard.verifyWarnSeconds' docs/TRACKER_SETUP.md && grep -q 'guard.verifyWarnSeconds' plugin/references/adapters/operations.md && grep -q 'files.py::set_patterns.*the places a command decides on the mode' docs/security/authorization.md && grep -q 'except a RED refused before its command ran' docs/architecture/api-reference.md && grep -q 'Except for a .spec:create. brief' plugin/agents/test-writer.md` exit 1; GREEN `grep -q 'guard.verifyWarnSeconds' docs/TRACKER_SETUP.md && grep -q 'guard.verifyWarnSeconds' plugin/references/adapters/operations.md && grep -q 'files.py::set_patterns.*the places a command decides on the mode' docs/security/authorization.md && grep -q 'except a RED refused before its command ran' docs/architecture/api-reference.md && grep -q 'Except for a .spec:create. brief' plugin/agents/test-writer.md` exit 0; tests sha256 e3b0c44298fc (0 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated TRACKER_SETUP.md, architecture/api-reference.md, architecture/data-model.md, domain/user-model.md, security/authorization.md; checked domain/features.md (Read end to end by the independent reviewer: line 46 already says a goal run refuses an unverified RED and line 84 that --set is refused while a ticket runs in goal mode; it has no key table, lists no run record fields and says nothing on subagent briefs), domain/glossary.md (Its term rows were read in full: Mode (line 19] says only that the mode is attended or goal and stored in the marker, Evidence and RED define the terms without listing record fields, and it sends field lists to data-model.md; no row names config keys or subagent briefs), flows/user-flow.md (Read end to end by the independent reviewer: it covers the docs site only and sends the guard's commands to features.md and api-reference.md; no sentence on run records, the mode, config keys or briefs), security/security.md (Read end to end by the independent reviewer: its defense-layers table claims no complete list (its audit entry says it leaves mechanisms out], line 96 on settings read live holds for guard.verifyWarnSeconds, and nothing states run record fields or briefs), system-description.md (Read end to end by the independent reviewer: line 77 already says guard test-files --set is refused while a goal-mode ticket is open; it names the config file and no keys, and lists no run record fields); deviation: data-model.md and user-model.md updated on the docs reviewer's finding |
| plan-checks-rv-10 | Done | 2026-12-07 | RED `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_batches.py -q -p no:cacheprovider` exit 1; failed tests: not checked; GREEN `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_batches.py -q -p no:cacheprovider` exit 0; tests sha256 3a8f2b4f51b9 (1 files); clean re-run exit 0; RED replay exit 1; tamper scan: TS1 frozen-test-changed runtime/tests/test_guard_batches.py (owner ruled on 2026-12-07 that an empty goal.deny or goal.allow is accepted again as in v0.5.4, so these two cases moved to the new accepting test); docs: updated architecture/api-reference.md, operations/configuration.md, security/security.md; checked architecture/data-model.md (Its lines on the settings file (13, 65] name only guard.testPatterns; no line names goal.deny or goal.allow or says what values a goal setting takes. Read for every mention of goal settings, deny and allow lists, launch and batches), architecture/external-integrations.md (Read end to end by the independent reviewer: it names the claude CLI as a program the guard starts (lines 65, 110, 111] and has no sentence on the goal settings or a refused setting), architecture/file-tree.md (Read end to end by the independent reviewer: its only settings statement is line 124 on the default specsRoot), domain/features.md (Lines 75 and 78 say run-batches uses a fixed list of denied tools and that guard launch prints the flags run-batches passes; neither states what values goal.deny or goal.allow accept or when a setting is refused), domain/user-model.md (No line names a goal setting, a deny or allow list, guard launch or run-batches; the doc is about who the caller is, which this ticket does not change), flows/user-flow.md (It covers the docs site only and sends the guard's commands to features.md and api-reference.md, as the independent reviewer found reading it end to end for the previous ticket), security/authorization.md (The OP-033 and OP-034 rows and lines 167 to 168 name the built-in deny rules and the launch command; none states what values goal.deny or goal.allow accept, and the ticket adds no mode check), system-description.md (Read end to end by the independent reviewer: line 77 says the two commands refuse a broken goal setting and line 129 cites claude_args; neither lists accepted values, and an empty value is not a broken one); RED recorded twice, the second after the formatter the commit hook runs was applied to the new test |

The `red/<ticket>.md` notes this plan points to held each ticket's planned test code. They are not in the repository; the owner keeps them, and the tests themselves are in the test suites.

`ticket:complete` updates a row and commits it with the ticket, so the table holds no SHAs; `git log --grep "Ticket: <ID>"` finds the commit. Notes carry the evidence summary from `guard summary`. `guard block` writes Blocked rows and commits each one on its own.

---

## Execution Order

| # | Ticket | Summary | Risk | Dependencies |
|---|--------|---------|------|--------------|
| 1 | 524 | `guard plan-check`: required lines per section and skills that exist | High | None |
| 2 | 526 | Each section names its test files; a failing check outside the test patterns is refused | Medium | 524 |
| 3 | 525 | Order respects dependencies; no dependency outside the plan; no cycle | Medium | 524 |
| 4 | 527 | Goal prompt matches the plan; a batch treats out-of-batch checks as skipped | Medium | 524 |
| 5 | 531 | `guard launch` prints the launch command from the guard's own flags | Medium | 527 |
| 6 | 532 | `guard run red` refuses a run in which an unrelated test fails | High | None |
| 7 | 528 | `guard test-files` lists what the test patterns match; `spec:create` asks while they are unset | Medium | None |
| 8 | 529 | Every recorded run carries its duration; a slow `verify` gets a warning | Low | None |
| 9 | 530 | Each planning agent proves its test fails and then passes; `Proved:` line required | Medium | 524, 526 |
| 10 | plan-checks-rv-2 | `guard run red` never blames a file that did not run | Medium | None |
| 11 | plan-checks-rv-3 | `plan-check` checks every ticket the batch runner will run | Medium | None |
| 12 | plan-checks-rv-5 | A broken goal setting is refused, and an unusual one is shown before launch | Low | None |
| 13 | plan-checks-rv-4 | The failed-test check never trusts a folder it did not follow | Medium | None |
| 14 | plan-checks-rv-6 | The failed-test check runs only for a command it fully recognises | Medium | None |
| 15 | plan-checks-rv-7 | `uv run` and `poetry run` before a plain runner are recognised | Low | None |
| 16 | plan-checks-rv-8 | A recognised command holds only plain characters | Low | None |
| 17 | plan-checks-rv-9 | Four doc statements the owner ruled to correct at triage | Low | None |
| 18 | plan-checks-rv-10 | An empty goal.deny or goal.allow reads as unset again, as in v0.5.4 | Low | None |

One ticket at a time. Every ticket here changes guard source and rebuilds `plugin/runtime/guard.pyz` with `make guard`; the archive is a binary and conflicts if two tickets build it together. `guard` in every section means `uv run -q --no-project --python ">=3.11" plugin/runtime/guard.pyz`.

Ticket ids are GitHub issue numbers in `Jeffallan/claude-skills`, written without the `#` so they are safe on a command line.

Every section carries a `RED files:` line and a `Proved:` line. Tickets 526 and 530 make those lines part of the plan template; this plan already follows them. Each planner showed its tests failing before the change and passing with a throwaway implementation, in its own temporary worktree.

Three tickets add a guard command. In Execution Order they take OP-032 (`plan-check`, 524), OP-033 (`launch`, 531) and OP-034 (`test-files`, 528). Where a section's own text gives a different number, the number here wins.

---

## Tickets

### 524: guard plan-check: every plan section has its required lines and names skills that exist
**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** docs/architecture/api-reference.md, docs/security/authorization.md, docs/README.md, docs/system-description.md, docs/current-state.json (recompiled), plugin/skills/ticket-guard/references/hooks-and-commands.md, docs/workflow/spec-create.md, docs/WORKFLOW_COMMANDS.md
**Depends on:** none
**Type:** test

**Planning decisions (these outrank the text below and the ticket):**
- Operation id: `plan-check` is OP-032. The counts become 32 operations and 28 subcommands.
- Adding a guard subcommand breaks `runtime/tests/test_intake_authorization.py::test_route_ratchet_every_subcommand_has_an_operation_id` until the command has an operation id there. Add the row and raise the count in that file in this ticket.
- This ticket edits `docs/system-description.md`. In its one commit: set `verified:` and the `**Last updated:**` line to `git rev-parse --short HEAD` taken before the commit, run `guard docs-check`, then run `guard current-state` with the rebuilt archive and include `docs/current-state.json`. The first word of `guard current-state --check` must be `fresh`.
- The missing-line message is exactly `<id>: missing the <Label>: line`. Tickets 526 and 530 reuse it for `RED files` and `Proved`.
- `sections` must read `**RED:**` and `**RED files:**` as two labels; never match labels by prefix.
- A bare skill name with no plugin prefix only warns, as planned. Skill names are checked for Pending tickets only.
- `plan-check` is valid before a run starts. Once tickets finish, the goal prompt check that 527 adds reports them. Say so in the `spec:create` text and the api-reference entry.

In `runtime/ticket_guard/plan.py` add `sections(plan_file)`, `check(cwd, spec, skills_dir=None)` and `warnings(cwd, spec)`. `sections` reads `### <id>: <title>` headings under `## Tickets`, skips fenced lines, and maps each `**Label:** value` line; `Acceptance criteria` is the joined `- [ ]` lines after its label. `check` reuses `plan_path` and `status_rows`, looks only at rows whose status is `Pending`, and returns: `<id>: no section under ## Tickets`, `<id>: missing the <Label>: line` (Skill, Docs, Depends on, Type, RED, in that order), `<id>: missing acceptance criteria`, `<id>: Skill names <name>, which is not a folder of <skills dir>`. It raises `GuardError` with `<plan path> does not exist`, and with `no skills folder at <dir>; pass --skills-dir` only when a `fullstack-dev-skills:` name has to be looked up. `none` is allowed. The default folder is `Path(__file__).resolve().parents[3] / "skills"`. `warnings` returns `<id>: Skill names <name>, which is not a fullstack-dev-skills skill and was not checked`. In `cli.py` add `cmd_plan_check` (copy `cmd_docs_check`: warnings to stderr prefixed `warning: `, problems to stderr and exit 1, else `plan consistent`) and the parser entry `plan-check <spec> [--skills-dir DIR]`. Add `## Tickets` with complete T1 to T3 sections to `runtime/tests/conftest.py::PLAN`, and `"plan-check": "OP-032"`, the count 32 and one matrix row to `runtime/tests/test_intake_authorization.py`. In `plugin/commands/spec/create.md` Step 6 insert item 3 before the commit item (which becomes 4): "Run `guard plan-check <spec-name>`. It exits 1 and names each Pending ticket whose section lacks a required line or names a skill this plugin does not have. Fix the plan and run it again until it prints `plan consistent`. Never commit a plan that fails it."

Docs: `api-reference.md` line 27 (route listing sentence, 31 to 32), a table row `OP-032 | RPC | guard plan-check | app | runtime/ticket_guard/cli.py::cmd_plan_check | none | none` after line 75, a detail paragraph beside OP-031 (line 141), a pass note and `verified:`. `authorization.md` line 75 ("31 operations"), a matrix row after line 109 modelled on OP-031 (reads the plan, writes nothing), a pass note and `verified:`. `docs/README.md` line 42 ("31 subcommands and hooks, OP-001 to OP-031"). `docs/system-description.md` line 76 ("all 31 operations") and line 86 ("27 subcommands ... OP-001 to OP-031", becoming 28 and OP-032); move its `verified:` (line 3) and `**Last updated:**` (line 11), add a pass note, and run `guard current-state` in the same commit. `hooks-and-commands.md`: a row after "Docs check" (line 77). `docs/workflow/spec-create.md` step 8 (line 32). `docs/WORKFLOW_COMMANDS.md` `spec:create` item 4 (line 98).

**RED:** the 18 tests of `runtime/tests/test_guard_plan_check.py`, `test_route_ratchet_every_subcommand_has_an_operation_id` and the `OP-032-anonymous` matrix case, run with `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_plan_check.py tests/test_intake_authorization.py -q -p no:cacheprovider -k "plan_check or sections or shipped_archive or ratchet or OP-032"`; and two assertions in `bash scripts/test-command-rules.sh`
**RED files:** runtime/tests/test_guard_plan_check.py, runtime/tests/test_intake_authorization.py, runtime/tests/conftest.py, scripts/test-command-rules.sh
**Proved:** failed 20 of 20 before, passed 20 of 20 with a throwaway implementation (shell suite: 2 failed before, 241 passed after)
**Acceptance criteria:**
- [ ] A Pending section missing a required line, criteria or its whole section is named, and a complete plan prints `plan consistent`: the RED pytest command reports `20 passed`
- [ ] A skill missing from the skills folder exits 1 and another plugin's skill only warns: same command
- [ ] The archive finds the plugin's skills folder: `make guard && make guard-check`, then `uv run -q --no-project --python ">=3.11" plugin/runtime/guard.pyz plan-check current-state-and-drift` prints `plan consistent`
- [ ] `spec:create` runs the check before the plan commit: `bash scripts/test-command-rules.sh` ends `0 failed`
- [ ] The docs agree: `uv run -q --no-project --python ">=3.11" plugin/runtime/guard.pyz docs-check` and `... current-state --check` (first word `fresh`)
- [ ] No regression: `make guard-test`
- [ ] `make validate` exits 0

**RED test code**

**New file `runtime/tests/test_guard_plan_check.py`** (ruff-formatted, import order as ruff fixes it):

(Code block 1 is in `red/524.md` beside this plan. Read it when this ticket starts.)

**`runtime/tests/conftest.py::PLAN`**: insert between the Execution Order table's last row and `## Open questions`:

(Code block 2 is in `red/524.md` beside this plan. Read it when this ticket starts.)

then the same block for `### T2: Two` (`Build two.`, `test_two`, `Two works`) and `### T3: Three` (`Build three.`, `test_three`, `Three works`), each followed by one blank line. With only this fixture change the whole guard suite still passed: `453 passed`.

**`runtime/tests/test_intake_authorization.py`**: add `"plan-check": "OP-032",` after `"tally": "OP-031",`; change `== 31` to `== 32` in `test_route_ratchet_every_subcommand_has_an_operation_id`; add after the `OP-021-anonymous` row of `MATRIX`:

```python
    ("OP-032-anonymous", ["plan-check", "demo"], 0, "plan consistent", lambda r: True),
```

**`scripts/test-command-rules.sh`**: insert after the line that tests `spec:create's Setup list starts on its own line` (line 191):

```bash
# #524: spec:create checks the plan before it commits it
plan_step=$(sed -n '/^## Step 6: Goal prompt and commit$/,/^## Step 7/p' "$CMD/spec/create.md")
check_line=$(printf '%s\n' "$plan_step" | grep -nF 'Run `guard plan-check <spec-name>`' | head -1 | cut -d: -f1 || true)
commit_line=$(printf '%s\n' "$plan_step" | grep -nF 'docs(<spec-name>): plan the spec' | head -1 | cut -d: -f1 || true)
if [ -n "$check_line" ] && [ -n "$commit_line" ] && [ "$check_line" -lt "$commit_line" ]; then pass "spec:create runs guard plan-check before the plan commit"; else fail "spec:create runs guard plan-check before the plan commit"; fi
if printf '%s\n' "$plan_step" | grep -qF "Never commit a plan that fails it"; then pass "spec:create refuses to commit a plan that fails plan-check"; else fail "spec:create refuses to commit a plan that fails plan-check"; fi
```

**RED evidence (tests only, no implementation)**

```
12x  AssertionError: assert 2 == 1
 5x  assert 2 == 0
     assert (None is not None)                                  (sections)
     assert (2, '', "usag...', 'hook')\n") == (1, '', 'T2: ...gin/skills\n')   (shipped archive)
     At index 20 diff: 'red-replay' != 'plan-check'             (route ratchet)
20 failed, 39 deselected in 0.64s
```
Shell: `FAIL: spec:create runs guard plan-check before the plan commit`, `FAIL: spec:create refuses to commit a plan that fails plan-check`, `Results: 239 passed, 2 failed`.

**GREEN evidence (throwaway implementation, archive rebuilt)**

- RED command: `20 passed, 39 deselected in 0.48s`
- Whole new file: `18 passed in 0.38s`
- Whole guard suite: `472 passed in 33.96s`
- `make guard-check`: `plugin/runtime/guard.pyz is current`
- Shell after the `create.md` edit: both `PASS`, `Results: 241 passed, 0 failed`; `scripts/test-command-docs.sh` still `110 passed, 0 failed`
- Route listing prints 32 subcommands

**How the archive finds the skills folder**

Inside the zipapp `plan.__file__` is `<archive path>/ticket_guard/plan.py` (observed: `guard.pyz/ticket_guard/plan.py`, relative when the archive was named relatively). `Path(__file__).resolve().parents[3] / "skills"` therefore gives `plugin/skills`; `sys.argv[0]` is not needed. Run from source the same expression points outside the repo, which is why tests pass `--skills-dir`, and the folder is only required when a `fullstack-dev-skills:` name must be looked up.

Proof with the built archive, `uv run -q --no-project --python ">=3.11" plugin/runtime/guard.pyz plan-check current-state-and-drift`: prints `plan consistent`, exit 0. All ten of that plan's rows are Done, so that run alone checks nothing. With the ten rows temporarily set to Pending it still printed `plan consistent`, exit 0, so the real sections parse and all their skills (including `code-documenter` and `spec-miner`) resolve through the default folder. The negative case is the `shipped_archive` test, which gets `T2: Skill names fullstack-dev-skills:no-such-skill, which is not a folder of <repo>/plugin/skills` from the archive.

**Implementation notes (guidance only)**

- `sections`: one pass over lines; a line starting with three backticks toggles a fence; `## ` headings switch the Tickets region on and off; regexes `### ([^:\s]+):` and `\*\*([^*:]+):\*\*\s*(.*)`; checklist lines append to `Acceptance criteria` once that label was seen.
- A `_pending(cwd, spec)` helper shared by `check` and `warnings` held the missing-plan refusal.
- Skill names: split on commas, strip spaces and backticks, drop `none`.
- About 70 lines in `plan.py`, 15 in `cli.py`.

**Cannot be met as written, and risks**

- The prompt did not list `runtime/tests/test_intake_authorization.py`, but its route ratchet fails the suite the moment the subcommand exists. It must change in this ticket (shown above).
- Warnings needed a channel that the shared contract lacks, since `check` returns problems only. I added `plan.warnings(cwd, spec)`; 526, 525 and 527 are unaffected.
- A bare skill name with no prefix (`python-pro`) only warns, as the prompt specifies. That is likely a typo case the owner may prefer as an error.
- Skill names are checked for Pending tickets only, like the missing lines.
- The fence toggle misreads a four-backtick fence that holds a three-backtick one.
- The `shipped_archive` test and the OP-032 matrix row run `guard.pyz`, so they pass only after `make guard`.
- The prefix `fullstack-dev-skills:` is a constant, not read from `plugin.json`.
- The ticket's own "Checks to run" lists `make test`; per the brief it is left out of the acceptance criteria.
- Not done: the seven doc edits and the `guard current-state` recompile were located by line but not applied or run, so the `docs-check` and `current-state --check` criteria are unproven.

---

### 526: guard plan-check: every failing check lives in a file the guard treats as a test
**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** plugin/references/specs/templates/implementation-plan.md, plugin/commands/ticket/execute.md, plugin/commands/spec/create.md, docs/workflow/spec-create.md, docs/architecture/api-reference.md (the `plan-check` entry)
**Depends on:** 524
**Type:** test

**Planning decisions (these outrank the text below and the ticket):**
- This ticket makes `RED files` a required line, so it also adds a `**RED files:** tests/test_app.py` line to each section of `runtime/tests/conftest.py::PLAN` and a `RED files` entry to `T2_LINES` in the tests 524 wrote. Without that, 524's tests fail.
- Tighten `test_plan_check_names_the_pending_ticket_whose_red_files_line_is_missing` to the exact text `T1: missing the RED files: line`.
- A path wrapped in backticks on the `RED files` line is stripped of them before matching.

In `runtime/ticket_guard/plan.py`, add `"RED files"` to the required lines 524 defines for a Pending ticket, and add one check to `check`: build `is_test = files.test_matcher(cwd)` once (import `files` from `ticket_guard`; it already reads `guard.testPatterns` and falls back to the default convention, so write no pattern logic), then for each Pending ticket split its `RED files` value on commas and strip each entry. Each path that fails `is_test` gets `<id>: RED file <path> is not a test file under the guard's test patterns`. The value `none` on a ticket whose `Type` is `test` gets `<id>: a test ticket needs RED files`; `none` on `stand-in` or `refactor` is accepted. Never check that a path exists. Done and Blocked tickets are skipped. Rebuild the archive with `make guard`.

Text changes:
- `plugin/references/specs/templates/implementation-plan.md`: add `**RED files:** <repo paths, comma separated> | none` on the line directly under `**RED:**`. Add a Rules bullet containing the sentence "`none` is only for `stand-in` and `refactor` tickets."
- `plugin/commands/ticket/execute.md`: Step 2 item 4 becomes "The ticket section must name its acceptance criteria, its RED check, its `RED files:` line and its `Skill:` line." Step 4 item 1 opens "Write tests for the acceptance criteria in the files the ticket's `RED files:` line names, in the repo's test suite, where CI runs them."
- `plugin/commands/spec/create.md` (Step 6 paragraph): "a `Type:` and a RED line." becomes "a `Type:`, a RED line and a `RED files:` line (the test files that hold the failing check, or `none` for a stand-in or refactor ticket)."
- `docs/workflow/spec-create.md` step 6: "each with a `Skill:` line, a `Docs:` line, a type and a RED check." becomes "each with a `Skill:` line, a `Docs:` line, a type, a RED check and a `RED files:` line naming the test files that hold it."

**RED:** `test_plan_check_refuses_a_red_file_the_default_test_patterns_do_not_match`, `test_plan_check_matches_red_files_against_the_configured_test_patterns`, `test_plan_check_takes_none_for_red_files_on_stand_in_and_refactor_tickets_only`, `test_plan_check_names_the_pending_ticket_whose_red_files_line_is_missing`, run with `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_plan_check.py -q -p no:cacheprovider -k "red_file"`; plus four assertions in `bash scripts/test-command-rules.sh`
**RED files:** runtime/tests/test_guard_plan_check.py, scripts/test-command-rules.sh
**Proved:** failed 4 of 4 pytest and 4 of 4 shell assertions before, passed 4 of 4 and 4 of 4 with a throwaway implementation

**Acceptance criteria:**
- [ ] A RED file outside the guard's test patterns is named with its ticket, under default and configured patterns: `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_plan_check.py -q -p no:cacheprovider -k "red_file"`
- [ ] The whole plan-check file passes: `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_plan_check.py -q -p no:cacheprovider`
- [ ] The template, `ticket:execute` and `spec:create` carry the `RED files` line: `bash scripts/test-command-rules.sh`
- [ ] The shipped archive matches the source: `make guard && make guard-check`
- [ ] `make validate` reports 0 errors

**RED test code**

Append to `runtime/tests/test_guard_plan_check.py` (the file 524 creates; add `import json` at the top if 524 has not):

(Code block 1 is in `red/526.md` beside this plan. Read it when this ticket starts.)

Each test holds both the accepted and the refused case, so the exact-list assertion fails before the change and also catches over-refusal after it. The real case is covered twice: `scripts/test-command-rules.sh` is refused under defaults (test 1) and accepted under the repository's patterns (test 2, where the default-convention `tests/test_app.py` is refused instead).

Insert in `scripts/test-command-rules.sh` directly before the final `echo ""` / `echo "Results: ..."` lines:

```bash
echo "a plan names the test files that hold each ticket's RED check"
TPL="$REF/specs/templates/implementation-plan.md"
if grep -A1 -F -- '**RED:** <the failing test' "$TPL" | grep -qF -- '**RED files:** <repo paths, comma separated> | none'; then pass "the plan template has a RED files line directly under RED"; else fail "the plan template has a RED files line directly under RED"; fi
assert_contains "$TPL" "\`none\` is only for \`stand-in\` and \`refactor\` tickets" "the plan template keeps none for stand-in and refactor tickets"
assert_contains "$CMD/ticket/execute.md" "its \`RED files:\` line" "ticket:execute requires the RED files line and writes its tests there"
assert_contains "$CMD/spec/create.md" "a \`RED files:\` line" "spec:create writes a RED files line in each section"

```

**RED evidence**

With only a 524 stand-in in place:
```
E       AssertionError: assert 0 == 1      (x4, where 0 = main(['plan-check', 'demo']))
4 failed in 0.24s
```
```
  FAIL: the plan template has a RED files line directly under RED
  FAIL: the plan template keeps none for stand-in and refactor tickets (...)
  FAIL: ticket:execute requires the RED files line and writes its tests there (...)
  FAIL: spec:create writes a RED files line in each section (...)
Results: 239 passed, 4 failed
```

**GREEN evidence**

```
4 passed in 0.08s                      (same -k "red_file" command; the whole file is these 4 tests here, 4 passed)
Results: 243 passed, 0 failed          (bash scripts/test-command-rules.sh)
plugin/runtime/guard.pyz is current    (make guard, then make guard-check)
0 errors, 260 warnings, 3 skipped      (make validate)
Results: 110 passed, 0 failed          (bash scripts/test-command-docs.sh)
```
Full `runtime/tests`: 456 passed, 1 failed. The failure is `test_intake_authorization.py::test_route_ratchet_every_subcommand_has_an_operation_id`, caused by my stand-in `plan-check` subcommand, so it belongs to 524 (see risks).

**Implementation notes (guidance only)**

- Throwaway: `"RED files"` added to the required tuple; `is_test = files.test_matcher(cwd)` once in `check`; a ten-line helper returning the `none` problem or one problem per non-matching path. About 12 lines in `plan.py`, no change to `files.py` or `cli.py`.
- 524 supplies `sections`, `check`, `cmd_plan_check` and the parser wiring for real. My stand-in was about 40 lines: a `**Label:** value` regex per line under `### <id>:` headings, fences skipped, and a missing-line message `"<id>: missing <label> line"`.

**Cannot be met as written, and risks**

- 524's missing-line message text is unknown to me, so test 4 asserts only that the single problem starts with `T1:` and contains `RED files`. Tighten it to 524's exact text once that is fixed.
- 524's `sections` must read `**RED:**` and `**RED files:**` as two labels. A prefix match on `RED` would break this ticket.
- Tests 1 to 3 assert the full stderr list, so they assume a section with `Skill: none`, `Docs: none`, `Depends on: none` raises no problem in 524 (or 525 and 527). If 524 refuses `Skill: none`, adjust the `red_files_plan` helper.
- 524 must add `plan-check` to the route ratchet in `runtime/tests/test_intake_authorization.py`, or the full guard suite fails.
- Paths wrapped in backticks on the `RED files` line are not stripped and would be refused. The template shows bare paths; I did not add stripping or a test for it.
- I did not edit `docs/workflow/spec-create.md` in the throwaway and no assertion pins it; the sentence change is given above.
- The ticket text lists `make test` under checks to run; per the brief it is left out of acceptance criteria.
- Existing plans under `docs/specs/todo/` with Pending tickets will fail `plan-check` until they gain the line. Not checked which do.

---

### 525: guard plan-check: execution order respects the recorded dependencies
**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** none
**Depends on:** 524
**Type:** test

**Planning decisions (these outrank the text below and the ticket):**
- `runtime/tests/conftest.py::PLAN` must agree with itself once this check exists: each section's `Depends on:` line and the Execution Order table's Dependencies cell say the same thing. Fix the fixture in this ticket if they differ.
- A dependency value with prose in it is read as one id and reported as not in the plan. That strictness is intended.
- The check on the real plan (`plan-check current-state-and-drift`) is run for information. That spec's goal prompt lists tickets that are now Done, so after 527 lands the command reports them; do not treat that as a failure of this ticket.

In `runtime/ticket_guard/plan.py`, add `order_rows(path) -> list[dict[str, str]]`: the Execution Order rows in row position, each keyed by the table's header cells (`Ticket` is always cell 1, the `#` cell is never read). A row with fewer than two cells raises `GuardError(f"{path}: Execution Order row has no Ticket cell: {row text}")` where today `execution_order` raises a bare `IndexError`. `execution_order` becomes a one-liner over `order_rows` and keeps its fallback to the Completion Status rows; its only caller is `batches.py::run_batches`.

Add `dependency_problems(path, sections) -> list[str]` and call it from 524's `check`. Each section's `**Depends on:**` line is the source of truth, split on commas; `none`, `None`, `-` and an empty value mean no dependency. The check covers every ticket that has a `Depends on` line, whatever its status. Messages, exactly:
- `<id>: depends on <dep>, which runs later in the Execution Order` (skipped when `<dep>`'s Completion Status is `Done`)
- `<id>: depends on <dep>, which is not a ticket in this plan` (no order row, status row or section)
- `<id>: dependency cycle with <other>[, <other>]`, once per cycle, on its earliest ticket in the order
- `<id>: Execution Order says <x>, its section says <y>` when the two sets of ids differ; an empty side prints `none`, order within a cell is ignored

**RED:** the seven tests in `runtime/tests/test_guard_plan_check.py` listed below; `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_plan_check.py -q -p no:cacheprovider -k "depends or position or not_a_ticket or cycle or disagrees or done_ticket or too_few_cells"`
**RED files:** runtime/tests/test_guard_plan_check.py
**Proved:** failed 7 of 7 before, passed 7 of 7 with a throwaway implementation
**Acceptance criteria:**
- [ ] `plan-check` exits 1 and names both tickets for a ticket ordered before its dependency, by row position: the RED command above passes
- [ ] It exits 1 on a dependency that is not in the plan, on a cycle, and on a section that disagrees with the table: same command
- [ ] A dependency on a Done ticket is accepted, and a short Execution Order row raises `GuardError` naming the row: same command
- [ ] The real plan is clean: `uv run -q --no-project --python ">=3.11" plugin/runtime/guard.pyz plan-check current-state-and-drift` prints `plan consistent` (run before this spec's own plan changes anything there)
- [ ] `make guard` then `make guard-check` pass
- [ ] `make validate` passes

**RED test code**

Append to `runtime/tests/test_guard_plan_check.py` (524 creates the file). Add `import pytest` to the file's imports if 524 did not; `main` is imported at the top as in the other guard tests. If 524 already has a plan builder, reuse it in place of `ordered_plan`.

(Code block 1 is in `red/525.md` beside this plan. Read it when this ticket starts.)

The tests assert on single lines and filtered lines, never on the whole stderr or on `plan consistent`, so 524's own checks (required lines, skill names) cannot break them.

**RED evidence**
Run with my stand-in for 524 in place (`sections`, a `check` returning `[]`, `cmd_plan_check`, the parser entry) and no dependency check:
(Code block 2 is in `red/525.md` beside this plan. Read it when this ticket starts.)
The seventh fails because the bare `IndexError` escapes `pytest.raises(GuardError)`. That is the defect itself, not a collection or fixture error.

**GREEN evidence**
`7 passed in 0.13s` for the file (it holds only these seven, since 524's tests do not exist yet). All guard suites: `394 passed, 66 deselected` with `-k guard`. `uvx ruff check` on `runtime/ticket_guard` and the test file: `All checks passed!`. I did not run `make guard`, `make guard-check` or `make validate`.

**Real plan**
The throwaway `plan-check current-state-and-drift` printed `plan consistent`, exit 0. It read 10 sections, 10 `Depends on` lines and 10 order rows including `3a`; dependencies 508, 509, 510 and 513 all agree between sections and table. No disagreement exists in it. The `intake` and `workflow-rewrite` plans also print `plan consistent`, but vacuously: their sections carry no `**Depends on:**` lines.

**Implementation notes (guidance only)**
- `order_rows` zips the header cells from index 2 with each row's cells, so `Dependencies` is found by header name. A plan with no such column skips the disagreement check.
- `_deps(text)`: `[p.strip() for p in text.split(",") if p.strip().lower() not in ("", "none", "-")]`.
- `position` is the index in `order_rows`. A ticket or dependency with no order row is skipped by the "runs later" check.
- `_cycle(start, deps)` is an iterative depth-first walk returning the trail back to `start`. A `reported` set keeps each cycle to one line. A self-dependency prints `T1: dependency cycle with T1`.
- The throwaway added about 55 lines to `plan.py`.

**Cannot be met as written, and risks**
- A cycle always also prints a "runs later" line for one of its members. I left both lines; the test pins only the cycle line.
- A `Depends on` value with prose in it (`508 (schema 2)`) is read as one id and reported as not in the plan. The plan template says dependencies name ticket ids only, so I kept it strict.
- A ticket with no `Depends on` line is not compared with its table cell; 524 reports the missing line for Pending tickets only.
- The ticket lists `make test` under its checks. Per the brief it is left out of the acceptance criteria.
- The acceptance line that runs `plan-check` on the real plan can fail on 524's checks, not this ticket's, if that plan's Pending tickets ever lack lines. All ten are Done today.
- The stand-in for `sections`, `check`, `cmd_plan_check` and the parser entry was mine; 524 supplies them for real.

---

### 527: guard plan-check: the goal prompt names only tickets and conditions the run can meet
**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** plugin/references/specs/launch.md, plugin/references/specs/templates/goal-prompt.md, docs/GOAL_RUNS.md, docs/architecture/api-reference.md (the `plan-check` entry); check docs/domain/glossary.md, which cites `batches.py::kickoff`
**Depends on:** 524
**Type:** test

**Planning decisions (these outrank the text below and the ticket):**
- Owner decision 2026-12-07: one goal prompt serves every batch. A `(needs <id> Done)` mark is a problem only when the id is not a ticket in the plan. This replaces the ticket's second Done-when line.
- `plan-check` is run by `spec:create` before the run starts. After tickets finish it correctly reports them as listed and Done; nothing calls it mid-run.
- When the goal prompt's first line does not have the expected shape, print one problem, `goal-prompt: cannot read the ticket list on its first line`, in place of reporting every Pending ticket as omitted. Add a test for it.

Add `goal_prompt_problems(plan_file) -> list[str]` to `runtime/ticket_guard/plan.py` and append its result in `plan.py::check`. It reads `goal-prompt.md` beside the plan (`plan_file.with_name("goal-prompt.md")`) and returns `[]` when the file does not exist. Reuse `status_rows` for the plan's statuses. The ticket list is the first line's text between `: ` and `, in that order`, split on `, `; nothing after that phrase is read. Messages, exact: `goal-prompt: lists <id>, which the plan has as <status>` for a listed ticket whose status cell starts with `Done` or `Blocked` (`<status>` is the cell as written) or that has no row (`<status>` is `absent`); `goal-prompt: omits <id>, which the plan has as Pending`; `goal-prompt: a check needs <id> Done, and <id> is not a ticket in this plan` for each distinct `(needs <id> Done)` mark in the whole file whose id has no row. An id holding `<` or `>` is the template placeholder and is not a mark.

In `runtime/ticket_guard/batches.py::kickoff`, insert after `then stop. `: `A check marked as needing a ticket outside this batch counts as skipped, and your final message names it as skipped. ` Copy the same sentence into the next-batch line of `plugin/references/specs/launch.md` (line 24). In `plugin/references/specs/templates/goal-prompt.md`, line 14 (`<done_when>` item 2): extend "when it is Blocked, your final message names the command as skipped..." to also cover a ticket outside the batch a next-batch run was given; line 71 ("What never goes in", first bullet): say the one goal prompt serves every batch. `docs/GOAL_RUNS.md` line 12 (Next batch bullet): add one sentence on skipped checks. No change needed in `docs/domain/glossary.md` line 27 (still cites `batches.py::kickoff` correctly), `docs/architecture/api-reference.md` line 149, or `plugin/references/specs/unattended.md` (line 3 only mentions headless batches; it says nothing about checks). Then `make guard`.

**RED:** `test_plan_check_names_a_listed_ticket_the_plan_has_as_done_or_blocked` (2 cases), `test_plan_check_names_a_listed_ticket_the_plan_does_not_have`, `test_plan_check_names_a_pending_ticket_the_goal_prompt_omits`, `test_plan_check_names_a_needs_mark_for_a_ticket_outside_the_plan`, `test_kickoff_says_a_check_that_needs_a_ticket_outside_the_batch_counts_as_skipped`; guards that pass before and after: `test_plan_check_does_not_read_the_template_placeholder_as_a_needs_mark`, `test_plan_check_passes_a_plan_whose_goal_prompt_is_not_written_yet`, `test_the_launch_reference_quotes_the_next_batch_kickoff_the_guard_sends`. Command: `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_plan_check.py tests/test_guard_batches.py -q -p no:cacheprovider -k "plan_check or kickoff or launch_reference"`
**RED files:** runtime/tests/test_guard_plan_check.py, runtime/tests/test_guard_batches.py
**Proved:** failed 6 of 9 before (the other 3 are guards), passed 9 of 9 with a throwaway implementation
**Acceptance criteria:**
- [ ] Each goal prompt problem prints its exact message and exits 1: the RED command above passes
- [ ] The launch reference quotes the kickoff the guard sends: same command, `-k launch_reference`
- [ ] The archive is rebuilt: `make guard && make guard-check`
- [ ] Shell suites still pass: `CI=1 bash scripts/test-launch-command.sh` and `bash scripts/test-command-rules.sh`
- [ ] The repository's `verify` commands exit 0

**RED test code**

New tests in `runtime/tests/test_guard_plan_check.py` (524 creates the file; append these, merging the imports):

(Code block 1 is in `red/527.md` beside this plan. Read it when this ticket starts.)

In `runtime/tests/test_guard_batches.py`, directly after `test_kickoff_reserves_blocked_for_spec_wide_stops`:

(Code block 2 is in `red/527.md` beside this plan. Read it when this ticket starts.)

The tests filter stderr to `goal-prompt:` lines, so they hold whatever 524's own checks print for the fixture plan.

**RED evidence (with the 524 stand-in only)**

```
E       AssertionError: assert 0 == 1
E        +  where 0 = main(['plan-check', 'demo'])      (five times)
E       AssertionError: assert 'A check marked as needing a ticket outside this batch counts as skipped, and your final message names it as skipped.' in '/goal Every condition ...
6 failed, 4 passed, 56 deselected in 0.18s
```
The 4 passes are the three guards plus the existing `test_kickoff_reserves_blocked_for_spec_wide_stops`.

**GREEN evidence**

- Same command: `10 passed, 56 deselected in 0.13s`
- Both whole files: `66 passed in 1.03s` (9 in `test_guard_plan_check.py`, 57 in `test_guard_batches.py`)
- `CI=1 bash scripts/test-launch-command.sh`: `Results: 7 passed, 0 failed`
- `bash scripts/test-command-rules.sh`: `Results: 239 passed, 0 failed`

Nothing in those two shell suites or in `test_guard_batches.py` pins the full kickoff text. The existing kickoff test asserts three substrings, all kept. The fake claude's regex `tickets ([A-Z0-9, ]+?)\)` still matches first on `(tickets T1, T2)`. Before this ticket nothing tied `launch.md` to `kickoff`; the new launch-reference test does.

**Real plan and goal prompt**

`plan-check current-state-and-drift` at a2311df prints, exit 1:
```
goal-prompt: lists 505, which the plan has as Done
goal-prompt: lists 511, which the plan has as Done
```
Its second sentence (506, 507, ... Done before this run) and `(510 is Done)` were not read as list or mark; `(needs 505 Done)` passed because 505 has a row.

**Implementation notes (throwaway, guidance only)**

- Stand-in for 524: `check` returning `[]`, `cmd_plan_check`, and the `plan-check <spec> [--skills-dir]` parser. 524 supplies these for real.
- `LISTED = re.compile(r": (.+?), in that order")` searched on the first line only; `NEEDS = re.compile(r"\(needs ([^\s<>()]+) Done\)")` over the whole file, deduplicated with `dict.fromkeys`.
- About 25 lines in `plan.py`, one sentence in `kickoff`, one in `launch.md`.

**Cannot be met as written, and risks**

- The ticket's second bullet ("a mark names a ticket the goal prompt does not list") is replaced by the owner decision: only a mark naming a ticket absent from the plan is a problem.
- The check is true only before a run. Once tickets finish, the same goal prompt lists Done tickets and `plan-check` exits 1, as the real spec shows. Whoever calls it (spec:create, a pre-launch step) must not call it mid-run or after.
- A first line that does not match the shape yields an empty list, so every Pending ticket is reported as omitted; there is no separate "cannot read the first line" message.
- `Already done` rows (in `review.FINISHED`) are not flagged when listed; `plan.py` cannot import `review` or `batches` without a cycle. Statuses other than Pending, Done, Blocked are ignored on both sides.
- Ticket ids are split on `, `, so an id containing a comma would break.

---

### 531: guard launch: print the goal launch command instead of filling a template by hand
**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** `docs/architecture/api-reference.md` (line 27 count, new row after 75, new detail block after 148); `docs/security/authorization.md` (line 75 count, new row after 109, lines 156 and 166); `docs/README.md` line 42; `docs/system-description.md` lines 76 and 86, with `verified:` (3), `**Last updated:**` (11), a history line, and `guard current-state` in the same commit; `plugin/skills/ticket-guard/references/hooks-and-commands.md` new row after 80; `docs/GOAL_RUNS.md` lines 8 and 14; `docs/workflow/spec-create.md` lines 19 and 33; `docs/WORKFLOW_COMMANDS.md` lines 101 and 167; `docs/domain/glossary.md` line 27; `docs/operations/configuration.md` lines 47 to 51; `docs/security/security.md` lines 27 and 95.
**Depends on:** 527
**Type:** test

**Planning decisions (these outrank the text below and the ticket):**
- Reopened on 2026-12-07 after a Blocked first attempt. The owner chose to drop the win32 skip marker from `test_launch_output_is_valid_shell`: write the test as `red/531.md` now has it, with no skip marker of any kind. The test needs a POSIX `sh`, as this repository's other suites do.
- Operation id: `launch` is OP-033. Ticket 528 landed first, so the code already has 33 operations and 29 subcommands, with `test-files` as OP-034. The counts become 34 operations and 30 subcommands, and the ratchet count in `runtime/tests/test_intake_authorization.py` goes from `== 33` to `== 34`.
- Remove every note that says OP-033 is held for `guard launch` (in `docs/architecture/api-reference.md`, `docs/security/authorization.md`, `docs/system-description.md` and their audit entries stay as history; add a new audit entry instead of editing an old one), and add the OP-033 rows in id order, before OP-034.
- The line numbers in this section's `Docs:` line and text predate tickets 532 to 530. Find each place by its content, not its number. The counts in the evidence blocks below (66, 462, 239, 241) are from planning and are higher now; report the counts you get.
- Adding a guard subcommand breaks `runtime/tests/test_intake_authorization.py::test_route_ratchet_every_subcommand_has_an_operation_id` until the command has an operation id there. Add the row and raise the count in that file in this ticket.
- This ticket edits `docs/system-description.md`. In its one commit: set `verified:` and the `**Last updated:**` line to `git rev-parse --short HEAD` taken before the commit, run `guard docs-check`, then run `guard current-state` with the rebuilt archive and include `docs/current-state.json`. The first word of `guard current-state --check` must be `fresh`.
- Keep the fenced example in `plugin/references/specs/launch.md` as it is. `scripts/test-launch-command.sh` makes a live `claude` call unless `CI=1` is set; run it with `CI=1` here, and leave the live form to the run's final `make test`.
- 527 edits only the body of `kickoff`. This ticket adds `whole_kickoff` beside it and never edits that body.

Add `guard launch <spec> [--batch] [--batch-size N] [--claude BIN]`. In `runtime/ticket_guard/batches.py`: (1) `whole_kickoff(goal_prompt: str) -> str`, a new function directly below `kickoff`, holding the `**Whole spec**` line of `plugin/references/specs/launch.md` (line 18) word for word; (2) `_spec_files(cwd, spec, command) -> tuple[Path, str]`, the file check and `goal_rel` lifted from the top of `run_batches`, raising `GuardError(f"{command} needs {need}")`; (3) `_remaining(plan_file) -> list[str]`, the two selection lines inside the `run_batches` loop; (4) `launch(cwd, spec, batch=False, batch_size=None, claude="claude") -> str`, which builds `[claude]`, then `claude_args(cwd)` with a new line at every argument starting with `-`, then `["--", prompt]`, each line through `shlex.join`, joined with ` \` + newline + two spaces. With `--batch` and nothing left it raises `GuardError("every ticket is Done or Blocked; there is no next batch to launch")`. `run_batches` calls `_spec_files` and `_remaining`. In `cli.py`, add the `launch` parser after `run-batches` and `cmd_launch` (prints, returns `EXIT_OK`). 527 edits only the body of `kickoff`; 531 never touches that body, so the two do not overlap. Add `"launch": "OP-0NN"` (next free id) and raise the count in `runtime/tests/test_intake_authorization.py::OPERATIONS`, or the route ratchet fails.

`plugin/commands/spec/create.md` line 118 becomes: "Run `guard launch <spec-name>` and `guard launch <spec-name> --batch`, and print each command's output unchanged, in a `bash` block under its name. The guard builds both from the flags `guard run-batches` passes, `goal.extraArgs`, `goal.deny` and `goal.allow` included, so never fill a launch command in by hand. `${CLAUDE_PLUGIN_ROOT}/references/specs/launch.md` explains the flags:". In `launch.md`, keep the fenced example as it is (both shell suites parse it unchanged) and reword line 54 ("`spec:create` prints both, filled in") and line 100 to name `guard launch`. Then `make guard`.


**RED:** the nine `test_launch_*` and `test_the_launch_reference_example_matches_what_launch_prints` cases: `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_batches.py -q -p no:cacheprovider -k "launch"`; plus `bash scripts/test-command-rules.sh`
**RED files:** runtime/tests/test_guard_batches.py, runtime/tests/test_intake_authorization.py, scripts/test-command-rules.sh
**Proved:** failed 9 of 9 before, passed 9 of 9 with a throwaway implementation (shell: 2 failed before, 0 after)
**Acceptance criteria:**
- [ ] Both forms print the flags `run-batches` passes, quoted, one flag per line: the RED pytest command
- [ ] Whole file passes (66): same command without `-k`
- [ ] Route ratchet holds: `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_intake_authorization.py -q -p no:cacheprovider`
- [ ] Step 7 prints the guard's output: `bash scripts/test-command-rules.sh`
- [ ] The example still parses: `CI=1 bash scripts/test-launch-command.sh`
- [ ] Archive rebuilt: `make guard && make guard-check`
- [ ] Docs consistent: `guard current-state --check` prints `fresh`; `make validate`

**RED test code**

Append to `runtime/tests/test_guard_batches.py` (after `test_says_the_batch_is_running_after_the_batch_line`):

(Code block 1 is in `red/531.md` beside this plan. Read it when this ticket starts.)

`scripts/test-command-rules.sh`, after the `"No tracker write outside Step 5"` line (190):

```bash
assert_contains "$CMD/spec/create.md" 'Run `guard launch <spec-name>` and `guard launch <spec-name> --batch`, and print each command'"'"'s output unchanged' "spec:create prints the guard's launch commands"
assert_not_contains "$CMD/spec/create.md" "Print, filled in from" "spec:create fills no launch template by hand"
```

`runtime/tests/test_intake_authorization.py`: add `"launch": "OP-0NN",` after `"tally"` and raise the `== 31` count by one.

**RED evidence**
- pytest `-k launch`: `9 failed, 57 deselected`; each on `assert 2 == 0`, `assert (2, '') == (1, '')` or `assert (2, '') == (0, "/goal Ev...")` (argparse's exit 2 for the unknown command, compared in an assertion).
- `bash scripts/test-command-rules.sh`: `FAIL: spec:create prints the guard's launch commands`, `FAIL: spec:create fills no launch template by hand`, `Results: 239 passed, 2 failed`.

**GREEN evidence**
- `9 passed, 57 deselected`; whole file `66 passed`; all of `runtime/tests` `462 passed` (after the ratchet row; before it, `test_route_ratchet_every_subcommand_has_an_operation_id` failed on `'launch' != 'marker clear'`).
- `bash scripts/test-command-rules.sh`: `Results: 241 passed, 0 failed`.
- `CI=1 bash scripts/test-launch-command.sh`: `Results: 7 passed, 0 failed` (same before and after; `launch.md` untouched).
- `make guard-check`: `plugin/runtime/guard.pyz is current`.
- Mutation: changing one word in `whole_kickoff` failed the reference-example test and the whole-spec test, so the drift test bites.

**Implementation notes**
The throwaway was about 45 lines in `batches.py` and 12 in `cli.py`, as described in the plan section. The grouping loop: `if arg.startswith("-"): lines.append([])`, then `lines[-1].append(arg)`. The `launch.md` example already equals the code's deny set and whole-spec text, so the drift test passes without editing the example. Cleanup ran; `git status --short` printed nothing, HEAD `a2311df`.

**Cannot be met as written, and risks**
- "The count moving by one": 31 at `a2311df`, but 524 adds `plan-check` first, so 531 writes the next free OP id and count, whatever they are then. 524 hits the same route ratchet.
- The drift test compares deny flags as a set (sorted). The example lists them in a different order than `DENY` and two per line; equal order would mean rewriting the example and editing `test-launch-command.sh`.
- The worktree started at `03e1c4d`; I detached to `a2311df` as the brief says.
- Stale `__pycache__` served old bytecode once after a same-second edit; `rm -rf runtime/ticket_guard/__pycache__` if a result looks impossible.

---

### 532: guard run red: every failing test in the recorded run is one the ticket added or changed
**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** docs/architecture/api-reference.md, docs/architecture/data-model.md, docs/domain/features.md, docs/domain/glossary.md, docs/security/authorization.md, plugin/skills/ticket-guard/references/hooks-and-commands.md, plugin/skills/ticket-guard/SKILL.md, plugin/commands/ticket/execute.md, docs/workflow/ticket-execute.md, docs/GOAL_RUNS.md
**Depends on:** none
**Type:** test

**Planning decisions (these outrank the text below and the ticket):**
- Owner decision 2026-12-07: output the guard cannot parse is accepted as today and recorded as `not checked`. The two refusals `red` already makes stay exactly as they are.
- A test name that maps to no file is left out, never refused.
- The folder a command ran in is recovered only from a `cd <dir> &&` in the command text. Anything else ends as `not checked`. Keep the `shortcut:` comment that states this limit.

In `runtime/ticket_guard/runs.py`, add `_failed_tests(root, command, output) -> list[str]` and call it from `red` for type `test` only, after the existing `_test_link` branch has accepted the run. Both existing refusals and `_test_link` stay untouched. It reads pytest lines `FAILED|ERROR <path>::<name>[ - msg]` and unittest lines `FAIL|ERROR: <name> (<dotted>)`, and returns sorted `<repo path>::<name>` strings. A pytest path is tried under the folder named by the first `cd <dir> &&` in `" ".join(command)`, then under the repo root; the first that is a file wins. A unittest dotted name is tried as `a/b/c.py`, dropping trailing parts (class, method) until a file exists, under the same two bases. A name that maps to no file is left out, never refused. `red` records `failed_tests` on the run record: the list, `"not checked"` when the list is empty, `None` when the check did not apply (other types, or a run refused earlier). The first listed test whose path is not in `tests` sets `reason` to exactly `RED is not valid: <path>::<name> failed, and this ticket did not add or change <path>`.

In `runtime/ticket_guard/cli.py::cmd_run_red`, print that reason as it is (no `RED not recorded as valid: ` prefix); every other reason keeps the prefix. Run `make guard`. Docs to update: `docs/architecture/api-reference.md` line 106 (OP-004 Steps) and 108 (Returns); `docs/architecture/data-model.md` line 72 (add `failed_tests`); `docs/domain/features.md` line 127 (INV-7); `docs/domain/glossary.md` line 30 (RED); `docs/security/authorization.md` line 117; `plugin/skills/ticket-guard/references/hooks-and-commands.md` line 67; `plugin/skills/ticket-guard/SKILL.md` line 21; `plugin/commands/ticket/execute.md` line 68; `docs/workflow/ticket-execute.md` line 22; `docs/GOAL_RUNS.md` line 71.

**RED:** `test_red_accepts_a_run_where_only_the_tickets_test_fails`, `test_red_refuses_a_run_where_an_unrelated_test_fails_too`, `test_red_records_failed_tests_as_not_checked_when_it_cannot_read_the_output`, `test_red_maps_a_failing_test_through_the_folder_the_command_changed_into` (2 cases), `test_red_refuses_an_unrelated_unittest_failure_by_its_module_name`, `test_red_does_not_check_a_unittest_name_that_maps_to_no_file`. Command: `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_hooks.py -q -p no:cacheprovider -k "only_the_tickets_test or unrelated or not_checked or changed_into or maps_to_no_file"`
**RED files:** runtime/tests/test_guard_hooks.py
**Proved:** failed 7 of 7 before, passed 7 of 7 with a throwaway implementation
**Acceptance criteria:**
- [ ] The seven tests pass: the RED command above
- [ ] The rest of the file still passes: `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_hooks.py -q -p no:cacheprovider`
- [ ] The archive is rebuilt: `make guard && make guard-check`
- [ ] The shipped guard still records RED in the plugin fixture: `bash scripts/test-plugin-tree.sh`
- [ ] Docs name `failed_tests` and the new refusal: `grep -n "failed_tests" docs/architecture/data-model.md docs/architecture/api-reference.md` and `make validate`

**RED test code**

File `runtime/tests/test_guard_hooks.py`, inserted between `test_red_from_a_runner_that_names_no_file_is_recorded_as_unverified` and `test_red_stand_in_needs_only_a_failure`. Already ruff-formatted. A copy as a diff was kept in the planning session's scratch folder.

(Code block 1 is in `red/532.md` beside this plan. Read it when this ticket starts.)

**RED evidence**
```
E   AssertionError: assert (True, None) == (True, ['test...y::test_sub'])     (accepted)
E   AssertionError: assert 0 == 1                                             (refused, pytest)
E   AssertionError: assert (True, None) == (True, 'not checked')              (unparsed)
E   assert 0 == 1                                                             (cd form, both cases)
E   AssertionError: assert 0 == 1                                             (unittest)
E   AssertionError: assert (True, None) == (True, 'not checked')              (unmappable unittest)
7 failed, 61 deselected in 1.00s
```
The nested real runs printed `FAILED tests/test_old.py::test_old - assert 1 == 2` and, from `cd pkg`, `FAILED tests/test_old.py::test_old` (path relative to `pkg`), which confirms the mapping need.

**GREEN evidence**
- Same command: `7 passed, 61 deselected in 1.10s`
- I ran the whole `runtime/tests` folder instead of the one file: `460 passed in 38.55s` (the file's share is 68)
- `make guard`, then `make guard-check`: `plugin/runtime/guard.pyz is current`
- `bash scripts/test-plugin-tree.sh`: `Results: 198 passed, 0 failed`

**Implementation notes (guidance only)**
- Three regexes: `(?m)^(?:FAILED|ERROR) ([^\s:]+)::(.+?)(?: - .*)?$`, `(?m)^(?:FAIL|ERROR): (\w+) \(([\w.]+)\)$`, and for the folder `(?:^|[\s"'])cd\s+([^\s;&"']+)\s*&&`
- `_failed_tests` is about 20 lines; `red` gains an `else:` after the goal-run refusal that sets `failed` and the reason, plus `failed_tests=failed` in `evidence.append`
- `cmd_run_red` checks `reason.startswith("RED is not valid: ")` to skip the old prefix

**What is and is not recoverable**
- `execute` always runs from the repo root and records that as `cwd`. The only trace of a subfolder is the command text. A leading or embedded `cd <dir> &&` is recovered, in a shell string and in `sh -c "<script>"` (both tested).
- Not recoverable: a folder change inside a script or make target, `pushd`, `--rootdir`, several `cd`s (only the first is read). Those paths map only if they also exist from the repo root; otherwise the test is left out and the run may end `not checked`.
- Not parsed: output without the runner's failure summary, and other runners. Those runs end as `not checked`.

**Risks and deviations**
- False refusal is possible when the folder is not recoverable and the printed path also exists at the repo root as a different, unchanged file. I judged this rare; the code carries a `shortcut:` comment.
- The existing `test_red_is_tied_to_a_changed_test_file_by_name` cases and the plugin-tree fixture (`python3 tests/test_guard.py`, no output) still pass; the latter is recorded `not checked`.
- A list that mixes mapped and unmapped names is still checked on the mapped ones; `not checked` appears only when nothing mapped.
- The ticket lists `make test` under checks; per the brief it is left out of the acceptance criteria.

---

### 528: Show the owner which files the guard's test patterns match before the first plan
**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** docs/TRACKER_SETUP.md, docs/operations/configuration.md, docs/domain/features.md, docs/architecture/api-reference.md, docs/security/authorization.md, docs/README.md, docs/system-description.md, docs/current-state.json (recompiled), docs/architecture/data-model.md, plugin/skills/ticket-guard/references/hooks-and-commands.md, docs/workflow/spec-create.md
**Depends on:** none
**Type:** test

**Planning decisions (these outrank the text below and the ticket):**
- Operation id: `test-files` is OP-034. The counts become 34 operations and 30 subcommands. The planner numbered this as OP-032; the Execution Order puts 524 and 531 first.
- Adding a guard subcommand breaks `runtime/tests/test_intake_authorization.py::test_route_ratchet_every_subcommand_has_an_operation_id` until the command has an operation id there. Add the row and raise the count in that file in this ticket.
- This ticket edits `docs/system-description.md`. In its one commit: set `verified:` and the `**Last updated:**` line to `git rev-parse --short HEAD` taken before the commit, run `guard docs-check`, then run `guard current-state` with the rebuilt archive and include `docs/current-state.json`. The first word of `guard current-state --check` must be `fresh`.
- Owner decision 2026-12-07: `spec:create` shows the list whenever `guard.testPatterns` is unset, and confirming writes the patterns to the config.
- The config change made in Setup is not committed on its own. It stays in the working tree and goes into the plan commit in Step 6, so the spec branch keeps one start point. Replace the last sentence of the planned Setup item 7 accordingly, and adjust the pinned assertion if it quotes that sentence.
- `--set` is refused while a goal-mode ticket is open; the run's own rules cover the workflow config otherwise, and the goal prompt states it.

Add `guard test-files [--json] [--set PATTERN ...]`, wired in `runtime/ticket_guard/cli.py::add_parser` with a new `cmd_test_files`. The listing goes in `runtime/ticket_guard/files.py::tracked_tests(cwd) -> dict[str, list[str]]`: `git ls-files` (tracked only, not `all_tests`) filtered through the existing `test_matcher`, keyed by parent folder (`.` for the root), sorted by count descending then name. Plain output: `patterns: default` or `patterns: <configured, space separated>`; under defaults a second line `explicit: <patterns>` from a new `files.py::explicit_defaults()` (built from `TEST_DIRS` and `TEST_NAMES`: `d/*` and `*/d/*` per folder, each name, plus `*/name` when the name has no leading `*`); then one line per folder as `f"{count:>5}  {folder}/"`; then `total: N files in M folders`. `--json` prints `{"patterns": "default" | [...], "folders": {folder: [files]}}` through `cli.py::_print`.

`--set` (repeatable) calls `files.py::set_patterns(cwd, patterns)`, then prints the listing under the new patterns. `set_patterns` refuses a blank pattern (`a test pattern is empty`), refuses when `marker.read(cwd)` has `mode == "goal"` (`guard.testPatterns stays as it is while ticket <T> runs in goal mode: narrowing it weakens the tamper scan. Set it between runs`), then calls the new writer `runtime/ticket_guard/settings.py::write(cwd, key, value)`. The writer lives in `settings.py` beside `load`, reuses `load` (so a file that does not parse raises `CorruptGuardFile`, exit 1) and `gitutil.write_json` (two-space layout, trailing newline, atomic), sets the dotted key and keeps every other key. It refuses a missing file: `no .claude/workflow-config.json: run the config wizard first`. The marker check sits in `files.py` because `marker.py` imports `settings`, so `settings` cannot import `marker`. `plugin/commands/spec/create.md` Setup gains step 7 (text below), pinned in `scripts/test-command-rules.sh`. Rebuild the archive.

**RED:** the nine tests in `runtime/tests/test_guard_test_files.py`: `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_test_files.py -q -p no:cacheprovider`; the two new assertions: `bash scripts/test-command-rules.sh`
**RED files:** runtime/tests/test_guard_test_files.py, scripts/test-command-rules.sh
**Proved:** failed 9 of 9 before, passed 9 of 9 with a throwaway implementation (shell suite: 2 failed of 241 before, 241 passed after)
**Acceptance criteria:**
- [ ] The nine tests pass: the pytest command above
- [ ] `bash scripts/test-command-rules.sh` ends `Results: 241 passed, 0 failed`, including `spec:create's Setup list starts on its own line`
- [ ] The archive is rebuilt: `make guard && make guard-check`
- [ ] In this repository `guard test-files` prints `patterns: runtime/tests/* scripts/tests/* scripts/test-*.sh` and a `total:` line
- [ ] Docs updated at the lines listed below; `guard docs-check` prints `docs consistent`; `guard current-state --check` prints `fresh`
- [ ] The repository's `verify` commands pass

**RED test code**

New file `runtime/tests/test_guard_test_files.py` (ruff-formatted):

(Code block 1 is in `red/528.md` beside this plan. Read it when this ticket starts.)

`scripts/test-command-rules.sh`, inserted directly above line 191 (the `Setup list starts on its own line` check):

```bash
assert_contains "$CMD/spec/create.md" '7. When `.claude/workflow-config.json` has no `guard.testPatterns`, run `guard test-files`' "spec:create shows the matched test files while no patterns are set"
assert_contains "$CMD/spec/create.md" 'one `--set` for each pattern on the `explicit:` line' "spec:create writes the confirmed defaults as explicit patterns"
```

`plugin/commands/spec/create.md`, new Setup item after item 6 (line 24), so nothing is renumbered:

```
7. When `.claude/workflow-config.json` has no `guard.testPatterns`, run `guard test-files` and show the owner its whole output: every folder holding files the guard treats as tests, with a count for each. Ask with `AskUserQuestion` whether each folder listed holds tests. On yes, write the defaults out: run `guard test-files` with one `--set` for each pattern on the `explicit:` line. Otherwise take the owner's patterns and pass each with `--set "<pattern>"`. Show the list the command prints after the write, then commit the config on the spec branch as `chore(config): set guard.testPatterns`. With the key set, skip this step.
```

**RED evidence**
Pytest, tests only: `9 failed in 0.21s`. Eight fail on `assert 2 == 0` / `assert 2 == 1` (argparse rejects the unknown subcommand, caught by the helper and asserted as an exit code); the ninth on `assert (2, "usage: g...") == (1, 'no .clau...wizard first')`.
Shell: `FAIL: spec:create shows the matched test files while no patterns are set`, `FAIL: spec:create writes the confirmed defaults as explicit patterns`, `PASS: spec:create's Setup list starts on its own line`, `Results: 239 passed, 2 failed`.

**GREEN evidence**
`9 passed in 0.23s`; whole file: 9 passed. Guard suite without the intake tests: `388 passed, 74 deselected`. Shell: `Results: 241 passed, 0 failed`, Setup list line still PASS; every other `scripts/test-*.sh` (minus eval-intake) passed; `skill-linter check`: 0 errors. On this repository the throwaway printed 42 files in 3 folders under the configured patterns; with the config moved aside it printed `14  plugin/commands/spec/`, the false positive from the ticket.

**Implementation notes (guidance only)**
- `settings.write`: about 10 lines, `load` + walk `setdefault` over the dotted parents + `write_json`.
- `files.py`: `explicit_defaults`, `tracked_tests` (`rel.rpartition("/")[0] or "."`), `set_patterns`; imports `marker` and `GuardError` (no cycle: `marker` does not import `files`).
- `cli.py`: import `files` and `settings`; `--set` uses `action="append"`.

**Docs, by line (at a2311df)**
- `docs/TRACKER_SETUP.md:44` (row: `spec:create` asks once and writes it) and `:55` (naming section: `guard test-files` shows the matches; the goal-mode refusal is now enforced by `--set`).
- `docs/operations/configuration.md:44` (written by `guard test-files --set`; cite `settings.py::write`).
- `docs/domain/features.md:28` (feature table row) and a paragraph near `:75`; log entry near `:146`.
- `docs/architecture/api-reference.md:27` (31 to 32 subcommands), new row `OP-032 guard test-files` after `:75`, detail entry after `:146`, log at `:183`.
- `docs/security/authorization.md:75` (31 to 32 rows), new OP-032 row after `:109` (goal cell: `--set` deny 1, tested by `test_set_refuses_while_a_goal_mode_marker_exists`), log at `:166`.
- `docs/README.md:42` (32 subcommands, OP-001 to OP-032) and `verified:` line 3.
- `docs/system-description.md:71` (the config joins the committed files the guard writes), `:76` (32 operations), `:86` (28 subcommands, OP-032), `verified:` line 3, `**Last updated:**` line 11, log near `:124`; run `guard current-state` in the same commit.
- `docs/architecture/data-model.md:13` says the guard only reads the settings file; correct it (not in the brief's list).
- `plugin/skills/ticket-guard/references/hooks-and-commands.md`: new row after `:77`.
- `docs/workflow/spec-create.md:24`: one sentence in "Checks the order" or a new item.

**Cannot be met as written, and risks**
- "Confirm the defaults, written as explicit patterns" has no exact form: the default convention matches folder names and base names, while `guard.testPatterns` uses `fnmatch` on the whole path, where `*` crosses `/`. I added the `explicit:` line (not in the brief) so the command file need not carry 15 patterns. The explicit list matches slightly more than the defaults (for example `a/test_x/y.py` through `*/test_*.py`). The round-trip test pins equality on the fixture layout only. Once written, later changes to the built-in defaults no longer reach that repository.
- 524 also adds an operation (`plan-check`). Whichever lands second takes OP-033 and counts of 33 and 29 subcommands; the numbers above assume 528 lands first.
- The listing shows only what matches. Test files the patterns miss (this repository's `scripts/test-*.sh` under defaults) stay invisible, so the owner's question covers false positives only.
- The goal refusal applies while a ticket is open.
- Step 7 dirties the tree after step 4's clean check, hence the commit in the step text. The unattended guard already stops the command in a goal run.
- Attended markers do not block `--set`; changing patterns mid-ticket shifts what the tamper scan sees. Not tested, not refused.

---

### 529: Measure the verify commands at planning and warn when they are slow
**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** docs/architecture/data-model.md, docs/operations/configuration.md, docs/architecture/api-reference.md, docs/workflow/spec-create.md, docs/TRACKER_SETUP.md
**Depends on:** none
**Type:** test

**Planning decisions (these outrank the text below and the ticket):**
- Owner decision 2026-12-07: the guard records a duration on every run; no new command. `guard rerun --spec <spec>` prints the timings.
- Wording, corrected from the code: the `verify` commands run at least twice per ticket (after the passing run, and in the clean re-run before the commit). The stop hook re-runs the ticket's passing check, which is `verify` only when the two are the same command. The warning text is `warning: the verify commands take <n>s and run at least twice per ticket; move the slow one to the run's final check`, and the `docs/TRACKER_SETUP.md` sentence says the same. Where the section or its test code below says "two or three times", use this wording in both.
- An existing test pins the exact set of config defaults (`runtime/tests/test_intake_features.py::test_documented_defaults_are_what_an_empty_config_gives`). Amend it for the new key, as planned.

Owner decision (replaces the ticket's "it already times each run"): the guard records a duration on every run it records, and `spec:create` reads the total for the verify commands and warns when it is slow. In `runtime/ticket_guard/runs.py::execute`, measure the subprocess with `time.monotonic()` and add `"duration_s"` (float, `round(..., 1)`) to the returned dict beside `started_at`. All five `execute` callers (`runs.red`, `runs.green`, which the stop hook also calls at `hooks.py:281`, and `boundary.py` setup, `rerun` and `red_replay`) spread the dict into the evidence record, so they need no change. Add `"guard.verifyWarnSeconds": 90` to `settings.py::DEFAULTS`. No new command: `boundary.py::rerun` hands back each command with its seconds and whether the commands came from `verify`, and `cli.py::cmd_rerun` prints, after its `clean re-run:` line, one stdout line per command, `` `<command>` took <s>s ``, then `total: <s>s`. When the commands came from `verify` and the total is above the limit, it prints to stderr (as the other `warning:` lines in `cli.py` do): `warning: the verify commands take <n>s and run two or three times per ticket; move the slow one to the run's final check`. The exit code does not change. A command given on the command line, or the GREEN fallback, never gets the warning. Rebuild with `make guard`.

Text changes. `plugin/commands/spec/create.md` line 95 (Step 4), after "...before the plan goes to the goal run.": "When the config sets `verify`, run `guard rerun --spec <spec-name>` once: it runs the `verify` commands in a clean copy and prints each command's seconds and a total. Report its `total:` line to the owner and repeat a `warning:` line word for word; the warning never stops the command, and a `verify` command that fails here goes to the owner as well." `docs/TRACKER_SETUP.md` line 34 becomes: "| `verify` | Commands every ticket and goal run must pass. They run two or three times per ticket (the passing run's checks, the clean re-run and the stop hook), so a slow suite belongs in the goal prompt's final check | The plan's own checks |". Docs: `docs/architecture/data-model.md` line 71 (add `duration_s` to the run fields); `docs/operations/configuration.md` (new row after line 43, reader `runtime/ticket_guard/cli.py::cmd_rerun`); `docs/architecture/api-reference.md` line 83 area (constant row) and lines 129 to 132 (OP-010 prints timings and the warning); `docs/workflow/spec-create.md` line 30 (step 6 reports the verify total and the warning).

**RED:** `test_every_recorded_run_carries_its_duration_in_seconds`, `test_rerun_prints_each_command_with_its_seconds_and_a_total`, `test_the_verify_warning_limit_defaults_to_90_seconds`, `test_rerun_warns_when_verify_takes_longer_than_the_limit_and_still_passes`, `test_documented_defaults_are_what_an_empty_config_gives` (amended): `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_boundary.py tests/test_intake_features.py -q -p no:cacheprovider -k "duration or seconds or longer_than or documented_defaults"`; and `bash scripts/test-command-rules.sh`
**RED files:** runtime/tests/test_guard_boundary.py, runtime/tests/test_intake_features.py, scripts/test-command-rules.sh
**Proved:** failed 5 of 5 before (plus 3 of 3 shell assertions), passed 5 of 5 (and 3 of 3) with a throwaway implementation
**Acceptance criteria:**
- [ ] Every run record carries `duration_s`; rerun prints per-command seconds and a total; the warning appears above `guard.verifyWarnSeconds` (default 90) with exit 0: the RED pytest command above passes
- [ ] `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_boundary.py -q -p no:cacheprovider` passes (41)
- [ ] `bash scripts/test-command-rules.sh` passes with the three #529 assertions
- [ ] `make guard` then `make guard-check` prints `plugin/runtime/guard.pyz is current`
- [ ] The four docs and the `verify` row name `duration_s`, `guard.verifyWarnSeconds` and the timing output: `grep -n "duration_s" docs/architecture/data-model.md && grep -n "verifyWarnSeconds" docs/operations/configuration.md docs/architecture/api-reference.md`

**RED test code**

`runtime/tests/test_guard_boundary.py`, inserted between `test_rerun_uses_verify_from_config_then_green` and `setup_config`:

(Code block 1 is in `red/529.md` beside this plan. Read it when this ticket starts.)

`runtime/tests/test_intake_features.py::test_documented_defaults_are_what_an_empty_config_gives`: add `"guard.verifyWarnSeconds": 90,` after the `"guard.markerWarnHours": 24,` line of the expected dict. This existing test pins the exact `DEFAULTS` key set and breaks without the amendment.

`scripts/test-command-rules.sh`, before the final `echo ""`:

```bash
echo "the verify commands are timed at planning (#529)"
assert_contains "$CMD/spec/create.md" 'run `guard rerun --spec <spec-name>` once' "spec:create times the verify commands with the spec-level rerun"
assert_contains "$CMD/spec/create.md" 'Report its `total:` line to the owner and repeat a `warning:` line word for word' "spec:create reports the verify total and repeats the slow warning"
assert_contains "$PLUGIN/../docs/TRACKER_SETUP.md" "They run two or three times per ticket (the passing run's checks, the clean re-run and the stop hook), so a slow suite belongs in the goal prompt's final check" "the setup guide says verify runs several times per ticket"
```

**RED evidence (tests only)**
```
E  AssertionError: assert [<class 'None...s 'NoneType'>] == [<class 'floa...lass 'float'>]
E  AssertionError: assert (<class 'None...s 'NoneType'>) == (<class 'floa...lass 'float'>)
E  AssertionError: assert None == 90
E  assert [] == ["warning: th... final check"]
E  AssertionError: assert {'specsRoot':...} == {...}   Right contains 1 more item: {'guard.verifyWarnSeconds': 90}
5 failed, 39 deselected in 1.58s
```
Shell: three `FAIL:` lines ("... missing from .../create.md" twice, "... missing from .../docs/TRACKER_SETUP.md"), `Results: 239 passed, 3 failed`.

**GREEN evidence (throwaway)**
- RED command: `5 passed, 39 deselected in 1.72s`
- `tests/test_guard_boundary.py` whole file: `41 passed in 9.88s`
- Whole guard suite (`runtime/tests`): `457 passed in 37.12s`
- Whole scripts suite (`scripts/tests`): `95 passed, 3 skipped in 0.19s` (same line as before the change)
- `bash scripts/test-command-rules.sh`: `Results: 242 passed, 0 failed`
- `make guard` then `make guard-check`: `plugin/runtime/guard.pyz is current`; `ruff format --check` and `ruff check` clean

**Key-set check**
Nothing in `evidence.py`, `boundary.py::summary`, `review.py` or `scripts/` validates the key set of a run record; `summary` reads named keys only, and no script reads `started_at`. The only strict key set is the `DEFAULTS` test above.

**Implementation notes (guidance only)**
- `runs.py`: `import time`; `clock = time.monotonic()` before `subprocess.run`, `duration = round(time.monotonic() - clock, 1)` after; `"duration_s": duration` in the returned dict.
- `boundary.py::rerun`: `from_verify = bool(commands) and not command` right after `commands` is built from `verify`; collect `(run["command"], run["duration_s"])` per command; return `result | {"timed": timed, "from_verify": from_verify}` (not stored, since the evidence is already appended). The setup-failure return has no `timed`, so `cmd_rerun` uses `rec.get("timed", [])`.
- `cli.py`: import `settings`; print the lines and the warning in `cmd_rerun`.

**Cannot be met as written, and risks**
- The ticket's `make validate` and `make test` are left out of the acceptance criteria per the brief.
- The owner's sentence says the stop hook runs `verify`. In the code the stop hook reruns the last GREEN command, which is `verify` only when the plan's check is the same command. The `TRACKER_SETUP.md` sentence is written as the owner gave it; the owner may want it worded "the stop hook's re-run of the passing check".
- The warning goes to stderr; `spec:create` must not discard stderr. Setup command time is not in the total.
- The timing lines print on every `guard rerun`, including a ticket's (harmless; `ticket:complete` output gains two or more lines). The total covers only the commands that ran when one fails early.
- A stop-hook GREEN gains `duration_s` through `runs.green`, covered by the same code path but with no stop-hook-specific assertion.

---

### 530: spec:create proves each planned test can pass, not only that it fails
**Skill:** fullstack-dev-skills:code-documenter, fullstack-dev-skills:test-master
**Docs:** plugin/commands/spec/create.md, plugin/references/specs/templates/implementation-plan.md, plugin/agents/test-writer.md, docs/workflow/spec-create.md, docs/WORKFLOW_COMMANDS.md, docs/architecture/api-reference.md (the `plan-check` entry)
**Depends on:** 524, 526
**Type:** test

**Planning decisions (these outrank the text below and the ticket):**
- Owner decision 2026-12-07: a planning agent may write only inside its own temporary worktree, shows the planned test failing and then passing, and discards the worktree.
- This ticket changes guard code: `Proved` becomes a required line for a Pending ticket whose `Type` is `test`. Rebuild the archive.
- The message is `<id>: missing the Proved: line`, 524's form. Change the planned assertion from `T1: missing Proved line` to that text.
- Add a `**Proved:**` line to each section of `runtime/tests/conftest.py::PLAN` and to the plan builders the earlier tickets added to `runtime/tests/test_guard_plan_check.py` (`T2_LINES`, `red_files_plan`, `SECTION`), so their exact-list assertions still hold.
- The exact replacement text for every file is in `red/530-replacements.txt` beside this plan, as old string and new string per file.
- A ticket whose tests need files a fresh worktree lacks (ignored files such as `.env`, a shared database) writes `Proved: not run (<reason>)`, and `plan-check` accepts that form. Add it to the Step 4 text, the template and a test.

Rewrite Step 4 of `plugin/commands/spec/create.md` and its first `## Rules` line with the replacement text below. The test-writing row becomes a `fullstack-dev-skills:test-writer` agent started with `isolation: worktree`; the other two rows stay `code-reader`. Add the `**Proved:**` line and a Rules bullet to `plugin/references/specs/templates/implementation-plan.md` (directly under the `**RED files:**` line that 526 adds), one bullet to `plugin/agents/test-writer.md`, and the sentences below to `docs/workflow/spec-create.md` and `docs/WORKFLOW_COMMANDS.md`. Line 26 of `docs/workflow/spec-create.md` ("Read-only subagents") describes the Step 1 mapping and stays true, so item 6 changes instead.

This ticket also changes guard code: in `runtime/ticket_guard/plan.py::check` (from 524) add `Proved` to the required lines of a Pending ticket whose `Type` is `test`, reusing 524's missing-line message, here `T1: missing Proved line`. If `plan.py::sections` enumerates its labels, add `Proved` there. Rebuild the archive with `make guard`, then `make guard-check`.

**RED:** `test_plan_check_names_only_the_pending_test_ticket_with_no_proved_line` with `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_plan_check.py -q -p no:cacheprovider -k "proved"`; the 16 assertions under "spec:create proves each planned test can pass" with `bash scripts/test-command-rules.sh`
**RED files:** runtime/tests/test_guard_plan_check.py, scripts/test-command-rules.sh
**Proved:** failed 17 of 17 before, passed 17 of 17 with a throwaway implementation
**Acceptance criteria:**
- [ ] The pytest command above passes
- [ ] `bash scripts/test-command-rules.sh` ends `Results: 255 passed, 0 failed` (239 existing plus 16)
- [ ] `bash scripts/test-command-docs.sh` and `bash scripts/test-plugin-tree.sh` report 0 failed
- [ ] `make guard-check` prints `plugin/runtime/guard.pyz is current`
- [ ] `make validate` reports 0 errors

**RED test code**

`scripts/test-command-rules.sh`, inserted before the final `echo ""` / `Results` lines (`step4` and `step6` are taken, so `create4` and `create_rules`):

(Code block 1 is in `red/530.md` beside this plan. Read it when this ticket starts.)

`runtime/tests/test_guard_plan_check.py`, appended (drop the import and `PLAN_FILE` if 524's file already has them; ruff-formatted):

(Code block 2 is in `red/530.md` beside this plan. Read it when this ticket starts.)

**Replacement text**

All of it, exact and already applied once, was kept as a script in the planning session's scratch folder (old string, new string per file). The load-bearing parts:

`create.md` Step 4, replacing the opening sentence and table, with a new block after the table:

(Code block 3 is in `red/530.md` beside this plan. Read it when this ticket starts.)

- Same step, "Each section has" sentence ends: "a `Type:`, a RED line, a `RED files:` line and a `Proved:` line."
- Last paragraph: "...then run every other check command the plan names once before writing it in; each must at least start. The RED commands already ran in the agents' worktrees, failing and then passing, and this session never writes their tests to the spec branch to run them again." (rest unchanged)
- Rules: "- Subagents return text. The only files a subagent may write are inside a temporary worktree it discards; only this session writes to the spec branch and changes the tracker."
- Template: `**Proved:** failed <n of m> before, passed <m of m> with a throwaway implementation | not applicable (<type>)` under `**RED files:**`, plus a Rules bullet. Planned against the template as 526 leaves it; at a2311df it has no `RED files` line, so my throwaway added both.

**Agent type**

`code-reader` cannot do it (tools: Read, Grep, Glob, Skill). Step 4 should name `fullstack-dev-skills:test-writer` (has Bash, Write, Edit). Its definition does need a line, because three of its rules contradict the job: "never change application code", "Another writing agent never runs at the same time as you", and "The brief names a procedure file". Added under `## Writing`:

```markdown
- A `spec:create` brief is the exception to the rules above. It starts you in your own temporary worktree to prove that a ticket's planned tests can pass, it names no procedure, and other agents run beside you in theirs. Write only inside that worktree, application code included (the throwaway implementation), then restore it (`git checkout -- .` and `git clean -fdq`) and report that `git status --short` is empty.
```

**RED evidence (a2311df, with a stand-in for 524)**

- `E  AssertionError: assert [] == ['T1: missing Proved line']`, `1 failed in 0.08s`
- `Results: 239 passed, 16 failed` (all 16 new, each on its own message)

**GREEN evidence**

- pytest `-k "proved"`: `1 passed in 0.05s`; whole file: `1 passed in 0.04s`
- `bash scripts/test-command-rules.sh`: `Results: 255 passed, 0 failed`
- `bash scripts/test-command-docs.sh`: `Results: 110 passed, 0 failed`
- `bash scripts/test-plugin-tree.sh`: `Results: 198 passed, 0 failed`
- `make guard` then `make guard-check`: `plugin/runtime/guard.pyz is current`
- `make validate`: `0 errors, 260 warnings, 3 skipped`, `stamp --check` clean

**Implementation notes**

The throwaway ran `apply530.py` and added one line to `check`: `required = REQUIRED + (("Proved",) if lines.get("Type") == "test" else ())`. The 524 stand-in (about 35 lines: `sections`, `check` with a required-lines loop, `cmd_plan_check`, parser entry) is supplied for real by 524; the `RED files` template line by 526.

**Risks and what cannot be met as written**

- The message `T1: missing Proved line` assumes 524's missing-line wording. Align the assertion with 524's actual format.
- `isolation: worktree` starts from the default branch (`plugin/references/review/verifier.md` line 51 says so, and my own worktree started at 03e1c4d, not a2311df). Step 1 of the brief handles it with a checkout of the given SHA. The spec branch's uncommitted `overview.md` never reaches the worktree, which is fine for tests.
- A fresh worktree has no gitignored files. A ticket whose tests need `.env` secrets or a shared database cannot be proved there, and the text gives no `Proved: not run (<reason>)` escape. Owner decision needed if that case matters.
- Parallel test-writers share ports and databases, as verifiers do; Step 4 does not repeat that caveat.
- `discovery/create.md` carries its own "Subagents read and return text" rule; untouched, since it starts no writers.
- The ticket's `make test` is left out of acceptance criteria per the brief.

### plan-checks-rv-2: guard run red never blames a file that did not run
**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** `docs/GOAL_RUNS.md` (RED record row: add that the refusal applies only when the guard is sure which file failed, otherwise the run is accepted and noted `failed tests: not checked`); `plugin/skills/ticket-guard/SKILL.md` (rule 1: same caveat); `docs/architecture/data-model.md` (`failed_tests`: `not checked` covers the whole run, never a partial list, and when it is recorded); `docs/architecture/api-reference.md` (OP-004 Steps: drop the root fallback, state the one command shape that is read, and the summary part); `plugin/skills/ticket-guard/references/hooks-and-commands.md` (RED row and the summary line); `plugin/commands/ticket/execute.md` (step 68: when `not checked` is recorded); `docs/workflow/ticket-execute.md`, `docs/security/authorization.md`, `docs/domain/glossary.md` (each states the refusal with no caveat)
**Depends on:** none
**Type:** test

Fix ticket for findings F18, F14 and F15 of this spec's review. The verifier's reproduction is held in the owner's notes, outside git.

**Planning decisions (these outrank the text below):**
- Reopened on 2026-12-08. The first attempt was blocked because the guard denied adding tests to a file an earlier ticket froze. The lower branch's fix tickets are merged in since then: a later ticket may now add lines to such a file, and a changed or removed recorded line is refused and flagged. Add this ticket's tests and change no existing test line.
- The merge also changed code this section names: `runs.red` now takes its test patterns from the ticket's marker, `files.test_matcher` takes the patterns as its argument, `plan.py` gained the changed-row reader and `status_problems`, and `guard decide` needs the spec. Find each place by its content and keep every merged test passing.
- The broad rule is accepted: a `;`, a parenthesis, a backtick, a second `cd`, `pushd`, `-C`, `--directory`, `--rootdir` or `-s` anywhere after the leading `cd` records `not checked` for the whole run. Say in the docs that such a run is accepted without the unrelated-failure check.
- A folder change the command text does not show (inside a script, a make target) is out of this ticket; add it to the plan's Proposed tracker changes.
- The test counts in this section were measured with this ticket alone on `c5f7e80`. The other fix ticket adds tests, so a whole-file or whole-suite count may be higher: report the count you get, and require zero failures.

In `runtime/ticket_guard/runs.py`, make `_failed_tests(root, command, output)` return `list[str] | None`, where `None` means "not sure". Replace `CHANGED_INTO` with two patterns over `" ".join(command)`: `LEADING_CD` (`^(?:\S+\s+-c\s+)?cd\s+(<dir>)\s*&&(.*)$`, so the bare shell string and `sh -c <script>` both count) and `MAY_MOVE`, searched in the text after the leading `cd` (or the whole text when there is none): any of `;`, `(`, `)`, a backtick, a `cd` or `pushd` word, `-C`, `--directory`, `--rootdir`, or `-s` as a whole token. A `MAY_MOVE` hit returns `None`. Otherwise the base is the one folder the command ran in (`root/<dir>` or `root`), with no fallback to the root. Each pytest path and each unittest dotted name must resolve to exactly one existing file under that base and inside the repo; the first that does not returns `None` for the whole run. In `red`, the only caller, `found = _failed_tests(...) or []` keeps the rest unchanged, so `None` and an empty list both record `failed_tests: "not checked"` and the run is accepted. The refusal text stays as it is.

In `runtime/ticket_guard/boundary.py::summary`, directly after the RED part, append the part `failed tests: not checked` when `red.get("failed_tests") == "not checked"`. `docs.py::DOCS_PART` does not match it (checked). Run `make guard`.

**RED:** `test_red_is_not_checked_when_the_command_changes_folder_in_a_way_the_guard_does_not_read` (2 cases), `test_red_is_not_checked_when_unittest_discovers_from_another_folder`, `test_red_records_not_checked_instead_of_a_partial_list_when_a_later_command_changes_folder`, `test_red_records_not_checked_instead_of_a_partial_list_when_one_failure_maps_to_no_file`, `test_red_never_maps_a_failure_to_a_file_outside_the_folder_the_command_ran_in`, `test_summary_says_when_the_red_runs_failed_tests_were_not_checked`, `test_summary_has_no_failed_tests_part_when_the_red_run_was_checked`; `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_hooks.py tests/test_guard_boundary.py -q -p no:cacheprovider -k "not_checked or outside_the_folder or no_failed_tests_part"`
**RED files:** runtime/tests/test_guard_hooks.py, runtime/tests/test_guard_boundary.py
**Proved:** failed 7 of 9 before, passed 9 of 9 with a throwaway implementation

**Acceptance criteria:**
- [ ] The new tests pass: the RED command above
- [ ] Every 532 test passes unchanged: `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_hooks.py tests/test_guard_boundary.py -q -p no:cacheprovider` (161 passed in planning) and `git diff c5f7e80 -- runtime/tests/test_guard_hooks.py | grep -c '^-[^-]'` prints 0
- [ ] The archive is rebuilt: `make guard` then `make guard-check`
- [ ] Docs carry the caveat: `grep -n "not checked" docs/GOAL_RUNS.md plugin/skills/ticket-guard/SKILL.md docs/architecture/data-model.md plugin/skills/ticket-guard/references/hooks-and-commands.md` shows a hit in each, and `make validate`
- [ ] `make guard-test` and `make scripts-test` pass

The `-k` expression selects 9 tests: 7 new-behaviour cases that fail before, one existing 532 test, and one new pin (`no_failed_tests_part`) that passes before and after by design.

**RED test code:** in `red/plan-checks-rv-2.md` beside this plan, with the planning evidence. Read it when this ticket starts.

### plan-checks-rv-3: plan-check checks every ticket the batch runner will run
**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** `plugin/commands/spec/create.md` Step 6 item 3 (says what plan-check names: unsettled tickets, table mismatches, unknown status and Type); `plugin/skills/ticket-guard/references/hooks-and-commands.md` Plan check row (same); `docs/architecture/api-reference.md` OP-032 (replace "whose Completion Status row is Pending" with the settled rule, add the three new checks, the goal-prompt "omits" wording); `plugin/references/specs/templates/implementation-plan.md` lines 89-90 ("Pending" becomes "not yet Done, Already done or Blocked") and its `Type:` line if `test-gap` is to be shown; `docs/workflow/spec-create.md` step 8 (one clause); `docs/specs/todo/plan-checks/overview.md` section 3, criteria 1 and 2 (F13 rewording)
**Depends on:** none
**Type:** test

Fix ticket for findings F11, F8, F9, F13 and F29 of this spec's review. The verifier's reproduction is held in the owner's notes, outside git.

**Planning decisions (these outrank the text below):**
- Reopened on 2026-12-08. The first attempt was blocked because the guard denied adding tests to a file an earlier ticket froze. The lower branch's fix tickets are merged in since then: a later ticket may now add lines to such a file, and a changed or removed recorded line is refused and flagged. Add this ticket's tests and change no existing test line, except the `SECTION` fixture this plan names: if the tamper scan flags that change in a goal run, block the ticket with that reason and do not work around it.
- The merge also changed code this section names: `runs.red` now takes its test patterns from the ticket's marker, `files.test_matcher` takes the patterns as its argument, `plan.py` gained the changed-row reader and `status_problems`, and `guard decide` needs the spec. Find each place by its content and keep every merged test passing.
- The Execution Order checks apply only when the plan has an Execution Order table with rows; with none, the batch runner falls back to the Completion Status rows and skips nothing.
- A settled ticket with no Execution Order row is reported too, with the shorter message.
- Status words match exactly.
- Which line rules apply to `test-gap` tickets is out of this ticket; add it to the plan's Proposed tracker changes.
- Only the `SECTION` fixture may change among the existing tests, as the plan describes; no assertion is deleted or weakened.
- The test counts in this section were measured with this ticket alone on `c5f7e80`. The other fix ticket adds tests, so a whole-file or whole-suite count may be higher: report the count you get, and require zero failures.

In `runtime/ticket_guard/plan.py`, make `_pending` select tickets by the batch runner's rule: `not batches._settled(row[1])` in place of `row[1] == PENDING`. `batches.py` and `review.py` import `plan`, so import `_settled` inside a small `plan._settled` wrapper (lazy import), not at module top. `check` and `warnings` both read `_pending`, so both follow. Add `STATUSES = (PENDING, DONE, "Already done", BLOCKED)` and `TYPES = ("test", "test-gap", "stand-in", "refactor")`, and a `_type(section)` that returns the `Type:` value stripped of spaces and backticks and lowercased; use it for the `Proved` requirement in `check` and for the `none` rule in `_red_files`. In `check`, a non-empty `Type:` outside `TYPES` adds `<id>: Type <value without backticks> is not one of test, test-gap, stand-in, refactor`. In `goal_prompt_problems`, the "omits" rule becomes `not _settled(state)` and prints the row's own word (identical text for Pending; Done and Blocked lines untouched).

Add `table_problems(path)`, called first in `check` (after `_pending`, so a missing plan is still refused first). It reports `<id>: status <word> is not one of Pending, Done, Already done, Blocked` for a status outside `STATUSES` (exact match). When the Execution Order table has rows, it reports `<id>: has no Execution Order row, so no batch would run it` for an unsettled ticket, `<id>: has no Execution Order row` for a settled one, and `<id>: has an Execution Order row and no Completion Status row`. Repair the F29 fixture: in `SECTION` of the test file, `**Skill:** none` and a `**Docs:** none` line. Rebuild with `make guard`. Reword overview criteria 1 and 2 to: plan-check exits 0 on a plan no run has started, and on a plan whose tickets have finished it reports each settled ticket the goal prompt still lists.

**RED:** `test_plan_check_names_an_unsettled_ticket_that_has_no_execution_order_row`, `test_plan_check_names_a_settled_ticket_that_has_no_execution_order_row`, `test_plan_check_names_an_execution_order_row_that_has_no_completion_status_row`, `test_plan_check_names_a_status_the_workflow_does_not_write_and_still_checks_the_ticket` (3 cases), `test_plan_check_names_an_unsettled_ticket_the_goal_prompt_omits_whatever_its_status_word`, `test_plan_check_names_a_type_the_workflow_does_not_define` (3), `test_plan_check_holds_a_test_type_in_backticks_or_capitals_to_the_test_ticket_lines` (3), plus two pins that pass before and after: `test_plan_check_skips_the_section_of_a_ticket_that_is_already_done`, `test_plan_check_accepts_each_type_the_workflow_defines` (3). Command: `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_plan_check.py -q -p no:cacheprovider -k "execution_order_row or does_not_write or already_done or whatever_its_status_word or does_not_define or backticks_or_capitals or each_type_the_workflow"`
**RED files:** runtime/tests/test_guard_plan_check.py
**Proved:** failed 13 of 17 before (the 4 passing are the two pins), passed 17 of 17 with a throwaway implementation

**Acceptance criteria:**
- [ ] The 17 cases pass: the RED command above
- [ ] The whole file passes, the six ticket 525 tests included with the repaired `SECTION`: `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_plan_check.py -q -p no:cacheprovider`
- [ ] The archive is rebuilt: `make guard && make guard-check`
- [ ] Step 6 still orders plan-check before the commit: `bash scripts/test-command-rules.sh`
- [ ] The overview no longer claims exit 0 on both real plans: `! grep -n "exits 0 on this spec's own plan" docs/specs/todo/plan-checks/overview.md`
- [ ] The repository's `verify` commands pass

**RED test code:** in `red/plan-checks-rv-3.md` beside this plan, with the planning evidence. Read it when this ticket starts.

### plan-checks-rv-5: a broken goal setting is refused, and an unusual one is shown before launch
**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** `plugin/commands/spec/review.md` and `plugin/commands/spec/complete.md` (run `guard launch <spec-name>`); `plugin/references/specs/launch.md` (the settings the guard checks); `docs/GOAL_RUNS.md` (the stale copy instruction, warnings and refusals); `docs/operations/configuration.md` (the `goal.*` rows); `docs/architecture/api-reference.md` (launch and run-batches); `docs/security/security.md` (settings)
**Depends on:** none
**Type:** test

Found by the review of ticket 531. `runtime/ticket_guard/batches.py::claude_args` builds the flags of `guard launch` and `guard run-batches` from `goal.*` settings, with the same code v0.5.4 shipped. A `goal.deny` or `goal.allow` written as a string printed one flag per character; a batch size below 1 printed a wrong batch; a `goal.extraArgs` entry of `--` turned every deny rule into prompt text; nothing showed the owner a non-default permission mode.

**Planning decisions (these outrank the text below):**
- The owner chose on 2026-12-08 to refuse only what is already broken and to warn on the rest, so no v0.5.4 config that works is refused.
- Refused, one line each, for both commands: `goal.deny` or `goal.allow` that is not a list of strings; a batch size below 1 or one that is no number; a `goal.extraArgs` entry that is exactly `--`.
- A `goal.batchSize` that v0.5.4 turned into a number (`"2"`, `2.5`, `true`) keeps working.
- Warned on stderr, command unchanged: a `goal.permissionMode` other than the default, and a `goal.extraArgs` that is not empty.

In `batches.py` add `_strings` and `_batch_size` and call them from `claude_args`, `launch` and `run_batches`; print the warnings after every check has passed.

**RED:** the new cases at the end of the batches test file, and four assertions in the command rules suite; `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_batches.py -q -p no:cacheprovider`
**RED files:** runtime/tests/test_guard_batches.py, scripts/test-command-rules.sh
**Proved:** failed 63 of 79 pytest cases and 4 of 4 shell assertions before (the others are pins), passed all with a throwaway implementation
**Acceptance criteria:**
- [ ] The batches test file passes: the RED command
- [ ] `bash scripts/test-command-rules.sh`, `bash scripts/test-review-wiring.sh`, `bash scripts/test-command-docs.sh` and `CI=1 bash scripts/test-launch-command.sh` report 0 failed
- [ ] The whole guard suite passes: `make guard-test`
- [ ] The archive is rebuilt: `make guard && make guard-check`

### plan-checks-rv-4: the failed-test check never trusts a folder it did not follow
**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** `plugin/skills/ticket-guard/references/hooks-and-commands.md` (RED row) and `docs/architecture/api-reference.md` (`run red` steps): the list of command shapes and the partial-list rule; `plugin/commands/ticket/execute.md` and `docs/workflow/ticket-execute.md` where they repeat that list
**Depends on:** none
**Type:** test

Found by the recheck of plan-checks-rv-2. That fix made one shape worse than its parent: a folder change inside a quoted one-string command (`sh -c 'cd pkg && pytest ...'`) refused a correct RED, and in the reverse layout recorded an unrelated failure as checked. Its `-s` rule also matched pytest's capture flag, and any bracket or semicolon anywhere in the command switched the check off.

**Planning decisions (these outrank the text below):**
- The owner's direction of 2026-12-08 is to fix regressions. The rule: never refuse a correct RED because of a folder the guard did not follow, never record an unrelated failure as checked, and keep refusing the plain cases the parent refused.
- A `cd`, `pushd` or `chdir` word anywhere other than the one leading `cd <dir> &&` means not sure, whatever precedes it. `-s`, `-t` and a positional start folder count only for `unittest discover`. A bracket, semicolon or backtick counts only outside quotes.
- An unquoted `;` stays a not-sure case, so `pytest tests; python -m unittest nosuchmod_x` is recorded `not checked` and not refused.
- When the guard is sure of the folder and resolves a failing test to a file the ticket did not change, it refuses, even if another failing name could not be mapped.
- The tests are a new file, since the file that holds the rv-2 tests is frozen for earlier tickets.

In `runtime/ticket_guard/runs.py`, split the folder decision out of `_failed_tests` into `_run_folder(command)`; `_failed_tests` returns the resolved tests and whether every name mapped, and `red` refuses on any resolved stray.

**RED:** the six tests (48 cases) in the new file; `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_red_folder.py -q -p no:cacheprovider`
**RED files:** runtime/tests/test_guard_red_folder.py
**Proved:** failed 33 of 48 before (the other 15 are controls), passed 48 of 48 with a throwaway implementation
**Acceptance criteria:**
- [ ] The new tests pass: the RED command
- [ ] The whole guard suite passes with no earlier test edited: `make guard-test`
- [ ] The archive is rebuilt: `make guard && make guard-check`

### plan-checks-rv-6: the failed-test check runs only for a command it fully recognises
**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** `plugin/skills/ticket-guard/references/hooks-and-commands.md` (RED row), `plugin/commands/ticket/execute.md`, `docs/architecture/api-reference.md` (`run red` steps), `docs/architecture/data-model.md`, `docs/security/authorization.md`, `docs/GOAL_RUNS.md` (RED record row), `docs/security/security.md` (a Known limits entry): the recognised forms in place of the list of doubtful shapes
**Depends on:** none
**Type:** test

Three fixes (532, rv-2, rv-4) each listed the command shapes for which the guard is not sure which folder a test runner ran in, and each recheck found more: any shape not on the list fell through to "ran at the repository root", so a correct RED could be refused.

**Planning decisions (these outrank the text below):**
- The owner chose on 2026-12-08 to invert the default: the unrelated-failure check runs only for a command the guard fully recognises, and every other command is accepted and recorded `failed tests: not checked`.
- Recognised: an optional leading `cd <plain relative folder> &&`, then exactly one of `pytest`, `py.test`, `python -m pytest`, `python3 -m pytest`, `python3.<n> -m pytest`, `python -m unittest`, `python3 -m unittest`, with positional paths and a short fixed list of options. An interpreter named by path, `uv run`, a shell wrapper, an environment assignment, `unittest discover` and any other option are not recognised.
- A leading `cd` is not recognised while `CDPATH` is set, unless the folder starts with `./`.
- Message texts, the `failed_tests` field and the summary line do not change.
- Executed attended. Nine existing tests in three files name the interpreter by path, which the rule does not recognise; their expectations change from a checked list or a refusal to `not checked`, and they are renamed to say so. The owner's decision above is the reason given to the tamper scan. Each lost behaviour is covered again in the new file with a plain command.

Rewrite `runtime/ticket_guard/runs.py::_run_folder` as a recogniser that returns the folder for a plain command and nothing otherwise.

**RED:** `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_red_recognised.py tests/test_guard_red_folder.py tests/test_guard_hooks.py tests/test_guard_boundary.py -q -p no:cacheprovider`
**RED files:** runtime/tests/test_guard_red_recognised.py, runtime/tests/test_guard_red_folder.py, runtime/tests/test_guard_hooks.py, runtime/tests/test_guard_boundary.py
**Proved:** failed 108 of 427 before, passed 427 of 427 with a throwaway implementation
**Acceptance criteria:**
- [ ] The four test files pass: the RED command
- [ ] The whole guard suite passes: `make guard-test`
- [ ] The archive is rebuilt: `make guard && make guard-check`
- [ ] `bash scripts/test-command-docs.sh` and `bash scripts/test-command-rules.sh` report 0 failed

### plan-checks-rv-7: `uv run` and `poetry run` before a plain runner are recognised
**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** every doc that lists the recognised forms: `plugin/skills/ticket-guard/references/hooks-and-commands.md` (RED row), `plugin/commands/ticket/execute.md`, `plugin/skills/ticket-guard/SKILL.md`, `docs/workflow/ticket-execute.md`, `docs/architecture/api-reference.md`, `docs/GOAL_RUNS.md`, `docs/security/security.md` (Known limits), where they name `uv run` as not recognised or list the forms
**Depends on:** none
**Type:** test

After rv-6 the unrelated-failure check runs only for a bare `pytest`, `python -m pytest` or `python -m unittest` command, so it never ran for a uv or poetry project.

**Planning decisions (these outrank the text below):**
- The owner chose on 2026-12-08 to add the two exact prefixes. `uv run` or `poetry run` directly before a recognised runner call, with no option between the words, is recognised. Any option of `uv` or `poetry` (before or after `run`), and a doubled prefix, are not recognised.
- Executed attended. It removes the two entries `uv run` and `poetry run` from the not-recognised cases rv-6 recorded; the owner's decision above is the reason given to the tamper scan.

In `runtime/ticket_guard/runs.py::_run_folder`, drop one leading `uv run` or `poetry run` pair before the runner is matched.

**RED:** the new cases; `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_red_recognised.py -q -p no:cacheprovider`
**RED files:** runtime/tests/test_guard_red_recognised.py
**Acceptance criteria:**
- [ ] The test file passes: the RED command
- [ ] The whole guard suite passes: `make guard-test`
- [ ] The archive is rebuilt: `make guard && make guard-check`

### plan-checks-rv-8: a recognised command holds only plain characters
**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** the docs that list what makes a command not recognised: `plugin/skills/ticket-guard/references/hooks-and-commands.md` (RED row), `plugin/commands/ticket/execute.md`, `docs/architecture/api-reference.md` (`run red` steps)
**Depends on:** none
**Type:** test

Found by the recheck of rv-6 and rv-7. In a one-string command the shell expands braces and wildcards after the guard has read the words, so `python -m unittest d{iscover,/tests}` read as one plain module name while the runner got `discover d/tests`. The list of shell characters left out braces, wildcards, brackets and the tilde.

**Planning decisions (these outrank the text below):**
- The owner chose on 2026-12-08 to allow only plain characters. A word of a recognised command holds only letters, digits and `_ . / : = , + - @`; the value of `-k`, `-m` or `-p` may also hold spaces. Any other character makes the command not recognised. This replaces the list of shell characters.
- Some valid node ids therefore go unchecked.

In `runtime/ticket_guard/runs.py::_run_folder`, test every word against the plain set in place of `SHELL_CHARS`.

**RED:** the new cases; `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_red_recognised.py -q -p no:cacheprovider`
**RED files:** runtime/tests/test_guard_red_recognised.py
**Acceptance criteria:**
- [ ] The test file passes: the RED command
- [ ] The whole guard suite passes: `make guard-test`
- [ ] The archive is rebuilt: `make guard && make guard-check`

### plan-checks-rv-9: four doc statements the owner ruled to correct at triage
**Skill:** fullstack-dev-skills:code-documenter
**Docs:** `plugin/agents/test-writer.md`, `docs/architecture/api-reference.md`, `docs/security/authorization.md`, `docs/TRACKER_SETUP.md`, `plugin/references/adapters/operations.md`
**Depends on:** none
**Type:** stand-in

Doc corrections for the review's F21, F22, F24 and F28, ruled by the owner at triage on 2026-12-07. No guard code changes.

**Planning decisions (these outrank the text below):**
- The owner ruled these four rows as fixes; the other open warnings of this spec's review are wontfix. Executed attended.

1. `plugin/agents/test-writer.md`: the rule that every brief names a procedure file states the `spec:create` brief as its exception, so the two bullets no longer disagree.
2. `docs/architecture/api-reference.md`: the sentence that every run record carries `duration_s` excepts a RED refused before its command ran (`runtime/ticket_guard/runs.py::red`).
3. `docs/security/authorization.md`: the list of places a command decides on the mode names `runtime/ticket_guard/files.py::set_patterns`.
4. `docs/TRACKER_SETUP.md` and `plugin/references/adapters/operations.md`: the config key tables gain a row for `guard.verifyWarnSeconds` (default 90, `runtime/ticket_guard/settings.py::DEFAULTS`).

**RED:** `guard run red --type stand-in -- "grep -q 'guard.verifyWarnSeconds' docs/TRACKER_SETUP.md && grep -q 'guard.verifyWarnSeconds' plugin/references/adapters/operations.md && grep -q 'files.py::set_patterns.*the places a command decides on the mode' docs/security/authorization.md && grep -q 'except a RED refused before its command ran' docs/architecture/api-reference.md && grep -q 'Except for a .spec:create. brief' plugin/agents/test-writer.md"`
**RED files:** none
**Acceptance criteria:**
- [ ] The stand-in check passes
- [ ] `make validate` reports 0 errors
- [ ] Every shell suite in `verify` passes
- [ ] `guard docs-check` prints `docs consistent`

### plan-checks-rv-10: an empty goal.deny or goal.allow reads as unset again, as in v0.5.4
**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** `docs/operations/configuration.md` (the `goal.allow` and `goal.deny` rows), `CHANGELOG.md`, and each doc that says any value other than a list is refused
**Depends on:** none
**Type:** test

plan-checks-rv-5 made `runtime/ticket_guard/batches.py::_strings` refuse every value of `goal.deny` and `goal.allow` that is not a list of strings. Released v0.5.4 read `false`, `0`, `{}` and `""` as nothing set (`settings.get(...) or []`), so a user's config with one of those values stops `guard run-batches` and `guard launch` on upgrade.

**Planning decisions (these outrank the text below):**
- The owner chose on 2026-12-07 to relax this: an empty value (`None`, `false`, `0`, `{}`, `""`, `[]`) reads as unset, with no warning. A non-empty string, a number other than 0, a non-empty object and a list holding a non-string stay refused, since v0.5.4 turned a string into one flag per character.
- Executed attended. It removes the `""` and `False` cases from `test_a_goal_rule_setting_that_is_not_a_list_of_strings_is_refused`, which plan-checks-rv-5 recorded; the owner's decision above is the reason given to the tamper scan.

In `_strings`, return `[]` for any falsy value before the list check, and say why in the docstring.

**RED:** the new test `test_an_empty_goal_rule_setting_reads_as_unset`, parametrized over `launch` and `run-batches`, `deny` and `allow`, and the values `""`, `False`, `0`, `{}` and `[]`; `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_batches.py -q -p no:cacheprovider`
**RED files:** runtime/tests/test_guard_batches.py
**Proved:** failed 16 of 161 before, passed 161 of 161 with a throwaway implementation
**Acceptance criteria:**
- [ ] The batches test file passes: the RED command
- [ ] The whole guard suite passes: `make guard-test`
- [ ] The archive is rebuilt: `make guard && make guard-check`
- [ ] `make validate` reports 0 errors

---

## Proposed tracker changes

Changes `spec:create` may not make on its own (create, split, close, transition, membership, labels), new issues a goal run found, and debt follow-ups. Nothing here is written to the tracker until the owner approves it, usually at `spec:complete`.

| # | Change | Plain example | Files | Duplicate check |
|---|--------|---------------|-------|-----------------|
| 1 | New issue: `plan-check`'s fence handling misreads a four-backtick fence that holds a three-backtick one | A plan that quotes a Markdown example with its own fence | runtime/ticket_guard/plan.py | None |
| 2 | New issue: `guard test-files` shows files the patterns match, never files they miss | Shell suites under the default patterns stay invisible to the owner | runtime/ticket_guard/files.py | 526 catches a missed file only when a plan names it |
| 3 | New issue: `guard test-files --set` is allowed in attended mode while a ticket is open | Changing patterns mid-ticket shifts what the tamper scan sees | runtime/ticket_guard/files.py | None |
| 4 | New issue: the failed-test reader cannot recover a folder change made inside a script or a make target | Such paths end as `not checked` | runtime/ticket_guard/runs.py | None |
| 5 | Existing plans under `docs/specs/todo/` need `RED files:` and `Proved:` lines before `plan-check` passes on their Pending tickets | The `intake` and `workflow-rewrite` specs | docs/specs/todo/ | None |
| 6 | New issue: `docs/domain/features.md` has no feature row or paragraph for the plan checks this spec adds (`guard plan-check`, and later `guard launch` and `guard test-files`) | A reader of the feature catalog does not learn that a plan is checked before it is committed | docs/domain/features.md | None; found in ticket 524's docs pass, the plan's Docs lines do not list the file |
| 7 | New issue: a plan's RED test code that carries a skip marker (`pytest.skip(`, `@pytest.mark.skipif`) blocks its ticket in a goal run, because the tamper scan flags the added skip and goal mode takes no `--reason`; planning does not catch it | Ticket 531 passed every check and was blocked on the win32 `skipif` of the plan's own test; ticket 532's tests were written without their two `pytest.skip("needs sh")` guards to avoid the same block | runtime/ticket_guard/boundary.py, plugin/commands/spec/create.md | None; 530 proves a planned test fails and passes, not that the tamper scan accepts it |
| 8 | New issue: `guard current-state --check` prints `stale` right after a ticket commit that recompiled `docs/current-state.json` in that same commit | Tickets 524 and 528 compiled the file with `--check` printing `fresh` before the commit; after it, `guard docs-drift` gains rows for docs that cite `cli.py::add_parser` and were verified earlier, so the compiled drift list no longer matches | runtime/ticket_guard/currentstate.py, runtime/ticket_guard/docs.py | None; a compile made before the commit cannot hold drift the commit itself creates |
| 9 | New issue: a fix ticket whose `RED files:` are test files an earlier ticket of the same spec froze cannot run in a goal run, and neither planning nor `plan-check` says so | plan-checks-rv-2 and plan-checks-rv-3 were both blocked at their first test edit: the hook answered `frozen after RED for earlier ticket 532` (and 529, 524) | runtime/ticket_guard/hooks.py, runtime/ticket_guard/plan.py, plugin/commands/spec/review.md | None; the freeze of earlier tickets' tests came with `6b740f9`, and 526 checks only that a RED file matches the test patterns |
| 10 | New issue: `guard block --question` numbers a new Open questions row by counting rows, so it repeats a number when the table does not start at 1 | This plan's table held rows 2 and 3; the row added for plan-checks-rv-2 is numbered 3 as well | runtime/ticket_guard/plan.py | None |
| 11 | New issue: decide which plan-check line rules apply to `test-gap` tickets | details in the owner's notes | runtime/ticket_guard/plan.py | None found |

---

## Open questions

Questions a skill or ticket needed answered that no one could answer during the run. Each blocks its ticket as `Blocked: question`; a goal run adds the row with `guard block <ticket> "question: ..." --question "<question>"`.

| # | Ticket | Question | Asked by |
|---|--------|----------|----------|
| 2 | 524, 528 | Found after the commits: `guard current-state --check` prints `stale` at the run's final HEAD, though each ticket saw `fresh` before its commit. The ticket commits changed symbols that five older docs cite (`architecture/data-model.md`, `architecture/external-integrations.md`, `architecture/file-tree.md`, `domain/features.md`, `domain/glossary.md`), so `guard docs-drift` lists rows the compiled file lacks. Recompiling needs its own commit (`spec:current` makes `docs(system): compile current state`), which this run may not add. Should the owner run `spec:current` before `spec:review`, and should the two tickets' `fresh` criterion be read as holding before the commit only? | goal |
| 3 | 531 | Found after the commit: (a) `guard current-state --check` prints `stale` at HEAD, as in row 2. Ticket 531 saw `fresh` before its commit, and the check already printed `stale` at the run's start SHA `828cb62`; the ticket's commit changed `runtime/ticket_guard/batches.py::run_batches`, which `architecture/external-integrations.md` cites, so `guard docs-drift` lists a reason the compiled file lacks. Recompiling needs its own commit, which this run may not add. (b) `docs/domain/features.md` gained a `Launch command` section, but its Summary table has no row for it and its Accuracy audit has no entry for ticket 531. Should the owner run `spec:current` before `spec:review`, and should the two missing lines in `features.md` become a fix ticket in `spec:review`? | goal |
| 3 | plan-checks-rv-2 | plan-checks-rv-2 names runtime/tests/test_guard_hooks.py and runtime/tests/test_guard_boundary.py as its RED files, and the hook freezes both for earlier tickets 532 and 529, so a goal run cannot add the tests. Should the ticket run attended, where each edit is approved as an amendment, or be re-planned with its tests in new files? | goal |
| 4 | plan-checks-rv-3 | plan-checks-rv-3 names runtime/tests/test_guard_plan_check.py as its only RED file and must also change that file's SECTION fixture, and the hook freezes the file for earlier ticket 524, so a goal run cannot write the tests. Should the ticket run attended, where each edit is approved as an amendment, or be re-planned (new tests in a new file, and the SECTION repair approved by the owner)? | goal |
