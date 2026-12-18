---
command: intake:create-onboarding
verified: 87782b6
sources: []
related: []
---
# Claude Skills Documentation

This repository ships a Claude Code plugin: 71 Markdown skills, 13 workflow commands with their references and agents, and one small local Python program, rubric, which runs the checks a spec branch gets after its goal run and the workflow's helper commands. The ticket guard was removed in v0.6.0, and the `guard` shim that v0.6.0 and v0.6.1 shipped is gone too (listed under Unreleased in `CHANGELOG.md`). It also holds the maintainer scripts and an Astro docs site. This page indexes the docs written during intake on 2026-11-28 and the docs the project already had.

## Quickstart

Prerequisites: `git`, `uv`, Python 3.11 or newer (as `python3`), `curl`, `tar`, `sha256sum` or `shasum`, and Node with `npm` (the `test` job in `validate.yml` uses 22, the site workflows 24). `make rubric-test` and `make test` first install rubric's pinned tools through `scripts/install-rubric-tools.sh`, which is why `curl`, `tar`, the checksum tool and `npm` are needed beyond the site.

```bash
make test        # archive check, both pytest suites, twelve shell suites
make rubric-test  # the runtime's tests only (installs rubric's pinned tools first; downloads them once)
make scripts-test
make validate    # skill-linter release and stamp --check (downloads skill-linter)
make lint        # ruff, pyright, prettier; each must be installed
```

- Nothing needs configuring and no secret is needed.
- After any change under `runtime/`, run `make rubric` and commit `plugin/runtime/rubric.pyz`, or `make test` fails at its first step.
- The site is its own package: `npm ci` in `site/`, then `make site-dev` or `make site-build`.
- The plugin is not run from here. To try a working copy in Claude Code, follow the owner's `docs/local_skill_development.md`.

## Project structure

Everything that ships is under `plugin/`. The source of rubric is `runtime/`, the maintainer tools are `scripts/`, the site is `site/`. The full map is in [architecture/file-tree.md](architecture/file-tree.md).

## Documentation index

### Overview
- [System description](system-description.md): the whole system on one page, with components, data flow and open findings by section
- [Spec index](specs/INDEX.md): the baseline spec written by intake and the outstanding specs

### Architecture
- [File tree](architecture/file-tree.md): where each kind of file lives and where new ones go
- [Data model](architecture/data-model.md): the owner decisions under `.git/ticket-guard/`, the patch and tarball `rubric block` saves under `.git/rubric/blocked/`, and rubric's run cache
- [External integrations](architecture/external-integrations.md): what the site, CI and rubric talk to
- [API reference](architecture/api-reference.md): 22 operations of rubric's commands, the ones moved from the guard and the five `rubric intake-*` observation commands among them

