# Intake Phase

One-time onboarding of an existing codebase: reference docs agents can rely on, a characterization test suite, and a findings tracker. Run it once when you adopt a project; every later phase reads its output.

---

## Purpose

Before feature work starts, agents need documented code, docs that describe what the code does today, and tests that catch an unintended change. Intake writes all three and records every bug it finds instead of fixing it.

## Inputs

| Name | Type | Required | Description |
|------|------|----------|-------------|
| `procedure` | string | no | One procedure to run or rerun, followed by its options (`intake document-api backend/`, `intake create-system-description --full`). Without it, the checklist is worked from the first unchecked item |

## Command

One command runs the phase: `intake [procedure]`. It works `docs/intake-checklist.md` from the first unchecked item; a procedure name runs or reruns that one. Each procedure runs in one agent. Attended, a procedure with a checkpoint stops there to show its scope, and the command shows a wave's scopes once, together, then resumes the wave; in a goal run each does its item in one pass and its scope goes in the checklist note as a draft. Seven procedures have no checkpoint (`intake:existing-docs`, `intake:document-file-tree`, `intake:document-glossary`, `intake:document-integrations`, `intake:document-analytics`, `intake:document-user-flow`, `intake:create-onboarding`): they put their scope in the note and write in one pass, attended too. Phase 1 runs in five waves, up to five writers at once: W0 `intake:existing-docs`; W1 `intake:document-codebase` and the nine reference docs that read only code; W2 `intake:document-user-model` and `intake:document-features`; W3 `intake:document-authorization`; W4 `intake:create-onboarding`. Observing and judging stay apart. Each doc writer records what the code does as observations in `docs/intake-observations/<doc>.json` beside its doc and files nothing. As each doc commits, an `adjudicator` agent judges every observation in the background (`defect`, `intended`, `debt` or `unknown`), beside the next wave's writers. Once a wave's verdicts are in, `rubric intake-file` files them: defects in the findings tracker, `unknown` verdicts in its Open questions with a best guess, debt for `intake:tech-debt`, and each doc's Gotchas section; the command commits that as `docs(intake): file <wave>`. After `intake:testing-setup`, `rubric intake-route-tests` hands each defect to the testing item its verdict names, and `intake:testing-features`, `intake:testing-authorization`, `intake:testing-owasp` and `intake:testing-user-flows` write at once as one batch: two tests and a result per routed defect, plus observations for anything new. `rubric intake-test-results` applies the results; a test that contradicts a verdict, and each new observation, goes back to an adjudicator before the tracker is filed again. Once W0 is committed, one read-only `code-reader` runs the W1 fact pass, one question block per W1 doc, and its report goes to all ten W1 writers; later, read-only `code-reader` agents gather facts for the next item while writers run. The next writer starts once the last report is in, and the command reviews and commits that item meanwhile, staging only the paths its report lists (`git add -- <paths>`, never `-A`); check suites run in the background. Each phase ends with a check item (`check:docs`, `check:harness`, `check:tests-and-findings`, `check:final`) that the command runs itself as `rubric intake-check <name>`: it passes, sends the items a failing record names back (`back to:`), blocks them on a second fail (`blocked:`), or stops the run on a hard stop (exit 4: the restricted findings file exposed to git, a runtime dependency changed, a red suite). After each check, one grader agent that is not the writer scores that check's judgment items, flag-only. The command reviews the diff and commits the item. The phase runs once (`run_once` in the manifest). Procedures run in the order of the table, which is the checklist order. The command runs through the system description; wiring the PR gate and closing out the findings tracker stay attended and outside it.

| Step | Procedure | Output |
|------|---------|--------|
| Existing docs, first | [`intake:existing-docs`](intake-existing-docs.md) | `docs/intake-existing-docs.md` |
| Docstrings | [`intake:document-codebase`](intake-document-codebase.md) | Docstrings and module comments across the code |
| Documentation | [`intake:document-file-tree`](intake-document-file-tree.md) | `docs/architecture/file-tree.md` |
| Documentation | [`intake:document-data-model`](intake-document-data-model.md) | `docs/architecture/data-model.md` |
| Documentation | [`intake:document-integrations`](intake-document-integrations.md) | `docs/architecture/external-integrations.md` |
| Documentation | [`intake:document-api`](intake-document-api.md) | `docs/architecture/api-reference.md` |
| Documentation | [`intake:document-user-model`](intake-document-user-model.md) | `docs/domain/user-model.md` |
| Documentation | [`intake:document-features`](intake-document-features.md) | `docs/domain/features.md` |
| Documentation | [`intake:document-glossary`](intake-document-glossary.md) | `docs/domain/glossary.md` |
| Documentation | [`intake:document-security`](intake-document-security.md) | `docs/security/security.md` |
| Documentation | [`intake:document-authorization`](intake-document-authorization.md) | `docs/security/authorization.md` |
| Documentation | [`intake:document-user-flow`](intake-document-user-flow.md) | `docs/flows/user-flow.md` |
| Documentation | [`intake:document-config`](intake-document-config.md) | `docs/operations/configuration.md` |
| Documentation | [`intake:document-analytics`](intake-document-analytics.md) | `docs/operations/analytics-events.md` |
| Documentation, last | [`intake:create-onboarding`](intake-create-onboarding.md) | `docs/README.md`, or `docs/README-intake.md` beside your own |
| [Capture behavior](intake-capture-behavior.md), first | [`intake:testing-setup`](intake-testing-setup.md) | Test harness with a smoke test per layer |
| Capture behavior | [`intake:testing-features`](intake-testing-features.md) | Feature characterization tests |
| Capture behavior | [`intake:testing-authorization`](intake-testing-authorization.md) | Authorization matrix tests |
| Capture behavior | [`intake:testing-owasp`](intake-testing-owasp.md) | OWASP Top 10 tests |
| Capture behavior | [`intake:testing-user-flows`](intake-testing-user-flows.md) | Backend and UI flow tests |
| Tech debt | [`intake:tech-debt`](intake-tech-debt.md) | `docs/quality/tech-debt.md`, with the debt the adjudicators found |
| System description | [`intake:create-system-description`](intake-create-system-description.md) | `docs/system-description.md` |

## Prerequisites

- Access to the project codebase and a way to run its tests
- No tracker or code host: intake uses no adapter operations

## Next Steps

After intake, `feature-forge` and the spec commands read the docs. If discovery is needed, go to the [Discovery Phase](discovery-phase.md). Otherwise, go to the [Spec Phase](spec-phase.md).
