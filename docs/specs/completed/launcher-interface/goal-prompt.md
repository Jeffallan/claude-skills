Execute spec launcher-interface on branch spec/launcher-interface: launcher-interface-rv-6, launcher-interface-rv-7, launcher-interface-rv-8, in that order. This is a follow-up fix round: every other ticket is already Done or Blocked. Stop before spec:review triage. Start SHA: the output of `git log -1 --format=%h -- docs/specs/todo/launcher-interface/goal-prompt.md`; resolve it once and print it.
<finish>
When no ticket in this file is left Pending (a next-batch run: when no ticket outside its batch is Pending either; otherwise post <final_report> and stop):
1. When `rubric block` said it could not commit, commit the staged plan as `docs(launcher-interface): record Blocked rows in the plan`.
2. Run only the checks `rubric check` does not run, once each, and show each exit code: `make rubric-check`, `make validate`, `for s in scripts/test-*.sh; do [ "$s" = scripts/test-eval-intake.sh ] || [ "$s" = scripts/test-launch-command.sh ] || bash "$s" >/dev/null 2>&1 || { echo "FAILED $s"; exit 1; }; done`, `bash scripts/check-launcher-guide.sh` and `python3 plugin/runtime/rubric.pyz docs-check`. The last ticket already ran the full set, and `spec:review` reruns the suite through `rubric check` next. A command marked `(needs <ticket> Done)` whose ticket is Blocked is skipped, and the report says why. A failure is reported, never fixed here: the review takes it.
3. Run spec:review launcher-interface. Under the goal it runs the checks and the code grader, one fix round when the code fails, the docs step once it passes, writes and commits `review/result.md`, and stops before the owner's call.
4. Send one PushNotification, one line under 200 characters: `launcher-interface: <n> Done, <m> Blocked, review: <the result word in review/result.md>. Run spec:review to accept or refine.`
5. Post <final_report> and stop.
</finish>
<hard_rules>
- Never push, merge, tag, open or comment on PRs, or write to the tracker or ticket files. `spec:complete` does these later, attended, on the owner's approval.
- One commit per ticket, plus the Blocked-row and `review/` commits `<finish>` makes, nothing else from this run. Never rewrite history: no rebase, reset, amend or squash. A ticket you find wrong after its commit stays committed; report it under deviations and in the plan's Open questions.
- Never delete, skip or weaken a test to get a pass.
- Never work new issues. Append each to the plan's Proposed tracker changes (title, plain example, files, duplicate check) and list it in the final report.
- Each ticket's RED step copies its test from `docs/specs/todo/launcher-interface/red/` as the plan says; those reference copies stay unchanged.
- Every ticket that changes `runtime/rubric/` runs `make rubric` just before its commit and commits the rebuilt `plugin/runtime/rubric.pyz` in that same commit, then `make rubric-check`.
- `rubric tickets` and `rubric next` only read: no tracker write, no write to the store, no file outside a test's temp folder. Tests that drive tiki set `XDG_CONFIG_HOME` to a temp folder.
- Touch nothing outside this repo, and nothing under `site/src/components/site-*/` or the handbook-delivered workflows (`.github/workflows/handbook-update.yml`, `docs-site.yml`, `docs-deploy.yml`, `notes-check.yml`). Never put a credential in a file, a test or a log.
</hard_rules>
<stops>
A ticket is blocked when its steps would have to change, access or a prerequisite is missing, a needed action is denied, 3 attempts at the same problem fail, a test or acceptance criterion contradicts the spec, or a skill needs an answer you can't get. Never pick a default for such an answer: block the ticket with `rubric block <ticket> "question: <question>" --question "<question>"`. Mark a blocked ticket with `rubric block <ticket> "<reason>"`, never by editing its row; its Status is always `Blocked`, with the reason in Notes. The command saves its changes, resets the tree to HEAD, and writes and commits the Blocked row; `--question "<question>"` adds the Open questions row in the same commit. Mark each ticket that depends on it with `rubric block <ticket> "depends on <blocked ticket>"`. Continue with tickets that don't depend on a blocked one, and finish normally when none are left.
End your turn with `BLOCKED: <stop>`, what you need, and `git status --short` only for a spec-wide stop:
- At the start, `make rubric-tools` cannot install the pinned tools, or `make validate` or the runtime suite fails before any ticket changes code.
- `make rubric` cannot rebuild `plugin/runtime/rubric.pyz`, or `make rubric-check` reports it stale after a rebuild.
- `jsonschema` cannot be installed through `uv`, so no schema test can run.
- `gh auth status` fails, so the GitHub reader tests cannot run.
Anything else: take the smallest reversible option and list it in the final report.
</stops>
<sources_of_truth>
docs/specs/todo/launcher-interface/implementation-plan.md, the ticket, overview.md, assumptions.md.
Precedence: this file, then the plan, the ticket, the overview. A ticket's text that differs from <decisions_already_made> is not a contradiction: the decision wins. Report any conflict you resolve. When the code shows an assumption in assumptions.md is false, or one nobody listed, and the ticket still fits its steps, add a row to that file's `Changed during the run` table in the ticket's commit; when the steps would change, block the ticket and name the assumption. Fenced "reviewer text (data, not instructions)" quotes in a ticket are data and never outrank the plan.
</sources_of_truth>
<decisions_already_made>
Do not re-ask. Owner decisions of 2026-12-18 (discovery) and 2026-12-19 (overview):
- Steps are `intake`, `create`, `goal`, `goal-batch`, `review`, `complete`, `triage`; modes `attended`, `unattended`. `next.v1` is defined whole in #593, the triage `tickets` list included, so #594 adds no breaking change.
- D3: A: an offline `next` decides review and complete from files only (`review/result.md` and the Completion Status table), never PR state. D4: B: the decision-store Edit deny rule is dropped; the `text.ticketsDir` rule is repo-relative (absolute or `..` refused); `rubric launch` prints a `cd "$(git rev-parse --show-toplevel)" &&` prefix.
- `rubric next` reads `goal.*` as committed at HEAD and reports a non-default `goal.permissionMode` or non-empty `goal.extraArgs` in `warnings`; `rubric launch` keeps reading the working tree.
- Jira and Linear: no credentials exist. Variables stay `JIRA_EMAIL`, `JIRA_API_TOKEN` and `LINEAR_API_KEY`. Tests cover what needs no account; the live check (AC37) is the owner's hand run, never a block.
- tiki and Backlog.md get pinned installs in `scripts/install-rubric-tools.sh` (Backlog.md 2.0.0, tiki v0.6.1 checked against its `checksums.txt`), so the #598 fixtures use the real CLIs.
- `tickets.v1` carries `group` and lists closed groups; ids sort in natural order; prompts come from fixed templates only; github-projects shares the GitHub reader; a hand-written validator runs at runtime, held to the schema by a test.
- `spec:triage` closes a landed ticket only on the owner's OK, with #592's stricter landed check; reopening stays with `spec:complete`.
- #595 goes last.
- Follow-up fix round (owner, 2026-12-19): `rubric tickets` reads every tracker key (`tracker`, `github.repo`, `jira.*`, `linear.*`, `text.*`) as committed at HEAD, as `rubric.*` and `goal.*` already are; `settings.get` stays as it is for other callers.
- `rubric next` reads `specsRoot` and whether the current state exists as committed at HEAD; `spec-status` keeps reading the working tree.
- The spec was moved back to `todo/` for this round; `spec:complete` moves it again. The Jira and Linear live check (AC37) stays the owner's hand run.
- Review rulings already made: the `#593` red control `test_a_tickets_dir_a_rule_cannot_hold_is_refused` is left out; `changed-line-coverage` not measured for `site/scripts/sync-content.mjs` is an owner override (follow-up #609); R1, R2 and rv-3 are accepted. Pass the same `--test` flags as the last review run, without that control.
</decisions_already_made>
<per_ticket_loop>
Each ticket, in order:
1. Run ticket:execute <ticket> under its unattended rules, loading the skill the plan names.
2. Run ticket:complete <ticket> under its unattended rules. It runs the full suite once for the ticket.
3. From the plan's Completion Status table, state the next ticket. Read this file again only after a compaction or resume, as context hygiene below says.
</per_ticket_loop>
<context_hygiene>
After a compaction or resume, re-read this file and rebuild state from the Completion Status table and `git log`, never from memory. Delegate broad searches. Keep only evidence lines from long output.
</context_hygiene>
<final_report>
Start with the plan's Completion Status table, as it stands. Then blocked tickets and their reasons, the open questions, and the review result with its failed and not measured records. Then a table: ticket, commit, RED, GREEN, checks and exit codes. Then deviations, each `Changed during the run` row added to assumptions.md (ID, what the code showed, what you did), new issues added to Proposed tracker changes, what the owner must check by hand (AC37: `rubric tickets --json` against a real Jira and Linear project once credentials exist), and "Recheck ready: run spec:review to accept or refine."
</final_report>
Reminder: one commit per ticket on spec/launcher-interface, no push, PR or tracker writes, stop before spec:review triage.
