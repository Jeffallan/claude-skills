# Docs verify: current-state-and-drift

Run by `spec:complete` on 2026-12-08 over the spec's diff. Four read-only agents checked the root `README.md` and 36 docs under `docs/` against the code and command files at HEAD. They had no shell, so each verdict compares the doc with HEAD, not with the diff: a `stale` row is a sentence the code contradicts today, whichever commit made it so. Name check: the diff removed `scripts/migrate-frontmatter.py` and schema 1 of the compiled state; no doc in scope names either outside a dated audit entry.

Rows that hold are given as a count per doc. The owner ruled on the stale rows on 2026-12-08: 19 fixed, 3 declined.

## Stale and unknown rows

| Doc | Claim | Verdict | Evidence | Outcome |
|-----|-------|---------|----------|---------|
| `docs/domain/features.md`, Review gate | "Every decision it records is bound to a kind and a digest of what the owner ruled on" | stale | `runtime/ticket_guard/decisions.py::decide` | fixed |
| `docs/domain/features.md`, Review gate | "`guard decide` needs the spec and refuses an id the spec does not hold." | stale | `runtime/ticket_guard/decisions.py::decide` | fixed |
| `docs/domain/features.md`, Table tallies | "A table inside a code fence is never counted" | stale | `runtime/ticket_guard/cli.py::cmd_tally` | fixed |
| `docs/domain/features.md`, Blocking a ticket | "only the changed-assumption rows it added since the start commit are kept, and the rest of the file is restored" | stale | `runtime/ticket_guard/block.py::_save_and_restore` | fixed |
| `docs/domain/glossary.md`, Decision | "A new one stores which of the four it was given for and a digest of the content" | stale | `runtime/ticket_guard/decisions.py::decide` | fixed |
| `docs/domain/user-model.md`, States, No marker | "no command is refused on account of the caller, except the two owner-decision commands" | stale | `runtime/ticket_guard/marker.py::_refuse_committed` | fixed |
| `docs/domain/user-model.md`, Transitions | "two name one who is not" | stale | `runtime/ticket_guard/marker.py::start` | fixed |
| `docs/architecture/api-reference.md`, OP-016 | "It reads owner decisions from the guard's store only, never from the committed copy." | stale | `runtime/ticket_guard/review.py::_export_would_help` | fixed |
| `docs/architecture/data-model.md`, Marker, `test_patterns` | "RED and the tamper scan read it, never the settings file again" | stale | `runtime/ticket_guard/boundary.py::scan` | fixed |
| `docs/security/security.md`, Known limits, Who is calling | "the `--session` option, then the environment, then the marker" | stale | `runtime/ticket_guard/decisions.py::_refuse_goal` | fixed |
| `docs/security/security.md`, Known limits, The decision store is not signed | "A record from an older version counts by ID alone and prints a warning." | stale | `runtime/ticket_guard/review.py::_refusals` | fixed |
| `docs/security/security.md`, Known limits, Goal settings are the owner's | "`guard launch` and `guard run-batches` read `goal.*` ... print a warning" | stale | `runtime/ticket_guard/cli.py::add_parser` | declined: true of the tree the release ships, where the next spec adds both |
| `docs/security/authorization.md`, intro | "Three checks also read the caller" | stale | `runtime/ticket_guard/marker.py::_refuse_committed` | fixed |
| `docs/security/authorization.md`, Sources of truth | "the places a command decides on the mode" | stale | `runtime/ticket_guard/marker.py::_refuse_committed` | fixed |
| `docs/security/authorization.md`, row note on OP-007 | "any other call is `deny 1`, whoever makes it" | stale | `runtime/ticket_guard/decisions.py::decide` | fixed |
| `docs/security/authorization.md`, Identity model | "Decisions read five marker fields" | stale | `runtime/ticket_guard/decisions.py::decide` | declined: a judgment on what counts as an access decision |
| `docs/system-description.md`, 6. External dependencies | "`git` \| every guard operation" | stale | `runtime/ticket_guard/cli.py::cmd_tally` | fixed |
| `docs/system-description.md`, 2. Components, Guard store | "Every guard operation reads or writes it" | stale | `runtime/ticket_guard/cli.py::cmd_tally` | fixed |
| `docs/intake-findings.md`, Open questions row 4 | "the guard's 30 subcommands and hooks" | stale | `runtime/ticket_guard/cli.py::add_parser` | declined: the count on the intake date |
| `docs/WORKFLOW_COMMANDS.md`, Agents table | "`assumption-checker` ... `common-ground`" | stale | `plugin/commands/spec/create.md` | fixed |
| `docs/workflow/spec-complete.md`, 1. The gate | "It passes when:" (five conditions) | stale | `runtime/ticket_guard/review.py::gate` | fixed |
| `docs/workflow/ticket-execute.md`, step 4 | "A runner that reports a failure and names no file still counts" | stale | `runtime/ticket_guard/runs.py::red` | fixed |
| `docs/architecture/data-model.md`, Gotchas | "`decisions.py::export` is the only path that copies anything into the committed tree." | unknown | depends on what "copies" covers | - |
| `docs/security/security.md`, Known limits, History the guard cannot see | "A squashed or amended pair of commits, a rewritten branch, or a file renamed and rewritten in one commit hides what was there before." | unknown | needs a run | - |
| `docs/security/security.md`, Known limits, Unusual git environments | "A relative `GIT_WORK_TREE` ... are not handled." | unknown | needs a run | - |
| `docs/security/security.md`, Known limits, The planning evals | "The scorers for the triage and create-gate evals match prose." | unknown | scorers not read | - |
| `docs/TRACKER_SETUP.md`, Naming gotcha | "Auto mode refuses to change that setting in the middle of a run" | unknown | describes Claude Code, not this code | - |
| `docs/workflow/common-ground.md`, Prerequisites | "No external tooling required" | unknown | whether `uv` counts is not settled by code | - |

## Rows that hold, by doc

| Docs | Holds |
|------|-------|
| `docs/architecture/api-reference.md`, `data-model.md`, `external-integrations.md`, `file-tree.md` | 42 |
| `docs/domain/features.md`, `glossary.md`, `user-model.md`, `docs/operations/configuration.md` | 36 |
| `docs/security/security.md`, `authorization.md`, `docs/system-description.md`, `docs/intake-findings.md` | 41 |
| `README.md`, `docs/README.md`, `GOAL_RUNS.md`, `WORKFLOW_COMMANDS.md`, `COMMON_GROUND.md`, `TRACKER_SETUP.md` and nine pages under `docs/workflow/` | 48 |
