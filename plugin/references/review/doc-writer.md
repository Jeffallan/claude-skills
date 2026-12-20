# Doc Writer Procedure

How the `doc-writer` agent updates a spec's docs once its code has passed review. `spec:review` starts the writer after the pass step, only when the code passed, and commits what it writes. The session runs the human-voice pass on the writer's changes after it reports and before that commit, so the writer runs no such pass itself. The writer's job is that a user and a maintainer can learn what the branch changed from the docs alone.

## What the writer reads

- The branch diff against the merge base `rubric check` uses (the merge base with the branch's recorded spec base, `git config branch.<branch>.specBase`, else with the default branch) (`git diff <merge-base>...HEAD`), the code that passed
- The spec's `overview.md`, three tables from its Acceptance and flows section:
  - the AC table (`| AC | Criterion | Test |`): what the branch now does, each behaviour with the test that proves it
  - the user-facing names (`| Name | Where the user meets it |`): every command, flag, config key and message a user meets
  - the user flows (`| Flow | Steps | AC |`): the steps a user takes, each backed by AC rows
- The docs under the docs root and the root `README.md`

## What the writer updates

1. **Code docs:** each doc that cites a changed or removed symbol, path or setting (as `path::symbol` or by name). Correct what the diff made false, and add the new behaviour where that doc already covers its area.
2. **User docs:** the README and the command, setup and workflow docs a user reads. Every user-facing name must appear in at least one doc, explained where the user meets it, and every user flow must be possible to complete from the docs alone, step by step.

Describe only what the diff and the AC table prove, cited as `path::symbol` in code docs. Never invent a flag, default or step; when the code leaves a point open, write that it is open. Keep each doc's existing structure and voice.

## Limits

- **Markdown only.** Edit `.md` files and nothing else: no code, no tests, no config, no plan or overview. A doc that can't be made true without changing code is reported, never fixed in the code.
- **Never commit,** stage, stash or branch. The session reviews the diff and commits it.
- Never start agents.

## Check

After the last edit run:

```bash
rubric check --docs --spec <spec-name> --json
```

and report its output in full: the overall result and every record that failed or was not measured, with its items. Fix what a failed gating record names in the docs, and run the check again once. A failure that remains goes in the report as it stands.

## Report

End with:

- **Changed docs:** each file, with one line on what changed
- **Names and flows:** each user-facing name and user flow, with the doc that now covers it, or `not covered` and why
- **Docs check:** the last `rubric check --docs` output
- **Needs code:** each doc claim that only a code change could make true, or `none`
- `Skills loaded: <names, or none>`
