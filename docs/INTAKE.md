# Intake

Intake is how you adopt an existing codebase. It documents the code for the agents that will change it, writes tests that pin what the code does today, and records every bug it finds in one tracker. It runs once per project, before the first spec.

---

## What you get

| Output | Where | Written by |
|--------|-------|------------|
| Docstrings and module comments | Across the code | `document-codebase` |
| Reference docs, one aspect each | `docs/architecture/`, `docs/domain/`, `docs/security/`, `docs/flows/`, `docs/operations/` | the twelve `document-*` procedures |
| An index of those docs | `docs/README.md`, or `docs/README-intake.md` beside your own | `create-onboarding` |
| A test harness with a smoke test per layer | Your test tree and package scripts | `testing-setup` |
| Characterization tests | Your test tree | `testing-features`, `-authorization`, `-owasp`, `-user-flows` |
| The findings tracker | `docs/intake-findings.md` | the intake session, appending what every procedure reports under `Tracker edits:` |
| A measured tech-debt baseline | `docs/quality/tech-debt.md` | `tech-debt` |
| A baseline spec | `docs/specs/completed/baseline/overview.md` | `create-system-description` |
| A system description | `docs/system-description.md` | `create-system-description` |

The docs are written for an agent to rely on as the implementation contract, so every documentation command ends with an accuracy audit against the code. They cite only the project's own code; for an installed dependency they name the package and the version the lockfile pins, never a path inside `node_modules/` or another vendored folder. The testing commands end by running what they wrote and showing the output.

## Characterize, don't fix

Intake changes docs, tests, test configuration and docstrings. It never changes how the application behaves, even when it finds a bug.

A bug gets an id in `docs/intake-findings.md` (`F-001`, `F-002`, ...) and, when a test touches it, two tests: one that passes and pins what the code does now, and a twin, skipped or marked expected-fail, that asserts what it should do. Both name the id. When someone fixes the bug later, the first test fails and the twin starts passing, which is the signal to delete one and un-skip the other.

You decide what happens to each finding at close-out: ticket it, accept the risk, or mark it invalid.

Every finding is committed with its severity. A security finding, at any severity and in any repo, keeps its reproduction detail (the requests, payloads, credentials and exploit steps) in `docs/intake-findings-restricted.md`. The agent that found it reports that detail as a `Restricted:` block under `Tracker edits:` in its item report, and the `intake` command writes it to the file. Intake adds that file to `.git/info/exclude` so it is never committed, and the tracker describes the problem in plain terms; the tests and findings check fails a security finding whose `What:` doesn't end with `Reproduction: restricted file.` The tests that pin the finding are committed, named for what they check and not for how to exploit it. Someone who reads them can still work out the attack, so they are the exposure that remains. Keep the restricted file somewhere safe until the findings are fixed: git doesn't carry it, so a fresh clone or another machine won't have it.

## Running it by hand

Run `/fullstack-dev-skills:intake` on a branch of its own. It creates `docs/intake-checklist.md` when it is missing and works it in order, one procedure per item. Each procedure runs in one of the plugin's agents (`doc-writer`, `test-writer`, `security-prober`, `architect`). An agent whose procedure has a checkpoint stops there to show you its scope; the command shows you a wave's scopes together, you confirm or correct them, and the same agents then write. Seven procedures, `existing-docs` among them, have no checkpoint: they note their scope in the checklist and write straight away. The command reviews what the agent changed and commits the item, staging only the files the agent reported, while the next agent already writes. Stop whenever you like; the next run starts from the first unchecked item. `intake <procedure>` runs or reruns one procedure.

