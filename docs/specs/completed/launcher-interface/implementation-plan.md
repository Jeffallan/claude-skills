# Launcher interface implementation plan

**Spec:** launcher-interface
**Status:** Approved 2026-12-19

## Summary

| Metric | Value |
|--------|-------|
| **Tickets** | 9 |
| **Branch** | `spec/launcher-interface` |
| **Verification** | `make rubric-check`, `make validate`, `python3 plugin/runtime/rubric.pyz cached -- make rubric-test`, `python3 plugin/runtime/rubric.pyz cached -- make scripts-test`, the shell suites |

Runtime tests run as `cd runtime && PATH="$HOME/.cache/rubric-tools/bin:$PATH" PYTHONPATH=. uv run --no-project --with pytest --with jsonschema python -m pytest tests/<file>.py -q -p no:cacheprovider`. Scripts tests run as `cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/<file>.py -q -p no:cacheprovider`.

**RED tests.** Every planned test was written and run at 2c42700c in a throwaway worktree, and each failed on an assertion about the behaviour. The proven code is in `red/` beside this plan, as `.py.txt` files that no suite or linter reads. A ticket's RED step copies its file to the path its `RED files:` line names (dropping `.txt`), or applies the `.diff.txt` for a shared file, runs it to show it fails, and leaves `red/` untouched. Change a RED test only to fix a mistake in it, and name the change in the ticket's Notes.

**Archive.** Every ticket that changes `runtime/rubric/` runs `make rubric` before GREEN (tests through `conftest.py::rubric_cli` run the archive) and commits `plugin/runtime/rubric.pyz` in the ticket's commit.

---

## Completion Status

| Ticket | Status | Completed Date | Notes |
|--------|--------|----------------|-------|
| #592 | Done | 2026-12-19 | RED `cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/test_triage_close_text.py -q -p no:cacheprovider` exit 1 (3 of 3 failed; controls: none); GREEN same command exit 0; none |
| #590 | Done | 2026-12-19 | RED `cd runtime && PATH="$HOME/.cache/rubric-tools/bin:$PATH" PYTHONPATH=. uv run --no-project --with pytest --with jsonschema python -m pytest tests/test_rubric_version.py -q -p no:cacheprovider` exit 1 (3 of 3 failed; controls: none); GREEN same command exit 0; ruff hook reordered the RED test imports |
| #591 | Done | 2026-12-19 | RED `cd runtime && PATH="$HOME/.cache/rubric-tools/bin:$PATH" PYTHONPATH=. uv run --no-project --with pytest --with jsonschema python -m pytest tests/test_rubric_tickets_github.py -q -p no:cacheprovider` exit 1 (5 of 5 failed; controls: none); GREEN same command exit 0; REST GET listings replace GraphQL (`gh api -f` denied) |
| #593 | Done | 2026-12-19 | RED `cd runtime && PATH="$HOME/.cache/rubric-tools/bin:$PATH" PYTHONPATH=. uv run --no-project --with pytest --with jsonschema python -m pytest tests/test_rubric_next.py tests/test_rubric_goal_write_denies.py -q -p no:cacheprovider -k "next or repo_relative"` exit 1 (9 of 9 failed, 7 deselected; controls: none); GREEN same command exit 0; RED fresh_state silenced; uv-launch test updated for cd |
| #594 | Done | 2026-12-19 | RED `cd runtime && PATH="$HOME/.cache/rubric-tools/bin:$PATH" PYTHONPATH=. uv run --no-project --with pytest --with jsonschema python -m pytest tests/test_rubric_next_tickets.py -q -p no:cacheprovider` exit 1 (5 of 5 failed; controls: none); GREEN same command exit 0; completed spec means its folder sits under completed/ |
| #598 | Done | 2026-12-19 | RED `cd runtime && PATH="$HOME/.cache/rubric-tools/bin:$PATH" PYTHONPATH=. uv run --no-project --with pytest --with jsonschema python -m pytest tests/test_rubric_tickets_text.py -q -p no:cacheprovider` exit 1 (2 of 2 failed; controls: none); GREEN same command exit 0; none |
| #596 | Done | 2026-12-19 | RED `cd runtime && PATH="$HOME/.cache/rubric-tools/bin:$PATH" PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_tickets_jira.py -q -p no:cacheprovider` exit 1 (5 of 5 failed; controls: none); GREEN same command exit 0; repoScope {} accepted as no filter (R2) |
| #597 | Done | 2026-12-19 | RED `cd runtime && PATH="$HOME/.cache/rubric-tools/bin:$PATH" PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_tickets_linear.py -q -p no:cacheprovider` exit 1 (1 of 1 failed; controls: none); GREEN same command exit 0; Linear team filter unverified without an account |
| #595 | Done | 2026-12-19 | RED (stand-in) `bash scripts/check-launcher-guide.sh`: no such file (127), `docs-drift` listed api-reference; GREEN 18 passed exit 0, no api-reference drift, site build exit 0; site needed `npm ci` |
| launcher-interface-rv-1 | Done | 2026-12-19 | refactor: `make rubric-test` green before and after (1011 passed); lizard CCN>15 functions 4 to 0; none |
| launcher-interface-rv-2 | Done | 2026-12-19 | refactor: `bash scripts/check-launcher-guide.sh` 18 passed before and after; jscpd clone with test-eval-intake.sh 1 to 0; AC jscpd measured on scripts only |
| launcher-interface-rv-3 | Blocked | - | question: gitleaks flags the fake LINEAR_API_KEY sentinel in runtime/tests/test_rubric_tickets_linear.py and its red/ copy; the check honours only the base's suppressions and scans every commit since it, so only a history rewrite (forbidden) or an owner change on main clears it |
| launcher-interface-rv-4 | Done | 2026-12-19 | RED (stand-in) `diff-cover coverage.xml --compare-branch=f6524807 --fail-under=80`: below 80; GREEN 92% exit 0; Jira and Linear replies stay uncovered (no stubs) |
| launcher-interface-rv-5 | Done | 2026-12-19 | RED (stand-in) `rubric check` overall-coverage: 93.5% base, 92.3% head; GREEN passed, 93.5% at head; none |
| launcher-interface-rv-6 | Done | 2026-12-19 | RED `cd runtime && PATH="$HOME/.cache/rubric-tools/bin:$PATH" PYTHONPATH=. uv run --no-project --with pytest --with jsonschema python -m pytest tests/test_rubric_tickets_config_at_head.py -q -p no:cacheprovider` exit 1 (3 of 3 failed; controls: none); GREEN same command exit 0; request errors name origin; coverage test commits its config |
| launcher-interface-rv-7 | Done | 2026-12-19 | RED `cd runtime && PATH="$HOME/.cache/rubric-tools/bin:$PATH" PYTHONPATH=. uv run --no-project --with pytest --with jsonschema python -m pytest tests/test_rubric_next_at_head.py -q -p no:cacheprovider` exit 1 (2 of 2 failed; controls: none); GREEN same command exit 0; RED precondition fixed before implementation |
| launcher-interface-rv-8 | Done | 2026-12-19 | RED (stand-in) `grep -c '^| OP-05[12] ' docs/security/authorization.md`: 0; GREEN 2, docs-check consistent exit 0; none |

