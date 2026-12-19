# Goal Runs

A goal run works through a spec's tickets on its own: one ticket at a time, a failing test first, one commit per ticket, and no writes outside your repo. This page covers how to launch one, what it does when something goes wrong, and how to check its result.

---

## Launching

`spec:create` prints two commands for the spec's `goal-prompt.md`. Pick one per run. To print either again later, run `rubric launch <spec-name>` for the whole spec or `rubric launch <spec-name> --batch` for the next batch. Both `rubric launch` and `rubric run-batches` refuse, with the install page, when `uv` is not on your PATH: the run calls rubric through `uv run`, and without it would stop at its first call.

- **Whole spec:** one session works every ticket, across as many compactions as it needs.
- **Next batch:** the next few tickets that are neither Done nor Blocked (`goal.batchSize`, default 3), then it stops. A check in the goal prompt marked as needing a ticket outside the batch counts as skipped, and the run's final message names it as skipped. Run `/compact` and launch the next batch in the same session, or start a fresh one; the run picks up from the plan and `git log` either way.

For batches without anyone watching, `rubric run-batches <spec-name>` runs the batches headless, each in a fresh `claude -p` process with no `--resume` and no `/compact`; each batch rebuilds its state from the plan and `git log`. `rubric` is the runtime that ships inside the plugin, `runtime/rubric.pyz`; `spec:create` prints the full command with your plugin's path. `rubric launch` builds its output from the same flags `rubric run-batches` passes, your `goal.extraArgs`, `goal.deny` and `goal.allow` included. Both commands print a `warning:` line when `goal.permissionMode` is not `auto` or `goal.extraArgs` is not empty, and refuse a setting that would build a wrong command, such as a `goal.deny` written as one string or a batch size below 1.

Each launch starts a **new** session. Never paste the `/goal` line into a session that's already running: the denies below only apply to the session they start.

## What a launch denies

Every launch command passes `--disallowedTools` for each write the run must not make:

- `AskUserQuestion`, since nobody is there to answer
- `git push` and `git tag`
- PR writes (`gh pr create`, `merge`, `comment`, `review`, `edit`, `close`, `reopen`, `ready`) and issue writes (`gh issue create`, `edit`, `close`, `comment`, `reopen`, `delete`, `transfer`)
- `gh api` with a method flag, fields or `--input`, attached or not, which covers every way it sends a write, including GraphQL mutations. GraphQL reads are denied too; a goal run reads through `gh issue` and `gh pr`
- every `gh project` write (reads such as `item-list` and `view` stay allowed) and `gh release`
- `rubric decide` and `rubric decisions import` (and the `guard` forms an older plugin version still answers), because only you record owner decisions. This deny is what stops a goal run from recording one. Record your decisions from a separate attended session
- `git rebase`, `git reset` and `git commit --amend`, since a run never rewrites history
- `git config` (the rule `Bash(git config:*)`), since `branch.<name>.specBase`, which `spec:triage` records, sets the base `rubric check` and `rubric metrics` compare the branch against
- `ScheduleWakeup`, `CronCreate` and `RemoteTrigger`, so nothing starts work after the run ends
- the tracker MCP write tools you list in `goal.deny`
- edits with Claude's file tools under `text.ticketsDir` when you set it, so the run can't rewrite a ticket file. The rule is relative to the checkout root, which is why the launch command starts with `cd "$(git rev-parse --show-toplevel)" &&`. A shell command that writes there is not denied

Reads stay allowed. The launch also passes one `--allowedTools` per `goal.allow` entry, `Skill` by default, so a headless session can load the skills each ticket's `Skill:` line names.

## The goal condition

The `/goal` line is the condition the goal evaluator checks after every turn: every ticket is Done or Blocked with its reason in the plan's Completion Status table and the latest message shows that table, or the latest message starts with `BLOCKED:` and names a stop from `<stops>`. Nothing else decides the stop. The evaluator reads only the transcript, and earlier conditions that asked it to weigh test output or trace each acceptance criterion kept finished runs looping. A Blocked ticket is a normal finish and needs no `BLOCKED:` line. A condition such as "Read the goal prompt" would be met as soon as the file was read, ending the run after one turn, which is why the line names an end state.

