---
command: intake:document-config
verified: 87782b6
sources: [runtime/rubric/settings.py, Makefile, pyproject.toml, version.json, site/astro.config.mjs, site/package.json, .pre-commit-config.yaml, .github/workflows/*.yml, runtime/rubric/batches.py]
related: [architecture/external-integrations.md, security/security.md, architecture/file-tree.md, system-description.md]
---
# Configuration

How the repository is configured, built, tested and released. There is one environment: nothing is deployed except the static docs site and the plugin folder itself, and neither has a staging copy.

**Sources of truth (read these if this doc and the code disagree):**
- `Makefile`: every build, test, lint and eval command
- `pyproject.toml`: the `skill-linter` rules and the stamp patterns
- `version.json`: the version and the stamped counts
- `runtime/rubric/settings.py::DEFAULTS`: the workflow settings and their defaults
- `site/astro.config.mjs` and `site/package.json`: the docs site
- `.github/workflows/`: what CI runs and when

> The release steps and the stamping rules are in the owner's `CLAUDE.md` ("Release Checklist"). What each outside service is used for is in [external-integrations.md](../architecture/external-integrations.md).

## Environment model

| Concern | How environment is determined | File |
|---|---|---|
| Plugin | No environments. Marketplace users get what `main` holds | `.claude-plugin/marketplace.json` |
| Docs site | One target, GitHub Pages. The deploy build differs from every other build in one variable, `INDEXNOW_SUBMIT` | `.github/workflows/docs-deploy.yml` |
| rubric | Runs in whatever repository it is called from; settings come from that repository's `.claude/workflow-config.json` | `runtime/rubric/settings.py::load` |
| Scripts | No environment switch | `scripts/` |

> Not defaulted in code: `setup`, `docsRoot`, `goal.deny`, `goal.extraArgs`, `text.ticketsDir`, `status.pullRequests` and `codeHost.type` have no entry in `DEFAULTS`, and neither has any of the sixteen `rubric.*` keys; each caller supplies its own fallback, listed below (for rubric, `runtime/rubric/coverage.py::DEFAULT_REPORT`, `runtime/rubric/coverage.py::DEFAULT_THRESHOLD`, `runtime/rubric/structure.py::DEFAULT_CCN`, `runtime/rubric/structure.py::DEFAULT_TOKENS` and `runtime/rubric/security.py::DEFAULT_SEMGREP_CONFIG`).

## Settings

### The workflow settings file (`.claude/workflow-config.json` in the user's repository)

A missing file or key falls back to the default, and a key rubric does not know is ignored. A file that is not JSON raises a CorruptGuardFile, a GuardError that stops the command. A dotted key is read as nested objects (`runtime/rubric/settings.py::get`). Every `rubric.*` key is read as committed at HEAD. Those keys set rubric's gates, and an uncommitted edit would lower one without showing in the diff. Two other keys are read the same way inside rubric's gates only: `docsRoot` and `specsRoot`, by the docs-check gate in `rubric check` (`runtime/rubric/checks.py::docs_check`), which still reads the doc text from the tree. The other keys, and `docsRoot` and `specsRoot` everywhere else, are read from the working tree, by `rubric docs-check` and the commands moved from the guard among others. rubric's ticket-status and outside-plan checks read `specsRoot` and the plan as committed at HEAD (`runtime/rubric/tickets.py::status_check`, through `runtime/rubric/settings.py::spec_dir` with a commit). `setup` is the exception, covered in its row. This repository has one: it sets `tracker`, `specsRoot`, `github.repo`, `codeHost.type`, `verify`, `goal.extraArgs` and the `rubric` block, `rubric.testPatterns` included.

v0.6.0 dropped `guard.markerWarnHours`, `guard.greenFailLimit` and `guard.verifyWarnSeconds` with the code that read them; a file that still sets them loads, and they are ignored.

| Setting | Controls | Source (env / hardcoded) | Default | Required | Read in |
|---|---|---|---|---|---|
| `specsRoot` | Folder that holds specs | settings file | `docs/specs` | no | `runtime/rubric/settings.py::spec_dir` |
| `docsRoot` | Folder the docs commands read. rubric's docs-check gate reads it as committed at HEAD | settings file | `docs` | no | `runtime/rubric/docs.py::root` |
| `rubric.testPatterns` | Glob patterns that mark a test file, replacing the built-in convention. It must be a list of non-empty strings; a missing key or an empty list means the built-in convention, and any other value is refused. Read as committed at HEAD, like every `rubric.*` key, by the red check (`runtime/rubric/red.py::check`) and by `rubric plan-check` for the `RED files:` lines. A leftover `guard.testPatterns` is no longer read: the one-release fallback ended after v0.6.0. Nothing writes the key: `guard test-files --set` went with the guard | settings file | none (built-in folders and names) | no | `runtime/rubric/files.py::gate_patterns`, `runtime/rubric/files.py::test_matcher` |
| `verify` | Shell commands `ticket:complete` runs, read by the workflow command's text; no runtime code reads the key since the guard's clean rerun went | settings file | none (the plan's verification commands) | no | `plugin/commands/ticket/complete.md` |
| `setup` | Shell commands run first in the clean worktree, by rubric's suite, coverage, shuffled and lint runs; a failed one fails the suite check (`runtime/rubric/junit.py::suite_check`) and leaves coverage, shuffled and lint not measured. rubric reads it as committed at HEAD, like its `rubric.*` keys, so an uncommitted entry cannot change what a gate measures | settings file | empty | no | `runtime/rubric/settings.py::setup_commands` |
| `rubric.test` | The shell command that runs the project's suite and writes JUnit XML, run by rubric in a throwaway worktree at head and at the merge base. When `rubric.coverageCommand` also writes the reports `rubric.junit` names, the suite and removed-test checks read that run's cases and `rubric.test` does not run there. Each run that finished is kept under `<git common dir>/rubric/cache/` (a run that crashed or wrote no report is not, so it runs again), keyed by the code tree at the commit, the command, the report settings, the `setup` commands and the rubric build, and a later `rubric check` reuses it; `rubric check --no-cache` runs it again and overwrites it (`runtime/rubric/gitutil.py::kept`). The code tree is every tracked file except the `docsRoot` folder and Markdown files, with the settings file's `rubric` block standing for the settings file, so a docs-only commit reuses the run and a code, test, lockfile, config or command change does not. Untracked or ignored files (a `.env`, `node_modules`) are not in the key; `--no-cache` reruns (`runtime/rubric/gitutil.py::code_key`) | settings file | none: the suite and removed-test checks are not measured, with the JUnit add-on for the project's runner | no | `runtime/rubric/junit.py::suite_run`, `runtime/rubric/junit.py::runner_hint` |
| `rubric.testNamed` | The suite command with `{names}` where a pytest `-k` expression goes; the red check fills it with the named tests' function names joined by `or` (a `[param]` suffix dropped) and runs it at each ticket's parent instead of the whole `rubric.test`. A suite that selects no test may exit non-zero: the outcomes come from the JUnit reports. A name that is not a plain identifier runs `rubric.test` instead | settings file | none: red runs `rubric.test` at the parent | no | `runtime/rubric/red.py::_command` |
| `rubric.junit` | Where `rubric.test` writes its report: a file, a folder or a glob, relative to the repository root; reports there are deleted before each run | settings file | none: the suite still gates on its exit code, and the removed-test check is not measured | no | `runtime/rubric/junit.py::read` |
| `rubric.testShuffled` | The suite command in random order, with `{seed}` where the seed goes; run once in a throwaway worktree at HEAD with the seed recorded, shown and never gating. For pytest, the opt-in `pytest-random-order` plugin run through `uv run --with`, so the owner's suite keeps its order | settings file | none: not measured, with the shuffle flag for the project's runner, or a note that cargo nextest, NUnit and xUnit have none | no | `runtime/rubric/shuffle.py::check` |
| `rubric.coverageCommand` | The shell command that runs the suite with coverage, run by rubric in a throwaway worktree at HEAD and at the merge base, once per commit: both coverage checks read that run, and diff-cover reads the report it saved. When it also writes the reports `rubric.junit` names, the suite, removed-test and red checks read their cases at head and the base from it too. The run is kept on disk like `rubric.test`'s. Both runs read the merge base's coverage.py settings, never the branch's: the first of `.coveragerc`, `setup.cfg` `[coverage:…]`, `tox.ini` `[coverage:…]` or `pyproject.toml` `[tool.coverage…]` the base holds, turned into `.coveragerc` form (empty when the base has none), is written into the worktree as `.coveragerc`, which coverage.py reads before the other files whatever runner wraps the command (tox passes no `COVERAGE_RCFILE` on), and named by `COVERAGE_RCFILE` through a copy outside the repository. A folder the branch puts at `.coveragerc` fails both coverage checks (`runtime/rubric/coverage.py::RC_BLOCKED`); a symlink there is replaced with the base's settings (`runtime/rubric/gitutil.py::put`). The overall check fails when the rate at head is below the base's and the head report also counts more uncovered lines than the base's (Cobertura's `lines-valid` less `lines-covered`, lcov's `LF` less `LH`), so deleting covered code passes (`runtime/rubric/coverage.py::overall_check`, `::uncovered`) | settings file | none: both coverage checks are not measured | no | `runtime/rubric/coverage.py::measure` |
| `rubric.coverageReport` | The Cobertura XML or lcov file that command writes, relative to the repository root. Its source paths may sit below the root (`--cov=src`); a changed code file with added lines that the report does not match leaves changed-line coverage not measured, naming that file, even when the report matches the other changed files. A tool config file no suite runs (`*.config.js`, `.mjs`, `.cjs`, `.ts`) is the exception: the record names it as a `left out:` item instead (`runtime/rubric/coverage.py::changed_lines_check`) | settings file | `coverage.xml` | no | `runtime/rubric/coverage.py::rate` |
| `rubric.changedLineCoverage` | The percentage of changed lines diff-cover must find covered | settings file | 80 | no | `runtime/rubric/coverage.py::changed_lines_check` |
| `rubric.ccn` | The cyclomatic complexity a new function may not exceed (lizard `-C`) | settings file | 15 | no | `runtime/rubric/structure.py::complexity_check` |
| `rubric.minTokens` | The smallest clone jscpd reports (`--min-tokens`); the pilot may move it to 100 | settings file | 50 | no | `runtime/rubric/structure.py::duplication_check` |
| `rubric.apiSchemas` | A list of strings (any other value makes the check not measured, naming the key, and runs no tool): the API schema files to compare, replacing the search for the usual names (`openapi*` and `swagger*` YAML or JSON, each folder with a `buf.yaml`, `*.graphql` and `*.graphqls` that are not client documents (a client document holds an operation or fragment definition and no type system definition; text in descriptions and comments never counts), the files of one folder compared as one schema): a folder or a `buf.yaml` path is a buf module, a `.graphql` file goes to graphql-inspector, any other file to oasdiff. Each listed entry is one schema: a GraphQL glob such as `graph/**/*.graphql` (a git pathspec glob) makes every tracked file it matches one schema, expanded at head and again at the merge base, so the base copy holds every member the base had and a member the branch deleted is compared; a glob that matched files at the base and matches none at head fails as removed. A listed `.graphql` file stands alone. Any other glob (`api/*.yaml`, `graph/**`) is refused: the check is not measured, naming the entry, and runs no tool; list each OpenAPI file or buf module by its path | settings file | none: the search; with nothing found the check is not applicable. The list or the search reads the committed tree at HEAD, never uncommitted files, and is applied to the merge base's tree too, and a schema there that the branch deleted or renamed fails as `<path>: schema removed on the branch` | no | `runtime/rubric/api.py::discover` |
| `rubric.cacheEntries` | The most runs kept under `<git common dir>/rubric/cache/`. A reuse marks a run used; a new run evicts the least recently used past this bound or `rubric.cacheMB`. The same store holds `rubric cached` runs: a verify command written as `rubric cached -- <command...>` replays the kept output and exit code of the same command on the same working-tree code (tracked files as on disk, with the same exclusions), and `--no-cache` runs it again. A run killed by a signal or one that cannot start is not kept | settings file | 200 | no | `runtime/rubric/gitutil.py::_evict`, `runtime/rubric/cli.py::cmd_cached` |
| `rubric.cacheMB` | The most megabytes those kept runs may hold together | settings file | 200 | no | `runtime/rubric/gitutil.py::_evict` |
| `rubric.semgrepConfig` | The semgrep `--config` for the static security checks. A local rule file keeps semgrep off the network | settings file | `p/default`, from the semgrep registry | no | `runtime/rubric/security.py::static_check` |
| `rubric.lint` | The project's own lint, format and type commands, as a list of shell strings (any other value, a single string included, makes the check not measured, naming the key, and runs nothing); each runs in a throwaway worktree at HEAD after the `setup` commands, every one even after a failure | settings file | none: `pre-commit run --from-ref <merge base> --to-ref HEAD` when `.pre-commit-config.yaml` is committed, else not applicable | no | `runtime/rubric/lint.py::lint_check` |
| `rubric.layerRules` | A semgrep rule file of the project's import rules between layers; only violations new since the merge base fail | settings file | none: not applicable | no | `runtime/rubric/lint.py::layers_check` |
| `goal.batchSize` | Tickets per batch, headless or printed by `rubric launch --batch`. A number of 1 or more. A value that reads as a number, such as `"2"`, is accepted and rounded down; a value below 1 or one that is no number is refused, and so is a `--batch-size` below 1 | settings file | 3 | no | `runtime/rubric/batches.py::_batch_size` |
| `goal.permissionMode` | `--permission-mode` of headless sessions and of the command `rubric launch` prints. A string. Any value other than `auto` is passed on, and `rubric launch` and `rubric run-batches` print a `warning:` line on stderr that names it | settings file | `auto` | no | `runtime/rubric/batches.py::claude_args` |
| `goal.allow` | Tools pre-approved in headless sessions and in the command `rubric launch` prints. A list of strings. An empty value of any type (`null`, `false`, `0`, `{}`, `""`, `[]`) reads as an empty list, which drops the default, so no tool is pre-approved; any other value is refused | settings file | `["Skill"]`, so the skills a plan's `Skill:` lines name can load | no | `runtime/rubric/batches.py::_strings` |
| `goal.deny` | Extra denied tools, added to the built-in list. A list of strings. An empty value of any type (`null`, `false`, `0`, `{}`, `""`, `[]`) reads as an empty list; any other value is refused | settings file | empty | no | `runtime/rubric/batches.py::_strings` |
| `goal.extraArgs` | Extra flags for the `claude` call. A list of strings. An entry that is exactly `--` is refused, since it would turn every deny rule after it into prompt text. A list that is not empty is passed on, and `rubric launch` and `rubric run-batches` print a `warning:` line on stderr that shows it | settings file | empty | no | `runtime/rubric/batches.py::claude_args` |
| `text.ticketsDir` | Folder of text tickets a goal session's edit tools may not write: `rubric launch` and `rubric run-batches` pass an `Edit` deny rule for it, resolved against the repository root, and exit 1 naming the key when it is not a folder path or holds one of `( ) * ? [ ]` | settings file | unset (no rule) | no | `runtime/rubric/batches.py::_edit_denies` |
| `status.pullRequests` | Whether `spec-status` asks the code host for pull requests | settings file | on when the code host is GitHub | no | `runtime/rubric/specstatus.py::prs_enabled` |
| `codeHost.type` | Which code host the repository uses | settings file | inferred from the `origin` address | no | `runtime/rubric/specstatus.py::prs_enabled` |

### Environment variables

| Setting | Controls | Source (env / hardcoded) | Default | Required | Read in |
|---|---|---|---|---|---|
| `CLAUDE_SESSION_ID`, `CLAUDE_CODE_SESSION_ID` | The session id recorded on a decision; nothing compares it | env | the `--session` flag first; without either, `unknown` | no | `runtime/rubric/decisions.py::SESSION_ENV` |
| `INDEXNOW_SUBMIT` | Whether a site build submits changed pages to IndexNow | env, set to `1` only by the deploy workflow | off | no | `site/src/components/site-seo/indexnow.mjs` |
| `EXPECT_UPSTREAM`, `RETIRED` | Inputs of `make evidence` | Makefile variables | `0`, a list of retired command names | no | `Makefile`, `scripts/evidence.sh` |
| `EVAL`, `RUN`, `REPO` and the other eval variables | Inputs of the `make eval-*` targets | Makefile variables | empty | per target | `Makefile` |

### Hardcoded configuration

| Setting | Controls | Value lives in |
|---|---|---|
| Site address and base path | Where the site is served | `site/astro.config.mjs` (`site`, `base`) |
| Analytics measurement id, search verification token | The site's Google tags | `site/astro.config.mjs` |
| Repository shown in the header and the site title | Star count and SEO data | `site/src/components/SocialIcons.astro`, `site/src/routeData.ts` |
| endoflife.date address, user agent, 90-day window | The baseline check | `scripts/eol_check.py::API_BASE`, `scripts/eol_check.py::USER_AGENT`, `scripts/eol_check.py::WINDOW_DAYS` |
| Headless deny list | Tools a goal batch may not use; the edit rules for the decision store and `text.ticketsDir` are added beside it | `runtime/rubric/batches.py::DENY`, `runtime/rubric/batches.py::_edit_denies` |
| skill-linter version | The linter CI and `make validate` run | `pyproject.toml` (`runtimePin`), stamped into the files it lists |
| Version and counts | Badges and manifests | `version.json` |
| markdownlint rules | What `rubric check --docs` lints in the changed docs. This repository's file turns off MD013 (line length) and the rules the docs broke wholesale when the check arrived. A project with none of the config files markdownlint-cli2 reads at its root, and no `"markdownlint-cli2"` key in its `package.json`, gets rubric's default instead, passed with `--config`: MD013, MD022, MD032, MD058 and MD060 off, every other rule on (`runtime/rubric/docgate.py::_lint`) | `.markdownlint-cli2.jsonc`, `runtime/rubric/docgate.py::LINT_CONFIGS`, `runtime/rubric/docgate.py::DEFAULT_LINT_CONFIG` |

## Secrets

No secret is stored in the repository and no code reads one. CI uses two repository secrets by name in `.github/workflows/handbook-update.yml` (`HANDBOOK_APP_PRIVATE_KEY`, `ORG_APP_PRIVATE_KEY`) and the per-run `GITHUB_TOKEN`. The ids hardcoded for the site are public values.

## Build / deploy profiles

| Profile | Selected by | Differences | Notes |
|---|---|---|---|
| Runtime archive | `make rubric` | Packs `runtime/rubric/` into `plugin/runtime/rubric.pyz` | Committed; `make rubric-check` verifies it |
| Site, local or pull request | `make site-build`, `.github/workflows/docs-site.yml` | Sync, lint and build; nothing is published | Node 24 in CI |
| Site, deploy | `.github/workflows/docs-deploy.yml` | Same build with `INDEXNOW_SUBMIT=1`, then publish to GitHub Pages | The only build that calls IndexNow |
| Release | pushing a version tag, `.github/workflows/release.yml` | Runs the validate workflow, then publishes a GitHub release from the changelog entry | The plugin itself ships from `main` |

## Library security settings

No auth, admin or API library is installed. rubric and the scripts use the Python standard library only, which `scripts/tests/test_intake_owasp.py` pins. The site is static. This section has no rows.

## Security settings: test versus deployed

Not applicable in the usual sense: no settings module exists and nothing serves requests. Two differences between a test run and real use are worth knowing.

| Setting | Test value | Deployed value | Differs | Effect on tests |
|---|---|---|---|---|
| Runtime under test | `runtime/` source, imported by pytest | `plugin/runtime/rubric.pyz`, run by `uv` | yes | Most unit tests import the source. `make rubric-check` proves the archive holds the same files as the source, and `scripts/test-plugin-tree.sh` runs it |
| Headless deny list | The patterns are matched against sample commands by a matcher inside `runtime/tests/test_guard_batches.py` | Enforced by Claude Code's own matcher | yes | No test starts a real `claude` session, so the patterns are proven against the test's matcher only; the source marks the list provisional |

## Scripts

| Script | Command | Purpose |
|---|---|---|
| Test everything | `make test` | Archive check, both pytest suites, twelve shell suites |
| Runtime tests | `make rubric-test` | Install rubric's pinned analysis tools (`make rubric-tools`), then pytest over `runtime/tests` with those tools first on the PATH, in parallel workers (pytest-xdist, `-n auto`) |
| rubric's analysis tools | `make rubric-tools` | Run `scripts/install-rubric-tools.sh` into `$RUBRIC_TOOLS` (default `~/.cache/rubric-tools`); downloads each pinned version once, needs `curl`, `tar`, `sha256sum` or `shasum`, `uv` and `npm` |
| Script tests | `make scripts-test` | pytest over `scripts/tests` on Python 3.11 |
| Build the archive | `make rubric` | Rebuild `plugin/runtime/rubric.pyz` |
| Validate | `make validate` | `skill-linter release` and `skill-linter stamp --check` |
| Lint | `make lint` | ruff, pyright and prettier |
| Format | `make format` | ruff and prettier, writing |
| Site | `make site-dev`, `make site-build` | Sync and serve, or build |
| Working copy as the installed plugin | `make dev-link`, `make dev-unlink` | Swap the plugin cache for a link to `plugin/` |
| Evals | `make eval-intake` and eight more `eval-*` targets | Score a finished run |
| Evidence | `make evidence` | Check which commands load from `plugin/` |

## Local dev setup

1. Install `uv`, Python 3.11 or newer, and Node (CI uses 24 for the site).
2. No configuration or secret is needed.
3. Run `make test`. It needs `uv` to fetch pytest on first use.
4. For the site: `npm ci` in `site/`, then `make site-dev`.
5. For lint: `ruff`, `pyright` and the site's dev dependencies must be installed; `pre-commit install` runs them on commit.

## Gotchas for implementers

- The pre-commit hook pins the prettier version `site/package-lock.json` resolves. `scripts/test-prettier-pin.sh` fails when the two differ, so a bump of the site's prettier needs the hook bumped with it.
- `validate.yml` sets up Node 22 and the two site workflows Node 24.
- ruff reads `scripts/` and `runtime/` (`ruff.toml`), and pyright `scripts/` only, so `runtime/` is linted but not type-checked.
- The defaults are split between `DEFAULTS` and the call sites. A new setting with a default belongs in `DEFAULTS`; seven workflow keys and every `rubric.*` key are not there.
- The versions of the shared site packages come from the handbook; the owner's `CLAUDE.md` says not to bump them here.

## Accuracy audit

- 2026-11-28, corrected by `intake:testing-owasp`: the scripts are not standard library only; `scripts/migrate-frontmatter.py` imports PyYAML. A test now pins the import sets (`scripts/tests/test_intake_owasp.py`).
- 2026-12-06, ticket 513: that script was removed, so the scripts are standard library only again. The same test now pins an empty set of third-party imports.
- 2026-11-28, at c480ed4. The guard's setting names were collected by searching `runtime/ticket_guard/` for calls to `settings.get` (15 keys) and compared with `runtime/rubric/settings.py::DEFAULTS` (6 of them have a default there). Environment variables were collected by searching `runtime/`, `site/src/`, the hooks file v0.6.0 removed and the workflows. Each script row was checked against a target in `Makefile`. The profile rows were checked against the workflow files. No secret value appears in this doc. `uv`, the `python` and `python3` commands and Node were not re-installed to test the local setup steps; `make test` ran in this session as written. Findings raised: F-011.
- 2026-12-03, at a5d98bc, after the merge with `main`. A partial pass: only the statements that the fixes for the intake findings changed were rewritten (the session variables' source, the archive check, the count of shell suites and the prettier pin), each checked against the code or test named. The rest of the doc was not re-verified, so `verified:` still names the earlier commit.
- 2026-12-07, at 606a0ea, ticket 512. A full pass by a read-only agent, whose report was checked against the code before each edit. Every settings key was compared with `runtime/rubric/settings.py::DEFAULTS` and the `settings.get` calls (all 15 documented keys are read and no other), and every citation was resolved. Six statements changed: this repository now has a settings file, a file that does not parse raises CorruptGuardFile, `verify` has no fallback with `guard rerun --spec`, the session variables are also recorded on a marker start and compared by two more refusals, the hook line runs on Bash calls, on stop and after compaction, and there are ten `eval-*` targets. Not checked: the prettier pin, and the local setup steps, which need a fresh machine.
- 2026-12-12, spec guard-removal, on the working tree after 3771aa3. A partial pass over the settings the guard removal changed. The keys rubric reads were collected again by searching `runtime/rubric/` for `settings.get` and `_strings` calls and compared with `runtime/rubric/settings.py::DEFAULTS`: the three dropped `guard.*` rows went, `guard.testPatterns` became `rubric.testPatterns` (read by `runtime/rubric/files.py::gate_patterns`), `verify` is read by no runtime code, `text.ticketsDir` now feeds `runtime/rubric/batches.py::_edit_denies`, and the `goal.*` rows cite `runtime/rubric/batches.py`. The two hook variables and the hook shell line went with `plugin/hooks/`. The suite count (twelve) and the eval targets (nine) were counted in `Makefile`. The `rubric.*` rows other than `rubric.testPatterns` were not re-checked.
- 2026-12-18, on `release/v0.6.2-prep`. A partial pass for the removal of the `guard` shim: the `rubric.testPatterns` row and the read-at-HEAD sentence were read against `runtime/rubric/files.py::gate_patterns`, which no longer reads `guard.testPatterns`, and the archive and test rows against `Makefile`. Nothing else was re-checked.
- 2026-12-18, on `release/v0.6.2-prep`. The `rubric.coverageCommand` row gained what the overall check compares, read against `runtime/rubric/coverage.py::overall_check` and `runtime/rubric/coverage.py::uncovered`. Nothing else was re-checked.
- 2026-12-18, at 87782b6. A rerun for `rubric docs-drift`, which reported hand edits since 606a0ea. Every settings key was collected again from the `settings.get`, `settings.strings` and `_strings` calls under `runtime/rubric/` and compared with `runtime/rubric/settings.py::DEFAULTS`: the sixteen `rubric.*` keys and the seven undefaulted workflow keys match. `rubric.testPatterns` was read against `runtime/rubric/files.py::gate_patterns`, which reads no `guard.testPatterns`; the hand edits for the shim removal and the overall-coverage rule were kept. Corrected: the markdownlint row now gives rubric's default config for a project without one; the library row no longer names the removed shim, and says the scripts import the standard library only, since `scripts/migrate-frontmatter.py` is gone (the 2026-11-28 entry predates that); the `VERSION` gotcha went, since `Makefile` now uses `python3`; the lint gotcha now says ruff reads `runtime/` too. The suite count (twelve), the `eval-*` targets (nine), the Node versions and the two secret names were checked in `Makefile` and `.github/workflows/`. Not checked: the prettier pin, and the local setup steps, which need a fresh machine. No secret value appears in this doc. Findings raised: none.
