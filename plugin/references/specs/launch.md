# Goal Launch Commands

How `spec:create`, `spec:review` and `spec:complete` print the commands that start a goal run over a spec's `goal-prompt.md`. A goal run is never started by pasting `/goal` into a running session: each launch command starts a new session with the writes-only deny set, so the denies hold for the whole run, compactions included.

The goal-run session is for the run only. `/goal clear` ends the goal but keeps the session's `--disallowedTools` flags, so `AskUserQuestion`, `rubric decide` and tracker writes stay denied for as long as the session lives. Do the attended work that follows a run (`spec:review` and its triage, fix-round decisions, `spec:complete`, an attended `intake` run) in a fresh session started with only `--plugin-dir` and your usual permission mode.

## The runtime

The workflow runtime is bundled with the plugin as `runtime/rubric.pyz`, versioned with it. Commands, references, templates and spec files write it as `rubric <command>`; the calling command runs it as `uv run -q --no-project --python ">=3.11" "${CLAUDE_PLUGIN_ROOT}/runtime/rubric.pyz" <command>`. A spec file never holds the plugin path, which differs per machine. Workflow users need uv, which supplies Python 3.11 or later when the machine lacks it.

## The kickoff lines

The text after `/goal` is the condition the goal evaluator checks after every turn, so it names the end state and the stop clause, never "Read the file". The end state is the plan's Completion Status table and nothing else. The evaluator reads only the transcript, so a condition that asks it to weigh evidence (test output, a trace of each acceptance criterion, the shape of `git log`) can be argued without end and keeps the run from stopping. Evidence goes to the owner: the run's `<finish>` steps run `spec:review` and send a notification, and the owner judges the result. A condition such as "Read goal-prompt.md" is met as soon as the file is read, and the run ends after one turn.

**Whole spec**, one run across compactions:

```
/goal Every ticket in <specsRoot>/todo/<spec-name>/goal-prompt.md is Done or Blocked with its reason in the Completion Status table of the plan beside it, and your latest message shows that table, or your latest message starts with BLOCKED: and names a spec-wide stop from <stops> in that file. A Blocked ticket is a normal finish: it needs no BLOCKED: line. Nothing else decides the stop: test results, the report and review findings are reported for the owner, never judged here. Read that file first, and again after any compaction.
```

**Next batch**, the next N tickets that are neither Done nor Blocked, in Execution Order. N is `goal.batchSize` in `.claude/workflow-config.json`, default 3. The line names the batch's tickets:

```
/goal The next batch in <specsRoot>/todo/<spec-name>/goal-prompt.md (tickets <T1>, <T2>, <T3>) is each Done or Blocked with its reason in the Completion Status table of the plan beside it, and your latest message shows that table, or your latest message starts with BLOCKED: and names a spec-wide stop from <stops> in that file. A Blocked ticket is a normal finish: it needs no BLOCKED: line. Nothing else decides the stop: test results, the report and review findings are reported for the owner, never judged here. Do only these tickets, in Execution Order, then stop. Read that file first, and again after any compaction.
```

After a batch, the owner runs `/compact` and launches the next batch in the same session (`claude --resume <session> ...`), or starts a fresh session the same way. Claude cannot run `/compact` on itself.

## The deny set

Every launch carries these rules, each as its own `--disallowedTools` argument. They deny writes and self-scheduling only; reads stay allowed, since the frozen-scope duplicate check reads open tickets.

