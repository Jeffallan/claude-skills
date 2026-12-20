# spec:create

Plan one spec as four local files and print the commands that launch its goal run.

---

## Inputs

| Name | Type | Required | Description |
|------|------|----------|-------------|
| `spec-name` | string | yes | The kebab-case spec name `spec:triage` created |

## Outputs

In the spec folder, `<specsRoot>/todo/<spec-name>/`:

- `overview.md`, with the Readiness table first and an "Acceptance and flows" section of AC, user-facing name and user flow tables
- `implementation-plan.md`, with the Completion Status table and Proposed tracker changes
- `goal-prompt.md`, plus two launch commands, whole spec and next batch, as `rubric launch` prints them
- `assumptions.md`, the spec's assumptions about the current system with a verdict and your decision on each
- `INDEX.md` updated to list the spec

## How it runs

1. **Checks the order.** It stops first when `uv` is not on your PATH, since every `rubric` call and every goal run needs it. It refuses while the spec's `After:` predecessor hasn't merged, unless you override, and rebases the spec branch when it has. It also stops here, before any subagent starts, when the compiled state is stale (the description, the open findings or the docs drift list moved on since the compile), and asks you to run `spec:current` first.
2. **Maps the code.** Read-only subagents report on affected code, reuse and debt (`spec-miner`), on structure, security and APIs when the spec touches them, and on the docs each ticket will affect (`code-documenter`).
3. **Writes the overview.** Header lines first, then the Readiness table: every ticket is Ready, Blocked (question, decision or needs more detail) or Already done with commit evidence. Questions you can answer now go through a Feature Forge interview. After the success criteria comes an "Acceptance and flows" section: an AC table that turns each criterion, and each edge case, into a row naming the one test that proves it (in the form `rubric check --test` takes) or a `stand-in:` command, a table of the names a user meets (commands, flags, config keys, messages), and a table of user flows citing the AC IDs that prove them. The plan's acceptance criteria cite those AC IDs instead of restating them.
4. **Checks the assumptions.** Before you see the overview, it lists what the overview and the tickets assume about the system as it stands and checks each one against `docs/current-state.json`. A conflict comes to you as a question: rework the ticket, accept it because this spec changes that part of the system, or leave the ticket blocked. One kind it settles itself: when the code already does what the spec assumes, the compiled state is behind the code, and it marks the row for `spec:current`. Your answers go into `assumptions.md` and into the goal prompt, so the run doesn't stop to ask again. The counts come from `rubric tally`, which also checks that each decision is written in its form (`blocked: <why>`, for one) once you have settled the conflicts. A warning that code the description covers has changed since the compile is shown to you and stops nothing. If there is none, as on a project that never ran `intake`, it skips the check and says so.
5. **Waits for your approval.** You can ask for a challenge pass with `the-fool` first.
6. **Writes the plan.** Only Ready tickets get plan sections, each with a `Skill:` line, a `Docs:` line, a type, a RED check whose command runs the tests directly and a `RED files:` line naming the test files that hold it. The plan template adds a `Files:` line, the paths or globs the ticket changes, which `rubric check`'s outside-plan check reads, and `Allow:` and `Allow break:` lines for the tests it may remove or skip and the API breaks it may make, which `spec:review` passes to `rubric check`. For each ticket that gets a new test, a `test-writer` agent writes the tests in its own temporary worktree, shows them failing, and discards them; nothing reaches the spec branch. A `stand-in` or `refactor` ticket gets no new test.
7. **Writes to the tracker.** It links related tickets, comments on each Ready ticket naming the spec files, appends an "Implementation plan" section to each Ready ticket and sets story points where the field exists. Each write raises the shared "ask" prompt. With the text tracker these ticket-file edits go in the plan commit.
8. **Writes the goal prompt and commits.** When `.claude/settings.json` lacks the shared "ask" rules, it proposes them; on your yes they go in the plan commit. Before the commit it runs `rubric plan-check`, which refuses a plan whose unfinished tickets lack a required line or name a skill the plugin does not have, and a plan whose Execution Order and Completion Status tables list different tickets. It also warns, without refusing, about a grep that must find nothing when the spec's own docs quote its pattern, since that check could never pass. The four files, `INDEX.md` and any approved settings change are committed together on the spec branch.
9. **Prints the launch commands.** Whole spec and next batch, each the unchanged output of `rubric launch` and each carrying the writes-only deny set. See [Goal Runs](../GOAL_RUNS.md).

Rerunning it when an approved `overview.md` already exists picks up at the plan, so you can regenerate the plan without redoing the overview. A rerun is also how a Blocked ticket reopens: the regenerated plan sets its row back to Pending, keeps every Done row, adds a rerun Execution Order row and names its saved work under `<git-dir>/rubric/blocked/` (`git apply -3`) in the goal prompt's hard rules.

## Next Steps

Launch the goal run with one of the printed commands, or run `ticket:execute` by hand.
