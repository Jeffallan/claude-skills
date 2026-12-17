---
name: intake
description: Run intake on an existing codebase, documenting and testing what it does today through the intake agents, one checklist item at a time
argument-hint: "[procedure]"
---

# Intake

**Arguments:** `$ARGUMENTS`

The one entry point for intake. It works `docs/intake-checklist.md` in order: for each item it starts the agent that does that kind of work on the item's procedure, settles the procedure's checkpoint (attended, the owner confirms the scope; in a goal run the agent drafts it and goes on), reviews the diff and commits. Observing and judging stay apart (`references/intake/observations.md`): writers record what the code does as observations and file nothing, `adjudicator` agents judge every observation, and `rubric intake-file` files the verdicts. The agents write; this session decides, checks and commits. It ends with the system description.

- No argument: work the checklist from the first unchecked item without an unresolved `BLOCKED:` note, through Phase 3.
- A procedure name (`intake document-glossary`): run or rerun that one procedure. Anything after the name goes to the procedure as its options (`intake create-system-description --full`, `intake document-api backend/`).

Before the first item, read `${CLAUDE_PLUGIN_ROOT}/references/intake/rules.md`, `${CLAUDE_PLUGIN_ROOT}/references/intake/findings.md`, `${CLAUDE_PLUGIN_ROOT}/references/intake/observations.md`, `${CLAUDE_PLUGIN_ROOT}/references/intake/severity.md` and `${CLAUDE_PLUGIN_ROOT}/references/intake/checklist.md`. Load the `SendMessage` tool with ToolSearch (`select:SendMessage`): it is deferred, and an attended checkpoint resumes an agent with it.

`rubric <command>` below means `uv run -q --no-project --python ">=3.11" "${CLAUDE_PLUGIN_ROOT}/runtime/rubric.pyz" <command>`, the review checks bundled with this plugin. Type it out each time, or define a shell function (`rubric() { uv run -q --no-project --python ">=3.11" "${CLAUDE_PLUGIN_ROOT}/runtime/rubric.pyz" "$@"; }`); a variable holding the command fails in zsh, which doesn't split it into words.

## Flow

```mermaid
flowchart TD
  start([intake]) --> ed[W0 existing-docs: code-reader + doc-writer]
  ed --> w1[W1: document-codebase and nine document-* writers at once: doc-writer]
  w1 --> w2[W2: document-user-model, document-features]
  w2 --> w3[W3: document-authorization]
  w3 --> onb[W4: create-onboarding: doc-writer]
  w1 -. each doc as it commits .-> adj[adjudicator per observations file, in the background]
  w2 -.-> adj
  w3 -.-> adj
  adj --> file[rubric intake-verdicts, then intake-file per wave: commit file wave]
  onb --> cd[check:docs]
  file --> cd
  cd --> ts[testing-setup: test-writer, then rubric intake-route-tests]
  ts --> tf[testing-features, testing-user-flows: test-writer]
  ts --> tsec[testing-authorization, testing-owasp: security-prober]
  tf --> tr[rubric intake-test-results; contradictions and new observations to adjudicators; intake-file]
  tsec --> tr
  tr --> ctf[check:tests-and-findings]
  ctf --> td[tech-debt: doc-writer, reads debt.md]
  td --> sd[create-system-description: architect]
  sd --> done([report and checklist])
```

## Procedures and agents

Each procedure lives at `${CLAUDE_PLUGIN_ROOT}/references/intake/procedures/<procedure>.md` and runs in one agent. Its id in the checklist, its docs' `command:` frontmatter and its commits' `Intake:` trailer stays `intake:<procedure>`. `adjudicate` is the exception: it is no checklist item, and its verdicts reach git in the filing commits ("Judging observations").

