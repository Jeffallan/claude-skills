# Docs verify: plan-checks

Run by `spec:complete` on 2026-12-08 over this spec's changes. Two read-only agents checked the root `README.md` and 22 docs under `docs/` against the code and command files at HEAD. They had no shell, so each verdict compares the doc with HEAD: a `stale` row is a sentence the code contradicts today, whichever commit made it so. The spec removed and renamed no name, so there was no name check.

Rows that hold are given as a count per doc group. The owner ruled on the stale rows on 2026-12-08: 8 fixed, 1 declined. One sentence outside the docs, in `plugin/references/specs/launch.md` (a `goal.batchSize` that is not a whole number), was corrected with them.

## Stale and unknown rows

| Doc | Claim | Verdict | Evidence | Outcome |
|-----|-------|---------|----------|---------|
| `docs/WORKFLOW_COMMANDS.md`, Specs, `spec:create` steps 4 to 6 | the commit before the tracker writes and the "ask" rules, launch commands with them | stale | `plugin/commands/spec/create.md` | fixed |
| `docs/WORKFLOW_COMMANDS.md`, Specs, step 4 | "each with a `Skill:` line, a RED check and a `Proved:` line: a `test-writer` agent showed the test failing and then passing" | stale | `runtime/ticket_guard/plan.py::check` | fixed |
| `docs/WORKFLOW_COMMANDS.md`, What each command writes | "The four spec files (`assumptions.md` among them), `INDEX.md`" | stale | `runtime/ticket_guard/files.py::set_patterns` | fixed |
| `docs/workflow/spec-create.md`, step 6 | "A `test-writer` agent writes each ticket's tests in its own temporary worktree" | stale | `plugin/commands/spec/create.md` | fixed |
| `docs/workflow/ticket-execute.md`, step 1 | "lacks its acceptance criteria, RED check or `Skill:` line" | stale | `plugin/commands/ticket/execute.md` | fixed |
| `docs/architecture/api-reference.md`, Operations | "30 subcommands at 7aaea08 ... and 34 since `guard launch` was added" | stale | `runtime/ticket_guard/cli.py::add_parser` | fixed |
| `docs/domain/features.md`, Summary table | no row for the launch command or the plan check | stale | `runtime/ticket_guard/plan.py::check` | fixed |
| `docs/operations/configuration.md`, `guard.testPatterns` | "The list is read once, at `guard marker start`, and kept in the marker" | stale | `runtime/ticket_guard/files.py::tracked_tests` | fixed |
| `docs/intake-findings.md`, Open questions row 4 | "the guard's 30 subcommands and hooks" | stale | `runtime/ticket_guard/cli.py::add_parser` | declined: the count on the intake date |
| `docs/security/authorization.md`, Sources of truth | "the places a command decides on the mode" | unknown | whether a branch on the mode inside GREEN counts is not settled | - |
| `docs/security/authorization.md`, Gotchas | "A new command that must be attended-only needs both ... The existing two have both." | unknown | whether `guard test-files --set` is attended-only is the owner's call | - |
| `docs/TRACKER_SETUP.md`, Naming gotcha | "auto mode refuses to change the setting in the middle of a run" | unknown | describes Claude Code, not this code | - |

## Rows that hold, by doc

| Docs | Holds |
|------|-------|
| `docs/architecture/` (four docs), `docs/domain/` (three), `docs/operations/configuration.md`, `docs/security/` (two), `docs/system-description.md`, `docs/intake-findings.md` | 92 |
| `README.md`, `docs/README.md`, `GOAL_RUNS.md`, `WORKFLOW_COMMANDS.md`, `TRACKER_SETUP.md` and six pages under `docs/workflow/` | 40 |
