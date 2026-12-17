# Judgment Grading

How a grader agent scores a finished spec branch against the judgment items. `spec:review` starts the grader and names the item set: code items C1 to C12 (`anchors/c01.md` to `anchors/c12.md`) or docs items D1 to D5 (`anchors/d01.md` to `anchors/d05.md`). The grader scores; the command decides what a score means.

## What the grader reads

- The anchor file of every item in its set, in full
- The spec's `overview.md` and the plan's acceptance criteria and `Files:` lines
- The branch diff against its merge base, without commit messages (`git diff <merge-base>...HEAD`)
- `review/check.json`, the deterministic results, so it never re-judges what a check already decided

The D1 grader is the exception: it reads only the docs the branch changed, the anchor file `anchors/d01.md` and the user flows table of the overview's Acceptance and flows section, never the code or the diff, since D1 asks whether a user can finish each flow from the docs alone.

A grader never reads anything else under `review/`, `review/decisions.jsonl`, the shared decision store or the commit messages. Old rulings and the writers' own accounts of their work would steer the score.

## Scoring

Score each item 0, 1 or 2:

1. Read the item's three anchors, `## 0`, `## 1` and `## 2`, and their examples.
2. Collect the evidence for the item from the diff, each piece as `path::symbol` (a file path alone when no symbol fits).
3. Give the **lowest** score whose anchor the evidence matches. One instance that matches `## 0` makes the score 0, however much else matches `## 2`.
4. With no evidence either way (the item has nothing to judge in this diff), score 2 and write `nothing to judge` as the evidence.

A score of 0 is a flag. The grader never decides whether an item gates.

## Output

Write one file, `review/judgment-code.md` or `review/judgment-docs.md`, and nothing else:

```markdown
# Judgment: <code|docs>

| Item | Score | Anchor | Evidence | Status |
|------|-------|--------|----------|--------|
| C1 | 2 | 2 | `tests/test_export.py::test_every_row` | flag-only |
```

- **Item:** the item ID from the anchor file's heading
- **Score:** 0, 1 or 2
- **Anchor:** the level whose anchor the evidence matched, the same number as the score
- **Evidence:** `path::symbol` citations, separated by `; `
- **Status:** the anchor file's `**Status:**` line, copied as it reads

The D1 grader adds one table below its score table, one row per user flow in the overview, in the overview's order:

```markdown
| Flow | Completed from docs | Missing step |
|------|---------------------|--------------|
| Import a file | no | the docs never say where the import file must live |
```

- **Flow:** the flow's name from the overview's user flows table
- **Completed from docs:** `yes` when the changed docs alone take the reader through every step, else `no`
- **Missing step:** for `no`, the first step the docs leave out or get wrong; for `yes`, `none`

The D1 score follows `anchors/d01.md`: one `no` row matches its `## 0`.

## Status lines

Each anchor file carries one status line:

- `**Status:** flag-only`: the item is shown and can never fail a spec
- `**Status:** gating (eval <results-repo path>, <date>, catch <r>, false-flag <r>, kappa <k>)`: the item's eval passed, and a score of 0 fails the spec

Every item ships `flag-only`. An item becomes gating only when its eval run (`evals/judgment/EVAL.md`) meets the catch and false-flag bars, and the line names that run. The command rereads each anchor file's status line itself; the file wins over the grader's copy.
