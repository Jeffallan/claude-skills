Execute spec rubric-review-flow on branch spec/rubric-review-flow: rrf-12, rrf-6, rrf-7, rrf-8, in that order. Stop before spec:review triage. Start SHA: the output of `git log -1 --format=%h -- docs/specs/todo/rubric-review-flow/goal-prompt.md`; resolve it once and print it.
<finish>
When no ticket in this file is left Pending:
1. Human-voice pass: when `git diff --name-only <start-sha>..HEAD` lists docs under `docs/` outside `docs/specs/`, run the `writing-with-agents:human-voice` skill in embedded mode on each one's prose (by hand from its catalog when the skill isn't installed). Change wording only, never a claim, citation, link or `related:` list, run `rubric docs-check`, and commit as `docs(rubric-review-flow): human-voice pass` with `human-voice: writing-with-agents:human-voice` or `human-voice: by hand` in the body. No change, no commit.
2. When `rubric block` said it could not commit, commit the staged plan as `docs(rubric-review-flow): record Blocked rows in the plan`.
3. Run `make guard-check`, `make validate`, `make guard-test`, `make scripts-test` and `for s in scripts/test-*.sh; do [ "$s" = scripts/test-eval-intake.sh ] || [ "$s" = scripts/test-launch-command.sh ] || bash "$s" >/dev/null 2>&1 || echo "FAILED $s"; done` once and show each exit code. A failure is reported, never fixed here: the review takes it.
4. Run spec:review rubric-review-flow. Under the goal it runs the checks, the grader and the pass rule, records `review/result.md`, and stops before the owner's call.
5. Send one PushNotification, one line under 200 characters: `rubric-review-flow: <n> Done, <m> Blocked, review <result word>. Run spec:review to accept or refine.`
6. Post the final report and stop.
</finish>
<hard_rules>
- Never push, merge, tag, open or comment on PRs, or write to the tracker or ticket files. `spec:complete` does these later, attended, on the owner's approval.
- One commit per ticket, plus the human-voice, Blocked-row and `review/` commits `<finish>` makes, nothing else from this run. Never rewrite history: no rebase, reset, amend or squash. A ticket you find wrong after its commit stays committed; report it under deviations and in the plan's Open questions.
- Never delete, skip or weaken a test to get a pass. Updating a shared-suite assertion that names text or behaviour a ticket's steps change is part of that ticket, done after its RED and listed under Tests added after RED.
- Never work new issues. Append each to the plan's Proposed tracker changes (title, plain example, files, duplicate check) and list it in the final report.
- This run executes on the plugin pinned at `.claude/worktrees/plugin-pin`. Edit only `plugin/` in this checkout; never touch the pin or `goal.extraArgs`.
- Tests run the pinned real tools, never stubs; network use is allowed. A test whose tool is missing fails, never skips. A pinned tool that will not install blocks the ticket with a question.
- Rebuild with `make guard` whenever `runtime/` changes, in the same commit.
- No absolute local paths, secrets or real-looking secret values in committed files. Anchor examples never quote gold data.
</hard_rules>
<stops>
A ticket is blocked when its steps would have to change, access or a prerequisite is missing, a needed action is denied, 3 attempts at the same problem fail, a test or acceptance criterion contradicts the spec, or a skill needs an answer you can't get. Never pick a default for such an answer: add the question to the plan's Open questions and mark the ticket Blocked: question. Mark a blocked ticket with `rubric block <ticket> "<reason>"`, which saves its changes, resets the tree to HEAD, and writes and commits the Blocked row; `--question "<question>"` adds the Open questions row in the same commit. Mark each ticket that depends on it with `rubric block <ticket> "depends on <blocked ticket>"`. Continue with tickets that don't depend on a blocked one, and finish normally when none are left.
End your turn with `BLOCKED: <stop>`, what you need, and `git status --short` only for a spec-wide stop:
- A guard hook reports unreadable guard state (`corrupt marker file` or `corrupt guard file`). Write `BLOCKED: guard state unreadable` and the file the hook names. Never repair or remove the file yourself.
- A guard hook reports `uv not found` or `hook error`. Write `BLOCKED: guard could not run` and quote the hook's message. Never install uv or work around the hook yourself.
- `make guard-test` or `make scripts-test` fails at the start SHA before any ticket changes code. Write `BLOCKED: suite red at start` and the failing tests.
Anything else: take the smallest reversible option and list it in the final report.
</stops>
<sources_of_truth>
docs/specs/todo/rubric-review-flow/implementation-plan.md, the ticket, overview.md, assumptions.md.
Precedence: this file, then the plan, the ticket, the overview. A ticket's text that differs from <decisions_already_made> is not a contradiction: the decision wins. Report any conflict you resolve. When the code shows an assumption in assumptions.md is false, or one nobody listed, and the ticket still fits its steps, add a row to that file's `Changed during the run` table in the ticket's commit; when the steps would change, block the ticket and name the assumption.
</sources_of_truth>
<decisions_already_made>
Do not re-ask. Overview owner decisions 1 to 9 hold as written. Plan-step decisions, 2026-12-10:
- 10 Shim gate: `spec:complete` Step 1 runs `guard gate` when `review/rollup.md` exists; otherwise it requires `review/result.md` with `**Result:** passed`, a fresh `rubric check` at HEAD exiting 0, and `guard decide <ticket> accepted` per Blocked ticket (rrf-5).
- 11 rrf-10 moves `spec:status` to `rubric spec-status`; it shows no "Ready to complete" until rrf-5's gate column.
- 12 rrf-10 switches the intake files too; `plugin/skills/ticket-guard/**` stays as it is.
- 13 The evals that measure the guard and docs:verify stay unchanged in this spec; guard-removal retires them.
- 14 rrf-12 commits `.markdownlint-cli2.jsonc` with MD013 and every rule the current docs break wholesale turned off.
- 15 The `goal.allow` default is `["Skill"]`.
- 16 `Intake:` trailer on the description commit (rrf-8); `Allow:` and `Allow break:` plan lines, `Files:` optional with the old match as fallback, globs may span folders (rrf-11); the session prints old rulings, outside the grader's brief (rrf-4); D1 has its own grader (rrf-7); the doc writer edits Markdown only (rrf-6); a flag is a score of 0 (rrf-9); `flagged` is not a pass and gets no fix ticket (rrf-5); the README network sentence is rrf-5's.
- 17 Each ticket's RED tests live in new files of its own; edits to shared test suites come after its RED, so no ticket freezes a file a later one must change.
- 18 rrf-12's install check reads markdownlint-cli2's version line, since the pinned 0.24.2 prints its help and exits 2; `_probe` accepts a tool whose help exits nonzero but names it (owner, 2026-12-10).
- Pins: lychee 0.24.2, markdownlint-cli2 0.24.2, @mermaid-js/mermaid-cli 12.2.0. The result words are `passed`, `failed` and `flagged`, matching `rubric check`.
</decisions_already_made>
<per_ticket_loop>
Each ticket, in order:
1. Run ticket:execute <ticket> under its unattended rules, loading the skill the plan names.
2. Run ticket:complete <ticket> under its unattended rules. It runs the full suite once for the ticket.
3. Re-read this file, then state the next ticket.
</per_ticket_loop>
<context_hygiene>
After a compaction or resume, re-read this file and rebuild state from the Completion Status table and `git log`, never from memory. Delegate broad searches. Keep only evidence lines from long output.
</context_hygiene>
<final_report>
Start with the plan's Completion Status table, as it stands. Then blocked tickets and their reasons, the open questions, and the review result with its failed and not measured records. Then a table: ticket, commit, RED, GREEN, checks and exit codes. Then deviations, each `Changed during the run` row added to assumptions.md (ID, what the code showed, what you did), new issues added to Proposed tracker changes, what the owner must check by hand, and "Ready for the owner: run spec:review to accept or refine."
</final_report>
Reminder: one commit per ticket on spec/rubric-review-flow, no push, PR or tracker writes, stop before spec:review triage.