| Agent | Procedures |
|-------|------------|
| `fullstack-dev-skills:doc-writer` | `existing-docs`, `document-codebase`, `document-file-tree`, `document-data-model`, `document-integrations`, `document-api`, `document-user-model`, `document-features`, `document-glossary`, `document-security`, `document-authorization`, `document-user-flow`, `document-config`, `document-analytics`, `create-onboarding`, `tech-debt` |
| `fullstack-dev-skills:test-writer` | `testing-setup`, `testing-features`, `testing-user-flows` |
| `fullstack-dev-skills:security-prober` | `testing-authorization`, `testing-owasp` |
| `fullstack-dev-skills:architect` | `create-system-description` |
| `fullstack-dev-skills:adjudicator` | `adjudicate`: one per observations file as its item commits, and one per file holding an id to rule again ("Judging observations") |
| `fullstack-dev-skills:code-reader` | facts for any of the above: an area the writer's discovery would otherwise read whole (a large codebase) |

## Setup

1. When `docs/intake-checklist.md` is missing, copy the template from `references/intake/checklist.md` with the date, the branch and its start SHA filled in. Attended, show it and confirm the branch first; intake runs on its own branch (`intake/<YYYY-MM-DD>`), never the default branch.
2. Decide the mode by the table in `${CLAUDE_PLUGIN_ROOT}/references/specs/unattended.md`: goal mode under a `/goal`, attended when `AskUserQuestion` is available, otherwise the wrong-session stop.
3. Detect the stack once (the package manifest and lockfile, the framework config, the test config) and pick the matching `fullstack-dev-skills:` language and framework skills, as "Skills" under "Session rules" below describes.

## Per item

1. **Pick.** Re-read the checklist and take the item (the next unchecked one, or the named procedure). An item that names no procedure (start the findings tracker, link the docs index from `CLAUDE.md`) is done here in this session, then goes to step 7.
2. **Name the procedure and its skills.** The procedure is `${CLAUDE_PLUGIN_ROOT}/references/intake/procedures/<procedure>.md`; the agent reads it, so this session doesn't. Print only its skills list, `sed -n '/^## Skills to load/,/^## /p' <path>`, and add the stack skills that apply. Name the path in every brief for the item: the intake eval opens the item at the first brief that names it.
3. **Start the agent** with the brief below. When it needs facts from a large area, start `code-reader` agents first (they only read, so several may run at once) and pass their reports in the brief.
   - **Goal run: one pass.** The agent runs the whole procedure. At the checkpoint it puts the scope it would have shown in its report under `Checkpoint draft:`, adds an Open questions row only under the rule in `references/intake/rules.md` ("In a goal run"), and goes on to write, audit or run and verify. Nobody answers a goal-run checkpoint, so the agent never stops there.
   - **Attended: discovery, then resume.** The agent runs up to the checkpoint, returns the scope and writes nothing. `existing-docs`, `document-file-tree`, `document-glossary`, `document-integrations`, `document-analytics`, `document-user-flow` and `create-onboarding` have no checkpoint: they write in one pass, attended too, and put their scope in the note.
