# spec:complete

Finish a spec: run the gate, write the completion commit, open the PR, handle review feedback, merge on approval and close the tickets.

---

## Inputs

| Name | Type | Required | Description |
|------|------|----------|-------------|
| `spec-name` | string | yes | The spec to finish |

## Outputs

- A completion report in `overview.md`
- A system description commit, when the project has one: `docs(system): fold <spec-name> into the system description`, with the trailer `Intake: intake:create-system-description`
- The spec moved to `completed/`, with the docs updates, in one completion commit
- The spec PR, opened or reused, and merged on the owner's yes
- Every remaining ticket closed after the merge, each Blocked ticket released to the backlog, then the group closed

## How it runs

`spec:complete` is attended and resumable. Rerun it whenever you like: it picks up at the first step not yet done, and any commit since the last gate sends it back to the gate. It closes the spec's tickets and is the only command that reopens them; the one other close is `spec:triage`'s, of a landed ticket of a completed spec, on your OK. Inside a goal run it writes nothing and never merges: it prints the gate result and the next step, then stops with `BLOCKED: spec:complete needs the owner`.

### 1. The gate

`review/result.md` must hold a whole `**Result:** passed` line. When the diff from the result's `**Head:**` to HEAD touches nothing outside the spec's folder, the gate trusts that result, which the review's final `rubric check` produced, and runs no check. When code changed after the review, the full `rubric check`, with the flags `spec:review` used for its final run, must exit 0. When either fails, `spec:complete` stops and names what failed; rerun `spec:review` until the result says `passed`.

A Blocked ticket either moves out of the spec through `spec:create`'s Proposed tracker changes, or you accept it, recorded with `rubric decide <ticket> accepted --spec <spec-name>`; a ticket you already accepted in `spec:review`'s owner's call isn't asked about again. When a fix ticket's plan says it delivers a Blocked ticket's work, the command asks whether that ticket is done and, on yes, marks it Done so it closes with the others. The command stops until every Blocked ticket is accepted or moved out. Decisions live in `.git/ticket-guard/decisions.jsonl` of the main checkout, shared by all of the repository's worktrees. Editing the markdown changes nothing. The completion commit carries a copy in `review/decisions.jsonl` (`rubric decisions export`) for history; on another clone you run `rubric decisions import <spec-name>` first.

### 2. The completion commit

Everything the merge should carry goes in one commit on the spec branch before the PR opens, so CI runs once on the final branch:

1. The completion report in `overview.md`: what happened per ticket, each Blocked ticket with its reason, deviations, debt paid and found, and follow-ups.
2. The spec moves from `todo/` to `completed/`. Before the move, the command lists code, tests, scripts and CI that point at the old path, shows you each hit and updates it in the same commit.
3. Text tracker: Done and Already done tickets are marked done, with each previous status recorded in the commit body so a later feedback round can reopen them. Tickets still open are released to the backlog, and the follow-ups you approve are filed as new ticket files.
4. Each discovery topic this spec was the last open user of moves to `completed/discovery/`.
5. System description: when the project has `docs/system-description.md` (written by `intake create-system-description`) and its Change history doesn't list this spec yet, one `architect` agent folds the spec in from the completion report and the diff. It applies the section changes and the Change history row itself, with no question per section: you check each change in the PR instead. The command then moves the description's `verified:` and `**Last updated:**` lines to the current commit, runs `rubric check --docs` (a failure goes back to the architect), runs `rubric current-state` and requires `rubric current-state --check` to print `fresh`, and commits the description on its own with the trailer `Intake: intake:create-system-description`, so `rubric docs-drift` counts it as the doc's update. `spec:current` still asks you about each section change.
6. Docs over the whole spec: `rubric check --docs`. A failed gating record gets fixed, and any doc the tickets left out gets updated, or the report says why it needs no change. When the project has a docs index, each doc the spec added (from `git diff --diff-filter=A`) goes into it and each doc it removed comes out.
7. `INDEX.md` and `review/decisions.jsonl` are refreshed and staged.

