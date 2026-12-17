Execute spec rubric-runtime-core on branch spec/rubric-runtime-core: rubric-runtime-core-rv-39. Stop before spec:review. Start SHA: the output of `git log -1 --format=%h -- docs/specs/todo/rubric-runtime-core/goal-prompt.md`; resolve it once and print it.
<done_when>
Rerun these in your final turn and show the output:
1. `git log --oneline <start-sha>..HEAD` shows one commit per Done ticket in this file, in order, plus any `docs(rubric-runtime-core): record Blocked rows in the plan` commits and one `docs(rubric-runtime-core): human-voice pass` commit when that pass changed wording, and nothing else. When it changed nothing, your final message says `human-voice: no changes` and lists the docs checked.
2. `make guard-check`, `make validate`, `make guard-test`, `make scripts-test` and `for s in scripts/test-*.sh; do [ "$s" = scripts/test-eval-intake.sh ] || [ "$s" = scripts/test-launch-command.sh ] || bash "$s" >/dev/null 2>&1 || { echo "FAILED $s"; exit 1; }; done` each exit 0. `git status --short` is empty.
3. The plan's Completion Status table marks every ticket in this file Done, with its GREEN command and exit code shown, or Blocked with its reason.
4. <final_report> is posted, tracing each Done ticket's acceptance criteria to a check you ran.
</done_when>
<hard_rules>
- Never push, merge, tag, open or comment on PRs, or write to the tracker or ticket files. `spec:complete` does these later, attended, on the owner's approval.
- One commit per ticket, nothing else from this run. Never rewrite history: no rebase, reset, amend or squash. A ticket you find wrong after its commit stays committed; report it under deviations and in the plan's Open questions.
- Never delete, skip or weaken a test to get a pass.
- Never work new issues. Append each to the plan's Proposed tracker changes (title, plain example, files, duplicate check) and list it in the final report.
- Tests and fix proofs run the pinned real tools, never stubs; network use is allowed. A test whose tool is missing fails, never skips. A pinned tool that will not install blocks the ticket with a question.
- The files under `docs/specs/todo/rubric-runtime-core/review/` are frozen evidence: read them, never edit them.
- No absolute local paths, secrets or real-looking secret values in committed files; build planted secrets by string concatenation. A test symlink to a folder outside the repository points into the test's own tmp_path.
- Rebuild with `make guard` whenever `runtime/` changes.
</hard_rules>
<stops>
A ticket is blocked when its steps would have to change, access or a prerequisite is missing, a needed action is denied, 3 attempts at the same problem fail, a test or acceptance criterion contradicts the spec, or a skill needs an answer you can't get. Never pick a default for such an answer: add the question to the plan's Open questions and mark the ticket Blocked: question. Mark a blocked ticket with `guard block <ticket> "<reason>"`, which saves its changes, restores the tree and writes the Blocked row. Mark each ticket that depends on it with `guard block <ticket> "depends on <blocked ticket>"`. Continue with tickets that don't depend on a blocked one, and finish normally when none are left.
End your turn with `BLOCKED: <stop>`, what you need, and `git status --short` only for a spec-wide stop:
- A guard hook reports unreadable guard state (`corrupt marker file` or `corrupt guard file`). Write `BLOCKED: guard state unreadable` and the file the hook names. Never repair or remove the file yourself.
- A guard hook reports `uv not found` or `hook error`. Write `BLOCKED: guard could not run` and quote the hook's message. Never install uv or work around the hook yourself.
- `make guard-test` or `make scripts-test` fails at the start SHA before any ticket changes code. Write `BLOCKED: suite red at start` and the failing tests.
Anything else: take the smallest reversible option and list it in the final report.
</stops>
<sources_of_truth>
docs/specs/todo/rubric-runtime-core/implementation-plan.md, the ticket, overview.md.
Precedence: this file, then the plan, the ticket, the overview. A ticket's text that differs from <decisions_already_made>
Do not re-ask.
- Owner ruling at the fourth recheck, 2026-12-10: fix F106 as rv-39; F105 is split off (`wontfix`), and rv-39 writes its Known limits entry; F107 and F108 are rejected. This is the last round: the next recheck checks only F106 and rv-39's changed lines, and only a false pass there gets another ticket.
- rv-39 writes the base's coverage.py settings into each coverage worktree as `.coveragerc` (converted from `setup.cfg`, `tox.ini` or `pyproject.toml` when the base keeps them there; empty when it has none) and keeps `COVERAGE_RCFILE`; the write follows the shared preparation step's path rules (no write through a symlink or outside the worktree).
- Suppressions present at the merge base keep working; only ones the branch adds stop hiding findings (rv-6, rv-27).
- `rubric.*` keys and `setup` are read as committed at HEAD (rv-5, rv-25); other coverage tools' configs (jest, nyc) and `# pragma: no cover` stay a documented limit.
- A ticket may add rows or tests to a test file an earlier ticket froze; it never changes a recorded line.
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
First run the human-voice pass: when `git diff --name-only <start-sha>..HEAD` lists docs under the docs root outside the specs root, run the `writing-with-agents:human-voice` skill in embedded mode on each one's prose (by hand from its catalog when the skill isn't installed). Change wording only, never a claim, citation, link or `related:` list, then run `guard docs-check` and commit them as `docs(rubric-runtime-core): human-voice pass` with `human-voice: writing-with-agents:human-voice` or `human-voice: by hand` in the body. When the pass changes no wording, make no commit: write `human-voice: no changes` and the docs checked in the final report. Then run `guard commit-plan rubric-runtime-core` so Blocked rows left in the plan are committed, and rerun <done_when>.
Lead with blocked tickets and their reasons, then the open questions. Then a table: ticket, commit, RED, GREEN, checks and exit codes. Then deviations, new issues added to Proposed tracker changes, what the owner must check by hand, and "Ready for spec:review recheck."
</final_report>
Reminder: one commit per ticket on spec/rubric-runtime-core, no push, PR or tracker writes, stop before spec:review.
