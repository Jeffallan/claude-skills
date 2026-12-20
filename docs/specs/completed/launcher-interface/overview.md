# Launcher interface

**Spec:** launcher-interface
**Discovery:** launcher-interface
**After:** workflow-fixes
**Feature areas:** runtime, launcher contract, tracker adapters, spec workflow
**Status:** Approved 2026-12-19
**Branch:** spec/launcher-interface, base main at f652480
**Created:** 2026-12-19

---

## Readiness

Every ticket the tracker groups under this spec, checked against the code before planning.

| Ticket | Readiness | Evidence or question |
|--------|-----------|----------------------|
| #590 | Ready | D2: A. `runtime/rubric/__main__.py::main` has no `--version`; `runtime/rubric/gitutil.py::_build` already tells the archive run from the source run |
| #591 | Ready | D1: C, D5: A. No module reads a tracker today; `runtime/rubric/specstatus.py::gh_pr` is the `gh --json` pattern; `tickets.py` is taken, so the module is `runtime/rubric/tracker.py` |
| #592 | Ready | `plugin/commands/spec/triage.md` Step 2 releases such tickets and `plugin/references/adapters/operations.md` §Rules lets only `spec:complete` close; the landed check is tightened (Design) |
| #593 | Ready | D3: A, D4: B as decided 2026-12-19 (store rule dropped), `goal.*` read at HEAD (2026-12-19). `runtime/rubric/specstatus.py::collect` takes an injected `pr_lookup`; `runtime/rubric/batches.py::claude_args` builds the args |
| #594 | Ready | Builds on #591 and #593; the runtime snapshot check is a hand validator that a test holds to `tickets.v1.json` (Design) |
| #595 | Ready | `site/scripts/sync-content.mjs` lists guides by hand; `docs/architecture/api-reference.md` ends at OP-050; planned last so it documents the Jira and Linear variables (Design) |
| #596 | Ready | Owner decision 2026-12-19: no credentials available; variables `JIRA_EMAIL` and `JIRA_API_TOKEN` (site and project from `jira.*`); tests cover what needs no account, and the real-project check is a hand-run stand-in |
| #597 | Ready | Owner decision 2026-12-19: no credentials available; variable `LINEAR_API_KEY`; tests as #596 |
| #598 | Ready | Owner decision 2026-12-19: pinned `backlog.md` and `tiki` installs go into `scripts/install-rubric-tools.sh`, so the fixture tests use the real CLIs |

Only Ready tickets enter the plan and the goal prompt. Already done tickets are closed by `spec:complete`.

## 1. Purpose

Outside programs, AFK first, need to find the rubric a session would load, read what can run next in a repo, and start it without parsing prose. This spec adds `rubric --version`, a networked tracker snapshot (`rubric tickets --json`), an offline and deterministic action list (`rubric next --json`) with shipped JSON Schemas, a guide for outside callers, and lets `spec:triage` close open tickets of completed specs whose work landed.

## 2. Scope

**In:**
- #590: `rubric --version` prints the version from `plugin.json`, from the archive and from source
- #591: `rubric tickets --json` for GitHub (`github-issues` and `github-projects`), `tickets.v1.json` shipped
- #592: `spec:triage` proposes closing a landed ticket of a completed spec and closes it on the owner's OK
- #593: `rubric next --json`, `next.v1.json` shipped; repo-relative deny rules in `next`, `rubric launch` and `run-batches`; the decision-store Edit rule removed
- #594: `rubric next --tickets <file>` adds `create` and `triage` actions
- #595: the outside-caller guide, the api-reference entries and the docs index
- #596, #597: Jira and Linear readers, tested without an account
- #598: tiki and Backlog.md readers, with pinned CLIs

**Out:**
- Any tracker write from `tickets` or `next`
- PR state in `next` (D3)
- Running a launch: callers start `claude` themselves
- A live Jira or Linear test in the suite (no credentials)
- Other `text.instructions` conventions than tiki and Backlog.md
- #519

## 3. Success criteria

