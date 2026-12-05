# spec:create

Plan one spec as three local files and print the commands that launch its goal run.

---

## Inputs

| Name | Type | Required | Description |
|------|------|----------|-------------|
| `spec-name` | string | yes | The kebab-case spec name `spec:triage` created |

## Outputs

In the spec folder, `<specsRoot>/todo/<spec-name>/`:

- `overview.md`, with the Readiness table first
- `implementation-plan.md`, with the Completion Status table and Proposed tracker changes
- `goal-prompt.md`, plus two launch commands: whole spec and next batch
- `assumptions.md`, the spec's assumptions about the current system with a verdict and your decision on each
- `INDEX.md` updated to list the spec

## How it runs

1. **Checks the order.** It refuses while the spec's `After:` predecessor hasn't merged, unless you override, and rebases the spec branch when it has.
2. **Maps the code.** Read-only subagents report on affected code, reuse and debt (`spec-miner`), on structure, security and APIs when the spec touches them, and on the docs each ticket will affect (`code-documenter`).
3. **Writes the overview.** Header lines first, then the Readiness table: every ticket is Ready, Blocked (question, decision or needs more detail) or Already done with commit evidence. Questions you can answer now go through a Feature Forge interview.
4. **Checks the assumptions.** Before you see the overview, it lists what the overview and the tickets assume about the system as it stands and checks each one against `docs/current-state.json`. A conflict comes to you as a question: rework the ticket, accept it because this spec changes that part of the system, or leave the ticket blocked. Your answers go into `assumptions.md` and into the goal prompt, so the run doesn't stop to ask again. The counts come from `guard tally`. If the compiled state is stale, it stops and asks you to run `spec:current` first. If there is none, as on a project that never ran `intake`, it skips the check and says so.
5. **Waits for your approval.** You can ask for a challenge pass with `the-fool` first.
6. **Writes the plan.** Only Ready tickets get plan sections, each with a `Skill:` line, a `Docs:` line, a type and a RED check.
7. **Writes to the tracker.** It links related tickets, comments on each Ready ticket naming the spec files, appends an "Implementation plan" section to each Ready ticket and sets story points where the field exists. Each write raises the shared "ask" prompt. With the text tracker these ticket-file edits go in the plan commit.
8. **Writes the goal prompt and commits.** When `.claude/settings.json` lacks the shared "ask" rules, it proposes them; on your yes they go in the plan commit. The three files, `assumptions.md`, `INDEX.md` and any approved settings change are committed together on the spec branch.
9. **Prints the launch commands.** Whole spec and next batch, each carrying the writes-only deny set. See [Goal Runs](../GOAL_RUNS.md).

Rerunning it when an approved `overview.md` already exists picks up at the plan, so you can regenerate the plan without redoing the overview.

## Next Steps

Launch the goal run with one of the printed commands, or run `ticket:execute` by hand.
