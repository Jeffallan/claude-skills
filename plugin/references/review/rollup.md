# Review Row Format

The row format of `review/pr-feedback-<round>.md`, which `spec:complete` writes, and of the `review/rollup.md` that specs reviewed before v0.6.0 hold, with the owner statuses `rubric decide` records on their rows.

## When to use this reference

- Writing `review/pr-feedback-<round>.md` in `spec:complete`.
- Reading the `review/rollup.md` of a spec reviewed before v0.6.0.
- Recording an owner status on a row.

## When not to use it

- Editing statuses by hand. Owner statuses live in the decision log; markdown edits are never read.

## Row format

Every row in `review/rollup.md` and `review/pr-feedback-<round>.md` uses these thirteen columns:

| Column | Holds |
|--------|-------|
| ID | `F<n>` for review findings, `P<n>` for PR feedback |
| Tier | The reviewer's tier: blocking, warning or advisory |
| Suggested | The verifier's suggested tier; the higher of Tier and Suggested counts |
| Sources | Every reviewer that raised it (merged duplicates keep all) |
| Location | `file:line` |
| Claim | One falsifiable defect; for PR feedback, linked to the thread |
| Verdict | `confirmed`, `rejected`, `unresolved` or `invalid` |
| Proof | `ran`, `read` or `none` |
| Evidence | Command and exit code, `review/repro/<ID>` with its sha256, or citations |
| Reason | One line |
| Tokens | The verifier's tokens: input, output, cache read and cache creation, counted once per message id |
| Minutes | First to last entry of the verifier's transcript |
| Status | See below |

## Status values

| Status | Set by | Meaning |
|--------|--------|---------|
| `open` | `spec:complete` for PR feedback; the old review flow for a rollup | Not yet fixed or decided |
| `fixed-verified` | Recheck | The frozen reproduction fails at the fix's parent and passes at the fix |
| `reopened` | Recheck | The fix didn't hold |
| `wontfix` | `rubric decide <ID> wontfix --spec <spec-name>` | Owner chose not to fix. It stands while the row's ID, tier, location and claim stay as they were |
| `rejection-accepted` | `rubric decide <ID> rejection-accepted --spec <spec-name>` | Owner agreed the finding is not a defect |
| `answered` | `rubric decide <P-id> answered --spec <spec-name>` | PR feedback only: a question replied to with no code change. Add `--round <round>` when several rounds hold the ID |

Owner statuses come only from the decision log, `$(git rev-parse --git-common-dir)/ticket-guard/decisions.jsonl` (shared across all worktrees of the repository), written by `rubric decide` in an attended session after the owner's answer. Goal runs deny the command. The log is local to the repository's common git dir. `rubric decisions export <spec-name>` copies the spec's decisions to `review/decisions.jsonl`, committed for history; `--out <path>` writes them elsewhere and leaves that file as it is. On another clone the owner runs `rubric decisions import <spec-name>` (attended only, denied in goal launches) to add them to that clone's log.

Each decision is bound to what the owner ruled on. `rubric decide` needs the spec (`--spec`) and looks the ID up in the spec as it reads on disk, so record a decision only after the rollup or the feedback file holds the row. It refuses an ID the spec does not hold, an ID on several rows and an ID two kinds share. A PR-feedback row is identified by its round (the text after `pr-feedback-` in its file name) and its ID, so `P1` in round 1 and `P1` in round 2 are two rows, and only an ID repeated inside one round's file is on several rows. When one round holds the ID, the command finds the round itself. When several do, add `--round <round>`; without it the command refuses and names the rounds. `revoke` needs the spec and no row; for a PR-feedback ID that several rounds hold it needs `--round` too, and withdraws that round's decision only. The record stores a `kind` and a `digest` of the content:

| Kind | Decided on | The digest holds |
|------|------------|------------------|
| `finding` | A row of `review/rollup.md` | ID, the higher of Tier and Suggested, Location and Claim |
| `feedback` | A row of a `review/pr-feedback-<round>.md`, identified by its round and its ID; the record stores the `round` too | ID, Location and Claim |
| `ticket` | A Blocked row of the Completion Status table | The ticket ID and the Notes cell |
| `changed` | A row under `## Changed during the run` in `assumptions.md` | The row's cells and its table's header cells |

Spacing inside and around a cell never changes a digest. A finding's Status, Sources, Verdict, Proof, Evidence, Reason and cost are left out, so a recheck that keeps the other four keeps a `wontfix`. `rubric decisions export` and `import` carry `kind` and `digest` with each record.

A decision recorded by v0.5.4 has neither a `kind` nor a `digest`. `rubric decisions export` and `import` carry it as it is.
