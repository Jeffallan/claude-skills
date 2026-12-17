# Judgment eval

Scores the judgment graders `spec:review` starts: how often a grader flags a seeded defect, how often it flags a control, and how far it agrees with the gold labels. Each item's anchor file (`plugin/references/review/anchors/`) ships `flag-only`, and becomes gating only when its run of this eval meets both bars.

## The gold manifest

Gold data stays in the private results repo, never in this one. Each project's `eval.json` lists the cases and the runs:

```json
{
  "eval": "judgment",
  "project": "<name>",
  "cases": [
    {"id": "<case id>", "item": "C1", "label": "defect"},
    {"id": "<case id>", "item": "C1", "label": "control"}
  ],
  "runs": [
    {"run": "run-1", "path": "run-1"},
    {"run": "run-2", "path": "run-2"},
    {"run": "run-3", "path": "run-3"}
  ]
}
```

- `id` is unique across the manifest
- `item` is a judgment item, `C1` to `C12` or `D1` to `D5`, with an anchor file; with `--items intake` (`make eval-judgment ITEMS=intake`), intake's `J1` to `J15` under `plugin/references/intake/judgment/`
- `label` is `defect` (a seeded instance the grader should score 0) or `control` (a case it should not)
- Each item has at least 10 defects and 10 controls

`scripts/eval_judgment_run.py::manifest_errors` refuses a manifest that breaks any of these.

## Running it

A maintainer runs the grader three times over every case, saving each case's grader file as `<run>/<case id>/judgment-code.md` (C items), `judgment-docs.md` (D items) or `judgment-intake.md` (J items, `references/intake/grading.md`), with the table `references/review/judgment.md` defines. Then:

```bash
make eval-judgment EVAL=<results repo>/judgment/<project>
```

It prints, per item, the defects and controls counted, the catch rate, the false-flag rate and binary Cohen's kappa, pooled over the runs. A score of 0 is a flag. It exits 0 when every item meets both bars (catch at least 0.90, false flags at most 0.10), 1 when one does not, and 2 on bad input: a manifest error, a case with no label, an unknown item or a case missing from a run.

An item that passes gets its anchor file's status line changed to `gating (eval <results-repo path>, <date>, catch <r>, false-flag <r>, kappa <k>)`, in a commit of its own.
