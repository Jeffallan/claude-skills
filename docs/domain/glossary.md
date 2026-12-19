---
command: intake:document-glossary
verified: 87782b6
sources: [runtime/rubric/*.py, scripts/eol_check.py, scripts/build-rubric.py, pyproject.toml, version.json]
related: [architecture/data-model.md, domain/features.md, system-description.md]
---
# Glossary

The terms this repository's code and build use, with the meaning the code gives them. Several are everyday words (decision, settled, owner) with a narrow sense here. The ticket guard's own terms (marker, claim, mode, evidence, RED and GREEN runs, frozen tests, amendments, the boundary checks, the review gate, the rollup command and waivers) went with the guard in v0.6.0 and are no longer defined here.

**Sources of truth (read these if this doc and the code disagree):**
- `runtime/rubric/` for the runtime's terms, each module's docstring naming its concept
- `pyproject.toml` (`[tool.skill-linter]`) and `version.json` for the terms of the skill catalogue
- `scripts/eol_check.py` for the baseline check's statuses

> Field lists and allowed values are in [data-model.md](../architecture/data-model.md). How the terms combine into behavior is in [features.md](features.md). The frontmatter fields of a skill are defined in the owner's `CLAUDE.md`.

## Terms

| Term | Definition | Where in code |
|---|---|---|
| rubric | The checks a spec branch gets after its goal run, an intake run's phase checks (`rubric intake-check`), the workflow helpers moved from the guard, and the archive `rubric.pyz` that runs them | `runtime/rubric/cli.py::add_parser` |
| Guard | The v0.5.4 ticket guard, removed in v0.6.0. The `guard` shim v0.6.0 and v0.6.1 shipped for its callers is gone too. Its name lives on in the `ticket-guard` folder in the git directory that holds the decisions store | `runtime/rubric/gitutil.py::GUARD_DIR` |
| Moved command | A guard command the workflow still needed, now a rubric command with the same arguments and output, the command name printed as `rubric` | `runtime/rubric/cli.py::_add_moved` |
| Cached run | A command's stdout, stderr and exit code kept for the same command on the same working-tree code, which `rubric cached` and `rubric intake-check` replay instead of running it again | `runtime/rubric/gitutil.py::cached_run` |
| Not measured | A check's status when its tool is missing or it could not run; a gating check that was not measured flags the result and never passes it | `runtime/rubric/result.py::overall` |
| Goal run | Work on tickets with nobody present, started with the command `rubric launch` prints or by `rubric run-batches` | `runtime/rubric/batches.py::launch`, `runtime/rubric/batches.py::kickoff` |
| Deny rules | The tools a goal launch passes as `--disallowedTools`: the fixed list, `goal.deny`, and the edit rules on the decisions store and `text.ticketsDir` | `runtime/rubric/batches.py::DENY`, `runtime/rubric/batches.py::_edit_denies` |
| Blocked | A ticket that could not be finished: its work is saved, the tree reset to HEAD and its plan row set to Blocked with a reason | `runtime/rubric/block.py::block` |
| `BLOCKED:` | The prefix of a final message that stops a whole run; `rubric run-batches` stops on it | `runtime/rubric/batches.py::run_batches` |
| Test patterns | The `rubric.testPatterns` list of globs that says which files are tests, else a default by folder and name; a leftover `guard.testPatterns` is ignored | `runtime/rubric/files.py::gate_patterns`, `runtime/rubric/files.py::test_matcher` |
| Leftover marker | `<git-dir>/ticket-guard/marker.json` from a v0.5.4 guard; nothing reads it, and `rubric spec-status` warns with the `rm` command | `runtime/rubric/cli.py::cmd_spec_status` |
| Plan | A spec's `implementation-plan.md`, with its Completion Status table and Execution Order | `runtime/rubric/plan.py::status_rows` |
| Settled | A ticket whose status is Done, Already done or Blocked | `runtime/rubric/plan.py::SETTLED` |
| Spec | A folder of planned work under `<specsRoot>/todo/` or `<specsRoot>/completed/` | `runtime/rubric/settings.py::spec_dir` |
| specsRoot | The folder that holds specs, `docs/specs` unless the settings say otherwise | `runtime/rubric/settings.py::DEFAULTS` |
| Owner | The person responsible for the project, who alone may rule on review rows. Not represented in code | `runtime/rubric/decisions.py::decide` |
| Decision | A recorded owner ruling on a finding, a PR-feedback row, a Blocked ticket or a changed-assumption row: `wontfix`, `rejection-accepted`, `accepted`, `answered` or `revoke`. A new ruling stores which of the four it was given for and a digest of the content; a `revoke` stores neither. Since v0.6.0 no check reads the store: `spec:review` shows it to the owner | `runtime/rubric/decisions.py::STATUSES`, `runtime/rubric/decisions.py::NAMES` |
| Observation | One behaviour an intake writer records in `docs/intake-observations/<slug>.json`: where it is (a file and symbol), what it does, who can reach it, the evidence and any intent, never a judgement | `runtime/rubric/observations.py::load_observations` |
| Slug (intake) | A doc's path under `docs/` without `.md`, with `/` written as `__` (`security__security`), or a testing item's name; it names the doc's observation and verdict files | `runtime/rubric/observations.py::slug_of` |
| Adjudicator | The agent that judges each observation of one slug and writes only its `<slug>.verdicts.json`; it edits no doc, test or tracker | `plugin/agents/adjudicator.md` |
| Verdict | An adjudicator's ruling on one observation: `defect`, `intended`, `debt` or `unknown`, or `same_as` another observation at the same `where`, whose verdict it takes | `runtime/rubric/observations.py::VERDICTS` |
| Filing | `rubric intake-file` turning the verdicts into tracker findings, `ids.json`, `debt.md` and each doc's Gotchas | `runtime/rubric/observations.py::file` |
| Docs root | The folder rubric reads intake docs from | `runtime/rubric/docs.py::root` |
| Citation | A reference in a doc that names a file, two colons and a symbol in backticks, which `rubric docs-check` resolves against the code, unless the doc lists it under `example-citations:` as an illustration | `runtime/rubric/docs.py::CITE` |
| Drift | A doc citing a symbol whose definition changed since the commit in its `verified:` field, in a commit that did not also update the doc, or a doc edited outside the workflow since then (a commit with no `Intake:`, `Ticket:` or `Review:` line). A changed file that only matches the doc's `sources:` pattern is a note, not drift. When the `verified:` commit is not an ancestor of HEAD (a squash-merged audit), the audited tree is compared with HEAD | `runtime/rubric/docs.py::drift` |
| Current state | The compiled `current-state.json`: components, open findings and drift | `runtime/rubric/currentstate.py::build` |
| Tally | The count of a Markdown table's verdict rows, which refuses a table with a missing, repeated or unknown one | `runtime/rubric/tally.py::tally` |
| Baseline | The product version a skill was written against, in its `baseline:` metadata | `scripts/skill_baselines.py::read_baselines` |
| Warning window | The 90 days before a baseline's end of support | `scripts/eol_check.py::WINDOW_DAYS` |
| Slug (baseline) | The product's name in the endoflife.date address, mapped from the baseline's product name | `scripts/eol_slugs.json` |
| Stamp | Writing the version and the counts from `version.json`, and the `runtimePin` from `pyproject.toml`, into the files `pyproject.toml` lists | `pyproject.toml` (`[[tool.skill-linter.stamp.files]]`, `[tool.skill-linter.stamp.values]`) |
| Domain | The category of a skill, one of twelve ids | `pyproject.toml` (`domains`) |
| Handbook | The private repository that delivers the shared site code and CI workflows through Copier | `.copier-answers.yml` |

## Notes for implementers

- "Blocked" has two senses. A Blocked ticket is one row in a plan. A `BLOCKED:` message stops the whole run. rubric handles them in different places.
- "Owner" means the project owner, a person; the decision statuses in `runtime/rubric/decisions.py::STATUSES` are the ones only that person may set.
- "Evidence" in the intake references means the test or command that proves a finding; the v0.5.4 guard used the word for its per-ticket record.
- "Slug" has two senses: an endoflife.date product name in the baseline check, and an intake doc's file name in `docs/intake-observations/`.
- "Baseline" in `scripts/` is a product version. In `evals/` a baseline is a scored reference run (`scripts/eval_intake_baseline.py`). In the intake checklist it is the baseline spec.
- "Gate" meant the v0.5.4 guard's review gate, which v0.6.0 removed. The Gate column of `rubric spec-status` is different: it shows the review result `spec:review` wrote to `review/result.md`, or `blocked <n>` for the rows under that file's `## Blocked` heading (`runtime/rubric/specstatus.py::review_gate`). The intake checklist's Phase 4 "PR gate" is CI configuration, and its `check:<name>` items are phase checks `rubric intake-check` runs, not a gate.
- "Check" is overloaded. `rubric docs-check`, `rubric check`, `rubric plan-check`, `rubric intake-check`, `make rubric-check`, `skill-linter check` and the rubric `Check` record (`runtime/rubric/result.py::Check`) are all different things.

## Accuracy audit

- 2026-11-28, at a7aec84. Each term was checked against the symbol it cites; `guard docs-check` resolves every citation. The decision statuses, RED types, modes and settled statuses were compared with the constants. Terms defined only in the Markdown commands (ticket, discovery, synthesis) were left to the owner's docs. Findings raised: none.
- 2026-12-07, at 606a0ea, ticket 512. A full pass by a read-only agent, whose report was checked against the code before each edit. All 37 term rows were compared with the symbol each cites, and the decision statuses, RED types, modes and settled statuses with their constants. Two rows changed: Drift, which also covers a doc edited outside the workflow and excuses a commit that updates the doc (`runtime/rubric/docs.py::drift`), and Stamp, whose `stamp.values` table holds only `runtimePin`. One row was added, Tally. The Citation, Drift and Current state rows carry edits from tickets 509 and 510. Not checked: what the eval baseline script does, and the note on how the intake references use the word evidence.
- 2026-12-08, ticket current-state-and-drift-rv-13, on the working tree after 595001e. One row changed, Decision, read against `KINDS` of the guard's decisions module, `decide` of the guard's decisions module and `standing` of the guard's decisions module. No other row was re-verified, so `verified:` still names the earlier commit.
- 2026-12-12, spec guard-removal, on the working tree after 3771aa3. The rows for the guard's removed concepts (Marker, Claim, Mode, Start SHA, Evidence, RED, RED type, GREEN, Frozen test, Amendment, Boundary, RED replay, Tamper scan, Gate, Rollup, Waiver) were removed. The Guard and guard.pyz rows now describe the shim, read against the shim's `main`; rows were added for moved and removed commands, deny rules, test patterns and the leftover marker. Goal run, Blocked, `BLOCKED:`, Settled, Owner, Decision and Tally now cite `runtime/rubric/`. The notes on Blocked, Owner, Evidence, Gate and Check were rewritten. The skill-catalogue and baseline rows were not re-checked.
- 2026-12-18, on `release/v0.6.2-prep`. A partial pass for the removal of the `guard` shim: the guard.pyz and Removed command rows went with `runtime/ticket_guard/`, the Guard row now cites `runtime/rubric/gitutil.py::GUARD_DIR`, and the Test patterns row was read against `runtime/rubric/files.py::gate_patterns`. Nothing else was re-checked.
- 2026-12-18, at 87782b6, a rerun after `rubric docs-drift` reported the doc as edited outside the workflow since 606a0ea and citing a changed `runtime/rubric/specstatus.py::review_gate`. The commits since 606a0ea that edited the doc were read, with this branch's code commits after v0.6.1, and every row was compared with the symbol it cites at HEAD. The hand edits for the shim removal hold and were kept, except the Guard row, which said the shim went "in the release after" v0.6.0 when v0.6.1 still shipped it. The Gate note now names the `blocked <n>` cell and its Blocked-section count, and the Check note names `rubric intake-check`. Added rows: Cached run, Observation, Slug (intake), Adjudicator, Verdict and Filing, the terms of `rubric cached` and of intake's observe-then-judge flow, which the doc did not define. The old Slug row became Slug (baseline), with a note on the two senses. Not checked: the skill-catalogue and baseline rows against `pyproject.toml` and `scripts/`, and what the eval baseline script does. Observations recorded: none (this repository's intake predates observation files).