4. **Checkpoint.** Goal run: the agent's drafted note carries its `Checkpoint draft:` into the checklist. Attended: show the checkpoint scopes once per wave, all of the wave's at once, and wait for the owner to confirm or correct them.
5. **Write.** Attended, resume the wave's agents with `SendMessage` in one message, each with its confirmed or corrected scope. It writes with its discovery still in context, runs the procedure's audit or run-and-verify phase, and reports. Phase 1 items run in waves and the Phase 3 testing items as one batch ("Waves", "Parallel testing writers" below); every other item is a wave of one.
6. **Check the report.** Its last line lists the skills it loaded, and its note names each skill it didn't load as `<skill> not loaded: <reason>`; keep that line in the checklist note and go on. Then review the item's diff yourself on its `Changed files:` paths only, since the next writer may already be writing: `git status --short -- <paths>` and `git diff -- <paths>` show only those files, and only what "What intake may change" in `references/intake/rules.md` allows. The agent ran the item's check (`rubric docs-check` or its own tests) after its last edit and put the output under `Checks:`. Rerun a check the agent ran only when the diff or the output gives a reason: the output is missing, failing or cut short, the command isn't the project's own, or the diff holds a change the run can't have covered. Each observations file the report lists passes `rubric intake-observations <slug>` (`<slug>` as `references/intake/observations.md` derives it from the doc's path). Fix a mechanical slip yourself (a missing comma, a misspelt field name); resume the agent with `SendMessage` and the failing lines for anything else, such as an observation with no `evidence` or a `does` that judges. The uncovered citations it lists are flag-only: put their count in the checklist note and never send an item back for them. Each doc's Gotchas section holds only its empty `<!-- gotchas:begin -->` and `<!-- gotchas:end -->` markers, since `rubric intake-file` fills them, and every UX-only row has a `Backed by`; resume the agent for any that doesn't.

7. **Commit.** No writer files a finding: `rubric intake-file` writes `docs/intake-findings.md` from the verdicts ("Judging observations"). Only `tech-debt` and `create-system-description`, which record no observations, may still report `Tracker edits:`; apply those here as `references/intake/findings.md` says. Append a documentation item's `Open questions:` rows to the tracker's Open questions table. Write each report's `Restricted:` blocks to `docs/intake-findings-restricted.md` once its observation has an `F-NNN` in `docs/intake-observations/ids.json`. Check the box. Paste the drafted note from the report under it (an item done in this session writes its own), correcting anything the diff or the report contradicts: the date, the evidence, the finding ids raised, the skills the agent reported loading (a skill it didn't load gets `<skill> not loaded: <reason>`), and its human-voice line for a documentation item. Then stage and commit:
   - When `docs/intake-findings-restricted.md` exists, confirm `git check-ignore -q docs/intake-findings-restricted.md` succeeds first; when it doesn't, add the path to `.git/info/exclude` before staging anything.
   - Stage with `git add -- <the paths under Changed files:>` plus the tracker and the checklist, dropping `docs/intake-findings-restricted.md`; never `git add` with `-A`, `.` or `-f`, which would pick up the next writer's half-written files.
   - Check that `git diff --cached --name-only` is a subset of the item's `Changed files:` list (its observations file and, for a testing item, its results file included), the tracker and the checklist; unstage anything else.
   - Commit the item's files and the checklist together with the drafted message, `<docs|test>(intake): <procedure>`, with the trailer `Intake: intake:<procedure>` (an item that names no procedure takes the trailer its checklist line names, when it names one) in the message's last paragraph, beside any other trailer (`Co-Authored-By:`) with no blank line between them: git reads trailers only from the last paragraph, so an `Intake:` line followed by a blank line and `Co-Authored-By:` is not a trailer. Check it with `git log -1 --format='%(trailers:key=Intake,valueonly)'`, and fix a wrong one with a follow-up commit, never an amend. Agents never commit.

Attended runs stop after an item when the owner says so; the checklist is the state the next run starts from.

### Check items

A `- [ ] \`check:<name>\`` item (`check:docs`, `check:harness`, `check:tests-and-findings`, `check:tech-debt`, `check:final`) sits after the last item it grades. `check:docs` runs once the last wave's filing commit is in; its records include `observations-valid`, the flag-only `observation-citations`, `verdicts-complete` and `filed`. `check:tests-and-findings` runs after the testing filing commit, with the `routed-results` record. This session runs it itself on committed HEAD: `rubric intake-check <name> 2>&1` (add `-- <the suite command>` when `package.json` has no `test:all` script; `check:final` also takes `--out <results-dir>/test-all.txt`, a path outside the repo, for the suite's output). It never writes; this session acts on its exit:

- **0, passed:** check the item with the note `Check: <name> passed at <short sha>` and commit the checklist with the trailer `Intake: check:<name>`.
- **1, failed:** write `Check: <name> failed at <short sha>` under the item and commit it with the same trailer. For each `back to: intake:<cmd>` line, uncheck that item, rerun it with the failing records in its brief, then run the check again. For each `blocked: intake:<cmd>` line (a second fail), write `BLOCKED: check:<name> failed twice` under that item and an Open questions row in `docs/intake-findings.md`, and go on.
- **3, flagged:** a gating record was not measured. Write `Check: <name> flagged at <short sha>` naming the missing tool, check the item, commit it with the same trailer, and go on.
- **4, hard stop:** stop. In a goal run the turn ends with `BLOCKED: hard stop: <reason>` as the goal prompt's `<stops>` says; attended, show the reason to the owner. The line never quotes the restricted file.
- **2:** fix the invocation (commit first, or the start SHA is missing) and run it again.

Each check starts one grader agent per check, one that is not the writer, to score that check's judgment items as `references/intake/grading.md` says; the scores are shown, never gating.

### Read-only work in parallel

Readers never wait for writers.

- Start independent `code-reader` agents in one message, so they run at once: an item's fact passes.
- While an item's writer runs, and while you review and commit its work, start the next item's `code-reader` fact pass: the inventory its first phase builds from the code (routes for `document-api`, models for `document-data-model`, settings for `document-config`, the units for `testing-features`), each fact cited `path::symbol`. Skip it when that code is small. Its brief says there is no procedure for it and names the area and the questions, never a procedure path and never a file the current item is writing: the intake eval opens an item's window at the first brief naming its procedure, so an early brief that names one cuts the current item's window short. Pass the report to the next writer under "Facts already gathered".
- Attended, the next item's discovery may also start early when its procedure reads none of the files the current item is writing. Show its scope to the owner once the current item is committed.
- Within a wave the next writer starts once the last report is in, and this session reviews and commits that item while the next one writes. Adjudicators run in the background beside the next wave's writers ("Judging observations"). Outside a wave and the testing batch, items run in order, since later docs read earlier ones.
- A check's suite runs in the background (Bash `run_in_background`), started as soon as the commit it checks is in; read its output before the commit or check that needs it, and keep working meanwhile.

### Waves

Phase 1 runs in five waves. A wave's writers read only the docs of earlier waves, so they write at once; the next wave starts once every item of this one is committed. The findings-tracker item runs before W0 and the docs-index link after W4, both in this session.

- W0: `existing-docs`
- W1: `document-codebase`, `document-file-tree`, `document-data-model`, `document-integrations`, `document-api`, `document-glossary`, `document-security`, `document-user-flow`, `document-config`, `document-analytics`
- W2: `document-user-model`, `document-features`
- W3: `document-authorization`
- W4: `create-onboarding`

At most five writers run at once, a wave width cap of 5: start the first five in one message and each next one as an earlier one's report comes in. The testing batch ("Parallel testing writers") uses the same mechanics. Adjudicators don't count against the cap.

Each writer whose procedure records observations returns `docs/intake-observations/<slug>.json` beside its doc, and leaves the doc's Gotchas as empty markers. It files nothing and decides nothing: whether a behaviour is a defect is the adjudicator's call.

1. **Start the wave's writers in one message**, each with the brief below plus the wave lines; each brief names its own procedure path, so the intake eval attributes each agent's work to its item. Goal run: each runs in one pass. Attended: start the discovery passes together, show the owner every scope at once, then resume them with `SendMessage` in one message, each with its confirmed or corrected scope.
2. **Wave lines** for each brief:
   ```
   Wave: <the wave's procedures> write at the same time in this tree. Write only your own files; leave shared fixtures, helpers and config alone when you can, and list any you change under Changed files.
   ```
