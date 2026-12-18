---
command: intake:existing-docs
verified: 87782b6
sources: []
related: []
---
# Existing Docs

The project tracked 95 Markdown docs outside `plugin/` and `site/` before intake. Most of them explain the plugin to its users. A few (`CLAUDE.md`, `CONTRIBUTING.md`, `evals/README.md`, `docs/local_skill_development.md`) explain this repository to the people who maintain it, and the intake docs link to those where they already cover a topic.

The files under `plugin/` (550 at intake, 590 tracked at 87782b6: skills, commands, references, agents and the rubric archive) are the product this repository ships. Intake treats them as source and does not list them here. The exception is `plugin/README.md`, the plugin's own readme.

## Inventory

A row covers one doc, or one folder whose docs share a purpose. "Claims checked" counts the claims about this repository that were compared with the code. Usage instructions for an installed plugin were not counted.

| Doc | Topics covered | Coverage | Claims checked | Wrong (finding ids) | Unverified |
|-----|----------------|----------|----------------|---------------------|------------|
| `README.md` | features, onboarding | partial | 4 | none | 0 |
| `QUICKSTART.md` | onboarding (plugin users) | mention | 0 | none | 0 |
| `CONTRIBUTING.md` | onboarding, configuration (lint and format) | partial | 9 | none | 0 |
| `CLAUDE.md` | file tree, configuration (release, stamping), glossary (frontmatter fields) | partial | 9 | F-001 | 1 |
| `MODELCLAUDE.md` | none (a template users copy) | none | 0 | none | 0 |
| `SKILLS_GUIDE.md` | features (the skill catalogue) | partial | 1 | none | 0 |
| `ROADMAP.md` | none (plans) | none | 0 | none | 0 |
| `plugin/README.md` | features, security (what the plugin reads, writes and runs) | partial | 3 | none | 1 |
| `evals/README.md`, `evals/*/EVAL.md`, `evals/intake/SEVERITY.md` | features (the eval scorers), configuration (`eval.json`) | partial | 15 | none | 0 |
| `docs/WORKFLOW_COMMANDS.md` | features, user flow (the workflow commands) | partial | 1 | none | 0 |
| `docs/workflow/*.md` (39 files at intake; v0.6.0 added `intake-tech-debt.md`) | features, user flow (one page per command or phase) | partial | 0 | none | 0 |
| `docs/INTAKE.md`, `docs/GOAL_RUNS.md`, `docs/COMMON_GROUND.md` | features, security (the guard hooks at intake; since v0.6.0, `docs/GOAL_RUNS.md` covers the goal launch's deny rules) | partial | 2 | none | 0 |
| `docs/TRACKER_SETUP.md`, `docs/ATLASSIAN_MCP_SETUP.md` | integrations (trackers a plugin user connects), configuration | partial | 0 | none | 0 |
| `docs/local_skill_development.md` | onboarding (running a working copy) | partial | 3 | none | 0 |
| `docs/SUPPORTED_AGENTS.md`, `docs/CODE_REVIEW_SKILL.md` | features | mention | 0 | none | 0 |
| `docs/v0.5.0-*.md`, `docs/ideas/`, `docs/prompts/`, `docs/skill-ideas/`, `docs/specs/` | none (planning notes and history) | none | 0 | none | 0 |
| `examples/*.md`, `research/*.md`, `specs/*.md` | none (examples, research, old specs) | none | 0 | none | 0 |
| `.claude/old-commands/legacy/*.md` | none (retired commands) | none | 0 | none | 0 |

Three owner docs show the citation format with a placeholder: `docs/WORKFLOW_COMMANDS.md` and `docs/v0.5.0-restructure-plan.md` use the literal words path and symbol, and `docs/workflow/spec-complete.md` named a file under src/ that only exists in its example. `guard docs-check` used to read each one as a citation into this repository and exit 1. The first two now list the placeholder under `example-citations:` in their frontmatter, which the check skips, and the third words its example in plain text, so the check exits 0 here. They are examples for plugin users and no finding was raised.

`docs/specs/` already exists and holds planning notes. The baseline spec that `intake:create-system-description` writes goes under the same folder.

## Coverage gaps

| Intake topic | Covered by | What the intake doc must add |
|--------------|------------|------------------------------|
| Data model | nothing | The files rubric and the scorers read and write |
| File tree | `CLAUDE.md` (mentions) | The whole map |
| Integrations | `docs/TRACKER_SETUP.md` (for plugin users) | What this repository's own code and CI call |
| API | nothing | rubric's commands (the guard's commands and hook entry points before v0.6.0) |
| User model | nothing | Whether the code has accounts at all |
| Features | `README.md`, `docs/WORKFLOW_COMMANDS.md` (the product) | What the repository's own code does |
| Glossary | `CLAUDE.md` (frontmatter fields) | The repository's terms |
| Security | `plugin/README.md`, `docs/GOAL_RUNS.md` | The controls in the code |
| Authorization | nothing | Whether any exists |
| User flow | `docs/WORKFLOW_COMMANDS.md`, `docs/workflow/` | The maintainer's flows |
| Configuration | `CLAUDE.md`, `CONTRIBUTING.md` | Every setting the code reads |
| Analytics | nothing | Whether any exists |
| Onboarding | `CONTRIBUTING.md`, `docs/local_skill_development.md` | The index of the intake docs |

