---
command: intake:document-glossary
verified: a7aec84
sources: [runtime/ticket_guard/*.py, scripts/eol_check.py, scripts/build-guard.py, pyproject.toml, version.json]
related: [architecture/data-model.md, domain/features.md, system-description.md]
---
# Glossary

The terms this repository's code and build use, with the meaning the code gives them. Several are everyday words (marker, evidence, gate, owner) with a narrow sense here.

**Sources of truth (read these if this doc and the code disagree):**
- `runtime/ticket_guard/` for the guard's terms; each module's docstring names its concept
- `pyproject.toml` (`[tool.skill-linter]`) and `version.json` for the terms of the skill catalogue
- `scripts/eol_check.py` for the baseline check's statuses

> Field lists and allowed values are in [data-model.md](../architecture/data-model.md). How the terms combine into behavior is in [features.md](features.md). The frontmatter fields of a skill are defined in the owner's `CLAUDE.md`.

## Terms

| Term | Definition | Where in code |
|---|---|---|
| Guard | The Python runtime that records test evidence and enforces the ticket rules. Called `ticket-guard` in messages and `guard` on the command line | `runtime/ticket_guard/cli.py::add_parser` |
| guard.pyz | The guard packed into one runnable archive that ships in the plugin | `scripts/build-guard.py::build` |
| Marker | The file that says a ticket is in progress in this repository. Its presence turns the hooks on | `runtime/ticket_guard/marker.py::start` |
| Claim | The first hook call of a session writing its session id into the marker; from then on hooks act for that session only | `runtime/ticket_guard/marker.py::claim` |
| Mode | `attended` (a person answers prompts) or `goal` (nobody does). Stored in the marker | `runtime/ticket_guard/marker.py::MODES` |
| Goal run | Work on tickets with nobody present, started with `/goal` or by `guard run-batches` | `runtime/ticket_guard/batches.py::kickoff` |
| Start SHA | The commit HEAD was at when the marker was written; what a blocked ticket is restored to | `runtime/ticket_guard/marker.py::start` |
| Evidence | The append-only record of what happened on a ticket: marker events, runs, amendments, checks | `runtime/ticket_guard/evidence.py::append` |
| RED | A recorded run in which the ticket's new tests ran and failed, before the implementation | `runtime/ticket_guard/runs.py::red` |
| RED type | `test` (new failing tests), `stand-in` (a failing check that is not a test file) or `refactor` (the whole suite passing before the change) | `runtime/ticket_guard/runs.py::RED_TYPES` |
| GREEN | A recorded run after the implementation; it counts when it passes and the frozen tests are unchanged | `runtime/ticket_guard/runs.py::green` |
| Frozen test | A test file covered by a valid RED. Editing it needs an amendment | `runtime/ticket_guard/hooks.py::_frozen_by` |
| Amendment | An owner-approved edit to a frozen test, recorded as requested and then applied | `runtime/ticket_guard/hooks.py::post_tool_use` |
| Blocked | A ticket that could not be finished: its work is saved, the tree restored and its plan row set to Blocked with a reason | `runtime/ticket_guard/block.py::block` |
| `BLOCKED:` | The prefix of a final message that stops a whole run. The stop hook lets it through and records it | `runtime/ticket_guard/hooks.py::stop` |
| Boundary | The checks at the end of a ticket: clean rerun, RED replay, tamper scan, summary | `runtime/ticket_guard/boundary.py::summary` |
| RED replay | Running the new tests against the start SHA, where they must fail | `runtime/ticket_guard/boundary.py::red_replay` |
| Tamper scan | The search for deleted tests, added skips, changed snapshots and tests with no assertion | `runtime/ticket_guard/boundary.py::scan` |
| Plan | A spec's `implementation-plan.md`, with its Completion Status table and Execution Order | `runtime/ticket_guard/plan.py::status_rows` |
| Settled | A ticket whose status is Done, Already done or Blocked | `runtime/ticket_guard/batches.py::SETTLED` |
| Spec | A folder of planned work under `<specsRoot>/todo/` or `<specsRoot>/completed/` | `runtime/ticket_guard/settings.py::spec_dir` |
| specsRoot | The folder that holds specs, `docs/specs` unless the settings say otherwise | `runtime/ticket_guard/settings.py::DEFAULTS` |
| Gate | The check that refuses to complete a spec while a blocking review row or a Blocked ticket is open | `runtime/ticket_guard/review.py::gate` |
| Rollup | The review table written from verifier verdicts | `runtime/ticket_guard/review.py::rollup` |
| Owner | The person responsible for the project, who alone may rule on review rows. Not represented in code | `runtime/ticket_guard/decisions.py::decide` |
| Decision | A recorded owner ruling on a review row: `wontfix`, `rejection-accepted`, `accepted`, `answered` or `revoke` | `runtime/ticket_guard/decisions.py::STATUSES` |
| Docs root | The folder the guard reads intake docs from | `runtime/ticket_guard/docs.py::root` |
| Citation | A reference in a doc that names a file, two colons and a symbol in backticks, which the guard resolves against the code | `runtime/ticket_guard/docs.py::CITE` |
| Drift | A doc whose cited code changed since the commit in its `verified:` field, outside the workflow | `runtime/ticket_guard/docs.py::drift` |
| Waiver | A recorded statement that an affected doc needs no change, with the reason | `runtime/ticket_guard/docs.py::mark_checked` |
| Current state | The compiled `current-state.json`: components, open findings and drift | `runtime/ticket_guard/currentstate.py::build` |
| Baseline | The product version a skill was written against, in its `baseline:` metadata | `scripts/skill_baselines.py::read_baselines` |
| Warning window | The 90 days before a baseline's end of support | `scripts/eol_check.py::WINDOW_DAYS` |
| Slug | The product's name in the endoflife.date address, mapped from the baseline's product name | `scripts/eol_slugs.json` |
| Stamp | Writing the version and the counts from `version.json` into the files `pyproject.toml` lists | `pyproject.toml` (`[tool.skill-linter.stamp.values]`) |
| Domain | The category of a skill, one of twelve ids | `pyproject.toml` (`domains`) |
| Handbook | The private repository that delivers the shared site code and CI workflows through Copier | `.copier-answers.yml` |

## Notes for implementers

- "Blocked" has two senses. A Blocked ticket is one row in a plan. A `BLOCKED:` message stops the whole run. The guard handles them in different places.
- "Owner" appears in three places with three meanings: the project owner (a person), `owner_ticket` on an amendment record (the ticket whose RED froze the file), and `OWNER_STATUSES` (review statuses only a person may set).
- "Evidence" in the guard is the per-ticket record. In the intake references the same word means the test or command that proves a finding.
- "Baseline" in `scripts/` is a product version. In `evals/` a baseline is a scored reference run (`scripts/eval_intake_baseline.py`). In the intake checklist it is the baseline spec.
- "Gate" is the guard's review gate. The intake checklist's Phase 4 "PR gate" is CI configuration.
- "Check" is overloaded: `guard docs-check`, `make guard-check`, `skill-linter check`, and the boundary's checks are four different things.

## Accuracy audit

- 2026-11-28, at a7aec84. Each term was checked against the symbol it cites; `guard docs-check` resolves every citation. The decision statuses, RED types, modes and settled statuses were compared with the constants. Terms defined only in the Markdown commands (ticket, discovery, synthesis) were left to the owner's docs. Findings raised: none.
