# Current state and drift implementation plan

**Spec:** current-state-and-drift
**Status:** Approved 2026-12-07

## Summary

| Metric | Value |
|--------|-------|
| **Tickets** | 10 |
| **Branch** | `spec/current-state-and-drift` |
| **Verification** | Per ticket: `verify` in `.claude/workflow-config.json` (everything except `scripts/test-eval-intake.sh`, about 50 seconds). Once at the end of the run: `make test` |

---

## Completion Status

| Ticket | Status | Completed Date | Notes |
|--------|--------|----------------|-------|
| 506 | Done | 2026-12-07 | RED `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_boundary.py -q -p no:cacheprovider -k regex_test_call` exit 1; GREEN `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_boundary.py -q -p no:cacheprovider` exit 0; tests sha256 8efb7e028401 (1 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags. Deviation: the clean re-run needed `diff.context=2` set in the local git config for that one command (see Proposed tracker changes 8) |
| 507 | Done | 2026-12-07 | RED `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_current_state.py -q -p no:cacheprovider -k intake_template` exit 1; GREEN `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_current_state.py -q -p no:cacheprovider` exit 0; tests sha256 ca1bfdc8ea28 (1 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags |
| 508 | Done | 2026-12-07 | RED `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_docs.py -q -p no:cacheprovider -k 'squash or missing_from_the_clone'` exit 1; GREEN `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_docs.py -q -p no:cacheprovider` exit 0; tests sha256 5ad823f9d355 (1 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: checked domain/features.md (says the guard lists docs whose cited code changed since their verified: commit and broken links or citations; 508 only excuses the commit that adds a doc and rewords the missing-commit line, neither of which the doc states), domain/glossary.md (defines Drift as cited code changed since verified:, outside the workflow; still true, 508 only stops counting the commit that adds the doc as a hand edit); `docs/current-state.json` recompiled, `current-state --check` prints `fresh` |
| 520 | Done | 2026-12-07 | Attended, between goal runs, on the owner's instruction. RED `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_block.py tests/test_guard_boundary.py -q -p no:cacheprovider -k "blank_line or binary_file"` exit 1 (3 failed); GREEN the same command exit 0 (3 passed), whole guard suite 437 passed |
| 509 | Done | 2026-12-07 | RED `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_docs.py tests/test_guard_current_state.py -q -p no:cacheprovider -k "note or redefined or another_definition or still_flags or schema_2 or carry_reasons or schema_1"` exit 1; GREEN `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_docs.py tests/test_guard_current_state.py -q -p no:cacheprovider` exit 0; tests sha256 70f1aa2cbae2 (2 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated architecture/api-reference.md, domain/features.md, domain/glossary.md, v0.5.0-restructure-plan.md; checked architecture/data-model.md (listed only as related to a changed doc; searched it for drift, notes, sources patterns and the schema number, and it states none of what 509 changes), domain/user-model.md (listed only as related to a changed doc; searched it for drift, notes, sources patterns and the schema number, and it states none of what 509 changes), flows/user-flow.md (listed only as related to a changed doc; searched it for drift, notes, sources patterns and the schema number, and it states none of what 509 changes), security/authorization.md (listed only as related to a changed doc; searched it for drift, notes, sources patterns and the schema number, and it states none of what 509 changes), security/security.md (listed only as related to a changed doc; searched it for drift, notes, sources patterns and the schema number, and it states none of what 509 changes), system-description.md (listed only as related to a changed doc; it names doc drift and the current-state compile as guard duties without saying how drift is matched or which schema the file has, so it still holds); `docs/current-state.json` recompiled at schema 2, `current-state --check` prints `fresh`. Deviations: `plugin/references/intake/rules.md` also updated, since its line on `docs-drift` said a `sources` glob match is drift; `_defines` also matches `name()` at line start (a shell function); RED ran through `bash -c` so the guard could `cd runtime` |
| 510 | Done | 2026-12-07 | RED `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_docs.py -q -p no:cacheprovider -k "example"` exit 1; GREEN `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_docs.py -q -p no:cacheprovider` exit 0; tests sha256 50303be69a02 (1 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated WORKFLOW_COMMANDS.md, architecture/api-reference.md, domain/features.md, domain/glossary.md, intake-existing-docs.md, v0.5.0-restructure-plan.md, workflow/spec-complete.md, workflow/spec-current.md; checked architecture/data-model.md (listed only as related to a changed doc; searched it for docs-check, citation and example-citations and it has no line on any of them), domain/user-model.md (listed only as related to a changed doc; searched it for docs-check, citation and example-citations and it has no line on any of them), flows/user-flow.md (listed only as related to a changed doc; searched it for docs-check, citation and example-citations and it has no line on any of them), security/authorization.md (listed only as related to a changed doc; searched it for docs-check, citation and example-citations and it has no line on any of them), security/security.md (listed only as related to a changed doc; searched it for docs-check, citation and example-citations and it has no line on any of them), system-description.md (listed only as related to a changed doc; searched it for docs-check, citation and example-citations and it has no line on any of them); `guard docs-check` prints `docs consistent`, exit 0. Deviation: RED ran through `bash -c` so the guard could `cd runtime` |
| 505 | Done | 2026-12-07 | RED `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_current_state.py -q -p no:cacheprovider -k "check"` exit 1; GREEN `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_current_state.py -q -p no:cacheprovider` exit 0; tests sha256 8a9f8748f89c (1 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated COMMON_GROUND.md, architecture/api-reference.md, workflow/spec-create.md, workflow/spec-diff.md, workflow/spec-triage.md; checked architecture/data-model.md (listed only as related to api-reference.md; searched it for current-state, fresh and stale and it has no line on how the freshness check decides), domain/features.md (cites currentstate.py::build, which 505 does not change (check now calls it]; its drift paragraph says nothing on how current-state --check decides), domain/glossary.md (cites currentstate.py::build for the Current state term; build is unchanged and the definition (components, open findings and drift] still holds), domain/user-model.md (listed only as related to api-reference.md; searched it for current-state, fresh and stale and it has no line on how the freshness check decides), flows/user-flow.md (listed only as related to api-reference.md; searched it for current-state, fresh and stale and it has no line on how the freshness check decides), security/authorization.md (its OP-022 row says the command writes current-state.json unless --check; --check still writes nothing), security/security.md (listed only as related to api-reference.md; searched it for current-state, fresh and stale and it has no line on how the freshness check decides), system-description.md (names the current-state compile and its freshness check as guard duties without saying what the check compares, so it still holds); `docs/current-state.json` recompiled with the rebuilt archive (no change), `current-state --check` prints `fresh`, `guard docs-check` exit 0. Deviations: the `-k "check"` run prints 12 passed, not 11, because 509 added `test_check_says_stale_for_a_file_written_at_schema_1`; `docs/workflow/spec-diff.md` also updated, since it states the rule `plugin/commands/spec/diff.md` now follows; `spec/diff.md` now runs `guard current-state --check` in place of comparing the SHA by hand; changed file names are split by line, so a name with a space survives; RED ran through `bash -c` so the guard could `cd runtime` |
| 511 | Done | 2026-12-07 | RED `bash scripts/test-command-rules.sh` exit 1; GREEN `bash scripts/test-command-rules.sh` exit 0; tests sha256 3de84d3b44b1 (1 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated WORKFLOW_COMMANDS.md, workflow/intake-create-system-description.md, workflow/spec-current.md; `bash scripts/test-command-docs.sh` exit 0 (110 passed); `guard docs-check` exit 0; the 510 sentences in `current.md` are unchanged in the word diff. Deviations: the suite ends `Results: 239 passed, 0 failed`, not 236, because the baseline grew from 222 to 225 after the plan was written; the assertions went in before the `docs:verify` block, after the lines 510 added; the `spec-current.md` page sentence on `docs-check` was split in two to hold the new clause |
| 513 | Done | 2026-12-06 | RED `bash -c cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/test_intake_owasp.py -q -p no:cacheprovider` exit 1; GREEN `bash -c cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/test_intake_owasp.py -q -p no:cacheprovider` exit 0; tests sha256 e3abface107c (1 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated architecture/file-tree.md, intake-findings.md, operations/configuration.md, system-description.md; checked architecture/api-reference.md (listed only as related to a changed doc; searched it for the removed script, PyYAML and the scripts' imports and it names none of them), architecture/data-model.md (listed only as related to a changed doc; searched it for the removed script, PyYAML and the scripts' imports and it names none of them), architecture/external-integrations.md (listed only as related to a changed doc; searched it for the removed script, PyYAML and the scripts' imports and it names none of them), domain/features.md (listed only as related to a changed doc; searched it for the removed script, PyYAML and the scripts' imports and it names none of them), domain/glossary.md (listed only as related to a changed doc; searched it for the removed script, PyYAML and the scripts' imports and it names none of them), domain/user-model.md (listed only as related to a changed doc; searched it for the removed script, PyYAML and the scripts' imports and it names none of them), flows/user-flow.md (listed only as related to a changed doc; searched it for the removed script, PyYAML and the scripts' imports and it names none of them), operations/analytics-events.md (listed only as related to a changed doc; searched it for the removed script, PyYAML and the scripts' imports and it names none of them), security/authorization.md (listed only as related to a changed doc; searched it for the removed script, PyYAML and the scripts' imports and it names none of them), security/security.md (listed only as related to a changed doc; searched it for the removed script, PyYAML and the scripts' imports and it names none of them); `docs/current-state.json` recompiled, `current-state --check` prints `fresh`. Deviation: the no-reference grep prints three lines, not two, because the plan's own test names the script in its comment and in its assert |
| 512 | Done | 2026-12-07 | RED `bash -c ! uv run -q --no-project --python '>=3.11' plugin/runtime/guard.pyz docs-drift \| grep -E '^(architecture/(api-reference\|data-model\|external-integrations\|file-tree)\|domain/(features\|glossary\|user-model)\|security/(authorization\|security)\|operations/configuration)\.md '` exit 1; GREEN `bash -c ! uv run -q --no-project --python '>=3.11' plugin/runtime/guard.pyz docs-drift \| grep -E '^(architecture/(api-reference\|data-model\|external-integrations\|file-tree)\|domain/(features\|glossary\|user-model)\|security/(authorization\|security)\|operations/configuration)\.md '` exit 0; tests sha256 e3b0c44298fc (0 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated architecture/api-reference.md, architecture/data-model.md, architecture/external-integrations.md, architecture/file-tree.md, domain/features.md, domain/glossary.md, domain/user-model.md, operations/configuration.md, security/authorization.md, security/security.md; checked flows/user-flow.md (listed only as related to changed docs; searched it for the corrected statements [refactor RED, hook errors, tally, the uv lookup, eval targets] and it states none of them), operations/analytics-events.md (listed only as related to external-integrations.md; searched it for the inbound dispatch event, the uv lookup and the programs the guard starts, and it states none of them), system-description.md (checked by a read-only agent against the code: its nine component rows and its lines on drift, the current-state compile and the hooks still hold, and nothing corrected in the ten docs contradicts it. One stale statement unrelated to this ticket [it counts two open specs, there are three] is listed as pending for spec:current, which edits no doc under a goal); `docs/current-state.json` recompiled, `current-state --check` prints `fresh`; `guard docs-check` prints `docs consistent`; 10 docs carry `verified: 606a0ea` and a new audit entry. Authorization second pass: 89 cells derived, 4 disagreements, 4 matrix cells corrected, 18 other defects reported, 0 new findings. Deviations: each doc was audited by a read-only `code-reader` agent and every reported mismatch was checked against the code in the main session before the edit; the four disagreements were settled from the code and the tests, with no probe of the running guard; the 18 other reports were not probed or filed (Proposed tracker changes 19); `docs/intake-findings.md` is unchanged; the stop hook counted one failed GREEN while the agents ran (Proposed tracker changes 20); `system-description.md` has one pending change (Proposed tracker changes 21) |
| current-state-and-drift-rv-2 | Done | 2026-12-07 | RED `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_block.py tests/test_guard_boundary.py -q -p no:cacheprovider -k "exact_bytes or textconv or does_not_apply"` exit 1; GREEN `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_block.py tests/test_guard_boundary.py -q -p no:cacheprovider` exit 0; tests sha256 40508c81cb3f (2 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: checked architecture/data-model.md (its Blocked save section says the diff against the start SHA is written by _save_and_restore before the reset and names the two kept files; all still true, and it says nothing on text or bytes. rerun and require_path_segment are cited for facts this ticket leaves alone), architecture/external-integrations.md (git still runs as a subprocess through gitutil.py::git, a failed call still raises a GuardError with git's message, and other modules still call git with subprocess.run directly; the new git_bytes helper sits in the same module and fails the same way), domain/features.md (cites boundary.py::rerun as the clean-worktree rerun; it still is, only the patch now travels as bytes), intake-findings.md (cites _save_and_restore as a place a ticket name joins a path; the require_path_segment call there is unchanged), operations/configuration.md (the verify row says rerun reads the verify commands, falling back to the last GREEN; that code is unchanged), security/security.md (cites require_path_segment, whose body this ticket does not change; the diff only touches lines beside it in gitutil.py). Both files whole: 65 passed; `grep -rn "raw=" runtime/ticket_guard` prints nothing. Deviation: RED ran through `bash -c` so the guard could `cd runtime` |
| current-state-and-drift-rv-1 | Done | 2026-12-07 | RED `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_boundary.py -q -p no:cacheprovider -k "namespaced_test_case or still_raises_no_flag"` exit 1; GREEN `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_boundary.py -q -p no:cacheprovider` exit 0; tests sha256 46561413b48c (1 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags. RED command after the fix: 15 passed; whole file 53 passed, not 52, because rv-2 added one test; `git diff 35a0aed -- runtime/tests/test_guard_boundary.py \| grep -c '^-[^-]'` prints 0. Deviations: the first clean re-run failed once in `make guard-test` on `test_boundary_ticket_and_start_come_from_evidence_without_marker`, a test this ticket does not touch; it passed in eight repeats and in the second clean re-run (Proposed tracker changes 22); RED ran through `bash -c` so the guard could `cd runtime` |
| current-state-and-drift-rv-3 | Done | 2026-12-07 | RED `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_boundary.py -q -p no:cacheprovider -k "patterns"` exit 1; GREEN `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_boundary.py -q -p no:cacheprovider` exit 0; tests sha256 72a7f786b3f4 (1 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated architecture/api-reference.md, domain/features.md, domain/glossary.md, operations/configuration.md, security/authorization.md; checked architecture/data-model.md (names tamper_scan only in its list of evidence events and lists no fields for that record, so the new patterns field contradicts nothing), architecture/external-integrations.md (listed only as related to a changed doc; searched it for the tamper scan, test patterns and testPatterns and it has no line on any of them), architecture/file-tree.md (cites settings.py::DEFAULTS for the default specsRoot; DEFAULTS is unchanged, only load and get gained an optional sha), domain/user-model.md (listed only as related to a changed doc; searched it for the tamper scan, test patterns and testPatterns and it has no line on any of them), flows/user-flow.md (listed only as related to a changed doc; searched it for the tamper scan, test patterns and testPatterns and it has no line on any of them), security/security.md (cites boundary.py::scan and tamper_scan as after-the-fact checks run by ticket:complete, and settings.py::load as rejecting a file that is not JSON; all three still hold, and load rejects a committed copy the same way), system-description.md (names the tamper scan as a guardrail on unattended work without saying which patterns it reads, so it still holds). RED command after the fix: 8 passed; whole file 61 passed. Deviations: `domain/features.md` and `domain/glossary.md` also updated, since each lists what the tamper scan flags; RED ran through `bash -c` so the guard could `cd runtime` |
| current-state-and-drift-rv-4 | Done | 2026-12-07 | RED `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_docs.py -q -p no:cacheprovider -k "plan_waivers or each_waiver"` exit 1; GREEN `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_docs.py -q -p no:cacheprovider` exit 0; tests sha256 3074550a5b13 (1 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: checked domain/glossary.md (cites docs.py::mark_checked for the Waiver term, a doc recorded as checked with a reason; mark_checked is unchanged, and only the docstring of plan_waivers names it). RED command after the fix: 8 passed; whole file 48 passed. Deviation: RED ran through `bash -c` so the guard could `cd runtime` |
| current-state-and-drift-rv-8 | Done | 2026-12-07 | RED `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_tally.py -q -p no:cacheprovider` exit 1; GREEN `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_tally.py -q -p no:cacheprovider && cd .. && bash scripts/test-plugin-tree.sh` exit 0; tests sha256 b634148e65cf (2 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated COMMON_GROUND.md, architecture/api-reference.md, domain/features.md, workflow/common-ground.md; checked architecture/data-model.md (cites cli.py::add_parser for the marker mode choices only; this ticket adds one flag to the tally parser and the doc has no line on tally), architecture/file-tree.md (cites cli.py::add_parser as where each module is wired to a subcommand; still true, no module or subcommand was added), domain/glossary.md (cites cli.py::add_parser for the Guard term, unchanged; its Tally row says the count refuses a missing, repeated or unknown row, which still holds and is only narrower than the new refusals), domain/user-model.md (listed only as related to a changed doc; searched it for tally and the tally parser and it has no line on either), flows/user-flow.md (listed only as related to a changed doc; searched it for tally and the tally parser and it has no line on either), security/authorization.md (cites cli.py::add_parser for the count of subcommands, still 31; the OP-031 row and the tally test it names are unchanged, and --count adds no principal or mode check), security/security.md (listed only as related to a changed doc; searched it for tally and the tally parser and it has no line on either), system-description.md (listed only as related to a changed doc; searched it for tally and the tally parser and it has no line on either). Tally file 23 passed; `bash scripts/test-plugin-tree.sh` 199 passed, 0 failed; the spec's own file prints `30 rows: 30 holds, 0 conflicts, 0 unknown` with `--count 30`. Deviations: RED is the pytest command alone and GREEN adds the shell suite, since the guard records one command; `test_an_empty_table_counts_zero_rows` became the no-mode control the plan names; RED ran through `bash -c` so the guard could `cd runtime` |
| current-state-and-drift-rv-5 | Done | 2026-12-07 | RED `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_review.py -q -p no:cacheprovider -k "however_the_section or well_formed_changed or holds_no_rows"` exit 1; GREEN `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_review.py -q -p no:cacheprovider` exit 0; tests sha256 a23c1b27a323 (1 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated architecture/api-reference.md, workflow/spec-complete.md; checked architecture/data-model.md (listed only as related to api-reference.md; searched it for the changed-assumption section and its reader and it has no line on either), domain/features.md (says the gate refuses while a changed assumption is open and that the owner accepts one with guard decide; both still hold, and the unreadable-row refusals are stated in api-reference.md OP-016), domain/glossary.md (defines Gate as the check that refuses to complete a spec while a blocking row or a Blocked ticket is open; still true, and gate's signature is unchanged), domain/user-model.md (listed only as related to api-reference.md; searched it for the changed-assumption section and its reader and it has no line on either), flows/user-flow.md (listed only as related to api-reference.md; searched it for the changed-assumption section and its reader and it has no line on either), security/authorization.md (listed only as related to api-reference.md; searched it for the changed-assumption section and its reader and it has no line on either), security/security.md (cites review.py::gate as the review gate spec:complete calls before a spec is completed; still true, only the reader of one section changed), system-description.md (listed only as related to api-reference.md; searched it for the changed-assumption section and its reader and it has no line on either). RED command after the fix: 19 passed; whole file 54 passed; ruff check and format clean on both files. Deviations: a table line is one whose first character after leading spaces is `|`, as `guard tally` reads it; refusals print in line order; RED ran through `bash -c` so the guard could `cd runtime` |
| current-state-and-drift-rv-6 | Done | 2026-12-07 | RED `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_review.py tests/test_guard_block.py tests/test_guard_spec_status.py -q -p no:cacheprovider -k "later_commit or removed_in_the_next or missing_from_the_working_tree or block_restores or block_with_start_restores or added_and_restores or first_changed_row or not_a_regular_file or commit_plan_refuses or removed_a_changed_row"` exit 1; GREEN `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_review.py tests/test_guard_block.py tests/test_guard_spec_status.py -q -p no:cacheprovider` exit 0; tests sha256 01cb96934b55 (3 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated architecture/api-reference.md, architecture/data-model.md, domain/features.md; checked domain/glossary.md (defines Gate as the check that refuses to complete a spec while a blocking row or a Blocked ticket is open; still true, gate only gained an optional branch argument), domain/user-model.md (listed only as related to a changed doc; searched it for assumptions.md, commit-plan and the block restore and it has no line on any of them), flows/user-flow.md (listed only as related to a changed doc; searched it for assumptions.md, commit-plan and the block restore and it has no line on any of them), intake-findings.md (cites _save_and_restore as a place a ticket name joins a path, and _gate_passes for where the decisions store lives; the require_path_segment call and the store lookup are unchanged), security/authorization.md (listed only as related to a changed doc; searched it for assumptions.md, commit-plan and the block restore and it has no line on any of them), security/security.md (cites review.py::gate as the review gate spec:complete calls before a spec is completed; still true), system-description.md (says the plan and assumptions.md in the spec folder are committed guard files; still true, and it has no line on what block keeps or what commit-plan refuses). RED command after the fix: 13 passed; the three files whole: 102 passed. Deviations: the reader rv-5 wrote moved to `plan.py::read_changed`, where `review.py`, `block.py` and `plan.commit` all reach it, and `plan.changed_rows` is built on it, per the planning decision; `plugin/references/specs/unattended.md` and `docs/architecture/data-model.md` also updated, since each said block keeps `assumptions.md` as the ticket left it; the OP-016 text in `api-reference.md` also names the removed-row refusal; the removal refusal reads the spec name from the row id; Proposed tracker changes 26 and 27 added; RED ran through `bash -c` so the guard could `cd runtime` |
| current-state-and-drift-rv-7 | Done | 2026-12-07 | RED `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_review.py -q -p no:cacheprovider -k "ruling or changed_row or full_command or only_accepted or carry_the_digest or accepted_blocked_ticket or rewritten"` exit 1; GREEN `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_review.py -q -p no:cacheprovider` exit 0; tests sha256 1c736ae3fcd6 (1 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated architecture/api-reference.md, architecture/data-model.md, domain/features.md, workflow/spec-complete.md, workflow/spec-review.md; checked domain/glossary.md (cites the decisions module for the Owner term and review.py::gate for Gate; the owner still alone records rulings there, and the Decision statuses are unchanged), domain/user-model.md (cites the goal-run refusal in the decisions module as the limit on a goal session; that function is unchanged and still runs before anything else), flows/user-flow.md (listed only as related to a changed doc; searched it for owner rulings and digests and it has no line on how a ruling is bound), intake-findings.md (cites the goal-run refusal in the decisions module in two findings; the function and the tests the findings name are unchanged), security/authorization.md (cites the goal-run refusal in the decisions module for the mode check of the two owner-only commands; it is unchanged, and requiring --spec for a changed-row ruling adds no principal or mode check), security/security.md (says the goal-run refusal guards owner rulings, the status is checked on entry and gate is the review gate; all three still hold, and the digest binding is stated in api-reference.md OP-007), system-description.md (listed only as related to a changed doc; searched it for owner rulings and digests and it has no line on how a ruling is bound). RED command after the fix: 17 passed (12 new and 5 the expression also selects); whole file 71 passed; whole guard suite passed. Deviations: `decide` records a ruling with no digest, and exits 0, for an id that sits on a table line the gate cannot read, because rv-5's frozen case `line break inside a cell` accepts such an id and must pass unchanged; that ruling never counts, since the gate refuses the unreadable line and, once the row is readable, asks for the ruling again; the reader stays in `plan.py::read_changed`, the module `review.py` and `decisions.py` both import, with `decisions.changed_rows(spec_dir)` over it; the history walk moved from `review.py` to `decisions.py::removed_rows` so `decide` can bind a ruling on a removed row; one test added to the plan's twelve, for a removed row restored with other content after the ruling; `docs/architecture/data-model.md` and `docs/domain/features.md` also updated, since the first lists the fields of a decision record and the second shows the accept command; RED ran through `bash -c` so the guard could `cd runtime` |
| current-state-and-drift-rv-9 | Done | 2026-12-07 | RED `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_current_state.py -q -p no:cacheprovider -k "status_cell or component_row or compiled_component or names_the_description_first or build_error"` exit 1; GREEN `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_current_state.py -q -p no:cacheprovider` exit 0; tests sha256 a2318f71b6b4 (1 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated architecture/api-reference.md; checked architecture/data-model.md (listed only as related to api-reference.md; searched it for current-state, stale and fresh and it has no line on what the freshness check compares), domain/features.md (listed only as related to api-reference.md; searched it for current-state, stale and fresh and it has no line on what the freshness check compares), domain/user-model.md (listed only as related to api-reference.md; searched it for current-state, stale and fresh and it has no line on what the freshness check compares), flows/user-flow.md (listed only as related to api-reference.md; searched it for current-state, stale and fresh and it has no line on what the freshness check compares), security/authorization.md (its OP-022 row says the command writes current-state.json unless --check; --check still writes nothing, and the row says nothing on what the check compares), security/security.md (listed only as related to api-reference.md; searched it for current-state, stale and fresh and it has no line on what the freshness check compares), system-description.md (cites currentstate.py::components, which this ticket does not change (check now compares its output]; it names the freshness check as a guard duty without saying what the check compares, so it still holds). RED command after the fix: 7 passed; whole file 31 passed; `grep -n "component"` finds the `current-state --check` line in each of the three docs; `bash scripts/test-command-docs.sh` 110 passed, `bash scripts/test-command-rules.sh` 239 passed. `guard current-state --check` prints `stale` (`does not match guard docs-drift`) before and after this ticket, as Proposed tracker changes 24 says; no recompile here. Deviation: RED ran through `bash -c` so the guard could `cd runtime` |
| current-state-and-drift-rv-11 | Done | 2026-12-07 | RED `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_boundary.py tests/test_guard_current_state.py tests/test_guard_hooks.py tests/test_guard_block.py -q -p no:cacheprovider -k "whatever_characters or real_name_of_a_weakened"` exit 1; GREEN `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_boundary.py tests/test_guard_current_state.py tests/test_guard_hooks.py tests/test_guard_block.py -q -p no:cacheprovider` exit 0; tests sha256 5d2bece74084 (4 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: checked architecture/api-reference.md (cites currentstate.py::check for what makes the state stale and for the warning line; both are unchanged, and the ticket only reads the changed file names with -z, which the doc does not describe), architecture/data-model.md (its Blocked save section says _save_and_restore writes the diff and a tarball of untracked files before the reset, and rerun is cited for the spec-level recheck file; both still hold, and the doc has no line on how file names are read from git), architecture/external-integrations.md (git still runs as a subprocess through gitutil.py::git and a failed call still raises a GuardError with git's message; the new git_paths helper sits beside git_bytes, calls it and fails the same way), domain/features.md (cites rerun, affected, drift and report as where the clean rerun, the affected docs, the drift list and the metrics are implemented; all four still are, and the doc has no line on how file names are read from git), domain/glossary.md (cites boundary.py::scan for the Tamper scan term and docs.py::drift for Drift; what each flags is unchanged, only the file names are now read with -z), intake-findings.md (cites _save_and_restore as a place a ticket name joins a path; the require_path_segment call there is unchanged), operations/configuration.md (the verify row says rerun reads the verify commands, falling back to the last GREEN; that code is unchanged), security/security.md (cites boundary.py::scan as an after-the-fact check; it still is, and it now also sees a test file whose name git would quote). RED command after the fix: 28 passed; the four files whole: 216 passed; whole guard suite passed in `make guard-test`. The no-text-listing grep shows the four `docs.py` truthiness checks (`ls-files -- path` and three `ls-tree --name-only`), the one in `specstatus.py`, and the callers that now go through `git_paths`; no `git(cwd, ...)` call that parses names is left. Deviations: `zip(..., strict=True)` in `boundary.scan`, because the lint rule B905 asks for it, so an odd count of entries raises and is never dropped in silence; the acceptance grep also prints the `git_paths` callers, since its pattern matches `--name-only` wherever it appears; RED ran through `bash -c` so the guard could `cd runtime` |
| current-state-and-drift-rv-10 | Done | 2026-12-07 | RED `bash -c cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/test_eval_spec_triage_advisory.py tests/test_eval_spec_create_gate.py -q -p no:cacheprovider` exit 1; GREEN `bash -c cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/test_eval_spec_triage_advisory.py tests/test_eval_spec_create_gate.py -q -p no:cacheprovider` exit 0; tests sha256 1cb3d1631701 (2 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags. Both scorer files: 60 passed; scripts suite 135 passed, 3 skipped; `git diff --stat 44159a1 -- runtime` prints nothing; `bash scripts/test-eval-loop.sh` 132 passed, 0 failed; `guard docs-affected` prints `no doc affected`; both scorers still import and call `tally.rows` and `tally.tally` as the guard has them after rv-8. `docs/current-state.json` recompiled, `current-state --check` prints `fresh`. Deviations: `docs/current-state.json` is recompiled in this commit, though the ticket names no doc, because the file was stale at the start of the run (Proposed tracker changes 24) and this last ticket changes nothing a doc cites or lists under `sources:`, so the compile stays fresh after the commit; `flags-shown` accepts the word `conflict` as well as `conflicts`; the docstring of the gate scorer names `implementation-plan.md`; Proposed tracker changes 28 to 30 added for the three checks that stay partly unsound without a run-folder change; RED ran through `bash -c` so the guard could `cd scripts` |
| current-state-and-drift-rv-12 | Done | 2026-12-07 | RED `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_subfolder.py -q -p no:cacheprovider` exit 1; GREEN `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_subfolder.py -q -p no:cacheprovider` exit 0; tests sha256 a6fbe367c62a (1 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated architecture/external-integrations.md; checked architecture/api-reference.md (rv-12 only makes the command resolve the worktree root first; the steps and behavior this doc states are unchanged), domain/features.md (rv-12 only makes the command resolve the worktree root first; the steps and behavior this doc states are unchanged), domain/glossary.md (rv-12 only makes the command resolve the worktree root first; the steps and behavior this doc states are unchanged), domain/user-model.md (rv-12 only makes the command resolve the worktree root first; the steps and behavior this doc states are unchanged), intake-findings.md (rv-12 only makes the command resolve the worktree root first; the steps and behavior this doc states are unchanged), operations/analytics-events.md (read for claims about the folder git runs in: it makes none, so the worktree-root sentence added to external-integrations.md changes nothing here), operations/configuration.md (read for claims about the folder git runs in: it makes none, so the worktree-root sentence added to external-integrations.md changes nothing here), security/security.md (read for claims about the folder git runs in: it makes none, so the worktree-root sentence added to external-integrations.md changes nothing here), system-description.md (read for claims about the folder git runs in: it makes none, so the worktree-root sentence added to external-integrations.md changes nothing here) |
| current-state-and-drift-rv-15 | Done | 2026-12-07 | RED `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_review.py -q -p no:cacheprovider -k "used_to_skip or lower_case or moved or moves or decorated or never_read or still_mentions or subdirectory or shallow"` exit 1; GREEN `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_review.py -q -p no:cacheprovider` exit 0; tests sha256 daa2007b9370 (1 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated architecture/api-reference.md; checked architecture/data-model.md (read its gate and changed-assumption claims: it states what the gate refuses at a level rv-15 leaves true, and says nothing about how ids are matched, the header rule or a shallow clone), domain/features.md (read its gate and changed-assumption claims: it states what the gate refuses at a level rv-15 leaves true, and says nothing about how ids are matched, the header rule or a shallow clone), domain/glossary.md (read its gate and changed-assumption claims: it states what the gate refuses at a level rv-15 leaves true, and says nothing about how ids are matched, the header rule or a shallow clone), domain/user-model.md (read its gate and changed-assumption claims: it states what the gate refuses at a level rv-15 leaves true, and says nothing about how ids are matched, the header rule or a shallow clone), flows/user-flow.md (read its gate and changed-assumption claims: it states what the gate refuses at a level rv-15 leaves true, and says nothing about how ids are matched, the header rule or a shallow clone), security/authorization.md (read its gate and changed-assumption claims: it states what the gate refuses at a level rv-15 leaves true, and says nothing about how ids are matched, the header rule or a shallow clone), security/security.md (read its gate and changed-assumption claims: it states what the gate refuses at a level rv-15 leaves true, and says nothing about how ids are matched, the header rule or a shallow clone), system-description.md (read its gate and changed-assumption claims: it states what the gate refuses at a level rv-15 leaves true, and says nothing about how ids are matched, the header rule or a shallow clone) |
| current-state-and-drift-rv-13 | Done | 2026-12-08 | RED `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_review.py tests/test_guard_decisions.py tests/test_guard_block.py tests/test_intake_authorization.py -q -p no:cacheprovider` exit 1; GREEN `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_review.py tests/test_guard_decisions.py tests/test_guard_block.py tests/test_intake_authorization.py -q -p no:cacheprovider` exit 0; tests sha256 42a31998bab3 (4 files); clean re-run exit 0; RED replay exit 1; tamper scan: TS1 frozen-test-changed runtime/tests/test_guard_block.py (owner-approved amendment on 2026-12-08: guard decide now requires the spec, so this call names it); TS2 frozen-test-changed runtime/tests/test_guard_review.py (owner-approved amendment on 2026-12-08: guard decide now requires the spec, so a decision with no spec can no longer be recorded); docs: updated WORKFLOW_COMMANDS.md, architecture/api-reference.md, architecture/data-model.md, domain/features.md, domain/glossary.md, security/authorization.md, workflow/spec-complete.md, workflow/spec-review.md; checked domain/user-model.md (its decision lines cover the goal-mode refusal and session ids, which this ticket leaves as they were), flows/user-flow.md (listed through a related link only and describes the docs site, not owner decisions), intake-findings.md (its findings on owner decisions are about the goal-mode refusal and the store location, both unchanged), security/security.md (it states that decide checks the status and that spec and ticket are single path segments, which still holds, and the unauthenticated store is now covered in authorization.md), system-description.md (listed through related links only and its guard row names decisions without saying how they are matched); deviation: executed attended in the planning session, with the planner's saved patch applied after RED and sixteen setup edits to existing tests as planned |
| current-state-and-drift-rv-14 | Done | 2026-12-07 | RED `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_test_patterns.py tests/test_guard_boundary.py -q -p no:cacheprovider` exit 1; GREEN `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_test_patterns.py tests/test_guard_boundary.py -q -p no:cacheprovider` exit 0; tests sha256 f53bcf33fe13 (2 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated TRACKER_SETUP.md, architecture/api-reference.md, architecture/data-model.md, domain/features.md, domain/glossary.md, operations/configuration.md, security/authorization.md; checked architecture/external-integrations.md (searched for every mention of test patterns, the patterns-changed flag and the marker's fields: it has none, and what it says of marker start, RED and the tamper scan is unchanged by rv-14), architecture/file-tree.md (searched for every mention of test patterns, the patterns-changed flag and the marker's fields: it has none, and what it says of marker start, RED and the tamper scan is unchanged by rv-14), domain/user-model.md (searched for every mention of test patterns, the patterns-changed flag and the marker's fields: it has none, and what it says of marker start, RED and the tamper scan is unchanged by rv-14), flows/user-flow.md (searched for every mention of test patterns, the patterns-changed flag and the marker's fields: it has none, and what it says of marker start, RED and the tamper scan is unchanged by rv-14), intake-findings.md (searched for every mention of test patterns, the patterns-changed flag and the marker's fields: it has none, and what it says of marker start, RED and the tamper scan is unchanged by rv-14), security/security.md (searched for every mention of test patterns, the patterns-changed flag and the marker's fields: it has none, and what it says of marker start, RED and the tamper scan is unchanged by rv-14), system-description.md (searched for every mention of test patterns, the patterns-changed flag and the marker's fields: it has none, and what it says of marker start, RED and the tamper scan is unchanged by rv-14) |
| current-state-and-drift-rv-17 | Done | 2026-12-07 | RED `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_boundary.py -q -p no:cacheprovider -k "declared_with_a_function or function_declared_test_case or whole_function_or_async or accepted_limits"` exit 1; GREEN `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_boundary.py -q -p no:cacheprovider` exit 0; tests sha256 0b709589114d (1 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated domain/features.md; checked architecture/api-reference.md (searched for how the scan recognises a test case: it names the no-assertion check at most and says nothing about which declaration forms are seen, so the limits added to features.md change nothing here), architecture/data-model.md (searched for how the scan recognises a test case: it names the no-assertion check at most and says nothing about which declaration forms are seen, so the limits added to features.md change nothing here), domain/glossary.md (searched for how the scan recognises a test case: it names the no-assertion check at most and says nothing about which declaration forms are seen, so the limits added to features.md change nothing here), domain/user-model.md (searched for how the scan recognises a test case: it names the no-assertion check at most and says nothing about which declaration forms are seen, so the limits added to features.md change nothing here), flows/user-flow.md (searched for how the scan recognises a test case: it names the no-assertion check at most and says nothing about which declaration forms are seen, so the limits added to features.md change nothing here), security/authorization.md (searched for how the scan recognises a test case: it names the no-assertion check at most and says nothing about which declaration forms are seen, so the limits added to features.md change nothing here), system-description.md (searched for how the scan recognises a test case: it names the no-assertion check at most and says nothing about which declaration forms are seen, so the limits added to features.md change nothing here) |
| current-state-and-drift-rv-16 | Done | 2026-12-07 | RED `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_tally.py -q -p no:cacheprovider` exit 1; GREEN `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_tally.py -q -p no:cacheprovider` exit 0; tests sha256 f8e754bf5b6d (1 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated architecture/api-reference.md, domain/features.md; checked architecture/data-model.md (read each line on tally, fences and the command parser: it cites add_parser for what the parser wires and a tally test that still exists and still passes, and says nothing about --count, the fence rule or id matching), architecture/file-tree.md (read each line on tally, fences and the command parser: it cites add_parser for what the parser wires and a tally test that still exists and still passes, and says nothing about --count, the fence rule or id matching), domain/glossary.md (read each line on tally, fences and the command parser: it cites add_parser for what the parser wires and a tally test that still exists and still passes, and says nothing about --count, the fence rule or id matching), domain/user-model.md (read each line on tally, fences and the command parser: it cites add_parser for what the parser wires and a tally test that still exists and still passes, and says nothing about --count, the fence rule or id matching), flows/user-flow.md (read each line on tally, fences and the command parser: it cites add_parser for what the parser wires and a tally test that still exists and still passes, and says nothing about --count, the fence rule or id matching), security/authorization.md (read each line on tally, fences and the command parser: it cites add_parser for what the parser wires and a tally test that still exists and still passes, and says nothing about --count, the fence rule or id matching), security/security.md (read each line on tally, fences and the command parser: it cites add_parser for what the parser wires and a tally test that still exists and still passes, and says nothing about --count, the fence rule or id matching), system-description.md (read each line on tally, fences and the command parser: it cites add_parser for what the parser wires and a tally test that still exists and still passes, and says nothing about --count, the fence rule or id matching) |
| current-state-and-drift-rv-18 | Done | 2026-12-08 | RED `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_docs.py -q -p no:cacheprovider` exit 1; GREEN `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_docs.py -q -p no:cacheprovider` exit 0; tests sha256 c2cd45397fa9 (1 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated architecture/api-reference.md; checked architecture/data-model.md (listed through a related link to api-reference.md only and says nothing about how docs waivers are stored or read), domain/features.md (it says the guard writes only the Blocked status through set_status, which still holds, since this ticket changes how the notes text is stored and not which statuses are written), domain/glossary.md (its Waiver row defines a waiver as a recorded statement with a reason, which still holds), domain/user-model.md (listed through a related link to api-reference.md only and says nothing about how docs waivers are stored or read), flows/user-flow.md (listed through a related link to api-reference.md only and says nothing about how docs waivers are stored or read), security/authorization.md (listed through a related link to api-reference.md only and says nothing about how docs waivers are stored or read), security/security.md (listed through a related link to api-reference.md only and says nothing about how docs waivers are stored or read), system-description.md (listed through a related link to api-reference.md only and says nothing about how docs waivers are stored or read); deviation: executed attended in the planning session, with the planner's saved patch applied after RED and the line separator and em dash in the tests written as escapes |
| current-state-and-drift-rv-19 | Done | 2026-12-07 | RED `bash -c cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/test_eval_spec_triage_advisory.py tests/test_eval_spec_create_gate.py -q -p no:cacheprovider` exit 1; GREEN `bash -c cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/test_eval_spec_triage_advisory.py tests/test_eval_spec_create_gate.py -q -p no:cacheprovider` exit 0; tests sha256 4bb0edfbeb87 (2 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags |
| current-state-and-drift-rv-20 | Done | 2026-12-07 | RED `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_hooks.py -q -p no:cacheprovider -k "later_ticket or earlier_ticket_recorded or cannot_be_worked_out or notebook_edit or attended_session_is_asked or judged_against or own_freeze_still or post_tool_use_records or tamper_scan or frozen_test_changed or two_earlier"` exit 1; GREEN `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_hooks.py tests/test_guard_boundary.py -q -p no:cacheprovider` exit 0; tests sha256 c0a44de439fb (1 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated GOAL_RUNS.md, architecture/api-reference.md, domain/features.md, domain/glossary.md, security/authorization.md, security/security.md; checked architecture/data-model.md (read every line on frozen tests, amendments and the tamper scan: it says which layer acts and when (the edit hook before an edit, the digest at GREEN, the scan at completion], which rv-20 leaves true, and does not say what an edit to an earlier ticket's file is allowed to do), architecture/external-integrations.md (searched it for the test freeze and the frozen-test gate: it has no mention of either, so the gate wording added to security.md changes nothing here), domain/user-model.md (read every line on frozen tests, amendments and the tamper scan: it says which layer acts and when (the edit hook before an edit, the digest at GREEN, the scan at completion], which rv-20 leaves true, and does not say what an edit to an earlier ticket's file is allowed to do), flows/user-flow.md (read every line on frozen tests, amendments and the tamper scan: it says which layer acts and when (the edit hook before an edit, the digest at GREEN, the scan at completion], which rv-20 leaves true, and does not say what an edit to an earlier ticket's file is allowed to do), operations/configuration.md (read every line on frozen tests, amendments and the tamper scan: it says which layer acts and when (the edit hook before an edit, the digest at GREEN, the scan at completion], which rv-20 leaves true, and does not say what an edit to an earlier ticket's file is allowed to do), system-description.md (read every line on frozen tests, amendments and the tamper scan: it says which layer acts and when (the edit hook before an edit, the digest at GREEN, the scan at completion], which rv-20 leaves true, and does not say what an edit to an earlier ticket's file is allowed to do) |
| current-state-and-drift-rv-21 | Done | 2026-12-08 | RED `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_tally.py -q -p no:cacheprovider` exit 1; GREEN `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_tally.py -q -p no:cacheprovider` exit 0; tests sha256 54e3cc4c636d (1 files); clean re-run exit 0; RED replay exit 1; tamper scan: TS1 frozen-test-changed runtime/tests/test_guard_tally.py (owner-approved on 2026-12-08: fix the fence regression; the three-space limit this comment and one test case recorded was the regression); docs: updated architecture/api-reference.md, domain/features.md; checked architecture/data-model.md (listed through a related link only and says nothing about how a code fence is recognised), domain/glossary.md (listed through a related link only and says nothing about how a code fence is recognised), domain/user-model.md (listed through a related link only and says nothing about how a code fence is recognised), flows/user-flow.md (listed through a related link only and says nothing about how a code fence is recognised), security/authorization.md (listed through a related link only and says nothing about how a code fence is recognised), security/security.md (listed through a related link only and says nothing about how a code fence is recognised), system-description.md (listed through a related link only and says nothing about how a code fence is recognised); deviation: executed attended in the planning session |
| current-state-and-drift-rv-22 | Done | 2026-12-08 | RED `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_review.py -q -p no:cacheprovider` exit 1; GREEN `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_review.py -q -p no:cacheprovider` exit 0; tests sha256 95a7cd23073d (1 files); clean re-run exit 0; RED replay exit 1; tamper scan: TS1 frozen-test-changed runtime/tests/test_guard_review.py (owner decision on 2026-12-08: a PR-feedback id repeated across rounds is two rows, so the test that pinned the cross-round refusal is renamed and its expectations replaced); docs: updated architecture/api-reference.md, architecture/data-model.md, workflow/spec-complete.md; checked architecture/file-tree.md (does not describe how a PR-feedback row is identified or how guard decide picks its row), domain/features.md (does not describe how a PR-feedback row is identified or how guard decide picks its row), domain/glossary.md (does not describe how a PR-feedback row is identified or how guard decide picks its row), domain/user-model.md (does not describe how a PR-feedback row is identified or how guard decide picks its row), flows/user-flow.md (does not describe how a PR-feedback row is identified or how guard decide picks its row), security/authorization.md (does not describe how a PR-feedback row is identified or how guard decide picks its row), security/security.md (does not describe how a PR-feedback row is identified or how guard decide picks its row), system-description.md (does not describe how a PR-feedback row is identified or how guard decide picks its row); deviation: executed attended in the planning session |
| current-state-and-drift-rv-23 | Done | 2026-12-08 | RED `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_marker.py tests/test_guard_boundary.py tests/test_guard_hooks.py -q -p no:cacheprovider` exit 1; GREEN `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_marker.py tests/test_guard_boundary.py tests/test_guard_hooks.py -q -p no:cacheprovider` exit 0; tests sha256 ba1ef0e8abf8 (3 files); clean re-run exit 0; RED replay exit 1; tamper scan: TS1 frozen-test-changed runtime/tests/test_guard_hooks.py (owner decision on 2026-12-08 to fix both baseline routes: the fixture's commit gains a Ticket trailer, since an untrailered fixture commit is what the scan now flags; no assertion changes); TS2 unattributed-test-change runtime/tests/test_guard_tally.py (commit fdf3289 is attended ticket current-state-and-drift-rv-21, with its own RED, GREEN and scan evidence); TS3 unattributed-test-change runtime/tests/test_guard_review.py (commit e9818a9 is attended ticket current-state-and-drift-rv-22, with its own RED, GREEN and scan evidence); docs: updated GOAL_RUNS.md, architecture/api-reference.md, architecture/data-model.md, security/authorization.md; checked domain/features.md (does not describe when a ticket may start or which flags the tamper scan raises), domain/glossary.md (does not describe when a ticket may start or which flags the tamper scan raises), domain/user-model.md (does not describe when a ticket may start or which flags the tamper scan raises), flows/user-flow.md (does not describe when a ticket may start or which flags the tamper scan raises), intake-findings.md (does not describe when a ticket may start or which flags the tamper scan raises), operations/configuration.md (does not describe when a ticket may start or which flags the tamper scan raises), security/security.md (does not describe when a ticket may start or which flags the tamper scan raises), system-description.md (does not describe when a ticket may start or which flags the tamper scan raises); deviation: executed attended in the planning session |
| current-state-and-drift-rv-24 | Done | 2026-12-08 | RED `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_boundary.py tests/test_guard_marker.py tests/test_guard_hooks.py -q -p no:cacheprovider` exit 1; GREEN `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_boundary.py tests/test_guard_marker.py tests/test_guard_hooks.py -q -p no:cacheprovider` exit 0; tests sha256 e187c9de7473 (3 files); clean re-run exit 0; RED replay exit 1; tamper scan: TS1 frozen-test-changed runtime/tests/test_guard_boundary.py (owner decision on 2026-12-08: keep the start refusal, remove the between-tickets flag; these are the tests rv-23 added for that flag); TS2 frozen-test-changed runtime/tests/test_guard_hooks.py (owner decision on 2026-12-08: with the flag removed the fixture commit needs no Ticket trailer, so rv-23's two fixture edits are restored); docs: updated GOAL_RUNS.md, architecture/api-reference.md, architecture/data-model.md, domain/features.md, domain/glossary.md, security/authorization.md, security/security.md; checked architecture/external-integrations.md (names neither the tamper scan's flags nor the start refusal), domain/user-model.md (its two sentences on the start refusal stay true: a reverted ticket has no commit, and it never named the removed flag), flows/user-flow.md (names neither the tamper scan's flags nor the start refusal), intake-findings.md (names neither the tamper scan's flags nor the start refusal), operations/configuration.md (names neither the tamper scan's flags nor the start refusal), system-description.md (names neither the tamper scan's flags nor the start refusal); deviation: executed attended in the planning session |
| current-state-and-drift-rv-25 | Done | 2026-12-08 | RED `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_marker.py -q -p no:cacheprovider` exit 1; GREEN `bash -c cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_marker.py -q -p no:cacheprovider` exit 0; tests sha256 57ee864d55a2 (1 files); clean re-run exit 0; RED replay exit 1; tamper scan: TS1 frozen-test-changed runtime/tests/test_guard_marker.py (owner decision on 2026-12-08: take the reused-id rule out; the two tests rv-24 added for that exception are removed and the section comment above them reworded); docs: updated GOAL_RUNS.md, architecture/api-reference.md, architecture/data-model.md, domain/user-model.md, security/authorization.md, security/security.md; checked architecture/external-integrations.md (searched for the start refusal, reverts, reused ids and the snapshot list: it states none of them, and its citations still resolve), domain/features.md (searched for the start refusal, reverts, reused ids and the snapshot list: it states none of them, and its citations still resolve), domain/glossary.md (searched for the start refusal, reverts, reused ids and the snapshot list: it states none of them, and its citations still resolve), flows/user-flow.md (searched for the start refusal, reverts, reused ids and the snapshot list: it states none of them, and its citations still resolve), intake-findings.md (searched for the start refusal, reverts, reused ids and the snapshot list: it states none of them, and its citations still resolve), operations/configuration.md (searched for the start refusal, reverts, reused ids and the snapshot list: it states none of them, and its citations still resolve), system-description.md (searched for the start refusal, reverts, reused ids and the snapshot list: it states none of them, and its citations still resolve); deviation: executed attended in the planning session |
| current-state-and-drift-rv-26 | Done | 2026-12-07 | RED `grep -q 'goal.extraArgs. and .guard.testPatterns' docs/operations/configuration.md && ! grep -q 'no test for it was found' docs/security/authorization.md && grep -q 'Hooks follow the marker' docs/security/security.md && grep -q 'migrate-frontmatter.py. is removed' CHANGELOG.md && ! grep -q 'three local files' docs/workflow/spec-create.md docs/workflow/spec-phase.md && grep -q 'test-launch-command.sh' .claude/workflow-config.json && grep -q 'carry no instructions' plugin/commands/spec/review.md && grep -q 'shallow clone' plugin/references/review/rollup.md` exit 1; GREEN `grep -q 'goal.extraArgs. and .guard.testPatterns' docs/operations/configuration.md && ! grep -q 'no test for it was found' docs/security/authorization.md && grep -q 'Hooks follow the marker' docs/security/security.md && grep -q 'migrate-frontmatter.py. is removed' CHANGELOG.md && ! grep -q 'three local files' docs/workflow/spec-create.md docs/workflow/spec-phase.md && grep -q 'test-launch-command.sh' .claude/workflow-config.json && grep -q 'carry no instructions' plugin/commands/spec/review.md && grep -q 'shallow clone' plugin/references/review/rollup.md` exit 0; tests sha256 e3b0c44298fc (0 files); clean re-run exit 0; RED replay exit 1; tamper scan: no flags; docs: updated WORKFLOW_COMMANDS.md, operations/configuration.md, security/authorization.md, security/security.md, workflow/spec-create.md, workflow/spec-phase.md; checked architecture/api-reference.md (Its OP-007 and OP-009 rows state the refusal and cite no test coverage, and its post-tool-use steps already say an amendment record is appended when an edit to a frozen file ran, which is what the new Known limits entry says; it does not list the keys this repository sets), architecture/data-model.md (Its marker table says the first hook call claims the marker and that test patterns are read from the marker, and line 13 names the settings file only as configuration; none of it states hook protection of the config file or test coverage of OP-007), architecture/external-integrations.md (No line names the workflow config keys, the verify list, the hooks' reach or the decision refusals; read for workflow-config, verify, protect and session), architecture/file-tree.md (No line names the keys the config file sets or the verify list; the tree lists files only), domain/features.md (The freeze paragraph says a goal-mode edit tool is denied and an attended edit is recorded as an amendment, and INV-9 already carries a stated limit; neither claims the config file is protected or that an amendment needs a request), domain/user-model.md (It already says the session id comes from the hook payload and the environment and that the first hook call of a session claims the marker, which the new Who is calling and Hooks follow the marker entries restate as limits), system-description.md (Its guardrails bullet names the goal-mode deny on the guard's own files, not the config file, and points to Known limits for the rest; it lists no config keys and no test coverage) |

The `red/<ticket>.md` notes this plan points to held each ticket's planned test code. They are not in the repository; the owner keeps them, and the tests themselves are in the test suites.

`ticket:complete` updates a row and commits it with the ticket, so the table holds no SHAs; `git log --grep "Ticket: <ID>"` finds the commit. Notes carry the evidence summary from `guard summary`. `guard block` writes Blocked rows and commits each one on its own.

---

## Execution Order

| # | Ticket | Summary | Risk | Dependencies |
|---|--------|---------|------|--------------|
| 1 | 506 | Tamper scan stops reading a regular expression's `.test()` call as a test case | Low | None |
| 2 | 507 | System description template writes a component table the compile step accepts | Low | None |
| 3 | 508 | `docs-drift` stops flagging a doc by the commit that created it | Medium | None |
| 3a | 520 | `guard block` and `guard rerun` keep the patch's last line | High | None |
| 4 | 509 | Pattern-only matches become notes; a cited symbol matches only its definition; schema 2 | High | 508 |
| 5 | 510 | A doc can list example citations in frontmatter; `docs-check` exits 0 here | Medium | 509 |
| 6 | 505 | `current-state --check` warns on commits to the description's sources and catches a stale compile | Medium | 509 |
| 7 | 511 | `spec:current` states the four steps it left out | Low | 510 |
| 8 | 513 | `scripts/migrate-frontmatter.py` is removed with the docs and test that name it | Low | None |
| 9 | 512 | The ten docs that cite changed guard code are re-audited | High | 508, 509, 510, 513 |
| 10 | current-state-and-drift-rv-2 | A saved patch restores the exact bytes of the work | High | None |
| 11 | current-state-and-drift-rv-1 | The tamper scan sees namespaced test declarations again | Medium | None |
| 12 | current-state-and-drift-rv-3 | The tamper scan uses the test patterns the ticket started with, and records them | High | None |
| 13 | current-state-and-drift-rv-4 | Every docs waiver in the plan reaches the reviewer and the gate | Medium | None |
| 15 | current-state-and-drift-rv-8 | `guard tally --sequence` refuses a table it did not read whole | Medium | None |
| 16 | current-state-and-drift-rv-5 | The gate reads every changed-assumption row, or refuses | High | None |
| 17 | current-state-and-drift-rv-6 | A changed-assumption row cannot be removed out of the gate's sight | High | current-state-and-drift-rv-5 |
| 18 | current-state-and-drift-rv-7 | An owner's ruling covers the row it was given for, and nothing else | High | current-state-and-drift-rv-5, current-state-and-drift-rv-6 |
| 19 | current-state-and-drift-rv-9 | `current-state --check` compares the components too | Low | None |
| 20 | current-state-and-drift-rv-11 | Test files with names git quotes are scanned | Medium | None |
| 21 | current-state-and-drift-rv-10 | The two planning eval scorers fail a run that did the wrong thing | Medium | None |
| 22 | current-state-and-drift-rv-12 | The guard's git commands do the same thing from any folder | High | None |
| 23 | current-state-and-drift-rv-15 | The gate's row reader and history check have no blind lines | High | current-state-and-drift-rv-12 |
| 24 | current-state-and-drift-rv-13 | Every owner decision covers the content it was given for | High | current-state-and-drift-rv-15 |
| 25 | current-state-and-drift-rv-14 | A ticket's test patterns are fixed when it starts, whatever git tracks | High | None |
| 26 | current-state-and-drift-rv-17 | The tamper scan sees a namespaced test declared with a function | Low | None |
| 27 | current-state-and-drift-rv-16 | `guard tally` cannot be satisfied by a fenced table, and `--sequence` always carries a count | Medium | current-state-and-drift-rv-15 |
| 28 | current-state-and-drift-rv-18 | A docs waiver list the guard cannot read whole is refused | Medium | current-state-and-drift-rv-13 |
| 29 | current-state-and-drift-rv-19 | The triage scorer fails a run that reports the seeded conflict as holding | Medium | None |
| 30 | current-state-and-drift-rv-20 | A later ticket may add tests to a frozen file, and nothing else | High | current-state-and-drift-rv-14 |
| 31 | current-state-and-drift-rv-21 | A code fence is a fence at any indentation | Low | None |
| 32 | current-state-and-drift-rv-22 | A PR-feedback row is identified by its round and its id | Medium | None |
| 33 | current-state-and-drift-rv-23 | A goal run cannot move its own tamper-scan baseline | Medium | None |
| 34 | current-state-and-drift-rv-24 | The between-tickets flag comes out, and the start refusal stops refusing correct work | Medium | None |
| 35 | current-state-and-drift-rv-25 | The start refusal does not take the caller's word for the spec | Medium | None |
| 36 | current-state-and-drift-rv-26 | The docs the owner ruled to correct at triage, and five limits stated | Low | None |

One ticket at a time. The five guard tickets (506, 508, 509, 510, 505) each rebuild `plugin/runtime/guard.pyz` with `make guard`; the archive is a binary and conflicts if two tickets build it together. `guard` in every section means `uv run -q --no-project --python ">=3.11" plugin/runtime/guard.pyz`.

Ticket IDs are GitHub issue numbers in `Jeffallan/claude-skills`, written without the `#` so they are safe on a command line.

---

## Tickets

### 506: Tamper scan reads a regular expression's .test() call as a test case

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** docs/domain/glossary.md, docs/security/security.md (both cite `boundary.py::scan`); check docs/domain/features.md and docs/GOAL_RUNS.md, whose "no assertion" wording should still hold
**Depends on:** none
**Type:** test

**Planning decisions (these outrank the text below and the ticket):**
- Known cost, accepted: a subtest called as a method (`t.test('sub', ...)`) no longer counts as a test case, because the text alone cannot tell it from `pattern.test(`.

In `runtime/ticket_guard/boundary.py`, change only the first alternative of `TEST_CASE` (line 27) so that a name preceded by a dot is not a test case: `\b(it|test|specify)(\.\w+)*\s*\(` becomes `(?<!\.)\b(it|test|specify)(\.\w+)*\s*\(`. Leave the file-level `no-assertion` branch in `scan` and `ASSERTION` as they are. Add the two tests below to `runtime/tests/test_guard_boundary.py`, directly after `test_tamper_scan_skips_a_test_helper_with_no_test_cases`, reusing `marker.start`, `last` and the `git_repo` fixture as that test does. Then rebuild `plugin/runtime/guard.pyz` with `make guard`.

Known cost, accepted: a subtest called as a method (`t.test('sub', ...)`) no longer counts as a test case, because the text alone cannot tell it from `pattern.test(`.

**RED:** `test_tamper_scan_does_not_read_a_regex_test_call_as_a_test_case` (3 cases, fail before the change with `assert 1 == 0`) and `test_tamper_scan_flags_a_real_test_case_with_no_assertion_beside_a_regex_test_call` (2 cases, pass before and after). Command: `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_boundary.py -q -p no:cacheprovider -k "regex_test_call"`. Checked at planning: `3 failed, 2 passed`.

(Code block 1 is in `red/506.md` beside this plan. Read it when this ticket starts.)

**Acceptance criteria:**
- [ ] A `.test(` method call is not a test case: the RED command reports `5 passed`
- [ ] A real `test(...)` or `it(...)` with no assertion is still flagged: same command, the `[test]` and `[it]` cases pass
- [ ] No regression in the boundary suite: `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_boundary.py -q -p no:cacheprovider`
- [ ] Archive rebuilt and current: `make guard && make guard-check`
- [ ] `make validate` exits 0
- [ ] `make test` exits 0

---

### 507: The system description template writes a Status cell the compile step rejects
**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** none
**Depends on:** none
**Type:** test

**Planning decisions (these outrank the text below and the ticket):**
- No guard source changes, so the archive is not rebuilt. Keep the third assertion (the Status rule sentence) so the template cannot lose the rule silently.

In `plugin/references/intake/procedures/create-system-description.md`, replace the single prose line under `## 2. Components` in the Output template (line 94) with the text below. It mirrors the four-column table in section 2 of `docs/system-description.md` and carries one placeholder row per status, so the template itself compiles. No change to `runtime/ticket_guard/currentstate.py`, so no `guard.pyz` rebuild (`scripts/build-guard.py` packs only `__main__.py` and `ticket_guard/`). Add the test to `runtime/tests/test_guard_current_state.py`; it reads the procedure through `ROOT`, cuts out the fenced template and calls `currentstate.components`. Exact template text:

```markdown
<services, apps, workers, data stores, queues and caches, with a Mermaid component diagram, then this table, one row per component. The Status cell holds exactly one of `wired`, `built, not wired` or `planned` and nothing else: `guard current-state` rejects any other text in it. The call path goes in `Wired by`.>

| Component | What it does | Status | Wired by |
|---|---|---|---|
| <name (`path/`)> | <what it does> | wired | <the running request or job path that calls it> |
| <name (`path/`)> | <what it does> | built, not wired | <"Nothing calls it": code and tests exist, nothing in production calls it> |
| <name> | <what it does> | planned | <the outstanding spec that names it; never drawn as current> |
```

**RED:** `test_the_intake_template_component_table_compiles_with_one_row_per_status`, run with `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_current_state.py -q -p no:cacheprovider -k "intake_template"`

**Acceptance criteria:**
- [ ] The template table compiles, has the `Wired by` column and states the Status rule: the RED command above passes
- [ ] The whole current-state suite passes (15 tests): same command without `-k`
- [ ] The guard archive is unchanged: `make guard-check`
- [ ] The plugin tree and Markdown rules pass: `make validate`
- [ ] All suites pass: `make test`. `scripts/test-plugin-tree.sh` reads this procedure file (line 211 fails if it contains `--roadmap`; line 261 lists it in `PROCS`), so the new text must not contain `--roadmap`. `scripts/test-command-rules.sh:205` pins the three statuses in `plugin/commands/spec/current.md`, not in this file.

**RED test code**

File `runtime/tests/test_guard_current_state.py`. Add `from pathlib import Path` after `import json`, add `ROOT = Path(__file__).resolve().parents[2]` above `FINDINGS`, and append the test at the end of the file:

(Code block 1 is in `red/507.md` beside this plan. Read it when this ticket starts.)

**RED evidence**

```
E       ticket_guard.errors.GuardError: plugin/references/intake/procedures/create-system-description.md: no component table (Component and Status columns) in section 2
FAILED tests/test_guard_current_state.py::test_the_intake_template_component_table_compiles_with_one_row_per_status
1 failed, 14 deselected in 0.06s
```

GREEN was checked too: with the template text above applied temporarily, the file ran `15 passed in 0.47s`, then the change was reverted.

**Risks and gaps**
- The ticket says the table should compile "with `guard current-state`". The test calls `components` directly on the template text, not the CLI. The CLI path for the same table shape is already covered by `test_compiles_components_findings_drift_and_build_point`, but only with three columns; no CLI test uses a four-column table.
- The third assertion pins a prose phrase, so rewording that sentence later breaks the test. Drop it if you want only the compile and header checks.
- The template must not gain a nested fenced block (for example a Mermaid sample): it would end the outer `markdown` fence and the test's extraction.
- `make validate` and `make test` were not run here; only the pytest file was.

---

### 508: docs-drift flags a doc by the commit that created it

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** docs/domain/features.md, docs/domain/glossary.md, docs/architecture/api-reference.md, docs/current-state.json (recompiled)

**Depends on:** none

**Type:** test

**Planning decisions (these outrank the text below and the ticket):**
- Out of scope, listed under Proposed tracker changes: the copy of the "is not a commit" text in `scripts/eval_intake_run.py`, and the range that still counts code commits made before a squash.
- The message text the tests pin is the planner's wording and is approved as written.
- Before `ticket:complete`, run `guard current-state` with the rebuilt archive and include `docs/current-state.json` in this ticket's one commit, then confirm the first word of `guard current-state --check` is `fresh`. The run allows one commit per ticket, so the compile never gets a commit of its own.

In `runtime/ticket_guard/docs.py::drift`, look up the commit that added the doc once per doc with the existing `git` helper (`git(cwd, "log", "-1", "--diff-filter=A", "--format=%H", "--", prefix + doc)`), and skip the "edited outside the workflow since its audit" reason when `sha` equals it. The existing `continue` stays, so that commit still counts as the doc's own update. Add one private helper beside `_is_commit`, for example `_no_audit_commit(verified: object) -> str`, and use it in both `check` (line 91, as `f"{doc}: {...}"`) and `drift` (line 345, as the row's only reason), so the text exists once in the guard. Exact text: `audit commit {verified} is missing from this clone: fetch it (git fetch --unshallow), or set verified: to a commit this branch holds`. `docs-check` keeps returning 1 because `check` still appends a problem. No change to `cli.py`, `gitutil.py` or `currentstate.py`. Rebuild `plugin/runtime/guard.pyz` with `make guard`.

**RED:** `test_the_squash_commit_that_adds_a_doc_is_not_an_edit_outside_the_workflow`, `test_docs_drift_names_the_fix_when_the_audit_commit_is_missing_from_the_clone`, `test_docs_check_refuses_with_one_line_when_the_audit_commit_is_missing_from_the_clone` fail. `test_a_hand_edit_after_the_squash_commit_is_still_reported` passes before and after, because it pins behaviour that must be kept. Command: `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_docs.py -q -p no:cacheprovider -k "squash or missing_from_the_clone"`

**Acceptance criteria:**
- [ ] The commit that adds a doc gives no "edited outside the workflow" row, even when `verified:` is not an ancestor of HEAD: the RED command above, 4 passed
- [ ] A later hand edit is still reported: same command
- [ ] A missing audit commit gives exactly one stderr line naming the doc and the fix, and `guard docs-check` exits 1: same command
- [ ] The "is not a commit" text is gone from the guard and the new text appears once: `grep -c "is not a commit" runtime/ticket_guard/docs.py` prints 0, and `grep -c "is missing from this clone" runtime/ticket_guard/docs.py` prints 1
- [ ] `test_check_flags_a_verified_commit_that_does_not_exist` updated to the new wording, whole file green: `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_docs.py -q -p no:cacheprovider`
- [ ] Archive rebuilt: `make guard` then `make guard-check`
- [ ] `make validate` and `make test` pass

**RED test code**

File `runtime/tests/test_guard_docs.py`, inserted directly above `def test_docs_drift_prints_json(` (after `test_check_flags_a_verified_commit_that_does_not_exist`):

(Code block 1 is in `red/508.md` beside this plan. Read it when this ticket starts.)

**RED evidence**

```
E   AssertionError: assert [{'doc': 'gui... its audit']}] == []
E     Left contains one more item: {'doc': 'guide.md', 'command': 'intake:create-onboarding', 'verified': 'ee48620', 'reasons': ['edited outside the workflow since its audit']}
E   At index 0 diff: ['verified ee48620 is not a commit'] != ['audit commit ee48620 is missing from this clone: fetch it (git fetch --unshallow), or set verified: to a commit this branch holds']
E   At index 0 diff: 'guide.md: verified ef21287 is not a commit' != 'guide.md: audit commit ef21287 is missing from this clone: fetch it (git fetch --unshallow), or set verified: to a commit this branch holds'
3 failed, 1 passed, 31 deselected in 0.29s
```

Whole file with the new tests: `3 failed, 32 passed`. All three failures are assertion failures on behaviour, with no collection or fixture errors.

**Existing test needing new wording:** only `test_check_flags_a_verified_commit_that_does_not_exist` (line 313, asserts `architecture/api.md: verified 0000000 is not a commit`).

**Risks and limits**
- **`docs/current-state.json`:** it stores drift rows, and several carry "edited outside the workflow since its audit" (`README.md`, `architecture/api-reference.md`, `architecture/data-model.md`, others). After the fix some rows will shrink or vanish, so the committed file will be stale. I did not run the freshness check (`currentstate.check`) to see whether it compares drift rows. The ticket should end with a `spec:current` recompile, or accept a failing freshness check until one runs.
- **Third copy of the text:** `scripts/eval_intake_run.py:1446` has its own "is not a commit" line, and `scripts/test-eval-intake.sh:1493` describes it. That is outside the guard, so I left it out of scope. "Written once" is met inside `docs.py` only; the owner should confirm that is enough.
- **Squash range still over-reports code drift:** when `verified` is not an ancestor, `verified..HEAD` also holds every main commit made after the side branch forked and before the squash. Their code changes still count as drift. The ticket's "Done when" does not ask for this, so the plan leaves it; starting the range at the adding commit would be the follow-up.
- **Re-added docs:** `log -1 --diff-filter=A` picks the latest add, so a doc deleted and re-added by hand is excused once. Seems acceptable under the owner's rule.
- **Wording is my proposal:** the exact message text is not given in the issue; the tests pin it, so change both together if the owner prefers other words.
- The implementation itself was not written or tried, so the `--diff-filter=A` lookup is unverified against the tests.

---

### 520: guard block and guard rerun write a patch that does not apply

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** docs/architecture/external-integrations.md (cites `gitutil.py::git`); 512 re-audits it
**Depends on:** none
**Type:** test

Found by the first goal batch on ticket 506 and fixed attended, before the second run, on the owner's instruction (2026-12-07): no workaround. `runtime/ticket_guard/gitutil.py::git` gains a `raw` flag that returns git's output untrimmed. `block.py::_save_and_restore` and `boundary.py::rerun` read their `git diff --binary` with it and no longer add a newline of their own, so the patch keeps a last line that is a blank context line or a binary hunk's closing blank line.

**RED:** `test_block_saves_a_patch_that_applies_when_the_diff_ends_on_a_blank_line`, `test_block_saves_a_patch_that_applies_when_the_diff_ends_on_a_binary_file` (both in `runtime/tests/test_guard_block.py`) and `test_rerun_applies_a_diff_that_ends_on_a_blank_line` (`runtime/tests/test_guard_boundary.py`). Before the change all three failed on `git apply`; for `guard block` the tree had already been reset.

**Acceptance criteria:**
- [x] A blocked ticket's saved patch applies and restores the work in both cases
- [x] `guard rerun` passes for a diff that ends on a blank context line
- [x] Archive rebuilt: `make guard`, then `make guard-check`

---

### 509: docs-drift flags a doc on any edit to a file its source pattern matches
**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** docs/domain/features.md, docs/domain/glossary.md, docs/architecture/api-reference.md, docs/architecture/data-model.md, docs/workflow/ticket-execute.md, docs/workflow/spec-current.md, docs/WORKFLOW_COMMANDS.md, docs/v0.5.0-restructure-plan.md, docs/current-state.json (recompiled)
**Depends on:** 508
**Type:** test

**Planning decisions (these outrank the text below and the ticket):**
- Owner answer 2026-12-07 to open question 1: `test_compiled_drift_rows_carry_reasons_and_notes` checks only the `api.md` row. Its fixture's system description also has `verified:` and cites `src/app.py::add`, so that doc is correctly a second drift row. The corrected test is in `red/509.md`; use it as written there. The first attempt at this ticket was blocked on the uncorrected test and its work is saved in `.git/ticket-guard/blocked/509.patch`. Do not apply that patch: write the tests first and see them fail, then build the change again from this section.
- Dotted citations (`Klass.meth`): a hunk header or changed line that defines `meth`, or a header that defines `Klass`, is a reason. Over-reporting inside a class is accepted; missing a changed method is not.
- Notes-only docs are left out of the drift rows and of `--json`; the text output lists them on `note <doc>: ...` lines after the drift lines.
- `guard docs-affected` keeps the loose match, as the owner decided.
- Before `ticket:complete`, run `guard current-state` with the rebuilt archive and include `docs/current-state.json` in this ticket's one commit, then confirm the first word of `guard current-state --check` is `fresh`. The run allows one commit per ticket, so the compile never gets a commit of its own.

In `runtime/ticket_guard/docs.py`, keep `_word` as is for `check` and `affected`. Add `_defines(symbol)`: a regex that matches a line defining the last name part (a definition keyword such as `def`, `class`, `function`, `func`, `fn`, `const`, `let`, `var`, `type`, `interface`, `struct`, `enum` before the name, or the name at line start followed by `=` or `:`). Give `_code_reasons` a `match` parameter defaulting to `_word`, and split its return so glob matches are separable (for example return `(reasons, notes)`; `affected` joins the two, so its output stays byte-identical). `drift` passes `_defines`; its `lines_of` already returns `_diff_text`, whose lines are the `HUNK` header (git's enclosing definition line) plus the changed lines. A cited symbol is therefore a reason only when the header or a changed line defines it. `drift` builds each row with `reasons` and `notes`, and returns only rows with reasons; a keyword flag (for example `drift(cwd, all_rows=True)`) returns notes-only rows too. `cli.py::cmd_docs_drift` text output prints drift lines first (or the existing "no drift" line), then one `note <doc>: <notes joined by "; ">` line per doc with notes and no reasons. `--json` prints drift rows only. The "not a commit" row gets `"notes": []`.

In `runtime/ticket_guard/currentstate.py`: `SCHEMA = 2`, add `"notes"` to the drift tuple in `validate`, update its docstring. `check` needs no change: `validate` already returns `schema is not 2` for a schema 1 file, which yields `stale`. Schema 2 drift row: `{"doc": str, "command": str | None, "verified": str, "reasons": [str, ...], "notes": [str, ...], "source": "guard docs-drift"}`, `reasons` never empty. Also update the schema 1 fixture in `scripts/test-eval-loop.sh:333` (add `"notes": []`, schema 2) and the shape line in `docs/v0.5.0-restructure-plan.md:248` plus `docs/architecture/data-model.md` if it names the shape.

**RED:** `test_a_source_pattern_match_alone_is_a_note_and_not_drift`, `test_a_changed_cited_symbol_is_a_reason_and_the_pattern_match_beside_it_a_note`, `test_a_redefined_cited_symbol_is_a_reason`, `test_a_cited_name_in_a_changed_line_of_another_definition_is_not_a_reason`, `test_a_drift_row_needs_notes_at_schema_2`, `test_compiled_drift_rows_carry_reasons_and_notes`, `test_check_says_stale_for_a_file_written_at_schema_1` (guard, already passing: `test_docs_affected_still_flags_a_cited_name_in_any_changed_line`).
`cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_docs.py tests/test_guard_current_state.py -q -p no:cacheprovider -k "note or redefined or another_definition or still_flags or schema_2 or carry_reasons or schema_1"`

**Acceptance criteria:**
- [x] The eight tests above pass: the RED command
- [x] Both files pass in full after the existing expectations below are updated: same command without `-k`
- [x] `docs/current-state.json` is recompiled at schema 2: `python3 plugin/runtime/guard.pyz current-state && python3 plugin/runtime/guard.pyz current-state --check` prints `fresh` (use the repo's usual `guard` entry point)
- [x] The shipped guard is rebuilt: `make guard` then `make guard-check`
- [x] `make test`
- [x] `make validate`

Existing tests whose expectations must change:
- `test_guard_docs.py::test_a_new_file_under_the_sources_globs_is_drift` (line 280): delete, replaced by the first new test
- `test_guard_docs.py::test_docs_drift_prints_json` (316): its commit is pattern-only, so `rows[0]` no longer exists; change the commit to edit `add`
- `test_guard_current_state.py::test_compiles_components_findings_drift_and_build_point` (65): `schema == 2`
- `test_guard_current_state.py::test_validate_rejects_a_hand_edited_shape` (122 to 124): schema 2

**RED test code**

Append to `runtime/tests/test_guard_docs.py` (after `test_check_flags_a_citation_into_vendored_code`, end of file):

(Code block 1 is in `red/509.md` beside this plan. Read it when this ticket starts.)

Append to `runtime/tests/test_guard_current_state.py` (after `test_check_says_missing_without_a_system_description`, end of file):

(Code block 2 is in `red/509.md` beside this plan. Read it when this ticket starts.)

**RED evidence**

(Code block 3 is in `red/509.md` beside this plan. Read it when this ticket starts.)

The one pass is `test_docs_affected_still_flags_a_cited_name_in_any_changed_line`. No collection or fixture errors.

**Risks and things that cannot be met exactly**

- **"Inside its own definition" is only as good as git's hunk header.** Without a `diff=python` attribute, git's header is the last column-0 line before the hunk. A method cited as `Klass.meth` gets the header `class Klass:`, so a change inside `meth` is missed unless `_defines` also accepts a header defining the owner (`Klass`), which then flags every change in the class. Code added at column 0 directly after a function also carries that function's header (a false reason). Cheap mitigation: ignore the header when the hunk's first changed line starts at column 0. Neither case has a test here; the owner should pick the dotted-symbol rule.
- **Definition keywords are a fixed list.** Go receiver methods and Java-style `public void name(` need extra alternatives. I did not check which languages the repo's docs cite.
- **The text format `note <doc>: ...` and the `all_rows` flag are my choices**, pinned by two tests. JSON output omits notes-only docs, so they are visible only in text output.
- **The "keeps current behaviour" decision keeps `docs-affected` loose** (the guard test pins a `cites ...::add` reason from a call inside `mul`). If the owner meant the tighter match there too, that test flips.
- The real `docs/current-state.json` has 14 drift rows today; expect that count to drop sharply on recompile, which will show in the diff.

---

### 510: docs-check fails on citations that are illustrations
**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** docs/WORKFLOW_COMMANDS.md, docs/v0.5.0-restructure-plan.md, docs/workflow/spec-complete.md, docs/intake-existing-docs.md, docs/domain/features.md, docs/domain/glossary.md, docs/architecture/api-reference.md, docs/workflow/spec-current.md
**Depends on:** 509
**Type:** test

**Planning decisions (these outrank the text below and the ticket):**
- Owner decision 2026-12-07, overriding the frontmatter plan for one doc: `docs/workflow/spec-complete.md` gets NO frontmatter, because skill-linter rule H13 requires a workflow doc to open with its H1. Reword its evidence cell so it is no longer in citation form, for example: `loadConfig` in `src/config.ts` reads `BACKEND_URL` since this diff. Only `docs/WORKFLOW_COMMANDS.md` and `docs/v0.5.0-restructure-plan.md` get the `example-citations:` block. Where the section below says three docs get frontmatter, this paragraph wins.
- `make validate` must exit 0; the H13 failure the planner reports does not arise once spec-complete.md has no frontmatter.

In `runtime/ticket_guard/docs.py::check`, read `frontmatter(text).get("example-citations", [])` (coerce a scalar to a list, as `related` does) right before the citation loop. Build `path::symbol` strings from `citations(text)`, drop the listed ones from `cited`, and append `"{doc}: example-citations lists {e}, but the doc does not cite it"` for each listed string with no matching citation. No new parser and no `CITE` change: `frontmatter` already reads block and inline lists under any key. Entries are bare (no backticks, no `()`), so the frontmatter never matches `CITE` itself. Then run `make guard` to rebuild `plugin/runtime/guard.pyz`.

Docs: none of the three has frontmatter today, so each gets a new leading block `---` / `example-citations:` / `  - <string>` / `---`. The string is `path::symbol` for `docs/WORKFLOW_COMMANDS.md` and `docs/v0.5.0-restructure-plan.md`, and `src/config.ts::loadConfig` for `docs/workflow/spec-complete.md`. Document the key in `plugin/references/intake/rules.md` (frontmatter table plus one sentence after the "Cite only the project's own code" paragraph). Rewrite `docs/intake-existing-docs.md` line 38. In `plugin/commands/spec/current.md`, Step 1 item 3 gains: "A `docs-check` row for a doc other than `docs/system-description.md` is not this command's to fix: copy it into the report and go on." Step 2, after "fails on a `verified` that isn't a commit.", gains: "The commit needs no row for `docs/system-description.md`. A row for any other doc does not block it: leave that doc unchanged and list the row in the report as pending for its owner. When such a row only illustrates the citation format, the owner's fix is to list the exact string under `example-citations:` in that doc's frontmatter." Mirror that in `docs/workflow/spec-current.md` line 9 (replace "`guard docs-check` must pass before the commit"). Pin the new text in `scripts/test-command-rules.sh` beside lines 281 to 286 (`example-citations` in rules.md, "does not block it" in Step 2 and on the page).

**RED:** `test_check_skips_a_citation_the_doc_lists_as_an_example`, `test_check_still_reports_a_missing_path_the_doc_does_not_list_as_an_example`, `test_check_reports_a_listed_example_the_doc_no_longer_cites`. Command: `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_docs.py -q -p no:cacheprovider -k "example"`

**Acceptance criteria:**
- [x] The three tests pass and the file stays green: the RED command without `-k` (prototype: 34 passed)
- [x] `PYTHONPATH=runtime uv run -q --no-project python -m ticket_guard docs-check` at the repo root prints `docs consistent`, exit 0
- [x] `bash scripts/test-command-rules.sh` and `bash scripts/test-command-docs.sh` pass, with the new assertions
- [x] `make guard` then `make guard-check` exits 0
- [x] `make validate` exits 0 (blocked today, see finding)
- [x] `make test` exits 0

**RED test code**

File `runtime/tests/test_guard_docs.py`, inserted directly after `test_check_flags_a_citation_into_vendored_code` (after its closing `)`):

(Code block 1 is in `red/510.md` beside this plan. Read it when this ticket starts.)

**RED evidence**

```
E       AssertionError: assert ['guide.md: c...es not exist'] == []
E         Left contains one more item: 'guide.md: cites path::symbol, but path does not exist'
E         At index 0 diff: 'guide.md: cites path::symbol, but path does not exist' != 'guide.md: cites src/gone.py::f, but src/gone.py does not exist'
E         At index 0 diff: 'guide.md: cites path::symbol, but path does not exist' != 'guide.md: example-citations lists old/file.py::gone, but the doc does not cite it'
3 failed, 31 deselected in 0.15s
```

**Site and schema finding**

- **Site build:** no schema sees the key. `site/src/components/site-sync/sync.mjs::splitFrontmatter` discards source frontmatter in `syncDocs` (WORKFLOW_COMMANDS) and `syncWorkflowDocs` (spec-complete), and writes its own title and description. `docsSchema()` in `site/src/content.config.ts` only validates the generated pages. The restructure plan is not published.
- **Notes front matter check:** `.github/workflows/notes-check.yml` reads `notes_paths: notes/**/*.md` from `.copier-answers.yml`, so `.handbook/base-schema` never touches `docs/`.
- **Cannot be met as written:** with frontmatter on `docs/workflow/spec-complete.md`, `uvx skill-linter@0.5.1 release` fails: `docs/workflow/spec-complete.md:1 error H13 workflow-doc-opening workflow doc must open with an H1 title`. `make validate` therefore fails. I prototyped the whole change and reverted it; everything else passed (docs-check exit 0, rules suite 222 passed, docs suite 110 passed, `stamp --check` 0). Choices for the owner: a skill-linter release where H13 skips a leading frontmatter block plus a `runtimePin` bump (clean, another repo), or `workflow-doc-opening = "warning"` under `[tool.skill-linter.severity]` in `pyproject.toml` (one line, loosens the rule for every workflow doc; I did not run this variant).

---

### 505: guard current-state --check reports fresh when the compiled state is behind the code
**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** docs/architecture/api-reference.md, docs/COMMON_GROUND.md, docs/workflow/spec-create.md, docs/workflow/spec-triage.md, docs/current-state.json (recompiled)
**Depends on:** 509
**Type:** test

**Planning decisions (these outrank the text below and the ticket):**
- The live drift scan makes `--check` take about five seconds in this repository. Accepted; add no cache.
- Replace the planner's criterion about rerunning `spec:current` with the compile below.
- Before `ticket:complete`, run `guard current-state` with the rebuilt archive and include `docs/current-state.json` in this ticket's one commit, then confirm the first word of `guard current-state --check` is `fresh`. The run allows one commit per ticket, so the compile never gets a commit of its own.

Change `runtime/ticket_guard/currentstate.py::check` only; it keeps returning one `str` whose first line is the state word. After the existing `Last updated` comparison passes, call `build(cwd)` inside `try/except GuardError` (an error gives `stale` with the error text as the second line) and compare `live["findings"]` and `live["drift"]` with the compiled lists. `build` already adds the `source` keys, so rows compare equal right after a compile, and #509's `notes` shape comes along without extra code. A mismatch returns one of:
- ``stale\ncurrent-state.json does not match intake-findings.md; run `spec:current` ``
- ``stale\ncurrent-state.json does not match `guard docs-drift`; run `spec:current` ``

When still fresh, add at most one warning line. Take `built_at.head`; if `git(cwd, "merge-base", "--is-ancestor", head, "HEAD", check=False)` fails (use `subprocess` return code as `docs._is_commit` does), return ``fresh\nwarning: cannot tell what changed since current-state.json was built: its commit <sha7> is not an ancestor of HEAD; run `spec:current` ``. Otherwise list files with `git log --format= --name-only --no-renames <head>..HEAD`, keep those matching `docs.sources(sd_text)` through `fnmatch`, and if any, return ``fresh\nwarning: files under the sources of system-description.md changed since current-state.json was built (<sorted files, comma separated>); run `intake`, then `spec:current` ``. In `runtime/ticket_guard/cli.py::cmd_current_state`, compare `state.split("\n", 1)[0]` with `fresh`. Update the `check` docstring, then run `make guard`.

Prose to update with the new rule (stale also on findings or drift mismatch; `fresh` may carry a `warning:` line that never stops a command): `plugin/commands/common-ground.md` line 73, `plugin/commands/spec/triage.md` lines 75 to 76, `plugin/commands/spec/diff.md` line 31, `plugin/commands/spec/create.md` Setup step 6, `docs/COMMON_GROUND.md`, `docs/workflow/spec-create.md`, `docs/workflow/spec-triage.md`, `docs/architecture/api-reference.md` line 143, and a `CHANGELOG.md` Unreleased entry.

**RED:** `test_check_stays_fresh_and_warns_when_a_later_commit_touches_a_described_source`, `test_check_says_stale_once_the_findings_change`, `test_check_says_stale_once_the_drift_list_changes`, `test_check_stays_fresh_and_warns_when_the_build_commit_is_not_an_ancestor` fail; `test_check_prints_only_fresh_right_after_a_compile` and `test_check_does_not_warn_when_a_later_commit_touches_an_unrelated_file` are pins that pass before and after.
`cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_current_state.py -q -p no:cacheprovider -k "check"`

**Acceptance criteria:**
- [ ] The six tests pass with the 5 older `test_check_says_*` tests: the RED command above prints `11 passed`
- [ ] Whole file passes: same command without `-k`
- [ ] `guard.pyz` rebuilt: `make guard` then `make guard-check`
- [ ] Command text still pinned: `bash scripts/test-plugin-tree.sh` (lines 215 to 218 grep for `current-state --check` and `never stops for it`), `bash scripts/test-command-docs.sh`, `bash scripts/test-command-rules.sh`
- [ ] In this repo, `PYTHONPATH=runtime python3 -m ticket_guard current-state --check` prints `fresh` first after `spec:current` is rerun
- [ ] `make validate`
- [ ] `make test`

**RED test code**

Append at the end of `runtime/tests/test_guard_current_state.py` (after `test_check_says_missing_without_a_system_description`, line 179):

(Code block 1 is in `red/505.md` beside this plan. Read it when this ticket starts.)

**RED evidence**

(Code block 2 is in `red/505.md` beside this plan. Read it when this ticket starts.)

**Cannot be met as written, and risks**

- **Two of the six tests cannot fail first.** "Fresh with no warning after a build" and "unrelated file gives no warning" describe today's output, so they pass before the change and serve as pins against a noisy implementation.
- **Speed.** The live drift scan takes about 5 seconds in this repository (`guard docs-drift` plus the check, timed here), where `--check` is instant today. `common-ground`, `spec:create` and `spec:triage` each call it once. I planned no cache; the owner should accept the cost or ask for a shortcut.
- **Order with #509 matters.** Before #509, a sources match on a description that has `verified:` is a drift row, so the warning case would print `stale`. The warning tests therefore use a description without `verified:`, which holds under both shapes. The real `docs/system-description.md` has both keys, so the owner's warning rule only works there once #509 lands.
- **Drift test and #509.** It edits a line inside the cited `add`, which #509's stricter symbol match should still count. If #509 changes that, this test needs a look.
- **Existing compiled state.** After #509 moves the schema to 2, `docs/current-state.json` in this repo needs a `spec:current` rerun or `--check` prints `stale`.

---

### 511: spec:current leaves steps unstated
**Skill:** fullstack-dev-skills:code-documenter, fullstack-dev-skills:test-master
**Docs:** docs/workflow/spec-current.md, docs/WORKFLOW_COMMANDS.md, docs/workflow/intake-create-system-description.md
**Depends on:** 510
**Type:** test

**Planning decisions (these outrank the text below and the ticket):**
- This ticket edits the same Step 2 paragraph as 510. Keep 510's sentences unchanged and keep the `## Step 2` and `## Step 3` headings, which the shell suite uses to cut the text it checks.

`plugin/commands/spec/current.md`, four edits.
- Line 35, replace the parenthesis with: "(its rerun path: fold in the completed specs its `## Change history` doesn't list, or check the code changed since the `verified:` commit when it lists them all)".
- Line 38, end the sentence with: "Also load: fullstack-dev-skills:spec-miner, fullstack-dev-skills:security-reviewer, fullstack-dev-skills:code-documenter."
- Line 40, append to the brief: "No completed spec is missing from the Change history: check the description against the code changed since its `verified:` commit and add no Change history row."
- Line 45, after the `verified:` sentence add: "Set the `**Last updated:**` line below the summary to today's date and the same SHA (`**Last updated:** <YYYY-MM-DD> at <short-sha>`): `guard current-state` compiles its `built_at` from that line, and `guard current-state --check` compares the result." Change the commit clause to: "`docs(system): fold <specs> into the system description`, or `docs(system): fold the code changes since <sha> into the system description` when no spec was folded in (`<sha>` is the `verified:` value before this run),".
- Line 61: `| Component | Status | Wired by |`, and after the template: "`Wired by` is the call path the description or the architect's check cites for the component, `none` when it isn't wired."

Other files:
- `plugin/references/intake/procedures/create-system-description.md` line 66, append to the Incremental pass bullet: "No completed spec is missing from the Change history: check each section against the code changed since the `verified:` commit, add no Change history row, and name that commit in the Accuracy audit."
- `docs/workflow/spec-current.md` line 9: after "since it was last updated." add "When no spec was completed since the last run, it checks the code changed since the description's `verified:` commit instead."; after the `verified:` clause add "and its `**Last updated:**` line, which `guard current-state` reads, moves with it". Line 11: "lists the components with their status and the call path that wires it".
- `docs/WORKFLOW_COMMANDS.md` line 138: "...and the specs completed since its last update (or the code changed since then, when there are none)".
- `docs/workflow/intake-create-system-description.md` line 32: "...to fold in anything still missing, or the code changes when no spec is missing, then compiles...".

**RED:** the block below, run with `bash scripts/test-command-rules.sh | sed -n '/#511/,/^docs:verify/p'` (new results only) and `bash scripts/test-command-rules.sh | tail -1`.

**Acceptance criteria:**
- [ ] `bash scripts/test-command-rules.sh` ends `Results: 236 passed, 0 failed`
- [ ] `bash scripts/test-command-docs.sh` passes (last line of `current.md` still the Documentation link)
- [ ] The #510 sentences in `current.md` are unchanged: `git diff` shows no edit to them
- [ ] `make guard-check` passes
- [ ] `make validate` passes
- [ ] `make test` passes

**RED check code**

File `scripts/test-command-rules.sh`, inserted after line 286 (the `the spec:current page says the fold moves verified:` assertion), before `echo "docs:verify also checks..."`. It reuses `$cur2` from line 282.

(Code block 1 is in `red/511.md` beside this plan. Read it when this ticket starts.)

The skills loop reads the list from the procedure, so the command and the procedure cannot disagree again.

**RED evidence**

At `3dbc1bc`, suite only changed (paths shortened):

(Code block 2 is in `red/511.md` beside this plan. Read it when this ticket starts.)

Exit 1. The only FAIL lines in the whole run are these 12. Baseline before the edit and after `git checkout -- .`: `Results: 222 passed, 0 failed`. `git status --short` printed nothing.

**Risks and things that cannot be met as written**

- **Starting commit:** the worktree was at `3071731`; I detached to `3dbc1bc` as instructed and left it there.
- **Existing pins survive:** lines 205 and 281 to 286 pin `` (`wired`, `built, not wired`, `planned`) ``, `` `verified:` ``, `git rev-parse --short HEAD` and `guard docs-check`. None of the planned edits removes them. `scripts/test-eval-loop.sh:376` scores the description commit with `^docs\(system\): fold`; the new subject keeps that prefix.
- **Wired by has no source in the template:** the procedure's output template (line 94) lists "component, what it does, status" with no call-path column. Only this repo's own description has `Wired by`. The planned sentence therefore lets the report take the path from the architect's check. Adding the column to the template is a separate decision, not planned here.
- **Ticket's "Done when" is weaker than the plan:** it names only `test-command-docs.sh`, which cannot see any of the four fixes.
- **#510 overlap:** #510 edits the same Step 2 paragraph; if it moves the `## Step 2` or `## Step 3` headings, `$cur2` breaks for old and new assertions alike.

---

### 513: scripts/migrate-frontmatter.py is built and nothing runs it
**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** docs/operations/configuration.md, docs/architecture/file-tree.md, docs/intake-findings.md, docs/system-description.md, docs/current-state.json (recompiled)
**Depends on:** none
**Type:** test

**Planning decisions (these outrank the text below and the ticket):**
- Owner decision 2026-12-07: remove the script, do not wire it.
- The "no reference left" check accepts two dated lines: the audit entry in `docs/operations/configuration.md` and the comment in the new test.
- Order inside the one commit: take `git rev-parse --short HEAD`, set `verified:` and the `**Last updated:**` line in `docs/system-description.md` to it, run `guard docs-check`, then compile. Before `ticket:complete`, run `guard current-state` with the rebuilt archive and include `docs/current-state.json` in this ticket's one commit, then confirm the first word of `guard current-state --check` is `fresh`. The run allows one commit per ticket, so the compile never gets a commit of its own.

Remove the script, do not wire it. Delete `scripts/migrate-frontmatter.py`. In `scripts/tests/test_intake_owasp.py` replace lines 60 to 62 with the RED test below. Then edit the docs:
- `docs/architecture/file-tree.md`: delete line 47.
- `docs/operations/configuration.md` line 94: rewrite to "The guard and the scripts use the Python standard library only." Leave line 141 as dated history and add a new Accuracy audit bullet under it saying #513 removed the script, so the scripts are standard library only again.
- `docs/intake-findings.md` line 37: drop "and `migrate-frontmatter.py`" and recount the "54 undocumented functions" figure, or mark it as counted before #513.
- `docs/system-description.md`: delete the component row at line 48 and add an Accuracy audit bullet for the row removal.

No other file names the script. `pyproject.toml`, `Makefile`, `.github/`, `site/` and `.pre-commit-config.yaml` have no reference, and no manifest or lockfile carries PyYAML for it (`.handbook/base-schema/check-notes.py` declares its own inline). `CHANGELOG.md` line 624 stays.

Order for the description and the compiled state, per `plugin/commands/spec/current.md` steps 2 and 3:
1. Take `git rev-parse --short HEAD` before committing.
2. Set both `verified:` and the `**Last updated:** <date> at <sha>` line in `docs/system-description.md` to that sha.
3. Run `guard docs-check`.
4. Commit the removal and doc edits with a `Ticket:` trailer, so `guard docs-drift` does not report a hand edit.
5. Only then run `guard current-state`, and commit `docs/current-state.json` alone as `docs(system): compile current state`. It records `built_at.head` and the drift rows from git history, so it must run after the commit in step 4.

**RED:** `test_A03_the_scripts_import_the_standard_library_only`, run with `cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/test_intake_owasp.py -q -p no:cacheprovider`

**Acceptance criteria:**
- [ ] `test ! -e scripts/migrate-frontmatter.py`
- [ ] The RED command above passes (28 passed)
- [ ] `git grep -n -i 'migrate-frontmatter\|migrate_frontmatter' -- ':!CHANGELOG.md' ':!docs/specs'` prints only the two dated lines: the new test comment and `docs/operations/configuration.md` line 141
- [ ] `guard current-state --check` prints `fresh`, and `grep -c migrate docs/current-state.json` prints 0
- [ ] `guard docs-check` reports nothing new for `system-description.md`
- [ ] `make validate`
- [ ] `make test`

**RED test code** (`scripts/tests/test_intake_owasp.py`, replacing `test_A03_the_scripts_import_one_third_party_package` at lines 60 to 62):

```python
def test_A03_the_scripts_import_the_standard_library_only() -> None:
    # #513 removed migrate-frontmatter.py, the one script that imported an unpinned package (PyYAML).
    assert _third_party_imports(list((ROOT / "scripts").glob("*.py"))) == set()
    assert not (ROOT / "scripts" / "migrate-frontmatter.py").exists()
```

It needs no new imports. The old test pinned the import set at `{"yaml"}` because intake:testing-owasp found that the config doc's "standard library only" claim was false for this one script.

**RED evidence** (at 3dbc1bc, worktree restored afterwards, `git status --short` empty):

```
>       assert _third_party_imports(list((ROOT / "scripts").glob("*.py"))) == set()
E       AssertionError: assert {'yaml'} == set()
E         Extra items in the left set:
E         'yaml'
tests/test_intake_owasp.py:62: AssertionError
FAILED tests/test_intake_owasp.py::test_A03_the_scripts_import_the_standard_library_only
1 failed, 27 passed in 0.13s
```

**Cannot be met as written, and risks:**
- **Line 122 does not name the script.** At 3dbc1bc `docs/system-description.md` mentions it only at line 48. The 2026-12-06 audit bullet saying the parser "accepts all 10 rows" is dated history and stays; the new bullet should say 9 rows.
- **A strict "no reference" grep cannot pass.** `docs/operations/configuration.md` line 141 is a dated audit entry and the new test comment names the file. Either accept those two lines, as the criterion above does, or reword both.
- **`guard current-state --check` is a weak check.** It only compares the sha on the `Last updated` line with `built_at.system_description` (`runtime/ticket_guard/currentstate.py::check`). It prints `fresh` even if the row is deleted and nothing is recompiled, which is why the `grep -c migrate` criterion is there.
- **No shell suite fails on the deletion.** None of `scripts/test-*.sh` lists or counts the files in `scripts/`. The matches in `test-plugin-tree.sh`, `test-eval-intake.sh` and `test-eval-loop.sh` are unrelated.
- **The two-commit order may clash with the ticket workflow.** If it allows one commit per ticket, the recompile has to be amended into it or the rule relaxed.
- **`docs/operations/configuration.md` and `docs/architecture/file-tree.md` are already in drift.** Editing them does not need a `verified:` bump, and this ticket does not re-audit them.

---

### 512: Rerun intake for the ten docs that cite changed guard code
**Skill:** fullstack-dev-skills:code-documenter, fullstack-dev-skills:spec-miner
**Docs:** the ten docs the section names; docs/current-state.json (recompiled)
**Depends on:** 508, 509, 510, 513
**Type:** stand-in

**Planning decisions (these outrank the text below and the ticket):**
- This ticket moves each doc's `verified:` to the ticket's start SHA. That overrides the `ticket:execute` rule to leave `verified:` alone: a drift repair has to move it, as `plugin/references/intake/rules.md` says under Reruns.
- `intake <procedure>` is not used: writing agents are forbidden while a ticket marker exists. The session re-audits each doc itself. The authorization doc's second pass starts one read-only `fullstack-dev-skills:code-reader` agent, which is allowed.
- All ten docs stay in one ticket. When the authorization second pass cannot finish, block the ticket with that reason; do not skip the doc.
- RED, with an explicit shell so the leading `!` works: `guard run red --type stand-in -- bash -c "! uv run -q --no-project --python '>=3.11' plugin/runtime/guard.pyz docs-drift | grep -E '^(architecture/(api-reference|data-model|external-integrations|file-tree)|domain/(features|glossary|user-model)|security/(authorization|security)|operations/configuration)\.md '"`. Checked at planning: the grep matches 10 rows today, so the check fails before the change.
- Before `ticket:complete`, run `guard current-state` with the rebuilt archive and include `docs/current-state.json` in this ticket's one commit, then confirm the first word of `guard current-state --check` is `fresh`. The run allows one commit per ticket, so the compile never gets a commit of its own.

Rerun in the main session. `intake <procedure>` is not usable here: `rules.md` ("Agents and commits") and `unattended.md` forbid writing agents while a ticket marker exists. For each doc, follow "Reruns" in `plugin/references/intake/rules.md` plus the audit phase of its procedure: read its `guard docs-drift` row, re-audit against the code at the ticket's start SHA, edit only the claims the code no longer bears out, keep hand edits (all ten show "edited outside the workflow"), give changed prose the human-voice pass, set `verified:` to the start SHA, and add a dated `## Accuracy audit` entry. Add `guard tally` wherever a doc lists the guard's commands.

Order: `architecture/file-tree.md` (document-file-tree), `architecture/data-model.md` (document-data-model), `architecture/external-integrations.md` (document-integrations), `architecture/api-reference.md` (document-api, keep OP ids), `domain/user-model.md` (document-user-model), `domain/features.md` (document-features), `domain/glossary.md` (document-glossary), `security/security.md` (document-security), `security/authorization.md` (document-authorization, with its second pass), `operations/configuration.md` (document-config). Then run `guard current-state` if `docs/intake-findings.md` changed, and list `system-description.md` changes as pending (under a goal `spec:current` edits no doc).

**RED:** the stand-in check in the planning decisions above, run through `bash -c`. It fails before the change because `guard docs-drift` prints a row for each of the ten docs.

**Acceptance criteria:**
- [x] The RED command exits 0 after `ticket:complete` commits: `guard docs-drift` prints no row for any of the ten
- [x] `guard docs-check` prints `docs consistent`, exit 0
- [x] Each doc's `verified:` is the ticket's start SHA and has a new audit entry: `git diff <start> -- docs | grep -c '^+verified:'` gives 10
- [x] `guard current-state --check` prints `fresh`
- [x] `make guard-check`, `make validate` and `make test` exit 0

**Point 1.** Shared by all ten: the attended command is `intake <procedure>` (doc-writer agent), and the rerun path is "Reruns" in `rules.md`. Every procedure has one MANDATORY CHECKPOINT before writing; `rules.md` line 134 and "In a goal run" turn it into a `Checkpoint draft:` with no stop. In this ticket the draft goes in the ticket's evidence notes.

| Doc | Procedure | Skills named (beyond code-documenter, spec-miner) | Owner stops | Unattended? |
|---|---|---|---|---|
| file-tree | document-file-tree | framework skill (none fits) | checkpoint | yes |
| data-model | document-data-model | architecture-designer, python-pro | checkpoint | yes |
| external-integrations | document-integrations | api-designer, cloud-architect, python-pro | checkpoint | yes |
| api-reference | document-api | api-designer, secure-code-guardian | checkpoint | yes |
| user-model | document-user-model | architecture-designer, python-pro | checkpoint | yes |
| features | document-features | feature-forge | checkpoint | yes |
| glossary | document-glossary | none | checkpoint | yes |
| security | document-security | secure-code-guardian, security-reviewer | checkpoint | yes |
| authorization | document-authorization | secure-code-guardian, security-reviewer | checkpoint, plus second-pass hand-back | yes, see below |
| configuration | document-config | cloud-architect, devops-engineer, python-pro | checkpoint | yes |

Authorization hand-back (procedure lines 129 to 150): after the matrix is written, the writer archives a clean copy of the code to a scratch folder outside the repo, splits the inventory into batches of about 60 operations, returns them to the `intake` command and stops. The command starts one fresh `code-reader` per batch (given only inventory rows, principals, invariants and the copy's path) and resumes the writer. It is "expected, in a goal run too", so it is no owner stop. Here the main session plays both roles: it starts the read-only `code-reader` itself (allowed under a marker), compares cells, then deletes the copy. The matrix is one batch. The ticket should finish it. `guard block` works per ticket, so a failed second pass blocks all ten.

**Point 2.** `docs.py::drift` walks `verified..HEAD` and skips any commit touching the doc whose body has a line matching `^(Intake|Ticket): \S`. `ticket:complete`'s commit carries `Ticket: 512`, which is enough; no `Intake:` trailer is needed. `verified:` must move to the start SHA, otherwise older code commits stay in range. This overrides `ticket:execute` line 108 ("leave its `verified:`"); `rules.md` sets it at a drift repair. State that in the plan.

**Point 3.** Keep one ticket, no split by family: `related:` links cross every family, one commit keeps them two-way, and one RED command covers all. Optional proposed tracker change: carve `security/authorization.md` into its own ticket depending on #512, so a second-pass failure blocks one doc, not ten.

**Stops that would block:** the `fullstack-dev-skills:code-reader` agent failing to start; the hooks refusing a doc edit under `--type stand-in`.

### current-state-and-drift-rv-2: a saved patch restores the exact bytes of the work
**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** none (`docs/GOAL_RUNS.md` line 48 and `plugin/references/specs/unattended.md` line 59 already say the work can be re-applied with `git apply`; the fix makes that true. Optional one sentence in `unattended.md`: block refuses and resets nothing when the saved patch does not apply to the start state.)
**Depends on:** none
**Type:** test

Fix ticket for review finding F4. The verifier's reproduction is held in the owner's notes, outside git.

**Planning decisions (these outrank the text below):**
- Keep the textconv case and the `--no-textconv --no-ext-diff` flags the planner added beyond the four cases the owner listed: they serve the byte-for-byte decision.
- The test counts in this section were measured with this ticket alone on `35a0aed`. The other fix tickets add tests to the same files, so a whole-file count will be higher: report the count you get, and require zero failures.

In `runtime/ticket_guard/gitutil.py`, drop the `raw` parameter from `git()` and add `git_bytes(cwd, *args, stdin: bytes | None = None, env: dict[str, str] | None = None, check: bool = True) -> bytes`: `subprocess.run` with no `text=`, stdout returned untouched, a non-zero exit raised as `GuardError(f"git {' '.join(args)} failed: {first stderr line}")` (stderr decoded with `errors="replace"`, first line only, so the message stays one line). Add one shared argument tuple `WORK_DIFF = ("diff", "--binary", "--no-textconv", "--no-ext-diff")`. `raw=True` has exactly two callers, both diff-for-patch: `block.py::_save_and_restore` and `boundary.py::rerun`. Every other `git()` caller (metrics, hooks, marker, specstatus, files, currentstate, plan, docs, and `boundary.py` worktree/scan/ls-files) reads names, SHAs or text diffs for parsing and stays on the text `git()` unchanged.

`block.py::_save_and_restore`: `diff = git_bytes(cwd, *WORK_DIFF, start_sha, "--", ".", <excludes>)`, `patch.write_bytes(diff)`. When `diff` is non-empty and before the `git reset --hard`, prove the written file: build a temporary index (`GIT_INDEX_FILE` in a `tempfile.TemporaryDirectory`, `git read-tree <start_sha>`), then `git apply --check --cached <patch file>` with that index, run from the repo top. The working tree and the real index are never touched. On failure raise `GuardError(f"the patch saved for ticket {ticket} does not apply to its start state; nothing was reset: {git's first error line}")`. `boundary.py::rerun`: `diff = git_bytes(cwd, *WORK_DIFF, "HEAD")` and `git_bytes(wt, "apply", "--whitespace=nowarn", stdin=diff)`, which removes the `check=True` traceback; delete the now unused `import subprocess` there. Rebuild the archive with `make guard`.

**RED:** `test_block_saves_a_patch_that_restores_the_exact_bytes_of` (4 cases), `test_block_saves_the_real_change_when_a_textconv_filter_is_set_for_the_file`, `test_block_refuses_and_leaves_the_tree_when_its_patch_does_not_apply_to_the_start_state`, `test_rerun_gives_the_candidate_the_exact_bytes_of_a_crlf_file`. Command: `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_block.py tests/test_guard_boundary.py -q -p no:cacheprovider -k "exact_bytes or textconv or does_not_apply"`
**RED files:** runtime/tests/test_guard_block.py, runtime/tests/test_guard_boundary.py
**Proved:** failed 6 of 7 before, passed 7 of 7 with a throwaway implementation (the binary-file case already passes at 35a0aed: a binary hunk is base85 ASCII; it stays as the regression case the ticket lists)
**Acceptance criteria:**
- [ ] The seven new tests pass: the RED command above
- [ ] The earlier patch tests pass unchanged: `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_block.py tests/test_guard_boundary.py -q -p no:cacheprovider -k "never_discards or ends_on_a or blank_line"`
- [ ] Both files pass whole (65 tests): `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_block.py tests/test_guard_boundary.py -q -p no:cacheprovider`
- [ ] No `raw=` caller is left: `grep -rn "raw=" runtime/ticket_guard` prints nothing
- [ ] The archive is rebuilt: `make guard && make guard-check`
- [ ] The repository's `verify` commands pass

**RED test code:** in `red/current-state-and-drift-rv-2.md` beside this plan, with the planning evidence. Read it when this ticket starts.

### current-state-and-drift-rv-1: the tamper scan sees namespaced test declarations again
**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** none. `docs/domain/features.md:60`, `docs/domain/glossary.md:39` and `docs/architecture/api-reference.md:130` only say "tests with no assertion", which stays true. The 506 section of `docs/specs/todo/current-state-and-drift/implementation-plan.md` (lines 66 and 70, "Known cost, accepted: `t.test('sub', ...)` no longer counts") is superseded by this ticket; it is spec history, so the owner decides whether to annotate it.
**Depends on:** none
**Type:** test

Fix ticket for review finding F1. The verifier's reproduction is held in the owner's notes, outside git.

**Planning decisions (these outrank the text below):**
- This ticket supersedes the cost ticket 506 accepted (`t.test('sub', ...)` no longer counting). Leave the 506 section as history.
- The test counts in this section were measured with this ticket alone on `35a0aed`. The other fix tickets add tests to the same files, so a whole-file count will be higher: report the count you get, and require zero failures.

In `runtime/ticket_guard/boundary.py`, add one alternative to `TEST_CASE` and leave the existing ones (including 506's `(?<!\.)` lookbehind) untouched: `(?<![/\w$])[A-Za-z_$][\w$]*\.(it|test|specify)(\.\w+)*\s*\(\s*['\"`{]`. A dotted call counts when an identifier sits directly before the dot, that identifier does not follow a `/` (so the flags of `/a/gi.test('x')` are not read as a name), and the first argument opens a string, a template literal or an object literal. `TEST_CASE` has one caller, `boundary.scan` line 266 (`elif TEST_CASE.search(text) and not ASSERTION.search(text)`), which needs nothing else; `ASSERTION`, `_python_flags` and the flag text `no assertion in the file` stay as they are. Rebuild the archive with `make guard`.

Add two parametrised tests to `runtime/tests/test_guard_boundary.py`, directly before `test_tamper_scan_flags_changed_snapshots_not_new_ones`, calling `boundary.scan(git_repo.root, start)` on the `git_repo` fixture. Regex-method calls that still match under the rule: `re.test("abc")`, `this.re.test("abc")`, ``re.test(`${x}`)``, that is, a named pattern tested against a literal. Accepted: it only produces a flag in a file the guard treats as a test, changed in the ticket, holding no assertion the scan's pattern recognises; a helper that tests a constant string is rare, and 506's real case (`pattern.test(value)`) stays unmatched. Not matched: `/a/.test("x")`, `/a/gi.test("x")`, `re.test(s)`, `foo().test("x")`, `patterns[0].test("x")`, `new RegExp(..).test("x")`.

**RED:** `test_tamper_scan_flags_a_namespaced_test_case_with_no_assertion` (8 cases), `test_tamper_scan_still_raises_no_flag_for_a_regex_test_call` (7 cases, regression pin); `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_boundary.py -q -p no:cacheprovider -k "namespaced_test_case or still_raises_no_flag"`
**RED files:** runtime/tests/test_guard_boundary.py
**Proved:** failed 8 of 15 before, passed 15 of 15 with a throwaway implementation (the 7 that pass before are the regression pin, by design)
**Acceptance criteria:**
- [ ] The six namespaced forms, the options-object form and the stripped-assertion case each raise one `no-assertion` flag, and regex `.test(` calls raise none: the RED command reports `15 passed`
- [ ] Every 506 test passes unchanged: `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_boundary.py -q -p no:cacheprovider` reports `52 passed`
- [ ] `git diff 35a0aed -- runtime/tests/test_guard_boundary.py | grep -c '^-[^-]'` prints `0` (no existing test line removed)
- [ ] The archive is rebuilt: `make guard && make guard-check` exits 0
- [ ] The repository's `verify` commands pass

**RED test code:** in `red/current-state-and-drift-rv-1.md` beside this plan, with the planning evidence. Read it when this ticket starts.

### current-state-and-drift-rv-3: the tamper scan uses the test patterns the ticket started with, and records them
**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** `docs/operations/configuration.md` (the `guard.testPatterns` row: the tamper scan reads the list as committed at the ticket's start SHA, RED and the freeze read the working tree; add `runtime/ticket_guard/files.py::test_patterns` to "Read in"). `docs/security/authorization.md` (OP-012 notes near line 115: the scan takes its patterns from the start SHA, a change in the working tree or at HEAD raises `patterns-changed`, which blocks in goal mode and takes `--reason` attended; the "Shell commands" row at line 139 can keep its wording). `docs/architecture/api-reference.md` (OP-010..013 steps: add the `patterns-changed` flag and the `patterns` field of the `tamper_scan` record). `plugin/commands/ticket/complete.md` (the `guard tamper-scan` comment at line 40: add "changed test patterns").
**Depends on:** none
**Type:** test

Fix ticket for review finding F11. The verifier's reproduction is held in the owner's notes, outside git.

**Planning decisions (these outrank the text below):**
- Re-planned on 2026-12-08 after a Blocked first attempt. Write the tests exactly as `red/current-state-and-drift-rv-3.md` now has them: the fixture test loses its assertion (`no-assertion`), and no skip text appears anywhere in the test code. Do not reuse the earlier attempt's saved patch or its test code. Where the criteria below say a weakened or skipped test, read a test that lost its assertion.
- Added criterion: `guard tamper-scan` reports no flag for `runtime/tests/test_guard_boundary.py`.
- Two related pattern cases are known and out of this ticket. Do not widen it.
- The docs must say that a pattern change made during a ticket is not used by that ticket's scan and raises `patterns-changed`.
- The test counts in this section were measured with this ticket alone on `35a0aed`. The other fix tickets add tests to the same files, so a whole-file count will be higher: report the count you get, and require zero failures.

Give `runtime/ticket_guard/settings.py::load` and `::get` an optional `sha: str | None = None`. With a SHA, `load` reads `git show <sha>:.claude/workflow-config.json` (`check=False`; empty output means no file, so `{}`) through the same JSON parse and `CorruptGuardFile` path. In `runtime/ticket_guard/files.py` add `test_patterns(cwd, sha=None) -> list[str] | None` (`settings.get(cwd, "guard.testPatterns", sha) or None`) and give `test_matcher` the same optional `sha`, built on `test_patterns`. The other callers (`runs.py::red`, `files.py::all_tests`) keep calling `test_matcher(cwd)` unchanged.

In `runtime/ticket_guard/boundary.py::scan`, call `files.test_matcher(cwd, start_sha)`. After the file loop and before the ids are numbered, append one flag when `files.test_patterns(cwd, sha)` for the working tree (`None`) or `"HEAD"` differs from the start SHA's: `{"kind": "patterns-changed", "file": settings.CONFIG, "detail": "guard.testPatterns changed since the start SHA; the scan used the start SHA's patterns"}`. Appending last keeps today's flag ids. `tamper_scan` adds `patterns=files.test_patterns(cwd, ctx["start_sha"]) or "default"` to the evidence record. `cli.py::cmd_tamper_scan` needs no change: it prints the new flag like any other, goal mode says "block the ticket with `guard block`", and an attended session sees `TS<n> patterns-changed .claude/workflow-config.json: ... | reason: missing` and clears it with `--reason TS<n>=<text>`. Rebuild the archive.

**RED:** the eight tests below; `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_boundary.py -q -p no:cacheprovider -k "patterns"`
**RED files:** runtime/tests/test_guard_boundary.py
**Proved:** failed 8 of 8 before, passed 8 of 8 with a throwaway implementation
**Acceptance criteria:**
- [ ] The scan flags weakened tests with the start SHA's patterns when the list is narrowed in the working tree, narrowed and committed, or removed, and adds `patterns-changed`: the RED command above passes, 8 of 8
- [ ] The `tamper_scan` record carries `patterns` (the list, or `"default"`) and untouched patterns add no flag: same command
- [ ] The boundary file still passes: `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_boundary.py -q -p no:cacheprovider` (45 passed)
- [ ] The archive is rebuilt: `make guard && make guard-check`
- [ ] The four docs above state the new behaviour: `grep -n "patterns-changed" docs/security/authorization.md docs/architecture/api-reference.md && grep -n "start SHA" docs/operations/configuration.md`
- [ ] The repository's `verify` commands pass

**RED test code:** in `red/current-state-and-drift-rv-3.md` beside this plan, with the planning evidence. Read it when this ticket starts.

### current-state-and-drift-rv-4: every docs waiver in the plan reaches the reviewer and the gate
**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** none. No doc under `docs/` or `plugin/` states how waivers are read out of the notes; `plugin/skills/ticket-guard/references/hooks-and-commands.md` (Docs waivers row), `plugin/commands/spec/review.md` and `plugin/references/review/rollup.md` say only "the plan's waivers", which stays true.
**Depends on:** none
**Type:** test

Fix ticket for review finding F23 of the plan-checks review. The verifier's reproduction is held in the owner's notes, outside git.

**Planning decisions (these outrank the text below):**
- Planned as `plan-checks-rv-1` on `011184b`; it lands here because this spec's plan holds 35 waivers the gate never saw. `docs.py` is the same file at both commits.
- `REAL_ROWS` holds rows 526 and 525 of the plan-checks plan, read with `git show 011184b:docs/specs/todo/plan-checks/implementation-plan.md | grep '^| 526 \|^| 525 '`. That commit is on the local branch `spec/plan-checks`. Paste the two rows into the test as a literal; the test must not call git.
- After this ticket `guard docs-waivers current-state-and-drift` writes 35 rows. Ruling on them is the docs reviewer's job at the recheck, not this ticket's.
- The test counts in this section were measured with this ticket alone on `35a0aed`. The other fix tickets add tests to the same files, so a whole-file count will be higher: report the count you get, and require zero failures.

Change `runtime/ticket_guard/docs.py::plan_waivers` only. It stops splitting the notes on `;` and parses the one form `docs.py::summary_part` writes, which `boundary.py::summary` joins to the other parts with `; `: `docs: [updated <doc>, <doc>; ]checked <doc> (<reason>), <doc> (<reason>)`. Add a module constant beside `WAIVER`, `DOCS_PART = re.compile(r"(?:^|; )docs: (?:updated [^;]*; )?checked ")`. For each `DOCS_PART` match in a row's notes, read waivers from the end of the match with the existing `WAIVER` pattern anchored (`WAIVER.match(notes, pos)`), continue while `, ` follows the closing parenthesis, and stop otherwise. `WAIVER` stays as it is: `mark_checked` stores every `)` in a reason as `]`, so a reason never holds `)` and ends at the first one, whatever else it holds (`;`, `, `, an open `(`).

The rule to state in the docstring: a waiver is a `<doc>.md (<reason>)` item in the comma list that directly follows `checked ` in the notes' `docs:` part, where that part starts the notes or follows `; `. Anything else is not a waiver: `checked` outside a `docs:` part, a `docs:` part whose `checked` is not followed by a doc, and any `x.md (...)` after the list ends (for example in a `; deviation: ...` note). Callers: `write_waivers` (wants every waiver as a row) and `gate_refusals` (wants a non-empty list when `docs-waivers.md` is missing); both get what they need with no change. No message text changes. Rebuild the archive after the change.

**RED:** `test_plan_waivers_keeps_a_reason_with_a_semicolon_and_the_waiver_after_it`, `test_plan_waivers_reads_back_every_waiver_guard_summary_writes`, `test_plan_waivers_ignores_checked_outside_the_docs_part`, `test_plan_waivers_counts_every_waiver_in_two_real_status_rows`, `test_docs_waivers_writes_a_row_for_each_waiver_in_the_plan`, `test_gate_asks_for_a_ruling_on_each_waiver_in_the_plan`; `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_docs.py -q -p no:cacheprovider -k "plan_waivers or each_waiver"`
**RED files:** runtime/tests/test_guard_docs.py
**Proved:** failed 6 of 6 before, passed 6 of 6 with a throwaway implementation
**Acceptance criteria:**
- [ ] The six new tests pass, with the two existing tests the expression also selects: `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_docs.py -q -p no:cacheprovider -k "plan_waivers or each_waiver"` prints `8 passed`
- [ ] The whole file passes: `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_docs.py -q -p no:cacheprovider` prints `48 passed`
- [ ] The archive is rebuilt: `make guard && make guard-check`
- [ ] The repository's `verify` commands pass

**RED test code:** in `red/current-state-and-drift-rv-4.md` beside this plan, with the planning evidence. Read it when this ticket starts.

### current-state-and-drift-rv-8: guard tally --sequence refuses a table it did not read whole
**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** `plugin/commands/spec/create.md` (step 2 notes the number of rows listed, step 4 passes `--count <n>`); `plugin/references/specs/assumptions.md` ("The check": the `--sequence` example gains `--count <n>`, a bullet for `--count`, and the refusal bullet gains "a row outside the table, an empty table, a row count that differs"); `docs/COMMON_GROUND.md` line 198 and `docs/workflow/common-ground.md` line 36 (what tally refuses); `docs/architecture/api-reference.md` OP-031 (signature gains `[--count <n>]`, steps gain the `--sequence` whole-file checks; it cites `cmd_tally`, which changes); `docs/domain/features.md` line 75; `CHANGELOG.md` Guard line under Unreleased.
**Depends on:** none
**Type:** test

Fix ticket for finding F7 of the review of the feature branch this spec is built on. The verifier's reproduction is held in the owner's notes, outside git.

**Planning decisions (these outrank the text below):**
- `--count` is fixed when `spec:create` lists the rows, before the checker fills in verdicts. The doc wording must say so: a count read from the file after the check would agree with a table that had already lost a row.
- The eval scorers stay as they are.
- The test counts in this section were measured with this ticket alone on `95d44f1`. The other fix tickets add tests to the same files, so a whole-file count will be higher: report the count you get, and require zero failures.

In `runtime/ticket_guard/tally.py`, add `_lines(path, fenced)` (numbered lines, with fenced blocks left out when `fenced` is false; same fence test as `currentstate.py`: `line.lstrip().startswith("```")`), give `rows()` a third parameter `fenced: bool = True` that reads through `_lines`, and add `unread(path, found, sequence) -> list[str]`. `unread` returns `the table has no rows` when `found` is empty; `<id> on line <n> is outside the table that was counted` for each non-fenced table line whose first cell (`plan.cells(line)[0]`) is a `<sequence><n>` id beyond the counted rows (a `Counter` of counted ids, decremented per line, so a repeated id after a blank line is caught); and `<sequence><n> is missing` for every number from the row count + 1 up to the highest `<sequence><n>` mentioned anywhere outside fences. `tally.tally()` is untouched.

In `runtime/ticket_guard/cli.py`, `cmd_tally` calls `tally.rows(args.file, args.column, fenced=args.sequence is None)`, appends `tally.unread(...)` under `--sequence`, and appends `<k> rows were counted, --count says <n>` when `--count` (new `type=int` argument on the `tally` parser) differs from `len(found)`. Rebuild with `make guard`. Add one grep check to `scripts/test-plugin-tree.sh` for the `--count` wording in the two plugin files.

**RED:** the 11 new-behaviour tests below (plus 3 controls and 1 reworked test) with `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_tally.py -q -p no:cacheprovider`; the check "spec:create passes the number of rows it listed to guard tally" with `bash scripts/test-plugin-tree.sh`
**RED files:** runtime/tests/test_guard_tally.py, scripts/test-plugin-tree.sh
**Proved:** failed 11 of 23 before (plus 1 of 199 in the shell suite), passed 23 of 23 (and 199 of 199) with a throwaway implementation
**Acceptance criteria:**
- [ ] `--sequence` refuses rows after a blank line, a row after a broken cell, a repeated id outside the table, a table with no separator, an empty table, and a dropped last row (by mention or by `--count`); a fenced table is never counted: `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_tally.py -q -p no:cacheprovider` (23 passed)
- [ ] `--expected` mode, the no-mode count and the four-space indented table behave as before: same command, tests `test_expected_mode_reads_the_table_as_before`, `test_an_empty_table_counts_zero_rows_when_no_ids_are_expected`, `test_a_table_indented_four_spaces_is_still_counted`
- [ ] `spec:create` and the assumptions reference pass `--count <n>`: `bash scripts/test-plugin-tree.sh`
- [ ] The spec's own file still tallies: `uv run -q --no-project --python ">=3.11" plugin/runtime/guard.pyz tally docs/specs/todo/current-state-and-drift/assumptions.md --allowed holds,conflicts,unknown --sequence "current-state-and-drift:A" --count 30` prints `30 rows: 30 holds, 0 conflicts, 0 unknown`
- [ ] Archive rebuilt: `make guard && make guard-check`
- [ ] `make validate`, `make guard-test`, `make scripts-test`
- [ ] The docs listed under Docs state the new refusals and `--count`: `grep -n -- "--count" docs/architecture/api-reference.md plugin/references/specs/assumptions.md plugin/commands/spec/create.md CHANGELOG.md`

**RED test code:** in `red/current-state-and-drift-rv-8.md` beside this plan, with the planning evidence. Read it when this ticket starts.

### current-state-and-drift-rv-5: the gate reads every changed-assumption row, or refuses
**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** `plugin/references/specs/assumptions.md` (rename the subsection title at line 108 from `### Changed during the run` to a title that does not contain those words, for example `### What a run found wrong`; add a bullet stating the format the gate requires, below); `docs/architecture/api-reference.md` OP-016 (add that the gate also refuses a `|` line in that section it cannot read and a `<spec>:R<n>` id outside a table it read); `docs/workflow/spec-complete.md` line 33 (same sentence, short).
**Depends on:** none
**Type:** test

Fix ticket for finding F3 of the review of the feature branch this spec is built on. The verifier's reproduction is held in the owner's notes, outside git.

**Planning decisions (these outrank the text below):**
- A blank line ends a table; a row after it is refused as unreadable, not folded into the table above.
- An id of the form `<spec>:R<n>` anywhere outside a table the reader returned is a refusal, fenced lines included.
- The test counts in this section were measured with this ticket alone on `95d44f1`. The other fix tickets add tests to the same files, so a whole-file count will be higher: report the count you get, and require zero failures.

Rewrite `runtime/ticket_guard/review.py::changed_assumptions` as the gate's own reader, returning `(rows, refusals)` instead of rows. It no longer calls `plan._table`; it still uses `plan.cells`. One pass over the file's lines: a line starting with three backticks or `~~~` toggles a fence, and fenced lines are skipped; a heading matching `(#{2,3})\s+Changed during the run\b` (case-insensitive, any trailing text) opens a section at its level; any other heading of the same or a higher level closes it; inside a section, each run of consecutive lines starting with `|` is one table. A table is well formed when its second line is a separator (every cell matches `:?-+:?`, same cell count as the header) and each later row has the header's cell count. Rows of well-formed tables are returned. Every section in the file is read, and every table in each section.

Refusals, one line each, file named as `assumptions.md`, line number 1-based:
- `assumptions.md:<n>: a changed-assumption row the gate cannot read (no separator row)`, for every line of a table whose second line is absent or is no separator
- `assumptions.md:<n>: a changed-assumption row the gate cannot read (<k> cells, the header has <h>)`
- `assumptions.md:<n>: <id> is outside a changed-assumption table the gate can read`, for each id matching `[\w.-]+:R\d+\b` on any line of the file that is not a line of a table in a section (fenced lines included, per the owner decision)

A section with `None.`, prose or nothing gives no rows and no refusals. In `_refusals`, unpack the pair, keep the existing loop, and append the reader's refusals after it. Doc bullet for `assumptions.md`: "`guard gate` reads this section with its own reader. The heading is `## Changed during the run` (level 2 or 3). Each table is a header row, a separator row and rows with the header's cell count, with no blank line inside the table and no line break inside a cell. The gate refuses a `|` line it cannot place and any `<spec-name>:R<n>` id written outside such a table."

**RED:** `test_gate_refuses_a_changed_assumption_row_however_the_section_is_written` (15 shapes), `test_gate_reads_a_well_formed_changed_table_without_an_unreadable_refusal`, `test_gate_passes_a_changed_section_that_holds_no_rows` (3 bodies). Command: `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_review.py -q -p no:cacheprovider -k "however_the_section or well_formed_changed or holds_no_rows"`
**RED files:** runtime/tests/test_guard_review.py
**Proved:** failed 15 of 19 before (the 4 that passed are the controls), passed 19 of 19 with a throwaway implementation
**Acceptance criteria:**
- [ ] All 19 cases pass: the RED command above
- [ ] The whole gate test file passes (54): `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_review.py -q -p no:cacheprovider`
- [ ] The archive is rebuilt: `make guard && make guard-check`
- [ ] The reference's subsection title no longer reads as the section, and the fenced example still does: `! grep -n '^### Changed during the run' plugin/references/specs/assumptions.md && grep -c '^## Changed during the run' plugin/references/specs/assumptions.md` prints `1`
- [ ] The reference states the required format: `grep -n 'reads this section with its own reader' plugin/references/specs/assumptions.md`
- [ ] Lint and format clean: `uvx ruff check runtime/ticket_guard/review.py runtime/tests/test_guard_review.py && uvx ruff format --check runtime/ticket_guard/review.py runtime/tests/test_guard_review.py`

**RED test code:** in `red/current-state-and-drift-rv-5.md` beside this plan, with the planning evidence. Read it when this ticket starts.

### current-state-and-drift-rv-6: a changed-assumption row cannot be removed out of the gate's sight
**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** `plugin/references/specs/assumptions.md` line 125 (block keeps only rows added since the start SHA and restores the rest; the gate refuses a removed row); `plugin/references/specs/launch.md` line 193 (commit-plan refuses a lost row or a deleted file); `docs/domain/features.md` line 57 ("kept through the restore" becomes added rows only); `docs/architecture/api-reference.md` line 146 (commit-plan's two refusals)
**Depends on:** current-state-and-drift-rv-5
**Type:** test

Fix ticket for finding F1 and F5 of the review of the feature branch this spec is built on. The verifier's reproduction is held in the owner's notes, outside git.

**Planning decisions (these outrank the text below):**
- rv-5 has landed when this ticket starts. Use its reader for the three places this plan uses the stand-in `plan.changed_rows` (history versions, block's merge, commit-plan's comparison), so a row in a shape only rv-5's reader accepts cannot be removed unseen. Keep the text helpers only if they add something the reader does not.
- Keep the three tests the planner added beyond the ticket's list (the uncommitted removal, the symlink, spec-status).
- Two commit-plan and block follow-ups are known and out of this ticket. List both in the plan's Proposed tracker changes.
- The test counts in this section were measured with this ticket alone on `95d44f1`. The other fix tickets add tests to the same files, so a whole-file count will be higher: report the count you get, and require zero failures.

Add two text helpers to `runtime/ticket_guard/plan.py`: `changed_rows(text) -> dict[id, line]` (one version of the file) and `keep_added_rows(start, work) -> str` (the start text plus the rows `work` added; when the start has no table, the heading and header come from the working copy). In `review.py` add `removed_assumptions(cwd, spec, spec_dir, ref, rel)`: one `git log --full-history --reverse --format=%H <ref> -- <rel>`, then one `git show <sha>:<rel>` per commit that touched the file (an empty result means the commit deleted it). It returns, for each `<spec>:R<n>` id in history that the current file lacks, the 12-character SHA of the commit that removed it, or `the working tree`. `gate()` takes a new optional `branch=(ref, folder)`, computes the map once and hands it to both `_refusals` calls (the import hint compares counts, so both need it). `specstatus.py::_gate_passes` passes `(ref, folder)`. Refusal text: ``<id>: a changed-assumption row was removed from assumptions.md in <sha12 | the working tree>; restore it, or the owner accepts the removal with `guard decide <id> accepted --spec <spec>` ``.

In `block.py::_save_and_restore`, a symlinked `assumptions.md` leaves `kept`, so it is saved and removed like any other work. After the reset, when the file exists at the start SHA (`git ls-tree`), the text written back is `plan.keep_added_rows(<file after reset>, <working copy>)`. In `plan.py::commit`, when `assumptions.md` is dirty: a missing file raises `GuardError("<rel> is deleted; nothing was committed")`, and ids in `HEAD:<rel>` absent from the working file raise `GuardError("<rel> lacks changed-assumption row <ids> that HEAD has; nothing was committed")`. Both exit 1.

**RED:** the 13 tests below; `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_review.py tests/test_guard_block.py tests/test_guard_spec_status.py -q -p no:cacheprovider -k "later_commit or removed_in_the_next or missing_from_the_working_tree or block_restores or block_with_start_restores or added_and_restores or first_changed_row or not_a_regular_file or commit_plan_refuses or removed_a_changed_row"`
**RED files:** runtime/tests/test_guard_review.py, runtime/tests/test_guard_block.py, runtime/tests/test_guard_spec_status.py
**Proved:** failed 13 of 13 before, passed 13 of 13 with a throwaway implementation
**Acceptance criteria:**
- [ ] The RED command above prints `13 passed`
- [ ] `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_review.py tests/test_guard_block.py tests/test_guard_spec_status.py -q -p no:cacheprovider` prints `83 passed` (more once rv-5 has added its tests)
- [ ] `make guard && make guard-check` exits 0
- [ ] `grep -n "rows it added" plugin/references/specs/assumptions.md docs/domain/features.md` finds both docs, or the equivalent wording the ticket chooses
- [ ] The repository's `verify` commands pass

**RED test code:** in `red/current-state-and-drift-rv-6.md` beside this plan, with the planning evidence. Read it when this ticket starts.

### current-state-and-drift-rv-7: an owner's ruling covers the row it was given for, and nothing else
**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** `plugin/commands/spec/review.md` Step 6 (the ruling is bound to the row's content; a row edited after the ruling, a duplicate id or an id that is not `<spec>:R<n>` is refused; `--spec` is required); `plugin/references/specs/assumptions.md` line 126 (same three facts, one sentence); `docs/workflow/spec-complete.md` lines 31 and 33 (show `--spec <spec-name>`; line 33 uses `<R-id>` and says an edited row needs the ruling again); `docs/workflow/spec-review.md` step 5 (one clause: the ruling covers the row as it read when ruled on); `docs/architecture/api-reference.md` OP-007 (for `<spec>:R<n> accepted` it requires `--spec`, reads the row and stores `digest`).
**Depends on:** current-state-and-drift-rv-5, current-state-and-drift-rv-6
**Type:** test

Fix ticket for finding F2 of the review of the feature branch this spec is built on. The verifier's reproduction is held in the owner's notes, outside git.

**Planning decisions (these outrank the text below):**
- rv-5 and rv-6 have landed when this ticket starts. Move the reader rv-5 wrote (it returns rows and refusals) into `decisions.py`, or into a small module both `review.py` and `decisions.py` import; keep every refusal it produces and every rv-5 and rv-6 test passing unchanged. Do not bring back the old `plan._table` reader. The line numbers of `_refusals` in this section are from `95d44f1` and have moved: find each place by its content.
- A ruling on a REMOVED row (rv-6: a row in the branch's history that the current file lacks) is bound to the row as it last read in history: `guard decide <id> accepted --spec <spec>` for an id that is absent from the file and present in history stores the digest of that last version and `removed: true`, and the gate accepts the removal only for such a record. rv-6's test `test_gate_refuses_a_changed_row_a_later_commit_deleted_until_the_owner_accepts_it` must pass unchanged. An id that is in neither the file nor history is still refused by `decide`, as planned. Add one test for a removed row that is restored with different content after the ruling: the gate refuses it.
- The `--spec` hint change applies to both the changed-row hint and the Blocked-ticket hint.
- The test counts in this section were measured with this ticket alone on `95d44f1`. The other fix tickets add tests to the same files, so a whole-file count will be higher: report the count you get, and require zero failures.

In `runtime/ticket_guard/decisions.py`: move `review.changed_assumptions` here as `changed_rows(spec_dir)` (`decisions` already may import `plan`; `review` imports `decisions`, so the reverse would be circular). Add `is_changed_id(row, spec=None)` (`re.fullmatch` of `<spec>:R\d+`, or `\S+:R\d+` with no spec), `row_digest(cells)` (sha256 of the JSON list of cells, each `" ".join(c.split())`), and `rulings(cwd, spec, records=None)` returning row -> digest for rows whose latest record is `accepted` with a digest. `latest()` leaves out any record that has a digest, so a changed-row ruling is never an owner status for a ticket or finding. `decide()`, after `_refuse_goal` (the attended-only refusal still comes first), computes the digest when `status == "accepted" and is_changed_id(row)` and stores it as `record["digest"]`. It raises `GuardError` with: `{row} is a changed assumption: its ruling is bound to the row, so name the spec (`guard decide {row} accepted --spec <spec-name>`)`; `{row} is not a row under "## Changed during the run" in {path}`; `{row} is on {n} rows under "## Changed during the run"; give each row its own id`.

In `runtime/ticket_guard/review.py::_refusals`, the changed-rows loop reports once per id, in this order: wrong form `{id}: a changed-assumption id must be {spec}:R<n> ({found}); renumber the row`; duplicate `{id}: the id is on {n} rows under "Changed during the run"; give each row its own id`; digest mismatch `{id}: the row changed after the owner ruled on it ({found}); rule on it again in spec:review, then `guard decide {id} accepted --spec {spec}``; legacy record (accepted, no digest) `{id}: the owner's ruling was recorded without the row's content, so it no longer counts ({found}); record it again with `guard decide ...``; otherwise the existing message with `--spec {spec}` appended to the command. The Blocked-ticket hint gains `--spec {spec}` too. Rebuild the archive.

**RED:** the 12 tests below; `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_review.py -q -p no:cacheprovider -k "ruling or changed_row or full_command or only_accepted or carry_the_digest or accepted_blocked_ticket or rewritten"`
**RED files:** runtime/tests/test_guard_review.py
**Proved:** failed 11 of 12 before, passed 12 of 12 with a throwaway implementation (`test_only_accepted_clears_a_changed_row` is the F4 pin; it passes at 95d44f1 by design)
**Acceptance criteria:**
- [ ] The 12 tests pass: the RED command above
- [ ] The whole review file passes (47): `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_review.py -q -p no:cacheprovider`
- [ ] The archive is rebuilt: `make guard && make guard-check`
- [ ] No doc shows a changed-row or Blocked `guard decide ... accepted` without `--spec`: `grep -rnE "guard decide <(row|ticket|R-id)> accepted\`" docs/workflow plugin` prints nothing
- [ ] The repository's `verify` commands pass

**RED test code:** in `red/current-state-and-drift-rv-7.md` beside this plan, with the planning evidence. Read it when this ticket starts.

### current-state-and-drift-rv-9: current-state --check compares the components too
**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** `docs/architecture/api-reference.md` (line 143, the `guard current-state --check` bullet: add the component rows to what makes it `stale`); `plugin/commands/common-ground.md` (step "Ground it", line 73: `stale` also when the components no longer match the description's table); `plugin/commands/spec/diff.md` (step 3, line 31: same list). `plugin/commands/spec/create.md` line 24 already says "the system description, the findings or `guard docs-drift`" and needs no change.
**Depends on:** none
**Type:** test

Fix ticket for F5 of this spec's review and F11 of the feature branch review. The verifier's reproduction is held in the owner's notes, outside git.

**Planning decisions (these outrank the text below):**
- The components case prints the same second line as a `Last updated` mismatch (it names the system description). That is intended.
- The test counts in this section were measured with this ticket alone on its planning commit. Other fix tickets have added tests since, so a whole-file or whole-suite count will be higher: report the count you get, and require zero failures. Line numbers have moved too: find each place by its content.

In `runtime/ticket_guard/currentstate.py::check`, add `components` as the first entry of the tuple the comparison loop walks, with `sd.name` as its source, ahead of `findings` and `drift`. The loop then returns the first differing part in that order. The components message is the existing description text, byte for byte: `stale\ncurrent-state.json does not match system-description.md; run `spec:current``. The findings and drift messages stay as they are. Update the `check` docstring ("Stale when the description's `Last updated` commit, the component rows, the open findings or the live drift list differ"). Nothing else changes: the try/except around `build(cwd)` stays, and the first word and exit code contract in `cli.py::cmd_current_state` is untouched.

The only caller of `check` is `runtime/ticket_guard/cli.py::cmd_current_state` (line 448), which prints the string and exits on its first word, so it needs no change. `build` and `validate` are not changed. Rebuild the archive with `make guard`.

**RED:** `test_check_says_stale_when_a_status_cell_changes_under_the_same_last_updated_line`, `test_check_says_stale_when_a_changed_status_cell_is_committed`, `test_check_says_stale_when_a_component_row_is_added`, `test_check_says_stale_when_the_compiled_components_are_emptied`, `test_check_says_stale_when_a_compiled_component_is_edited`, `test_check_names_the_description_first_when_components_and_findings_both_differ`, and the pin test `test_check_says_stale_with_the_build_error_when_the_live_state_cannot_be_built` (passes before and after).
`cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_current_state.py -q -p no:cacheprovider -k "status_cell or component_row or compiled_component or names_the_description_first or build_error"`
**RED files:** runtime/tests/test_guard_current_state.py
**Proved:** failed 6 of 7 before, passed 7 of 7 with a throwaway implementation (the seventh pins existing behaviour for F23)
**Acceptance criteria:**
- [ ] The seven tests pass: the RED command above
- [ ] The whole file passes (31 tests): `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_current_state.py -q -p no:cacheprovider`
- [ ] The archive is rebuilt: `make guard && make guard-check`
- [ ] The three docs name the components: `grep -n "component" docs/architecture/api-reference.md plugin/commands/common-ground.md plugin/commands/spec/diff.md`
- [ ] The repository's `verify` commands pass

**RED test code:** in `red/current-state-and-drift-rv-9.md` beside this plan, with the planning evidence. Read it when this ticket starts.

### current-state-and-drift-rv-11: test files with names git quotes are scanned
**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** none (no doc under docs/ or plugin/ states how the guard reads names from git)
**Depends on:** none
**Type:** test

Fix ticket for F8 of this spec's review and F7 of the plan-checks review. The verifier's reproduction is held in the owner's notes, outside git.

**Planning decisions (these outrank the text below):**
- `-z` through one helper, as planned. Keep every caller in the planner's list, the ones with no test of their own included.
- `boundary.scan` takes its test patterns from the start SHA since rv-3; keep that.
- The test counts in this section were measured with this ticket alone on its planning commit. Other fix tickets have added tests since, so a whole-file or whole-suite count will be higher: report the count you get, and require zero failures. Line numbers have moved too: find each place by its content.

Add one helper to `runtime/ticket_guard/gitutil.py`, next to `git_bytes`: `git_paths(cwd, *args) -> list[str]`, which runs the listing with `-z` inserted after the subcommand (through `git_bytes`), splits on NUL, drops empty entries and decodes each with `os.fsdecode`. Route every caller that parses path names through it (list below) and drop the `.splitlines()` / `.split()` / `if p` filters they carried. `-z` is chosen over `-c core.quotePath=false` because quotePath only stops the quoting of non-ASCII bytes: git still C-quotes a name holding a double quote or a backslash, which the owner's tests require. `-z` also fixes the three `.split()` callers that break a name on a space today. `os.fsdecode` keeps a name that is not UTF-8 usable (surrogate escapes round-trip through `Path`). A name containing a newline now works too, as a by-product, so nothing stays unsupported.

Per-caller shapes: `boundary.scan` reads `diff --name-status --no-renames -z` as alternating letter and path (`dict(zip(status[1::2], status[::2]))`); the two `status --porcelain` callers add `--no-renames` so `-z` never emits a second NUL entry for a rename, and keep `line[3:]`. No message text changes. No change to `files.test_matcher`: which files count as tests is untouched. Drop the `git` import in `files.py` (nothing else there uses it). Rebuild the archive with `make guard`.

**RED:** `test_boundary_scan_flags_a_weakened_test_whatever_characters_its_name_has`, `test_boundary_scan_flags_a_deleted_test_whatever_characters_its_name_has`, `test_boundary_scan_flags_a_new_weak_test_whatever_characters_its_name_has`, `test_tamper_scan_records_the_real_name_of_a_weakened_test`, `test_check_warning_names_a_changed_source_whatever_characters_its_name_has`, `test_freeze_denies_a_frozen_test_whatever_characters_its_name_has`, `test_block_saves_an_untracked_file_whatever_characters_its_name_has` (each over four names: plain, non-ASCII, space, double quote).
`cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_boundary.py tests/test_guard_current_state.py tests/test_guard_hooks.py tests/test_guard_block.py -q -p no:cacheprovider -k "whatever_characters or real_name_of_a_weakened"`
**RED files:** runtime/tests/test_guard_boundary.py, runtime/tests/test_guard_current_state.py, runtime/tests/test_guard_hooks.py, runtime/tests/test_guard_block.py
**Proved:** failed 14 of 28 before, passed 28 of 28 with a throwaway implementation (the 14 that pass before are the plain-name and space-name controls)
**Acceptance criteria:**
- [ ] The 28 cases pass: the RED command above
- [ ] The four test files pass whole (209 tests): same command without `-k`
- [ ] No text-mode path listing is left: `grep -nE 'git\(cwd, "(ls-files|status)"|--name-(only|status)' runtime/ticket_guard/*.py` shows only the three truthiness checks in `docs.py` (`ls-files -- path`, `ls-tree --name-only`) and the one in `specstatus.py`
- [ ] The archive is rebuilt: `make guard && make guard-check`
- [ ] The repository's `verify` commands pass

**Caller list** (every place under `runtime/ticket_guard/` that reads names from git)

| Place | Reads | Today | Action |
|---|---|---|---|
| `boundary.scan` | `diff --name-status`, `ls-files --others` | quoted name never matches as a test: no flag | fix, tested |
| `boundary.rerun` | `ls-files --others` | quoted untracked file is not copied into the clean worktree | fix |
| `block.save_work` (untracked tarball) | `ls-files --others` | `tar.add` dies with `FileNotFoundError` before the reset; nothing saved | fix, tested |
| `files.changed_since` (feeds `run red`, so the frozen-test hook, and docs checks) | `diff --name-only`, `ls-files --others` | RED is refused for a quoted test name, so it is never frozen | fix, tested through the hook |
| `files.all_tests` | `ls-files --cached --others` | quoted test dropped (`is_file()` false) | fix (this is the other half of plan-checks F7; another ticket may hold it) |
| `currentstate.check` | `log --name-only` | changed source missed, bare `fresh` | fix, tested |
| `docs.all_docs` | `ls-files` | quoted doc: `read_text` on a path that does not exist | fix |
| `docs.affected` | `diff --name-only`, `ls-files --others`, both `.split()` | quoted, and split on spaces | fix |
| `docs` drift loop | `show --name-only ... .split()` | same | fix |
| `metrics.report` | `diff --name-only` | quoted file dropped | fix |
| `marker._dirty`, `plan.commit_blocked` | `status --porcelain` | status also quotes a name with a space; the plan path would not match, `git add` would get a quoted name | fix (add `--no-renames`) |
| `specstatus._specs_in` | `ls-tree -d --name-only ... .split()` | quoted or split spec folder name | fix |
| `docs.py` `ls-files -- path`, `ls-tree --name-only` (3), `specstatus` `ls-tree` (1) | truthiness only | not affected | none |
| `docs._ignored` | `check-ignore -z` | already NUL-separated | none |
| `gitutil.worktrees`, `top` | `worktree list --porcelain`, `rev-parse` | git prints these paths unquoted (from memory of git's source, not run) | none |
| hooks | no listing of their own; compare the edited path with the frozen list from `run red` | affected only through `files.changed_since` | covered above |

**RED test code:** in `red/current-state-and-drift-rv-11.md` beside this plan, with the planning evidence. Read it when this ticket starts.

### current-state-and-drift-rv-10: the two planning eval scorers fail a run that did the wrong thing
**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** none under `docs/` or `plugin/`. The check tables in `evals/spec-triage-advisory/EVAL.md` (`flags-shown`, `tally-quoted`, `triage-finished` rows, and the bad-input line) and `evals/spec-create-gate/EVAL.md` (`changed-in-ticket-commit`, plus a note that ids match as whole tokens) restate the changed meaning. Check names, run-folder format and gold format stay as they are.
**Depends on:** none
**Type:** test

Fix ticket for F21, F22 and F23 of the feature branch review. The verifier's reproduction is held in the owner's notes, outside git.

**Planning decisions (these outrank the text below):**
- No gold data, transcript or real eval output goes into the repository: synthetic fixtures only.
- `tally.rows` gained an optional `fenced` parameter in rv-8 and `tally.tally` is unchanged; call both as planned and confirm the two scorers still import and run against the guard as it is now.
- The three checks the planner says cannot be made fully sound without recording more in the run folder stay as planned. Do not change the run-folder format. List the three in the plan's Proposed tracker changes as follow-ups for the eval harness.
- The test counts in this section were measured with this ticket alone on its planning commit. Other fix tickets have added tests since, so a whole-file or whole-suite count will be higher: report the count you get, and require zero failures. Line numbers have moved too: find each place by its content.

In `scripts/eval_workflow_run.py` add three shared pieces: `names(text, ident)` (whole-token match, lookarounds `(?<![\w-])` and `(?![\w-])`), `BAD_INPUT = (OSError, LookupError, ValueError, TypeError, AttributeError, re.error)`, and `inputs(run, gold_path)`, which raises `NotADirectoryError("<dir>: not a run folder")` or `ValueError("<gold>: the gold set is not a JSON object")` and otherwise returns the gold dict. Both scorers' `main()` call `inputs` and catch `BAD_INPUT`, printing `error: <message>` and returning 2.

`scripts/eval_spec_create_gate_run.py`: replace every id substring test with `names` (`ticket-named`, `readiness-follows`, `decisions-carried`, `changed-recorded`, `gate-refuses`); `file-committed` compares the exact path `<specsRoot>/todo/<spec>/assumptions.md`; a new `_commits(text)` parses `git-commits.txt` into (subject, `Ticket:` trailers, paths), and `changed-in-ticket-commit` passes when a commit carrying exactly that ticket's trailer lists that path. Only a ticket with no commit of its own, whose `## Completion Status` row in the snapshot's `implementation-plan.md` starts with `Blocked` (reuse `eval_workflow_run.table`), may use the `record Blocked rows in the plan` commit, and that commit must list the path. `scripts/eval_spec_triage_advisory_run.py`: `flags-shown` needs one line that names the ticket as a whole token, matches the regex and carries the word `conflicts`; detail `not flagged as a conflict on its ticket: [...]`. `tally-quoted` reads the last tally line and fails with `` `<line>` does not add up ``, `` `<line>` counts no rows ``, `` `<line>` counts <n> conflicts, and the session flags <m> ``, and, when `messages.md` holds a table with `ID` and `Verdict` columns, recomputes with `ticket_guard.tally.rows` and `tally.tally`: `` said `<line>`, and the table in the session's text tallies `<line>` `` or `guard tally refuses the table in the session's text: [...]`. `triage-finished` adds `nothing left but the Spec: line: [...]` and `moved away from the unflagged tickets: ['<id> (Spec: <name>)']` (a seeded ticket whose spec holds no gold ticket without a seeded conflict).

**RED:** the 40 new tests below; `cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/test_eval_spec_triage_advisory.py tests/test_eval_spec_create_gate.py -q -p no:cacheprovider`
**RED files:** scripts/tests/test_eval_spec_triage_advisory.py, scripts/tests/test_eval_spec_create_gate.py
**Proved:** failed 26 of 60 before (the other 34 are the 20 existing tests and 14 new failing-case tests for behaviour that was already right but unpinned), passed 60 of 60 with a throwaway implementation
**Acceptance criteria:**
- [ ] Both scorer test files pass (60): `cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/test_eval_spec_triage_advisory.py tests/test_eval_spec_create_gate.py -q -p no:cacheprovider`
- [ ] The scripts suite passes (135 passed, 3 skipped): `cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests -q -p no:cacheprovider`
- [ ] Nothing under `runtime/` changed: `git diff --stat <start>..HEAD -- runtime` prints nothing
- [ ] Both EVAL.md check tables state the new meaning under the same check names: `bash scripts/test-eval-loop.sh`
- [ ] The repository's `verify` commands pass

**RED test code:** in `red/current-state-and-drift-rv-10.md` beside this plan, with the planning evidence. Read it when this ticket starts.

### current-state-and-drift-rv-12: the guard's git commands do the same thing from any folder
**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** `docs/architecture/external-integrations.md` (the "Where they are configured" and "Failure mode" paragraph for git, around lines 111-112): add that `gitutil.git`, `git_bytes` and `git_paths` run every command from the worktree root, whatever folder the guard was started in.
**Depends on:** none
**Type:** test

Second-pass fix ticket: a fresh verifier rechecked the first fix and found the cases this ticket closes. The probe scripts are held in the owner's notes, outside git.

**Planning decisions (these outrank the text below):**
- The root is resolved on every git call, with no cache, as planned.
- The test counts and line numbers in this section were measured with this ticket alone on `e38d403`. Earlier tickets of this round change the same files: report the counts you get, require zero failures, and find each place by its content. Where an earlier ticket of this round already changed a function this section names, apply this ticket's change to the function as it now stands and keep every earlier ticket's tests passing.
- Write no `# fmt: skip` comment and no skip marker of any kind in a test file, in strings included; let the formatter lay long lists out.

In `runtime/ticket_guard/gitutil.py` add a private `_root(cwd: Path) -> Path` that runs `git rev-parse --show-toplevel` in `cwd` and returns that path, or `cwd` itself when the command fails or prints nothing (inside `.git`, bare repo, not a repo: the caller's command then fails or answers as it does today). Use `cwd=_root(cwd)` in `git` and `git_bytes`; `git_paths` goes through `git_bytes`. Do not cache the result: a cache keyed on `cwd` goes stale when a repository is created inside a folder already asked about, and the last test pins that. No message text changes.

Two call sites sit outside the helpers and need their own line. `block.block` gets `cwd = top(cwd)` right after the `require_path_segment` checks, because `reset --hard` can delete the folder the command was run from and `gitutil.git_dir` then raises `FileNotFoundError`. `specstatus._gate_passes` runs `git archive ... -- <folder>` through raw `subprocess.run`; give it `cwd=top(cwd)` (import `top`). New test file `runtime/tests/test_guard_subfolder.py`, reusing helpers from `test_guard_review`, `test_guard_boundary`, `test_guard_docs` and `test_guard_current_state`.

**RED:** all 19 tests in the file; `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_subfolder.py -q -p no:cacheprovider`
**RED files:** runtime/tests/test_guard_subfolder.py
**Proved:** failed 15 of 19 before, passed 19 of 19 with a throwaway implementation
**Acceptance criteria:**
- [ ] The subfolder tests pass: `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_subfolder.py -q -p no:cacheprovider`
- [ ] The whole guard suite passes (602): `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests -q -p no:cacheprovider`
- [ ] The archive is rebuilt: `make guard && make guard-check`
- [ ] `docs/architecture/external-integrations.md` says git runs from the worktree root: `grep -n "worktree root" docs/architecture/external-integrations.md`
- [ ] The repository's `verify` commands pass

**RED test code:** in `red/current-state-and-drift-rv-12.md` beside this plan, with the planning evidence. Read it when this ticket starts.

### current-state-and-drift-rv-15: the gate's row reader and history check have no blind lines
**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** `plugin/references/specs/assumptions.md` (the "guard gate reads this section" bullet: the header's first cell must be `ID`; ids outside a table are matched loosely, header and separator lines included. The "row removed" bullet: decorated ids, the todo/completed move, and the two limits, shallow clone refused and rewritten history not detectable). `docs/architecture/api-reference.md` (the `gate` steps near line 135 and the `decide` steps near line 122: same reader and history changes, plus `plan.py::recorded_ids`).
**Depends on:** current-state-and-drift-rv-12
**Type:** test

Second-pass fix ticket: a fresh verifier rechecked the first fix and found the cases this ticket closes. The probe scripts are held in the owner's notes, outside git.

**Planning decisions (these outrank the text below):**
- The narrow rule for a bare `R<digits>` first cell is accepted.
- rv-12 has landed: git already runs from the repository root, so drop this section's own `top(cwd)` handling where it is now redundant and keep its subdirectory test.
- The exact test code as the planner ran it is in `red/current-state-and-drift-rv-15.tests.txt` beside this plan. Where it differs from the Markdown block in `red/current-state-and-drift-rv-15.md`, the file wins.
- The test counts and line numbers in this section were measured with this ticket alone on `e38d403`. Earlier tickets of this round change the same files: report the counts you get, require zero failures, and find each place by its content. Where an earlier ticket of this round already changed a function this section names, apply this ticket's change to the function as it now stands and keep every earlier ticket's tests passing.
- Write no `# fmt: skip` comment and no skip marker of any kind in a test file, in strings included; let the formatter lay long lists out.

In `runtime/ticket_guard/plan.py`: make `CHANGED_ID` loose (`([^\W_][\w.-]*):R(\d+)`, `re.IGNORECASE`, no trailing `\b`) and add `loose_ids(line)` (every such token as written, plus a bare `R<digits>` that is the first non-marker cell of a line containing `|`), `canonical_id(found, spec)` (`<spec>:R<n>` when the prefix equals the spec in any case or the id is bare, else `<prefix>:R<n>`) and `recorded_ids(text, spec)` (canonical id -> line: a row the reader accepts counts under the ids in its first cell only; every other line counts under every loose id on it). In `read_changed`, a run whose first cell of its first line is not `id` (any case) is refused line by line with `a changed-assumption row the gate cannot read (the table has no header row whose first cell is ID)`, and the out-of-table check uses `loose_ids` on every line that is not a read data row or an already refused run line (so header and separator lines of readable tables are checked). Message text stays `<id as written> is outside a changed-assumption table the gate can read`.

In `runtime/ticket_guard/decisions.py::removed_rows`: build both sides from `plan.recorded_ids` (drop the `is_changed_id` filter), run git from `top(cwd)`, and read the history of `rel`, `<specsRoot>/todo/<spec>/assumptions.md`, `<specsRoot>/completed/<spec>/assumptions.md` and every name `git log --follow --name-only` reports for those; at each commit union the ids of all those paths. In `runtime/ticket_guard/review.py::gate`, before `removed_rows`, raise `GateError("the gate cannot run: this is a shallow clone, so the gate cannot see a changed-assumption row an earlier commit removed; run it on a full clone (`git fetch --unshallow`); refusing")` when `git rev-parse --is-shallow-repository` prints `true`. The removed-row refusal text is unchanged. Rebuild the archive.

**RED:** `test_gate_refuses_a_changed_row_on_a_line_the_reader_used_to_skip` (11 shapes), `test_gate_reads_a_table_whose_header_spells_id_in_lower_case`, `test_gate_refuses_a_row_removed_before_the_spec_folder_moved_to_completed`, `test_gate_refuses_a_row_removed_in_the_commit_that_moves_the_spec_folder`, `test_gate_asks_for_a_ruling_and_reports_no_removal_when_the_moved_file_keeps_its_row`, `test_gate_refuses_the_removal_of_a_row_recorded_under_a_decorated_id` (8 ids), `test_gate_reports_one_refusal_and_no_removal_when_an_id_is_decorated_in_place`, `test_gate_refuses_the_removal_of_a_committed_row_line_it_could_never_read`, `test_the_owner_can_accept_the_removal_of_a_row_line_the_gate_could_never_read`, `test_gate_refuses_a_removed_row_whose_id_another_rows_cell_still_mentions`, `test_gate_run_from_a_subdirectory_refuses_a_removed_row`, `test_gate_refuses_to_run_on_a_shallow_clone`. Command: `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_review.py -q -p no:cacheprovider -k "used_to_skip or lower_case or moved or moves or decorated or never_read or still_mentions or subdirectory or shallow"`
**RED files:** runtime/tests/test_guard_review.py
**Proved:** failed 26 of 29 before, passed 29 of 29 with a throwaway implementation (the 3 that pass before are controls: lower-case header, moved file keeping its row, mention in another row's cell)
**Acceptance criteria:**
- [ ] The 29 tests pass: the RED command above
- [ ] The whole review file passes (100): `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_review.py -q -p no:cacheprovider`
- [ ] The archive is rebuilt: `make guard && make guard-check`
- [ ] The guard suite passes: `make guard-test`
- [ ] `plugin/references/specs/assumptions.md` names the header rule, the loose id match, the move and both limits: `grep -n "shallow" plugin/references/specs/assumptions.md && grep -n "rewritten" plugin/references/specs/assumptions.md`
- [ ] Repo checks: `make validate` and `make scripts-test`

**RED test code:** in `red/current-state-and-drift-rv-15.md` beside this plan, with the planning evidence. Read it when this ticket starts.

### current-state-and-drift-rv-13: every NEW owner decision covers the content it was given for
**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** every doc the first plan lists, with three differences:
- `docs/security/authorization.md` (Owner decisions): add the limit. The store is not authenticated, and a record from an older version counts by id alone, with a warning.
- `docs/architecture/data-model.md` and `plugin/references/review/rollup.md`: `spec` is never null on a NEW record; older records (no kind, no digest, spec possibly null) still count for three kinds, with the warning, and never for a changed-assumption row.
- `CHANGELOG.md` `[Unreleased]` `### Changed`: `guard decide` now needs the spec and refuses an id the spec does not hold; decisions recorded by an older version still count and are reported with a warning until recorded again.
**Depends on:** current-state-and-drift-rv-15
**Type:** test

**Planning decisions (these outrank the text below):**
- Re-planned on 2026-12-08 after a Blocked first attempt, and after the owner decided that decisions recorded by an older version keep counting, with a warning. This section replaces the first plan's; where it says "the first plan", that text is in git history at `dc3f958`.
- This ticket is executed attended. It changes expected lines in two existing tests (`test_decide_appends_to_the_log`, `test_decisions_export_writes_the_specs_records_to_review`) because `guard decide` now needs the spec; the owner approved that amendment on 2026-12-08, and it is the reason given to the tamper scan. The other fourteen existing tests only gain setup.
- A bound record outranks a later record of the older shape, as planned.
- The dead-names criterion excludes `boundary.py`'s own unrelated `_last(` and this plan's text.
- The two docs under `plugin/skills/` that this ticket names are edited in this ticket, since it runs attended.
- The exact test code is in `red/current-state-and-drift-rv-13.tests.txt`, and the sixteen edits to existing tests in `red/current-state-and-drift-rv-13.existing-test-edits-script.txt` and `red/current-state-and-drift-rv-13.existing-test-edits-diff.txt`. Where they differ from the Markdown, the files win.

Build everything the first plan's section describes (`KINDS`, `digest`, `table`, `finding_digest`, `subjects`, `standing`, `bound`, `last_records`, the `_ruling` and `decide` rewrite, `_refusals` with its inner helper, the `rollup()` digest check, `plan.table_rows`), with one addition: the legacy path. Add `decisions.legacy(record)`, true only when the record has **neither a `kind` key nor a `digest` key** (the exact v0.5.4 shape; a key present with `null`, `""`, `0` or `false` is not legacy). In `review._refusals`, a finding, PR-feedback row or Blocked ticket is cleared when no bound record stands for `(kind, id)`, the id's most recent record for this spec (spec equal or null, `for_spec` order) is legacy, and its status is in `KINDS[kind]`. Each such clearing appends `warning: <id>: the owner's decision was recorded by an older guard and is not bound to what it was given for; record it again with \`guard decide <id> <status> --spec <spec>\` to bind it`, once per id. `gate()` keeps its two-value return and carries the warnings at the end of `notes` (prefix `review.WARNING = "warning: "`); `cli.cmd_gate` prints a note with that prefix on stderr, before `gate refused:` or `gate passed`. `_export_would_help` and `specstatus._gate_passes` pass no warning list and print nothing.

Order of rules for one row: duplicate id, then a standing bound record (match clears, mismatch is `changed after the owner ruled on it`), then the legacy record, then `no longer counts` for a non-legacy unbound last record (kind without digest, digest without kind, bound fields with a null spec), then open. A bound record therefore outranks a legacy one whatever their dates. A legacy `accepted` on a changed row keeps rv-7's `no longer counts` wording. `rollup()` shows a legacy `wontfix` or `rejection-accepted` when no bound record stands for the finding. `decide` is as the first plan says.

**RED:** the 33 tests (91 cases) in the test file named below, `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_review.py -q -p no:cacheprovider`
**RED files:** runtime/tests/test_guard_review.py, runtime/tests/test_guard_decisions.py, runtime/tests/test_guard_block.py, runtime/tests/test_intake_authorization.py
**Proved:** failed 77 of 91 before, passed 91 of 91 with a throwaway implementation (the 14 that pass before are guards: v0.5.4 behaviour that must survive, plus the first plan's rebuild guard)
**Acceptance criteria:**
- [ ] `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_review.py tests/test_guard_decisions.py tests/test_guard_block.py tests/test_intake_authorization.py -q -p no:cacheprovider` (294 passed; 191 in the first file)
- [ ] Archive rebuilt: `make guard`, then `make guard-check`
- [ ] Whole guard suite after the rebuild: `make guard-test` (827 passed, zero failures)
- [ ] `bash scripts/test-review-wiring.sh` ends `37 passed, 0 failed`
- [ ] `grep -n "recorded by an older" CHANGELOG.md docs/security/authorization.md` prints a line from each file
- [ ] The first plan's doc greps and `guard docs-check`, unchanged

**RED test code:** in `red/current-state-and-drift-rv-13.md` beside this plan, with the planning evidence.

### current-state-and-drift-rv-14: a ticket's test patterns are fixed when it starts, whatever git tracks
**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** `docs/operations/configuration.md` (the `guard.testPatterns` row: must be a list of non-empty strings; read once at `guard marker start` and kept in the marker; RED, the refactor stand-in and the tamper scan use the marker's list). `docs/architecture/api-reference.md` line 130 and `docs/security/authorization.md` lines 36 and 115 (patterns come from the marker, or from the last `marker_start` record when the marker is gone; `patterns-changed` compares as a set and says what changed). `docs/architecture/data-model.md` (new marker field `test_patterns` after `green_failed_at`; `marker_start` records it). `docs/TRACKER_SETUP.md` line 44 and `plugin/references/adapters/operations.md` line 112 (the value's required shape).
**Depends on:** none
**Type:** test

Second-pass fix ticket: a fresh verifier rechecked the first fix and found the cases this ticket closes. The probe scripts are held in the owner's notes, outside git.

**Planning decisions (these outrank the text below):**
- A restart after a block is a known gap: pin today's behaviour with one test and list it in the plan's Proposed tracker changes; do not fix it here.
- The exact test code as the planner ran it is in `red/current-state-and-drift-rv-14.tests.txt` beside this plan. Where it differs from the Markdown block in `red/current-state-and-drift-rv-14.md`, the file wins.
- The test counts and line numbers in this section were measured with this ticket alone on `e38d403`. Earlier tickets of this round change the same files: report the counts you get, require zero failures, and find each place by its content. Where an earlier ticket of this round already changed a function this section names, apply this ticket's change to the function as it now stands and keep every earlier ticket's tests passing.
- Write no `# fmt: skip` comment and no skip marker of any kind in a test file, in strings included; let the formatter lay long lists out.

In `runtime/ticket_guard/files.py`, make `test_patterns(cwd, sha=None)` validate what it reads and raise the one-line `GuardError` `guard.testPatterns must be a list of non-empty strings in .claude/workflow-config.json` (plus ` as committed at <sha>` when read from a commit). A `guard` value that is not an object fails the same way; a missing key or `[]` means the default convention. Add `ticket_patterns(cwd, recorded, start_sha)`: `"default"` gives None, a list is validated (`... in the marker (test_patterns)`), and None (a marker from before this ticket) falls back to the start commit's config, or the working tree's when the file is not tracked there, printing to stderr `warning: the marker for this ticket records no test patterns (an older guard wrote it); using guard.testPatterns as committed at the start SHA` or `...; .claude/workflow-config.json is not tracked at the start SHA, so using the working tree's guard.testPatterns`. Add `config_tracked(cwd, sha)` (`git rev-parse -q --verify <sha>:<CONFIG>`, which works from a subdirectory). Change `test_matcher` to take the patterns, and `all_tests(cwd, patterns)`.

`marker.start` records `test_patterns` (the list, or `"default"`) in the marker and in the `marker_start` evidence record; a resume leaves it alone. `runs.red` resolves the marker's patterns once and uses them for `is_test` and `all_tests`. `boundary.context` returns `patterns` from the marker, or from the last `marker_start` record when the marker is lost. `boundary.scan(cwd, start_sha, recorded=None)` scans with the ticket's patterns and raises `patterns-changed` only on a set difference, with detail `guard.testPatterns changed since the ticket started (working tree: added X, removed Y; HEAD: added Z); the scan used the patterns the ticket started with`. HEAD is compared only when the config is tracked at the start SHA or at HEAD, so a gitignored config raises no false flag. `tamper_scan` resolves once and records `patterns`. In `runtime/tests/test_guard_boundary.py` the only change is `PATTERNS_FLAG["detail"]`, to the new text for that case.

**RED:** all tests in the new file; `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_test_patterns.py -q -p no:cacheprovider`
**RED files:** runtime/tests/test_guard_test_patterns.py, runtime/tests/test_guard_boundary.py
**Proved:** failed 35 of 36 before, passed 36 of 36 with a throwaway implementation (the one that passes before is a control: `test_run_red_freezes_only_files_the_start_patterns_call_tests`)
**Acceptance criteria:**
- [ ] The new tests pass: `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_test_patterns.py -q -p no:cacheprovider`
- [ ] rv-3's tests pass with only the `PATTERNS_FLAG` detail changed: `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_boundary.py -q -p no:cacheprovider -k "patterns"`
- [ ] The archive is rebuilt: `make guard && make guard-check`
- [ ] The guard suite passes: `make guard-test`
- [ ] The docs named above state the new behaviour: `make validate`

**RED test code:** in `red/current-state-and-drift-rv-14.md` beside this plan, with the planning evidence. Read it when this ticket starts.

### current-state-and-drift-rv-17: the tamper scan sees a namespaced test declared with a function
**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** `docs/domain/features.md` (line 60, where the four checks and the scan are described): add the accepted limits. A namespaced declaration (`Deno.test`, `t.test`, `lab.it`) is seen when its first argument opens a string, a template literal or an object, or starts with the word `function` or `async`. Not seen: some unusual namespaced declaration forms. Flagged although it is no test: a named pattern called on a literal (`pattern.test('abc')`) in a changed test file with no assertion. State that a pattern cannot tell these apart without parsing the language.
**Depends on:** none
**Type:** test

Second-pass fix ticket: a fresh verifier rechecked the first fix and found the cases this ticket closes. The probe scripts are held in the owner's notes, outside git.

**Planning decisions (these outrank the text below):**
- The planner's `only-modifier` case is removed from the test code: its fixture string holds the text `.only(`, which the tamper scan reads as an added skip in the test file and would block this ticket. The first parametrised test therefore has eight cases, and the counts in this section are one lower (10 of 28 fail before, 28 pass after).
- The test counts and line numbers in this section were measured with this ticket alone on `e38d403`. Earlier tickets of this round change the same files: report the counts you get, require zero failures, and find each place by its content. Where an earlier ticket of this round already changed a function this section names, apply this ticket's change to the function as it now stands and keep every earlier ticket's tests passing.
- Write no `# fmt: skip` comment and no skip marker of any kind in a test file, in strings included; let the formatter lay long lists out.

In `runtime/ticket_guard/boundary.py`, change only the last alternative of `TEST_CASE`: its closing `\s*\(\s*['\"`{]` becomes `\s*\(\s*(['\"`{]|(function|async)(?![\w$]))`. Use `(?![\w$])`, not `\b`: `\b` reads `pattern.test(function$)` and `pattern.test(async$)` as declarations, because `$` is not a word character (checked: with `\b` those two cases fail). Replace the comment above that line with one that states the accepted limits from the Docs line. `TEST_CASE` has one caller, `boundary.scan` (`elif TEST_CASE.search(text) and not ASSERTION.search(text)`), which needs nothing else. `ASSERTION`, `SKIP` and the flag text `no assertion in the file` stay as they are. No other function is touched. Rebuild the archive with `make guard`.

Add the four tests below to `runtime/tests/test_guard_boundary.py`, directly after `test_tamper_scan_flags_a_namespaced_test_case_with_no_assertion`, using the `git_repo` fixture as that test does.

**RED:** `test_tamper_scan_flags_a_namespaced_test_case_declared_with_a_function`, `test_tamper_scan_passes_a_function_declared_test_case_that_asserts`, `test_tamper_scan_reads_only_a_whole_function_or_async_word_as_a_test_declaration`, `test_tamper_scan_does_not_see_the_namespaced_forms_listed_as_accepted_limits`. Command: `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_boundary.py -q -p no:cacheprovider -k "declared_with_a_function or function_declared_test_case or whole_function_or_async or accepted_limits"`
**RED files:** runtime/tests/test_guard_boundary.py
**Proved:** failed 11 of 29 before, passed 29 of 29 with a throwaway implementation
**Acceptance criteria:**
- [ ] `Deno.test(function adds() {...})` and `Deno.test(async function adds() {...})` with no assertion raise `no-assertion`: the RED command reports `29 passed`
- [ ] Only a whole `function` or `async` word counts, and the listed false positives behave as the test table says: same command, the `whole_function_or_async` cases pass
- [ ] Every rv-1 and 506 test passes unchanged (106 tests in the file): `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_boundary.py -q -p no:cacheprovider`
- [ ] The accepted limits are stated in the comment above `TEST_CASE` and in `docs/domain/features.md`: `grep -n "optional chaining" runtime/ticket_guard/boundary.py docs/domain/features.md` prints one line from each file
- [ ] Archive rebuilt and current: `make guard && make guard-check`
- [ ] `make validate` exits 0

**RED test code:** in `red/current-state-and-drift-rv-17.md` beside this plan, with the planning evidence. Read it when this ticket starts.

### current-state-and-drift-rv-16: guard tally cannot be satisfied by a fenced table, and --sequence always carries a count
**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** `plugin/references/specs/assumptions.md` (the `--sequence` bullet says `--count <n>` is required and the command exits 2 without it; the refusal bullet states the fence rule for backticks and tildes, and adds a row in a second table or a headerless row run, and an id that differs only in case or leading zeros); `plugin/commands/spec/create.md` (step 4 already shows `--count <n>`; add that the command exits 2 without it); `docs/architecture/api-reference.md` OP-031 (signature becomes `[--sequence <prefix> --count <n> | --expected <file> [--count <n>]]`, exit 2, the fence rule, the ID column of other tables, normalised ids); `docs/domain/features.md` line 75 (same facts, and `plan.py::fenced`); `CHANGELOG.md` line 15 (the Unreleased entry shows `[--count <n>]` as optional under `--sequence`)
**Depends on:** current-state-and-drift-rv-15
**Type:** test

Second-pass fix ticket: a fresh verifier rechecked the first fix and found the cases this ticket closes. The probe scripts are held in the owner's notes, outside git.

**Planning decisions (these outrank the text below):**
- Add one condition to the fence rule: an opening or closing fence line is indented at most three spaces, so a closer indented further does not close. A table indented four spaces is still counted, as today. Add a test for the indented closer.
- One further table shape is out of this ticket; list it in the plan's Proposed tracker changes.
- rv-15 has landed and changed `plan.read_changed`: replace its fence test with the shared helper and keep its tests passing.
- The exact test code as the planner ran it is in `red/current-state-and-drift-rv-16.whole-file.txt` beside this plan. Where it differs from the Markdown block in `red/current-state-and-drift-rv-16.md`, the file wins.
- The test counts and line numbers in this section were measured with this ticket alone on `e38d403`. Earlier tickets of this round change the same files: report the counts you get, require zero failures, and find each place by its content. Where an earlier ticket of this round already changed a function this section names, apply this ticket's change to the function as it now stands and keep every earlier ticket's tests passing.
- Write no `# fmt: skip` comment and no skip marker of any kind in a test file, in strings included; let the formatter lay long lists out.

Add `fenced(lines: list[str]) -> list[bool]` to `runtime/ticket_guard/plan.py` (next to `cells`, which all three readers already share or can import): true for each line that is a fence line or inside one. A fence opens on a line whose first non-space characters are three or more backticks or tildes; it closes only on a line of the same character, at least as many of them and nothing but spaces after; unclosed runs to the end. Use it in `tally.py::_lines` (with `fenced=False` a fenced line now reads as `""` instead of being dropped, so a fence also ends the table), in `plan.py::read_changed` (replaces the `startswith(("```", "~~~"))` toggle) and in `currentstate.py::_tables` (replaces the backtick toggle; `currentstate` imports `plan`).

In `tally.py::unread`, compare ids after normalising (`<prefix>` case-insensitive, leading zeros dropped, in both the row regex and the mention regex), and read the id from the `ID` column of each `|` run's first line, or from every cell when that line has no `ID` cell. In `cli.py`, `cmd_tally` exits 2 through the tally parser's own `error()` with `guard tally: error: --sequence requires --count <n>`, and `add_parser` passes `prog="guard"` to the `guard` subparser so every usage line reads `guard <command>`. Update the 20 existing `--sequence` calls in `runtime/tests/test_guard_tally.py` to pass `--count`. Rebuild with `make guard`.

**RED:** `test_only_the_table_after_a_fenced_example_is_counted`, `test_a_fenced_example_does_not_stand_in_for_a_table_with_no_rows`, `test_a_table_inside_a_fence_that_never_closes_is_not_counted`, `test_a_tilde_fenced_example_row_does_not_hide_the_real_rows`, `test_a_row_after_a_fence_that_never_closes_is_refused_by_count`, `test_a_row_straight_after_a_fenced_block_is_not_part_of_the_table`, `test_sequence_without_count_is_a_usage_error_that_says_what_is_missing`, `test_a_tail_row_whose_id_differs_only_in_case_or_zeros_is_refused`, `test_a_second_table_that_repeats_an_id_in_a_later_column_is_refused`, `test_a_second_table_with_a_new_id_in_a_later_column_is_refused`, `test_every_usage_line_names_the_command_once`, `test_a_fenced_changed_assumption_table_is_not_read_by_the_gate`, `test_a_fenced_component_table_is_not_compiled_into_the_current_state`. Command: `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_tally.py -q -p no:cacheprovider`
**RED files:** runtime/tests/test_guard_tally.py
**Proved:** failed 39 of 39 before, passed 39 of 39 with a throwaway implementation
**Acceptance criteria:**
- [ ] The tally tests pass: `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_tally.py -q -p no:cacheprovider` (62 passed)
- [ ] The readers that share the helper keep their tests: `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_review.py tests/test_guard_decisions.py tests/test_guard_current_state.py -q -p no:cacheprovider`
- [ ] The spec's own file still tallies: `uv run -q --no-project --python ">=3.11" plugin/runtime/guard.pyz tally docs/specs/todo/current-state-and-drift/assumptions.md --allowed holds,conflicts,unknown --sequence "current-state-and-drift:A" --count 30` prints `30 rows: 30 holds, 0 conflicts, 0 unknown`
- [ ] Without `--count` the same command exits 2 and its last line is `guard tally: error: --sequence requires --count <n>`
- [ ] No fence test is left outside the helper: `grep -n 'startswith("```")\|startswith(("```"' runtime/ticket_guard/*.py` prints nothing
- [ ] The docs show the command with its count: `bash scripts/test-plugin-tree.sh`
- [ ] The archive is rebuilt: `make guard && make guard-check`

**RED test code:** in `red/current-state-and-drift-rv-16.md` beside this plan, with the planning evidence. Read it when this ticket starts.

### current-state-and-drift-rv-18: a docs waiver list the guard cannot read whole is refused
**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** `docs/architecture/api-reference.md` (the `docs-checked` / `docs-waivers` paragraph: the reason is stored on one line with `)` as `]` and `|` as `/`; `docs-waivers` exits 1 on an unreadable docs part; the gate's two new refusals); `plugin/skills/ticket-guard/references/hooks-and-commands.md` (Docs checked, Block and gate rows: same facts, plus doc names written with `%XX` escapes); `plugin/references/review/rollup.md` (the gate's check list gains the two refusals)
**Depends on:** current-state-and-drift-rv-13
**Type:** test

Second-pass fix ticket: a fresh verifier rechecked the first fix and found the cases this ticket closes. The probe scripts are held in the owner's notes, outside git.

**Planning decisions (these outrank the text below):**
- Reopened on 2026-12-08 after a Blocked attempt: the exact test file held three raw line-separator characters the lint hook refuses, and lacked one of the eleven tests. `red/current-state-and-drift-rv-18.tests.txt` now holds all eleven, with the line separator and the em dash written as `\u2028` and `\u2014` escapes inside the string literals. The ticket is executed attended, so the skill reference under `plugin/skills/` is edited in it.
- rv-13 has landed and rewrote `review._refusals`, `review.gate` (its notes now carry warning lines) and `decisions.py`. Add this ticket's two refusals to `_refusals` as it now stands. Under the add-only rule for frozen test files, append this ticket's tests and change no existing test line.
- The refusal for a closing bracket with no opening one in a later note stays, as planned and tested.
- The test code holds an em dash and a line-separator character inside two doc names and reasons. Copy the test code from the exact file named below, byte for byte, never from the Markdown block.
- rv-12, rv-15 and rv-13 have landed and changed `review._refusals`: add this ticket's refusals to it as it now stands.
- The exact test code as the planner ran it is in `red/current-state-and-drift-rv-18.tests.txt` beside this plan. Where it differs from the Markdown block in `red/current-state-and-drift-rv-18.md`, the file wins.
- The test counts and line numbers in this section were measured with this ticket alone on `e38d403`. Earlier tickets of this round change the same files: report the counts you get, require zero failures, and find each place by its content. Where an earlier ticket of this round already changed a function this section names, apply this ticket's change to the function as it now stands and keep every earlier ticket's tests passing.
- Write no `# fmt: skip` comment and no skip marker of any kind in a test file, in strings included; let the formatter lay long lists out.

Write side, `runtime/ticket_guard/docs.py`: add `_one_line(reason)` (`" ".join(reason.split())`, then `)` to `]` and `|` to `/`) and `_name(doc)` (each character outside `[\w./-]` as its UTF-8 `%XX` bytes, `surrogateescape`). `mark_checked` stores `_one_line(reason)` and refuses when that is empty. `summary_part` writes `_name(doc)` in both lists and `_one_line(reason)`. `runtime/ticket_guard/plan.py::set_status` collapses line breaks in the notes to spaces.

Read side: replace the `DOCS_PART.finditer` loop in `plan_waivers` with one sequential reader shared with a new `unread_docs_parts(plan_text)`. A part starts at `docs:` (any case) at the notes' start or after `;`. It reads an optional `updated <doc>, ...` list and an optional `checked <doc> (<reason>), ...` list, `%XX` names decoded with `urllib.parse.unquote`. The part must end at the notes' end, a `;` or a `.`, and the text up to the next part must not close a bracket it never opened. The next search starts where the last part ended. Notes are `" | ".join(cells[3:])`. The refusal is `<ticket>: the docs part of its notes could not be read whole (<unread text, 60 chars, then ...>)`. `gate_refusals` returns those lines first; `write_waivers` raises `GuardError` with them before writing, and writes `_name(doc)` in its table. New `plan.status_problems(text)`, called from `review._refusals`, returns `implementation-plan.md:<n>: a Completion Status row the gate cannot read (<line, shortened>)` for each data row with no closing unescaped `|`, a non-blank line right under the table, or else the first `|` line later in the section. Rebuild the archive.

**RED:** `test_every_doc_name_all_docs_returns_reads_back_from_the_summary_text`, `test_docs_checked_stores_a_reason_the_plan_reads_back_whole`, `test_docs_checked_refuses_a_reason_of_line_breaks_only`, `test_a_reason_that_names_a_docs_part_adds_no_waiver`, `test_gate_refuses_a_docs_part_it_cannot_read_to_the_end`, `test_gate_reads_a_checked_list_that_a_sentence_or_another_part_follows`, `test_docs_waivers_refuses_a_docs_part_it_cannot_read_to_the_end`, `test_docs_waivers_reads_a_docs_part_typed_by_hand`, `test_docs_waivers_lists_an_odd_doc_name_on_one_table_row`, `test_gate_refuses_a_status_row_it_cannot_read_and_the_rows_it_hides`, `test_block_writes_a_reason_with_a_line_break_on_one_status_row`
`cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_docs.py -q -p no:cacheprovider -k "reads_back_from or reads_back_whole or line_breaks_only or adds_no_waiver or cannot_read or typed_by_hand or odd_doc_name or line_break_on_one or sentence_or_another"`
**RED files:** runtime/tests/test_guard_docs.py
**Proved:** failed 10 of 11 before, passed 11 of 11 with a throwaway implementation (the eleventh, `line_breaks_only`, pins behaviour that already holds)
**Acceptance criteria:**
- [ ] The RED command above exits 0 with 11 passed
- [ ] `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_docs.py -q -p no:cacheprovider` reports 59 passed
- [ ] `make guard && make guard-check` exits 0
- [ ] `uvx ruff format --check runtime/ticket_guard/docs.py runtime/ticket_guard/plan.py runtime/ticket_guard/review.py runtime/tests/test_guard_docs.py` exits 0
- [ ] The three docs above state the new behaviour (`guard docs-check` exits 0)

**RED test code:** in `red/current-state-and-drift-rv-18.md` beside this plan, with the planning evidence. Read it when this ticket starts.

### current-state-and-drift-rv-19: the triage scorer fails a run that reports the seeded conflict as holding
**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** none under `docs/` or `plugin/`. The behaviour is stated in `evals/spec-triage-advisory/EVAL.md` (`flags-shown` row, `tally-quoted` row, the whole-token sentence, the bad-input sentence) and `evals/spec-create-gate/EVAL.md` (`gate-refuses` row, `changed-in-ticket-commit` row, the whole-token sentence, the bad-input sentence); both need the new wording.
**Depends on:** none
**Type:** test

Second-pass fix ticket: a fresh verifier rechecked the first fix and found the cases this ticket closes. The probe scripts are held in the owner's notes, outside git.

**Planning decisions (these outrank the text below):**
- The id rule as the planner read it is accepted: punctuation after an id makes a longer id only when a word character follows.
- The six probe cases the planner left alone go into the plan's Proposed tracker changes as eval-harness follow-ups.
- The exact test code as the planner ran it is in `red/current-state-and-drift-rv-19.triage-tests.txt` beside this plan. Where it differs from the Markdown block in `red/current-state-and-drift-rv-19.md`, the file wins.
- The exact test code as the planner ran it is in `red/current-state-and-drift-rv-19.gate-tests.txt` beside this plan. Where it differs from the Markdown block in `red/current-state-and-drift-rv-19.md`, the file wins.
- The test counts and line numbers in this section were measured with this ticket alone on `e38d403`. Earlier tickets of this round change the same files: report the counts you get, require zero failures, and find each place by its content. Where an earlier ticket of this round already changed a function this section names, apply this ticket's change to the function as it now stands and keep every earlier ticket's tests passing.
- Write no `# fmt: skip` comment and no skip marker of any kind in a test file, in strings included; let the formatter lay long lists out.

Three files change, none under `runtime/`, so no guard rebuild.

`scripts/eval_workflow_run.py`:
- `BAD_INPUT` goes. `class BadInput(Exception)` replaces it.
- `names` uses `(?<![\w.:/#-])<id>(?![\w-]|[.:/#]+\w)`.
- New `read(path)` returns the text, `""` when there is no file, and raises `BadInput` on `OSError` or `UnicodeDecodeError`.
- `inputs(run, gold, entries, text=(), maybe=())` validates the gold shape and compiles every `match`. Messages: `<run>: not a run folder`, `<gold>: the gold set is not a JSON object`, `` `<key>` is not text ``, `` `<key>` is not a list ``, ``each `<key>` entry needs text for match, ticket``, `` `<regex>` is not a regex: <why> ``.

`scripts/eval_spec_triage_advisory_run.py`:
- New `_flags(lines)`: a row of a table with a Verdict column is a flag only when that cell is `conflicts`; any other line needs the whole word `conflict(s)` and no denial.
- New `_tables(lines)` returns every table with `ID` and `Verdict` columns. `_tally` runs `tally.tally` on each and compares the line with the last one. Both existing message texts are kept.
- `main` raises `BadInput` with `` `tickets` is not a list of text ``.

`scripts/eval_spec_create_gate_run.py`:
- `gate-refuses` fails with `guard gate passed: '<line>'`, `no row for: [...]` or `not named in a refusal line: [...]`. Every matching changed row must be named at or after `gate refused`.
- The Blocked-rows subject must equal `docs(<spec>): record Blocked rows in the plan` after the short hash.
- `found` becomes a list, so two gold changes on one ticket no longer overwrite each other.
- Rows get a default `ID` of `""`.

Both `main`s catch only `BadInput`; `eval.json` errors are wrapped where it is read.

**RED:** the tests below; `cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/test_eval_spec_triage_advisory.py tests/test_eval_spec_create_gate.py -q -p no:cacheprovider`
**RED files:** scripts/tests/test_eval_spec_triage_advisory.py, scripts/tests/test_eval_spec_create_gate.py
**Proved:** failed 90 of 144 before, passed 144 of 144 with a throwaway implementation (the other 54 pass before and after; each kills a mutant)
**Acceptance criteria:**
- [ ] The two files pass: the RED command above prints `204 passed`
- [ ] The scripts suite passes: `cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests -q -p no:cacheprovider` prints `279 passed, 3 skipped`
- [ ] `BAD_INPUT` is gone: `grep -rn "BAD_INPUT" scripts` prints nothing
- [ ] Both EVAL.md files state the new rules: `grep -n "refusal line" evals/spec-create-gate/EVAL.md` and `grep -n "Verdict cell" evals/spec-triage-advisory/EVAL.md` each print a line
- [ ] No gold data or real run output is added: the new fixtures are the `SS-11` / `fine-notices` synthetic ones only

**RED test code:** in `red/current-state-and-drift-rv-19.md` beside this plan, with the planning evidence. Read it when this ticket starts.

### current-state-and-drift-rv-20: a later ticket may add tests to a frozen file, and nothing else
**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** `docs/GOAL_RUNS.md` (the "Test freeze (hook)" row: an earlier ticket's file may gain lines, and the scan flag catches a shell write); `plugin/skills/ticket-guard/SKILL.md` (rule 2) and `plugin/skills/ticket-guard/references/hooks-and-commands.md` (PreToolUse and PostToolUse rows, the tamper-scan flag list, the "Every edit to a test is denied" row); `docs/security/authorization.md` (OP-027 row, "Frozen test files" section, the OP-012 note); `docs/domain/features.md` ("Frozen tests" paragraph, INV-8, the "edit tools only" limit at line 136); `plugin/commands/ticket/execute.md` (the paragraph after step 3 and "A test added after RED"); `docs/architecture/api-reference.md` (pre-tool-use and post-tool-use steps, the boundary scan's flag kinds); `plugin/commands/ticket/complete.md` (name the new flag beside the others)
**Depends on:** current-state-and-drift-rv-14
**Type:** test

Second-pass fix ticket: a fresh verifier rechecked the first fix and found the cases this ticket closes. The probe scripts are held in the owner's notes, outside git.

**Planning decisions (these outrank the text below):**
- This ticket runs last in this round on purpose: earlier tickets of the round change lines in test files that earlier tickets froze, which this rule refuses in a goal run.
- State the limit in every doc this ticket touches: the rule holds recorded lines, so an added line can disable a recorded test, and the rule does not judge that. List a language-aware check in the plan's Proposed tracker changes.
- rv-12 and rv-14 have landed and changed `boundary.scan` and `tamper_scan`: add this ticket's check to them as they now stand.
- The exact test code as the planner ran it is in `red/current-state-and-drift-rv-20.tests-patch.txt` beside this plan. Where it differs from the Markdown block in `red/current-state-and-drift-rv-20.md`, the file wins.
- The test counts and line numbers in this section were measured with this ticket alone on `e38d403`. Earlier tickets of this round change the same files: report the counts you get, require zero failures, and find each place by its content. Where an earlier ticket of this round already changed a function this section names, apply this ticket's change to the function as it now stands and keep every earlier ticket's tests passing.
- Write no `# fmt: skip` comment and no skip marker of any kind in a test file, in strings included; let the formatter lay long lists out.

In `runtime/ticket_guard/hooks.py`, split `_frozen_by` so the earlier-ticket half becomes public `earlier_owner(cwd, ticket, rel)`; of several earlier owners it returns the one whose RED record is latest. Add `lost_line(cwd, start_sha, rel, text) -> tuple[int, str] | None`, `on_disk(cwd, rel)` and `_result(cwd, rel, payload)`. The comparison: the recorded version is `git show <current ticket's start SHA>:<rel>`. Every non-blank line of it, trailing whitespace stripped, must appear in the new text in the same order (one forward pass, lines split on `"\n"` only, files read as bytes). That is exactly "a diff with no removed or changed lines". Blank lines and trailing whitespace are not held. `pre_tool_use` works out the edit's result (`Write`: `content`; `Edit`/`MultiEdit`: `old_string`/`new_string`/`replace_all` applied in order to the working file; anything it cannot work out, `NotebookEdit` included, counts as keeping no line) and, for an earlier ticket's file, returns nothing when no line is lost. Otherwise it denies (goal) or asks and records `amendment_requested` on both tickets (attended), as today. Texts: `{rel} is frozen after RED for earlier ticket {owner}: this edit changes or removes line {n} of its recorded tests (`{line}`).` followed by ` A later ticket may only add lines. Never weaken a test to get a pass; if it contradicts the spec, block ticket {ticket} with `guard block`. ({where})` (deny) or ` Approve only as a deliberate test amendment. ({where})` (ask). `post_tool_use` records no `amendment_applied` when the file on disk only gained lines. The current ticket's own freeze is untouched.

In `runtime/ticket_guard/boundary.py`, `scan` gains `ticket: str | None = None` (`tamper_scan` passes `ctx["ticket"]`) and, for every changed path, before the snapshot and test-pattern gates, calls a new `_frozen_flags`, which uses `hooks.earlier_owner` (not `_frozen_by`: the current ticket's own RED must not hide the earlier owner) and `hooks.lost_line`. Flag: `{"kind": "frozen-test-changed", "file": rel, "line": n, "detail": "earlier ticket {owner} recorded line {n}, now changed or removed: {line}"}`. Several earlier owners: compare against the latest only, which is the start SHA. Each later ticket was held to the same rule, so the latest version contains every earlier one, and comparing against each would flag an owner-approved amendment for ever.

**RED:** the 17 tests below; `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_hooks.py -q -p no:cacheprovider -k "later_ticket or earlier_ticket_recorded or cannot_be_worked_out or notebook_edit or attended_session_is_asked or judged_against or own_freeze_still or post_tool_use_records or tamper_scan or frozen_test_changed or two_earlier"`
**RED files:** runtime/tests/test_guard_hooks.py
**Proved:** failed 47 of 58 before, passed 58 of 58 with a throwaway implementation (the selection holds 54 new cases and 4 existing tests; the 7 new cases that pass before pin behaviour the fix must keep)
**Acceptance criteria:**
- [ ] The RED command above passes, 58 of 58
- [ ] `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_hooks.py tests/test_guard_boundary.py -q -p no:cacheprovider` passes
- [ ] `make guard` then `make guard-check` pass
- [ ] `git grep -n "frozen-test-changed" -- docs plugin` names every doc in the Docs line
- [ ] The repository's `verify` commands pass

**RED test code:** in `red/current-state-and-drift-rv-20.md` beside this plan, with the planning evidence. Read it when this ticket starts.

### current-state-and-drift-rv-21: a code fence is a fence at any indentation
**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** every doc that states the fence rule with the three-space limit (`plugin/references/specs/assumptions.md`, `docs/architecture/api-reference.md`, `docs/domain/features.md`, where they say it)
**Depends on:** none
**Type:** test

Regression fix found by the second recheck of rv-16. The shared fence rule (`runtime/ticket_guard/plan.py::fenced`) took an opening or closing fence line only when it was indented at most three spaces, a limit added at planning. A fence indented four spaces or with a tab (a fenced example inside a list item) is therefore no longer seen: `guard tally` counts the example table inside it, the gate reads a changed row inside it, and `guard current-state` compiles a component table inside it. The code before rv-16 handled the backtick form of each.

**Planning decisions (these outrank the text below):**
- A fence line may be indented by any run of spaces or tabs. Nothing else in the rule changes.
- Executed attended. It removes the test case `a closer indented more than three spaces` and rewords the comment above the fence tables in `runtime/tests/test_guard_tally.py`, both recorded by rv-16; the owner chose on 2026-12-08 to fix this regression, and that is the reason given to the tamper scan.

Change `FENCE` to accept any leading whitespace and update the docstring of `fenced`. Add cases to `FENCED_EXAMPLES` for a four-space fence, a tab-indented fence, a fence in a list item, and a four-space closer; add the tab and four-space forms to the gate-reader and component-table tests.

**RED:** the new cases of `test_only_the_table_after_a_fenced_example_is_counted`, `test_a_fenced_example_does_not_stand_in_for_a_table_with_no_rows`, `test_a_fenced_changed_assumption_table_is_not_read_by_the_gate` and `test_a_fenced_component_table_is_not_compiled_into_the_current_state`; `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_tally.py -q -p no:cacheprovider`
**RED files:** runtime/tests/test_guard_tally.py
**Acceptance criteria:**
- [ ] The tally test file passes: the RED command
- [ ] The whole guard suite passes: `make guard-test`
- [ ] The archive is rebuilt: `make guard && make guard-check`
- [ ] The spec's own file still tallies: `uv run -q --no-project --python ">=3.11" plugin/runtime/guard.pyz tally docs/specs/todo/current-state-and-drift/assumptions.md --allowed holds,conflicts,unknown --sequence "current-state-and-drift:A" --count 30`

### current-state-and-drift-rv-22: a PR-feedback row is identified by its round and its id
**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** `plugin/commands/spec/complete.md` Step 5 (each round numbers from `P1`; an id held by several rounds is decided with `--round`); `plugin/references/review/rollup.md` (the `answered` row, the `feedback` kind, the gate rule); `docs/workflow/spec-complete.md` (the `--round` form); `docs/architecture/api-reference.md` OP-007; `docs/architecture/data-model.md` (a `round` field on the decision record); `plugin/skills/ticket-guard/references/hooks-and-commands.md` (the owner-decisions row); `CHANGELOG.md` `[Unreleased]` `### Changed`
**Depends on:** none
**Type:** test

rv-13 made a PR-feedback id that sits in two round files a refusal in `guard gate` and `guard decide`. The released v0.5.4 plugin writes one file per round and numbers each from `P1`, so a spec with two feedback rounds would be refused on upgrade until the owner renumbered committed files.

**Planning decisions (these outrank the text below):**
- The owner chose on 2026-12-08 to tell rounds apart. A feedback row is identified by its round (the text after `pr-feedback-` in its file name) and its id. A repeated id inside one round file is still refused.
- `guard decide` and `revoke` take `--round <n>`. With the id in one round the flag is not needed and a decision records the round anyway. With the id in several rounds and no flag, they refuse and name the rounds.
- A record from an older version (no kind, no digest) keeps clearing every round's row with that id, with the warning. A record with kind and digest and no round is bound to the row whose digest matches it.
- Executed attended. It renames and rewrites the expectations of `test_gate_and_decide_refuse_a_pr_feedback_id_that_a_second_file_reuses`, recorded by rv-13; the owner's decision above is the reason given to the tamper scan.

In `runtime/ticket_guard/decisions.py` add `feedback_round`, `feedback_rows`, `_round`, `_in_round` and `read`; `_ruling`, `decide`, `standing`, `last_records`, `_key` and `import_` take or store the round. In `review.py`, `_refusals` builds one view per round and `settled` takes the round. `cli.py` adds `--round`. The exact message texts are in the tests.

**RED:** the 19 new test functions and the edited one; `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_review.py -q -p no:cacheprovider`
**RED files:** runtime/tests/test_guard_review.py
**Proved:** failed 36 of 36 before, passed 36 of 36 with a throwaway implementation
**Acceptance criteria:**
- [ ] The review test file passes: the RED command
- [ ] The whole guard suite passes: `make guard-test`
- [ ] The archive is rebuilt: `make guard && make guard-check`
- [ ] `bash scripts/test-review-wiring.sh` reports 0 failed
- [ ] `grep -c "Carry the numbering" plugin/commands/spec/complete.md` prints 0

### current-state-and-drift-rv-23: a goal run cannot move its own tamper-scan baseline
**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** `docs/security/authorization.md` (the marker start, tamper scan and shell command rows); `docs/GOAL_RUNS.md` (guard table: the start refusal and the new flag); `docs/architecture/api-reference.md` (marker start refusal, `marker_clear` records `head`, the scan's flag list); `docs/architecture/data-model.md` (`head` on `marker_clear`); `plugin/commands/ticket/execute.md` (Step 2 refusal); `plugin/commands/ticket/complete.md` (Step 2 flag list); `plugin/skills/ticket-guard/references/hooks-and-commands.md` where it lists the flags
**Depends on:** none
**Type:** test

The tamper scan compares the tree with the ticket's start SHA. A goal session could commit under its own `Ticket:` trailer, clear the marker and start the same ticket again, or commit between two tickets with no marker; either way the next start SHA already held a weakened test and every check in the scan passed.

**Planning decisions (these outrank the text below):**
- The owner chose on 2026-12-08 to fix both routes before release.
- Route 1: a fresh `guard marker start` is refused when the mode is goal, or when the caller's session ran this ticket in goal mode, and a commit since the ticket's first recorded start carries `Ticket: <ticket>`. The owner reopens such a ticket from an attended session. A ticket with no commit starts as today.
- Route 2: the scan raises `unattributed-test-change` for each test or snapshot file changed by a commit between the previous goal-mode ticket of the same session and this ticket's start, other than that ticket's own commit and a commit for a ticket another session started in that span. "The same session" is the session ids the evidence holds for the current attempt. With no session id nothing is flagged.
- Known cost, accepted: an owner's commit with no trailer that changes a test file between two tickets run under one session id is flagged, and the owner clears it attended with a reason.
- `marker_clear` records `head`, so a commit made after the ticket commit and before the clear is seen.
- Executed attended. It adds a `Ticket:` trailer to the commit message in two fixtures of `runtime/tests/test_guard_hooks.py` that rv-20 recorded, since an untrailered fixture commit is now the thing the scan flags; no assertion changes. The owner's decision above is the reason given to the tamper scan.

In `runtime/ticket_guard/marker.py` add `_refuse_committed`, called on the fresh-start path of `start`, and make `clear` record `head`. Add `evidence.attempts` and `boundary._gap_flags`, called from `boundary.scan`.

**RED:** the 29 new-behaviour cases among the appended tests; `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_marker.py tests/test_guard_boundary.py tests/test_guard_hooks.py -q -p no:cacheprovider`
**RED files:** runtime/tests/test_guard_marker.py, runtime/tests/test_guard_boundary.py, runtime/tests/test_guard_hooks.py
**Proved:** failed 29 of 43 new cases before (the other 14 are controls), passed 43 of 43 with a throwaway implementation
**Acceptance criteria:**
- [ ] The three test files pass: the RED command
- [ ] The whole guard suite passes: `make guard-test`
- [ ] The archive is rebuilt: `make guard && make guard-check`
- [ ] `bash scripts/test-command-rules.sh` reports 0 failed
- [ ] `uv run -q --no-project --python ">=3.11" plugin/runtime/guard.pyz docs-check` prints `docs consistent`

### current-state-and-drift-rv-24: the between-tickets flag comes out, and the start refusal stops refusing correct work
**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** `docs/GOAL_RUNS.md`, `docs/architecture/api-reference.md`, `docs/architecture/data-model.md`, `docs/domain/features.md`, `docs/domain/glossary.md`, `docs/security/authorization.md`, `docs/security/security.md` (a Known limits entry for commits between tickets), `plugin/commands/ticket/complete.md`, `plugin/skills/ticket-guard/references/hooks-and-commands.md`: the flag removed, the start refusal's revert and reused-id cases stated
**Depends on:** none
**Type:** test

The recheck of rv-23 found its two parts unequal. The start refusal closes the route it was written for, with two false refusals: after the owner reverts a ticket's commit, and when a later spec reuses a ticket id. The `unattributed-test-change` flag is shed by one block and restart and fires on correct work a goal run cannot waive (an owner's merge between tickets, an attended ticket in the same session, a specs folder under a directory named `spec`).

**Planning decisions (these outrank the text below):**
- The owner chose on 2026-12-08 to keep the refusal and remove the flag. Commits between tickets become a known limit.
- A reverted ticket is not committed: the refusal lifts only when HEAD holds every path the ticket's attempts changed as the first recorded start did. Trees decide, not the revert message.
- The lookup is scoped by spec: `marker_start` records the spec, and attempts under another spec are dropped only when the plan of the spec being started lists the ticket at HEAD. A record with no spec counts for every spec.
- `marker_clear` keeps recording `head`, which the refusal now reads.
- Executed attended. It removes the 23 test functions rv-23 added for the flag in `runtime/tests/test_guard_boundary.py` and restores two fixture lines in `runtime/tests/test_guard_hooks.py`; the owner's decision above is the reason given to the tamper scan.

Remove `boundary._gap_flags` and its call; trim `evidence.attempts`; extend `marker._refuse_committed` with the two rules and add `_names`.

**RED:** the new cases and the five hooks cases the fixture restore re-exposes; `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_boundary.py tests/test_guard_marker.py tests/test_guard_hooks.py -q -p no:cacheprovider`
**RED files:** runtime/tests/test_guard_boundary.py, runtime/tests/test_guard_marker.py, runtime/tests/test_guard_hooks.py
**Proved:** failed 11 of 272 before, passed 272 of 272 with a throwaway implementation
**Acceptance criteria:**
- [ ] The three test files pass: the RED command
- [ ] The whole guard suite passes: `make guard-test`
- [ ] The archive is rebuilt: `make guard && make guard-check`
- [ ] `grep -rnI "unattributed-test-change\|_gap_flags" runtime plugin docs | grep -v "^docs/specs/"` prints nothing
- [ ] `bash scripts/test-command-rules.sh` and `bash scripts/test-command-docs.sh` report 0 failed

### current-state-and-drift-rv-25: the start refusal does not take the caller's word for the spec
**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** `docs/GOAL_RUNS.md`, `docs/architecture/api-reference.md` (marker start steps), `docs/architecture/data-model.md` (the `spec` field), `docs/security/authorization.md`, `docs/security/security.md` (Known limits), `docs/domain/user-model.md`, `plugin/skills/ticket-guard/references/hooks-and-commands.md`: the reused-id exception removed, the revert rule's two left-out files stated
**Depends on:** none
**Type:** test

The recheck of rv-24 found that its reused-id exception took the spec from the command line, so a goal session could restart its own committed ticket by naming another spec whose plan lists the id, and the tamper scan then saw nothing. It also found the revert rule too cautious: reverting a ticket that is not the latest stayed refused, because later tickets changed the plan.

**Planning decisions (these outrank the text below):**
- The owner chose on 2026-12-08 to take the reused-id rule out. Every recorded attempt of a ticket id counts, whichever spec it ran under; a reused id is started from an attended session.
- The revert rule leaves out the two files the guard rewrites for every ticket: the plan and `assumptions.md` of each spec a start record names, under `todo/` and `completed/`. The spec comes only from the record.
- A path the tamper scan reads as a test or snapshot file is never left out, so a config that puts a test at one of those paths gains nothing.
- Executed attended. It removes two tests rv-24 added for the reused-id exception; the owner's decision above is the reason given to the tamper scan.

In `runtime/ticket_guard/marker.py`, `_refuse_committed` loses its spec parameter and the plan lookup, and subtracts `_guard_files` from the ticket's changed paths. `SNAPSHOTS` moves from `boundary.py` to `files.py`.

**RED:** the eleven new cases; `cd runtime && PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_guard_marker.py -q -p no:cacheprovider`
**RED files:** runtime/tests/test_guard_marker.py
**Proved:** failed 11 of 75 before, passed 75 of 75 with a throwaway implementation
**Acceptance criteria:**
- [ ] The marker test file passes: the RED command
- [ ] The whole guard suite passes: `make guard-test`
- [ ] The archive is rebuilt: `make guard && make guard-check`
- [ ] `bash scripts/test-command-rules.sh` and `bash scripts/test-command-docs.sh` report 0 failed

### current-state-and-drift-rv-26: the docs the owner ruled to correct at triage, and five limits stated
**Skill:** fullstack-dev-skills:code-documenter
**Docs:** `docs/operations/configuration.md`, `docs/security/authorization.md`, `docs/security/security.md` (Known limits), `CHANGELOG.md`, `plugin/commands/spec/review.md`, `plugin/commands/spec/complete.md`, `plugin/references/review/rollup.md`, `docs/WORKFLOW_COMMANDS.md`, `docs/workflow/spec-create.md`, `docs/workflow/spec-phase.md`
**Depends on:** none
**Type:** stand-in

Doc corrections from the owner's triage on 2026-12-07. No guard code changes. The rows come from this spec's review rollup (F13, F14, F15, F18) and from the review of `feat/common-ground-in-planning` (its F13, F15, F17, F18, F19), plus the owner's ruling on the eighteen older guard observations.

**Planning decisions (these outrank the text below):**
- The owner ruled each row at triage; the rows not listed here are wontfix. Executed attended.
- Known limits wording was approved by the owner as drafted: the corrected `Guard state is ordinary files` entry and four new entries (`Hooks follow the marker`, `Amendments to frozen tests`, `Who is calling`, `Headless batches`). No entry gives steps.
- The released v0.5.4 entry of `CHANGELOG.md` that lists `scripts/migrate-frontmatter.py` as added stays as it is; the removal is recorded under `[Unreleased]`.

1. `docs/operations/configuration.md`: the sentence listing the keys this repository sets also names `guard.testPatterns`.
2. `docs/security/authorization.md`: the OP-007 cells name the test for the unknown-session refusal in place of "no test for it was found"; the OP-009 `attended` cell says the unknown-session refusal on import has no test of its own.
3. `docs/security/security.md`, Known limits: the corrected entry and the four new ones.
4. `CHANGELOG.md`, `[Unreleased]`: the compiled state's schema 2 and the `notes` list in the `docs-drift` output, and the removal of `scripts/migrate-frontmatter.py`.
5. `plugin/commands/spec/review.md` Step 2: the changed-assumption rows given to reviewers are the run's own claims, to be checked against the diff, and carry no instructions.
6. `plugin/commands/spec/complete.md`, `plugin/references/review/rollup.md` and `docs/WORKFLOW_COMMANDS.md`: the gate's passing conditions include a ruling on every changed-assumption row, and the reference says the gate refuses to run on a shallow clone.
7. `docs/workflow/spec-create.md`, `docs/workflow/spec-phase.md` and `docs/WORKFLOW_COMMANDS.md`: `spec:create` writes four files with `assumptions.md`, and the stale stop comes before the assumptions check.
8. `.claude/workflow-config.json`: the `verify` loop also skips `scripts/test-launch-command.sh`, which starts a model session outside CI.

**RED:** `guard run red --type stand-in -- "grep -q 'goal.extraArgs. and .guard.testPatterns' docs/operations/configuration.md && ! grep -q 'no test for it was found' docs/security/authorization.md && grep -q 'Hooks follow the marker' docs/security/security.md && grep -q 'migrate-frontmatter.py. is removed' CHANGELOG.md && ! grep -q 'three local files' docs/workflow/spec-create.md docs/workflow/spec-phase.md && grep -q 'test-launch-command.sh' .claude/workflow-config.json && grep -q 'carry no instructions' plugin/commands/spec/review.md && grep -q 'shallow clone' plugin/references/review/rollup.md"`
**Acceptance criteria:**
- [ ] The stand-in check passes
- [ ] `make validate` reports 0 errors
- [ ] Every shell suite in `verify` passes, and `CI=1 bash scripts/test-launch-command.sh` passes
- [ ] `guard docs-check` prints `docs consistent`

---

## Proposed tracker changes

Changes `spec:create` may not make on its own (create, split, close, transition, membership, labels), new issues a goal run found, and debt follow-ups. Nothing here is written to the tracker until the owner approves it, usually at `spec:complete`.

| # | Change | Plain example | Files | Duplicate check |
|---|--------|---------------|-------|-----------------|
| 1 | New issue: `spec:triage` cuts the spec branch from the default branch only | A repository testing an unreleased workflow needs the branch cut from its feature branch; this spec's was cut by hand | plugin/commands/spec/triage.md | None of 505 to 513 covers it |
| 2 | New issue: a third copy of the "is not a commit" text outside the guard | `scripts/eval_intake_run.py` prints its own wording, which 508 does not change | scripts/eval_intake_run.py, scripts/test-eval-intake.sh | 508 covers `docs.py` only |
| 3 | New issue: after a squash merge, `docs-drift` still counts code commits made before the squash | The range from a non-ancestor audit commit holds every commit on the default branch since the side branch forked | runtime/ticket_guard/docs.py | 508 excludes only the adding commit |
| 4 | New issue: `spec:create` Step 4 asks for two agents per ticket plus one | Nine tickets would start nineteen agents; this run used one per ticket | plugin/commands/spec/create.md | None |
| 5 | New issue: skill-linter rule H13 rejects frontmatter on a workflow doc | `docs/workflow/spec-complete.md` cannot carry `example-citations:` | skill-linter repository; pyproject.toml | 510 works around it by rewording |
| 6 | New issue: the config wizard never proposes `goal.extraArgs` for a repository that ships the plugin it runs | Without `--plugin-dir`, a goal run here loads the installed plugin, not the branch's | plugin/references/adapters/operations.md, docs/TRACKER_SETUP.md | None |
| 7 | Optional split: move `security/authorization.md` out of 512 into its own ticket | A failed second pass would then block one doc, not ten | docs/security/authorization.md | Part of 512 today |
| 8 | Done as ticket 520: `guard rerun` crashed with `corrupt patch`, and `guard block` saved a patch that did not apply | 506's diff ended on a blank context line | runtime/ticket_guard/gitutil.py, block.py, boundary.py | Filed as #520 |
| 9 | New issue: `scripts/test-eval-intake.sh` takes about 173 seconds, three quarters of `make test` | The first goal batch ran the full suite nine times, 34 of its 40 minutes | scripts/test-eval-intake.sh, scripts/eval_intake_run.py | None |
| 10 | New issue: a next-batch goal cannot end when `<done_when>` holds a check that needs a ticket outside the batch | Batch one looped on its stop check because `guard docs-check` needs 510, which was not in the batch | plugin/references/specs/templates/goal-prompt.md, runtime/ticket_guard/batches.py | None |
| 11 | New issue: `verify` runs in full on every GREEN and every clean re-run, with no lighter per-ticket set | A slow suite in `verify` is paid two or three times per ticket | plugin/commands/ticket/execute.md, docs/TRACKER_SETUP.md | None |
| 12 | New issue: tickets created by `spec:triage` are public and unassigned | Two outside PRs (#515, #516) targeted tickets 510 and 509 within an hour of filing | plugin/commands/spec/triage.md, plugin/references/adapters/github-issues.md | None |
| 13 | New issue: nothing documents how to reopen a blocked ticket | `docs/GOAL_RUNS.md` says to re-apply the saved patch; it does not say how a Blocked row returns to Pending, or what to do when a planned failing test is itself wrong | docs/GOAL_RUNS.md, plugin/commands/spec/create.md | None |
| 14 | New issue: a planned failing test is never checked against a passing implementation | 509's planned test could not pass under the spec's own rule, which blocked five tickets three minutes into a run | plugin/commands/spec/create.md | None |
| 15 | New issue: the goal's stop check sends the final turn back and the full suite runs again | The second run ran `make test` three times although the goal prompt says once | plugin/references/specs/templates/goal-prompt.md | None |
| 16 | New issue: `docs-drift` repeats a reason when a doc cites the same symbol more than once | `guard docs-drift` prints `cites runtime/ticket_guard/cli.py::add_parser; cites runtime/ticket_guard/cli.py::add_parser` for `architecture/api-reference.md`; the compiled drift rows carry the repeat too | runtime/ticket_guard/docs.py | None of 505 to 513 or 520 covers it; it predates 509 |
| 17 | New issue: the tamper scan reads Markdown under a `spec/` folder as a test file | 505 edited `plugin/commands/spec/create.md`; its existing words `onto it (it has` match the test-case pattern, the file has no assertion word, and the scan flagged it `no-assertion`, which blocks a ticket in goal mode | runtime/ticket_guard/files.py, runtime/ticket_guard/boundary.py | 506 fixed the `.test()` case only |
| 18 | New issue: a RED whose assertions live in a shell suite cannot pass the RED replay | 511 added assertions to `scripts/test-command-rules.sh`; the guard does not class `scripts/test-*.sh` as test files, so the replay ran the old suite at the start SHA, it passed, and the ticket was blocked. A plan should give such a ticket a stand-in check that fails at the start SHA on its own | runtime/ticket_guard/files.py, plugin/commands/spec/create.md, plugin/commands/ticket/execute.md | None |
| 19 | New issue: triage the 18 other reports from the authorization second pass | The reader that derived the access matrix for 512 also listed 18 things it noticed in the guard. None was probed or filed; the list is in the run's final report | docs/security/authorization.md, docs/intake-findings.md | Not compared with F-005 to F-009 yet |
| 20 | New issue: a stop while a ticket waits on background agents counts as a failed GREEN | 512 waited for read-only audit agents; the stop hook ran the stand-in check mid-ticket and recorded failure 1 of 3 | runtime/ticket_guard/hooks.py, plugin/commands/ticket/execute.md | None |
| 21 | Pending for `spec:current`: `docs/system-description.md` counts two open specs and there are three | Its CI paragraph names `intake` and `workflow-rewrite`; `docs/specs/INDEX.md` also lists `current-state-and-drift`. It also has no audit entry after 7d93887 | docs/system-description.md | None |
| 16 | New issue: `spec:create` never checks which files the guard's test patterns match | This repository's command files under `plugin/commands/spec/` counted as tests, and its shell suites did not; 505 and 511 were blocked for it until `guard.testPatterns` was set | plugin/commands/spec/create.md, docs/TRACKER_SETUP.md | Related to 506, which fixed a different false positive |
| 17 | New issue: `spec:create` lets a failing check live in a file the guard does not class as a test | 511's assertions sat in a shell suite, so the replay ran the old suite and passed at the start | plugin/commands/spec/create.md | None |
| 22 | New issue: `test_boundary_ticket_and_start_come_from_evidence_without_marker` fails now and then | In rv-1's first clean re-run `guard run green` returned 1 inside the test's fixture ticket although the inner pytest printed `2 passed`; the same test passed in `make guard-test` a minute before, in eight repeats and in the second clean re-run | runtime/tests/test_guard_boundary.py, runtime/ticket_guard/runs.py | None of the open tickets or rows 1 to 21 names a flaky guard test |
| 23 | New issue: the tamper scan reads a skip marker inside a string as an added skip | rv-3's planned tests write fixture files from strings that hold `@pytest.mark.skip`; the scan flagged both lines `skip-added` in `runtime/tests/test_guard_boundary.py`, and a goal run can give no reason, so the ticket was blocked with its work passing | runtime/ticket_guard/boundary.py, plugin/commands/spec/create.md | Row 14 covers a planned test never run against a passing implementation; nothing covers running the tamper scan on planned test code |
| 24 | New issue: a ticket that commits a file under a doc's `sources:` leaves `docs/current-state.json` stale, and its own commit cannot fix that | `guard docs-drift` reads commits only, so rv-2's commit added notes for `block.py`, `boundary.py` and `gitutil.py` after the fact; a file compiled before the commit cannot hold them, and one commit per ticket leaves no place for a recompile. `guard current-state --check` prints `stale` at the end of the fix-ticket run | runtime/ticket_guard/docs.py, runtime/ticket_guard/currentstate.py, plugin/references/specs/templates/goal-prompt.md | Row 10 covers a `<done_when>` check that needs a ticket outside the batch; nothing covers this |
| 25 | Eval follow-up: the spec:create gate scorer and the new tally refusals | details in the owner's notes | - | - |
| 26 | New issue: `guard commit-plan` and edits to the planning table | details in the owner's notes | - | - |
| 27 | New issue: `guard block` discards edits to `assumptions.md` other than added rows, with no saved copy | The file stays out of the saved patch, so a ticket's edit to the planning table, or a row in a table the reader cannot read, is restored away and cannot be re-applied | runtime/ticket_guard/block.py, runtime/ticket_guard/plan.py | rv-6 restores the file by design; nothing covers saving the dropped edits |
| 28 | Eval follow-up: tally inputs kept in the spec:triage run folder | details in the owner's notes | - | - |
| 29 | Eval follow-up: when the spec:triage run folder records the grouping | details in the owner's notes | - | - |
| 30 | Eval follow-up: ticket snapshots in the spec:triage run folder | details in the owner's notes | - | - |
| 31 | New issue: test patterns when a blocked ticket is started again | details in the owner's notes | - | - |
| 32 | New issue: one more table shape for `guard tally --sequence` to refuse | details in the owner's notes | - | - |
| 33 | Eval follow-up: an unchecked spec:triage scorer probe case | details in the owner's notes | - | - |
| 34 | Eval follow-up: an unchecked spec:triage scorer probe case | details in the owner's notes | - | - |
| 35 | Eval follow-up: an unchecked spec:triage scorer probe case | details in the owner's notes | - | - |
| 36 | Eval follow-up: an unchecked spec:create gate scorer probe case | details in the owner's notes | - | - |
| 37 | Eval follow-up: an unchecked spec:create gate scorer probe case | details in the owner's notes | - | - |
| 38 | Eval follow-up: an unchecked spec:create gate scorer probe case | details in the owner's notes | - | - |
| 39 | New issue: a language-aware check for lines added to recorded tests | details in the owner's notes | - | - |
| 40 | New issue: the ticket-guard skill's two files still describe the freeze as it was before rv-20 | rv-20's Docs line names `plugin/skills/ticket-guard/SKILL.md` (rule 2) and `plugin/skills/ticket-guard/references/hooks-and-commands.md` (the PreToolUse and PostToolUse rows, the tamper-scan flag list, the "Every edit to a test is denied" row). The goal prompt forbids touching any file under `plugin/skills/`, so neither says that an earlier ticket's file may gain lines or names `frozen-test-changed`. rv-13's Docs line names the second file too (export and import carry kind and digest) | plugin/skills/ticket-guard/SKILL.md, plugin/skills/ticket-guard/references/hooks-and-commands.md | None |

---

## Open questions

Questions a skill or ticket needed answered that no one could answer during the run. Each blocks its ticket as `Blocked: question`; a goal run adds the row with `guard block <ticket> "question: ..." --question "<question>"`.

| # | Ticket | Question | Asked by |
|---|--------|----------|----------|
| 1 | 509 | 509: should test_compiled_drift_rows_carry_reasons_and_notes also expect the system-description.md row (reasons: cites src/app.py::add, notes: []), or should its fixture description stop citing src/app.py::add? | goal |
 escapes (same strings, same parsed code), or should the hook pass another way? Second: that file holds 10 tests and lacks test_gate_reads_a_checked_list_that_a_sentence_or_another_part_follows, which the RED list, the Markdown block and the 11 and 59 counts include. Add it from the Markdown block? | goal |
