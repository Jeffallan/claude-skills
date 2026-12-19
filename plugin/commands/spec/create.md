---
name: create
description: Plan one spec as overview, implementation plan and goal prompt on its spec branch, and print its goal launch commands
argument-hint: "<spec-name>"
---

# Spec Create

Plan one spec that `spec:triage` grouped. Write `overview.md` first, with a Readiness table that checks every ticket against the code; it also checks what the spec assumes about the current system and records the result in `assumptions.md`. After the owner approves the overview, write `implementation-plan.md` and `goal-prompt.md`, commit them all on the spec branch, and print the two launch commands. Rerunning picks up at the plan when an approved `overview.md` already exists, so plans can be regenerated. A rerun is also how a Blocked ticket reopens: the regenerated plan sets its row back to Pending, keeps every Done row, adds a rerun Execution Order row and names its saved work under `<git-dir>/rubric/blocked/` (`git apply -3`) in the goal prompt's hard rules.

## Unattended guard

Attended only. Read `${CLAUDE_PLUGIN_ROOT}/references/specs/unattended.md`. When a goal is active, write nothing: print the proposed overview and end with `BLOCKED: spec:create needs the owner's approval`. When `AskUserQuestion` is unavailable and no goal is active, take that file's wrong-session stop.

## Setup

`rubric <command>` below means `uv run -q --no-project --python ">=3.11" "${CLAUDE_PLUGIN_ROOT}/runtime/rubric.pyz" <command>`, the review checks bundled with this plugin. Type it out each time, or define a shell function (`rubric() { uv run -q --no-project --python ">=3.11" "${CLAUDE_PLUGIN_ROOT}/runtime/rubric.pyz" "$@"; }`); a variable holding the command fails in zsh, which doesn't split it into words.

