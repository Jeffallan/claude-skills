---
name: complete
description: Rerun a ticket's tests and checks, update its Completion Status row and commit the ticket with a Ticket trailer
argument-hint: "<ticket-id>"
---

# Ticket Complete

Finish the ticket `ticket:execute` worked on: rerun its tests and the project's checks, update its Completion Status row with the RED and GREEN commands, and commit the ticket's work and the row together. This command never writes to the tracker, attended or not.

**Target ticket:** `$ARGUMENTS` (required)

## Mode

Read `${CLAUDE_PLUGIN_ROOT}/references/specs/unattended.md`; a goal run reads it once per session, so skip it when `ticket:execute` read it and no compaction came since. In goal mode (the goal prompt runs this command "under its unattended rules", or a goal is active) never call `AskUserQuestion` and skip the checkpoints; a check that fails blocks the ticket through `rubric block`. Attended, stop at the checkpoints below. With no goal active and `AskUserQuestion` unavailable, take the wrong-session stop in `unattended.md` before the first checkpoint; never fall back to goal mode.

`rubric <command>` below means `uv run -q --no-project --python ">=3.11" "${CLAUDE_PLUGIN_ROOT}/runtime/rubric.pyz" <command>`, the review checks bundled with this plugin. Type it out each time, or define a shell function (`rubric() { uv run -q --no-project --python ">=3.11" "${CLAUDE_PLUGIN_ROOT}/runtime/rubric.pyz" "$@"; }`); a variable holding the command fails in zsh, which doesn't split it into words.

## Step 1: Find the ticket

Find the spec whose `implementation-plan.md` lists `$ARGUMENTS` in its Completion Status table. With no ticket ID given, stop and ask for one (goal mode: the goal prompt always names it). A row already Done or Blocked: report it and stop.

Build the summary of what changed from `git diff HEAD` and the ticket's section in the plan, never from memory of the conversation.

## Step 2: Checks

Attended: run each and show its output and exit code. Goal mode: run only the `verify` commands; GREEN is part of the full suite, and `ticket:execute` ran it with nothing changed since. When no `verify` command runs the ticket's tests, run GREEN as well.

1. The ticket's tests, with the GREEN command `ticket:execute` showed. They must pass.
2. Each `verify` command from `.claude/workflow-config.json`, else the plan's verification commands. This is the ticket's one full-suite run: a break shows up at the ticket that caused it, before its commit. A verify command wrapped in `rubric cached` reuses a run of the same command on the same code, so a retry after a commit-hook failure is free.

Then check that every script the RED and GREEN commands run is in the repo, committed already or staged for this commit (with the ticket's tests, or under the spec's `review/` folder), never a scratch path such as `/tmp`, `$TMPDIR` or a session scratchpad: a reboot deletes it, and `rubric check` can't rerun it later.

A check that fails: attended, report it and stop, so the owner can fix and rerun; goal mode, `rubric block <ticket> "<check> failed: <one line>"`.

## Step 3: Update the plan

In the spec's `implementation-plan.md`, set the ticket's Completion Status row:

| Column | Value |
|--------|-------|
| Status | Done |
| Completed Date | Today, `YYYY-MM-DD` |
| Notes | One line, in the form for the ticket's `Type:` below |

| Type | Notes |
|------|-------|
| `test` | RED `<cmd>` exit <n> (<f> of <n> failed; controls: <names or none>); GREEN `<cmd>` exit 0; <deviation> |
| `test-gap` | The same, with RED run against the mutant |
| `stand-in` | RED (stand-in) `<cmd>`: <output before>; GREEN <output after>; <deviation> |
| `refactor` | refactor: `<suite>` green before and after; <metric> <before> to <after>; <deviation> |

Keep Notes to that one line, with the deviation in ten words or fewer, or `none` when there is none: every later ticket reads this table, and details go in the commit body. The table holds no SHAs: the row is committed with the ticket, so `git log --grep "Ticket: <id>"` finds it. `spec:complete` writes `delivered by <ticket>` for a Blocked ticket a fix ticket delivered. `rubric check` shows each Done row out of its form in its `done-notes` record, which never fails a run. Leave Proposed tracker changes and Open questions entries from `ticket:execute` in place, and any row it added to `## Changed during the run` in the spec's `assumptions.md`; they go in the same commit.

## Step 4: Commit

Stage the ticket's changes, the plan and the spec's `assumptions.md` when `ticket:execute` added a row to it, and commit them in the same commit:

```
<type>(<scope>): <summary>

<what changed and why, in two to four lines>

Ticket: <id>
```

- Use the project's conventional commit types and any trailers the project requires after `Ticket:`.
- Keep `Ticket:` and every other trailer (`Co-Authored-By:`, `Signed-off-by:`, any line the project or the session adds) in one final block with no blank line between them. Git reads only the last paragraph as trailers, so a separate attribution paragraph hides `Ticket:` from `git log --format='%(trailers)'`.
- Never put a Linear issue ID or a Jira `#transition` token in the subject or body; the `Ticket: <id>` trailer is the only reference.
- Attended checkpoint: show the message and the staged file list, and commit on the owner's yes.

Run the project's commit hooks; never skip them. When a hook fails, fix the cause and commit again; after three failures, attended stop and report, goal mode `rubric block <ticket> "commit hook: <one line>"` (the commit never happened, so the block can restore the tree).

## Output

```markdown
## <ticket> complete

| Check | Exit |
|-------|------|
| ticket's tests | 0 |
| <verify command> | 0 |

**Commit:** <short SHA> <subject>
**Completion Status:** Done, <notes line>
**Next:** <next ticket in Execution Order, or `spec:review <spec-name>` when every ticket is Done or Blocked>
```

## Rules

- No tracker writes and no status moves. Tracker status changes only in `spec:complete`.
- One commit per ticket, holding the work and the Completion Status row.
- Never push.

[Documentation](https://jeffallan.github.io/claude-skills/workflows/ticket-complete/)