## Unverified claims

| Doc | Claim | Why no code can settle it |
|-----|-------|---------------------------|
| `CLAUDE.md` | "Marketplace users get whatever `main` holds when they update" | It describes how the Claude Code marketplace behaves, which this repository does not hold |
| `plugin/README.md` | "The plugin's own code reaches the network only through the tools it runs" (semgrep, osv-scanner, pre-commit and buf in `rubric check`, lychee in `rubric check --docs`, `gh` in `spec:status`, the `claude` process `rubric run-batches` starts, which talks to Anthropic, `uv` when it downloads a Python) | Checked for the runtime, now rubric, in `intake:document-integrations`, and the exceptions against `runtime/rubric/security.py::_semgrep`, `::_vulns`, `runtime/rubric/api.py::_compare` and `runtime/rubric/docgate.py::external`; the Markdown skills cannot be checked by reading code |

## Accuracy audit

- 2026-11-28, at 4ce3681. Re-read the one Wrong row: F-001 exists in the tracker, `plugin/agents/` exists with eight files, and the quoted sentence matches `CLAUDE.md` ("Plugin Folder") as written. The claims counted as holding were checked against `Makefile`, `.pre-commit-config.yaml`, `.github/workflows/validate.yml`, the hooks file v0.6.0 removed, `.claude-plugin/marketplace.json`, `version.json`, `scripts/` and `plugin/agents/`. Findings raised: F-001.
- 2026-12-03, at a5d98bc, after the merge with `main`: the one Wrong row is history. F-001 was fixed in f0bd7ca, and the list in `CLAUDE.md` now names `agents/`. The inventory was not re-checked.
- 2026-12-18, at 87782b6, a rerun after `rubric docs-drift` reported the doc as edited outside the workflow since 4ce3681. The commits since then that edited the doc were read (the intake add, #538, v0.6.0's release and the shim removal); the hand edits to the placeholder paragraph and the `rubric run-batches` claim hold and were kept. The placeholder paragraph was checked again: `docs/WORKFLOW_COMMANDS.md` and `docs/v0.5.0-restructure-plan.md` list their placeholder under `example-citations:`, and `docs/workflow/spec-complete.md` names no file under src/. The `plugin/README.md` claim was checked against its sentence and the symbols it cites, `runtime/rubric/security.py::_semgrep`, `runtime/rubric/security.py::_vulns`, `runtime/rubric/api.py::_compare` and `runtime/rubric/docgate.py::external`, which all resolve. Changed: the `plugin/` file count, now given at intake and at HEAD (`git ls-files plugin`); the `docs/workflow/` row, which gained `intake-tech-debt.md` in v0.6.0; the security topic of the `docs/GOAL_RUNS.md` row, since the guard hooks it described are gone and it now covers the deny rules; and the Data model, API and network-claim rows, which still named the guard as the runtime. The 95 docs counted before intake and the claim counts are the intake-time inventory and were not recounted. Findings raised: none.
