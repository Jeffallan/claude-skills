---
name: triage
description: Group open tickets into specs, create each spec's tracker group and branch after approval
argument-hint: "[ticket-ids | tracker-query | discovery:<topic> | grouping]"
---

# Spec Triage

Group open tickets into specs. After the owner approves, create or find each spec's tracker group, link its tickets, append a `Spec: <spec-name>` line to each, record the build order, and cut one `spec/<spec-name>` branch per spec from its approved base branch (the default branch unless the owner names another). This is the only command that forms new groups. It never changes a ticket's status, and never creates, comments on or reopens a ticket. The one close it makes is of a landed ticket of a completed spec, on the owner's OK (Step 2).

## Unattended guard

Attended only. Read `${CLAUDE_PLUGIN_ROOT}/references/specs/unattended.md`. When a goal is active, make no tracker write, branch or file edit: print the proposal read-only and end with `BLOCKED: spec:triage needs the owner's approval`. When `AskUserQuestion` is unavailable and no goal is active, take that file's wrong-session stop.

## Setup

1. Read `.claude/workflow-config.json`. When it is missing, run the config wizard in `${CLAUDE_PLUGIN_ROOT}/references/adapters/operations.md`. When the configured tracker's block is incomplete, name the missing key and stop.
2. Load the tracker's adapter file (listed in `${CLAUDE_PLUGIN_ROOT}/references/adapters/operations.md`). Every tracker call below goes through its operations.
3. Read `${CLAUDE_PLUGIN_ROOT}/references/specs/layout.md` and `<specsRoot>/INDEX.md`.

## Step 1: Read the scope

`$ARGUMENTS` is one optional free-form argument. Work out which it is:

| Argument | Scope |
|----------|-------|
| Ticket IDs | Those tickets |
| A tracker query | The tickets it returns |
| `discovery:<topic>` | Tickets whose body says `Discovery: <topic>` |
| A grouping ("A, B and C together; D alone") | Those tickets, grouped as given |
| Nothing | Open ungrouped tickets: `list-ungrouped`, or all open tickets minus those already in a group |

For Jira and Linear, every list applies the `repoScope` filter, so only this repo's tickets are read. GitHub tickets carry their repo, and text tickets live in it. Read each ticket with `read`. For large sets, start `fullstack-dev-skills:code-reader` agents that summarize tickets and return text, all of them in one message so they run together.

With no tickets in scope, say so, suggest `discovery:create`, and stop without writing.

## Step 2: Sort out what can't be grouped

| Ticket | Handling |
|--------|----------|
| Closed or done | Excluded and listed |
| In another repo (a Project spanning repos, cross-repo work) | Excluded. A ticket spanning repos: propose splitting it, one ticket per repo, through `discovery:create` or the owner |
| Real unknowns (nobody can write acceptance criteria yet) | Named by the owner (IDs, a query, a topic or a grouping): grouped like the rest and flagged, suggesting `discovery:create <ticket>`; `spec:create` marks it Blocked: needs-spec. Found by the no-argument sweep: left ungrouped, with the same suggestion |
| Already in a spec that hasn't started | Shown under that spec; moving it needs its own named approval |
| Already in a started spec (any Completion Status row past Pending, read from the plan on the `spec/<spec-name>` branch) | Refused: changes to a started spec go through `spec:create`. Say why |
| Released (a Released line after its last `Spec:` line, see `references/adapters/operations.md`) | Eligible like an ungrouped ticket; show the old spec and the reason |
| Open, in a spec that sits in `completed/`, not released (left by an older `spec:complete`) | When its work landed (the landed check below), propose closing it with its evidence; when it has not landed, propose releasing it as `spec:complete` Step 7 does (`unlink`, then the Released line), in the same proposal, eligible once approved |
| GitHub ticket with a parent issue | Attached only when the owner approves `replace_parent` by name |
| Group set but no `Spec:` line, or the reverse | Reported, with the fix in the same proposal |
| Grouped under a name that isn't a spec name (an old release group) | Reported; treated as ungrouped only if the owner says so |

