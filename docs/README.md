---
command: intake:create-onboarding
verified: aca06ce0
sources: []
related: []
---
# Claude Skills Documentation

This repository ships a Claude Code plugin: 71 Markdown skills, 13 workflow commands with their references and agents, and one small local Python program, rubric, which runs the checks a spec branch gets after its goal run and the workflow's helper commands. The ticket guard was removed in v0.6.0, and the `guard` shim that v0.6.0 and v0.6.1 shipped is gone too (listed under Unreleased in `CHANGELOG.md`). It also holds the maintainer scripts and an Astro docs site. This page indexes the docs written during intake on 2026-11-28 and the docs the project already had.

## Quickstart

Prerequisites: `git`, `uv`, Python 3.11 or newer (as `python3`), `curl`, `tar`, `sha256sum` or `shasum`, and Node with `npm` (the `test` job in `validate.yml` uses 22, the site workflows 24). `make rubric-test` and `make test` first install rubric's pinned tools through `scripts/install-rubric-tools.sh` (`make rubric-tools`), tiki 0.6.1 and Backlog.md 2.0.0 among them, which is why `curl`, `tar`, the checksum tool and `npm` are needed beyond the site. `make rubric-test` also needs the network and the `gh` CLI logged in through `gh auth`: `runtime/tests/test_rubric_tickets_github.py` reads this repository's real GitHub issues, and `runtime/tests/test_rubric_tickets_linear.py` sends one request to api.linear.app.

```bash
make test        # archive check, both pytest suites, twelve shell suites
make rubric-test  # the runtime's tests only (installs rubric's pinned tools first; downloads them once)
make scripts-test
make validate    # skill-linter release and stamp --check (downloads skill-linter)
make lint        # ruff, pyright, prettier; each must be installed
```

- Nothing in the repository needs configuring and no secret is needed. The one outside requirement is the `gh auth` login that `make rubric-test` uses.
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
- [API reference](architecture/api-reference.md): 24 operations of rubric's commands, the ones moved from the guard, the five `rubric intake-*` observation commands, and `rubric tickets` and `rubric next`, which outside programs read, among them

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
- [Intake guide](INTAKE.md), [Goal runs](GOAL_RUNS.md), [Launcher interface](LAUNCHER_INTERFACE.md), [Common ground](COMMON_GROUND.md): owner-written; open findings none. The Launcher interface guide covers how outside programs find rubric, read `rubric next --json`, add tracker work with `rubric tickets --json`, and start an action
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
- 2026-12-19, at aca06ce0, ticket #595, spec launcher-interface. The branch added `rubric tickets` and `rubric next` (`runtime/rubric/cli.py::_add_launcher`, `runtime/rubric/cli.py::cmd_tickets`, `runtime/rubric/cli.py::cmd_next`), the modules `runtime/rubric/tracker.py` and `runtime/rubric/actions.py`, the schemas in `plugin/runtime/schemas/`, a `--version` flag (`runtime/rubric/__main__.py::main`), and a `jsonschema==4.26.0` pin in the `rubric-test` target of `Makefile`. Changed: the API reference line, now 24 operations with OP-051 and OP-052; the prerequisites, which name tiki 0.6.1 and Backlog.md 2.0.0 (`TIKI` and `BACKLOG_MD` in `scripts/install-rubric-tools.sh`) and the network and `gh auth` login that `runtime/tests/test_rubric_tickets_github.py` and `runtime/tests/test_rubric_tickets_linear.py` need; the no-secret bullet, which the `gh auth` requirement made incomplete; and the owner-guides line, which links the new Launcher interface guide. The intro, structure, data model and external integrations lines were re-read and still hold.
- 2026-12-20, for #621, on `fix/tickets-exit-2`. A partial pass: `runtime/rubric/cli.py::cmd_tickets` now turns a failed tracker read into exit 2, so `rubric tickets` exits 0 or 2 and leaves 1 for a crash. Read the doc's lines that cite `cmd_tickets`: they name the command and its schema, not its exit codes, so nothing changed.
