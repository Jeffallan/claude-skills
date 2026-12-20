---
name: review
description: Grades a finished spec branch with deterministic checks and anchored graders for the code and its docs, records the review result, and records the owner's rulings on changed assumptions. Use when every ticket of a spec is Done or Blocked, before spec:complete.
argument-hint: "<spec-name>"
---

# Spec Review

Review a finished spec branch once, over its whole diff, before `spec:complete` opens the PR. `rubric check` runs the deterministic checks first; then one `reviewer` agent, which wrote none of the code, scores the twelve code items 0, 1 or 2 against written anchors. When the code passes, the `doc-writer` agent updates the docs, `rubric check --docs` checks them, and two more graders score the docs items. The owner rules on the assumptions the run changed.

`rubric <command>` below means `uv run -q --no-project --python ">=3.11" "${CLAUDE_PLUGIN_ROOT}/runtime/rubric.pyz" <command>`, the review checks bundled with this plugin. Type it out each time, or define a shell function (`rubric() { uv run -q --no-project --python ">=3.11" "${CLAUDE_PLUGIN_ROOT}/runtime/rubric.pyz" "$@"; }`); a variable holding the command fails in zsh, which doesn't split it into words.

## Unattended guard

Read `${CLAUDE_PLUGIN_ROOT}/references/specs/unattended.md`. Under a goal the command runs Steps 0 to 4 itself, as the last of a goal run's `<finish>` steps or on its own: the checks, the grader, the pass rule, one fix round, the doc writer, the docs graders and `review/result.md`. It never asks the owner anything: it records no decisions, prints the `Changed during the run` rows of the spec's `assumptions.md` with the result for the owner's later rulings (Step 5), and records a second fail in `review/result.md` instead of asking. When `AskUserQuestion` is unavailable and no goal is active, take that file's wrong-session stop before the first question.

## Step 0: Start clean