First run `command -v uv`. When it prints nothing, stop before anything else and tell the owner to install uv (https://docs.astral.sh/uv/getting-started/installation/): every `rubric` call below goes through it, and so does every call the goal run makes, so a run started without it stops at its first `rubric` call. `rubric launch` and `rubric run-batches` refuse without it too.

1. Read `.claude/workflow-config.json` (the config wizard in `${CLAUDE_PLUGIN_ROOT}/references/adapters/operations.md` runs when it is missing) and load the tracker's adapter file.
2. Read `${CLAUDE_PLUGIN_ROOT}/references/specs/layout.md` and `<specsRoot>/INDEX.md`. Earlier specs and topics with the same feature areas are context for this one.
3. Read the group's `After:` line. When the predecessor has not merged into the default branch, refuse and name it, unless the owner overrides.
4. Check out `spec/<spec-name>` (made by `spec:triage`; when missing, send the owner back to triage). The working tree must be clean. When the predecessor has merged, rebase onto the branch the spec was cut from first: `base=$(git config --get branch.spec/<spec-name>.specBase || echo <default-branch>)`, then `git fetch origin && git rebase origin/$base` (or `git rebase $base` when the remote has no such branch).
5. List the spec's tickets with `list-spec-tickets` and `read` each one.
6. Run `rubric current-state --check` and keep its first word for Step 3. On `stale`, stop before any agent starts: the compiled state no longer matches the system description, the findings or `rubric docs-drift`, and a check against it flags the wrong tickets. Tell the owner to run `spec:current` on the default branch, rebase this branch onto it (it has no plan commit yet) and rerun. `fresh` and `missing` continue; a `warning:` line under `fresh` goes to the owner with the overview and never stops the command.

## Step 1: Codebase analysis

Start `fullstack-dev-skills:code-reader` agents with this brief shape:

```
Use the fullstack-dev-skills:<skill> skill to <task>.
Read: the tickets below and the code under <paths>.
Return: <exact format>. Do not write files or change the tracker.
End your report with the skills you loaded.
```

| Subagent | When | Task |
|----------|------|------|
| `spec-miner` | Always | Map affected code, patterns and test conventions; inventory reusable utilities, components and shared modules (Reuse); list debt in the touched files (Debt in scope) |
| `architecture-designer` | The spec changes system structure | Design constraints and integration points |
| `security-reviewer` | It touches auth or sensitive data | Security requirements |
| `api-designer` | It touches routes, schemas, public interfaces or third-party integrations | API design constraints |
| `code-documenter` | The docs root (`docsRoot`, default `docs`) holds docs outside the specs root | Per ticket, the docs it will affect: each doc citing a symbol the ticket changes (`` `path::symbol` ``), plus the docs those name in their `related:` frontmatter, one hop. Return the doc paths with the cited symbol or link that puts each on the list |

They only read: start every subagent the table calls for in one message so they run together. Rerun a subagent whose report doesn't list the skill it was told to load.

## Step 2: Readiness

Check every ticket against the code before planning it, and sort it:

| Readiness | When | Evidence column |
|-----------|------|-----------------|
| Ready | Acceptance criteria can be written and nothing blocks it | Why it can be planned now |
| Blocked: question | Someone must answer something first | The exact question and who can answer |
| Blocked: decision | The owner must choose between options | The decision and its options |
| Blocked: needs-spec | The ticket lacks what's needed to plan it | What is missing |
| Already done | The code already does it | Commit SHA and the check: `git log --grep "<id or key phrase>"`, `git grep "<symbol>"`, `git merge-base --is-ancestor <sha> HEAD` |

Already done needs commit evidence from these checks, never the ticket's status.

**Open questions.** For Blocked: question and Blocked: decision tickets the owner can answer now, invoke the `fullstack-dev-skills:feature-forge` skill in this session for the interview, saving its output to `<specsRoot>/todo/discovery/<topic>/<feature>.md` when the ticket has a discovery topic. Answered tickets become Ready. Unknowns that need research go to `discovery:create`.

## Step 3: Overview

Write `<specsRoot>/todo/<spec-name>/overview.md` from `${CLAUDE_PLUGIN_ROOT}/references/specs/templates/overview.md`: the four header lines (copy `After:` from the group; `Discovery:` from the tickets' `Discovery:` lines), the Readiness table first, then purpose, scope, success criteria, acceptance and flows, design, Reuse, Debt in scope, risks and linked tickets. Each AC row's Test cell names one test in the form `rubric check --test` takes (`<test file>::<test name>`, or a JUnit `classname.name` or unique dotted suffix), or `stand-in: <command>` for a criterion no test proves.

Run `rubric spec-index` so `INDEX.md` lists the spec.

**Assumptions check.** Before showing the overview, check what it and the tickets assume about the system as it stands, so the goal run starts from settled assumptions. This is `common-ground`'s spec check for this one spec, kept in the spec's folder. The listing rules, the checker's brief, `rubric tally` and the file format are in `${CLAUDE_PLUGIN_ROOT}/references/specs/assumptions.md`.

1. When Setup found the state `missing`, write `<specsRoot>/todo/<spec-name>/assumptions.md` with only its `**Not checked:**` line (no compiled current state; `intake`, then `spec:current`, builds one), tell the owner the check did not run, and skip to showing the overview.
2. List this spec's assumptions from the drafted overview and its tickets, each with the ticket that rests on it, and write them to `assumptions.md` with the Verdict `pending`. Note the number of rows listed, `<n>`, now: it is fixed here, before the checker touches the file.
3. Start one `fullstack-dev-skills:assumption-checker` agent with the list and that reference's brief. Fill in each row's Verdict and Source from its report.
4. Run `rubric tally "<specsRoot>/todo/<spec-name>/assumptions.md" --allowed holds,conflicts,unknown --sequence "<spec-name>:A" --count <n> --kinds component,interface,flow,finding,doc,order`, with the `<n>` noted in step 2, never a number read from the file after the check. Without `--count` the command exits 2. When it refuses, rerun the checker for the rows it names, or fix a Kind it names to one of the listed kinds, and run it again. Every count shown to the owner is quoted from its output.
5. Settle each `conflicts` row:
   - When Step 1's reading of the code shows the code already does what the spec assumes, the compiled state is behind the code. Set the Decision to `state is wrong: spec:current`, leave the ticket as it is, and tell the owner to run `spec:current` after this spec is planned.
   - Otherwise ask the owner with `AskUserQuestion`, one conflict at a time: rework the ticket, accept the conflict as intended because this spec changes that part of the system, or leave the ticket blocked. Record the answer in the Decision column in its form from that reference: `rework: <what changes in the ticket>`, `accepted: <what in this spec changes that part of the system>` or `blocked: <why>`. A reworked or blocked ticket's row in the Readiness table becomes `Blocked: decision` and quotes the assumption ID; an accepted one stays Ready.
   - A conflict never adds a row to the Readiness table: that table holds tickets only, and `spec:complete` reads every Blocked row in it as a ticket.
6. `unknown` rows block nothing. Show them so the owner can answer the ones they know.
7. Run step 4's `rubric tally` again with `--decisions` added. When it refuses, rewrite each named Decision in its form, keeping the owner's answer, and run it again.

Show the overview with the tally line and every `conflicts` and `unknown` row. Offer an optional challenge pass with the `fullstack-dev-skills:the-fool` skill in this session. Ask the owner to approve, edit or stop. Nothing after this step runs before approval. On approval, set the overview's `**Status:**` line to `Approved <date>`.

## Step 4: Plan

After approval, start the agents below, all of them in one message so they run together, and fold their output into the plan. The first and last rows are `fullstack-dev-skills:code-reader` agents, which only read. The middle row is a `fullstack-dev-skills:test-writer` agent started with worktree isolation (`isolation: worktree`): the one kind of subagent here that writes, and only inside its own temporary worktree.

| Subagent | Task | Skill |
|----------|------|-------|
| One per Ready ticket (`code-reader`) | Steps, files, acceptance criteria as citations of the overview's AC IDs (never restated), naming what it reuses or extracts from the Reuse section | The ticket's stack skill, chosen from the ticket, the files it touches and the repo's manifests |
| One per Ready ticket that gets a new test (`test-writer`, own worktree) | The failing tests to write first (the RED check), importing the symbol under test inside the test body. Assert the specific error (type or message), never a bare throw; cover each boundary the acceptance criteria name; name each test as the AC row's Test cell does; after an expected throw, check the state is unchanged. Then the proof below | `test-master` |
| One (`code-reader`) | Execution order, dependencies and risks (one ticket at a time, no waves) | None fits; the brief says so |

**Proof that each planned test fails.** A planned test that cannot run, or fails for the wrong reason, blocks the goal run. The brief of each test-writing agent gives it the spec branch's head SHA and these steps:

1. In its worktree, run `git log -1 --format=%h` and, when that is not the SHA in the brief, `git checkout --detach <sha>` (a subagent's worktree starts from the default branch). Run `setup` from `.claude/workflow-config.json` when the worktree lacks what it installs. Write nowhere else, and never commit or push: the spec branch is never touched.
2. Write the tests and run them. Each must fail on an assertion about the behaviour, never a collection, import or environment error. Keep the failing lines.
3. Restore the worktree (`git checkout -- .` and `git clean -fdq`) and report that `git status --short` is empty.
4. Return the test code, the command and the failing result.

`stand-in` and `refactor` tickets have no new test, so they get no test-writing agent. Rerun an agent whose report lacks the failing result or the empty `git status --short`.

Write `<specsRoot>/todo/<spec-name>/implementation-plan.md` from `${CLAUDE_PLUGIN_ROOT}/references/specs/templates/implementation-plan.md`. Only Ready tickets get Completion Status rows, Execution Order rows and sections. Each section has a `Skill:` line naming up to two existing skills (or `none`), a `Docs:` line from the `code-documenter` report (or `none`), a `Type:`, a RED line whose command runs the tests directly and a `RED files:` line (the test files that hold the failing check, or `none` for a stand-in or refactor ticket). Where an owner decision changed what a ticket's text asks for, restate the decided acceptance criteria in its plan section.

Run `setup` from `.claude/workflow-config.json` first when the checkout lacks what it installs, then run every other check command the plan names once before writing it in; each must at least start. The RED commands already ran in the agents' worktrees, failing, and this session never writes their tests to the spec branch to run them again. Rewrite a check that can't run in this repo (a missing package setup, a wrong path) before the plan goes to the goal run. Gated tracker changes (create, split, close, transition, membership, labels) go in Proposed tracker changes.

## Step 5: Planning writes

Attended only, each raising the shared "ask" prompt, with no separate approval step:

- `link` related tickets the plan connects
- `comment` on each Ready ticket naming the spec files (`Spec: <spec-name>`, files by name)
- `update` each Ready ticket by appending an "Implementation plan" section; never rewrite existing text
- `update` story points where the field exists

Make these writes before the plan commit. With the text tracker they edit ticket files, so they go in the same commit as the spec files; made after it, they would land inside the goal run's commit range or leave the tree dirty. Keep any trailing line the ticket convention requires last (for example `Spec: <spec-name>`), inserting the new text above it.

Everything else waits in Proposed tracker changes for the owner, or for `spec:complete`.

## Step 6: Goal prompt and commit

1. When `.claude/settings.json` lacks the shared "ask" rules from `${CLAUDE_PLUGIN_ROOT}/references/specs/launch.md`, propose them, so attended commands prompt before pushes, PR writes, tracker writes and self-scheduling (`ScheduleWakeup`, `CronCreate`, `RemoteTrigger`). On the owner's yes they go in the plan commit.
2. Write `<specsRoot>/todo/<spec-name>/goal-prompt.md` from `${CLAUDE_PLUGIN_ROOT}/references/specs/templates/goal-prompt.md`: the Ready tickets in Execution Order, the verification commands (each one a ticket in this run creates marked `(needs <ticket> Done)`), the run's limits, the spec-wide stops and the settled decisions. Copy every owner decision from this session (Readiness answers, Feature Forge answers, accepted challenge-pass mitigations, and each `accepted:` row of `assumptions.md` as one line naming the assumption and what changes it) into `<decisions_already_made>`: a run reads the ticket text literally and would otherwise block on a contradiction the owner already settled. Use the `fullstack-dev-skills:prompt-engineer` skill for the wording.
3. Run `rubric plan-check <spec-name>`. It exits 1 and names each ticket not yet Done, Already done or Blocked whose section lacks a required line or names a skill this plugin does not have. It also names a status that is not one of Pending, Done, Already done and Blocked, an overview Readiness that is not one of the five in Step 2's table (written exactly, `Blocked: question` included), a Ready ticket with no Completion Status row, a `Type:` that is not one of `test`, `test-gap`, `stand-in` and `refactor`, and a ticket that only one of the Execution Order and Completion Status tables has. Fix the plan and run it again until it prints `plan consistent`. A `warning:` line about a grep that must find nothing and that a file in the spec's own folder matches does not fail the check, but fix it before the commit: scope the command to the code paths (`-- src/`) or exclude the specs root (`':!<specsRoot>'`), or the goal run can finish every ticket and never meet the check. Never commit a plan that fails it. The check is for a plan no run has started: once tickets finish, it reports a goal prompt that still lists them.
4. Commit the three files, `assumptions.md`, `INDEX.md`, any approved `.claude/settings.json` change and any ticket-file edits from Step 5 on the spec branch in one commit: `docs(<spec-name>): plan the spec`. That commit is the run's start SHA: the goal prompt resolves it with `git log -1 --format=%h -- <path to goal-prompt.md>`, so the review never counts this commit or any earlier one as the run's.

## Step 7: Launch commands and permission rules

Run `rubric launch <spec-name>` and `rubric launch <spec-name> --batch`, and print each command's output unchanged, in a `bash` block under its name. `rubric` builds both from the flags `rubric run-batches` passes, `goal.extraArgs`, `goal.deny` and `goal.allow` included, so never fill a launch command in by hand. `${CLAUDE_PLUGIN_ROOT}/references/specs/launch.md` explains the flags:

- **Whole spec:** one goal run across compactions.
- **Next batch:** the next `goal.batchSize` (3) tickets that are neither Done nor Blocked; or `rubric run-batches <spec-name>` headless, printed with the full `uv run -q --no-project --python ">=3.11" "${CLAUDE_PLUGIN_ROOT}/runtime/rubric.pyz"` path so the owner can paste it into a shell.

Both carry the full writes-only deny set, `--permission-mode` and `goal.deny`. Never put the goal deny rules in the shared settings.

Tell the owner to start attended follow-up work (`spec:review` triage, `spec:complete`) in a fresh session without the goal flags, since `/goal clear` keeps the session's denies.

After the plan commit, the spec branch takes no commit before the run: the start SHA is the last commit touching `goal-prompt.md`, and any later commit would fall inside the run's range.

## Rules

- Subagents return text. The only files a subagent may write are inside a temporary worktree it discards; only this session writes to the spec branch and changes the tracker.
- No tracker write outside Step 5 and no status change.
- Links by name, never by path.

[Documentation](https://jeffallan.github.io/claude-skills/workflows/spec-create/)
