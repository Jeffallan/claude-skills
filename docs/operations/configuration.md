---
command: intake:document-config
verified: 606a0ea
sources: [runtime/ticket_guard/settings.py, Makefile, pyproject.toml, version.json, site/astro.config.mjs, site/package.json, .pre-commit-config.yaml, .github/workflows/*.yml, plugin/hooks/hooks.json]
related: [architecture/external-integrations.md, security/security.md, architecture/file-tree.md, system-description.md]
---
# Configuration

How the repository is configured, built, tested and released. There is one environment: nothing is deployed except the static docs site and the plugin folder itself, and neither has a staging copy.

**Sources of truth (read these if this doc and the code disagree):**
- `Makefile`: every build, test, lint and eval command
- `pyproject.toml`: the `skill-linter` rules and the stamp patterns
- `version.json`: the version and the stamped counts
- `runtime/ticket_guard/settings.py::DEFAULTS`: the guard's settings and their defaults
- `site/astro.config.mjs` and `site/package.json`: the docs site
- `.github/workflows/`: what CI runs and when

> The release steps and the stamping rules are in the owner's `CLAUDE.md` ("Release Checklist"). What each outside service is used for is in [external-integrations.md](../architecture/external-integrations.md).

## Environment model

| Concern | How environment is determined | File |
|---|---|---|
| Plugin | No environments. Marketplace users get what `main` holds | `.claude-plugin/marketplace.json` |
| Docs site | One target, GitHub Pages. The deploy build differs from every other build in one variable, `INDEXNOW_SUBMIT` | `.github/workflows/docs-deploy.yml` |
| Guard | Runs in whatever repository it is called from; settings come from that repository's `.claude/workflow-config.json` | `runtime/ticket_guard/settings.py::load` |
| Scripts | No environment switch | `scripts/` |

> Not defaulted in code: the guard's `verify`, `setup`, `docsRoot`, `goal.deny`, `goal.extraArgs`, `text.ticketsDir`, `guard.testPatterns`, `status.pullRequests` and `codeHost.type` have no entry in `DEFAULTS`; each caller supplies its own fallback, listed below.

## Settings

### The guard's settings file (`.claude/workflow-config.json` in the user's repository)

A missing file or key falls back to the default. A file that is not JSON raises a CorruptGuardFile, a GuardError the hooks fail safe on. A dotted key is read as nested objects (`runtime/ticket_guard/settings.py::get`). This repository has one: it sets `tracker`, `specsRoot`, `github.repo`, `codeHost.type`, `verify`, `goal.extraArgs` and `guard.testPatterns`.

| Setting | Controls | Source (env / hardcoded) | Default | Required | Read in |
|---|---|---|---|---|---|
| `specsRoot` | Folder that holds specs | settings file | `docs/specs` | no | `runtime/ticket_guard/settings.py::spec_dir` |
| `docsRoot` | Folder the docs commands read | settings file | `docs` | no | `runtime/ticket_guard/docs.py::root` |
| `guard.markerWarnHours` | Marker age that prints a warning | settings file | 24 | no | `runtime/ticket_guard/marker.py::age_warning` |
| `guard.greenFailLimit` | Stop blocks per ticket in goal mode | settings file | 3 | no | `runtime/ticket_guard/hooks.py::stop` |
| `guard.verifyWarnSeconds` | Total seconds of the `verify` commands above which `guard rerun` prints a warning; it never fails the run | settings file | 90 | no | `runtime/ticket_guard/cli.py::cmd_rerun` |
| `guard.testPatterns` | Glob patterns that mark a test file, replacing the built-in convention. It must be a list of non-empty strings; a missing key or an empty list means the built-in convention, and any other value is refused. For a ticket, the list is read once, at `guard marker start`, and kept in the marker (`runtime/ticket_guard/marker.py::start`). `guard plan-check` and `guard test-files` read the working tree's list each time they run. RED, the refactor stand-in and the tamper scan use the marker's list (`runtime/ticket_guard/files.py::ticket_patterns`), so a change made during a ticket is not used by that ticket and raises a `patterns-changed` flag. `guard test-files --set` writes it, the one key the guard writes | settings file | none (built-in folders and names) | no | `runtime/ticket_guard/files.py::test_matcher`, `runtime/ticket_guard/files.py::test_patterns`, `runtime/ticket_guard/settings.py::write` |
| `verify` | Shell commands the clean rerun runs | settings file | none (the last GREEN command; with `--spec`, an error) | no | `runtime/ticket_guard/boundary.py::rerun` |
| `setup` | Shell commands run first in the clean worktree | settings file | empty | no | `runtime/ticket_guard/boundary.py::_setup_commands` |
| `goal.batchSize` | Tickets per batch, headless or printed by `guard launch --batch`. A number of 1 or more. A value that reads as a number, such as `"2"`, is accepted and rounded down; a value below 1 or one that is no number is refused, and so is a `--batch-size` below 1 | settings file | 3 | no | `runtime/ticket_guard/batches.py::_batch_size` |
| `goal.permissionMode` | `--permission-mode` of headless sessions and of the command `guard launch` prints. A string. Any value other than `auto` is passed on, and `guard launch` and `guard run-batches` print a `warning:` line on stderr that names it | settings file | `auto` | no | `runtime/ticket_guard/batches.py::claude_args` |
| `goal.allow` | Tools pre-approved in headless sessions and in the command `guard launch` prints. A list of strings. An empty value of any type (`null`, `false`, `0`, `{}`, `""`, `[]`) reads as an empty list, which drops the default, so no tool is pre-approved; any other value is refused | settings file | the ticket-guard skill | no | `runtime/ticket_guard/batches.py::_strings` |
| `goal.deny` | Extra denied tools, added to the built-in list. A list of strings. An empty value of any type (`null`, `false`, `0`, `{}`, `""`, `[]`) reads as an empty list; any other value is refused | settings file | empty | no | `runtime/ticket_guard/batches.py::_strings` |
| `goal.extraArgs` | Extra flags for the `claude` call. A list of strings. An entry that is exactly `--` is refused, since it would turn every deny rule after it into prompt text. A list that is not empty is passed on, and `guard launch` and `guard run-batches` print a `warning:` line on stderr that shows it | settings file | empty | no | `runtime/ticket_guard/batches.py::claude_args` |
| `text.ticketsDir` | Folder of text tickets that goal mode may not edit | settings file | unset (no check) | no | `runtime/ticket_guard/hooks.py::pre_tool_use` |
| `status.pullRequests` | Whether `spec-status` asks the code host for pull requests | settings file | on when the code host is GitHub | no | `runtime/ticket_guard/specstatus.py::prs_enabled` |
| `codeHost.type` | Which code host the repository uses | settings file | inferred from the `origin` address | no | `runtime/ticket_guard/specstatus.py::prs_enabled` |

### Environment variables

| Setting | Controls | Source (env / hardcoded) | Default | Required | Read in |
|---|---|---|---|---|---|
| `CLAUDE_PROJECT_DIR` | The repository a hook acts on | env, set by Claude Code | the payload's `cwd`, then the working directory | no | `runtime/ticket_guard/hooks.py::project_dir` |
| `CLAUDE_PLUGIN_ROOT` | Where the hooks find `guard.pyz` | env, set by Claude Code | none | yes, for hooks | `plugin/hooks/hooks.json` |
| `CLAUDE_SESSION_ID`, `CLAUDE_CODE_SESSION_ID` | The session id recorded on a decision and on a marker start or resume, and compared by the refusals of owner decisions, of a resume as attended and of `guard marker clear` in a goal session | env | the `--session` flag first; without either, the marker's session, then `unknown` | no | `runtime/ticket_guard/marker.py::SESSION_ENV` |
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
| Headless deny list | Tools a goal batch may not use | `runtime/ticket_guard/batches.py::DENY` |
| skill-linter version | The linter CI and `make validate` run | `pyproject.toml` (`runtimePin`), stamped into the files it lists |
| Version and counts | Badges and manifests | `version.json` |

## Secrets

No secret is stored in the repository and no code reads one. CI uses two repository secrets by name in `.github/workflows/handbook-update.yml` (`HANDBOOK_APP_PRIVATE_KEY`, `ORG_APP_PRIVATE_KEY`) and the per-run `GITHUB_TOKEN`. The ids hardcoded for the site are public values.

## Build / deploy profiles

| Profile | Selected by | Differences | Notes |
|---|---|---|---|
| Guard archive | `make guard` | Packs `runtime/` into `plugin/runtime/guard.pyz` | Committed; `make guard-check` verifies it |
| Site, local or pull request | `make site-build`, `.github/workflows/docs-site.yml` | Sync, lint and build; nothing is published | Node 24 in CI |
| Site, deploy | `.github/workflows/docs-deploy.yml` | Same build with `INDEXNOW_SUBMIT=1`, then publish to GitHub Pages | The only build that calls IndexNow |
| Release | pushing a version tag, `.github/workflows/release.yml` | Runs the validate workflow, then publishes a GitHub release from the changelog entry | The plugin itself ships from `main` |

## Library security settings

No auth, admin or API library is installed. The guard and the scripts use the Python standard library only. The site is static. This section has no rows.

## Security settings: test versus deployed

Not applicable in the usual sense: no settings module exists and nothing serves requests. Two differences between a test run and real use are worth knowing.

| Setting | Test value | Deployed value | Differs | Effect on tests |
|---|---|---|---|---|
| Guard under test | `runtime/` source, imported by pytest | `plugin/runtime/guard.pyz`, run by `uv` | yes | The unit tests never run the archive. `make guard-check` proves the archive holds the same files as the source, and `scripts/test-plugin-tree.sh` runs it |
| Headless deny list | The patterns are matched against sample commands by a matcher inside `runtime/tests/test_guard_batches.py` | Enforced by Claude Code's own matcher | yes | No test starts a real `claude` session, so the patterns are proven against the test's matcher only; the source marks the list provisional |
| Hook shell line (`uv` lookup, marker test) | Run by `scripts/test-plugin-tree.sh` with and without `uv` on the PATH | Run by Claude Code on every edit and Bash call, on stop and after compaction | no | none |

## Scripts

| Script | Command | Purpose |
|---|---|---|
| Test everything | `make test` | Archive check, both pytest suites, thirteen shell suites |
| Guard tests | `make guard-test` | pytest over `runtime/tests` |
| Script tests | `make scripts-test` | pytest over `scripts/tests` on Python 3.11 |
| Build the guard | `make guard` | Rebuild `plugin/runtime/guard.pyz` |
| Validate | `make validate` | `skill-linter release` and `skill-linter stamp --check` |
| Lint | `make lint` | ruff, pyright and prettier |
| Format | `make format` | ruff and prettier, writing |
| Site | `make site-dev`, `make site-build` | Sync and serve, or build |
| Working copy as the installed plugin | `make dev-link`, `make dev-unlink` | Swap the plugin cache for a link to `plugin/` |
| Evals | `make eval-intake` and nine more `eval-*` targets | Score a finished run |
| Evidence | `make evidence` | Check which commands load from `plugin/` |

## Local dev setup

1. Install `uv`, Python 3.11 or newer, and Node (CI uses 24 for the site).
2. No configuration or secret is needed.
3. Run `make test`. It needs `uv` to fetch pytest on first use.
4. For the site: `npm ci` in `site/`, then `make site-dev`.
5. For lint: `ruff`, `pyright` and the site's dev dependencies must be installed; `pre-commit install` runs them on commit.

## Gotchas for implementers

- `Makefile` computes `VERSION` with `python`, and every other target uses `python3`. On a machine with no `python` command the version is empty and only `dev-link` and `dev-unlink` are affected.
- The pre-commit hook pins the prettier version `site/package-lock.json` resolves. `scripts/test-prettier-pin.sh` fails when the two differ, so a bump of the site's prettier needs the hook bumped with it.
- `validate.yml` sets up Node 22 and the two site workflows Node 24.
- ruff and pyright read `scripts/` only. `runtime/` is not linted or type-checked by any configured tool.
- The guard's defaults are split between `DEFAULTS` and the call sites. A new setting with a default belongs in `DEFAULTS`; nine existing ones are not there.
- The versions of the shared site packages come from the handbook; the owner's `CLAUDE.md` says not to bump them here.

## Accuracy audit

- 2026-11-28, corrected by `intake:testing-owasp`: the scripts are not standard library only; `scripts/migrate-frontmatter.py` imports PyYAML. A test now pins the import sets (`scripts/tests/test_intake_owasp.py`).
- 2026-12-06, ticket 513: that script was removed, so the scripts are standard library only again. The same test now pins an empty set of third-party imports.
- 2026-11-28, at c480ed4. The guard's setting names were collected by searching `runtime/ticket_guard/` for calls to `settings.get` (15 keys) and compared with `runtime/ticket_guard/settings.py::DEFAULTS` (6 of them have a default there). Environment variables were collected by searching `runtime/`, `site/src/`, `plugin/hooks/hooks.json` and the workflows. Each script row was checked against a target in `Makefile`. The profile rows were checked against the workflow files. No secret value appears in this doc. `uv`, the `python` and `python3` commands and Node were not re-installed to test the local setup steps; `make test` ran in this session as written. Findings raised: F-011.
- 2026-12-03, at a5d98bc, after the merge with `main`. A partial pass: only the statements that the fixes for the intake findings changed were rewritten (the session variables' source, the archive check, the count of shell suites and the prettier pin), each checked against the code or test named. The rest of the doc was not re-verified, so `verified:` still names the earlier commit.
- 2026-12-07, at 606a0ea, ticket 512. A full pass by a read-only agent, whose report was checked against the code before each edit. Every settings key was compared with `runtime/ticket_guard/settings.py::DEFAULTS` and the `settings.get` calls (all 15 documented keys are read and no other), and every citation was resolved. Six statements changed: this repository now has a settings file, a file that does not parse raises CorruptGuardFile, `verify` has no fallback with `guard rerun --spec`, the session variables are also recorded on a marker start and compared by two more refusals, the hook line runs on Bash calls, on stop and after compaction, and there are ten `eval-*` targets. Not checked: the prettier pin, and the local setup steps, which need a fresh machine.