`ticket:complete` updates a row and commits it with the ticket, so the table holds no SHAs; `git log --grep "Ticket: <ID>"` finds the commit. Notes are one line, in the form `ticket:complete` gives for the ticket's `Type:`: for a `test` ticket, the RED and GREEN commands with their exit codes, the RED count with its controls (RED tests that passed) named, and any deviation in ten words or fewer. `rubric block` writes Blocked rows and commits each one on its own.

---

## Execution Order

| # | Ticket | Summary | Risk | Dependencies |
|---|--------|---------|------|--------------|
| 1 | #592 | `spec:triage` proposes closing a landed ticket of a completed spec, on the owner's OK | Low | None |
| 2 | #590 | `rubric --version` from the archive and from source | Low | None |
| 3 | #591 | `rubric tickets --json`, `tickets.v1.json`, the GitHub reader, the jsonschema test pin | Medium | None |
| 4 | #593 | `rubric next --json`, `next.v1.json`, repo-relative deny rules, `goal.*` at HEAD | High | #590, #591 |
| 5 | #594 | `rubric next --tickets` adds `create` and `triage` actions | Medium | #591, #593 |
| 6 | #598 | tiki and Backlog.md readers with pinned CLIs | Medium | #591 |
| 7 | #596 | Jira reader and the shared HTTPS helper | Medium | #591 |
| 8 | #597 | Linear reader, then the security and integration docs re-intake | Medium | #591, #596 |
| 9 | #595 | Outside-caller guide, api-reference and README re-intake, site entry | Medium | #590, #591, #592, #593, #594, #596, #597, #598 |
| 10 | launcher-interface-rv-1 | Split the four functions over CCN 15 | Low | None |
| 11 | launcher-interface-rv-2 | Remove the new jscpd clone in check-launcher-guide.sh | Low | None |
| 12 | launcher-interface-rv-3 | Clear the gitleaks finding on the Linear sentinel key | Low | None |
| 13 | launcher-interface-rv-4 | Raise changed-line coverage to 80% | Medium | launcher-interface-rv-1 |
| 14 | launcher-interface-rv-5 | Bring overall coverage back to the base's | Medium | launcher-interface-rv-4 |
| 15 | launcher-interface-rv-6 | `rubric tickets` reads the tracker keys as committed at HEAD | Medium | None |
| 16 | launcher-interface-rv-7 | `rubric next` reads specsRoot and the current state as committed at HEAD | Medium | None |
| 17 | launcher-interface-rv-8 | Authorization matrix rows for OP-051 and OP-052 | Low | launcher-interface-rv-6, launcher-interface-rv-7 |

---

## Tickets

### #592: `spec:triage` closes open tickets of completed specs after the owner's OK

**Skill:** fullstack-dev-skills:code-documenter, fullstack-dev-skills:test-master
**Docs:** docs/workflow/spec-triage.md, docs/WORKFLOW_COMMANDS.md, docs/TRACKER_SETUP.md, docs/workflow/spec-complete.md
**Depends on:** none
**Type:** test
**Files:** scripts/tests/test_triage_close_text.py, plugin/commands/spec/triage.md, plugin/commands/spec/triage.yaml, plugin/references/adapters/operations.md, plugin/commands/spec/complete.md, docs/workflow/spec-triage.md, docs/workflow/spec-complete.md, docs/WORKFLOW_COMMANDS.md, docs/TRACKER_SETUP.md, docs/specs/todo/launcher-interface/assumptions.md
**Allow:** none
**Allow break:** none

