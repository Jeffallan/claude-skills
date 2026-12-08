---
command: intake:document-file-tree
verified: 606a0ea
sources: [Makefile, pyproject.toml, plugin/commands/workflow-manifest.yaml, site/astro.config.mjs, site/scripts/sync-content.mjs]
related: [operations/configuration.md, system-description.md]
---
# File Tree

This repository ships a Claude Code plugin made mostly of Markdown: 72 skills, the workflow commands and their references. Three smaller parts are code: the guard runtime in Python (`runtime/`), maintainer scripts in Python and shell (`scripts/`), and the docs site in Astro with Starlight (`site/`). No single framework spans the repository, so this map follows the layout rules each part uses.

**Sources of truth (read these if this doc and the repo disagree):**
- `plugin/commands/workflow-manifest.yaml` lists every workflow command and the file that defines it
- `pyproject.toml` (`[tool.skill-linter]`) names the skills folder, the commands folder, the domains and the files that carry stamped counts
- `Makefile` holds every build, test and lint entry point
- `site/scripts/sync-content.mjs` decides which root docs become site pages

> The owner's `CLAUDE.md` holds the authoring rules for skills and the release checklist. The docs the project had before intake are listed in [intake-existing-docs.md](../intake-existing-docs.md).

## Annotated directory tree

```
.
├── plugin/                       # everything that ships; the marketplace entry points here
│   ├── .claude-plugin/plugin.json  # plugin manifest (name, version)
│   ├── skills/<name>/SKILL.md      # one folder per skill (72)
│   ├── skills/<name>/references/   # deeper files a skill loads on demand
│   ├── commands/                   # workflow commands: <name>.md and <name>.yaml side by side
│   │   ├── workflow-manifest.yaml  # phases and the commands in each
│   │   ├── intake.md, common-ground.md
│   │   └── discovery/, spec/, ticket/  # one folder per phase; the folder is the command prefix
│   ├── references/                 # shared reference files for the commands
│   │   ├── adapters/               # one file per tracker or code host
│   │   ├── intake/                 # rules, findings, severity, checklist, procedures/
│   │   └── specs/, review/, common-ground/
│   ├── agents/                     # eight agent definitions the commands start
│   ├── hooks/hooks.json            # the four hooks that call the guard
│   ├── runtime/guard.pyz           # built from runtime/ by `make guard`; never edited by hand
│   └── README.md, LICENSE          # LICENSE is a copy of the root file
├── runtime/                      # source of the guard
│   ├── __main__.py                 # archive entry point
│   ├── ticket_guard/               # the package: cli.py plus one module per concern
│   └── tests/                      # pytest suite for the guard (`make guard-test`)
├── scripts/                      # maintainer tools, none of them ship
│   ├── build-guard.py              # builds and checks plugin/runtime/guard.pyz
│   ├── eval_*.py, eval_dir.py      # scorers for the evals in evals/
│   ├── eol_check.py, skill_baselines.py, eol_slugs.json  # weekly end-of-support check
│   ├── test-*.sh                   # shell test suites run by `make test`
│   ├── evidence.sh                 # `make evidence`
│   └── tests/                      # pytest suite for the scripts (`make scripts-test`)
├── site/                         # Astro + Starlight docs site, its own npm package
│   ├── astro.config.mjs            # site config and sidebar
│   ├── scripts/sync-content.mjs    # copies root docs into src/content/docs before a build
│   ├── src/content/docs/           # index.mdx and privacy.md are tracked; the rest is synced and git-ignored
│   ├── src/components/site-*/      # delivered by the private handbook through Copier; not edited here
│   ├── src/components/*.astro, cta-text.ts, src/middleware.ts, src/routeData.ts  # this site's own code
│   └── src/pages/og/[...route].ts  # og:image cards
├── docs/                         # user docs, also the source of the site's guide pages
│   ├── workflow/                   # one page per command or phase (site route /workflows/<name>/)
│   ├── *.md                        # guides
│   ├── ideas/, prompts/, skill-ideas/, specs/, v0.5.0-*.md  # planning notes
│   └── architecture/, intake-*.md  # written by intake
├── evals/                        # eval definitions (EVAL.md per eval); gold sets live elsewhere
├── examples/, research/, specs/  # worked examples, research notes, old specs
├── assets/                       # social preview source and its screenshot script
├── .claude-plugin/marketplace.json  # marketplace entry, `"source": "./plugin"`
├── .github/workflows/            # CI; four of the files come from the handbook
├── .handbook/, .copier-answers.yml  # Copier state for the handbook pieces
├── .claude/old-commands/legacy/  # retired commands kept for history
├── version.json                  # version and counts, written by `skill-linter stamp`
├── README.md, QUICKSTART.md, SKILLS_GUIDE.md, CONTRIBUTING.md, ROADMAP.md, CHANGELOG.md
├── CLAUDE.md, MODELCLAUDE.md     # project rules for Claude; a template users copy
└── Makefile, pyproject.toml, ruff.toml, pyrightconfig.json, .pre-commit-config.yaml
```

## Structure conventions

The plugin follows the Claude Code plugin layout, and `skill-linter` checks it from `pyproject.toml`.