3. **Check the wave** as each writer reports: each report as step 6 does, `rubric intake-observations <slug>` included, then `git status --short` against the `Changed files:` lists of every writer that has run beside it. One rule holds for every pair of overlapping writers, in a wave, the testing batch or a next writer started before a commit: a path in two writers' lists, or a changed path in none, is a shared file. The files `rubric` writes under `docs/intake-observations/` and the tracker are this session's, never shared files.
4. **Fall back to serial** on a shared file, since one file holding two items' edits can't be split across their commits. Keep the first item's change, in checklist order: restore the file (`git restore <path>`, or delete it when new), resume that item's agent with `SendMessage` to redo its own edit of the file, and commit it as below. Discard each later item that touched the file (`git restore` its tracked files, delete its new ones), and after the items before it are committed, resume its agent to write again on top of them, as a serial item with the per-item steps. Items that touched no shared file commit as below.
5. **Commit each item** in checklist order, one item per commit, its doc and its observations file together, as step 7 does. Two writers may record the same behaviour: leave both observations, since the adjudicator's `same_as` and `rubric intake-file`'s merge keep one issue for the same location and claim.
6. **Start its adjudicator** as each item with an observations file commits, in the background and beside the next wave's writers ("Judging observations").
7. **File the wave** once every adjudicator of the wave has reported and passed `rubric intake-verdicts <slug>`, as "Judging observations" steps 3 and 4 say. A wave with no observations files (W0, W4) files nothing.

### Judging observations

An `adjudicator` agent judges one observations file and writes only `docs/intake-observations/<slug>.verdicts.json`, one verdict per observation id. It reads code and never edits a doc, a test or the tracker.

1. **Start one per observations file** as that file's item commits, with the adjudicator brief below. It runs in the background, beside the next wave's writers and the adjudicators already running.
2. **Check its verdicts** when it reports: `rubric intake-verdicts <slug>`. A failure goes back to that adjudicator with `SendMessage` and the failing lines; a missing verdict, a defect with no `test_needed` and a `same_as` pointing at another `where` are all its to fix.
3. **File** once every verdict of the wave is in: `rubric intake-file`. It writes the tracker entries for each `defect` with its `F-NNN`: every defect at one `path::symbol` is one finding for that function, with one issue per distinct defect, numbered `(1) ... (2) ...` in each of its What, Impact, Recommendation and `Tests:` lines, and the finding rated at its highest issue. It keeps `ids.json`, adds each `unknown` verdict to the tracker's Open questions with its best guess, writes `debt.md` and fills each doc's Gotchas between its markers. Review its diff as step 6 reviews an item's.
4. **Commit the filing**: stage the tracker, `docs/intake-observations/ids.json`, `docs/intake-observations/debt.md`, the wave's verdict files and the wave's docs, and leave any other path it touched for that file's own commit. Commit as `docs(intake): file <wave>` (`file W1`) with the trailer `Intake: intake:file-<wave>` in the last paragraph, as step 7 places it.

**Re-adjudication.** After the testing batch, an adjudicator rules again on each id in `docs/intake-observations/readjudicate.json`, with the test's outcome as new evidence: one per observations file holding such ids, in re-adjudication mode. It rewrites only those ids' verdicts (`intended`, a corrected `defect`, or `unknown`).

### The W1 fact-pass brief

W1's ten writers read much of the same code. Once W0 is committed, start one `code-reader` with this brief, and pass its whole report to every W1 writer under "Facts already gathered". It replaces the per-item fact passes for W1.

```
Use the <stack skill> skill to read this codebase and answer the questions below. There is no procedure for this pass: write nothing, change no file, and cite every fact as path::symbol.
Project root: <path>. Docs already written: <W0's files>.
Report under one heading per area below, in this order, and say "none found" under a heading with nothing to report.
- document-codebase: the entry points, the top-level modules and what each one does.
- document-file-tree: the top-level folders and the generated, vendored or ignored ones.
- document-data-model: every model, table or schema, its fields, keys and relations, and the migrations.
- document-integrations: every outside service called, its client, its credentials setting and its timeouts.
- document-api: every route, handler, socket, webhook and job, with its method, path and the auth it checks.
- document-glossary: the domain terms the code names (models, states, roles) and where each is defined.
- document-security: authentication, sessions, tokens, password handling, CSRF, CORS and the security headers.
- document-user-flow: the user-facing journeys (sign-up, login, checkout, the main screens) and the handlers each one calls.
- document-config: every setting and environment variable, its default and where it is read.
- document-analytics: every tracking, metrics or logging call and the events it sends.
End your report with "Skills loaded: ...".
```