1. Check out `spec/<spec-name>` and read the spec's plan. Every ticket must be Done or Blocked; otherwise point to the goal run and stop.
2. The working tree must be clean. Record `head_sha=$(git rev-parse HEAD)` and the merge base `rubric check` uses (the merge base with the branch's recorded spec base, `git config branch.<branch>.specBase`, else with the default branch).
3. When `review/result.md` exists and `git diff --name-only <its Head>..HEAD` touches nothing outside the spec's folder (the result commit and its bookkeeping), a goal run's `<finish>` steps already reviewed this code: attended, go straight to Step 5; under a goal, stop.

## Step 1: Checks

Run the deterministic checks over the branch, built from the spec's files, and save the JSON for the grader. Every round leaves out `red` with `--skip red`: it replays history a fix round cannot change, so it runs once, in the final run before the result (Step 4):

```bash
rubric check --spec <spec-name> --json --skip red \
  --test "<ticket>=<test>" ... \
  --allow "<test>" ... \
  --allow-break "<break>" ... \
  > <specsRoot>/todo/<spec-name>/review/check.json
```

- One quoted `--test <ticket>=<test>` per Done ticket for every test in its `RED files:` (each `def test_*` at HEAD), and per AC ID its acceptance criteria cite, the test taken from that AC row's Test cell in the overview's Acceptance and flows table. Skip Blocked and Already done tickets and `stand-in:` rows.
- Print the count line `red: <N> tests in RED files, <M> named, <K> left out`. A test may be left out only with the owner's ruling. Attended, ask with one `AskUserQuestion` for the batch, one line per test: ticket, test, why it passes at the parent. Under a goal, leave nothing out: a control then fails `red`, and the owner rules on it later. `red` lists each RED-file test no `--test` names as `<ticket>: <path>::<name> not named`.
- One `--allow` per entry on a ticket's `Allow:` line, and one `--allow-break` per entry on its `Allow break:` line; `none` adds nothing.
- Exit 0 is passed, 1 failed, 3 flagged (a gating check was not measured), 2 a bad invocation: fix the flags and rerun.

Then the metrics, which a refactor fix ticket reads:

```bash
rubric metrics <spec-name> --json
```

It writes `review/metrics.md` for the files changed since the merge base (duplication, dead code, complexity, with the tools it found). The JSON it prints gives `path`, `tools` (each tool as `ran`, `missing` or `no-files`), `ran` and `missing`.

A tool in `missing` had changed files to read but is not installed, so its check did not run. It exits 3 when code changed and no such tool was installed at all; stderr and `metrics.md` then say `No metric tool ran (not installed: ...)`, or `Not installed, so unmeasured: ...` when some tools ran. A check that did not run proves nothing, clean or not. When it exits 3 or `missing` is not empty, warn the owner before the grader starts, about each missing tool:

- Attended: show each missing tool, what it finds and its install hint (from its `did not run` line in `metrics.md`), and ask with `AskUserQuestion` whether to continue without it or stop so the owner can install it and rerun `rubric metrics <spec-name> --json`.
- In goal mode: continue, and list each missing tool first in the turn's final report.

Either way, tell the grader in its brief which checks did not run (the `missing` tools), so it never reads a missing section as no findings.

## Step 2: Code grader

Start one `fullstack-dev-skills:reviewer` agent, briefed "Use the fullstack-dev-skills:code-reviewer skill to score the twelve code items", with:

- `${CLAUDE_PLUGIN_ROOT}/references/review/judgment.md`, the procedure it follows, and the anchor files `${CLAUDE_PLUGIN_ROOT}/references/review/anchors/c01.md` to `c12.md`
- The spec's `overview.md`, and the plan's acceptance criteria and `Files:` lines
- The diff against the merge base without commit messages (`git diff <merge-base>...HEAD`)
- `review/check.json` from Step 1, and the `missing` metric tools
- The one file it writes: `<specsRoot>/todo/<spec-name>/review/judgment-code.md`. It writes nothing else and never reads anything else under `review/`, the decision records or the commit messages

Wait for its notification; never schedule a fallback. A grader that never reports back is reported to the owner, who reruns `spec:review`.

Then read each item's status from its anchor file's `**Status:**` line yourself: the anchor file wins over the grader's copy in the table. A `flag-only` item is shown and never fails the spec; only an item whose status line reads `gating (eval ...)` can, with a score of 0. Show the owner the `rubric check` result with every failed or not measured record, then the score table with each item's status.

**Prior rulings.** When the spec has owner decisions, in the committed `review/decisions.jsonl` or in the shared store, run `rubric decisions export <spec-name> --out <scratch path>` (a path in the session's scratch folder, outside the repository) and print the committed file's records and the exported ones under "Prior rulings (flag-only)" beside the scores. The export to a scratch path leaves the committed file as it is; only the Accept step in Step 5 exports over it. The rulings come from the old review flow, inform the owner and decide nothing. Never put them in the grader's brief.

## Step 3: Pass or fail

A pass is a `rubric check` whose `overall` is `passed`, with no gating judgment item at 0. Show the gating total (the gating items' scores as a share of the most they could score) and the `shuffled` record of the random-order suite run beside the result; neither decides it until the pilot calibrates them.

`flagged` (a gating check was not measured) is not a pass, and gets no fix ticket: a fix cannot install a tool. Attended, show the owner each not measured record with its install hint; under a goal, record it in `review/result.md`.

A fail gets fix tickets: one Pending `<spec-name>-rv-<n>` ticket per failed gating record and per gating judgment item at 0, added to the plan's Completion Status, Execution Order and Tickets, each with a `Files:` line, acceptance criteria and a `Type:`.

- **Attended:** at most two fix rounds. Run each round's tickets through `ticket:execute` and `ticket:complete`, then rerun from Step 1. When the spec still fails after the second round, ask the owner with `AskUserQuestion` whether to bound the check, document the limit or stop.
- **Under a goal:** one round, which `spec:review` runs itself through `ticket:execute` and `ticket:complete`, then reruns from Step 1. A second fail goes into `review/result.md`'s Blocked table (the gate, the finding, both runs), never on a done ticket's row. The run continues with the work that does not depend on it, and the goal run's final report lists it first.

**After a fix round,** Step 1's `rubric check --json --skip red` reruns every check but `red`, reading each suite and coverage run a round already did at an unchanged commit from the cache rubric keeps under the git directory, and only the failing rows reopen: a row that failed in the saved `review/check.json` and fails again, or a row that newly fails. A passed judgment score stands unless the round's diff touches a file its Evidence cell names; only then does the grader score that item again.

### Docs, after a pass

Only when the code passed; a failed or flagged spec goes straight to Step 4 with its docs untouched.

Start one `fullstack-dev-skills:doc-writer` agent, briefed "Use the fullstack-dev-skills:code-documenter skill to update the docs for the passed diff", with:

- `${CLAUDE_PLUGIN_ROOT}/references/review/doc-writer.md`, the procedure it follows
- The spec's `overview.md`, whose Acceptance and flows section holds the AC table, the user-facing names and the user flows
- The merge base and the diff against it (`git diff <merge-base>...HEAD`)
- The rule that it edits Markdown only, never code, and never commits

Wait for its notification; never schedule a fallback. Then review its diff yourself: every changed file is a `.md` file, and each claim matches the diff. Revert any other file it touched.

Then the human-voice pass, after the writer and before the docs commit: run the `writing-with-agents:human-voice` skill in embedded mode on the prose of each doc the writer changed (by hand from its catalog when the skill isn't installed). Change wording only, never a claim, citation, link or `related:` list. When it changed anything, the docs commit body says `human-voice: writing-with-agents:human-voice` or `human-voice: by hand`. A doc the writer rewrites after a failed check gets the same pass before its commit. Run the check:

```bash
rubric check --docs --spec <spec-name> --json
```

- `overall` passed: commit the docs as `docs(<spec-name>): update the docs for the spec`.
- A gating record failed: send the failed records back to the same writer once, review and rerun the check. A second fail goes to the owner (attended: show the failed records and ask with `AskUserQuestion` whether to fix the docs by hand or stop) or, under a goal, into `review/result.md`'s Blocked table with `rubric check --docs` as the gate. Commit the docs the writer did get right either way.
- `overall` is `flagged` (a gating docs record was not measured because its tool is missing): no rewrite fixes that. Attended, show each not measured record with its install hint and ask the owner with `AskUserQuestion` whether to install the tool and rerun the check, or stop; under a goal, record it in `review/result.md`'s Blocked table with `rubric check --docs` as the gate. Commit the docs the writer did get right either way.

Every docs commit here, the passed one and each "commit the docs the writer did get right" one, carries a `Review: <spec-name>` line in its body, so `rubric docs-drift` counts it as a workflow update and not a hand edit.

These docs commits fall outside every ticket's `Files:` lines. The outside-plan check of the next `rubric check` only shows them; it never fails the spec for them.

### Docs graders

After the writer's docs are committed, start two `fullstack-dev-skills:reviewer` agents in one message, each briefed "Use the fullstack-dev-skills:code-documenter skill to score the docs items". Neither is the agent that wrote the docs. Both follow `${CLAUDE_PLUGIN_ROOT}/references/review/judgment.md`:

- **D1 grader:** reads only the docs the branch changed (`git diff --name-only <merge-base>...HEAD`, the `.md` files under the docs root and the root `README.md`), the anchor file `${CLAUDE_PLUGIN_ROOT}/references/review/anchors/d01.md`, and the user flows table of the overview's Acceptance and flows section. No code, no diff, no other doc: it walks each flow from the docs alone and writes the `| Flow | Completed from docs | Missing step |` table and the D1 score to `<specsRoot>/todo/<spec-name>/review/judgment-docs-d1.md`.
- **D2 to D5 grader:** reads the anchor files `d02.md` to `d05.md`, the changed docs, the overview, the diff against the merge base without commit messages and `review/check.json`, and scores D2 to D5 against the code into `<specsRoot>/todo/<spec-name>/review/judgment-docs.md`. D5 is the absolute-claims pass: every "always", "never", "every" or "only" in a changed doc is checked against the code.

Each writes only its own file and never reads anything else under `review/`, the decision records or the commit messages. Wait for both notifications; never schedule a fallback. A grader that never reports back is reported to the owner, who reruns `spec:review`.

Merge `review/judgment-docs-d1.md` into `review/judgment-docs.md`, the D1 row first in the score table and the flow table below it, and delete the D1 file. Read each item's status from its anchor file's `**Status:**` line as in Step 2: the anchor file wins, and only an item whose line reads `gating (eval ...)` can fail the spec, with a score of 0. A gating item at 0 goes back to the writer once with the item, its evidence and, for D1, the missing steps; review and commit its diff, then score that item again. A second 0 goes to the owner (attended, with `AskUserQuestion`: fix the docs by hand or stop) or, under a goal, into `review/result.md`'s Blocked table with the item as the gate. Commit `review/judgment-docs.md` with the result in Step 4.

## Step 4: Result

First the final run: once the fix rounds and the docs steps are over, run the full check once with the same `--test`, `--allow` and `--allow-break` flags as Step 1 and no `--skip`, so `red` runs too:

```bash
rubric check --spec <spec-name> --json --test "<ticket>=<test>" ... \
  > <specsRoot>/todo/<spec-name>/review/check.json
```

Unchanged runs come from the cache, so it costs about the `red` runs. It overwrites `review/check.json`, and `review/result.md` records this run's result. A `red` failure here is a gating fail like any other and follows Step 3's fail rules: fix tickets, at most two rounds attended, one under a goal, then the Blocked table.

Always write `<specsRoot>/todo/<spec-name>/review/result.md` and commit it as `docs(<spec-name>): review result`:

```markdown
# Review result

**Result:** passed | failed | flagged
**Head:** <sha the checks ran at>
**Round:** <n, 0 before any fix round>

## Blocked

| Gate | Finding | Run 1 | Run 2 |
|------|---------|-------|-------|

## Left out of red

red: <N> tests in RED files, <M> named, <K> left out

| Ticket | Test | Reason | Ruling |
|--------|------|--------|--------|
```

Write the `## Left out of red` section whenever K is above 0, one row per test left out with the owner's ruling.

`**Result:**` holds exactly one of the three words, the same words `rubric check` prints. `rubric spec-status` reads the file into its Gate column, and `spec:complete` reads it in Step 1.

## Step 5: Owner's call

Attended only. The owner decides whether the spec is finished; nothing before this step does.

Show a short summary first, so the answer is informed: the `**Result:**` word, the Completion Status counts, each Blocked ticket with its reason, each row of `review/result.md`'s Blocked table, each not measured record, and each `Changed during the run` row of the spec's `assumptions.md`. Then ask one question with `AskUserQuestion`: accept or refine.

- **Accept** (offered only when the result is `passed`): the owner's one answer is the ruling on every row the summary listed. Record `rubric decide <R-id> accepted --spec <spec-name>` for each changed-assumption row and `rubric decide <ticket> accepted --spec <spec-name>` for each Blocked ticket, run `rubric decisions export <spec-name>`, commit `review/decisions.jsonl` as `docs(<spec-name>): owner decisions`, and go to `spec:complete`.
- **Refine:** ask what to refine, one item at a time, and route each by what it needs:
  - a defect in the work: a Pending `<spec-name>-rv-<n>` fix ticket in Step 3's form, run through `ticket:execute` or a new goal run (write a fresh `goal-prompt.md` and print `rubric launch`);
  - a requirement that was wrong or unclear: the `fullstack-dev-skills:feature-forge` skill in this session, its answer written as the fix ticket's acceptance criteria;
  - an unknown nobody can answer yet: `discovery:create`, and the item leaves the spec as a Proposed tracker change.

  Then rule on the changed assumptions one row at a time, as below.
- **Stop** (when the result is not `passed` and the owner wants neither): record nothing and end.

### Changed assumptions

When the spec's `assumptions.md` has rows under `## Changed during the run`, a ticket found the plan's picture of the system wrong and adapted. Show each row (what was assumed, what the code showed, what the ticket did) and ask the owner with `AskUserQuestion`, one row at a time: accept what the run did, or fix it with a Pending fix ticket, `<spec-name>-rv-<n>`, added to the plan and run through `ticket:execute`. Either way the ruling is recorded through the runtime:

```bash
rubric decide <R-id> accepted --spec <spec-name>
```

`--spec` is required here. The ruling is bound to the row's cells and to the header cells of its table; `rubric decide` refuses an id that sits on two rows and an id that is not `<spec-name>:R<n>`.

Never write the ruling into `assumptions.md`: the decision store holds it. A ticket the run blocked over an assumption has no row there; it is a Blocked ticket and is ruled on as one. When a row shows the compiled state was wrong, tell the owner to run `spec:current` after the spec merges.

## Next

When `review/result.md` says `passed` and every changed assumption has its ruling, run `spec:complete <spec-name>`.

[Documentation](https://jeffallan.github.io/claude-skills/workflows/spec-review/)