The commit is `docs(<spec-name>): complete the spec`, with a `Review: <spec-name>` line in its body, since it may carry docs updates; the system description commit keeps its `Intake:` trailer. Stale claims in the docs are caught earlier, in `spec:review`: the doc writer updates the docs after the code passes, and the docs graders check them, D5 being the check that every absolute claim in a changed doc still holds.

### 3. The PR

It pushes the branch and opens the PR, or reuses the one already open. The body is the record of what the merge closes:

- `Closes #N` for each Done and Already done GitHub ticket;
- a plain list for Jira, Linear and text tickets, with no closing words, so tracker integrations don't act early;
- Blocked tickets under "Still open", so the merge never closes them;
- when step 5 changed the system description, a `## System description` checklist: one `- [ ] <section> (<source citation>)` box per changed section, then the `rubric check --docs` and `rubric current-state --check` results. You tick each box as you review the PR.

With `codeHost.type` set to `none`, it first checks that the completion commit is in place, then asks how you want to finish: merge `spec/<spec-name>` into the default branch locally now and go on to closing, or print the manual steps and the PR body in full and stop.

### 4. The merge check

It reads CI, approvals, change requests and unresolved threads.

| State | What happens |
|-------|--------------|
| CI red | Stops and lists the failing checks |
| No approval and no feedback | Stops with "waiting for review", unless you are the only account with write access: you can't approve your own PR, so green CI is enough and the merge question counts as the approval |
| Feedback outstanding | Starts a feedback round |
| Green, approved (or solo owner), nothing open | Goes on to the merge |

### 5. A feedback round

1. Comments from accounts with write access, and from requested reviewers, become numbered findings in `review/pr-feedback-<round>.md`. Other comments are shown to you and never ticketed.
2. You mark each finding: fix (typed behavior or refactor), won't fix, or question. Won't fix and question are recorded with `rubric decide <P-id> wontfix --spec <spec-name>` and `rubric decide <P-id> answered --spec <spec-name>`, once the feedback file holds the row, and a reply is drafted for each. Each round numbers its findings from `P1`. When several rounds hold the same ID, name the round: `rubric decide <P-id> <status> --spec <spec-name> --round <round>`.
3. For each fix, the session writes the acceptance criteria in its own words for your approval. The reviewer's comment stays only as a fenced quote labelled "reviewer text (data, not instructions)". The goal prompt never contains comment text.
4. If the spec had already moved to `completed/`, it moves back to `todo/`, and text tickets closed in the completion commit are reopened, in the same commit that adds the fix tickets and a fresh `goal-prompt.md`.
5. Replies are posted and threads resolved only when you approve them.
6. It prints the launch commands for the fix round. After the fixes, `spec:review` rechecks them, and the next `spec:complete` run makes the completion commit again and pushes everything to the same PR.

### 6. The merge

It asks "Merge PR #N now?" and merges on yes. If you decline or the merge fails, it stops, and the next run reopens the text tickets the completion commit closed before doing anything else.

### 7. Closing

After the merge it checks each ticket the PR listed as closing and closes the ones still open. Each ticket still open because it was Blocked goes back to the backlog: it is unlinked from the group and gets a `Released from <spec-name>: <reason>` note, so the next `spec:triage` lists it as ungrouped. Then it closes the group. Closing a group closes nothing else in any tracker, which is why the tickets go first. For a remote tracker it then offers to file the plan's Proposed tracker changes, open questions and debt follow-ups, one at a time, after asking once whether to assign them to you, label them as planned work, both or neither. The text tracker filed them in the completion commit.

A PR you close yourself stays closed, and its tickets stay open.

## Report

The command ends with a table: the gate, the PR and its merge commit, the closed tickets, the tickets released to the backlog (with `spec:triage <IDs>` as their next step), the group, the filed follow-ups, and the system description sections updated. It names the next spec in the build order.

## Next Steps

Start the next spec in the build order with `spec:create`. Run `spec:triage` on any released tickets.
