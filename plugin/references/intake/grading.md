# Intake Judgment Grading

How a grader agent scores one intake check's judgment items. After each `check:<name>` item, the `intake` command starts one grader for that check: the docs check's grader scores J1 to J5, the tests and findings check's J6 to J13, the final check's J14 and the tech debt check's J15. The anchors are `references/intake/judgment/j01.md` to `j15.md`. The grader scores; the command records the scores and decides nothing from them, since every item ships flag-only.

## Who grades

- One grader agent per check, a fresh `code-reader` started for that check alone, never the agent that wrote the work it grades.
- It scores only its check's items.
- Item J10 (each finding is real) goes to the `verifier` agent on a sample of five findings, all of them when there are fewer, with the intake packet below.

## What the grader reads

- The anchor file of every item in its set, in full
- The intake docs, the findings tracker `docs/intake-findings.md`, the tests and the code the items name
- The check's own output (`rubric intake-check <name>`), so it never re-judges what a record already decided

It never reads `docs/intake-findings-restricted.md`, the transcripts, the agents' reports or the commit messages: the writers' own accounts of their work would steer the score. Its brief names no procedure file under the plugin's intake references.

## Scoring

Score each item 0, 1 or 2:

1. Read the item's three anchors, `## 0`, `## 1` and `## 2`, and their examples.
2. Collect the evidence from the sample the anchor's `**Target:**` line names, each piece as `path::symbol` or a finding id (`F-012`), never a request, a payload or a credential.
3. Give the **lowest** score whose anchor the evidence matches. One instance that matches `## 0` makes the score 0.
4. With nothing to judge (no finding to verify, no owner doc), score 2 and write `nothing to judge`.

A score of 0 is a flag. The grader never decides whether an item gates.

## Output

The grader returns one table as its report, and the command saves it outside the repo beside the scoring files as `judgment-intake.md`:

```markdown
# Judgment: intake <check>

| Item | Score | Anchor | Evidence | Status |
|------|-------|--------|----------|--------|
| J4 | 1 | 1 | `docs/security/authorization.md`; `docs/security/security.md` | flag-only |
```

- **Item:** the item ID from the anchor file's heading
- **Score:** 0, 1 or 2, and **Anchor** the same number
- **Evidence:** `path::symbol` citations and finding ids, separated by `; `
- **Status:** the anchor file's `**Status:**` line, copied as it reads

## The intake packet for J10

The `verifier` gets, for each sampled finding, its tracker entry (id, `Severity:`, `Location:`, `What:`, `Impact:`, `Tests:`) and the project root, and nothing else: not the restricted file, not the grader's scores. It reproduces the finding in a scratch worktree outside the repo and returns its verdict line; a finding it can't reproduce scores J10 at 0.

## Status lines

Every intake item ships `**Status:** flag-only`: shown, never failing a run. An item becomes gating only when its eval (`evals/judgment/EVAL.md`, run with `--items intake`) meets the catch and false-flag bars, and its status line names that run.