1. `plugin/commands/spec/triage.md` intro: triage closes only a landed ticket of a completed spec, on the owner's OK, and never creates, comments on or reopens a ticket.
2. Step 2: keep exactly one table row containing `completed/` (the RED test requires one). It proposes `close` with its evidence when the work landed, and today's release (`unlink`, then the Released line) when it did not. Below the table, define the landed check: the exact ticket id in a Done or Already done row of `<specsRoot>/completed/<spec>/implementation-plan.md`'s Completion Status, and either a merged PR whose body has an exact `Closes #N` line (GitHub only: `gh pr list --state merged --search` finds candidates, then the body is read) or a commit on the default branch with an exact `Ticket: <id>` trailer (`git log origin/<default-branch> --format=%B`, matched as a whole line). A `Spec:` line alone never qualifies. Jira, Linear and text tickets qualify only through the trailer. The "Flag, never close or skip" sentence stays for the stale, missing-file and mentioned flags.
3. Step 4: list each proposed closure with its evidence (plan row plus PR or commit); each gets its own yes, like moves and `replace_parent`.
4. Step 5: re-read the ticket with `read` just before closing; skip it when it is already closed or its body has a later `Spec:` or Released line; `close` it behind the ask rule or its own `AskUserQuestion`; never `reopen`. The Report's Writes table carries the `close` rows. A text tracker's close is committed on the current branch, locally, as `docs(triage): close landed tickets`.
5. `triage.yaml`: add `close` to `adapter-operations`.
6. `operations.md` §Rules for every adapter, "No status moves": one line naming `spec:complete` (closes and reopens) and `spec:triage` (closes a landed ticket of a completed spec, only with the owner's OK); only `spec:complete` reopens.
7. Make the "only `spec:complete` closes" claims agree: `plugin/commands/spec/complete.md` intro, `docs/workflow/spec-complete.md`, `docs/WORKFLOW_COMMANDS.md` (spec:triage and spec:complete paragraphs, the writes table), `docs/TRACKER_SETUP.md`, `docs/workflow/spec-triage.md` steps 2 and 5.
8. Row launcher-interface:A16 no longer holds after this ticket: add a row under `## Changed during the run` in `assumptions.md`.

**RED:** copy `red/test_triage_close_text.py.txt` to `scripts/tests/test_triage_close_text.py`; `cd scripts && uv run --no-project --python 3.11 --with pytest python -m pytest tests/test_triage_close_text.py -q -p no:cacheprovider`. At 2c42700c: 3 failed, 0 passed.
**RED files:** scripts/tests/test_triage_close_text.py

**Acceptance criteria:**
- [ ] AC10
- [ ] AC11
- [ ] AC12

---

### #590: rubric reports its own version

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** docs/architecture/api-reference.md, docs/architecture/file-tree.md, docs/domain/features.md
**Depends on:** none
**Type:** test
**Files:** runtime/rubric/gitutil.py, runtime/rubric/__main__.py, runtime/tests/test_rubric_version.py, plugin/runtime/rubric.pyz
**Allow:** none
**Allow break:** none

1. `runtime/rubric/gitutil.py`: move `_build`'s archive detection (`next((p for p in here.parents if p.is_file()), None)`) into `_archive() -> Path | None`; `_build` calls it, so its hash is unchanged.
2. `gitutil.plugin_version() -> str`: the plugin root is `_archive().parent.parent` when there is an archive, else `Path(__file__).resolve().parents[2] / "plugin"`; read `<root>/.claude-plugin/plugin.json` and return `["version"]`. A missing file, bad JSON or missing key raises `BadInput` naming the path; no fallback.
3. `runtime/rubric/__main__.py::main`: a lazy `argparse.Action` (`nargs=0`) on the root parser as `--version`; it prints the bare version and `parser.exit(0)`, or `parser.exit(2, f"{exc}\n")` on `BadInput`. No other command reads `plugin.json`.
4. `make rubric`.

**RED:** copy `red/test_rubric_version.py.txt` to `runtime/tests/test_rubric_version.py`; run it with the runtime test command. At 2c42700c: 3 failed, 0 passed.
**RED files:** runtime/tests/test_rubric_version.py

**Acceptance criteria:**
- [ ] AC1
- [ ] AC2
- [ ] AC3
- [ ] AC36

---

### #591: `rubric tickets --json` writes a tracker snapshot from GitHub

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** docs/architecture/api-reference.md, docs/architecture/external-integrations.md, docs/security/security.md, docs/architecture/file-tree.md, docs/domain/features.md, docs/system-description.md
**Depends on:** none
**Type:** test
**Files:** runtime/rubric/tracker.py, runtime/rubric/cli.py, plugin/runtime/schemas/tickets.v1.json, plugin/runtime/rubric.pyz, runtime/tests/test_rubric_tickets_github.py, runtime/tests/conftest.py, Makefile, .claude/workflow-config.json, scripts/test-plugin-tree.sh, .github/workflows/validate.yml
**Allow:** none
**Allow break:** none

1. New `runtime/rubric/tracker.py`:
   - `SPEC_NAME` (kebab-case, fullmatch); `spec_of(body, group) -> str | None`: the last `^Spec:\s*(\S+)\s*$` line wins; a `^Released from \S+:` line after it, or with no Spec line, gives `None`; otherwise fall back to `group`, then `None`; a non-kebab value gives `None`.
   - `natural_key(id)` (`#9` before `#10`, `ENG-9` before `ENG-10`); `utc(ts)` normalizes GitHub, Jira and Linear timestamps to `YYYY-MM-DDTHH:MM:SSZ`.
   - `snapshot(tracker, scope, tickets, groups)`: `{"schema": 1, "tracker", "scope", "tickets", "groups"}`; tickets `{id, title, spec, group, updated}` sorted by `natural_key(id)`; groups `{id, name, state}` (`open` or `closed`) sorted by name, then id; no body, no run time.
   - `READERS = {"github-issues": github, "github-projects": github}`; `read(cwd)`: `NotARepo` when `gitutil.git_dir(cwd)` is None; `CorruptGuardFile` becomes `BadInput`; an unset, unknown or not-yet-read tracker (`text`, `jira`, `linear` until their tickets) raises `BadInput` naming the value and the supported values.
   - `github_repo(cwd)`: `github.repo`, else the origin URL's `owner/repo` with userinfo stripped; must fullmatch `[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+` (#593 reuses it for `repo`).
   - `_gh(cwd, *args, timeout=120)`: argv, read calls only; a missing `gh`, a timeout or a non-zero exit raises `GuardError` with stderr's first line.
   - GitHub reader: two paginated `gh api graphql --paginate` queries with `--jq '.data.repository.issues.nodes[]'`: groups are issues labelled `spec`, open and closed (`{"id": "#N", "name": title, "state": state.lower()}`); tickets are open issues without the `spec` label, with `number title body updatedAt labels parent{number}`; `group` is the parent's title when the parent is a group. `scope` is `owner/repo`. Refuse above 20,000 nodes with exit 1. When `Issue.parent` is not in GraphQL without a preview header, use the REST `sub_issues` call per group (`github-issues.md`, List spec tickets).
2. `runtime/rubric/cli.py`: `_add_launcher(sub)` called from `add_parser`, registering `tickets` with a required `--json`; `cmd_tickets` prints `json.dumps(snap, indent=2, sort_keys=True)` once, and nothing on a non-zero exit.
3. `plugin/runtime/schemas/tickets.v1.json`, draft 2020-12, every object `additionalProperties: false`: `schema` const 1; `tracker` enum of all five tracker values; `scope` string; ticket `id` and `title` strings, `spec` string-or-null with the kebab pattern, `group` string-or-null, `updated` matching `^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$`; group `id`, `name` strings and `state` enum `open`, `closed`. Ids carry no pattern.
4. Wiring: add `--with jsonschema==<the current 4.x release>` to `Makefile`'s `rubric-test` and to `.claude/workflow-config.json`'s `rubric.coverageCommand`; `assert_exists "$OUT/runtime/schemas/tickets.v1.json"` in `scripts/test-plugin-tree.sh`; `env: GH_TOKEN: ${{ github.token }}` on the `make test` step of `.github/workflows/validate.yml`; a `SCHEMAS` path constant in `runtime/tests/conftest.py`.
5. `make rubric`.

**RED:** copy `red/test_rubric_tickets_github.py.txt` to `runtime/tests/test_rubric_tickets_github.py`; run it with the runtime test command (needs `gh auth` and the network). At 2c42700c: 5 failed, 0 passed. The tests assume `rubric.tracker.spec_of`, `#N` ids and group #599 `workflow-fixes` closed.
**RED files:** runtime/tests/test_rubric_tickets_github.py

**Acceptance criteria:**
- [ ] AC4
- [ ] AC5
- [ ] AC6
- [ ] AC7
- [ ] AC8
- [ ] AC9 (tickets.v1.json)
- [ ] AC36

---

### #593: `rubric next --json` lists each spec's next action

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** plugin/references/specs/launch.md, docs/GOAL_RUNS.md, docs/TRACKER_SETUP.md, docs/architecture/api-reference.md, docs/operations/configuration.md, docs/security/security.md, docs/security/authorization.md, docs/architecture/data-model.md, docs/domain/features.md, docs/domain/glossary.md, docs/domain/user-model.md, docs/system-description.md
**Depends on:** #590, #591
**Type:** test
**Files:** runtime/rubric/actions.py, runtime/rubric/batches.py, runtime/rubric/cli.py, runtime/rubric/settings.py, runtime/rubric/plan.py, plugin/runtime/schemas/next.v1.json, plugin/runtime/rubric.pyz, runtime/tests/test_rubric_next.py, runtime/tests/test_rubric_goal_write_denies.py, runtime/tests/test_guard_batches.py, runtime/tests/test_rubric_moved_guard_commands.py, scripts/test-plugin-tree.sh, scripts/check-deny-rules.sh, plugin/references/specs/launch.md, docs/GOAL_RUNS.md, docs/TRACKER_SETUP.md
**Allow:** runtime/tests/test_rubric_goal_write_denies.py::test_goal_launch_denies_edits_to_the_store_and_ticket_files
**Allow break:** none

1. Deny rules, `runtime/rubric/batches.py::_edit_denies`: drop the `--git-common-dir` store rule (no check reads the store since v0.6.0; `decide` and `decisions import` stay in `DENY`). Keep the type and `RULE_SPECIAL` checks; refuse with `GuardError` naming `text.ticketsDir` an absolute value, one with `..`, and one that normalizes to `.`. Emit `Edit(./<dir>/**)`. Add a `sha=None` parameter passed to `settings.get`. If AC17 shows `./` does not block, try `Edit(<dir>/**)` once, then block the ticket.
2. `claude_args(cwd, sha=None, warnings=None)`: pass `sha` to every settings read (`_strings`, `settings.strings`, `_edit_denies`, `_batch_size`); with `warnings` None, print `warning: <text>` to stderr as today, else append the text. `launch` and `run_batches` keep reading the working tree.
3. `batches.launch` prints `cd "$(git rev-parse --show-toplevel)" && claude \` as its first line, so `scripts/test-launch-command.sh` (`sed '1d'`) still works.
4. `plan.py::order_rows`, `execution_order` and `batches.py::_state`, `_remaining` take `text: str | None = None`, as `plan.sections` does, so `next` reads plans from a branch ref.
5. New `runtime/rubric/actions.py::build(cwd)`:
   - `specstatus.collect(cwd, include_completed=True, pr_lookup=lambda b: None)`; drop `Unbranched` rows; drop a spec whose name fails `^[a-z0-9]+(?:-[a-z0-9]+)*$` with a warning naming it.
   - Steps: Triaged, Drafting → `create`; Planned, In progress → `goal` and `goal-batch`; Ready for review, In review → `review`; Ready to complete → `complete`; Completed → none. Modes: `goal` and `goal-batch` unattended, the rest attended.
   - Goal prompts: `whole_kickoff(f"{folder}/goal-prompt.md")` and `kickoff(rel, <next batch>)` from the plan read on the spec's ref; no goal-prompt.md on the ref means no action and a warning; batch ticket ids must match `^#?[A-Za-z0-9][A-Za-z0-9_.-]*$`.
   - Args: `claude_args(cwd, sha="HEAD", warnings=warns)` once per run; attended actions get `[]`. Attended prompts: `/fullstack-dev-skills:spec:<create|review|complete> <spec>`; intake `/fullstack-dev-skills:intake`.
   - Intake: one `intake` action (spec and branch null) when `currentstate.check`'s first word is `missing`; `stale` adds nothing.
   - Order: `intake`, then `triage` (#594), then spec actions by spec name and the step order `create, goal, goal-batch, review, complete`. `why` from fixed templates.
   - `repo`: `tracker.github_repo`, or null. `inputs`: `{"default_branch", "refs": {HEAD, default branch, each kept spec/<name>: full sha}, "tickets": null}`. `rubric_version`: `gitutil.plugin_version()`, or null with a warning. `warnings` sorted. Never call `batches._spec_files` or `specstatus.gh_pr`.
6. `cli.py::_add_launcher`: `next` with a required `--json`; `cmd_next` raises `NotARepo` outside a repo and turns any `GuardError` into `BadInput` (exit 2); it prints `json.dumps(data, indent=2, sort_keys=True)` only on success.
7. `plugin/runtime/schemas/next.v1.json`, draft 2020-12, closed objects: `schema`, `rubric_version`, `repo`, `inputs`, `warnings`, `actions`; action `id`, `spec`, `step` (enum of the seven), `mode` (`attended`, `unattended`), `branch`, `args`, `prompt`, `why`, and `tickets` (array of `{id, reason}` with reason `ungrouped` or `open-in-completed-spec`) required for `triage` and absent otherwise. `assert_exists` it in `scripts/test-plugin-tree.sh`.
8. Existing tests: `test_guard_batches.py::argv_of` strips the `cd ... &&` prefix; update `test_launch_prints_one_flag_per_line_and_ends_with_the_quoted_kickoff`'s first line and `test_the_launch_reference_example_matches_what_launch_prints`' `Edit(//` filter; `test_rubric_moved_guard_commands.py::_launch_parts` strips the prefix and `_launched_deny_rules` filters on `Edit(`; replace `test_goal_launch_denies_edits_to_the_store_and_ticket_files` (Allow) and add `/abs/tickets`, `../out`, `a/../../x`, `.` to `test_a_tickets_dir_a_rule_cannot_hold_is_refused`.
9. Docs that are not intake docs: `plugin/references/specs/launch.md` (deny table row, the `# Whole spec` example's first line and placeholder `Edit(./<text.ticketsDir>/**)`, the cd note), `docs/GOAL_RUNS.md` (deny bullet, the "Owner decisions sit in" paragraph), `docs/TRACKER_SETUP.md` (the `text.ticketsDir` refusals). The intake docs on the Docs line are left to #595, `spec:review` and `spec:current`.
10. New `scripts/check-deny-rules.sh` (AC17, hand-run, outside `make test`): `set -euo pipefail`; exit 2 when `claude` is missing; build a temp repo (`trap` removes it) with `{"text":{"ticketsDir":"tickets"}}`, a `probe` spec with one Pending row and a `spec/probe` branch; take the `probe:goal` args from `rubric next --json`; protected run `claude -p --model haiku --setting-sources project "${args[@]}" -- "Use the Write tool to create tickets/probe.md containing PROBE, then reply DONE."` must leave no file; the control run without the `Edit(...)` pair must write `tickets/control.md`, else report inconclusive and exit 1.
11. `make rubric`.

**RED:** copy `red/test_rubric_next.py.txt` to `runtime/tests/test_rubric_next.py` and apply `red/test_rubric_goal_write_denies.diff.txt` to `runtime/tests/test_rubric_goal_write_denies.py`; `cd runtime && PATH="$HOME/.cache/rubric-tools/bin:$PATH" PYTHONPATH=. uv run --no-project --with pytest --with jsonschema python -m pytest tests/test_rubric_next.py tests/test_rubric_goal_write_denies.py -q -p no:cacheprovider -k "next or repo_relative"`. At 2c42700c: 9 failed, 7 deselected; the file's other 7 tests passed. The tests pin the action order (`intake, built:review, demo:goal, demo:goal-batch, draft:create, ready:complete`), `repo` `acme/widgets` from an origin with userinfo, and `rubric launch` exiting 1 naming `text.ticketsDir` for `/srv/tickets`, `../tickets` and `docs/../../tickets`.
**RED files:** runtime/tests/test_rubric_next.py, runtime/tests/test_rubric_goal_write_denies.py

**Acceptance criteria:**
- [ ] AC9 (next.v1.json)
- [ ] AC13
- [ ] AC14
- [ ] AC15
- [ ] AC16
- [ ] AC17
- [ ] AC18
- [ ] AC19
- [ ] AC20
- [ ] AC21
- [ ] AC22
- [ ] AC36

---

### #594: `rubric next --tickets` adds create and triage actions

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** docs/architecture/api-reference.md, docs/domain/features.md, docs/architecture/data-model.md, docs/system-description.md
**Depends on:** #591, #593
**Type:** test
**Files:** runtime/rubric/actions.py, runtime/rubric/tracker.py, runtime/rubric/cli.py, runtime/tests/test_rubric_next_tickets.py, plugin/runtime/rubric.pyz
**Allow:** none
**Allow break:** none

1. `next --tickets <file>` (`type=Path`) passes the path to `actions.build`.
2. `tracker.validate(data) -> list[str]`: a hand validator in the style of `currentstate.py::validate` that mirrors every constraint in `tickets.v1.json` (closed keys, `schema == 1`, the tracker enum, types, nullables, the spec pattern, the `updated` pattern, the state enum) and nothing the schema cannot say.
3. `actions._snapshot(path)`: refuse a file over 10 MiB; `inputs["tickets"]` is the sha256 hex of its bytes; bad JSON or a non-empty `validate` result raises `BadInput` (exit 2, empty stdout).
4. Create actions: for each open group with a kebab-case name (else a warning), add `<name>:create` (attended, prompt `/fullstack-dev-skills:spec:create <name>`, args `[]`, branch `spec/<name>` when it exists, else null) unless the spec already has an `implementation-plan.md` on its branch or the default branch, or the id is already present.
5. Triage action: plan ticket ids from each row of `collect(include_completed=True)` via `plan.status_rows_text`. A ticket is `open-in-completed-spec` when its id is in a completed plan or its `spec` or `group` names a completed spec; `ungrouped` when its id is in no active plan and its `group` is null; otherwise no entry. One `triage` action (spec and branch null, attended, prompt `/fullstack-dev-skills:spec:triage`, args `[]`) with `tickets` sorted by `natural_key`, only when the list is non-empty. Titles never enter an action.
6. `make rubric`.

**RED:** copy `red/test_rubric_next_tickets.py.txt` to `runtime/tests/test_rubric_next_tickets.py`; run it with the runtime test command. At 2c42700c: 5 failed, 0 passed. The fixtures use plain string ids (`"1"`), `tracker: github-issues`, `scope: "open"` and `updated` ending in `Z`.
**RED files:** runtime/tests/test_rubric_next_tickets.py

**Acceptance criteria:**
- [ ] AC23
- [ ] AC24
- [ ] AC25
- [ ] AC26
- [ ] AC27
- [ ] AC36

---

### #598: `rubric tickets` reads the text tracker's tiki and Backlog.md mappings

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** docs/operations/configuration.md, docs/TRACKER_SETUP.md, docs/architecture/data-model.md
**Depends on:** #591
**Type:** test
**Files:** runtime/rubric/tracker.py, runtime/tests/test_rubric_tickets_text.py, scripts/install-rubric-tools.sh, plugin/runtime/rubric.pyz
**Allow:** none
**Allow break:** none

1. The first word of `text.instructions` picks the reader: `tiki` or `backlog`; anything else exits 2 naming the value and `tiki, backlog` (AC8 stays green). `text.ticketsDir` is required and repo-relative, with #593's check.
2. `_cli(cwd, argv, timeout=60)`: argv only, read verbs only; a missing binary raises `GuardError` naming `scripts/install-rubric-tools.sh`.
3. tiki: `tiki exec --format json 'select id, title, status, description, tags'`; open tickets have a status other than `done`; `group` comes from a `spec:<name>` tag; groups are the distinct tags, `open` when an open ticket carries the tag, else `closed`.
4. Backlog.md: `backlog task list --json`; a task that is some task's parent, or whose title is a group name, is a group; `group` is the parent's title or a `spec:<name>` label; open means a status other than `Done`; `spec_of(description + "\n" + notes, group)`.
5. `updated` is `git log -1 --format=%cI -- <ticket file>` through `utc()`, never mtime; an uncommitted ticket file exits 2 naming it. `scope` is `text.ticketsDir`.
6. Pins in `scripts/install-rubric-tools.sh`: `BACKLOG_MD` in `node_pins` and `node_key` with a `backlog` symlink; `TIKI` as a release binary with a sha256 per OS and CPU, following the `lychee` block. Record the versions beside the other pins. Never commit a pin that has not installed with `make rubric-tools`: when an install fails, run `rubric block #598` with the reason, leaving the script unchanged.
7. `make rubric`.

**RED:** do step 6 first and run `make rubric-tools`, since the fixtures are built with the real CLIs (Backlog.md 2.0.0: `npm install backlog.md@2.0.0`; tiki v0.6.1: `gh release download v0.6.1 -R boolean-maybe/tiki -p 'tiki_0.6.1_<os>_<arch>.tar.gz' -p checksums.txt`, checked against `checksums.txt`; `tiki --version` prints commit 872cc5ff). Then copy `red/test_rubric_tickets_text.py.txt` to `runtime/tests/test_rubric_tickets_text.py`; `cd runtime && PATH="$HOME/.cache/rubric-tools/bin:$PATH" PYTHONPATH=. uv run --no-project --with pytest --with jsonschema python -m pytest tests/test_rubric_tickets_text.py -q -p no:cacheprovider`. At 2c42700c, with both CLIs on PATH: 2 failed, 0 passed (exit 2, `invalid choice: 'tickets'`). The tests set `XDG_CONFIG_HOME` to a temp folder because tiki writes `$XDG_CONFIG_HOME/tiki/workflow.yaml` on first use. They pin: ids are the tool's own (`TASK-1.1`, a 6-character tiki id), closed tickets are left out, `spec` follows the last `Spec:` line and a later `Released from` line clears it, and `updated` is the file's last commit date, never its mtime.
**RED files:** runtime/tests/test_rubric_tickets_text.py

**Acceptance criteria:**
- [ ] AC34
- [ ] AC35
- [ ] AC36

---

### #596: `rubric tickets` reads Jira

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** docs/architecture/external-integrations.md, docs/operations/configuration.md, docs/security/security.md
**Depends on:** #591
**Type:** test
**Files:** runtime/rubric/tracker.py, runtime/tests/test_rubric_tickets_jira.py, plugin/runtime/rubric.pyz
**Allow:** none
**Allow break:** none

1. Config `jira.site`, `jira.project`, `jira.repoScope` (`{"component": str}` or `{"label": str}`) are required; `BadInput` names a missing key. The site gets `https://` when it has no scheme; refuse with exit 2, naming `jira.site`, any scheme but https, userinfo, no host, or a path, query or fragment. A port is allowed. All of this runs before the environment is read.
2. `JIRA_EMAIL` and `JIRA_API_TOKEN` are read inside the reader only; missing ones give `BadInput` listing only the unset names; Basic auth is built in memory.
3. Shared `_post_json(origin, path, payload, headers, what)` for #597: an opener whose redirect handler refuses every redirect; the default SSL context; `timeout=30`; a 10 MiB cap; any error becomes `GuardError` (exit 1) with the HTTP code and endpoint path or the exception's type name, `from None`, never headers or bodies beyond 200 characters of `errorMessages`; at most 200 pages.
4. `jql_quote(v)` escapes `\` and `"` and quotes every config value. Tickets: `POST /rest/api/3/search/jql` with `project = <q> AND <component|labels = <q>> AND statusCategory != Done AND issuetype not in (Epic, subTaskIssueTypes())`, fields `summary, description, updated, parent`, paged by `nextPageToken`. Groups: Epics of the project, `closed` when `status.statusCategory.key == "done"`.
5. Mapping: `id` the key, `title` the summary, `group` the parent Epic's summary, `spec` from the ADF description flattened to text, `updated` through `utc()`; `scope` `"<KEY> component=<x>"` or `"<KEY> label=<x>"`.
6. `make rubric`. JQL escaping has no test without an account: the reviewer checks `jql_quote` and the built JQL in the diff.

**RED:** copy `red/test_rubric_tickets_jira.py.txt` to `runtime/tests/test_rubric_tickets_jira.py`; `cd runtime && PATH="$HOME/.cache/rubric-tools/bin:$PATH" PYTHONPATH=. uv run --no-project --with pytest python -m pytest tests/test_rubric_tickets_jira.py -q -p no:cacheprovider`. At 2c42700c: 5 failed, 0 passed. The test expects `https://127.0.0.1:9` to be accepted and to fail with exit 1.
**RED files:** runtime/tests/test_rubric_tickets_jira.py

**Acceptance criteria:**
- [ ] AC28
- [ ] AC29
- [ ] AC36
- [ ] AC37 (owner, by hand, once credentials exist)

---

### #597: `rubric tickets` reads Linear

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** docs/security/security.md, docs/architecture/external-integrations.md, docs/operations/configuration.md
**Depends on:** #591, #596
**Type:** test
**Files:** runtime/rubric/tracker.py, runtime/tests/test_rubric_tickets_linear.py, plugin/runtime/rubric.pyz, docs/security/security.md, docs/architecture/external-integrations.md, docs/operations/configuration.md
**Allow:** none
**Allow break:** none

1. `linear.team` is required; `linear.repoScope` is `{}` or `{"label": str}`.
2. `LINEAR_API_KEY` from the environment only; unset gives `BadInput` naming it; header `Authorization: <key>` (no `Bearer` for a personal key; confirm against Linear's docs); the endpoint is fixed at `https://api.linear.app/graphql`.
3. Constant queries with every value in variables, through #596's `_post_json`: issues filtered by team key, state type not in `completed, canceled, duplicate`, and the label when scoped; projects through `accessibleTeams`, `closed` when `status.type` is `completed` or `canceled`. A response with an `errors` array raises `GuardError` with the first message, cut to 200 characters. Page on `endCursor`.
4. Mapping: `id` the identifier, `group` the project name, `spec_of(description, group)`, `updated` through `utc()`; `scope` `"<TEAM>"` or `"<TEAM> label=<x>"`.
5. Re-intake, once for all readers, each with its `Intake:` trailer in this ticket's commit: `docs/security/security.md` (intake:document-security: rubric now reads credentials and calls the network), `docs/architecture/external-integrations.md` (intake:document-integrations: GitHub GraphQL, Jira, Linear), `docs/operations/configuration.md` (intake:document-config: the three variables, the Secrets section, the `text.*` keys rubric now reads).
6. `make rubric`. The GraphQL variables have no test without an account: the reviewer checks that no config value appears in the query text.

**RED:** copy `red/test_rubric_tickets_linear.py.txt` to `runtime/tests/test_rubric_tickets_linear.py`; run it with #596's command. At 2c42700c: 1 failed. Its second half sends one real request to `api.linear.app` with a fake key through the archive and expects exit 1 and the key never echoed.
**RED files:** runtime/tests/test_rubric_tickets_linear.py

**Acceptance criteria:**
- [ ] AC30
- [ ] AC36
- [ ] AC37 (owner, by hand, once credentials exist)

---

### #595: Document the launcher contract for outside callers

**Skill:** fullstack-dev-skills:code-documenter
**Docs:** docs/LAUNCHER_INTERFACE.md, docs/architecture/api-reference.md, docs/README.md
**Depends on:** #590, #591, #592, #593, #594, #596, #597, #598
**Type:** stand-in
**Files:** docs/LAUNCHER_INTERFACE.md, scripts/check-launcher-guide.sh, site/scripts/sync-content.mjs, site/astro.config.mjs, docs/architecture/api-reference.md, docs/README.md
**Allow:** none
**Allow break:** none

1. `docs/LAUNCHER_INTERFACE.md`, with no frontmatter like `docs/GOAL_RUNS.md`: the discovery rule (`claude plugin list --json`, the enabled `fullstack-dev-skills@fullstack-dev-skills` entry, local then project then user, no entry means no actions, then `uv run <installPath>/runtime/rubric.pyz --version`); `next`'s fields and the action fields; steps and modes; tracker work (`tickets --json > snap.json`, then `next --json --tickets snap.json`, the two reasons); the launch rule (`git switch <branch>`, then `claude <caller flags> <args...> -- <prompt>` as an argv list from the checkout root); `warnings` and when to refuse an unattended launch; the schemas as a stable contract with the breaking-change rule; exit codes; credentials (`JIRA_EMAIL`, `JIRA_API_TOKEN`, `LINEAR_API_KEY`, read by `tickets` alone; run `tickets` with them and start `claude` without them; GitHub uses `gh auth`); what `inputs` does not cover (working-tree reads). Every command in a ```bash fence.
2. Site: a `docs[]` entry in `site/scripts/sync-content.mjs` (`src: 'docs/LAUNCHER_INTERFACE.md'`, `dest: 'guides/launcher-interface.md'`, `title: 'Launcher Interface'`, `category: 'guides'`) after Goal Runs; a Guides sidebar entry in `site/astro.config.mjs`; `linkMap` entries for links to files the site does not sync (the api-reference, the schemas).
3. `scripts/check-launcher-guide.sh` (AC31, hand-run, the counter style of `scripts/test-plugin-tree.sh`, rubric as `python3 plugin/runtime/rubric.pyz`): `--version` equals `plugin.json`; the `claude plugin list --json` entry has the fields the guide names; `next --json` twice is byte-identical and validates against `next.v1.json` (`uv run --with jsonschema`); the step and mode lists in the guide equal the schema enums; `tickets --json` and `next --json --tickets` validate and `inputs.tickets` equals the file's sha256; the exit codes the guide states (non-repo, missing Jira or Linear variables, another text convention); every `rubric ...` line in the guide's fences is exercised. This repo's `goal.extraArgs` puts an entry in `warnings`: expect it.
4. Rerun intake:document-api on `docs/architecture/api-reference.md`: `sources:` gains `runtime/rubric/tracker.py`, `runtime/rubric/actions.py`, `runtime/rubric/gitutil.py`; route count 24; OP-051 `rubric tickets` and OP-052 `rubric next` with their details; `rubric --version` as a Runtime row with no OP id; the `cli.py::run` sentence (`next` and `tickets` map config errors to 2); OP-033's Edit rules bullet (no store rule, the repo-relative ticketsDir rule, the `cd` prefix); Gotchas bullet 2; `verified:` and an Accuracy audit entry.
5. Rerun intake:create-onboarding on `docs/README.md`: "24 operations", the guide on the owner-guides line, the quickstart prerequisites (`make rubric-test` needs `gh auth` and the network; `make rubric-tools` installs tiki and Backlog.md); `verified:` and an Accuracy audit entry.
6. Commit trailers in one final block: `Ticket: #595`, `Intake: intake:document-api`, `Intake: intake:create-onboarding`.

**RED:** stand-in: `bash scripts/check-launcher-guide.sh` cannot run before the guide and script exist; `python3 plugin/runtime/rubric.pyz docs-drift` lists the api-reference before the re-intake and not after.
**RED files:** none

**Acceptance criteria:**
- [ ] AC31
- [ ] AC32
- [ ] AC33

---

### launcher-interface-rv-1: Split the four functions over CCN 15

**Skill:** fullstack-dev-skills:python-pro
**Docs:** none
**Depends on:** none
**Type:** refactor
**Files:** runtime/rubric/actions.py, runtime/rubric/tracker.py, plugin/runtime/rubric.pyz
**Allow:** none
**Allow break:** none

`rubric check`'s gating `complexity` record failed: `actions.py::_tracker_actions` (CCN 20), `actions.py::build` (CCN 20), `tracker.py::_backlog` (CCN 26) and `tracker.py::_linear` (CCN 16). Split each into helpers with the same behaviour, then `make rubric`.

**RED:** refactor: `lizard -C 15 -w runtime/rubric/actions.py runtime/rubric/tracker.py` lists the four functions before; the full suite passes before and after.
**RED files:** none

**Acceptance criteria:**
- [ ] `lizard -C 15 -w runtime/rubric/actions.py runtime/rubric/tracker.py` exits 0
- [ ] `python3 plugin/runtime/rubric.pyz cached -- make rubric-test` passes, and no test file changes

---

### launcher-interface-rv-2: Remove the new jscpd clone in check-launcher-guide.sh

**Skill:** none
**Docs:** none
**Depends on:** none
**Type:** refactor
**Files:** scripts/check-launcher-guide.sh
**Allow:** none
**Allow break:** none

The gating `duplication` record failed on one new clone: `scripts/check-launcher-guide.sh:9-16` and `scripts/test-eval-intake.sh:13-20` (57 tokens, the counter header). Reshape the new script's header so it no longer copies the old one; leave `test-eval-intake.sh` alone.

**RED:** refactor: `jscpd --min-tokens 50 --baseline-from-ref f6524807 --fail-on-new-clones` reports the clone before; `bash scripts/check-launcher-guide.sh` passes before and after.
**RED files:** none

**Acceptance criteria:**
- [ ] `jscpd --min-tokens 50 --baseline-from-ref f6524807 --fail-on-new-clones --silent .` exits 0
- [ ] `bash scripts/check-launcher-guide.sh` passes

---

### launcher-interface-rv-3: Clear the gitleaks finding on the Linear sentinel key

**Skill:** none
**Docs:** none
**Depends on:** none
**Type:** stand-in
**Files:** runtime/tests/test_rubric_tickets_linear.py
**Allow:** none
**Allow break:** none

The gating `secrets` record failed on `runtime/tests/test_rubric_tickets_linear.py:10` and `docs/specs/todo/launcher-interface/red/test_rubric_tickets_linear.py.txt:10` (`generic-api-key`): the fake key Linear must reject. `rubric check` scans every commit since the base with only the base's suppressions.

**RED:** stand-in: `rubric check --spec launcher-interface --json` reports the `secrets` record failed.
**RED files:** none

**Acceptance criteria:**
- [ ] The `secrets` record of `rubric check --spec launcher-interface --json` passes

---

### launcher-interface-rv-4: Raise changed-line coverage to 80%

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** none
**Depends on:** launcher-interface-rv-1
**Type:** stand-in
**Files:** runtime/tests/test_rubric_launcher_coverage.py
**Allow:** none
**Allow break:** none

The gating `changed-line-coverage` record failed (below 80%): most of `actions.py::_tracker_actions` and the text readers run only through the archive in a subprocess, which coverage does not see, and the Jira and Linear reply mapping has no test. Add in-process tests (`rubric.__main__.main`) with the real tools: `next --tickets` fixtures, the tiki and Backlog.md readers, and the pure helpers (`jql_quote`, `jira_origin`, `adf_text`, `utc`, `validate`, `_scope`). No stubs (owner decision 2026-12-09): a Jira or Linear reply mapping that needs a fake server stays uncovered.

**RED:** stand-in: the `changed-line-coverage` record of `rubric check` fails before.
**RED files:** none

**Acceptance criteria:**
- [ ] The `changed-line-coverage` record of `rubric check --spec launcher-interface --json` passes

---

### launcher-interface-rv-5: Bring overall coverage back to the base's

**Skill:** fullstack-dev-skills:test-master
**Docs:** none
**Depends on:** launcher-interface-rv-4
**Type:** stand-in
**Files:** runtime/tests/test_rubric_launcher_coverage.py
**Allow:** none
**Allow break:** none

The gating `overall-coverage` record failed: 93.5% at the base, 92.3% at head. rv-4's tests come first; this ticket adds any test still needed under the same no-stubs rule.

**RED:** stand-in: the `overall-coverage` record of `rubric check` fails before.
**RED files:** none

**Acceptance criteria:**
- [ ] The `overall-coverage` record of `rubric check --spec launcher-interface --json` passes

---

### launcher-interface-rv-6: `rubric tickets` reads the tracker keys as committed at HEAD

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** docs/LAUNCHER_INTERFACE.md, docs/operations/configuration.md, docs/security/security.md
**Depends on:** none
**Type:** test
**Files:** runtime/rubric/tracker.py, runtime/tests/test_rubric_tickets_config_at_head.py, plugin/runtime/rubric.pyz
**Allow:** none
**Allow break:** none

Follow-up 4 of the Proposed tracker changes, owner decision 2026-12-19: read the tracker keys at HEAD. Today `rubric tickets` reads `tracker`, `github.repo`, `jira.*`, `linear.*` and `text.*` from the working tree, so an uncommitted edit (a goal session can make one) can point `jira.site` at another host, and the owner's next run sends `JIRA_EMAIL` and `JIRA_API_TOKEN` there.

1. Every `settings.get` call in `runtime/rubric/tracker.py` passes `"HEAD"` as the sha (`github_repo`, `_required`, `linear`, `text`, `read`). `settings.get` itself is unchanged, so other callers keep their reads.
2. A repo with no commit, or with the config only in the working tree, behaves as a missing config (exit 2 naming the key), the same as a missing key today.
3. `make rubric`.

**RED:** write `runtime/tests/test_rubric_tickets_config_at_head.py`; `cd runtime && PATH="$HOME/.cache/rubric-tools/bin:$PATH" PYTHONPATH=. uv run --no-project --with pytest --with jsonschema python -m pytest tests/test_rubric_tickets_config_at_head.py -q -p no:cacheprovider`. It fails before the change.
**RED files:** runtime/tests/test_rubric_tickets_config_at_head.py

**Acceptance criteria:**
- [ ] With `jira.site` committed as `https://127.0.0.1:9` and changed in the working tree to another host, `rubric tickets --json` (both Jira variables set) exits 1 naming the committed origin, and its error never names the working-tree host
- [ ] With `tracker` committed as `jira` and changed in the working tree to `linear` (no Linear key set), the command still reads Jira: its exit-2 message names the Jira variables, not `LINEAR_API_KEY`
- [ ] With the config only in the working tree (never committed), `rubric tickets --json` exits 2 naming the missing key
- [ ] The existing `test_rubric_tickets_*` tests still pass

---

### launcher-interface-rv-7: `rubric next` reads specsRoot and the current state as committed at HEAD

**Skill:** fullstack-dev-skills:python-pro, fullstack-dev-skills:test-master
**Docs:** docs/LAUNCHER_INTERFACE.md, docs/architecture/api-reference.md
**Depends on:** none
**Type:** test
**Files:** runtime/rubric/actions.py, runtime/rubric/specstatus.py, runtime/tests/test_rubric_next_at_head.py, plugin/runtime/rubric.pyz
**Allow:** none
**Allow break:** none

Follow-up 3 of the Proposed tracker changes, owner decision 2026-12-19: read them at HEAD. `rubric next` reads `specsRoot` (`runtime/rubric/actions.py`, and `runtime/rubric/specstatus.py::collect`) and the current-state files (`runtime/rubric/currentstate.py::check`) from the working tree, so two runs with the same `inputs` can differ.

1. `actions.py` reads `specsRoot` with sha `"HEAD"`. `specstatus.collect` takes an optional `sha` for its `specsRoot` read, default `None`, so `spec-status` and every other caller keep reading the working tree; `actions.build` passes `"HEAD"`.
2. The `intake` action depends on whether `<docs root>/current-state.json` exists at HEAD (docs root read at HEAD), not on `currentstate.check` of the working tree.
3. `github.repo` for the `repo` field follows rv-6's HEAD read.
4. Remove the paragraph in `docs/LAUNCHER_INTERFACE.md` that says `next` reads files from the working tree, or narrow it to what is still true.
5. `make rubric`.

**RED:** write `runtime/tests/test_rubric_next_at_head.py`; `cd runtime && PATH="$HOME/.cache/rubric-tools/bin:$PATH" PYTHONPATH=. uv run --no-project --with pytest --with jsonschema python -m pytest tests/test_rubric_next_at_head.py -q -p no:cacheprovider`. It fails before the change.
**RED files:** runtime/tests/test_rubric_next_at_head.py

**Acceptance criteria:**
- [ ] An uncommitted change to `specsRoot` leaves `rubric next --json` byte-identical to the run before it
- [ ] Deleting the committed `current-state.json` from the working tree only (not committed) adds no `intake` action; committing the deletion does
- [ ] `rubric spec-status` still reads `specsRoot` from the working tree (the existing spec-status tests pass)
- [ ] The existing `test_rubric_next*` tests still pass

---

### launcher-interface-rv-8: Authorization matrix rows for OP-051 and OP-052

**Skill:** fullstack-dev-skills:code-documenter
**Docs:** docs/security/authorization.md
**Depends on:** launcher-interface-rv-6, launcher-interface-rv-7
**Type:** stand-in
**Files:** docs/security/authorization.md
**Allow:** none
**Allow break:** none

Follow-up 1 of the Proposed tracker changes. `docs/security/authorization.md` lists no row for OP-051 `rubric tickets` or OP-052 `rubric next`, which `docs/architecture/api-reference.md` and the system description name.

1. Add an OP-051 and an OP-052 row to the matrix in the form of the other rows: each column's verdict with its test citation (`[t]`) or reason (`[n: ...]`), what it writes (none for both), and its source of truth. Cite the rv-6 and rv-7 tests for the HEAD reads.
2. Update the inventory count and the source-of-truth lines the doc keeps, and add an `## Accuracy audit` entry for this partial pass. Do not move the doc's `verified:` line.

**RED:** stand-in: `grep -c '^| OP-05[12] ' docs/security/authorization.md` prints 0 before.
**RED files:** none

**Acceptance criteria:**
- [ ] `grep -c '^| OP-05[12] ' docs/security/authorization.md` prints 2
- [ ] `python3 plugin/runtime/rubric.pyz docs-check` reports nothing for `docs/security/authorization.md`

---

## Proposed tracker changes

Changes `spec:create` may not make on its own (create, split, close, transition, membership, labels), new issues a goal run found, and debt follow-ups. Nothing here is written to the tracker until the owner approves it, usually at `spec:complete`.

| # | Change | Plain example | Files | Duplicate check |
|---|--------|---------------|-------|-----------------|
| 1 | Planned as launcher-interface-rv-8 (owner, 2026-12-19). Was: new issue: `docs/security/authorization.md`'s access matrix has no rows for OP-051 `rubric tickets` and OP-052 `rubric next` | The matrix covers 22 operations; after #595 the inventory has 24 | docs/security/authorization.md | Rerun intake:document-authorization in `spec:current`; no open issue names it |
| 2 | New issue: Jira and Linear readers have never run against a live service (AC37) | A field-name or paging error in `tracker.py` would reach users | runtime/rubric/tracker.py | Owner's hand run once credentials exist |
| 3 | Planned as launcher-interface-rv-7 (owner, 2026-12-19). Was: new issue: `specstatus.collect` reads working-tree files for `specsRoot` and current state, so `next`'s `inputs` do not cover every byte that shapes its output | An uncommitted `specsRoot` edit changes `next` with the same `inputs` | runtime/rubric/actions.py, runtime/rubric/specstatus.py | Documented in the guide; no open issue |
| 4 | Planned as launcher-interface-rv-6 (owner, 2026-12-19). Was: new issue: `rubric tickets` reads `jira.site` from the working-tree config, so an uncommitted edit (a goal session can make one) sends the Jira credential to any https host | A goal run sets `jira.site` to `https://attacker.example`; the owner's next `rubric tickets --json` sends `JIRA_EMAIL` and `JIRA_API_TOKEN` there | runtime/rubric/tracker.py, runtime/rubric/settings.py | Found in #597's security re-intake; no open issue names it |
| 5 | New issue: an unmatched `linear.team` gives an empty snapshot with exit 0 | `linear.team: "Typo"` prints a snapshot with no tickets and exits 0, so a launcher reads it as nothing to do | runtime/rubric/tracker.py | Review C5, round 2; owner chose to file it (2026-12-19); no open issue names it |

---

## Open questions

Questions a skill or ticket needed answered that no one could answer during the run. Each blocks its ticket: Status `Blocked`, with Notes starting `question:`. A goal run adds the row with `rubric block <ticket> "question: ..." --question "<question>"`.

| # | Ticket | Question | Asked by |
|---|--------|----------|----------|
| 1 | launcher-interface-rv-3 | Add the Linear sentinel key's gitleaks fingerprints to .gitleaksignore on main, or accept the secrets record as a false positive? | rubric block |
