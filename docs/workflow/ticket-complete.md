# ticket:complete

Rerun a ticket's tests and checks, update the Completion Status table and commit the ticket.

---

## Inputs

| Name | Type | Required | Description |
|------|------|----------|-------------|
| `ticket-id` | string | yes | Ticket ID from the spec's implementation plan |

## Outputs

- One commit with the ticket's work and its Completion Status row, with a `Ticket: <id>` trailer

## How it runs

1. **Finds the ticket** in the spec's plan; a Done or Blocked row stops it.
2. **Checks.** It reruns the ticket's tests and each of the project's `verify` commands, the ticket's one full-suite run, showing every exit code. In a goal run it runs the `verify` commands only, since the ticket's tests are part of that suite and `ticket:execute` just ran them; it reruns them too when no `verify` command covers them. It also checks that every script the RED and GREEN commands run is in the repo, never in `/tmp` or a scratchpad. Attended, a failed check is reported and the command stops, so you can fix it and rerun.
3. **Updates the row.** The ticket is marked Done, and its notes are one line: the RED command with its exit code, the GREEN command with exit 0, and any approved deviation in ten words or fewer. Details go in the commit body, since every later ticket reads the table.
4. **One commit.** The work and the updated row go into the same commit, with a neutral `Ticket: <id>` trailer that no tracker integration acts on. Attended, it shows the message and the staged files and commits on your yes. The project's commit hooks always run; they are never skipped.

It never writes to the tracker. In a goal run a failed check blocks the ticket through `rubric block` instead of stopping the run.

## Next Steps

Run `ticket:execute` for the next ticket, or `spec:review` when every ticket is Done or Blocked.