### Domain
- [Caller model](domain/user-model.md): no accounts; the one caller distinction left, a goal launch's deny rules
- [Features](domain/features.md): what rubric (intake's observation commands included), the scripts and the site do, with state machines and invariants
- [Glossary](domain/glossary.md): the project's terms

### Security
- [Security mechanisms](security/security.md): the guardrails and where each is enforced
- [Authorization](security/authorization.md): the access matrix for every operation

### Flows
- [User flows](flows/user-flow.md): navigation on the docs site

### Operations
- [Configuration](operations/configuration.md): settings, build profiles and scripts
- [Analytics events](operations/analytics-events.md): the site's analytics

### Intake records
- [Findings](intake-findings.md): everything intake found, with severity and status, and the open questions for the owner
- [Existing docs](intake-existing-docs.md): the docs the project had, and how their claims held up

### Owner docs
- [README](../README.md): owner-written; open findings none
- [CLAUDE.md](../CLAUDE.md): owner-written; open findings none
- [CONTRIBUTING](../CONTRIBUTING.md): owner-written; open findings none
- [QUICKSTART](../QUICKSTART.md), [SKILLS_GUIDE](../SKILLS_GUIDE.md), [ROADMAP](../ROADMAP.md): owner-written; open findings none
- [Plugin README](../plugin/README.md): owner-written; open findings none
- [Evals](../evals/README.md): owner-written; open findings none
- [Workflow commands](WORKFLOW_COMMANDS.md) and the pages under `workflow/`: owner-written; open findings none
- [Intake guide](INTAKE.md), [Goal runs](GOAL_RUNS.md), [Common ground](COMMON_GROUND.md): owner-written; open findings none
- [Tracker setup](TRACKER_SETUP.md), [Atlassian MCP setup](ATLASSIAN_MCP_SETUP.md): owner-written; open findings none
- [Local skill development](local_skill_development.md), [Supported agents](SUPPORTED_AGENTS.md), [Code review skill](CODE_REVIEW_SKILL.md): owner-written; open findings none
- Planning notes (`v0.5.0-*.md`, `ideas/`, `prompts/`, `skill-ideas/`, `specs/`): owner-written history, not checked

## Where to start

1. This page's Quickstart, then [system-description.md](system-description.md) and [file-tree.md](architecture/file-tree.md).
2. [features.md](domain/features.md) for what the code does, with [glossary.md](domain/glossary.md) beside it.
3. [api-reference.md](architecture/api-reference.md) and [data-model.md](architecture/data-model.md) before changing rubric.
4. [security.md](security/security.md) and [authorization.md](security/authorization.md) before changing the goal deny rules or the decisions store.
5. [intake-findings.md](intake-findings.md) for what intake found, each with the change that fixed it, and the open questions.
6. The owner's `CLAUDE.md` before adding a skill or cutting a release.

## Accuracy audit

- 2026-11-28, updated by `intake:create-system-description`: added the system description and the spec index. The tests intake added (`runtime/tests/test_intake_*.py`, `scripts/tests/test_intake_*.py`) run in `make test`.
- 2026-11-28, at d30fa7e. `make test` ran in this session as written and exited 0. The other commands were checked against their targets in `Makefile` and were not all run: `make validate` needs the network, and `make lint` needs ruff and pyright, which were not installed where intake ran. Every link above was checked by `scripts/test-doc-links.sh`. The finding ids on the owner docs were taken from the tracker. Findings raised: none.
- 2026-12-03, at a5d98bc, after the merge with `main`: the count of shell suites and the finding ids on the owner docs were updated (all 13 findings are fixed, F-006 and F-007 with stated limits), and the link to the run's checklist was removed with the file.
- 2026-12-12, spec guard-removal, on the working tree after 3771aa3: the intro, the source-folder sentence, the `make guard-test` comment, the index lines for the data model, external integrations, API reference, caller model and features, and two reading-order steps now describe rubric and the guard shim. The skill count (71) was counted in `plugin/skills/`. No command was run.
- 2026-12-18, at 87782b6, a rerun after `rubric docs-drift` reported the doc as edited outside the workflow since d30fa7e. The commits since then that edited the doc were read (v0.6.0's release, #538 and the shim removal); the hand edits for the `make rubric*` targets and the shim removal hold against `Makefile` and were kept. Changed: the intro, which said the shim went "in the release after" v0.6.0 when v0.6.1 still shipped it; the `make test` comment, which said thirteen shell suites where the `test` target of `Makefile` runs twelve; the prerequisites, which now name the checksum tool `scripts/install-rubric-tools.sh` needs and both Node versions CI uses (`.github/workflows/validate.yml`, `.github/workflows/docs-site.yml`); the API reference line, since `python3 plugin/runtime/rubric.pyz --help` lists 21 subcommands and the inventory has 17 operations without the five `rubric intake-*` commands; the Features line; and a reading step that still named the shim. Every linked path was checked to exist, and the owner-doc finding ids were read from the tracker (all thirteen are fixed). No `make` command was run: `make rubric-test` and `make test` install tools into the shared `~/.cache/rubric-tools`, and other sessions were working beside this one, so the commands are grounded in `Makefile` and the CI config instead.