| Convention | Meaning | Example in repo |
|---|---|---|
| `plugin/skills/<name>/SKILL.md` | A skill; the folder name is the skill name and the last segment of its docs URL | `plugin/skills/react-expert/SKILL.md` |
| `plugin/skills/<name>/references/*.md` | Files the skill's routing table points to | `plugin/skills/react-expert/references/performance.md` |
| `plugin/commands/<phase>/<name>.md` | A workflow command named `<phase>:<name>` | `plugin/commands/spec/review.md` is `spec:review` |
| `plugin/commands/<name>.md` at the top | A command with no prefix | `plugin/commands/intake.md` |
| `<command>.yaml` beside each command | Its definition: phase, inputs, outputs, the doc it names in `description:` | `plugin/commands/intake.yaml` |
| `docs/workflow/<slug>.md` | The user page a command's YAML names; the site serves it at `/workflows/<slug>/` | `docs/workflow/intake-phase.md` |
| `runtime/ticket_guard/<module>.py` | One guard concern per module, wired to a subcommand in `runtime/ticket_guard/cli.py::add_parser` | `runtime/ticket_guard/marker.py` |
| `runtime/tests/test_guard_<module>.py` | The tests for that module | `runtime/tests/test_guard_marker.py` |
| `scripts/test-<topic>.sh` | A shell suite; each must be listed in the `test` target of `Makefile` to run | `scripts/test-doc-links.sh` |

The site uses Starlight's content routing: a file under `site/src/content/docs/` becomes a page at the same path below `/claude-skills/`. `site/scripts/sync-content.mjs` fills that folder from the root docs and `plugin/skills/` before every build, so the pages are edited at their source, never under `site/src/content/docs/`.

## Where new code goes

| You are adding... | Put it in... | Notes |
|---|---|---|
| A skill | `plugin/skills/<name>/SKILL.md` and `references/` | Add it to `SKILLS_GUIDE.md`, then run the stamp command `CLAUDE.md` gives so the counts match |
| A workflow command | `plugin/commands/[<phase>/]<name>.md` and `.yaml`, a row in `workflow-manifest.yaml`, a page in `docs/workflow/` | `scripts/test-command-docs.sh` checks the command's last line links its page |
| Guard behavior | `runtime/ticket_guard/`, with tests in `runtime/tests/` | Run `make guard` and commit `plugin/runtime/guard.pyz` in the same change; `make guard-check` fails otherwise |
| A maintainer script | `scripts/`, tests in `scripts/tests/` or a `scripts/test-*.sh` suite | Only `scripts/*.py` is linted and type-checked |
| A user guide | `docs/<NAME>.md`, plus an entry in `site/scripts/sync-content.mjs` | Relative links are checked by `scripts/test-doc-links.sh` |
| Site code for this site only | `site/src/components/` outside the `site-*` folders | The `site-*` folders are overwritten by handbook updates |

## Config files

| File | Purpose |
|---|---|
| `pyproject.toml` | `skill-linter` rules, domains and the stamp patterns. It holds no Python package metadata |
| `version.json` | The version and the skill, workflow and reference counts |
| `Makefile` | Build, test, lint, eval and site targets |
| `ruff.toml`, `pyrightconfig.json` | Lint and type-check settings, scoped to `scripts/` |
| `.pre-commit-config.yaml` | ruff, prettier and pyright on commit |
| `.prettierrc`, `.prettierignore`, `site/.prettierrc` | Prettier settings |
| `site/astro.config.mjs`, `site/tsconfig.json`, `site/package.json` | The docs site |
| `.claude-plugin/marketplace.json`, `plugin/.claude-plugin/plugin.json` | Marketplace entry and plugin manifest |
| `.copier-answers.yml` | Which handbook pieces this repository takes |
| `.github/dependabot.yml` | Dependency updates, skipping the handbook's workflows |

## Gotchas for implementers

- `plugin/runtime/guard.pyz` is a build output that is committed. Any byte changed in `runtime/__main__.py` or under `runtime/ticket_guard/`, a comment included, makes `make guard-check` fail until the archive is rebuilt.
- `runtime/` is outside the scope of ruff and pyright, which read `scripts/` only.
- `docs/` serves two readers: GitHub and the site. A new file there, outside the planning notes, is picked up by `scripts/test-doc-links.sh` at once, and by the site only when `site/scripts/sync-content.mjs` names it.
- `docs/specs/` holds planning notes and is also the default `specsRoot` the guard reads (`runtime/ticket_guard/settings.py::DEFAULTS`).
- The installed plugin a session loads is the released copy in the plugin cache, not this working tree. `docs/local_skill_development.md` describes how to load the working copy.

## Accuracy audit

- 2026-11-28, at cef44af. Every path in the tree and the tables was checked against the tracked files. The command-prefix rule was checked against `plugin/commands/workflow-manifest.yaml`, the lint scope against `ruff.toml`, `pyrightconfig.json` and `.pre-commit-config.yaml`, the handbook pieces against `.copier-answers.yml`, and the tracked content pages against the files tracked under `site/src/content`. Findings raised: F-003.
- 2026-12-03, at a5d98bc, after the merge with `main`. A partial pass: only the statements that the fixes for the intake findings changed were rewritten (the root `.astro/` folder, no longer tracked since f0bd7ca), each checked against the code or test named. The rest of the doc was not re-verified, so `verified:` still names the earlier commit.
- 2026-12-07, at 606a0ea, ticket 512. A full pass by a read-only agent, whose report was checked against the code before each edit. Every path, folder and count was compared with the files on disk and both citations were resolved. Four statements changed: the skill count in the tree (72, as the summary already said), the file names under `plugin/references/intake/` (the tracker is `findings.md`), the scope of `make guard-check` (`scripts/build-guard.py::sources` reads `runtime/__main__.py` and `runtime/ticket_guard/` only) and the planning notes that `scripts/test-doc-links.sh` leaves out. The doc lists no guard commands, so `guard tally` adds nothing here. Not checked: that `plugin/LICENSE` equals the root `LICENSE`, and the site routes, which need a build.
