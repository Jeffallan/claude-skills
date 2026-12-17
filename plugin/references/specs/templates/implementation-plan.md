# Implementation Plan Template

`spec:create` writes this file from the approved overview. The ticket commands, `rubric block`, `spec:complete` and `rubric run-batches` parse or write its Completion Status, Execution Order and Open questions tables, so keep their headings and columns exactly as shown:

- `## Completion Status`: the first column is the ticket ID, then Status, Completed Date and Notes.
- `## Execution Order`: the second column is the ticket ID.
- `## Open questions`: `#`, Ticket, Question, Asked by. `rubric block --question` appends rows here.

Only Ready tickets from the overview's Readiness table get rows and sections.

## Template

```markdown
# <Spec title> implementation plan

**Spec:** <spec-name>
**Status:** Draft, waiting for owner approval

## Summary

| Metric | Value |
|--------|-------|
| **Tickets** | <count of Ready tickets> |
| **Branch** | `spec/<spec-name>` |
| **Verification** | `<command>`, `<command>` |

---

## Completion Status

| Ticket | Status | Completed Date | Notes |
|--------|--------|----------------|-------|
| <ID> | Pending | - | - |

`ticket:complete` updates a row and commits it with the ticket, so the table holds no SHAs; `git log --grep "Ticket: <ID>"` finds the commit. Notes are one line, in the form `ticket:complete` gives for the ticket's `Type:`: for a `test` ticket, the RED and GREEN commands with their exit codes, the RED count with its controls (RED tests that passed) named, and any deviation in ten words or fewer. `rubric block` writes Blocked rows and commits each one on its own.

---

## Execution Order

| # | Ticket | Summary | Risk | Dependencies |
|---|--------|---------|------|--------------|
| 1 | <ID> | <one line> | Low / Medium / High | None / <ID> |

---

## Tickets

### <ID>: <title>

**Skill:** <up to two skills by exact name from the plugin's skill list, or none>
**Docs:** <docs under the docs root this ticket must update, add or check, or none>
**Depends on:** <ID> | none
**Type:** test | test-gap | stand-in | refactor (test-gap: a test for a case the code already handles, so RED fails only against a mutant)
**Files:** <repo paths or globs this ticket adds or changes>
**Allow:** <tests it may remove or skip, in the rubric check --test form> | none
**Allow break:** <each API break it may make, in backticks, as rubric names it> | none

<What to build, in plain terms, with the files it touches and the reuse it must follow.>

**RED:** <the failing test to write first and the command that runs it, run directly; for a stand-in ticket, the check that fails before the change>
**RED files:** <repo paths, comma separated> | none

**Acceptance criteria:**
- [ ] <AC ID>: <one line>

---

## Proposed tracker changes

Changes `spec:create` may not make on its own (create, split, close, transition, membership, labels), new issues a goal run found, and debt follow-ups. Nothing here is written to the tracker until the owner approves it, usually at `spec:complete`.

| # | Change | Plain example | Files | Duplicate check |
|---|--------|---------------|-------|-----------------|

---

## Open questions

Questions a skill or ticket needed answered that no one could answer during the run. Each blocks its ticket: Status `Blocked`, with Notes starting `question:`. A goal run adds the row with `rubric block <ticket> "question: ..." --question "<question>"`.

| # | Ticket | Question | Asked by |
|---|--------|----------|----------|
```

## Rules

- Every ticket has a `Skill:` line naming up to two skills that exist (a stack skill and a project skill, for example), so the goal run loads them instead of guessing.
- Every ticket has a `Docs:` line: the docs `spec:create` found citing what it changes, their `related:` docs, and the docs the ticket itself adds or changes. The goal run writes no docs: the line tells the review's docs step where to look, and `rubric`'s plan check requires it.
- Every ticket names its RED check before any implementation step. Refactor fix tickets name the stand-in instead: suite green before and after, test files unchanged in the diff, metrics show the clone or dead code gone.
- Every ticket has a `RED files:` line naming the test files that hold its failing check, so `rubric check`'s red gate carries them to the parent of the ticket's commit. `none` is only for `stand-in` and `refactor` tickets. `rubric plan-check` refuses a ticket not yet Done, Already done or Blocked without the line.
- A ticket's acceptance criteria cite the overview's AC IDs and never restate them. A fix ticket's plan-only criteria may stay plain lines.
- Every ticket has a `Files:` line naming the repo paths or globs it adds or changes, comma separated; a `*` spans folders (`src/*` covers `src/a/b.py`). `rubric check`'s outside-plan check reads these lines and the `RED files:` lines, and shows any other changed file. A plan with no `Files:` line falls back to matching the plan's text.
- `Allow:` names each test the ticket may remove or skip, in the form `rubric check --test` takes, and `Allow break:` each API break it may make, as `rubric check` names it; `spec:review` passes them as `--allow` and `--allow-break`. Write `none` when there is nothing.
- Dependencies name ticket IDs only, so `rubric block` can mark dependents "depends on <ID>".
- Never delete a Completion Status row. A ticket moved out of the spec gets a Proposed tracker changes entry and stays listed with its reason.