**Landed check.** A ticket of a completed spec has landed only when both hold:

1. Its exact id is in a Done or Already done row of the Completion Status table in `<specsRoot>/completed/<spec>/implementation-plan.md`.
2. Either a merged PR whose body has an exact `Closes #N` line for it (GitHub only: `gh pr list --state merged --search <id>` finds candidates, then read each body), or a commit on the default branch with an exact `Ticket: <id>` trailer (`git log origin/<default-branch> --format=%B`, matched as a whole line).

A `Spec:` line alone is never evidence that the work landed. Jira, Linear and text tickets qualify only through the trailer.

Flag, never close or skip: no update in `triage.staleDays` (30) days; files the ticket names that no longer exist (`git ls-files`); a merged PR or a completed spec that already mentions it (`gh pr list --state merged --search <id>`, `git grep <id> <specsRoot>/completed`).

## Step 3: Propose specs

A grouping the owner passed in the argument outranks every signal. Otherwise group by these signals, strongest first, and state the signals behind every grouping:

1. Explicit tracker links: grouping links (a parent issue or an existing group) and dependency links (blocks, relates)
2. A shared discovery topic
3. Shared labels or components
4. Shared files or feature areas, from `INDEX.md` plus a light read of the code
5. Wording

Rules:

- **Keep every ticket the owner asked about.** Every ticket in scope that the table in Step 2 doesn't exclude goes into a spec. By default the tickets the owner named form one spec, as the earlier build grouped them. Contradictions are `spec:create`'s job: tickets that contradict each other, the code or a settled decision stay in the group, and the proposal flags each contradiction for `spec:create`, whose Readiness marks the tickets Blocked until the owner settles it. Never leave a ticket out because it looks contradictory, unclear or out of place.
- **Splits are suggestions.** A split into several specs (by feature area, size or build order) is shown beside the default grouping as a suggestion the owner can take in Step 4, never applied by dropping tickets. A split keeps every ticket in one of its specs.
- **One repo per spec.** Refuse a group that would mix repos; propose one spec per repo.
- **Names** are kebab-case (lowercase letters, numbers, hyphens), used unchanged for the folder, the branch suffix and the group title. Refuse a name already used in `todo/`, `completed/` or the tracker for a different set of tickets.
- **Size:** above `triage.warnAboveTickets` (10) tickets, warn and suggest a split; allow it if the owner keeps it. A spec should fit one goal run.
- **Build order:** with several specs, propose an order. Each later spec gets `After: <spec-name>` naming its predecessor, plus a blocked-by link where the tracker has one.

**Assumptions check (advisory).** Once the grouping is drafted, check what the proposed specs' tickets assume about the system as it stands, so the owner sees a false premise before anything is grouped. The listing rules, the checker's brief and `rubric tally` are in `${CLAUDE_PLUGIN_ROOT}/references/specs/assumptions.md`; `rubric` is `uv run -q --no-project --python ">=3.11" "${CLAUDE_PLUGIN_ROOT}/runtime/rubric.pyz"`.

1. Run `rubric current-state --check`. On `missing` or `stale`, put one line in the proposal (`Assumptions not checked: <what it printed>`) and skip the rest; triage never stops for it.
2. On `fresh` (the first word; a `warning:` line under it goes in the proposal as one line and changes nothing else), list the assumptions of each proposed spec from its tickets, numbered under the proposed spec name, and save every ID to a file outside the repository (`mktemp`), one per line.
3. Start one `fullstack-dev-skills:assumption-checker` agent with the list and that reference's brief. Save the table with its verdicts to a second file outside the repository and run `rubric tally <table-file> --allowed holds,conflicts,unknown --expected <ids-file>`. When it refuses, rerun the checker for the rows it names.
4. Carry every `conflicts` and `unknown` row into Step 4 as a flag on its ticket, one row each in a `| Ticket | ID | Verdict | What the code shows |` table whose Verdict cell holds the checker's word (`conflicts` or `unknown`) and nothing else, with the tally line quoted above the table.