The goal prompt records its start commit, and the review counts the run's commits from there, so earlier commits on the branch never upset a later run.

## After the last ticket

The goal prompt's `<finish>` steps run once no ticket is Pending: commit any Blocked rows left in the plan, compile `docs/current-state.json` in a commit of its own when `rubric current-state --check` says it is stale, run once the verify commands `rubric check` does not run (those that are not the test suite) and report them, run `spec:review`, which grades the branch, runs one fix round when the code fails, updates the docs once it passes, writes `review/result.md` and stops before the owner's call, and send one notification (`PushNotification`: a desktop alert, and a phone push when Remote Control is connected). A failing check is reported, never fixed there.

A gate that still fails after the fix round goes into `review/result.md`'s Blocked table. The run's final report starts with the plan's Completion Status table, then lists the blocked tickets and the review result with its failed and not measured records. Then you open `spec:review` in a fresh session. It sees the result is already recorded at the branch head and asks one question. Accept is offered only when the result is `passed`; otherwise you choose refine or stop. Accept records your ruling on every Blocked ticket and changed assumption and moves on to `spec:complete`. Refine routes each item to a fix ticket, a Feature Forge interview, or `discovery:create`.

## When something goes wrong

**A stuck ticket doesn't stop the run.** When a ticket's steps would have to change, a prerequisite is missing, three attempts at the same problem fail, or a question can't be answered, the run blocks that ticket:

```bash
rubric block <ticket> "<reason>"
```

This saves the ticket's changes to `.git/rubric/blocked/<ticket>.patch` (new files go in a tarball beside it), resets the tree to HEAD, where the ticket started, and marks the ticket Blocked in the plan in a commit of its own. Tickets that depend on it are marked "depends on" it, and the run carries on with everything else. To pick a blocked ticket back up, rerun `spec:create <spec-name>` attended. It sets the ticket's row back to Pending, keeps every Done row, adds a rerun row to the Execution Order, rewrites the ticket's section when its steps or planned failing test were wrong, and names the saved work in the goal prompt's hard rules. The run then starts from that work: it unpacks what it needs from `<ticket>-untracked.tar.gz`, runs RED, then applies `git apply -3 <git-dir>/rubric/blocked/<ticket>.patch`, resolving conflicts toward the text later tickets wrote. When the block dropped edits to `assumptions.md` other than the rows the ticket added, it saved the ticket's copy as `<ticket>-assumptions.md` under `<git-dir>/rubric/blocked/`, beside the patch, and the `saved:` line it prints names that file. Don't apply the patch before launching: `ticket:execute` needs a clean tree.

**Questions wait for you.** If a ticket or a skill needs an answer the run can't get, the question goes into the plan's Open questions and the ticket is Blocked, with a Notes cell that starts `question:`. The run never picks a default for you.

**Refusal naming a changed planning row.** The planning table at the top of the spec's `assumptions.md` is the record of the assumptions check, and a ticket records a changed assumption under `## Changed during the run` instead. When the plan commit, in `rubric block` or after the last batch of `rubric run-batches`, finds a planning row edited, deleted or added against HEAD, it commits nothing and its error names the row: `<path> changes planning row <ID> that HEAD has; nothing was committed`.

**New issues aren't worked.** Anything the run notices that's outside the spec goes into the plan's Proposed tracker changes, with an example, the files involved and a duplicate check. `spec:complete` offers to file them later.

**Nothing watches a ticket while it runs.** The ticket guard and its hooks were removed in v0.6.0, so no hook freezes tests or re-runs GREEN during the run. The checks below and `rubric check` in `spec:review` take their place.

**`BLOCKED:` is for the whole spec.** A run ends with `BLOCKED:` only when nothing more can be done: the environment won't build, the sources contradict each other on something every ticket needs, and the like. A run where only blocked tickets remain finishes normally and lists them first in its report.

