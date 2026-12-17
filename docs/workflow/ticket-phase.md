# Ticket Phase

Runs each ticket of a spec test-first, with one commit per ticket, attended or inside a goal run.

---

## Purpose

`ticket:execute` writes the failing test, then the code, and keeps the RED and GREEN commands with their exit codes. `ticket:complete` reruns the ticket's tests and the project's `verify` commands, writes those commands into the plan's Completion Status table and commits with a `Ticket: <id>` trailer. Neither writes docs; `rubric check` in `spec:review` reruns each ticket's RED tests at the parent of its commit. Neither command writes to the tracker.

## Commands

| Order | Command | Summary |
|-------|---------|---------|
| 1 | `ticket:execute` | Implement one ticket test-first from the spec's implementation plan |
| 2 | `ticket:complete` | Rerun the ticket's tests and checks, update the Completion Status table and commit |

## Prerequisites

- A spec created by `spec:create`, with the spec branch checked out
- A clean working tree

## Next Steps

When every ticket is Done or Blocked, run `spec:review`.
