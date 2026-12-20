---
command: intake:document-file-tree
verified: 57c998f5
sources: [Makefile, pyproject.toml, plugin/commands/workflow-manifest.yaml, site/astro.config.mjs, site/scripts/sync-content.mjs]
related: [operations/configuration.md, system-description.md]
---
# File Tree

This repository ships a Claude Code plugin made mostly of Markdown: 71 skills, the workflow commands and their references. Three smaller parts are code: the rubric runtime in Python (`runtime/`), maintainer scripts in Python and shell (`scripts/`), and the docs site in Astro with Starlight (`site/`). No single framework spans the repository, so this map follows the layout rules each part uses.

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
│   ├── skills/<name>/SKILL.md      # one folder per skill (71)
│   ├── skills/<name>/references/   # deeper files a skill loads on demand
│   ├── commands/                   # workflow commands: <name>.md and <name>.yaml side by side
│   │   ├── workflow-manifest.yaml  # phases and the commands in each
│   │   ├── intake.md, common-ground.md
│   │   └── discovery/, spec/, ticket/  # one folder per phase; the folder is the command prefix
│   ├── references/                 # shared reference files for the commands
│   │   ├── adapters/               # one file per tracker or code host
│   │   ├── intake/                 # rules, findings, severity, checklist, observations, procedures/, judgment/ and more
│   │   └── specs/, review/, common-ground/
│   ├── agents/                     # nine agent definitions the commands start
│   ├── runtime/rubric.pyz          # the rubric checks, built from runtime/ by `make rubric`; never edited by hand
│   ├── runtime/schemas/            # next.v1.json and tickets.v1.json, the JSON `rubric next` and `rubric tickets` print
│   └── README.md, LICENSE          # LICENSE is a copy of the root file
├── runtime/                      # source of rubric
│   ├── rubric/                     # the rubric package; its __main__.py is rubric.pyz's entry point
│   └── tests/                      # pytest suite for rubric (`make rubric-test`)
├── scripts/                      # maintainer tools, none of them ship
│   ├── build-rubric.py             # builds and checks plugin/runtime/rubric.pyz
│   ├── eval_*.py, eval_dir.py      # scorers for the evals in evals/
│   ├── eol_check.py, skill_baselines.py, eol_slugs.json  # weekly end-of-support check
│   ├── test-*.sh                   # shell test suites run by `make test`
│   ├── check-deny-rules.sh, check-launcher-guide.sh  # run by hand, outside `make test`; they call `claude`
│   ├── evidence.sh                 # `make evidence`
│   ├── install-rubric-tools.sh     # installs the analysis tools rubric's tests run, at rubric's pins (`make rubric-tools`)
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
│   ├── architecture/, domain/, flows/, operations/, security/  # written by intake
│   ├── system-description.md, intake-*.md  # written by intake
│   └── current-state.json          # compiled by `rubric current-state`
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
| `runtime/rubric/<module>.py` | One rubric concern per module, wired to a subcommand in `runtime/rubric/cli.py::add_parser` | `runtime/rubric/batches.py` |
| `runtime/tests/test_rubric_<topic>.py`, `runtime/tests/test_guard_<topic>.py`, `runtime/tests/test_intake_<item>.py` | The tests; a `test_guard_` name is kept by a suite that moved with its module from the guard, and a `test_intake_` file holds the tests an intake testing item wrote | `runtime/tests/test_rubric_block.py`, `runtime/tests/test_guard_batches.py`, `runtime/tests/test_intake_owasp.py` |
| `scripts/test-<topic>.sh` | A shell suite; each must be listed in the `test` target of `Makefile` to run | `scripts/test-doc-links.sh` |

The site uses Starlight's content routing: a file under `site/src/content/docs/` becomes a page at the same path below `/claude-skills/`. `site/scripts/sync-content.mjs` fills that folder from the root docs and `plugin/skills/` before every build, so the pages are edited at their source, never under `site/src/content/docs/`.

## Where new code goes

| You are adding... | Put it in... | Notes |
|---|---|---|
| A skill | `plugin/skills/<name>/SKILL.md` and `references/` | Add it to `SKILLS_GUIDE.md`, then run the stamp command `CLAUDE.md` gives so the counts match |
| A workflow command | `plugin/commands/[<phase>/]<name>.md` and `.yaml`, a row in `workflow-manifest.yaml`, a page in `docs/workflow/` | `scripts/test-command-docs.sh` checks the command's last line links its page |
| A rubric check | `runtime/rubric/`, with tests in `runtime/tests/test_rubric_*.py` | Add it to the list `runtime/rubric/checks.py` assigns to `CHECKS`, in the order `rubric check` runs them; run `make rubric` and commit `plugin/runtime/rubric.pyz` in the same change (`scripts/build-rubric.py::DEFAULT_PACKAGES`) |
| A maintainer script | `scripts/`, tests in `scripts/tests/` or a `scripts/test-*.sh` suite | ruff lints it; only `scripts/` is type-checked |
| A user guide | `docs/<NAME>.md`, plus an entry in `site/scripts/sync-content.mjs` | Relative links are checked by `scripts/test-doc-links.sh` |
| Site code for this site only | `site/src/components/` outside the `site-*` folders | The `site-*` folders are overwritten by handbook updates |

## Config files

