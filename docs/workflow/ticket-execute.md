# ticket:execute

Implement one ticket test-first from the spec's implementation plan.

---

## Inputs

| Name | Type | Required | Description |
|------|------|----------|-------------|
| `ticket-id` | string | yes | Ticket ID from the spec's implementation plan |

## Outputs

- The ticket's changes, uncommitted, and the failing and passing commands with their exit codes for the ticket's row

## How it runs

1. **Finds the ticket** in the spec's plan, reading its own section and the plan's tables, not the other tickets' sections. A goal run reads the overview, the goal prompt and the unattended rules once per session, and again only after a compaction. It never needs the tracker, so a run can resume offline. A Done or Blocked row stops it, and a Blocked dependency blocks the ticket. When the section lacks its acceptance criteria, RED check, `RED files:` line or `Skill:` line, an attended run offers a draft for your approval; a goal run blocks the ticket with `rubric block --question`.
2. **Starts clean.** The working tree must be clean, except for the spec's own `implementation-plan.md`. It loads the skill on the ticket's `Skill:` line. Attended, it summarizes the ticket, the files it expects to touch and the RED check, and waits for your confirmation before any work.
3. **RED.** It writes the failing test first, in the files the ticket's `RED files:` line names, runs it and keeps the failing command and its exit code. The test imports the code under test inside its body, so an import error never passes as RED, and the command runs only the ticket's tests. Any script a RED or GREEN command runs is committed in the repo with the ticket's tests, never left in `/tmp` or a scratchpad. `rubric check` in `spec:review` later reruns the tests the plan names at the parent of the ticket's commit, where they must fail again. It reports `RED: <n> tests, <f> failed, <p> passed` and names each RED test that passed (a control); the Completion Status Notes carry the count and the control names. A docs or configuration ticket uses the plan's check as its RED. A refactor fix ticket runs the full suite, which must pass, and is refused when `review/metrics.md` shows its metric tool did not run.
4. **Implements and shows GREEN**: the ticket's tests pass, with any shared test file it changed. The full `verify` commands run once, in `ticket:complete`. When the plan's steps must change, an attended run stops and asks before deviating. When the code shows that something the spec assumed about the system is wrong and the ticket still fits its steps, it records that in the spec's `assumptions.md` for you to rule on in `spec:review`.

It writes no docs and records no waivers; the docs step comes after the review.

In a goal run it never asks a question and shows no summary of its own: it hands straight to `ticket:complete`, whose output is the ticket's one summary. A stuck ticket goes through `rubric block`, which saves the work as a patch, resets the tree to HEAD and commits the Blocked row, and the run moves on.

## Next Steps

Run `ticket:complete` to rerun the checks and commit.