### Parallel testing writers

After `testing-setup`'s report is checked, run `rubric intake-route-tests` and commit the `docs/intake-observations/routes.json` it writes in `testing-setup`'s commit. Then `testing-features`, `testing-authorization`, `testing-owasp` and `testing-user-flows` write at once: they write separate test trees, and their write passes are a run's longest. They run as a wave ("Waves") and commit in checklist order. `create-system-description` stays serial after them.

1. **Start all four in one message**, as "Waves" step 1 says, each with the brief below plus the batch lines and its routed defects. When `testing-setup`'s note says `Parallel-safe: no`, run serially only the writers that share it (the resource the note names), in checklist order, and start the rest together.
2. **Batch lines** for each brief, in place of the wave lines:
   ```
   Parallel batch: testing-features, testing-authorization, testing-owasp and testing-user-flows write at the same time in this tree. Write only your own test files (and, for testing-authorization, docs/security/authorization.md); leave shared fixtures, helpers and config alone when you can, and list any you change under Changed files.
   Run every test command with INTAKE_TEST_RUN=<item> (your item's name): it gives you your own test database and stack. Run only your own test files as your check, never the whole suite; this session runs it once, at check:tests-and-findings.
   Routed defects: <one line per id routes.json gives your item: the observation id, its F-NNN from ids.json, its title, and its verdict's test_needed layer and assert; or none>.
   ```
   The writer writes the characterization test and the intended-behaviour test for each routed id (`references/intake/findings.md`), one result per routed id in `docs/intake-observations/results/<item>.json`, a `contradicts` result for any other id its tests show is judged wrong, and any new behaviour it meets as observations in `docs/intake-observations/<item>.json`. Each routed id is one issue of its finding, so a finding with several issues gets both tests per issue, listed on each issue's `Tests:` line.
3. **Check, fall back and commit** as "Waves" steps 3 to 5 say, in checklist order (`testing-features`, `testing-authorization`, `testing-owasp`, `testing-user-flows`), each commit with the item's tests, its results file and its observations file. An agent resumed to redo a shared file reruns its tests. `testing-authorization`'s matrix update stays its own commit after its tests.
4. **Apply the results** once all four are committed: `rubric intake-test-results`. It sends every `contradicts`, routed or not, back to the adjudicator through `readjudicate.json`. When it names a routed id with no result, resume that item's writer for it and commit the follow-up with the item's trailer.
5. **Judge again**: start adjudicators in the background, one in re-adjudication mode per observations file holding an id in `readjudicate.json`, and one per testing item that recorded new observations. Check each with `rubric intake-verdicts <slug>`, then run `rubric intake-file` and `rubric intake-route-tests` again. Resume a testing writer with `SendMessage` for each defect newly routed to its item, so it writes that id's two tests and its result, commit that as a follow-up with the item's trailer, and run `rubric intake-test-results` once more.
6. **Commit the filing** as "Judging observations" step 4 says, as `docs(intake): file testing` with the trailer `Intake: intake:file-testing`, its verdict files, `routes.json` and `readjudicate.json` included. `check:tests-and-findings` follows.

### The brief

Keep the line for the run's mode and drop the other.