This check writes nothing to the repository or the tracker, and no ticket is moved, dropped or regrouped because of a verdict. `spec:create` runs the check again as its gate and records the result.

## Step 4: Approval

Show, before any write:

- How you read the argument.
- Each spec: name, tickets (ID and title), the signals behind it, its `After:` predecessor, and `Base: <branch>`, the branch it is cut from (the default branch unless the owner names another).
- Flags and exclusions with reasons, the contradictions flagged for `spec:create`, the assumption flags in the Verdict table from the assumptions check, under their tally line (or the line saying the check did not run), the size warnings and any suggested split.
- The exact writes per spec: `ensure-group`, each `link`, each `update` appending `Spec: <spec-name>`, `link-groups`, and the branch `spec/<spec-name>` with its base.

Ask with `AskUserQuestion`: approve, edit (rename, move, drop, split, merge, reorder, base) or cancel. Edits return to this step. Moves out of an unstarted spec and `replace_parent` each need their own yes.

List each proposed closure with its evidence (the plan row, plus the PR or the commit). Each closure needs its own yes, like moves and `replace_parent`.

## Step 5: Write

On approval, per spec in build order. When the project's `.claude/settings.json` holds the shared "ask" rules from `${CLAUDE_PLUGIN_ROOT}/references/specs/launch.md`, each tracker write raises their permission prompt. When it doesn't, which is usual on a first triage since `spec:create` proposes those rules later, confirm each tracker write with its own `AskUserQuestion` before making it: name the operation, the ticket or group, and the text it writes. A no skips that write and is reported.

1. `ensure-group <spec-name>`: exact name match; when two groups share it, stop and name both.
2. `link` each ticket to the group, skipping tickets already linked to it, so a rerun is idempotent.
3. `update` each ticket: append `Spec: <spec-name>` when the body doesn't already have it. Never write a path, and never change any other text.
4. `link-groups` for `After:`, best effort; report when the tracker doesn't support it. With the text adapter, `After:` lives where the instructions say, else only in the spec's future `overview.md`.
5. GitHub Projects: add the spec issue and each ticket to the configured Project.
6. Cut the branch from the spec's approved `Base:`, never from the current branch, record it, and push nothing:

   ```bash
   git fetch origin <base> 2>/dev/null; git branch spec/<spec-name> origin/<base> || git branch spec/<spec-name> <base>; git config branch.spec/<spec-name>.specBase <base>
   ```

7. Close each approved landed ticket: re-read it with `read` just before closing, and skip it when it is already closed or its body has a `Spec:` or Released line after the one the proposal saw. Then `close` it, behind the ask rule or its own `AskUserQuestion`. Never `reopen` a ticket; only `spec:complete` reopens. A text tracker's close is committed on the current branch, locally, as `docs(triage): close landed tickets`.
8. Text adapter: check out the spec branch, commit the ticket-file edits there (`docs(<spec-name>): group tickets into spec`, with a `Ticket:` trailer per ticket), then return to the original branch. Local only, no push.

When a write fails, stop and report what was written and what wasn't. A rerun with the same input finishes the rest and duplicates nothing.

Write no triage record file: the group, the `Spec:` lines and the branch are the record.

## Report

```markdown
## Triage: <n> specs

| Order | Spec | Branch | Tickets | After | Group |
|-------|------|--------|---------|-------|-------|

### Writes
| Spec | Operation | Ticket | Tracker reference | Result |

The `close` rows of landed tickets go in this table too.

### Left out
| Ticket | Reason |

### Flags
| Ticket | Flag |

### Assumption flags
<tally line>

| Ticket | ID | Verdict | What the code shows |

### Next
- `spec:create <spec-name>` for each spec, in build order
```

[Documentation](https://jeffallan.github.io/claude-skills/workflows/spec-triage/)