1. **Findings tracker and existing docs.** The command starts `docs/intake-findings.md`, then `existing-docs` lists the docs you already have and maps them to the intake topics; later procedures check their claims against the code.
2. **Docstrings.** `document-codebase`. It runs your tests before and after and checks that no executable line changed.
3. **Reference docs.** The `document-*` procedures in waves, up to five writers at once: first the ten that read only the code, then the user model and features, then authorization. `create-onboarding` comes last so it can link them. Writers report their findings with provisional ids, and the command gives them real ids at the end of each wave.
4. **Harness.** `testing-setup` proves each layer (unit, integration, end-to-end) with a smoke test before any real test is written.
5. **Tests.** `testing-features`, `-authorization`, `-owasp` and `-user-flows` write at the same time, and the command commits them in checklist order. Each reads its matching doc.
6. **System description.** `create-system-description` writes the baseline spec and `docs/system-description.md`.
7. **Gate and close-out.** You do this by hand after the command ends: wire the cheap test layers into your PR checks and settle every finding.

Each phase ends with a check item the command runs itself, `rubric intake-check <name>`. A failing check sends the items it names back for another pass; a second fail on the same check blocks them with an open question; a hard stop (the restricted findings file exposed to git, a runtime dependency changed, a red suite) stops the run. After each check one grader agent, never the writer, scores that check's judgment items; the scores are shown and never fail the run.

The full checklist, with a copy-ready template, is `references/intake/checklist.md` in the plugin.

## Running it as a goal

Intake suits an unattended goal run: the work is long, every item has a check, and nothing in it needs a tracker or a push.

1. Cut a local branch, copy the checklist template to `docs/intake-checklist.md`, and fill the goal-prompt template (`references/intake/goal-prompt.md`) into `docs/intake-goal-prompt.md`. Commit both: that commit is the start SHA.
2. Launch a new session with the command in the template. It denies `AskUserQuestion`, pushes, PR and issue writes, and history rewrites for the whole run.
3. The run calls the `intake` command for each checklist item, one commit per item, and stops before the gate.

In a goal run nothing asks you anything, so no agent stops at its checkpoint. Each one does its item in one pass and reports the scope it would have shown as a draft, which goes in the item's checklist note. A choice you could reasonably make differently goes into the Open questions table of `docs/intake-findings.md` with the run's own best answer. The run carries on, writing up to five docs at once in Phase 1's waves. One read-only fact pass answers the questions of all ten W1 docs before they start, and while writers run, read-only agents already gather facts for the next item; check suites and scanners run in the background. Read that table first when the run ends.

A check item that hits a hard stop ends the run with `BLOCKED: hard stop: <reason>`.

Judge the run by its final message. It shows the final check's records (`rubric intake-check final`), or starts with `BLOCKED:` and names the stop. The run stops when every item through `check:final` is checked or blocked; a blocked item is a normal finish, and the final message quotes each unchecked item with its `BLOCKED:` note. Phase 4 is outside the run. It also gives the suite's counts from the `test-all.txt` that the final check writes (the session runs the suite through `rubric cached`, so a rerun on the same commit is reused), the blocked count among them, with each test layer that couldn't run here and why. A suite that exits 0 with blocked tests is not green.

## After intake

The baseline spec puts the existing system in the spec index, so `spec:create` finds it when a new spec touches the same feature areas. When a spec finishes, `spec:complete` proposes updates to `docs/system-description.md` for that spec, once, and applies the ones you approve. `spec:current` compiles the description into `docs/current-state.json`, which `spec:diff` and `common-ground` read.

## Scoring a run

The plugin repo has an eval for finished intake runs (`evals/intake/EVAL.md`). Save the reflog, the goal-session transcript and the test output when the run ends; the eval reads them alongside the repo and reports a pass or fail for each guarantee: docs with their audits, tests that cite findings, a green suite, a diff limited to docs and tests, and a clean goal session.

## Commands

| Command | Page |
|---------|------|
| All intake procedures, in order | [Intake phase](workflow/intake-phase.md) |
| The five testing procedures | [Capture behavior](workflow/intake-capture-behavior.md) |
| Every workflow command | [Workflow Commands](WORKFLOW_COMMANDS.md) |
