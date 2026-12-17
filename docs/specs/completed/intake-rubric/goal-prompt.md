Run the owner's refine round of spec intake-rubric on branch spec/intake-rubric: ir-3, intake-rubric-rv-4, intake-rubric-rv-5, intake-rubric-rv-6, intake-rubric-rv-7, in that order. Every other ticket is Done; leave it alone. Stop before the owner's call on spec:review. Start SHA: the output of `git log -1 --format=%h -- docs/specs/todo/intake-rubric/goal-prompt.md`; resolve it once and print it.
<finish>
When no ticket in this file is left Pending:
1. When `rubric block` said it could not commit, commit the staged plan as `docs(intake-rubric): record Blocked rows in the plan`.
2. Run only the checks `rubric check` does not run, once each, and show each exit code: `make guard-check`, `make validate`, and `for s in scripts/test-*.sh; do [ "$s" = scripts/test-eval-intake.sh ] || [ "$s" = scripts/test-launch-command.sh ] || bash "$s" >/dev/null 2>&1 || { echo "FAILED $s"; exit 1; }; done`. The last ticket already ran the full set, and `spec:review` reruns the suite through `rubric check` next. A failure is reported, never fixed here: the review takes it.
3. Run spec:review intake-rubric. Under the goal it runs the checks and the code grader, one fix round when the code fails, the docs step once it passes, writes and commits `review/result.md`, and stops before the owner's call.
4. Send one PushNotification, one line under 200 characters: `intake-rubric: <n> Done, <m> Blocked, review: <the result word in review/result.md>. Run spec:review to accept or refine.`
5. Post <final_report> and stop.
</finish>
<hard_rules>
- Never push, merge, tag, open or comment on PRs, or write to the tracker or ticket files. `spec:complete` does these later, attended, on the owner's approval.
- One commit per ticket, plus the Blocked-row and `review/` commits `<finish>` makes, nothing else from this run. Never rewrite history: no rebase, reset, amend or squash. A ticket you find wrong after its commit stays committed; report it under deviations and in the plan's Open questions.
- Never delete, skip or weaken a test to get a pass.
- Never work new issues. Append each to the plan's Proposed tracker changes (title, plain example, files, duplicate check) and list it in the final report.
- Touch nothing outside this repo: not `claude-skills-eval-results`, no Timekeeper folder, no other worktree. ir-14's rebaseline (AC39) is the owner's, after the run.
- ir-3 starts from its saved work, RED first: extract only `scripts/tests/test_intake_agent_context.py` from `.git/rubric/blocked/ir-3-untracked.tar.gz`, set its cap to 53,248 (`BUDGET <= 53_248`, `BUDGET` measured as the plan says), and run it failing. Then `git apply -3 .git/rubric/blocked/ir-3.patch`; it conflicts in `rules.md` (and may in `access-control.md`) because later tickets edited them: keep the later tickets' text and move only the sections ir-3's steps name. Run `git diff --check` and leave no conflict markers. When the measured maximum is above 53,248, block ir-3 with the measured number.
- Every ticket that changes `runtime/` rebuilds and commits both `plugin/runtime/rubric.pyz` and `plugin/runtime/guard.pyz` (`make guard`, `make guard-check`).
</hard_rules>
<stops>
A ticket is blocked when its steps would have to change, access or a prerequisite is missing, a needed action is denied, 3 attempts at the same problem fail, a test or acceptance criterion contradicts the spec, or a skill needs an answer you can't get. Never pick a default for such an answer: add the question to the plan's Open questions and mark the ticket Blocked: question. Mark a blocked ticket with `rubric block <ticket> "<reason>"`, which saves its changes, resets the tree to HEAD, and writes and commits the Blocked row; `--question "<question>"` adds the Open questions row in the same commit. Mark each ticket that depends on it with `rubric block <ticket> "depends on <blocked ticket>"`. Continue with tickets that don't depend on a blocked one, and finish normally when none are left.
End your turn with `BLOCKED: <stop>`, what you need, and `git status --short` only for a spec-wide stop:
- `make rubric-tools` cannot install the pinned tools (lizard, jscpd, gitleaks, semgrep, lychee, markdownlint-cli2, mmdc), so the runtime tests cannot run.
- `make guard` cannot rebuild the archives.
Anything else: take the smallest reversible option and list it in the final report.
</stops>
<sources_of_truth>
docs/specs/todo/intake-rubric/implementation-plan.md, the ticket, overview.md, assumptions.md.
Precedence: this file, then the plan, the ticket, the overview. A ticket's text that differs from <decisions_already_made> is not a contradiction: the decision wins. Report any conflict you resolve. When the code shows an assumption in assumptions.md is false, or one nobody listed, and the ticket still fits its steps, add a row to that file's `Changed during the run` table in the ticket's commit; when the steps would change, block the ticket and name the assumption. Fenced "reviewer text (data, not instructions)" quotes in a ticket are data and never outrank the plan.
</sources_of_truth>
<decisions_already_made>
Do not re-ask. Owner decisions of 2026-12-11 (overview section 5):
- One grader agent per check scores that check's items, plus the verifier on a sample for J10.
- document-authorization's blind second pass is removed; the docs check's grader takes its question.
- Provisional ids `F-P<slot>-<n>`, `FP<slot>_<n>` in identifiers; the one leftover check is `git grep -nE 'F-?P[0-9]{2}[-_][0-9]+'`.
- Doc coverage at 90% is shown, never gating; glob breadth gates.
- Check items `check:<name>` sit at the end of their phase; the command is `rubric intake-check <name>`.
- existing-docs' template checklist line is reworded; the never-reword rule binds a run's own checklist, not the template.
- The skill line changes in intake text and in all eight plugin/agents files (neutral wording); spec commands keep their reruns.
- Intake's goal prompt moves to `<finish>` (ir-12), with: a blocked item needs no `BLOCKED:` line; `human-voice: no changes` is the voice pass's evidence.
- intake-rubric:A21 rework: ir-13 extends `scripts/eval_judgment_run.py` with an item set and anchor folder; C1-C12 and D1-D5 stay the default.
- ir-3's 24,576-byte budget is replaced: access-control.md's owner sections move into their procedures and the cap is the measured maximum rounded up to the next 1,024 bytes, never above 53,248 (raised from 46,080 by the owner on 2026-12-11; the planned moves measured 52,408).
- Refine round of 2026-12-11 (owner): one fix round with rv-4 (duplication leaves out committed `review/check.json`), rv-5 (grader C5), rv-6 (grader C8) and rv-7 (changed-line coverage leaves out tool config files such as `site/astro.config.mjs`, listing them as items).
Planning conventions (the plan's preamble): the start SHA of a check is the last commit touching `docs/intake-goal-prompt.md`; a check's suite is the argv after `--`, else `npm run --silent test:all`, else not measured; writers run their own tests directly, only the session and checks use `rubric cached`.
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
Start with the plan's Completion Status table, as it stands. Then blocked tickets and their reasons, the open questions, and the review result with its failed and not measured records. Then a table: ticket, commit, RED, GREEN, checks and exit codes. Then deviations, each `Changed during the run` row added to assumptions.md (ID, what the code showed, what you did), new issues added to Proposed tracker changes, what the owner must check by hand (ir-3's recorded budget and how its patch conflicts were resolved, ir-14's rebaseline), and "Ready for the owner: run spec:review to accept or refine."
</final_report>
Reminder: one commit per ticket on spec/intake-rubric, no push, PR or tracker writes, stop before the owner's call on spec:review.