| File | Purpose |
|---|---|
| `pyproject.toml` | `skill-linter` rules, domains and the stamp patterns. It holds no Python package metadata |
| `version.json` | The version and the skill, workflow and reference counts |
| `Makefile` | Build, test, lint, eval and site targets |
| `ruff.toml`, `pyrightconfig.json` | Lint and type-check settings: ruff reads `scripts/` and `runtime/`, pyright `scripts/` only |
| `.markdownlint-cli2.jsonc` | The markdownlint rules `rubric check --docs` applies to the changed docs |
| `.pre-commit-config.yaml` | ruff, prettier and pyright on commit |
| `.prettierrc`, `.prettierignore`, `site/.prettierrc` | Prettier settings |
| `site/astro.config.mjs`, `site/tsconfig.json`, `site/package.json` | The docs site |
| `.claude-plugin/marketplace.json`, `plugin/.claude-plugin/plugin.json` | Marketplace entry and plugin manifest |
| `.copier-answers.yml` | Which handbook pieces this repository takes |
| `.gitleaks.toml` | Allowlists the fake credentials the tests use. rubric reads it from the merge base, never the branch (`runtime/rubric/gitutil.py::BASE_FILES`) |
| `.github/dependabot.yml` | Dependency updates, skipping the handbook's workflows |

## Gotchas for implementers

- `plugin/runtime/rubric.pyz` is a build output that is committed. Any byte changed under `runtime/rubric/`, a comment included, makes `make rubric-check` fail until the archive is rebuilt.
- `runtime/` is linted by ruff but not type-checked: pyright reads `scripts/` only.
- `docs/` serves two readers: GitHub and the site. A new file there, outside the planning notes, is picked up by `scripts/test-doc-links.sh` at once, and by the site only when `site/scripts/sync-content.mjs` names it.
- `docs/specs/` holds planning notes and is also the default `specsRoot` rubric reads (`runtime/rubric/settings.py::DEFAULTS`).
- rubric's intake commands keep observations and verdicts in `docs/intake-observations/` (`runtime/rubric/observations.py::DIR`). This repository has none.
- The installed plugin a session loads is the released copy in the plugin cache, not this working tree. `docs/local_skill_development.md` describes how to load the working copy.

## Accuracy audit

- 2026-11-28, at cef44af. Every path in the tree and the tables was checked against the tracked files. The command-prefix rule was checked against `plugin/commands/workflow-manifest.yaml`, the lint scope against `ruff.toml`, `pyrightconfig.json` and `.pre-commit-config.yaml`, the handbook pieces against `.copier-answers.yml`, and the tracked content pages against the files tracked under `site/src/content`. Findings raised: F-003.
- 2026-12-03, at a5d98bc, after the merge with `main`. A partial pass: only the statements that the fixes for the intake findings changed were rewritten (the root `.astro/` folder, no longer tracked since f0bd7ca), each checked against the code or test named. The rest of the doc was not re-verified, so `verified:` still names the earlier commit.
- 2026-12-07, at 606a0ea, ticket 512. A full pass by a read-only agent, whose report was checked against the code before each edit. Every path, folder and count was compared with the files on disk and both citations were resolved. Four statements changed: the skill count in the tree (72, as the summary already said), the file names under `plugin/references/intake/` (the tracker is `findings.md`), the scope of `make guard-check` (the archive build's `sources` reads `runtime/__main__.py` and `runtime/ticket_guard/` only) and the planning notes that `scripts/test-doc-links.sh` leaves out. The doc lists no guard commands, so `guard tally` adds nothing here. Not checked: that `plugin/LICENSE` equals the root `LICENSE`, and the site routes, which need a build.
- 2026-12-12, spec guard-removal, on the working tree after 3771aa3. A partial pass: the skill count (71, with `plugin/skills/ticket-guard/` deleted), the `plugin/hooks/` line, the two archives, the `runtime/` folders and the module and test naming rows were read against the files on disk, the shim's `main` and `runtime/rubric/cli.py::add_parser`. The rest of the doc was not re-checked.
- 2026-12-18, on `release/v0.6.2-prep`. A partial pass for the removal of the `guard` shim: the `plugin/runtime/` and `runtime/` lines, the build script line, the shim row of "Where new code goes" and the archive gotcha were read against the files on disk and `Makefile`. The rest of the doc was not re-checked.
- 2026-12-18, at 87782b6. A rerun for `rubric docs-drift`, which reported hand edits since 606a0ea. Every path, folder and count was read against the files on disk, `Makefile`, `ruff.toml`, `pyrightconfig.json` and `.pre-commit-config.yaml`. The hand edits for the guard removal and the `make rubric*` rename were kept. Corrected: the agent count (nine, with `plugin/agents/adjudicator.md`), the `plugin/references/intake/` contents, the `docs/` folders intake writes and `docs/current-state.json`, the test naming row (`test_intake_` files), and the lint scope in three places, since `ruff.toml` now includes `runtime/**/*.py` (the earlier text said ruff read `scripts/` only). Added: the `.markdownlint-cli2.jsonc` config row and a gotcha on `docs/intake-observations/`. Not checked: the site routes, which need a build. Findings raised: none.
- 2026-12-19, at 57c998f5. A rerun for `rubric docs-drift`, which listed `runtime/rubric/cli.py::add_parser` as changed since 87782b6 (that commit is not on this branch, so the drift compared its tree with HEAD). The module row still holds: `add_parser` wires the new `actions.py` and `tracker.py` modules through `runtime/rubric/cli.py::_add_launcher`. The files added or removed since 87782b6 and the changes to `Makefile`, `site/astro.config.mjs` and `site/scripts/sync-content.mjs` were read against the doc, and the cited `CHECKS`, `DEFAULT_PACKAGES`, `DEFAULTS` and `DIR` were resolved. Added: the `plugin/runtime/schemas/` line (`runtime/rubric/cli.py::_add_launcher` names it), the two hand-run `scripts/check-*.sh` scripts and the `.gitleaks.toml` config row. The new guide `docs/LAUNCHER_INTERFACE.md` falls under the existing `*.md` guides line. No hand-edited passage was changed. Not checked: the site routes, which need a build. Findings raised: none.
