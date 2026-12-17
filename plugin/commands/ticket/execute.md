---
name: execute
description: Implement one ticket test-first from its spec's implementation plan, with RED and GREEN evidence recorded
argument-hint: "<ticket-id>"
---

# Ticket Execute

Implement one ticket from a spec's `implementation-plan.md`: failing test first, then the code, with the failing and passing commands and their exit codes kept for the summary. The ticket's changes stay uncommitted; `ticket:complete` reruns the checks and commits. This command never writes to the tracker, attended or not.

**Target ticket:** `$ARGUMENTS`

## Mode

Read `${CLAUDE_PLUGIN_ROOT}/references/specs/unattended.md` before Step 1. In goal mode read it once per session, and again only after a compaction.

- **Goal mode:** the goal prompt runs this command "under its unattended rules", or a goal is active. Never call `AskUserQuestion`, skip every checkpoint, and block a stuck ticket with `rubric block` instead of asking.
- **Attended:** stop at the checkpoints marked below.
- **Neither:** no goal is active and `AskUserQuestion` is unavailable. Take the wrong-session stop in `unattended.md` before the first checkpoint; never fall back to goal mode.

`rubric <command>` below means `uv run -q --no-project --python ">=3.11" "${CLAUDE_PLUGIN_ROOT}/runtime/rubric.pyz" <command>`, the review checks bundled with this plugin. Type it out each time, or define a shell function (`rubric() { uv run -q --no-project --python ">=3.11" "${CLAUDE_PLUGIN_ROOT}/runtime/rubric.pyz" "$@"; }`); a variable holding the command fails in zsh, which doesn't split it into words.

## Step 1: Find the ticket

1. Read `.claude/workflow-config.json` for `specsRoot` and `verify`. When it is missing: attended, run the config wizard in `${CLAUDE_PLUGIN_ROOT}/references/adapters/operations.md`; goal mode, end with `BLOCKED: no workflow config`.
2. Find the spec whose `implementation-plan.md` under `<specsRoot>/todo/` lists the ticket in its Completion Status table. Read the ticket's section, the Completion Status and Execution Order tables, the overview, and the goal prompt's `<decisions_already_made>` when one exists, not the other tickets' sections. In goal mode read the overview and the goal prompt once per session, and again only after a compaction. The plan is the source of truth; the tracker is never needed to run a ticket.
3. Check the row:
   - Done: report it and stop.
   - Blocked: report the reason and stop.
   - A dependency is Blocked: run `rubric block <ticket> "depends on <dependency>"` and stop.
   - A dependency is not Done: attended, ask whether to continue; goal mode, take the next ticket in order instead.
4. The ticket section must name its acceptance criteria, its RED check, its `RED files:` line and its `Skill:` line. When one is missing: attended, offer to draft it from the codebase for the owner's approval; goal mode, run `rubric block <ticket> "question: <what is missing>" --question "<what is missing>"`, which adds the gap to the plan's Open questions in the same commit as the Blocked row.

## Step 2: Start clean

1. Run `git status --porcelain`. Only the spec's own `implementation-plan.md` may show (a Blocked row that `rubric block` couldn't commit). Anything else:
   - Attended: ask the owner to commit or stash it, then rerun.
   - Goal mode: run `rubric block <ticket> "dirty working tree at start"` and go to the next ticket.
2. Invoke the skill on the ticket's `Skill:` line, when it names one.

**Attended checkpoint:** summarize the ticket, the files you expect to touch and the RED check, and confirm with the owner.

## Step 3: Read the code

Read the files the ticket names and the patterns the overview's Reuse section points to. For broad searches, start `fullstack-dev-skills:code-reader` agents, which only read and return text, in one message so they run together; brief them as "Use the <skill> skill to ...", tell them not to write files or change the tracker, and ask them to end with the skills they loaded. Every edit happens in this session.

## Step 4: RED

Write the failing test before any implementation edit.