## What keeps a run honest

The ticket commands check each ticket as it goes, and `spec:review` checks the finished branch.

| Check | When | What it catches |
|-------|------|-----------------|
| Clean start | `ticket:execute` | Leftovers from another ticket |
| RED | Before any implementation edit | A test that never failed, or failed only because it couldn't import. The run keeps the failing command and its exit code for the ticket's row |
| GREEN | After the implementation | The ticket's tests still failing |
| Rerun | `ticket:complete` | The ticket's tests or the project's `verify` commands failing before the commit (a goal run runs only `verify`, whose suite holds the ticket's tests), and a RED or GREEN command that runs a script outside the repo |
| `Ticket:` trailer | Every ticket commit | Work that can't be traced to a ticket |
| RED at the parent | `rubric check`, in `spec:review` | A RED test that passes without the ticket's change, or one the ticket's own commit weakened |

Owner decisions sit in `ticket-guard/decisions.jsonl` in the repository's common git directory, so every worktree reads the same ones; nothing there is committed until `rubric decisions export` copies a spec's decisions to its `review/decisions.jsonl`. A goal run can't record one through rubric: the launch denies `rubric decide` and `rubric decisions import` in every form. The launch no longer denies edit-tool writes to that folder, because no check reads the store since v0.6.0; an edit there would change no gate.

## Upgrading mid-spec from v0.5.4

A spec planned or started under v0.5.4 keeps working after the update, with these differences:

1. **A saved goal prompt or script that calls `guard`.** The plugin no longer ships `guard`: its one-release shim ended after v0.6.0. Call `rubric <command>` for a command that moved (`tally`, `plan-check`, `metrics`, `launch`, `run-batches`, `decide`, `decisions`, `docs-check`, `docs-drift`, `current-state`, `spec-status`, `spec-index`, `block`), with the same arguments. Drop a call to a removed command (`marker`, `run`, `rerun`, `red-replay`, `tamper-scan`, `summary`, `rollup`, `docs-affected`, `docs-checked`, `docs-waivers`, `test-files`, `commit-plan`, `allow-rewrite`).
2. **The gate.** The review gate is gone with nothing in its place: a script that waited on it must run `spec:review`, then `spec:complete`.
3. **The old marker.** `spec:status` prints a warning when `.git/ticket-guard/marker.json` is still there, with the `rm` command that deletes it. Nothing reads the file, so deleting it is safe; leaving it changes nothing either.
4. **Settings.** Rename `guard.testPatterns` to `rubric.testPatterns` in `.claude/workflow-config.json` and commit it. rubric no longer reads the old key, so until you rename it the default test convention applies. `guard.markerWarnHours`, `guard.greenFailLimit` and `guard.verifyWarnSeconds` are ignored, and you can delete them.
5. **Hook entries.** The plugin no longer ships hooks or `guard.pyz`. Remove any hook line you copied into your own settings that runs `guard` with `hook`; it now fails to start.

## Checking a run

Judge a run by its final message, never by its exit code. A headless run can exit successfully after hitting the Stop-hook limit with the goal unmet. The final message either shows the Completion Status table with every ticket Done or Blocked, or starts with `BLOCKED:`. Whether the work is good is the review's call and yours.

`rubric block` commits each Blocked row as it writes it. A row it could not commit stays staged; commit it before `spec:review`, which needs a clean tree.

## The spec index

`docs/specs/INDEX.md` lists every spec with its status, discovery topics, feature areas and predecessors. It's generated from four header lines at the top of each `overview.md`:

```
**Spec:** <spec-name>
**Discovery:** <topic>, <topic>
**After:** <spec-name>
**Feature areas:** <area>, <area>
```

`rubric spec-index` rewrites it, and `--check` fails when it's out of date or a name doesn't match a spec or a topic. `spec:create` and `spec:complete` run it whenever they change a header or move a spec, so you never edit the index by hand.
