Execute spec rubric-fixes on branch spec/rubric-fixes: #604, #605, #607, #611, #606, #609, in that order. Stop before spec:review triage. Start SHA: the output of `git log -1 --format=%h -- docs/specs/todo/rubric-fixes/goal-prompt.md`; resolve it once and print it.
<finish>
When no ticket in this file is left Pending (a next-batch run: when no ticket outside its batch is Pending either; otherwise post <final_report> and stop):
1. When `rubric block` said it could not commit, commit the staged plan as `docs(rubric-fixes): record Blocked rows in the plan`.
2. Run only the checks `rubric check` does not run, once each, and show each exit code: `make rubric-check`, `make validate`, `for s in scripts/test-*.sh; do [ "$s" = scripts/test-eval-intake.sh ] || [ "$s" = scripts/test-launch-command.sh ] || bash "$s" >/dev/null 2>&1 || { echo "FAILED $s"; exit 1; }; done`, `python3 plugin/runtime/rubric.pyz current-state --check` (needs #605 Done) and `grep -n 'Review: <spec-name>' plugin/commands/spec/review.md` (needs #607 Done). The last ticket already ran the full set, and `spec:review` reruns the suite through `rubric check` next. A command marked `(needs <ticket> Done)` whose ticket is Blocked is skipped, and the report says why. A failure is reported, never fixed here: the review takes it.
3. Run spec:review rubric-fixes. Under the goal it runs the checks and the code grader, one fix round when the code fails, the docs step once it passes, writes and commits `review/result.md`, and stops before the owner's call.
4. Send one PushNotification, one line under 200 characters: `rubric-fixes: <n> Done, <m> Blocked, review: <the result word in review/result.md>. Run spec:review to accept or refine.`
5. Post <final_report> and stop.
</finish>
<hard_rules>
- Never push, merge, tag, open or comment on PRs, or write to the tracker or ticket files. `spec:complete` does these later, attended, on the owner's approval.
- One commit per ticket, plus the Blocked-row and `review/` commits `<finish>` makes, nothing else from this run. Never rewrite history: no rebase, reset, amend or squash. A ticket you find wrong after its commit stays committed; report it under deviations and in the plan's Open questions.
- Never delete, skip or weaken a test to get a pass.
- Never work new issues. Append each to the plan's Proposed tracker changes (title, plain example, files, duplicate check) and list it in the final report.
- Each ticket's RED step copies or applies its test from `docs/specs/todo/rubric-fixes/red/` as the plan says; those reference copies stay unchanged.
- Every ticket runs `make rubric` just before its commit and commits the rebuilt `plugin/runtime/rubric.pyz` in that same commit, then `make rubric-check`.
- Touch nothing outside this repo, and nothing under `site/src/components/site-*/` or the handbook-delivered workflows (`.github/workflows/handbook-update.yml`, `docs-site.yml`, `docs-deploy.yml`, `notes-check.yml`). Do not move any intake doc's `verified:` line.
- Never set `rubric.coverageExclude` in this repo's `.claude/workflow-config.json`: it is read at the merge base, so the owner adds it on main after this spec merges.
</hard_rules>
<stops>
A ticket is blocked when its steps would have to change, access or a prerequisite is missing, a needed action is denied, 3 attempts at the same problem fail, a test or acceptance criterion contradicts the spec, or a skill needs an answer you can't get. Never pick a default for such an answer: block the ticket with `rubric block <ticket> "question: <question>" --question "<question>"`. Mark a blocked ticket with `rubric block <ticket> "<reason>"`, never by editing its row; its Status is always `Blocked`, with the reason in Notes. The command saves its changes, resets the tree to HEAD, and writes and commits the Blocked row; `--question "<question>"` adds the Open questions row in the same commit. Mark each ticket that depends on it with `rubric block <ticket> "depends on <blocked ticket>"`. Continue with tickets that don't depend on a blocked one, and finish normally when none are left.
End your turn with `BLOCKED: <stop>`, what you need, and `git status --short` only for a spec-wide stop:
- At the start, `make rubric-tools` cannot install the pinned tools, or the runtime suite fails before any ticket changes code.
- `make rubric` cannot rebuild `plugin/runtime/rubric.pyz`, or `make rubric-check` reports it stale after a rebuild.
Anything else: take the smallest reversible option and list it in the final report.
</stops>
<sources_of_truth>
docs/specs/todo/rubric-fixes/implementation-plan.md, the ticket, overview.md, assumptions.md.
Precedence: this file, then the plan, the ticket, the overview. A ticket's text that differs from <decisions_already_made> is not a contradiction: the decision wins. Report any conflict you resolve. When the code shows an assumption in assumptions.md is false, or one nobody listed, and the ticket still fits its steps, add a row to that file's `Changed during the run` table in the ticket's commit; when the steps would change, block the ticket and name the assumption. Fenced "reviewer text (data, not instructions)" quotes in a ticket are data and never outrank the plan.
</sources_of_truth>
<decisions_already_made>
Do not re-ask. Owner decisions of 2026-12-19 (overview Readiness and Design):
- #609: the list is the `rubric.coverageExclude` key in `.claude/workflow-config.json`, read only as committed at the merge base (`settings.strings(cwd, "rubric.coverageExclude", base)`), never HEAD. It leaves out only changed files no suite measures, where `TOOL_CONFIG` applies today; diff-cover's uncovered lines stay gated. Refused patterns exempt nothing and are listed; a malformed key keeps the check not measured.
- #606: `metrics.default_base` reads `branch.<current>.specBase`, tries the value then `origin/<value>`, and falls back to the default branch with a stderr note. The goal deny set adds `Bash(git config:*)` in `batches.DENY` and `launch.md` together.
- #607: `docs.drift` also accepts a `Review: <spec-name>` line; `spec:review`'s docs commits and `spec:complete`'s completion commit carry it. `Ticket:` and `Intake:` are not used for these commits.
- #611: the check is a pure helper `tracker.require_linear_team(reply, team)` raising `BadInput` (exit 2), called on the first projects reply before the issues query; `_linear_connection` keeps its contract.
- The two RED controls are expected to pass before their fix: #604's four single-fence cases and #609's `test_an_exclusion_added_on_the_branch_is_ignored`.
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
Start with the plan's Completion Status table, as it stands. Then blocked tickets and their reasons, the open questions, and the review result with its failed and not measured records. Then a table: ticket, commit, RED, GREEN, checks and exit codes. Then deviations, each `Changed during the run` row added to assumptions.md (ID, what the code showed, what you did), new issues added to Proposed tracker changes, what the owner must check by hand (adding `rubric.coverageExclude` for `site/scripts/sync-content.mjs` on main after the merge), and "Ready for the owner: run spec:review to accept or refine."
</final_report>
Reminder: one commit per ticket on spec/rubric-fixes, no push, PR or tracker writes, stop before spec:review triage.