| Rule | Blocks |
|------|--------|
| `AskUserQuestion` | Questions nobody is there to answer; the run records them as open questions instead |
| `Bash(git push:*)`, `Bash(git tag:*)` | Publishing the branch or a tag |
| `Bash(gh pr create:*)`, `Bash(gh pr merge:*)`, `Bash(gh pr comment:*)`, `Bash(gh pr review:*)`, `Bash(gh pr edit:*)`, `Bash(gh pr close:*)`, `Bash(gh pr reopen:*)`, `Bash(gh pr ready:*)` | PR writes |
| `Bash(gh issue create:*)`, `Bash(gh issue edit:*)`, `Bash(gh issue close:*)`, `Bash(gh issue comment:*)`, `Bash(gh issue reopen:*)`, `Bash(gh issue delete:*)`, `Bash(gh issue transfer:*)` | Issue writes |
| `Bash(gh api -X*)`, `Bash(gh api * -X*)`, `Bash(gh api -f*)`, `Bash(gh api * -f*)`, `Bash(gh api -F*)`, `Bash(gh api * -F*)`, `Bash(gh api --method*)`, `Bash(gh api * --method*)`, `Bash(gh api --field*)`, `Bash(gh api * --field*)`, `Bash(gh api --raw-field*)`, `Bash(gh api * --raw-field*)`, `Bash(gh api --input*)`, `Bash(gh api * --input*)` | API writes, in every form `gh api` accepts: a method flag anywhere, attached or not (`-X POST`, `-XPOST`, `--method=POST`), and fields or `--input`, which make the request a POST. GraphQL mutations go through `-f query=`. Reads with fields (a GraphQL query, `-X GET`) match too: attended they ask, and a goal run, which is denied them, reads through `gh issue view`, `gh issue list` and `gh pr view` |
| `Bash(gh project close:*)`, `Bash(gh project copy:*)`, `Bash(gh project create:*)`, `Bash(gh project delete:*)`, `Bash(gh project edit:*)`, `Bash(gh project field-create:*)`, `Bash(gh project field-delete:*)`, `Bash(gh project item-add:*)`, `Bash(gh project item-archive:*)`, `Bash(gh project item-create:*)`, `Bash(gh project item-delete:*)`, `Bash(gh project item-edit:*)`, `Bash(gh project link:*)`, `Bash(gh project mark-template:*)`, `Bash(gh project unlink:*)`, `Bash(gh release:*)` | Project writes and releases; Project reads (`list`, `view`, `field-list`, `item-list`) stay allowed |
| `Bash(*guard.pyz* decide *)`, `Bash(*ticket_guard* decide *)`, `Bash(*runtime* decide *)`, `Bash(*rubric decide *)`, `Bash(*guard decide *)`, `Bash(*guard.pyz* decisions import*)`, `Bash(*ticket_guard* decisions import*)`, `Bash(*runtime* decisions import*)`, `Bash(*rubric decisions import*)`, `Bash(*guard decisions import*)` | Owner-only decisions; a goal run must never record its own, or import an exported file it could have edited |
| `Bash(git rebase:*)`, `Bash(git reset:*)`, `Bash(git commit --amend:*)` | Rewriting history. A goal run never removes, squashes or amends a commit; a ticket found wrong after its commit stays committed and goes in the final report |
| `Bash(git config:*)` | Changing the review base. `branch.<name>.specBase`, which `spec:triage` records, decides the merge base `rubric check` and `rubric metrics` compare against, so a goal run never sets it |
| `ScheduleWakeup`, `CronCreate`, `RemoteTrigger` | Self-scheduling (these also back the `/loop` skill). A wakeup, cron job or remote trigger would start work after the run ends, with nobody watching it |
| Each tool name in `goal.deny` | The tracker MCP server's write tools, listed per project in `.claude/workflow-config.json` |
| `Edit(./<text.ticketsDir>/**)` when `text.ticketsDir` is set | Edit-tool writes to the text tracker's ticket files. The rule is repo-relative: `./` resolves against the folder `claude` starts in, so the launch command starts with `cd "$(git rev-parse --show-toplevel)" &&`, and an outside caller starts `claude` from the checkout root. `rubric launch`, `rubric run-batches` and `rubric next` refuse a `text.ticketsDir` that is absolute, holds a `..` part or names the root itself. `Edit(...)` covers every built-in file-editing tool. A shell redirect is not covered, as the hook these rules replace did not see shell writes either. There is no rule for the decision store: no check reads it since v0.6.0, and `decide` and `decisions import` stay denied above |

## The allow rule

Every launch also carries one `--allowedTools` per `goal.allow` entry, which defaults to `["Skill"]`. Without it a headless or goal session can be denied the Skill tool, and the skills the plan's `Skill:` lines name never load.

## The launch commands

