# Intake Checklist

The whole intake phase on one page: four phases, run in order, one procedure per item. The `intake` command copies the template below into the project as `docs/intake-checklist.md` when it is missing and works it top to bottom, attended or as a goal run (`references/intake/goal-prompt.md`). The checklist file is the run's memory: a checked box, its completion note and any `BLOCKED:` note are all the next session knows.

The operating rule for every item: **characterize, don't fix** (`references/intake/findings.md`). Docs and tests record what the code does today. Every bug goes in `docs/intake-findings.md`, never into a fix.

## Template

```markdown
# Intake Checklist

Started <YYYY-MM-DD> on branch <intake-branch> at <start-sha>. One item per command; check an item only
after its verification ran in the same session, and add an indented note with the date, the commit and
the evidence on the lines right below the item.

## Phase 1: Document

- [ ] Start the findings tracker: `docs/intake-findings.md` with the shape in `references/intake/findings.md`, commit trailer `Intake: intake:findings-tracker`
- [ ] `intake:existing-docs`: `docs/intake-existing-docs.md`, an inventory and topic map of every doc the project already has
- [ ] `intake:document-codebase`: docstrings across the code; tests pass before and after, no executable line changed
- [ ] `intake:document-file-tree`
- [ ] `intake:document-data-model`
- [ ] `intake:document-integrations`
- [ ] `intake:document-api`
- [ ] `intake:document-user-model`
- [ ] `intake:document-features`
- [ ] `intake:document-glossary`
- [ ] `intake:document-security`
- [ ] `intake:document-authorization`
- [ ] `intake:document-user-flow`
- [ ] `intake:document-config`
- [ ] `intake:document-analytics`
- [ ] `intake:create-onboarding`: the docs index (`docs/README.md`, or `docs/README-intake.md` beside an owner README) linking every doc above, ending with its `## Accuracy audit`
- [ ] Link the docs index from the project's `CLAUDE.md` so agents find the docs
- [ ] `check:docs`

## Phase 2: Harness

- [ ] `intake:testing-setup`: unit, integration and e2e layers with a smoke test each before any real test, the `test:unit`, `test:integration`, `test:e2e` and `test:all` scripts, and the command's Test paths line in the note
- [ ] `check:harness`

## Phase 3: Test

- [ ] `intake:testing-features`
- [ ] `intake:testing-authorization`
- [ ] `intake:testing-owasp`
- [ ] `intake:testing-user-flows`
- [ ] `check:tests-and-findings`
- [ ] `intake:tech-debt`: `docs/quality/tech-debt.md`, the pinned tools' counts at a `measured:` commit
- [ ] `check:tech-debt`
- [ ] `intake:create-system-description`: the baseline spec and `docs/system-description.md`
- [ ] `check:final`

## Phase 4: Gate

- [ ] Wire the PR gate: unit and cheap integration layers on every PR, heavy layers on a schedule
- [ ] Note the gate's environment needs and scope around known pre-existing failures
- [ ] Close out the findings tracker: every finding ticketed, accepted as a risk, fixed or invalid
```

## Rules for working it

| Rule | Why |
|------|-----|
| `<start-sha>` in the header is the commit the intake branch was cut from, and the tracker header names the same one | The eval compares the two; a header copied from an older run names the wrong base |
| One item per command, in order, except the waves of Phase 1 (W0 `existing-docs`; W1 the ten reference docs from `document-codebase` to `document-analytics`, `document-user-model` and `document-features` aside; W2 those two; W3 `document-authorization`; W4 `create-onboarding`), the parallel testing batch (`testing-features`, `testing-authorization`, `testing-owasp`, `testing-user-flows`), which the `intake` command runs at once and commits in checklist order | Later items read earlier output: the testing commands read the docs, the system description reads everything |
| Each wave's verdicts, and the testing batch's, are filed by `rubric intake-file` in a commit of their own, `docs(intake): file <wave>` with the trailer `Intake: intake:file-<wave>` (`file-testing` for the batch); it checks no box | Every commit names one trailer, and the tracker changes stay apart from the items that observed them |
| Prove the harness with a smoke test before any real test | A test suite that never ran is worse than none: it reads as coverage |
| Verify before checking a box: the agent's check, or this session's rerun when the diff gives a reason, as "Fresh output" in `references/intake/rules.md` defines it | A checked box is the only memory the next session has; a false one is unrecoverable |
| Never reorder, reword or delete items in a run's own checklist (the template may change between plugin versions) | The eval and the next session match items by their text |
| Keep each item on one line; notes go on indented lines right below it | A note inside a wrapped item splits its text, and the next session can't tell item from note |
| One commit per item, checklist edit included | `git log` then traces each item to its evidence |
| A `check:<name>` item is run by the session with `rubric intake-check <name>`; its commit's trailer is `Intake: check:<name>` and the session writes its `Check: <name> <passed\|failed> at <short sha>` note | A check grades the items before it; its note is the second-fail rule's memory |
| When a check prints `blocked: intake:<cmd>`, the session writes `BLOCKED:` under that item and an Open questions row in the findings tracker | A second failed check stops sending the same item back |
| A stuck item gets an indented `BLOCKED: <what is needed>` note and stays unchecked | The run moves on to the next item that doesn't depend on it |

Items that don't apply (a project with no analytics, no UI for e2e) are still worked: the command records "not present" and the item is checked with that note. Skipping one silently looks like a missed item.

## Phase 4 is attended

The gate touches CI configuration and the close-out records owner decisions on findings, so a goal run stops before Phase 4. The owner works it attended, after reading the findings tracker.

The gate keeps intake's security tests running after intake: the route ratchet and the access matrix tests from `intake:testing-authorization` run on every PR, and so do the dependency audit and the secrets scan `intake:testing-owasp` used as evidence. A new route with no access decision then fails the build.

When the branch isn't pushed, the gate can't be seen running on CI. Check it locally (a workflow linter such as `actionlint`, then the workflow's steps in a fresh clone) and say in the item's note that it hasn't run on CI yet.

## When not to use it

- A codebase that already has current reference docs and a test suite: run `intake existing-docs` first, then `intake <procedure>` for each gap it finds.
- A brand-new project with no code yet: there is nothing to characterize. Start at discovery.
