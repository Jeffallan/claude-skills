---
command: intake:document-glossary
verified: 606a0ea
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
| Goal run | Work on tickets with nobody present, started with the command `guard launch` prints or by `guard run-batches` | `runtime/ticket_guard/batches.py::launch`, `runtime/ticket_guard/batches.py::kickoff` |
| Start SHA | The commit HEAD was at when the marker was written; what a blocked ticket is restored to | `runtime/ticket_guard/marker.py::start` |
| Evidence | The append-only record of what happened on a ticket: marker events, runs, amendments, checks | `runtime/ticket_guard/evidence.py::append` |
| RED | A recorded run in which the ticket's new tests ran and failed, before the implementation, with no failing test in a file the ticket did not add or change. The guard checks that last part only for a plain pytest or unittest command | `runtime/ticket_guard/runs.py::red` |
| RED type | `test` (new failing tests), `stand-in` (a failing check that is not a test file) or `refactor` (the whole suite passing before the change) | `runtime/ticket_guard/runs.py::RED_TYPES` |
| GREEN | A recorded run after the implementation; it counts when it passes and the frozen tests are unchanged | `runtime/ticket_guard/runs.py::green` |
| Frozen test | A test file covered by a valid RED. Editing it needs an amendment, except that a later ticket may add lines to a file an earlier ticket froze | `runtime/ticket_guard/hooks.py::_frozen_by` |
| Amendment | An edit to a frozen test. In attended mode the owner is asked first; an edit that ran is recorded as applied, by file name, and the record is not tied to the request or to what was written | `runtime/ticket_guard/hooks.py::post_tool_use` |
| Blocked | A ticket that could not be finished: its work is saved, the tree restored and its plan row set to Blocked with a reason | `runtime/ticket_guard/block.py::block` |
| `BLOCKED:` | The prefix of a final message that stops a whole run. The stop hook lets it through and records it | `runtime/ticket_guard/hooks.py::stop` |
| Boundary | The checks at the end of a ticket: clean rerun, RED replay, tamper scan, summary | `runtime/ticket_guard/boundary.py::summary` |
| RED replay | Running the new tests against the start SHA, where they must fail | `runtime/ticket_guard/boundary.py::red_replay` |
| Tamper scan | The search for deleted tests, added skips, changed snapshots, tests with no assertion, a test-pattern list changed since the ticket started and a changed or removed line of a test an earlier ticket recorded (`frozen-test-changed`) | `runtime/ticket_guard/boundary.py::scan` |
| Plan | A spec's `implementation-plan.md`, with its Completion Status table and Execution Order | `runtime/ticket_guard/plan.py::status_rows` |
| Settled | A ticket whose status is Done, Already done or Blocked | `runtime/ticket_guard/batches.py::SETTLED` |
| Spec | A folder of planned work under `<specsRoot>/todo/` or `<specsRoot>/completed/` | `runtime/ticket_guard/settings.py::spec_dir` |
| specsRoot | The folder that holds specs, `docs/specs` unless the settings say otherwise | `runtime/ticket_guard/settings.py::DEFAULTS` |
| Gate | The check that refuses to complete a spec while a blocking review row or a Blocked ticket is open | `runtime/ticket_guard/review.py::gate` |
| Rollup | The review table written from verifier verdicts | `runtime/ticket_guard/review.py::rollup` |
| Owner | The person responsible for the project, who alone may rule on review rows. Not represented in code | `runtime/ticket_guard/decisions.py::decide` |
| Decision | A recorded owner ruling on a finding, a PR-feedback row, a Blocked ticket or a changed-assumption row: `wontfix`, `rejection-accepted`, `accepted`, `answered` or `revoke`. A new ruling stores which of the four it was given for and a digest of the content, and the gate accepts it only while that content is unchanged; a `revoke` stores neither | `runtime/ticket_guard/decisions.py::STATUSES`, `runtime/ticket_guard/decisions.py::KINDS` |
| Docs root | The folder the guard reads intake docs from | `runtime/ticket_guard/docs.py::root` |
| Citation | A reference in a doc that names a file, two colons and a symbol in backticks, which the guard resolves against the code, unless the doc lists it under `example-citations:` as an illustration | `runtime/ticket_guard/docs.py::CITE` |
| Drift | A doc citing a symbol whose definition changed since the commit in its `verified:` field, in a commit that did not also update the doc, or a doc edited outside the workflow since then. A changed file that only matches the doc's `sources:` pattern is a note, not drift | `runtime/ticket_guard/docs.py::drift` |
| Waiver | A recorded statement that an affected doc needs no change, with the reason | `runtime/ticket_guard/docs.py::mark_checked` |
| Current state | The compiled `current-state.json`: components, open findings and drift | `runtime/ticket_guard/currentstate.py::build` |
| Tally | The count of a Markdown table's verdict rows, which refuses a table with a missing, repeated or unknown one | `runtime/ticket_guard/tally.py::tally` |
| Baseline | The product version a skill was written against, in its `baseline:` metadata | `scripts/skill_baselines.py::read_baselines` |
| Warning window | The 90 days before a baseline's end of support | `scripts/eol_check.py::WINDOW_DAYS` |
| Slug | The product's name in the endoflife.date address, mapped from the baseline's product name | `scripts/eol_slugs.json` |
| Stamp | Writing the version and the counts from `version.json`, and the `runtimePin` from `pyproject.toml`, into the files `pyproject.toml` lists | `pyproject.toml` (`[[tool.skill-linter.stamp.files]]`, `[tool.skill-linter.stamp.values]`) |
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
- 2026-12-07, at 606a0ea, ticket 512. A full pass by a read-only agent, whose report was checked against the code before each edit. All 37 term rows were compared with the symbol each cites, and the decision statuses, RED types, modes and settled statuses with their constants. Two rows changed: Drift, which also covers a doc edited outside the workflow and excuses a commit that updates the doc (`runtime/ticket_guard/docs.py::drift`), and Stamp, whose `stamp.values` table holds only `runtimePin`. One row was added, Tally. The Citation, Drift and Current state rows carry edits from tickets 509 and 510. Not checked: what the eval baseline script does, and the note on how the intake references use the word evidence.
- 2026-12-08, ticket current-state-and-drift-rv-13, on the working tree after 595001e. One row changed, Decision, read against `runtime/ticket_guard/decisions.py::KINDS`, `runtime/ticket_guard/decisions.py::decide` and `runtime/ticket_guard/decisions.py::standing`. No other row was re-verified, so `verified:` still names the earlier commit.