`spec:create` prints both by running `rubric launch <spec-name>` and `rubric launch <spec-name> --batch`, which build each command from the flags `rubric run-batches` passes, and the owner picks one per run. The example below shows the shape of that output; never fill it in by hand. When the project signs commits, launch from a shell where signing works (`ssh-add -l` lists the key): a new tmux window may not inherit `SSH_AUTH_SOCK`, and every commit in the run then fails or goes unsigned. `--allowedTools` and `--disallowedTools` each take a list of values, so without the `--` before the prompt they swallow it as one more rule and the session starts with no prompt. A launched session serves its run and nothing after it: start attended follow-up work in a fresh session without these flags. The command starts with `cd "$(git rev-parse --show-toplevel)" &&` because the ticketsDir rule is relative to the folder `claude` starts in; paste it whole.

```bash
# Whole spec
cd "$(git rev-parse --show-toplevel)" && claude \
  --permission-mode <goal.permissionMode, default auto> \
  <goal.extraArgs, such as --plugin-dir> \
  --allowedTools Skill \
  --disallowedTools AskUserQuestion \
  --disallowedTools 'Bash(git push:*)' --disallowedTools 'Bash(git tag:*)' \
  --disallowedTools 'Bash(gh pr create:*)' --disallowedTools 'Bash(gh pr merge:*)' \
  --disallowedTools 'Bash(gh pr comment:*)' --disallowedTools 'Bash(gh pr review:*)' \
  --disallowedTools 'Bash(gh pr edit:*)' --disallowedTools 'Bash(gh pr close:*)' \
  --disallowedTools 'Bash(gh pr reopen:*)' --disallowedTools 'Bash(gh pr ready:*)' \
  --disallowedTools 'Bash(gh issue create:*)' --disallowedTools 'Bash(gh issue edit:*)' \
  --disallowedTools 'Bash(gh issue close:*)' --disallowedTools 'Bash(gh issue comment:*)' \
  --disallowedTools 'Bash(gh issue reopen:*)' --disallowedTools 'Bash(gh issue delete:*)' \
  --disallowedTools 'Bash(gh issue transfer:*)' --disallowedTools 'Bash(gh api -X*)' \
  --disallowedTools 'Bash(gh api * -X*)' --disallowedTools 'Bash(gh api -f*)' \
  --disallowedTools 'Bash(gh api * -f*)' --disallowedTools 'Bash(gh api -F*)' \
  --disallowedTools 'Bash(gh api * -F*)' --disallowedTools 'Bash(gh api --method*)' \
  --disallowedTools 'Bash(gh api * --method*)' --disallowedTools 'Bash(gh api --field*)' \
  --disallowedTools 'Bash(gh api * --field*)' --disallowedTools 'Bash(gh api --raw-field*)' \
  --disallowedTools 'Bash(gh api * --raw-field*)' --disallowedTools 'Bash(gh api --input*)' \
  --disallowedTools 'Bash(gh api * --input*)' --disallowedTools 'Bash(gh project close:*)' \
  --disallowedTools 'Bash(gh project copy:*)' --disallowedTools 'Bash(gh project create:*)' \
  --disallowedTools 'Bash(gh project delete:*)' --disallowedTools 'Bash(gh project edit:*)' \
  --disallowedTools 'Bash(gh project field-create:*)' --disallowedTools 'Bash(gh project field-delete:*)' \
  --disallowedTools 'Bash(gh project item-add:*)' --disallowedTools 'Bash(gh project item-archive:*)' \
  --disallowedTools 'Bash(gh project item-create:*)' --disallowedTools 'Bash(gh project item-delete:*)' \
  --disallowedTools 'Bash(gh project item-edit:*)' --disallowedTools 'Bash(gh project link:*)' \
  --disallowedTools 'Bash(gh project mark-template:*)' --disallowedTools 'Bash(gh project unlink:*)' \
  --disallowedTools 'Bash(gh release:*)' \
  --disallowedTools 'Bash(*guard.pyz* decide *)' \
  --disallowedTools 'Bash(*ticket_guard* decide *)' \
  --disallowedTools 'Bash(*runtime* decide *)' \
  --disallowedTools 'Bash(*rubric decide *)' \
  --disallowedTools 'Bash(*guard decide *)' \
  --disallowedTools 'Bash(*guard.pyz* decisions import*)' \
  --disallowedTools 'Bash(*ticket_guard* decisions import*)' \
  --disallowedTools 'Bash(*runtime* decisions import*)' \
  --disallowedTools 'Bash(*rubric decisions import*)' \
  --disallowedTools 'Bash(*guard decisions import*)' \
  --disallowedTools 'Bash(git rebase:*)' --disallowedTools 'Bash(git reset:*)' \
  --disallowedTools 'Bash(git commit --amend:*)' \
  --disallowedTools 'Bash(git config:*)' \
  --disallowedTools ScheduleWakeup --disallowedTools CronCreate \
  --disallowedTools RemoteTrigger \
  <one --disallowedTools per goal.deny entry> \
  <--disallowedTools 'Edit(./<text.ticketsDir>/**)' when text.ticketsDir is set> \
  -- "/goal Every ticket in <specsRoot>/todo/<spec-name>/goal-prompt.md is Done or Blocked with its reason in the Completion Status table of the plan beside it, and your latest message shows that table, or your latest message starts with BLOCKED: and names a spec-wide stop from <stops> in that file. A Blocked ticket is a normal finish: it needs no BLOCKED: line. Nothing else decides the stop: test results, the report and review findings are reported for the owner, never judged here. Read that file first, and again after any compaction."

# Next batch: the same flags, with -- and the next-batch kickoff line as the last arguments
```

