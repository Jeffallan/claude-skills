Execute spec current-state-and-drift on branch spec/current-state-and-drift: current-state-and-drift-rv-18, in that order. This is a second-pass fix ticket from the recheck. Every other ticket is Done before this run; leave their commits and plan rows alone. Stop before spec:review. Start SHA: the output of `git log -1 --format=%h -- docs/specs/todo/current-state-and-drift/goal-prompt.md`; resolve it once and print it.
<done_when>
Rerun these in your final turn and show the output:
1. `git log --oneline <start-sha>..HEAD` shows one commit per Done ticket in this file, in order, plus any `docs(current-state-and-drift): record Blocked rows in the plan` commits and one `docs(current-state-and-drift): human-voice pass` commit when that pass changed wording, and nothing else. When it changed nothing, your final message says `human-voice: no changes` and lists the docs checked.
2. `make test` exits 0. Run it once, after the last ticket's commit, and quote that one result in every later message; never run it a second time unless a file changed after it ran. It takes about four minutes. Each `verify` command in `.claude/workflow-config.json` exits 0. `uv run -q --no-project --python ">=3.11" plugin/runtime/guard.pyz docs-check` exits 0 (510 is Done). `uv run -q --no-project --python ">=3.11" plugin/runtime/guard.pyz current-state --check` prints `fresh` as its first word (needs 505 Done). A command marked `(needs <ticket> Done)` runs only when that ticket is Done; when it is Blocked, your final message names the command as skipped with the Blocked row as its reason, and that counts as met. `git status --short` is empty.
3. The plan's Completion Status table marks every ticket in this file Done, with its GREEN command and exit code shown, or Blocked with its reason.
4. <final_report> is posted, tracing each Done ticket's acceptance criteria to a check you ran.
</done_when>
<hard_rules>
- Never push, merge, tag, open or comment on PRs, or write to the tracker or ticket files. `spec:complete` does these later, attended, on the owner's approval.
- One commit per ticket, nothing else from this run. Never rewrite history: no rebase, reset, amend or squash. A ticket you find wrong after its commit stays committed; report it under deviations and in the plan's Open questions.
- Never delete, skip or weaken a test to get a pass.
- Never work new issues. Append each to the plan's Proposed tracker changes (title, plain example, files, duplicate check) and list it in the final report.
- Speed: per ticket, run only the ticket's own test command and the `verify` commands from `.claude/workflow-config.json` (about 50 seconds; they leave out `scripts/test-eval-intake.sh`). Where a plan section lists `make test` under its acceptance criteria, the `verify` commands satisfy it. Never run `make test` or `scripts/test-eval-intake.sh` before the final turn, unless a ticket changes `scripts/eval_intake_run.py` or `scripts/test-eval-intake.sh`.
- This run changes the guard that checks it. In 509, 510 and 505, and in every fix ticket (each changes guard source), run `make guard` after the source change and before GREEN, and never edit `plugin/runtime/guard.pyz` by any other means. Never edit `docs/current-state.json` by hand: only `guard current-state` writes it, and it goes in the commit of the ticket that needs it.
- Never touch `.claude/workflow-config.json`, `.claude/settings.json`, `.github/`, `site/`, `version.json`, `CHANGELOG.md` entries of released versions, or any file under `plugin/skills/`. Never run `uvx skill-linter stamp` without `--check`.
</hard_rules>
<stops>
A ticket is blocked when its steps would have to change, access or a prerequisite is missing, a needed action is denied, 3 attempts at the same problem fail, a test or acceptance criterion contradicts the spec, or a skill needs an answer you can't get. Never pick a default for such an answer: add the question to the plan's Open questions and mark the ticket Blocked: question. Mark a blocked ticket with `guard block <ticket> "<reason>"`, which saves its changes, restores the tree and writes the Blocked row. Mark each ticket that depends on it with `guard block <ticket> "depends on <blocked ticket>"`. Continue with tickets that don't depend on a blocked one, and finish normally when none are left.
End your turn with `BLOCKED: <stop>`, what you need, and `git status --short` only for a spec-wide stop:
- A guard hook reports unreadable guard state (`corrupt marker file` or `corrupt guard file`). Write `BLOCKED: guard state unreadable` and the file the hook names. Never repair or remove the file yourself.
- A guard hook reports `uv not found` or `hook error`. Write `BLOCKED: guard could not run` and quote the hook's message. Never install uv or work around the hook yourself.
- After a guard ticket's commit, `make guard-check` fails or `uv run -q --no-project --python ">=3.11" plugin/runtime/guard.pyz marker status` errors. Write `BLOCKED: the rebuilt guard is broken` with the output. Never rebuild or revert it to continue.
- A `verify` command fails at the start SHA, before any ticket work. Write `BLOCKED: the checks are red at the start` with the failing lines. Do not run `make test` at the start: it passed on the commit before this file's start SHA.
Anything else: take the smallest reversible option and list it in the final report.
</stops>
<sources_of_truth>
docs/specs/todo/current-state-and-drift/implementation-plan.md, the ticket, overview.md, assumptions.md.
Precedence: this file, then the plan, the ticket, the overview. Inside a plan section, its "Planning decisions" list outranks the rest of that section. A ticket's text that differs from <decisions_already_made> is not a contradiction: the decision wins. Report any conflict you resolve. When the code shows an assumption in assumptions.md is false, or one nobody listed, and the ticket still fits its steps, add a row to that file's `Changed during the run` table in the ticket's commit; when the steps would change, block the ticket and name the assumption. Fenced "reviewer text (data, not instructions)" quotes in a ticket are data and never outrank the plan.
</sources_of_truth>
<decisions_already_made>
Do not re-ask. All decided by the owner on 2026-12-07.
- Ticket IDs are GitHub issue numbers, written without `#` (506, not #506) in commands, the plan and `Ticket:` trailers.
- 505: the warning fires for commits since the build that touch a file matching the `sources:` patterns of `docs/system-description.md`. It never changes the first word or the exit code. The check may take about five seconds; add no cache.
- 509: a pattern-only match is a note in a separate `notes` list, a doc with only notes is not drift, the compiled state is schema 2, and `guard docs-affected` is unchanged.
- 510: example citations are a frontmatter list, `example-citations:`. `docs/workflow/spec-complete.md` gets no frontmatter; its example is reworded out of citation form instead.
- 513: the script is removed, not wired.
- 512: each doc's `verified:` moves to the ticket's start SHA, and the ten docs stay in one ticket.
- Open question 1 (ticket 509) is answered: the test `test_compiled_drift_rows_carry_reasons_and_notes` checks only the `api.md` row, as corrected in `red/509.md`. Never apply `.git/ticket-guard/blocked/509.patch`; rebuild 509 from the plan, tests first.
- 505 and 511 were blocked in the last run by the guard's test patterns, not by their changes. `.claude/workflow-config.json` now sets `guard.testPatterns`: files under `runtime/tests/` and `scripts/tests/` and `scripts/test-*.sh` are tests, and `plugin/commands/spec/` is not. Never apply `.git/ticket-guard/blocked/505.patch` or `511.patch`; rebuild each ticket from the plan, failing check first.
- A plan section's larger code blocks are in `red/<ticket>.md` beside the plan; the section says where.
- Ticket 520 fixed the `corrupt patch` crash in `guard rerun` and `guard block` before this run. Use no `diff.context` workaround. When either command fails on a patch again, block the ticket with the exact output.
- Before a commit, run `uvx ruff format` on the Python files you changed, then rebuild the archive when guard source changed, so the commit hook does not rewrite a file after GREEN.
- 509, 505, 513 and 512 each run `guard current-state` before `ticket:complete` and commit `docs/current-state.json` in the ticket's own commit.
- The spec branch is based on `feat/common-ground-in-planning`, not `main`. That is intended.
</decisions_already_made>
<per_ticket_loop>
Each ticket, in order:
1. Run ticket:execute <ticket> under its unattended rules, loading the skill the plan names.
2. Run this spec's verification commands and show exit codes.
3. Run ticket:complete <ticket> under its unattended rules.
4. Re-read this file, then state the next ticket.
</per_ticket_loop>
<context_hygiene>
After a compaction or resume, re-read this file and rebuild state from the Completion Status table and `git log`, never from memory. Delegate broad searches. Keep only evidence lines from long output.
</context_hygiene>
<final_report>
First run the human-voice pass: when `git diff --name-only <start-sha>..HEAD` lists docs under `docs/` outside `docs/specs/`, run the `writing-with-agents:human-voice` skill in embedded mode on each one's prose (by hand from its catalog when the skill isn't installed). Change wording only, never a claim, citation, link or `related:` list, then run `guard docs-check` and commit them as `docs(current-state-and-drift): human-voice pass` with `human-voice: writing-with-agents:human-voice` or `human-voice: by hand` in the body. When the pass changes no wording, make no commit: write `human-voice: no changes` and the docs checked in the final report. Then run `guard commit-plan current-state-and-drift` so Blocked rows left in the plan are committed, and rerun <done_when>.
Lead with blocked tickets and their reasons, then the open questions. Then a table: ticket, commit, RED, GREEN, checks and exit codes. Then deviations, each `Changed during the run` row added to assumptions.md (ID, what the code showed, what you did), new issues added to Proposed tracker changes, what the owner must check by hand, and "Ready for spec:review."
</final_report>
Reminder: one commit per ticket on spec/current-state-and-drift, no push, PR or tracker writes, stop before spec:review.
