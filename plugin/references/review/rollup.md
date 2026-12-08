# Rollup and Gate

The row format `spec:review` and `spec:complete` use, the verdicts file `guard rollup` reads, how verifier cost is counted, and what `guard gate` requires before a spec can leave review.

## When to use this reference

- Building `review/rollup.md` from verifier verdicts.
- Writing `review/pr-feedback-<round>.md` in `spec:complete`.
- Explaining a gate refusal to the owner.

## When not to use it

- Editing statuses by hand. The rollup is generated, and owner statuses live in the decision log; markdown edits are never read by the gate.

## Row format

Every row in `review/rollup.md` and `review/pr-feedback-<round>.md` uses these thirteen columns:

| Column | Holds |
|--------|-------|
| ID | `F<n>` for review findings, `P<n>` for PR feedback |
| Tier | The reviewer's tier: blocking, warning or advisory |
| Suggested | The verifier's suggested tier; the gate uses the higher of Tier and Suggested |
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
| `open` | `guard rollup` | Not yet fixed or decided |
| `fixed-verified` | Recheck, in the verdicts file | The frozen reproduction fails at the fix's parent and passes at the fix |
| `reopened` | Recheck | The fix didn't hold |
| `wontfix` | `guard decide <ID> wontfix --spec <spec-name>` | Owner chose not to fix. It stands while the row's ID, tier, location and claim stay as they were |
| `rejection-accepted` | `guard decide <ID> rejection-accepted --spec <spec-name>` | Owner agreed the finding is not a defect |
| `answered` | `guard decide <P-id> answered --spec <spec-name>` | PR feedback only: a question replied to with no code change. Add `--round <round>` when several rounds hold the ID |

Owner statuses come only from the decision log, `$(git rev-parse --git-common-dir)/ticket-guard/decisions.jsonl` (shared across all worktrees of the repository, while markers and evidence stay per worktree), written by `guard decide` in an attended session after the owner's answer. Goal runs deny the command. The log is local to the repository's common git dir. `guard decisions export <spec-name>` copies the spec's decisions to `review/decisions.jsonl`, committed for history; the gate never reads that copy, since a goal run could edit it. On another clone the owner runs `guard decisions import <spec-name>` (attended only, denied in goal launches) to add them to that clone's log. When the gate refuses a row the exported file would satisfy, its refusal names that command.

Each decision is bound to what the owner ruled on. `guard decide` needs the spec (`--spec`, or an active marker that names it) and looks the ID up in the spec as it reads on disk, so record a decision only after the rollup or the feedback file holds the row. It refuses an ID the spec does not hold, an ID on several rows and an ID two kinds share. A PR-feedback row is identified by its round (the text after `pr-feedback-` in its file name) and its ID, so `P1` in round 1 and `P1` in round 2 are two rows, and only an ID repeated inside one round's file is on several rows. When one round holds the ID, the command finds the round itself. When several do, add `--round <round>`; without it the command refuses and names the rounds. `revoke` needs the spec and no row; for a PR-feedback ID that several rounds hold it needs `--round` too, and withdraws that round's decision only. The record stores a `kind` and a `digest` of the content:

| Kind | Decided on | The digest holds |
|------|------------|------------------|
| `finding` | A row of `review/rollup.md` | ID, the higher of Tier and Suggested, Location and Claim |
| `feedback` | A row of a `review/pr-feedback-<round>.md`, identified by its round and its ID; the record stores the `round` too | ID, Location and Claim |
| `ticket` | A Blocked row of the Completion Status table | The ticket ID and the Notes cell |
| `changed` | A row under `## Changed during the run` in `assumptions.md` | The row's cells and its table's header cells |

Spacing inside and around a cell never changes a digest. A finding's Status, Sources, Verdict, Proof, Evidence, Reason and cost are left out, so a recheck or a rebuilt rollup that keeps the other four keeps a `wontfix`. `guard rollup` shows an owner status only while the decision's digest matches the row it writes. `guard decisions export` and `import` carry `kind` and `digest` with each record.

A decision recorded by an older guard has neither a `kind` nor a `digest`. It still counts for a finding, a PR-feedback row and a Blocked ticket, matched by ID alone (a PR-feedback ID in every round that holds it), and the gate prints one `warning:` line on stderr for each row it clears that way and still passes. Record the decision again to bind it. Such a record never clears a changed-assumption row. The log is not authenticated: a record with both keys stripped reads as an older one, and the warning is what shows it.

## Verdicts file

The main session writes one JSON object per finding, one per line, to `review/verdicts.jsonl`:

| Key | Value |
|-----|-------|
| `id`, `tier`, `suggested`, `sources`, `location`, `claim` | From the merged finding and the verdict |
| `verdict`, `proof`, `evidence`, `reason` | From the verifier's report |
| `status` | `open`, or `fixed-verified` / `reopened` after a recheck |
| `agent_id` | The verifier subagent's ID, to find its transcript |
| `transcript` | Optional: a transcript path, used instead of `agent_id` |

<!-- example-verdicts:start -->
```jsonl
{"id": "F1", "tier": "blocking", "suggested": "blocking", "sources": ["code-reviewer", "test-master"], "location": "src/auth/session.ts:142", "claim": "Refresh races logout, leaving the session active", "verdict": "confirmed", "proof": "ran", "evidence": "review/repro/F1.test.ts sha256 3f2a..., exit 1 as predicted", "reason": "Stale token accepted after logout", "status": "open", "agent_id": "a1"}
{"id": "F2", "tier": "warning", "suggested": "advisory", "sources": ["security-reviewer"], "location": "api/users.py:88", "claim": "Unvalidated id reaches the query", "verdict": "rejected", "proof": "read", "evidence": "api/users.py:80 casts to int", "reason": "Scenario unreachable", "status": "open", "agent_id": "a2"}
{"id": "F3", "tier": "advisory", "suggested": "advisory", "sources": ["test-master"], "location": "tests/cart.test.ts:20", "claim": "Discount boundary untested at 100", "verdict": "unresolved", "proof": "none", "evidence": "fixture needs a missing secret", "reason": "Could not run", "status": "open", "agent_id": "a3"}
```
<!-- example-verdicts:end -->

`scripts/test-review-wiring.sh` runs this example through the runtime, so a format change breaks the test.

## Building the rollup

```bash
guard rollup <spec-name> \
  --verdicts <specsRoot>/todo/<spec-name>/review/verdicts.jsonl \
  --transcripts ~/.claude/projects/<project>/<session-id>/subagents/
```

`--transcripts` points at the folder holding each verifier's `agent-<agent_id>.jsonl`; Claude Code keeps subagent transcripts there. Repeat it once per session when the verifiers ran in more than one session (a recheck usually does), and each folder is searched in order. Tokens and Minutes stay empty for a verdict with no transcript. Every finding appears, including `invalid` and `rejected` ones, so the owner can overrule any of them. There is no budget cap; the cost columns are the record.

## The gate

```bash
guard gate <spec-name>
```

Exit 0 only when all of these hold:

- Every **blocking** rollup row (by the higher of Tier and Suggested) is `fixed-verified`, or logged `wontfix` or `rejection-accepted` with a digest that matches the row as it reads now. Warnings and advisories never block.
- Every row in every `review/pr-feedback-<round>.md` is `fixed-verified` or carries a logged `wontfix`, `rejection-accepted` or `answered` whose digest matches the row, whatever its tier.
- Every ticket in the Completion Status table is Done, Already done, or Blocked and accepted with `guard decide <ticket> accepted --spec <spec-name>` while its Notes cell reads as it did then. Pending tickets fail it.
- Every row under `## Changed during the run` in the spec's `assumptions.md` has an `accepted` decision whose digest matches the row as it reads now, and a row that history holds and the file no longer does has the owner's acceptance of its removal.
- Every row of `review/docs-waivers.md` has a ruling in the `## Waivers` table of `review/code-documenter.md`: `holds`, or `wrong` naming its finding. When the plan's notes record a waiver and `review/docs-waivers.md` is missing, the gate refuses and names `guard docs-waivers`.
- Every `docs:` part in the plan's Completion Status notes can be read to its end, and every Completion Status row can be read. The gate names the ticket and the unread text of a docs part, and the line of a row it cannot read, since rows after a broken one would otherwise go unseen.

`answered` closes a PR-feedback row, never a review finding, and a decision for one kind never clears a row of another kind. A row whose content no longer matches its decision is refused with `<ID>: changed after the owner ruled on it; rule on it again`. An ID on two rows of one kind is refused. A PR-feedback ID that two rounds' files hold is two rows, each needing its own decision; the gate refuses it only when one round's file holds it twice. The gate also notes Blocked tickets: one with a `marker_start` record is listed as Blocked during a run, with its plan reason, and a Readiness table Blocked ticket without one as never having entered the run. Exit 1 lists every refusal; exit 2 means the rollup or the plan is missing, or the clone is a shallow clone, whose history the gate cannot read, and the gate fails closed.