**Headless batches:** `rubric run-batches <spec-name>` runs the next-batch goal with the same deny set and allow rule (it adds `goal.deny` and `goal.allow` itself), with `--permission-mode` from `goal.permissionMode` (default `auto`; a headless session without one has every edit refused) and any `goal.extraArgs` such as `--plugin-dir`, judges each batch by its final message and the plan, starts each batch as a fresh `claude -p` process (no `--resume`, no `/compact`), repeats until every ticket is Done or Blocked, and commits Blocked rows left in the plan at the end. `--batch-size N` overrides `goal.batchSize`.

**Settings rubric checks:** `rubric launch` and `rubric run-batches` refuse these settings, each with one line that names it: a `goal.deny` or `goal.allow` that is neither empty nor a list of strings, a batch size below 1 from `--batch-size` or `goal.batchSize`, a `goal.batchSize` that is no number (one that reads as a number is rounded down; `rubric launch` reads the batch size only with `--batch`), and a `goal.extraArgs` entry that is exactly `--`. Both print a `warning:` line on stderr when `goal.permissionMode` is not `auto` and another when `goal.extraArgs` is not empty, each with the setting's value, so the owner sees that the command differs from the example above. The command on stdout stays the same and can still be pasted.

## Shared ask rules

Attended commands (`spec:triage`, `spec:create`, `spec:complete`) push, write PRs and write to the tracker, and the owner approves each write when Claude Code asks. The rules also ask before `ScheduleWakeup`, `CronCreate` and `RemoteTrigger`, which no workflow command may call ("No self-scheduling" in `unattended.md`), so a session that tries is stopped in front of the owner. `spec:create` proposes these rules for the project's shared `.claude/settings.json`; they ask, never deny, so attended work still runs:

```json
{
  "permissions": {
    "ask": [
      "Bash(git push:*)",
      "Bash(git tag:*)",
      "Bash(gh pr create:*)",
      "Bash(gh pr merge:*)",
      "Bash(gh pr comment:*)",
      "Bash(gh pr review:*)",
      "Bash(gh pr edit:*)",
      "Bash(gh pr close:*)",
      "Bash(gh pr reopen:*)",
      "Bash(gh pr ready:*)",
      "Bash(gh issue create:*)",
      "Bash(gh issue edit:*)",
      "Bash(gh issue close:*)",
      "Bash(gh issue comment:*)",
      "Bash(gh issue reopen:*)",
      "Bash(gh issue delete:*)",
      "Bash(gh issue transfer:*)",
      "Bash(gh api -X*)",
      "Bash(gh api * -X*)",
      "Bash(gh api -f*)",
      "Bash(gh api * -f*)",
      "Bash(gh api -F*)",
      "Bash(gh api * -F*)",
      "Bash(gh api --method*)",
      "Bash(gh api * --method*)",
      "Bash(gh api --field*)",
      "Bash(gh api * --field*)",
      "Bash(gh api --raw-field*)",
      "Bash(gh api * --raw-field*)",
      "Bash(gh api --input*)",
      "Bash(gh api * --input*)",
      "Bash(gh project close:*)",
      "Bash(gh project copy:*)",
      "Bash(gh project create:*)",
      "Bash(gh project delete:*)",
      "Bash(gh project edit:*)",
      "Bash(gh project field-create:*)",
      "Bash(gh project field-delete:*)",
      "Bash(gh project item-add:*)",
      "Bash(gh project item-archive:*)",
      "Bash(gh project item-create:*)",
      "Bash(gh project item-delete:*)",
      "Bash(gh project item-edit:*)",
      "Bash(gh project link:*)",
      "Bash(gh project mark-template:*)",
      "Bash(gh project unlink:*)",
      "Bash(gh release:*)",
      "Bash(*guard.pyz* decide *wontfix*)",
      "Bash(*guard.pyz* decide *accepted*)",
      "Bash(*guard.pyz* decide *answered*)",
      "Bash(*guard.pyz* decide *revoke*)",
      "Bash(*ticket_guard* decide *wontfix*)",
      "Bash(*ticket_guard* decide *accepted*)",
      "Bash(*ticket_guard* decide *answered*)",
      "Bash(*ticket_guard* decide *revoke*)",
      "Bash(*runtime* decide *wontfix*)",
      "Bash(*runtime* decide *accepted*)",
      "Bash(*runtime* decide *answered*)",
      "Bash(*runtime* decide *revoke*)",
      "Bash(*rubric decide *wontfix*)",
      "Bash(*rubric decide *accepted*)",
      "Bash(*rubric decide *answered*)",
      "Bash(*rubric decide *revoke*)",
      "Bash(*guard decide *wontfix*)",
      "Bash(*guard decide *accepted*)",
      "Bash(*guard decide *answered*)",
      "Bash(*guard decide *revoke*)",
      "Bash(*guard.pyz* decisions import*)",
      "Bash(*ticket_guard* decisions import*)",
      "Bash(*runtime* decisions import*)",
      "Bash(*rubric decisions import*)",
      "Bash(*guard decisions import*)",
      "ScheduleWakeup",
      "CronCreate",
      "RemoteTrigger"
    ]
  }
}
```

Each `decide` ask rule names one of the statuses `decide` accepts (`*accepted*` also covers `rejection-accepted`). Every decision carries a status, so each one still asks, while `rubric decide --help` runs without a prompt. The goal deny rules keep the broader `decide *` form, because in a goal run a missed deny costs more than a denied help call. The `*rubric decide` and `*rubric decisions import` rules catch the shell function `rubric` the commands define and `python -m rubric`; `<plugin>/runtime/rubric.pyz` already matches the `*runtime*` rules. The `guard.pyz`, `ticket_guard` and `*guard decide` and `*guard decisions import` rules stay after the `guard` shim was removed: an older plugin version's `guard.pyz`, or a `guard()` shell function that calls it, still writes the same decision store.

Add the tracker MCP server's write tools (the same names as `goal.deny`). Never put `AskUserQuestion` or the goal deny rules in shared settings: a deny there would break Feature Forge interviews and every attended command.

## Judging a run

Judge every run by its final message, never by its exit status. A headless goal run can exit `success` after the Stop-hook block cap with the goal unmet. The final message either shows the Completion Status table with every ticket Done or Blocked, or starts with `BLOCKED:` and names a stop. Whether the work is good is the review's call and the owner's, not the run's.

## Blocked rows left uncommitted

`rubric block` commits the Blocked row on its own, as `docs(<spec-name>): record Blocked rows in the plan`, so the row never lands in another ticket's commit. The same commit carries the spec's `assumptions.md` when the blocked ticket had added a row to it. It leaves the row staged and uncommitted only when the commit fails. A whole-spec run commits what's left in its `<finish>` steps, and `rubric run-batches` does it after its last batch. That commit refuses, and commits nothing, when files other than the plan and `assumptions.md` are dirty, or when `assumptions.md` is deleted, lacks a changed-assumption row that HEAD has, or changes a row of its planning table (the one with the Verdict column).
