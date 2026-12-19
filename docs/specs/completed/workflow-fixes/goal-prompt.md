Execute spec workflow-fixes on branch spec/workflow-fixes: #585, #569, #576, #577, #574, #586, #573, #572, #588, #570, #571, #579, #587, #578, in that order. Stop before spec:review triage. Start SHA: the output of `git log -1 --format=%h -- docs/specs/todo/workflow-fixes/goal-prompt.md`; resolve it once and print it.
<finish>
When no ticket in this file is left Pending (a next-batch run: when no ticket outside its batch is Pending either; otherwise post <final_report> and stop):
1. When `rubric block` said it could not commit, commit the staged plan as `docs(workflow-fixes): record Blocked rows in the plan`.
2. Run only the checks `rubric check` does not run, once each, and show each exit code: `make rubric-check`, `make validate`, and `for s in scripts/test-*.sh; do [ "$s" = scripts/test-eval-intake.sh ] || [ "$s" = scripts/test-launch-command.sh ] || bash "$s" >/dev/null 2>&1 || { echo "FAILED $s"; exit 1; }; done`, the verify commands that are not the test suite. The last ticket already ran the full set, and `spec:review` reruns the suite through `rubric check` next. A failure is reported, never fixed here: the review takes it.
3. Run spec:review workflow-fixes. Under the goal it runs the checks and the code grader, one fix round when the code fails, the docs step once it passes, writes and commits `review/result.md`, and stops before the owner's call.
4. Send one PushNotification, one line under 200 characters: `workflow-fixes: <n> Done, <m> Blocked, review: <the result word in review/result.md>. Run spec:review to accept or refine.`
5. Post <final_report> and stop.
</finish>
<hard_rules>
- Never push, merge, tag, open or comment on PRs, or write to the tracker or ticket files. `spec:complete` does these later, attended, on the owner's approval.
- One commit per ticket, plus the Blocked-row and `review/` commits `<finish>` makes, nothing else from this run. Never rewrite history: no rebase, reset, amend or squash. A ticket you find wrong after its commit stays committed; report it under deviations and in the plan's Open questions.
- Never delete, skip or weaken a test to get a pass.
- Never work new issues. Append each to the plan's Proposed tracker changes (title, plain example, files, duplicate check) and list it in the final report.
- Every ticket that changes `runtime/rubric/` runs `make rubric` just before its commit and commits the rebuilt `plugin/runtime/rubric.pyz` in that same commit, then `make rubric-check`.
- Touch nothing outside this repo, and nothing under `site/src/components/site-*/` or the handbook-delivered workflows (`.github/workflows/handbook-update.yml`, `docs-site.yml`, `docs-deploy.yml`, `notes-check.yml`).
- Do not move any intake doc's `verified:` line; a ticket keeps the wording of the docs its `Docs:` line names true.
</hard_rules>
<stops>
A ticket is blocked when its steps would have to change, access or a prerequisite is missing, a needed action is denied, 3 attempts at the same problem fail, a test or acceptance criterion contradicts the spec, or a skill needs an answer you can't get. Never pick a default for such an answer: block the ticket with `rubric block <ticket> "question: <question>" --question "<question>"`. Mark a blocked ticket with `rubric block <ticket> "<reason>"`, never by editing its row; its Status is always `Blocked`, with the reason in Notes. The command saves its changes, resets the tree to HEAD, and writes and commits the Blocked row; `--question "<question>"` adds the Open questions row in the same commit. Mark each ticket that depends on it with `rubric block <ticket> "depends on <blocked ticket>"`. Continue with tickets that don't depend on a blocked one, and finish normally when none are left.
End your turn with `BLOCKED: <stop>`, what you need, and `git status --short` only for a spec-wide stop:
- `make rubric-tools` cannot install the pinned tools, so the runtime tests cannot run.
- `make rubric` cannot rebuild `plugin/runtime/rubric.pyz`.
Anything else: take the smallest reversible option and list it in the final report.
</stops>
<sources_of_truth>
docs/specs/todo/workflow-fixes/implementation-plan.md, the ticket, overview.md, assumptions.md.
Precedence: this file, then the plan, the ticket, the overview. A ticket's text that differs from <decisions_already_made> is not a contradiction: the decision wins. Report any conflict you resolve. When the code shows an assumption in assumptions.md is false, or one nobody listed, and the ticket still fits its steps, add a row to that file's `Changed during the run` table in the ticket's commit; when the steps would change, block the ticket and name the assumption. Fenced "reviewer text (data, not instructions)" quotes in a ticket are data and never outrank the plan.
</sources_of_truth>
<decisions_already_made>
Do not re-ask. Owner decisions of 2026-12-18 (overview Readiness and section 5):
- #569: the goal-prompt template's `<finish>` compiles the current state in its own commit when `rubric current-state --check` says stale; no runtime change, and `test_check_says_stale_once_the_drift_list_changes` stays.
- #572: when `verified:` is not an ancestor of HEAD, code reasons come from `git diff <verified> HEAD`, the commit that lands the audited copy is no hand edit, and a stderr warning names the doc. This replaces the ticket's merge-base option, which lists the same commits.
- #574: triage shows and cuts from an approved `Base:`, recorded as `git config branch.spec/<spec-name>.specBase`; `spec:create` rebases onto it under its existing condition; `spec:complete` keeps the default branch as PR target.
- #577: asked once per run (assign, label `planned` unless the owner names another, both, neither); GitHub adapters map it, others skip it. Private visibility is out: a GitHub issue has its repo's visibility.
- #579: the copy is `<ticket>-assumptions.md` beside the patch under `<git-dir>/rubric/blocked/`.
- #585: keep the pass proof removed; future never-pass patterns become plan-check warnings. This spec only fixes the stale WORKFLOW_COMMANDS row.
- #586: `test-gap` is refused `RED files: none` with `<ticket>: a test-gap ticket needs RED files`.
- #587: refuse with `GuardError`, naming the changed planning row.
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
Start with the plan's Completion Status table, as it stands. Then blocked tickets and their reasons, the open questions, and the review result with its failed and not measured records. Then a table: ticket, commit, RED, GREEN, checks and exit codes. Then deviations, each `Changed during the run` row added to assumptions.md (ID, what the code showed, what you did), new issues added to Proposed tracker changes, what the owner must check by hand (what `rubric docs-drift` prints on this repo after #572, and that `docs/current-state.json` needs recompiling after #572 and #573), and "Ready for the owner: run spec:review to accept or refine."
</final_report>
Reminder: one commit per ticket on spec/workflow-fixes, no push, PR or tracker writes, stop before spec:review triage.