- `rubric --version` prints the `plugin.json` version from the archive and from source: `make rubric-test`
- `rubric tickets --json` on this repo validates against `tickets.v1.json`: `make rubric-test`
- `rubric next --json` is byte-identical across runs, validates against `next.v1.json`, holds no absolute checkout path, and makes no network call: `make rubric-test`
- A session started with `next`'s args from the checkout root still refuses an edit under `text.ticketsDir`: the stand-in in AC17
- `spec:triage` closes a landed ticket only on the owner's OK: `make scripts-test`
- The guide's commands match what they print, the api-reference has no drift, and the site builds: AC31 to AC33
- `make test` and `make validate` pass, and `make rubric-check` reports the archive current

## 4. Acceptance and flows

| AC | Criterion | Test |
|----|-----------|------|
| AC1 | `rubric --version` from `plugin/runtime/rubric.pyz` prints the `version` of `plugin/.claude-plugin/plugin.json` and exits 0 | runtime/tests/test_rubric_version.py::test_version_from_the_archive_is_the_plugin_json_version |
| AC2 | Run from source (`rubric.__main__.main(["--version"])`), it prints the same version | runtime/tests/test_rubric_version.py::test_version_from_source_is_the_plugin_json_version |
| AC3 | An archive copied where no `plugin.json` sits beside it exits non-zero from `--version` with a message naming the missing file; other commands still run | runtime/tests/test_rubric_version.py::test_an_archive_without_plugin_json_names_the_missing_file |
| AC4 | `rubric tickets --json` on this repository's GitHub tracker validates against `plugin/runtime/schemas/tickets.v1.json` | runtime/tests/test_rubric_tickets_github.py::test_the_github_snapshot_validates_against_the_schema |
| AC5 | A ticket whose body has a `Released from <spec>:` line after its last `Spec:` line has `spec: null` | runtime/tests/test_rubric_tickets_github.py::test_a_released_line_after_the_spec_line_clears_the_spec |
| AC6 | The spec rule: last `Spec:` line, else the group name, else null; `group` is the tracker group alone | runtime/tests/test_rubric_tickets_github.py::test_spec_comes_from_the_last_spec_line_then_the_group |
| AC7 | Tickets sort by id in natural order (`#9` before `#10`, `ENG-9` before `ENG-10`), groups by name, and groups include closed ones with their state | runtime/tests/test_rubric_tickets_github.py::test_tickets_sort_in_natural_id_order_and_groups_keep_their_state |
| AC8 | A tracker with no reader, or a text tracker with another convention, exits 2 naming it and the supported values; stdout stays empty | runtime/tests/test_rubric_tickets_github.py::test_an_unsupported_tracker_exits_2_naming_it |
| AC9 | `scripts/test-plugin-tree.sh` asserts `runtime/schemas/tickets.v1.json` and `runtime/schemas/next.v1.json` ship | stand-in: bash scripts/test-plugin-tree.sh |
| AC10 | `triage.md` Step 2 proposes closing a landed ticket and releasing an unlanded one, and names the check for each | scripts/tests/test_triage_close_text.py::test_step_2_proposes_closing_a_landed_ticket_and_releasing_the_rest |
| AC11 | The landed check needs the exact id in a completed plan's Done or Already done row and a merged PR with `Closes #N` or a default-branch commit with an exact `Ticket:` trailer; a `Spec:` line alone never qualifies | scripts/tests/test_triage_close_text.py::test_the_landed_check_needs_the_plan_row_and_a_closing_pr_or_trailer |
| AC12 | `operations.md` §Rules names `spec:complete` and `spec:triage` (with the owner's OK) as the commands that close tickets; `triage.yaml` lists `close` | scripts/tests/test_triage_close_text.py::test_operations_rules_name_triage_as_a_closer_with_the_owners_ok |
| AC13 | Two `rubric next --json` runs on the same `git_repo` fixture print the same bytes | runtime/tests/test_rubric_next.py::test_two_runs_print_the_same_bytes |
| AC14 | The output validates against `next.v1.json` | runtime/tests/test_rubric_next.py::test_next_validates_against_the_schema |
| AC15 | A spec with Pending rows yields `<spec>:goal` and `<spec>:goal-batch` actions, mode `unattended`, whose `args` equal the `claude_args` `rubric launch` prints and whose prompts are the whole and batch kickoffs | runtime/tests/test_rubric_next.py::test_a_pending_spec_yields_goal_actions_with_the_launch_args |
| AC16 | No absolute path of the checkout appears in `next` output or in `rubric launch`'s deny rules; the ticketsDir rule is repo-relative and the store Edit rule is gone | runtime/tests/test_rubric_goal_write_denies.py::test_deny_rules_are_repo_relative_and_name_no_store |
| AC17 | A real `claude` session started from the checkout root with `next`'s args refuses a Write under `text.ticketsDir`; the same run without the rules writes it | stand-in: bash scripts/check-deny-rules.sh |
| AC18 | A repo with no current state yields one `intake` action, mode `attended` | runtime/tests/test_rubric_next.py::test_no_current_state_yields_an_intake_action |
| AC19 | A config rubric can't read exits 2 with empty stdout; a repo with nothing to do exits 0 with `actions: []` | runtime/tests/test_rubric_next.py::test_an_unreadable_config_exits_2_and_nothing_to_do_is_empty |
| AC20 | `next` run in-process makes no network call, and the archive run succeeds with `gh` absent from PATH | runtime/tests/test_rubric_next.py::test_next_makes_no_network_call |
| AC21 | An uncommitted `goal.permissionMode` or `goal.extraArgs` edit does not change `next`'s args; a committed non-default value appears in `warnings` | runtime/tests/test_rubric_next.py::test_goal_settings_come_from_head_and_warn_in_json |
| AC22 | A spec branch whose name is not kebab-case (`spec/$(id)`) yields no action and a `warnings` entry; prompts hold only fixed templates and checked names | runtime/tests/test_rubric_next.py::test_an_unsafe_spec_name_yields_no_action |
| AC23 | A snapshot with one ungrouped ticket, one in a completed spec and one in an active spec yields one `triage` action listing the first two with `ungrouped` and `open-in-completed-spec` | runtime/tests/test_rubric_next_tickets.py::test_triage_lists_ungrouped_and_completed_spec_tickets |
| AC24 | A tracker group with no spec folder yields one `<name>:create` action, and no duplicate when a branch also exists | runtime/tests/test_rubric_next_tickets.py::test_a_group_without_a_spec_folder_yields_one_create_action |
| AC25 | The snapshot's sha256 is in `inputs`; a snapshot that fails the runtime check exits 2 | runtime/tests/test_rubric_next_tickets.py::test_the_snapshot_hash_is_an_input_and_a_bad_snapshot_exits_2 |
| AC26 | The runtime snapshot check and `tickets.v1.json` agree on a set of valid and invalid fixtures | runtime/tests/test_rubric_next_tickets.py::test_the_runtime_check_agrees_with_the_schema |
| AC27 | Two runs with the same snapshot print the same bytes | runtime/tests/test_rubric_next_tickets.py::test_two_runs_with_one_snapshot_print_the_same_bytes |
| AC28 | Jira: with `JIRA_EMAIL` or `JIRA_API_TOKEN` unset, `tickets` exits 2 naming each missing variable and never printing a set one | runtime/tests/test_rubric_tickets_jira.py::test_missing_jira_variables_exit_2_naming_them |
| AC29 | Jira: an `http://` site or one with userinfo is refused; JQL values from config are quoted and escaped; a sentinel token never appears on stdout or stderr on any error path | runtime/tests/test_rubric_tickets_jira.py::test_jira_refuses_plain_http_and_never_prints_the_token |
| AC30 | Linear: with `LINEAR_API_KEY` unset, exits 2 naming it; the team and scope travel as GraphQL variables; a sentinel key never appears in output | runtime/tests/test_rubric_tickets_linear.py::test_linear_needs_its_key_and_sends_variables |
| AC31 | The guide's commands, run in this repo, print what the page says | stand-in: bash scripts/check-launcher-guide.sh |
| AC32 | `rubric docs-drift` reports no drift for `docs/architecture/api-reference.md` | stand-in: python3 plugin/runtime/rubric.pyz docs-drift |
| AC33 | The docs site builds with the guide page | stand-in: cd site && npm run build |
| AC34 | tiki and Backlog.md fixture repos each yield a snapshot that validates against `tickets.v1.json`, with spec from the `Spec:` line rule and `updated` from git | runtime/tests/test_rubric_tickets_text.py::test_tiki_and_backlog_fixtures_validate |
| AC35 | Two text-tracker runs print the same bytes | runtime/tests/test_rubric_tickets_text.py::test_two_text_runs_print_the_same_bytes |
| AC36 | `make rubric-check` reports the archive current | stand-in: make rubric-check |
| AC37 | Jira and Linear against a real project validate against `tickets.v1.json` (owner, by hand, once credentials exist) | stand-in: python3 plugin/runtime/rubric.pyz tickets --json |

| Name | Where the user meets it |
|------|-------------------------|
| `rubric --version` | Any shell; the guide |
| `rubric tickets --json` | Outside callers; the guide; api-reference |
| `rubric next --json [--tickets <file>]` | Outside callers; the guide; api-reference |
| `next.v1.json` | Outside callers pin it |
| `tickets.v1.json` | Outside callers pin it |
| `JIRA_EMAIL` | The guide; `docs/operations/configuration.md` |
| `JIRA_API_TOKEN` | The guide; `docs/operations/configuration.md` |
| `LINEAR_API_KEY` | The guide; `docs/operations/configuration.md` |
| `goal-batch` | `next` output (a step; the others are `intake`, `create`, `goal`, `review`, `complete`, `triage`) |
| `unattended` | `next` output (a mode, beside `attended`) |
| `open-in-completed-spec` | `next` output (a triage reason, beside `ungrouped`) |
| `warnings` | `next` output |
| `spec:triage` | Step 4 proposes closing landed tickets |

| Flow | Steps | AC |
|------|-------|----|
| Find rubric | `claude plugin list --json`, take the enabled `fullstack-dev-skills@fullstack-dev-skills` entry (local, then project, then user), run `uv run <installPath>/runtime/rubric.pyz --version` | AC1, AC31 |
| Read what can run | `rubric next --json` in the repo, read `actions` | AC13 to AC22 |
| Add tracker work | `rubric tickets --json > snap.json`, then `rubric next --json --tickets snap.json` | AC4, AC23 to AC27 |
| Start an action | `git switch <branch>`, then `claude <caller flags> <args...> -- <prompt>` as an argv list from the checkout root | AC15, AC17 |
| Close finished tickets | `spec:triage`, owner confirms the proposed closures | AC10 to AC12 |

## 5. Design

| Area | Decision |
|------|----------|
| Modules | `runtime/rubric/tracker.py` (snapshot and readers), `runtime/rubric/actions.py` (`next`), registered by a new `_add_launcher` in `runtime/rubric/cli.py::add_parser`; `--version` is a lazy argparse action on the root parser in `runtime/rubric/__main__.py::main` (architecture) |
| Version (D2: A) | One helper finds the plugin root: the archive's `parent.parent` when `gitutil._build`'s archive detection finds one, else `runtime/../plugin`; no guessed fallback (architecture) |
| Schemas | Loose files in `plugin/runtime/schemas/`, closed objects (`additionalProperties: false`), `schema: 1`; a removed or renamed field, a type change, a new required field, a new enum value or a sort change is breaking and ships `v2` beside `v1` for one release (api-designer) |
| `next.v1` | Defined whole in #593, including the `create` and `triage` steps and the triage-only `tickets` list, so #594 is not a breaking change. Fields: `schema`, `rubric_version`, `repo` (`github.repo` or the origin's `owner/repo` with userinfo stripped, else null), `inputs` (default branch, HEAD and each spec branch to its commit; `tickets` sha256 with `--tickets`), `warnings`, `actions` (api-designer C1) |
| Steps and modes | Owner decision 3 of 2026-12-18: steps `intake`, `create`, `goal`, `goal-batch`, `review`, `complete`, `triage`; modes `attended`, `unattended`. Map: Triaged, Drafting → `create`; Planned, In progress → `goal` and `goal-batch`; Ready for review, In review → `review`; Ready to complete → `complete`; Completed and Unbranched → no action. Repo-level `intake`, then `triage`, come before spec actions, which sort by spec name then that step order |
| Offline (D3: A) | `collect(..., pr_lookup=lambda b: None)`; `currentstate.check`'s first word only; `stale` yields no action (spec-miner) |
| Goal args | `claude_args` called once per run; `goal.*` read as committed at HEAD (owner 2026-12-19); a non-default `goal.permissionMode` or non-empty `goal.extraArgs` adds a `warnings` entry; `rubric launch` keeps reading the working tree |
| Deny rules (D4: B) | Owner 2026-12-19: the decision-store Edit rule is removed (no check reads the store since v0.6.0, `docs/security/authorization.md`); the `text.ticketsDir` rule is repo-relative, refusing an absolute or `..` value; `rubric launch` prints a `cd "$(git rev-parse --show-toplevel)" &&` prefix; the caller contract says run from the checkout root |
| Prompts | Fixed templates only (`batches.whole_kickoff`, `kickoff`, `/fullstack-dev-skills:<command> <spec>`), filled with names that pass a kebab-case check; tracker titles and bodies never reach a prompt (security) |
| Exit codes | 0 with JSON on stdout; 2 for usage, not a repo, an unreadable config, an unsupported tracker, missing credentials or a bad snapshot; 1 for a network or `gh` failure; stdout empty on non-zero (api-designer) |
| `tickets.v1` | `schema`, `tracker`, `scope`, `tickets` (`id`, `title`, `spec`, `group`, `updated`), `groups` (`id`, `name`, `state`); natural id sort; no body, no timestamp of the run (api-designer C2, C4, C5) |
| Trackers | `github-issues` and `github-projects` share the GitHub reader (D1 covers both); `gh` runs as argv with a timeout and read verbs only, with `--limit` high enough or paged |
| Credentials | Environment only, read by `tickets` alone; HTTPS only, no cross-origin redirect, a timeout and a size cap per request; never logged, cached or echoed (security) |
| Snapshot check | `next --tickets` checks the file with a hand validator in the style of `currentstate.py::validate`, capped in size; a test holds it to `tickets.v1.json` with `jsonschema` (D5: A) |
| Text trackers | `tiki` and `backlog` pinned in `scripts/install-rubric-tools.sh`; `updated` is the last commit touching the ticket file, never mtime |
| `spec:triage` closing | Landed means the exact id in a completed plan's Done or Already done row, and a merged PR with `Closes #N` or a default-branch commit with an exact `Ticket:` trailer; the owner confirms the list with its evidence; the tracker is re-read live; reopening stays with `spec:complete` (security) |
| Order | #592, #590, #591, #593, #594, #598, #596, #597, #595: the guide goes last so it names the Jira and Linear variables once (architecture); #598 follows the `next` tickets so a bad `tiki` or `backlog` pin, which `make rubric-test` installs first, cannot stop them (planning) |

## 6. Reuse

- `runtime/rubric/specstatus.py::collect`, `default_branch`, `_folder`, `_spec_names`, `prs_enabled`, `gh_pr` (the `gh --json` pattern)
- `runtime/rubric/plan.py::status_rows_text`, `execution_order`, `fenced`, `cells`
- `runtime/rubric/batches.py::claude_args`, `whole_kickoff`, `kickoff`, `_remaining`, `_batch_size`
- `runtime/rubric/currentstate.py::check`, and `::validate` as the hand-validator model
- `runtime/rubric/settings.py::get`, `spec_dir`; `runtime/rubric/gitutil.py::git`, `top`, `_build`, `require_path_segment`, `code_key` (sha256)
- `runtime/rubric/errors.py::BadInput` for exit 2
- Tests: `runtime/tests/conftest.py::git_repo`, `rubric_cli`, `safety_guard`, `RUBRIC_PYZ`; `test_guard_spec_status.py::on_branch`, `rows`, `plan`; `test_guard_batches.py::goal_prompt`, `argv_of`

## 7. Debt in scope

- `runtime/rubric/settings.py::load` raises `CorruptGuardFile`, which exits 1: `next` and `tickets` map it to 2 (#593)
- `runtime/rubric/batches.py::_edit_denies` writes machine-specific absolute rules: made repo-relative (#593)
- `runtime/tests/test_guard_batches.py::test_the_launch_reference_example_matches_what_launch_prints` and `test_rubric_moved_guard_commands.py::_launched_deny_rules` filter on `Edit(//`: updated with the rules (#593)
- `docs/security/security.md` and `docs/architecture/external-integrations.md` say rubric reads no credential and has no network code: re-intaken (#591, #596, #597)

## 8. Risks

| Risk | Likelihood | Impact | Covered by |
|------|-----------|--------|-----------|
| A relative `Edit(...)` rule passed by CLI flag does not resolve against the cwd | Medium | The ticketsDir rule stops blocking | AC17, a live `claude` run with a control |
| `safety_guard` blocks sockets in-process only, so a `gh` subprocess is unseen | Medium | A network call slips into `next` | AC20: in-process run plus an archive run with no `gh` on PATH |
| Jira and Linear readers ship untested against a live service | High | A field or paging bug reaches users | AC37, the owner's hand run; AC28 to AC30 cover what needs no account |
| The `tiki` or `backlog` release can't be pinned or installed | Medium | #598's fixture tests can't run | The goal run blocks that half of #598 |
| Every runtime ticket re-flags the api-reference | High | Drift at the end of the run | #595 goes last and reruns the api-reference intake |
| `gh issue list` truncates at its default limit | Medium | A partial snapshot | AC4 on this repo, `--limit` or paging |
| Many intake docs cite `_edit_denies` and the route count | High | Drift rows after the run | #595, then `spec:review`'s doc writer and `spec:current` |

## 9. Linked tickets

Group: launcher-interface (#600). Tickets: #590, #591, #592, #593, #594, #595, #596, #597, #598.

## Completion report

**Completed:** 2026-12-19. All nine tickets are Done. Of the eight fix tickets, seven are Done and one, rv-3, was Blocked and accepted by the owner (PR #608 delivered its fix on main). rv-6 to rv-8 came from the completion's follow-ups, at the owner's request, in a second round.

| Ticket | Commit | What happened |
|--------|--------|---------------|
| #592 | be8cf474 | `spec:triage` Step 2 proposes closing a landed open ticket of a completed spec, on the owner's OK; `operations.md` names it as a closer |
| #590 | 27f2bc0b | `rubric --version` prints the plugin version |
| #591 | 6c4304ec | `rubric tickets --json` writes a GitHub snapshot that validates against `tickets.v1.json`; jsonschema pinned for tests |
| #593 | 50be593f | `rubric next --json` and `next.v1.json`; deny rules are repo-relative and the decision-store rule is gone |
| #594 | 5d375ca1 | `next --tickets` adds `create` and `triage` actions |
| #598 | 7bc7b62c | Text tracker readers for tiki and Backlog.md; both CLIs pinned in `scripts/install-rubric-tools.sh` |
| #596 | 577c67f4 | Jira reader (`JIRA_EMAIL`, `JIRA_API_TOKEN`) |
| #597 | aca06ce0 | Linear reader (`LINEAR_API_KEY`); security, integrations and configuration docs re-intaken |
| #595 | bc8f888d | `docs/LAUNCHER_INTERFACE.md`, the api-reference, `scripts/check-launcher-guide.sh` and the site page |
| rv-1 | a5ec6ab3 | Split four launcher functions over CCN 15 |
| rv-2 | 75fdf76f | Removed a jscpd clone in `check-launcher-guide.sh` |
| rv-3 | none | Blocked: gitleaks flagged the fake Linear key. Fixed on main by PR #608 (`.gitleaks.toml` allowlist), merged into the branch; owner accepted the row |
| rv-4 | 8867b298 | Tests raise changed-line coverage to 92% |
| rv-5 | 8b590beb | Tests bring overall coverage back to the base's 93.5% |
| rv-6 | 4193ed84 | `rubric tickets` reads the tracker keys as committed at HEAD, so an uncommitted `jira.site` can't redirect the credentials |
| rv-7 | 538962ca | `rubric next` reads `specsRoot` and whether the current state exists as committed at HEAD |
| rv-8 | c1cb7153 | Authorization matrix rows for OP-051 and OP-052 |

**Deviations:** the Jira reader accepts `"repoScope": {}` as no filter (R2), and #592 changed `spec:triage` as planned (R1); the owner accepted both. #595's site build needed `npm ci` first.

**Owner overrides:** `changed-line-coverage` stays `not measured` for `site/scripts/sync-content.mjs`, ruled site config (follow-up #609). One red control in #593 was left out by the owner's ruling.

**Debt paid:** four functions over CCN 15 split (rv-1), one duplicate block removed (rv-2).

**Debt found and follow-ups:** three of the plan's four Proposed tracker changes were fixed in this spec as rv-6 to rv-8. Still to file: Jira and Linear have never run against a live service (AC37, the owner's hand run), and an unmatched `linear.team` gives an empty snapshot with exit 0 instead of an error (review C5, round 2). Earlier follow-up: #609 (coverage ignore list).
