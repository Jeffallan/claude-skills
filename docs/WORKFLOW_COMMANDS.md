---
example-citations:
  - path::symbol
---
# Workflow Commands Reference

The workflow commands take a group of tickets from your tracker to a reviewed, merged pull request. Specs live as markdown next to your code. Tickets stay in Jira, GitHub Issues, GitHub Projects, Linear or text files in the repo, and each tracker is reached through its own adapter.

---

## Table of Contents

- [How the workflow fits together](#how-the-workflow-fits-together)
- [Before you start](#before-you-start)
- [Intake](#intake)
- [Discovery](#discovery)
- [Specs](#specs)
- [Tickets](#tickets)
- [Where each spec stands](#where-each-spec-stands)
- [Review and completion](#review-and-completion)
- [Current state and assumptions](#current-state-and-assumptions)
- [Agents](#agents)
- [Goal runs](#goal-runs)
- [What each command writes](#what-each-command-writes)
- [Command reference](#command-reference)

---

## How the workflow fits together

There are two ways in.

- **You already have tickets.** Start at `spec:triage`, which groups them into specs.
- **You have an idea, a feature list or a ticket nobody can plan yet.** Start at `discovery:create`, which turns it into tickets you approve before they reach the tracker.

```
intake (once, when you adopt an existing codebase; recommended before either way in)
   ┆
   ├┄► discovery:create ─► discovery:approve (synthesizes research first, when there is some)
   ┆                                                                   │ tickets
   └┄► existing tickets ───────────────────────────────────────────────┤
                                                                       ▼
spec:triage ─► spec:create ─► ticket:execute + ticket:complete (per ticket, often one goal run)
                                                                       │
                                     spec:complete ◄─ spec:review ◄────┘
                                           │
                                           ▼
                     spec:current ─► spec:diff ─► common-ground ─► (a conflict: back to spec:create,
                                                                     or to spec:current when the state is wrong)
```

A **spec** is a named group of tickets built on one branch, `spec/<spec-name>`, and merged in one PR. Its files sit in `docs/specs/todo/<spec-name>/` and move to `docs/specs/completed/` when the spec finishes:

| File | Holds |
|------|-------|
| `overview.md` | What the spec changes and why, with a Readiness table that checks every ticket against the code and an Acceptance and flows section: one named test per acceptance criterion, the names a user meets and the user flows |
| `implementation-plan.md` | The Ready tickets with their steps, `Skill:`, `Files:`, `Allow:` and `Allow break:` lines and RED checks, plus the Completion Status table |
| `goal-prompt.md` | What one goal run needs: tickets, order, checks, stops |
| `review/` | The `rubric check` records, metrics, the graders' scores and `result.md`, the review result |

`docs/specs/INDEX.md` lists every spec. It is generated from each overview's header lines, so nobody edits it by hand.

## Before you start

- **Install the plugin** and **[uv](https://docs.astral.sh/uv/)**, which runs the bundled tools with a suitable Python, fetching one if needed. The commands call one small runtime that ships inside the plugin, `rubric ...`, for the review checks, owner decisions, launch commands, metrics, `rubric block`, the spec index, the spec status and the current state.
- **Install the docs tools** before `spec:review` reaches its docs step. `rubric check --docs` runs lychee, markdownlint-cli2 and mmdc, and a missing one leaves its gating record not measured, which flags the spec. Install them at the versions rubric pins: lychee as a release binary from github.com/lycheeverse/lychee (0.24.2), `npm install -g markdownlint-cli2@0.24.2`, and `npm install -g @mermaid-js/mermaid-cli@12.2.0` for mmdc, followed by `npm exec --prefix "$(npm root -g)/@mermaid-js/mermaid-cli" -- puppeteer browsers install chrome-headless-shell`, the browser mmdc renders with. Run puppeteer from mmdc's package as shown: a bare `npx puppeteer` fetches the latest puppeteer, whose browser version the pinned mmdc cannot find.
- **Tell rubric how to run your tests.** Set `rubric.test` in `.claude/workflow-config.json` to the command that runs your suite and writes JUnit XML, and usually `rubric.coverageCommand` (the suite with coverage) and `rubric.testNamed` (the suite filtered to named tests, for the red check). Set `rubric.junit` to where that command writes its JUnit report. Without `rubric.test` the suite and red checks are not measured, and without `rubric.junit` the suite and removed-test checks are not, so a review is `flagged`, never `passed`. A slow `verify` command can be wrapped as `rubric cached -- <command>`, which reuses a run of the same command on the same code (`--no-cache` reruns it); in a verify entry, call the plugin's rubric as `uv run -q --no-project --python ">=3.11" "<plugin root>/runtime/rubric.pyz" cached -- <command>`, with the plugin path `spec:create` prints for the guard. [Configuration](operations/configuration.md) has every `rubric.*` key.
- **Configure the tracker.** The first attended command that needs `.claude/workflow-config.json` offers a setup wizard. It recommends a tracker only from what the repo shows (an existing config, a tickets folder, a GitHub remote), lists a connected Jira or Linear MCP server as available without recommending it, and asks one question at a time. See [Tracker Setup](TRACKER_SETUP.md) for every adapter.
- **Know which commands need you.** `discovery:approve`, `spec:triage`, `spec:create`, `spec:complete`, `common-ground` (but `--list`) and the wizard are attended. Run inside a goal, they write nothing, print what they would have done and stop with `BLOCKED:`. `spec:review` runs inside a goal too, up to its result, and leaves its last step, your call (accept or refine, and the rulings on changed assumptions), for an attended session.

## Intake

Intake runs once, when you adopt an existing codebase, before the first spec. It needs no tracker and no code host. It documents the code for agents, writes tests that pin current behavior and records every bug in `docs/intake-findings.md` instead of fixing it.

**`intake [procedure]`** is the one command. It works `docs/intake-checklist.md` from the first unchecked item, creating the checklist when it is missing. Each item is a procedure that runs in one of the plugin's agents: the agent first reports what it found and what it plans to write, you confirm or correct that scope, and then the same agent writes. In a goal run the agent does the item in one pass. The documentation items run in five waves (W0 to W4), up to five writers at once, and the testing items after `testing-setup` as one batch; one read-only `code-reader` fact pass serves all ten W1 writers, and while writers run, read-only `code-reader` agents gather facts for the next item. Every writer reports its tracker changes under `Tracker edits:` with provisional ids, and only the command writes `docs/intake-findings.md`. The next writer starts as soon as the last report is in, and the command reviews and commits that item while the next one writes, staging only the paths the item's report lists; check suites and security scanners run in the background. Each phase ends with a check item the command runs itself, `rubric intake-check <name>` (docs, harness, tests and findings, final): exit 1 sends the items it names back, a second fail blocks them, and exit 4 is a hard stop. Name a procedure to run or rerun just that one: `intake document-glossary`, or `intake create-system-description --full`.

- **`existing-docs`** lists the docs the project already has and maps them to the intake topics, as an inventory and topic map. The procedure for each topic then reads your doc beside the code, and a wrong claim becomes a finding there; your docs are never edited.
- **`document-codebase`** adds docstrings across the code. It runs your tests before and after and checks that no executable line changed.
- **Twelve `document-*` procedures** each write one reference doc under `docs/` (data model, file tree, integrations, API, user model, features, glossary, security, authorization, user flow, configuration, analytics), and each ends with an accuracy audit. **`create-onboarding`** links them from `docs/README.md`, or from `docs/README-intake.md` when the project already has its own `docs/README.md`.
- **`testing-setup`** builds the test harness and proves each layer with a smoke test. **`testing-features`**, **`-authorization`**, **`-owasp`** and **`-user-flows`** then write characterization tests at the same time, each reading its matching doc. Together these five are the capture-behavior step.
- **`create-system-description`** writes a baseline spec into `docs/specs/completed/baseline/`, so the spec index knows the existing system, and `docs/system-description.md`. Later, `spec:complete` proposes updates to it once per spec, and `spec:current` folds in whatever is still missing.

`intake` can run in a goal run: it never asks a question there, and a checkpoint becomes a draft in the checklist note, plus an open question in the findings tracker when you could reasonably choose otherwise. [Intake](INTAKE.md) covers the checklist, the goal run and close-out.

## Discovery

Discovery is optional. Use it when there are no tickets yet, or when `spec:triage` sends a ticket back because nobody can write its acceptance criteria.

- **`discovery:create <topic-or-ticket>`** splits your input into items, reads the existing code for each one, and routes it. Clear items become proposed tickets straight away. Vague items go through a Feature Forge interview whose output is saved in the topic folder. Items with real unknowns go to research. It writes `docs/specs/todo/discovery/<topic>/discovery.md`.
- **`discovery:approve <topic>`** is the gate before anything reaches the tracker. When the topic went to research and has no `synthesis.md` yet, it first reads the topic's `sources/` and writes one, with findings that cite their sources, blocking decisions and proposed tickets. Then it walks you through the blocking decisions one at a time, lets you edit or drop tickets, asks once whether to assign them to you, label them (`planned` unless you name another), both or neither, then creates the rest, each with a `Discovery: <topic>` line. It never groups them; it points you to `spec:triage`. A topic that ends with no tickets moves to `completed/`.

## Specs

**`spec:triage [ticket IDs | query | discovery:<topic> | grouping]`** proposes how to group open tickets into specs, and explains each grouping by its strongest signal: tracker links, a shared discovery topic, shared labels, shared files or feature areas, then wording. A grouping you type in the argument beats every signal. It flags stale tickets without closing them, refuses to move a ticket out of a spec that has started, proposes closing an open ticket of a completed spec whose work landed (a Done row in the completed plan plus a merged `Closes #N` PR or a `Ticket:` trailer on the default branch) and closes it only on your OK, warns above 10 tickets per spec, and suggests a build order with `After:` lines. Every ticket you name lands in a spec: a ticket that contradicts another, the code or a settled decision stays in its group, flagged for `spec:create` to settle, and a split is only a suggestion. Once you approve, it creates or finds each spec's group in the tracker, links the tickets, appends `Spec: <spec-name>` to each one and cuts `spec/<spec-name>` from the base branch shown for it (your default branch unless you name another), which `spec:create` rebases onto. Nothing is pushed.

**`spec:create <spec-name>`** plans one spec:

1. It refuses to start while the spec's predecessor (`After:`) hasn't merged, unless you override, and rebases the branch when it has.
2. It sends `code-reader` agents to map the code: `spec-miner` always; `architecture-designer`, `security-reviewer` and `api-designer` when the spec touches their area; `code-documenter` for the docs each ticket will affect when the docs root holds docs.
3. It writes `overview.md` with the Readiness table first. Each ticket is Ready, Blocked (a question, a decision, or not enough detail) or Already done, and Already done needs commit evidence from `git log --grep`, `git grep` or `git merge-base`. Questions you can answer now go through Feature Forge. You can ask for a challenge pass with `the-fool`.
4. After you approve the overview, it writes `implementation-plan.md` (only Ready tickets, each with a `Skill:` line and a RED check). For a ticket that gets a new test, a `test-writer` agent showed the test failing in a temporary worktree it discarded; a `stand-in` or `refactor` ticket gets no new test.
5. It makes a few planning writes in the tracker, each behind a permission prompt: links, a comment naming the spec files, an appended plan section, story points. Anything bigger waits in the plan's Proposed tracker changes.
6. It proposes the "ask" permission rules for your shared settings, writes `goal-prompt.md`, runs `rubric plan-check` on the plan and, once that prints `plan consistent`, commits everything in one commit: the spec files with the `assumptions.md` its assumptions check wrote before you saw the overview, `INDEX.md`, the settings change you approved and any text-ticket edits.
7. It prints the two launch commands for a goal run, as `rubric launch` builds them.

## Tickets

**`ticket:execute <ticket-id>`** works one ticket from the plan, never from the tracker, so a run can resume without tracker access.

- It needs a clean working tree (only the spec's own `implementation-plan.md` may show changes) and loads the skill on the ticket's `Skill:` line.
- The failing test comes first, in the files the ticket's `RED files:` line names; it keeps the failing command and its exit code. A collection or import error doesn't count as RED, so new tests import the code under test inside the test body. A docs or configuration ticket uses the plan's check; a refactor ticket runs the full suite, and is refused when its metric tool didn't run.
- After RED, the code is written until the ticket's tests pass, along with the project's `verify` commands. It writes no docs and records no waivers.
- New issues found along the way go to the plan's Proposed tracker changes. Questions go to its Open questions. Neither is worked during the run.

**`ticket:complete <ticket-id>`** reruns the ticket's tests and the project's `verify` commands. Every script the RED and GREEN commands ran must be in the repo, never a scratch path such as `/tmp`. It writes the RED and GREEN commands with their exit codes into the ticket's Completion Status row and commits the work and the row together with a neutral `Ticket: <id>` trailer. `rubric check` in `spec:review` later reruns each ticket's RED tests at the parent of its commit.

Neither ticket command writes to the tracker or moves a ticket's status. A ticket that can't be finished is blocked with `rubric block <ticket> "<reason>"`, which saves its changes as a patch, restores the tree and marks it Blocked. Tickets that depend on it are marked "depends on" it. The run carries on with everything else.

## Where each spec stands

**`spec:status`** lists every spec with its state (Unbranched, Triaged, Drafting, Planned, In progress, Ready for review, In review, Ready to complete, PR open, Completed), its ticket counts, what it waits on, its review result (the Gate column, read from `review/result.md`), its pull request and the next command to run. It reads each spec branch from git. In a GitHub project it also shows each spec's pull request, through `gh`; `status.pullRequests` in the config turns that off. Completed specs are hidden unless you add `--all`. A spec that exists only as a folder on your current branch shows as `Unbranched (on <branch>)`, with no branch or PR, until `spec:triage` gives it a branch or you merge it into the default branch.

## Review and completion

**`spec:review <spec-name>`** reviews the whole branch diff once.

1. `rubric check` runs the deterministic checks over the branch, with each ticket's named tests and the plan's allowances, and saves the records to `review/check.json`. `rubric metrics` writes duplication, dead code and complexity numbers for the changed files; when a metric tool isn't installed, it says which checks did not run (exit 3 when none ran), and the command warns you before the grader starts.
2. One `reviewer` agent, which wrote none of the code, scores twelve code items 0, 1 or 2 against their anchor files and writes `review/judgment-code.md`. Each anchor file's status line says whether a 0 can fail the spec; every item ships `flag-only`, shown and never failing, until its eval passes. Rulings from the old review flow are printed beside the scores, flag-only.
3. The code passes when `rubric check` passed and no gating item scored 0. A fail becomes `<spec-name>-rv-<n>` fix tickets: attended, at most two fix rounds before you choose to bound the check, document the limit or stop; under a goal, one round, and a second fail goes into `review/result.md`. After a round every check but `red` reruns (`--skip red`), and only the failing rows reopen; `red` runs once, in a final full run before the result.
4. Once the code passes, a `doc-writer` agent updates the docs, `rubric check --docs` checks them, and two other `reviewer` agents score the five docs items, one of them walking each user flow from the docs alone.
5. `review/result.md` records the result (`passed`, `failed` or `flagged`) and any gate still failing after the fix rounds. Then you accept or refine, and rule on each assumption a run changed, recorded with `rubric decide <R-id> accepted --spec <spec-name>`.

**`spec:complete <spec-name>`** finishes the spec, and you can rerun it at any point. It closes the spec's tickets and is the only command that reopens them; `spec:triage` closes only a landed ticket of a completed spec, on your OK. See the [spec:complete page](workflow/spec-complete.md) for the full PR loop. In short:

1. **Gate:** `review/result.md` must say `passed`; a fresh `rubric check` must pass only when code changed after the review, outside the spec's folder; and you accept each Blocked ticket or move it out of the spec.
2. **Completion commit:** before the PR, one commit writes the completion report, moves the spec to `completed/`, and carries the docs updates. Before it, an `architect` agent folds the spec into the system description, and that change goes in its own commit with an `Intake:` trailer. You don't approve each section: the PR body lists each changed section as a box you tick at review, with its source and the `rubric check --docs` and `rubric current-state --check` results.
3. **PR:** it pushes the branch and opens or reuses the PR. The body says `Closes #N` only for Done and Already done GitHub tickets.
4. **Feedback:** comments from people with write access become numbered findings. You mark each as fix, won't fix or question. Fixes go through the ticket commands, and replies are posted only when you approve them.
5. **Merge:** with CI green, an approval (or green CI alone when you are the repo's only writer) and no open threads, it asks "Merge PR #N now?", and merges on yes.
6. **Close:** it closes each remaining ticket, releases each Blocked one back to the backlog, then closes the group.

## Current state and assumptions

**`spec:current`** says what is true now. The `architect` agent checks `docs/system-description.md` against the code and the specs completed since its last update (or the code changed since then, when there are none), and proposes changes for you to approve. Then `rubric current-state` compiles `docs/current-state.json`: every component with its status (`wired`, `built, not wired`, `planned`), the open findings and the docs that have drifted from the code, each row naming its source. The report lists all three, plus any description changes you skipped.

**`spec:diff [spec ...]`** shows what changes if the given specs land, in that order (every outstanding spec when you name none): the current component diagram beside the target, a table per spec, the overlaps where two specs touch one component or one removes what another needs, and the assumptions each spec makes about the current system. It writes nothing.

**`common-ground [--list] [--check] [--graph] [spec ...]`** checks those assumptions against `docs/current-state.json` through the `assumption-checker` agent and lists each as holds, conflicts or unknown with its source. A conflict points to `spec:create <spec>` to rework the spec, or to `spec:current` when the state is what's wrong. It also surfaces the assumptions Claude is making about the project for you to confirm, and keeps them in `docs/COMMON-GROUND.md`, committed. See [Common Ground](COMMON_GROUND.md).

## Agents

Long or parallel work runs in the plugin's agents. Each one is defined by the kind of work it does; the command that starts it names the procedure and the skills in its brief, and the agent ends its report with the skills it loaded, naming any it didn't load as `<skill> not loaded: <reason>`; the command decides what follows.

| Agent | Does | Started by |
|-------|------|------------|
| `code-reader` | Reads code and returns facts cited as `path::symbol`; never writes | `intake`, `discovery:create`, `discovery:approve`, `spec:triage`, `spec:create`, `spec:diff`, `ticket:execute`, `common-ground` |
| `doc-writer` | Writes one doc from a procedure and audits it against the code; in `spec:review`, updates the docs for a passed diff | `intake`, `spec:review` |
| `test-writer` | Writes characterization tests and proves they run; for a plan, shows each planned test failing in a worktree it discards | `intake`, `spec:create` |
| `security-prober` | Runs the authorization and OWASP test procedures | `intake` |
| `architect` | Component, status and data-flow views | `intake`, `spec:current`, `spec:diff`, `spec:complete` |
| `reviewer` | One review pass over a spec diff, into its own review file | `spec:review` |
| `verifier` | Decides whether one finding is real, in a scratch worktree | `intake` (judgment item J10, on a sample of findings); kept for specs reviewed before `spec:review`'s rewrite |
| `assumption-checker` | Checks spec assumptions against the current state; never writes | `common-ground`, `spec:create`, `spec:triage` |
| `adjudicator` | Judges each intake observation as a defect, intended, debt or unknown, into its own verdict file | `intake` |

Agents never commit. `intake` starts its writers in waves and one testing batch, several at once, and writes the findings tracker itself from their reports; `spec:create`'s test writers each run in a temporary worktree they discard. Independent read-only agents start in one message so they run together; the command reviews each writer's diff and commits it, staging only the files that writer reported. Agents can't ask you anything, so every question stays in the command. During ticket work no agent writes: `ticket:execute` and `ticket:complete` keep every edit in the main session.

## Goal runs

A goal run works through a spec's tickets without you. `spec:create` prints two launch commands for the same `goal-prompt.md`, and `rubric launch <spec-name>` (with `--batch` for the second) prints them again:

- **Whole spec:** one run across compactions.
- **Next batch:** the next few tickets (`goal.batchSize`, default 3), then stop. For headless runs, `rubric run-batches <spec-name>` loops batches, one fresh `claude -p` process per batch.

Each launch command starts a new session with `--disallowedTools` for every write the run must not make: `AskUserQuestion`, `git push`, PR and issue writes, API writes, `rubric decide` and `rubric decisions import`. It also allows the Skill tool (`goal.allow`, default `["Skill"]`), so the run can load the skills the plan names. Judge a run by its final message, never by its exit code. [Goal Runs](GOAL_RUNS.md) covers what happens inside a run.

## What each command writes

| Command | Local files | Tracker | Branch or PR |
|---------|-------------|---------|--------------|
| `intake` | Docs, docstrings, tests, `docs/intake-findings.md`, the checklist, the baseline spec | None | One commit per checklist item |
| `discovery:create` | Topic folder | None | Commits on a small topic branch when you ask |
| `discovery:approve` | `synthesis.md` when research ran, the topic file; a topic with no tickets moves to `completed/` and `INDEX.md` is refreshed | Creates tickets | Commits on the topic's branch, never the default branch |
| `spec:triage` | Text-ticket edits only | Groups, links, `Spec:` lines, blocked-by; closes a landed ticket of a completed spec on your OK | Creates `spec/<spec-name>` |
| `spec:create` | The four spec files (`assumptions.md` among them), `INDEX.md`; the "ask" rules in `.claude/settings.json` on your yes | Links, a comment, an appended plan, points | Commits on the spec branch |
| `ticket:execute` | Code and tests (uncommitted) | None | None |
| `ticket:complete` | Plan row | None | One commit per ticket |
| `spec:review` | `review/`, fix tickets, docs updates | None | Commits on the spec branch |
| `spec:complete` | Completion report, the system description fold, docs updates, moves | Closes tickets, releases Blocked ones, closes the group | Pushes, opens and merges the PR |
| `spec:status` | Nothing | None | None (reads branches and PRs) |
| `spec:current` | `docs/system-description.md` (the changes you approve), `docs/current-state.json` | None | Commits on the current branch |
| `spec:diff` | Nothing | None | None |
| `common-ground` | `docs/COMMON-GROUND.md`, `docs/ground.index.json` | None | Commits on the current branch |

## Command reference

| Command | Arguments | Attended only |
|---------|-----------|---------------|
| `intake` | `[procedure]`, then the procedure's options (`[directory]`; `create-system-description` takes `[--full]`) | No, runs in goal runs |
| `discovery:create` | `<topic-or-ticket>` | No; under a goal it skips the interviews and asks for an attended rerun |
| `discovery:approve` | `<topic> [--decision=<id>:<value>...]` | Yes |
| `spec:triage` | `[ticket-ids \| tracker-query \| discovery:<topic> \| grouping]` | Yes |
| `spec:create` | `<spec-name>` | Yes |
| `ticket:execute` | `<ticket-id>` | No, runs in goal runs |
| `ticket:complete` | `<ticket-id>` | No, runs in goal runs |
| `spec:review` | `<spec-name>` | Its last step, your call: accept or refine, and the rulings on changed assumptions |
| `spec:complete` | `<spec-name>` | Yes |
| `spec:status` | `[--all]` | No |
| `spec:current` | none | No; under a goal it changes no doc |
| `spec:diff` | `[spec ...]` | No |
| `common-ground` | `[--list] [--check] [--graph] [spec ...]` | Yes, but `--list`; under a goal the rest stop with `BLOCKED:` |

Thirteen commands in all. `common-ground` can also run on its own at any point. See [Common Ground](COMMON_GROUND.md).