```
Use the <skill> skill to <what this procedure produces>. Also load: <the other skills, each by exact name>.
Procedure: <plugin root>/references/intake/procedures/<procedure>.md. Read it, the files it names under <plugin root>/references/intake/, and <plugin root>/references/intake/observations.md (what an observation holds) before anything else.
Plugin root: <the value of ${CLAUDE_PLUGIN_ROOT}>. Project root: <path>. Options: <what followed the procedure name, or none>. Mode: <attended|goal run>.
<goal run> One pass: don't stop at the procedure's checkpoint. Put the scope it shows in your report under "Checkpoint draft:", follow the goal-run rule in rules.md, and go on to write.
<attended> Discovery only: run the procedure up to its checkpoint and return the scope it shows. Write nothing until I resume you.
Facts already gathered: <the W1 fact pass report for a W1 item, else the code-reader fact pass reports, or none>.
When your procedure records observations, record what the code does in docs/intake-observations/<slug>.json. Either way, file nothing: never edit docs/intake-findings.md, docs/intake-findings-restricted.md or the lines between a doc's gotchas markers. Run rubric intake-observations <slug> on your file before you report.
Before you report, run the item's check (rubric docs-check, spelled out in rules.md, for a documentation item; your own tests for a testing item). End your report with the item report in rules.md ("The item report"), then "Skills loaded: ..." listing the skills you loaded.
```

### The adjudicator brief

Print the skills list of `adjudicate.md` with the same `sed` as step 2 and add the stack skills. Keep the line for the mode and drop the other.

```
Use the <skill> skill to judge every observation in docs/intake-observations/<slug>.json. Also load: <the other skills, each by exact name>.
Procedure: <plugin root>/references/intake/procedures/adjudicate.md. Read it, <plugin root>/references/intake/observations.md and <plugin root>/references/intake/severity.md before anything else.
Plugin root: <the value of ${CLAUDE_PLUGIN_ROOT}>. Project root: <path>. Slug: <slug>.
<first ruling> Judge every id in the file. Other observations files committed so far are under docs/intake-observations/; an observation with the same where and claim gets same_as.
<re-adjudication> Rule again only on these ids, each with its current verdict and the test result that contradicts it: <id, test, outcome and note from results/<item>.json>.
Write only docs/intake-observations/<slug>.verdicts.json. End your report with "Skills loaded: ..." listing the skills you loaded.
```

## After the last item

Phase 4 (the gate) stays attended and outside this command. Report any Critical or High security finding that affects the deployed system first (id and one line, no reproduction detail), then a table (item, commit, evidence, finding ids), then blocked items and open questions, then the end-of-run suite, run once in this session as `rubric cached -- <test:all command> 2>&1` (`references/intake/rules.md`, "Suite runs"): its pass, fail and skip counts and the blocked count, with each blocked layer and its reason ("0 blocked" when none), then the findings counted by severity (Critical, High, Medium and Low) from `docs/intake-findings.md` as it stands. An exit 0 with blocked tests is not a green suite.

## Session rules

The parts of the intake rules only this session applies; the agents never read them.

### Agents and commits

The procedures run in writing agents (`doc-writer`, `test-writer`, `security-prober`, `architect`), and each `adjudicator` writes only its verdict file; `code-reader` agents only read.

- The `intake` command starts writing agents in waves (Phase 1) and one testing batch (Phase 3), several at once ("Waves" in the command), with adjudicators in the background beside them. No agent edits `docs/intake-findings.md` or `docs/intake-findings-restricted.md`: writers record observations, adjudicators write verdicts, and the command runs `rubric intake-file`, which writes the tracker, and writes the restricted file itself. `code-reader` agents may run beside the writer and each other, since they never write: the `intake` command starts the next item's fact pass while the current item writes.
- Agents never commit, stage or branch. After each writing agent, the `intake` command reviews its diff against "What intake may change" in `references/intake/rules.md`, stages only the item's `Changed files:` and commits them with the item's trailer, using the note and message the agent drafted ("The item report").
- An agent can't start agents. A procedure that needs independent readers returns their inputs, and the `intake` command starts `code-reader` agents and resumes the writer with their reports.

### Attended checkpoints

Attended, a checkpoint runs as pause and resume, shown once per wave, because an agent can't ask the owner:

1. The `intake` command starts the wave's agents for discovery (or case design). Each returns its scope as its report and writes nothing.
2. The `intake` command shows every scope of the wave at once and waits for the owner.
3. The `intake` command resumes the wave's agents with `SendMessage` in one message, each with its confirmed or corrected scope, and each writes with its discovery still in context.

Outside a goal, an `intake` run that finds `AskUserQuestion` unavailable at its checkpoint never drafts in its place: it takes the wrong-session stop in `references/specs/unattended.md`.

### Item reports and commits

- The `intake` command commits from the agent's item report (`references/intake/rules.md`, "The item report") without rerunning its check ("Suite runs" there), so the output must be complete.
- The message's last paragraph holds only trailers. The `intake` command adds its own (`Co-Authored-By:`) to that paragraph, with no blank line between them.

### Skills

Each command names its skills by exact name. The language and framework skill is chosen by detection: read the package manifest and lockfile, the framework config and the test config, then pick the matching `fullstack-dev-skills:` skill. A stack with no matching skill gets none, and the command says so rather than borrowing a neighbor's.

The `intake` command names the skills in the agent's brief ("Use the <skill> skill to ..."): the procedure's "Skills to load" list plus the detected stack skills. The agent calls the Skill tool for each before the step that needs it, and ends its report with `Skills loaded: ...`. The command decides what follows a skill an agent reports as `<skill> not loaded: <reason>`.

### The findings tracker

Before `docs/intake-findings-restricted.md` is first written, add it to `.git/info/exclude`; the `intake` command confirms `git check-ignore -q docs/intake-findings-restricted.md` succeeds before every commit that follows.

Writers run in waves (the `intake` command, "Waves"), so no agent edits the tracker or the restricted file. `rubric intake-file` writes the tracker from the verdicts after each wave and after the testing batch, and `ids.json` keeps each finding's `F-NNN` through reruns; the `intake` command commits each filing as `docs(intake): file <wave>`. An `unknown` verdict lands in Open questions with the adjudicator's best guess until the owner rules. Status changes to `ticketed`, `accepted-risk` and `fixed` are the owner's, at close-out.

### Close-out

Intake is done when the docs, the test suite and the tracker agree. Every finding then has a status other than `open`: a ticket reference, an accepted-risk note with its reason, `fixed` or `invalid`. Close-out is attended; a goal run leaves findings `open` and lists them in its final report.

### Fixing a finding

Fixes come after intake, attended, one finding at a time:

1. Un-skip the intended-behavior test and watch it fail. A finding whose `Tests:` line says `none:` gets a new failing test first. When no test can express it (dead code to delete, a build-time warning), say so in the finding and name the command whose result proves the fix (a clean build log, a test run with the runner the fix restores).
2. Fix the code. Keep the suite deterministic: a fix that adds shared state (a rate limit, a cache) keys it so tests don't leak into each other.
3. Delete the characterization test and the comment block that cites the id above it, the whole block when it spans lines.
4. Set the status in both the Summary row and the finding's section, and point the `Tests:` line at the evidence for the fix ("Every finding has evidence" in `references/intake/findings.md`).
5. Update every doc that cites the id (`grep -rn "F-012" docs/`): describe the fixed behavior and drop or annotate the citation.

### When not to use the findings tracker

- A bug found outside intake goes to the tracker through the normal workflow, not into `docs/intake-findings.md`.
- A finding that needs a decision before the run can continue (the tests can't be written either way) is an Open question, not a finding.

## Rules

- Agents write, in waves and the testing batch, and never commit. Adjudicators judge, and `rubric intake-file` files. This session reviews each agent's diff, runs the `rubric` commands and commits.
- Agents can't ask the owner: every question goes through this session's checkpoint.
- Never edit a file an agent is writing while it runs.

[Documentation](https://jeffallan.github.io/claude-skills/workflows/intake-phase/)
