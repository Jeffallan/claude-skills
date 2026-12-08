# spec:create

Plan one spec as four local files and print the commands that launch its goal run.

---

## Inputs

| Name | Type | Required | Description |
|------|------|----------|-------------|
| `spec-name` | string | yes | The kebab-case spec name `spec:triage` created |

## Outputs

In the spec folder, `<specsRoot>/todo/<spec-name>/`:

- `overview.md`, with the Readiness table first
- `implementation-plan.md`, with the Completion Status table and Proposed tracker changes
- `goal-prompt.md`, plus two launch commands, whole spec and next batch, as `guard launch` prints them
- `assumptions.md`, the spec's assumptions about the current system with a verdict and your decision on each
- `INDEX.md` updated to list the spec

## How it runs

1. **Checks the order.** It refuses while the spec's `After:` predecessor hasn't merged, unless you override, and rebases the spec branch when it has. It also stops here, before any subagent starts, when the compiled state is stale (the description, the open findings or the docs drift list moved on since the compile), and asks you to run `spec:current` first. While `guard.testPatterns` is unset it shows the files the guard treats as tests (`guard test-files`), asks whether each folder holds tests, and writes the patterns you confirm; that config change goes in the plan commit.
2. **Maps the code.** Read-only subagents report on affected code, reuse and debt (`spec-miner`), on structure, security and APIs when the spec touches them, and on the docs each ticket will affect (`code-documenter`).
3. **Writes the overview.** Header lines first, then the Readiness table: every ticket is Ready, Blocked (question, decision or needs more detail) or Already done with commit evidence. Questions you can answer now go through a Feature Forge interview.
4. **Checks the assumptions.** Before you see the overview, it lists what the overview and the tickets assume about the system as it stands and checks each one against `docs/current-state.json`. A conflict comes to you as a question: rework the ticket, accept it because this spec changes that part of the system, or leave the ticket blocked. One kind it settles itself: when the code already does what the spec assumes, the compiled state is behind the code, and it marks the row for `spec:current`. Your answers go into `assumptions.md` and into the goal prompt, so the run doesn't stop to ask again. The counts come from `guard tally`. A warning that code the description covers has changed since the compile is shown to you and stops nothing. If there is none, as on a project that never ran `intake`, it skips the check and says so.
5. **Waits for your approval.** You can ask for a challenge pass with `the-fool` first.
6. **Writes the plan.** Only Ready tickets get plan sections, each with a `Skill:` line, a `Docs:` line, a type, a RED check and a `RED files:` line naming the test files that hold it. For each ticket that gets a new test, a `test-writer` agent writes the tests in its own temporary worktree, shows them failing and then passing with a throwaway implementation, and discards both. That section's `Proved:` line records the two results, and nothing reaches the spec branch. A `stand-in` or `refactor` ticket writes `Proved: not applicable`, and a ticket whose tests need files a fresh worktree lacks writes `Proved: not run` with the reason. A ticket whose test can't be made to pass comes back to you as `Blocked: decision`. When the config sets `verify`, it times those commands once with `guard rerun --spec` and reports the total, with a warning when they take longer than `guard.verifyWarnSeconds`.
7. **Writes to the tracker.** It links related tickets, comments on each Ready ticket naming the spec files, appends an "Implementation plan" section to each Ready ticket and sets story points where the field exists. Each write raises the shared "ask" prompt. With the text tracker these ticket-file edits go in the plan commit.
8. **Writes the goal prompt and commits.** When `.claude/settings.json` lacks the shared "ask" rules, it proposes them; on your yes they go in the plan commit. Before the commit it runs `guard plan-check`, which refuses a plan whose unfinished tickets lack a required line or name a skill the plugin does not have, and a plan whose Execution Order and Completion Status tables list different tickets. The four files, `INDEX.md` and any approved settings change are committed together on the spec branch.
9. **Prints the launch commands.** Whole spec and next batch, each the unchanged output of `guard launch` and each carrying the writes-only deny set. See [Goal Runs](../GOAL_RUNS.md).

Rerunning it when an approved `overview.md` already exists picks up at the plan, so you can regenerate the plan without redoing the overview.

## Next Steps

Launch the goal run with one of the printed commands, or run `ticket:execute` by hand.