1. Write tests for the acceptance criteria in the files the ticket's `RED files:` line names, in the repo's test suite, where CI runs them. Import the symbol under test **inside the test body**, not at the top of the file: a collection or import error never counts as RED.
2. When the project has a typecheck or compile step (the plan's typecheck command, `tsc --noEmit`, `mypy`, `cargo check`), run it on the new test files first and fix what it reports. A test that doesn't typecheck fails for the wrong reason.
3. Run the new tests and keep the command and its exit code for the summary. It counts as RED only when the command fails on an assertion about the behaviour, never a collection, import or environment error, and only the ticket's new tests fail: narrow the command to them. `rubric check` later reruns the tests the plan names at the parent of the ticket's commit, where they must fail again, so a RED test the ticket's own commit changed shows up there.

   Count the run's tests and report `RED: <n> tests, <f> failed, <p> passed`, then name each RED test that passed: a control, an invariant already true before the ticket. Keep the count and the control names for the Completion Status Notes; `spec:review` asks the owner about each control before leaving it out of its red check.

   Every script a RED or GREEN command runs lives in the repo and is committed with the ticket, never a scratch path (`/tmp`, `$TMPDIR`, a session scratchpad), which a reboot or cleanup deletes. Put a new helper script with the ticket's tests. A fix ticket from `spec:review` runs its reproduction from the spec's `review/repro/`, already committed.
4. Other ticket types:
   - **No code** (docs, prompts, configuration): the check is the one the plan names (a validator, a grep, a fixture run) and fails before the change. Keep its command and exit code the same way.
   - **Refactor fix ticket:** first read the spec's `review/metrics.md`. When the tool that proves the ticket (`jscpd` for duplication, `vulture` or `knip` for dead code, `lizard` for complexity) is missing, refuse the ticket: nothing could show the target gone. A missing tool's section says it `did not run`, and the bold line under the changed files names it after `Not installed, so unmeasured:` or `No metric tool ran (not installed:`. Attended, tell the owner which tool to install; goal mode, `rubric block <ticket> "metric unavailable: <tool> did not run"`. Otherwise run the full suite: it must pass before and after, and the ticket changes no test file.

Once RED is shown, leave the test files as they are: change a RED test only to fix a mistake in it, and name that change in the summary.

## Step 5: Implement

Follow the ticket's steps until the new tests and the existing suite pass. Reuse what the overview names. Then refactor with the tests green.

- **Deviation** (the steps must change): attended, stop and ask with the planned approach, the change, why, and the impact; record an approved deviation for the summary. Goal mode: `rubric block <ticket> "<why the steps must change>"`.
- **Blocker** (missing access or prerequisite, a denied action, three failed attempts at the same problem, a contradiction with the spec): attended, report and wait; goal mode, `rubric block`, then block each dependent with `"depends on <ticket>"`. A blocker that leaves a question for the owner passes `--question "<question>"` too.
- **A question only someone else can answer:** attended, add it to the plan's Open questions table and ask the owner; goal mode `rubric block <ticket> "question: <question>" --question "<question>"`, which writes the Open questions row in the same commit as the Blocked row. Don't edit the plan by hand first.
- **A test added after RED:** allowed only for coverage the RED tests couldn't hold, such as a helper's own unit test or a regression the implementation exposed. A missing acceptance-criterion test is a deviation, handled as above, because RED can't be rerun once implementation has started. List each one with its reason under **Tests added after RED** in the summary. Show each one failing without the fix, in a scratch worktree (`git worktree add --detach "$(mktemp -d)" <start-sha>`), and record the baseline and exit code next to the reason, then remove the worktree. The baseline is the start SHA for a regression in code that existed before the ticket, or the start SHA plus the ticket's earlier implementation for a flaw in the ticket's own code fixed after RED (that flaw never existed at the start SHA). When it can run at neither (it tests a helper the ticket created), say that instead.
- **An assumption turns out wrong:** the code shows that a row of the spec's `assumptions.md` is false, or that the spec relied on something nobody listed. When the ticket can still be finished inside its steps, append a row to `## Changed during the run` in `<specsRoot>/todo/<spec-name>/assumptions.md` (format in `${CLAUDE_PLUGIN_ROOT}/references/specs/assumptions.md`) saying what the code shows and what you did, then continue; the row goes in the ticket's commit. When the steps would have to change, it is a Deviation, handled as above, and in goal mode the block reason names the assumption: `rubric block <ticket> "assumption <ID> is false: <what the code shows>"`. Never adapt to a wrong assumption without recording it.
- **New issue found:** never work it. Append it to the plan's Proposed tracker changes (title, plain example, files, duplicate check against open tickets) and continue.

## Step 6: GREEN

Run the ticket's tests again, with any shared test file the ticket changed, and keep the passing command and its exit code. The full suite runs once per ticket, in `ticket:complete`, not here.

Check each acceptance criterion against a command you ran and its output. A criterion with no check is not met.

## Step 7: Hand off

Goal mode: skip this summary and run `ticket:complete <ticket>` at once; its output is the ticket's one summary. Keep the RED and GREEN commands, their exit codes, and the RED count with its control names for its Completion Status row.

Attended: show this summary, then run `ticket:complete <ticket>` when the owner is ready:

```markdown
## <ticket>: <title>

| Check | Command | Exit |
|-------|---------|------|
| RED | <command> | <non-zero> |
| GREEN | <command> | 0 |
| <verify command> | <command> | 0 |

**Acceptance criteria:** each criterion, with the check that proves it
**Files changed:** <list>
**Deviations:** <approved deviations, or none>
**Tests added after RED:** <file: reason, baseline and exit code, or none>
**Assumptions changed:** <`Changed during the run` rows added, or none>
**Proposed tracker changes added:** <titles, or none>
**Suggested commit subject:** <type(scope): summary>
```

## Rules

- No tracker writes and no status moves, attended or not. `spec:complete` closes tickets.
- No parallel ticket work: one ticket at a time, every edit in this session.
- Never delete, skip or weaken a test to get a pass.
- RED, GREEN and verify commands run only files in the repo, never a scratch path.
- Use the project's own checks, not a fixed coverage number.

[Documentation](https://jeffallan.github.io/claude-skills/workflows/ticket-execute/)
