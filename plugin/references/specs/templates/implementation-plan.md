# Implementation Plan Template

`spec:create` writes this file from the approved overview. The ticket commands, `guard block`, `guard gate` and `guard run-batches` parse or write its Completion Status, Execution Order and Open questions tables, so keep their headings and columns exactly as shown:

- `## Completion Status`: the first column is the ticket ID, then Status, Completed Date and Notes.
- `## Execution Order`: the second column is the ticket ID.
- `## Open questions`: `#`, Ticket, Question, Asked by. `guard block --question` appends rows here.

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

`ticket:complete` updates a row and commits it with the ticket, so the table holds no SHAs; `git log --grep "Ticket: <ID>"` finds the commit. Notes carry the evidence summary from `guard summary`. `guard block` writes Blocked rows and commits each one on its own.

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
**Type:** test | stand-in | refactor

<What to build, in plain terms, with the files it touches and the reuse it must follow.>

**RED:** <the failing test to write first and the command that runs it; for a stand-in ticket, the check that fails before the change>
**RED files:** <repo paths, comma separated> | none
**Proved:** failed <n of m> before, passed <m of m> with a throwaway implementation | not applicable (<type>) | not run (<reason>)

**Acceptance criteria:**
- [ ] <observable result with the command that checks it>

---

## Proposed tracker changes

Changes `spec:create` may not make on its own (create, split, close, transition, membership, labels), new issues a goal run found, and debt follow-ups. Nothing here is written to the tracker until the owner approves it, usually at `spec:complete`.

| # | Change | Plain example | Files | Duplicate check |
|---|--------|---------------|-------|-----------------|

---

## Open questions

Questions a skill or ticket needed answered that no one could answer during the run. Each blocks its ticket as `Blocked: question`; a goal run adds the row with `guard block <ticket> "question: ..." --question "<question>"`.

| # | Ticket | Question | Asked by |
|---|--------|----------|----------|
```

## Rules

- Every ticket has a `Skill:` line naming up to two skills that exist (a stack skill and a project skill, for example), so the goal run loads them instead of guessing.
- Every ticket has a `Docs:` line: the docs `spec:create` found citing what it changes, their `related:` docs, and the docs the ticket itself adds or changes. `ticket:execute` adds any doc `guard docs-affected` finds that the line missed, including each doc the diff adds or changes, which it lists as `updated`.
- Every ticket names its RED check before any implementation step. Refactor fix tickets name the stand-in instead: suite green before and after, test files unchanged by digest, metrics show the clone or dead code gone.
- Every ticket has a `RED files:` line naming the test files that hold its failing check, each one a file the guard's test patterns match, so the guard freezes them at RED. `none` is only for `stand-in` and `refactor` tickets. `guard plan-check` refuses a ticket not yet Done, Already done or Blocked without the line.
- Every `test` ticket has a `Proved:` line: a planning agent ran its tests in a temporary worktree, saw them fail, made them pass with a throwaway implementation and discarded both. `stand-in` and `refactor` tickets write `Proved: not applicable (<type>)`. A ticket whose tests need files a fresh worktree lacks writes `Proved: not run (<reason>)`. `guard plan-check` refuses a `test` ticket not yet Done, Already done or Blocked without the line.
- Dependencies name ticket IDs only, so `guard block` can mark dependents "depends on <ID>".
- Never delete a Completion Status row. A ticket moved out of the spec gets a Proposed tracker changes entry and stays listed with its reason.
