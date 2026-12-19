# Unattended Rules

How the workflow commands behave when nobody is there to answer: inside a `/goal` run, including the headless batches of `rubric run-batches`, whose every prompt starts with `/goal`. Goal runs launch with `AskUserQuestion` and every write denied for that session (`references/specs/launch.md`), so these rules and the deny set back each other up.

## Which rules apply

| Session | Mode |
|---------|------|
| A goal is active | Goal mode: the rules in this file |
| No goal, `AskUserQuestion` available | Attended |
| No goal, `AskUserQuestion` unavailable | Neither: the wrong-session stop below |

A goal is active when the session was started with `/goal`, or the goal prompt is running the command (it says "under its unattended rules"). A missing `AskUserQuestion` alone never means goal mode.

**The wrong-session stop.** `AskUserQuestion` unavailable with no goal active almost always means a goal-run session was kept for attended work: `/goal clear` ends the goal, but the `--disallowedTools` flags from the launch command last for the whole session. Never fall back to unattended rules then. Run the command's steps up to its first one that needs the owner, write nothing from that step on, and end the turn with `BLOCKED: <command> needs an attended session`, then tell the owner: this session was launched with the goal-run flags (or otherwise denies `AskUserQuestion`); start a new session with only `--plugin-dir` and the usual permission mode, and rerun `<command>`.

## No self-scheduling

In every mode, attended or goal, workflow commands never schedule wakeups, loops, cron jobs or remote triggers: no `ScheduleWakeup`, `CronCreate`, `RemoteTrigger` or `/loop` skill. A step that waits on something (CI, a reviewer, a fix round, a recheck) ends the turn and tells the owner what to rerun and when. A step that waits on its own subagents waits for their notifications and schedules no fallback in case one never reports back. Goal launches deny these tools as well, and the shared ask rules in `launch.md` make an attended session ask first.

## Two kinds of command

| Kind | Commands | Under a goal |
|------|----------|--------------|
| Ticket commands | `ticket:execute`, `ticket:complete` | Run under the unattended rules below |
| Attended-only commands | `discovery:approve`, `spec:triage`, `spec:create`, the attended fix-round question in `spec:review` (bound the check, document the limit or stop), `spec:complete`, `common-ground` (but `--list`), the config wizard | Write nothing and end with `BLOCKED:` |

`discovery:create` writes only local files; under a goal it skips interviews and records open questions instead. `discovery:approve`, synthesis included, is attended only. `spec:diff` writes nothing and runs the same in both modes. `spec:current` under a goal changes no doc: it compiles `docs/current-state.json` from the system description as it stands and reports the proposed description changes as pending.

## The attended-only guard

Each attended-only command checks this before its first write:

> When a goal is active, write nothing. Print what the command would have done as a read-only proposal, then end the turn with `BLOCKED: <command> needs the owner`, followed by `git status --short`. When `AskUserQuestion` is unavailable and no goal is active, take the wrong-session stop instead.

"Write" covers files, commits, branches, tracker calls and PR calls. Nothing about this guard is checked by a hook; the launch-scoped denies stop the writes even when the guard is missed.

## Ticket commands under unattended rules

The ticket commands take their mode from the caller: the goal prompt's per-ticket loop says "under its unattended rules". Under these rules:

- **Never call `AskUserQuestion`,** and never wait for an answer. Skip every attended checkpoint (approach confirmation, commit message review).
- **No tracker writes,** attended or not. Neither ticket command calls any adapter write operation, and neither moves a ticket's status. Commits reference the ticket with a neutral `Ticket: <id>` trailer, never a Linear issue ID or a Jira `#transition` token.
- **RED first.** The failing test, run and shown failing, comes before any implementation edit.
- **Never rewrite history.** No `git rebase`, `git reset`, `git commit --amend` or squash, even to tidy the commit count. A ticket found wrong after its commit stays committed: report it as a deviation, add it to Open questions, and let `spec:review` handle it. Goal launches deny these commands.
- **Subagents only read** and return text. Every edit happens in the main session. This holds during ticket work; outside it, the writing agents of `intake` follow "Agents and commits" in `commands/intake.md`.
- **Frozen scope.** Never work a new issue found during the ticket. Append it to the plan's Proposed tracker changes (title, plain-language example, file references, duplicate check against open tickets) and carry on with the ticket.
- **A wrong assumption is recorded, never worked around in silence.** When the code shows that an assumption in the spec's `assumptions.md` is false, or that the spec relied on one nobody listed, and the ticket still fits its steps, append a row to that file's `## Changed during the run` table and carry on (`references/specs/assumptions.md`). The owner rules on each row in `spec:review`. When the steps would have to change, block the ticket and name the assumption in the reason.
- **Questions are collected, never defaulted.** When the ticket or a skill needs an answer the run can't get, block the ticket with `rubric block <ticket> "question: <question>" --question "<question>"`, which writes the Blocked row and the plan's Open questions row in one commit.

## Blocking a ticket

A ticket that can't be finished is blocked through the runtime, never by hand:

```bash
rubric block <ticket> "<reason>"
```

It saves the diff against HEAD to `$(git rev-parse --git-dir)/rubric/blocked/<ticket>.patch` and new untracked files to `<ticket>-untracked.tar.gz` beside it, proves the patch applies to HEAD before anything changes, resets the tree to HEAD, writes the Blocked row with the reason and commits the plan on its own, as `docs(<spec-name>): record Blocked rows in the plan`. Of the spec's `assumptions.md` it keeps the `Changed during the run` rows the ticket added and restores the rest, saving the ticket's copy as `<ticket>-assumptions.md` beside the patch when the restore drops anything else, and commits the file with the row, so a row the ticket recorded survives the block. `--question "<question>"` adds the plan's Open questions row in the same commit. Nothing that predates the ticket is touched, and the work can be re-applied later with `git apply -3` and the tarball. It refuses, before changing anything, for a ticket with no row in the Completion Status table, and for a `--start <sha>` that is not HEAD. When the commit fails, the work stays saved and the Blocked row stays staged: commit it once the cause is fixed.

Block a ticket when:

- Its steps would have to change, or an acceptance criterion contradicts the spec.
- Access or a prerequisite is missing, or a needed action is denied.
- Three attempts at the same problem have failed.
- A skill or the ticket needs an answer nobody can give (`rubric block <ticket> "question: <question>" --question "<question>"`).

Then mark every ticket that depends on it:

```bash
rubric block <dependent> "depends on <blocked ticket>"
```

and continue with the next ticket that doesn't depend on a blocked one. A run where only blocked tickets remain finishes normally: its final report lists the blocked tickets and the open questions first.

## `BLOCKED:` is for spec-wide stops

End the turn with `BLOCKED: <stop>`, what is needed, and `git status --short` only for a stop the goal prompt lists in `<stops>`, or one that makes every remaining ticket pointless: the environment won't build or run tests, the sources contradict each other on something every ticket depends on, or `rubric block` refuses. When Bash is denied, say so in place of `git status --short`. A single stuck ticket is never a `BLOCKED:` stop.

## Owner-only actions

Some flags and commands record owner decisions. A run under unattended rules never uses them:

- `rubric decide` and `rubric decisions import` (denied in goal launches).

## Attended runs

Attended, the ticket commands keep their checkpoints: confirm the approach before writing tests, ask before any deviation, and show the commit message before committing. The rules on tracker writes, RED first, frozen scope and read-only subagents are the same in both modes.
