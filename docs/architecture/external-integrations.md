---
command: intake:document-integrations
verified: 577c67f4
sources: [scripts/eol_check.py, site/astro.config.mjs, site/src/components/SocialIcons.astro, site/package.json, .github/workflows/*.yml, runtime/rubric/batches.py, runtime/rubric/metrics.py, runtime/rubric/tracker.py, runtime/rubric/actions.py, scripts/install-rubric-tools.sh]
related: [security/security.md, operations/configuration.md, operations/analytics-events.md, system-description.md]
---
# External Integrations

What this repository's own code talks to, on three sides: the published docs site (in the visitor's browser), CI, and the rubric runtime on a user's machine. The trackers and code hosts a plugin user connects through the workflow commands are described for users in the owner's `docs/TRACKER_SETUP.md`. The commands change tickets through the user's own tools. The one tracker call in this repository's code is the read behind `rubric tickets --json` (`runtime/rubric/tracker.py::read`), which reads GitHub, Jira, Linear or a text tracker and writes nothing.

**Sources of truth (read these if this doc and the code disagree):**
- `site/astro.config.mjs` holds the tags and scripts every site page loads
- `site/src/components/SocialIcons.astro` holds the one browser call this site's own code makes
- `scripts/eol_check.py::fetch_releases` is the endoflife.date call
- `runtime/rubric/tracker.py::_post_json` is rubric's only HTTP call, and `runtime/rubric/tracker.py::READERS` maps each `tracker` setting to the reader `rubric tickets` runs
- `.github/workflows/` holds what CI calls and the names of the secrets it reads
- `runtime/rubric/batches.py::run_batches` and `runtime/rubric/metrics.py::TOOLS` hold the programs rubric starts for the workflow commands

## Topology

```mermaid
flowchart TB
  subgraph browser[Visitor's browser on the docs site]
    page[Site page]
  end
  subgraph ci[GitHub Actions]
    eol[baseline-eol.yml]
    deploy[docs-deploy.yml]
    release[release.yml]
    handbook[handbook-update.yml]
  end
  subgraph local[User's machine]
    rubric[rubric.pyz]
  end
  page --> ga[Google Analytics]
  page --> ghapi[GitHub REST API: star count]
  page --> formspree[Formspree: contact form]
  eol --> eoldate[endoflife.date API]
  eol --> issues[GitHub Issues]
  deploy --> pages[GitHub Pages]
  deploy --> indexnow[IndexNow]
  release --> releases[GitHub Releases]
  handbook --> hb[Private handbook repository]
  rubric --> gitcli[git]
  rubric --> claude[claude CLI]
  rubric --> ghcli[gh CLI: pull request status, issue listings]
  rubric --> tools[jscpd, knip, vulture, lizard]
  rubric --> jiraapi[Jira Cloud REST API]
  rubric --> linearapi[Linear GraphQL API]
  rubric --> textcli[tiki, backlog]
```

Every edge is a direct call. One thing calls in: the handbook's publish workflow starts `.github/workflows/handbook-update.yml` with a `repository_dispatch` event. The repository has no other webhook or event handler.

## Integration summary

| Integration | SDK / package | Side | Configured in | Credentials live in |
|---|---|---|---|---|
| Google Analytics | gtag script tag, no package | browser | `site/astro.config.mjs` | none (a public measurement id) |
| Google Search Console | verification meta tag | browser | `site/astro.config.mjs` | none |
| GitHub REST API | `fetch`, no package | browser | `site/src/components/SocialIcons.astro` | none (unauthenticated) |
| Formspree | form `action` and `fetch` | browser | `site/src/components/site-contact/ContactForm.astro` (handbook piece) | none (a public form id) |
| IndexNow | `@jdevalk/astro-seo-graph` ^2.2.0 | build (deploy only) | `site/src/components/site-seo/indexnow.mjs` (handbook piece) | none (the key is public by design) |
| endoflife.date | `urllib`, no package | CI, weekly | `scripts/eol_check.py::API_BASE` | none |
| GitHub Issues, Releases, Pages | `gh` CLI and pinned actions | CI | `.github/workflows/baseline-eol.yml`, `release.yml`, `docs-deploy.yml` | the workflow's `GITHUB_TOKEN` |
| Private handbook | Copier, `actions/create-github-app-token` | CI, weekly and on the handbook's dispatch | `.github/workflows/handbook-update.yml`, `.copier-answers.yml` | repository secrets `HANDBOOK_APP_PRIVATE_KEY` and `ORG_APP_PRIVATE_KEY` |
| skill-linter | PyPI package pinned at 0.5.1 | CI and maintainer | `Makefile`, `.github/workflows/validate.yml`, `pyproject.toml` | none |
| git | subprocess | user's machine | `runtime/rubric/gitutil.py::git` | the user's own git setup |
| claude CLI | subprocess | user's machine | `runtime/rubric/batches.py::_claude` | the user's own Claude Code login |
| GitHub CLI | subprocess (`gh pr list`; `gh api` REST GET listings for `rubric tickets`) | user's machine | `runtime/rubric/specstatus.py::gh_pr`, `runtime/rubric/tracker.py::_gh` | the user's own `gh` login |
| Jira Cloud REST API | `urllib`, no package | user's machine | `runtime/rubric/tracker.py::jira` | environment variables `JIRA_EMAIL` and `JIRA_API_TOKEN` |
| Linear GraphQL API | `urllib`, no package | user's machine | `runtime/rubric/tracker.py::linear`, `runtime/rubric/tracker.py::LINEAR_ORIGIN` | environment variable `LINEAR_API_KEY` |
| tiki, Backlog.md | subprocess | user's machine | `runtime/rubric/tracker.py::_tiki`, `runtime/rubric/tracker.py::_backlog` | none (local ticket files) |
| Metric tools | subprocess, found with `shutil.which` | user's machine | `runtime/rubric/metrics.py::TOOLS` | none |
| rubric's analysis tools | subprocess: on PATH, else the pinned package `uvx --offline` or `npx --no` already holds; never written to a project manifest | user's machine | `runtime/rubric/result.py::lookup` | none |
| rubric's analysis tools, for its tests | release downloads (`curl`), `uv tool install` and `npm install`, each at the pinned version | CI and maintainer | `scripts/install-rubric-tools.sh`, `Makefile` (`rubric-tools`), `.github/workflows/validate.yml` | none |

## Google Analytics and Search Console

**What it is.** Page analytics for the docs site and a site-ownership tag. The analytics doc written by `intake:document-analytics` covers what is sent.
**Where it is configured.** Two `head` entries in `site/astro.config.mjs` load the gtag script and call `gtag('config', ...)`. A third entry is the `google-site-verification` meta tag.
**Integration points.** Every page Starlight renders. The site's own code calls `gtag` nowhere else.
**Credentials / setup.** A measurement id and a verification token in the config file. Both are public values that appear in every served page.

## Mermaid

Not an outside service since #417. The library is a site dependency at an exact version in `site/package.json`. The build bundles it from `site/src/scripts/mermaid.ts`, and a page loads it only when it holds a diagram. Until then each page imported it from jsDelivr.

## GitHub REST API (star count)

**What it is.** The header shows the repository's star count.
**Where it is configured.** An inline script in `site/src/components/SocialIcons.astro` fetches the repository's public record with no token.
**Integration points.** It reads `stargazers_count` and writes it into `#star-count`. On any error the count stays empty; the `catch` is silent.
**Credentials / setup.** None. Unauthenticated calls share GitHub's per-address rate limit.

## Formspree and IndexNow (handbook pieces)

**What they are.** The contact form posts to Formspree. The deploy build tells IndexNow which pages changed.
**Where they are configured.** `site/src/components/site-contact/ContactForm.astro` and `site/src/components/site-seo/indexnow.mjs`. Both files are delivered by the handbook and are not edited in this repository.
**Integration points.** `site/astro.config.mjs` passes the IndexNow options to the `seoGraph` integration. They are undefined unless the build runs with `INDEXNOW_SUBMIT` set to `1`, which only `.github/workflows/docs-deploy.yml` does.
**Credentials / setup.** A public form id and a public IndexNow key, both in the files.

## endoflife.date

**What it is.** The weekly check that the product versions skills name as baselines are still supported.
**Where it is configured.** `scripts/eol_check.py::API_BASE` and `scripts/eol_check.py::USER_AGENT`; the product-to-slug map is `scripts/eol_slugs.json`.
**Integration points.** `scripts/eol_check.py::fetch_releases` makes one GET per product with a 30 second timeout and retries once after a 429. `.github/workflows/baseline-eol.yml` runs it on Mondays and on manual dispatch.
**Credentials / setup.** None.
**Failure mode.** A product whose fetch fails is reported "not checked" and the run goes on. A release with a malformed end-of-support date is reported "not checked" too.

## GitHub from CI

**What it is.** CI opens, edits and closes one tracking issue for the baseline check, publishes a release when a version tag is pushed, and deploys the site to GitHub Pages.
**Where it is configured.** `.github/workflows/baseline-eol.yml` (the `gh issue` commands), `.github/workflows/release.yml`, `.github/workflows/docs-deploy.yml`. Each workflow declares its own `permissions:` block.
**Credentials / setup.** The token GitHub gives each workflow run. `handbook-update.yml` also mints GitHub App tokens from two repository secrets to read the private handbook and open its update pull request.

## Trackers `rubric tickets` reads

**What it is.** `rubric tickets --json` prints a read-only tickets.v1 snapshot of the configured tracker's open tickets and spec groups (`runtime/rubric/tracker.py::read`, `runtime/rubric/tracker.py::snapshot`). The `tracker` setting picks the reader from `runtime/rubric/tracker.py::READERS`. `github-issues` and `github-projects` both go to `runtime/rubric/tracker.py::github`, so a Projects tracker is read through its repository's issues. `jira`, `linear` and `text` each have their own reader. No reader writes to the tracker. `rubric next --json --tickets <file>` reads a snapshot file that this command wrote and makes no tracker call of its own (`runtime/rubric/actions.py::build`). The settings each reader needs are in [configuration.md](../operations/configuration.md).

**GitHub.** `runtime/rubric/tracker.py::github` runs two paginated REST GET listings through `gh api --paginate` (`runtime/rubric/tracker.py::_gh_issues`): `repos/<owner>/<repo>/issues?labels=spec&state=all` for the groups and `repos/<owner>/<repo>/issues?state=open` for the tickets, 100 per page, with pull requests dropped by a `--jq` filter. A ticket's group is the issue its `parent_issue_url` names, when that parent carries the `spec` label. The repository is `github.repo`, else `owner/repo` from the `origin` remote (`runtime/rubric/tracker.py::github_repo`). Credentials are the user's own `gh` login; rubric passes none.

**Jira Cloud.** `runtime/rubric/tracker.py::jira` sends `POST /rest/api/3/search/jql` (`runtime/rubric/tracker.py::_jira_search`), first for the project's Epics, which become the groups, then for its open issues that are neither Epics nor subtasks, narrowed by `jira.repoScope` to a component or a label. Pages follow `nextPageToken`. JQL values are quoted by `runtime/rubric/tracker.py::jql_quote`, and `jira.site` must be a bare https host (`runtime/rubric/tracker.py::jira_origin`). Auth is HTTP Basic built from `JIRA_EMAIL` and `JIRA_API_TOKEN` in the environment (`runtime/rubric/tracker.py::_env`).

**Linear.** `runtime/rubric/tracker.py::linear` posts GraphQL to `https://api.linear.app/graphql` (`runtime/rubric/tracker.py::LINEAR_ORIGIN`, `runtime/rubric/tracker.py::_linear`). The team's projects become the groups. Its issues in any state other than completed, canceled or duplicate become the tickets, filtered by the `linear.repoScope` label when one is set. The query text is constant, and the team, label and cursor travel as GraphQL variables (`runtime/rubric/tracker.py::LINEAR_ISSUES`). The `Authorization` header carries the value of `LINEAR_API_KEY` with no scheme prefix.

**Text tracker.** `runtime/rubric/tracker.py::text` reads through the tool named by the first word of `text.instructions`, `tiki` or `backlog`, and refuses any other. `runtime/rubric/tracker.py::_tiki` runs `tiki exec --format json` with a fixed select in the `text.ticketsDir` folder. `runtime/rubric/tracker.py::_backlog` runs `backlog task list --json` at the repository root, then `backlog task view <id> --json` for each open task. A ticket's `updated` is its file's last commit date, never its mtime, and an uncommitted ticket file is refused (`runtime/rubric/tracker.py::_committed`). Both tools run as argv with a 60 second timeout (`runtime/rubric/tracker.py::_cli`).

**Failure mode.** Every HTTPS call goes through `runtime/rubric/tracker.py::_post_json`: TLS with the default context, a 30 second timeout, no redirect followed (`runtime/rubric/tracker.py::_NoRedirect`), and any reply over 10 MiB refused. A failure raises a GuardError (exit 1) that names the endpoint path and the HTTP code or exception type, never a header. For Jira it adds at most 200 characters of the reply's `errorMessages`, and a Linear GraphQL error is reported with at most 200 characters of its first message. A snapshot over 200 pages, or over 20,000 GitHub issues, is refused (`runtime/rubric/tracker.py::MAX_PAGES`, `runtime/rubric/tracker.py::MAX_NODES`). `gh` gets 120 seconds, and a missing `gh` is a GuardError (`runtime/rubric/tracker.py::_gh`). A missing setting or credential is a BadInput (exit 2) that names the key or variable, never its value (`runtime/rubric/tracker.py::_required`, `runtime/rubric/tracker.py::_env`).

## Programs rubric starts for the workflow commands

**What they are.** Apart from the tracker reads above, rubric has no network code of its own. It starts `git` for every repository question, the `claude` binary for headless batches, the GitHub CLI when `spec-status` asks for pull request status (on by default for a GitHub code host, `runtime/rubric/specstatus.py::prs_enabled`), up to four metric tools, and the project's own suite and `setup` commands, through the shell (`runtime/rubric/junit.py::run_at`). `rubric next --json` starts no `gh`: it gives the spec-status collection a pull request lookup that always returns nothing (`runtime/rubric/actions.py::build`).
**Where they are configured.** `runtime/rubric/gitutil.py::git` (a few modules also call `git` directly with `subprocess.run`). `runtime/rubric/gitutil.py::git`, `runtime/rubric/gitutil.py::git_bytes` and `runtime/rubric/gitutil.py::git_paths` run every command from the worktree root, whatever folder rubric was started in (`runtime/rubric/gitutil.py::_root`); `runtime/rubric/batches.py::run_batches` (the binary name comes from `--claude`, default `claude`); `runtime/rubric/metrics.py::TOOLS`.
**Failure mode.** A failed git call made through `runtime/rubric/gitutil.py::git` raises a GuardError with git's message, unless the caller passes `check=False`. A metric tool that is not installed is reported as missing with its install hint, and `rubric metrics` exits 3 when code changed and none ran. Unreadable output from `claude` raises a GuardError (`runtime/rubric/batches.py::_claude`).
**Credentials / setup.** None of rubric's own. The commands start `plugin/runtime/rubric.pyz` through `uv run`, so `uv` must be installed. A goal run calls rubric the same way, so `rubric launch` and `rubric run-batches` refuse with the install page when `uv` is not on PATH, before they print a command or start a session (`runtime/rubric/batches.py::_spec_files`).

## Programs rubric starts

rubric runs each analysis tool from outside the repository, found by `runtime/rubric/result.py::lookup`: the binary on PATH, else the pinned package through `uvx --offline` (Python) or `npx --no` (Node), so a check never downloads. A tool found none of these ways leaves its check not measured, with the install command as the reason.

rubric's own tests run these tools for real, at the pins below. `scripts/install-rubric-tools.sh` installs them into one folder (`$RUBRIC_TOOLS/bin`, default `~/.cache/rubric-tools/bin`); `make rubric-test` and the validate workflow run it first, and `runtime/tests/conftest.py` puts that folder first on the PATH, so a direct pytest run uses the same versions. A test whose tool is missing fails; none is skipped. osv-scanner and the default semgrep config reach the network during those tests. The `rubric tickets` tests read this repository's own GitHub issues through `gh` (`runtime/tests/test_rubric_tickets_github.py`), so the validate workflow passes `GH_TOKEN` to `make test` (`.github/workflows/validate.yml`, the `env` key of the `make test` step). One Linear test sends a real request with a key Linear rejects (`runtime/tests/test_rubric_tickets_linear.py::test_linear_needs_its_key_and_sends_variables`).

lizard, jscpd, gitleaks, semgrep, osv-scanner and the API check's oasdiff, buf and graphql-inspector get their worktree at HEAD from `runtime/rubric/gitutil.py::prepared_head`, which `runtime/rubric/gitutil.py::prepare` fills with the merge base's ignore and config files, never the branch's: every `.gitleaksignore`, `.gitleaks.toml`, `.semgrepignore`, `osv-scanner.toml` and `whitelizard.txt` is put back as the base has it (one the branch added is deleted), so are the files the base `.gitleaks.toml` extends through a relative `[extend] path`, and `.jscpd.json` holds the config jscpd would read at the base (its `.jscpd.json`, `.config/jscpd.json`, `.config/.jscpd.json` or the `jscpd` key of `package.json`, else `{}`), which outranks the others. Every `.gitignore` and `.ignore` file is removed (a folder with that name stays), so every tracked file is scanned; the worktree holds no untracked file. semgrep's baseline scan needs a clean tree, so for semgrep the preparation is committed on the worktree's detached HEAD; gitleaks scans commits and gets no such commit. The step never writes or deletes through a symlink or outside the worktree (`runtime/rubric/gitutil.py::put`, through `runtime/rubric/gitutil.py::_clear`). When HEAD has a symlink at the copy's own path, the symlink is unlinked and replaced with the base's file, so the check runs. When HEAD has a real folder at that path, or a symlink or file where a parent folder would go, the copy is skipped and HEAD's path stays as it is, since the base copy was for a folder that no longer exists. Where the tool would then read the branch's config or stop, the check fails instead: a folder at `.jscpd.json` fails duplication (`runtime/rubric/structure.py::_duplication`), and a folder or a symlink named `osv-scanner.toml` fails dependencies (`runtime/rubric/gitutil.py::not_files`, called by `runtime/rubric/security.py::deps_check`). The other gating tools at HEAD skip this step: diff-cover (`runtime/rubric/coverage.py::_diff_cover`) and the lint commands (`runtime/rubric/lint.py::lint_check`) run in a plain worktree, and the coverage runs get the base's coverage settings their own way, as `.coveragerc` (`runtime/rubric/coverage.py::_measure`).

| Tool | Pin | Command | Read from | Source |
|---|---|---|---|---|
| diff-cover | 12.0.0 | `diff-cover <report> --compare-branch=<merge-base sha> --fail-under=<rubric.changedLineCoverage>`, in a worktree at HEAD holding the report the coverage run at HEAD saved, with the path of the tree that wrote it (a Cobertura `<source>` such as `<tree>/src` from `--cov=src`, or an absolute lcov `SF:`) rewritten to this worktree | exit 0 passes, 1 fails, any other code is not measured; an exit 0 is still not measured when a changed code file with added lines has no line (`<file> (<n>%)`) in its console report, because the report did not match that file; each such file is named, even when the report matched the others, and so is a file whose added lines are only comments or blank lines. A tool config file no suite runs (`*.config.js`, `.mjs`, `.cjs`, `.ts`, such as `site/astro.config.mjs`) is no such file: the record names it as a `left out:` item instead, and so is a file that matches a `rubric.coverageExclude` pattern as committed at the merge base, named with that pattern. Added lines are counted as diff-cover counts them, with renames detected and names read unquoted, so a file moved with no added line is not one of them (`runtime/rubric/coverage.py::changed_lines_check`); the uncovered lines from the console report, since 12.0.0 has no JSON report flag. It exits 1 on a missing report too, so rubric checks the report exists first | `runtime/rubric/coverage.py::changed_lines_check` |
| lizard | 1.26.1 | `lizard -C <rubric.ccn> -w <changed code files>`, in the prepared worktree at HEAD and a plain one at the merge base (the files that exist there, a renamed file under its base path); `whitelizard.txt` is the base's at both | the warning lines; a (file, function) warned more times at head than at the base fails, naming the extra ones, so a second method with the same bare name counts as new. Its exit code, 1 on any warning, never gates | `runtime/rubric/structure.py::complexity_check` |
| jscpd | 5.4.3 | `jscpd --min-tokens <rubric.minTokens> --baseline-from-ref <merge-base sha> --fail-on-new-clones --reporters json --output <temp folder> --silent .`, in the prepared worktree at HEAD, so the base's jscpd config applies to both sides; never `--threshold`. Every `.md` and `.mdx` file and every `review/check.json` under `specsRoot` is deleted from that worktree first: docs repeat text by design, and the specs' committed review records share their record text | exit 0 passes, 1 fails, naming each clone the JSON report marks `isNew`; any other code is not measured | `runtime/rubric/structure.py::duplication_check` |
| oasdiff | 1.42.0 | `oasdiff breaking --fail-on ERR <merge-base copy> <head file>`, the copy written to a temporary folder from `git show` with the YAML and JSON files of its folder beside it, so a relative `$ref` resolves. The head file is read in the prepared worktree at HEAD, and `OASDIFF_CONFIG` names an empty `.yaml` file, so no `.oasdiff.*` in the repository applies, the base's included | exit 0 passes, 1 fails, naming each `in API` line; any other code is not measured | `runtime/rubric/api.py::check` |
| buf | 1.76.0 | `buf breaking <folder> --against '.git#ref=<merge-base sha>,subdir=<folder>' --error-format json`, in the prepared worktree at HEAD with `<folder>/buf.yaml` put back as the merge base has it, so the base's breaking rules apply; a symlink there is replaced with the base's file, while a folder there fails the check (`runtime/rubric/api.py::_compare`) | each JSON line with a `type` is a break whatever the exit code (100 on a break in 1.76.0); a non-zero exit with none is not measured | `runtime/rubric/api.py::check` |
| graphql-inspector | 8.0.0 | `graphql-inspector diff <merge-base copy> <head file>`, the head files read in the prepared worktree at HEAD; the files of one schema go to the tool together as brace globs (`{a.graphql,b.graphql}`). One schema is one `rubric.apiSchemas` entry when that key is set, and otherwise the schema files of one folder. Operation and fragment documents are skipped | exit 0 passes; exit 1 with lines marked `✖` fails, naming each; exit 1 with none is a schema that did not load and is not measured with the tool's error; any other code is not measured | `runtime/rubric/api.py::check` |
| gitleaks | 8.30.1 | `gitleaks git --log-opts=<merge-base sha>..HEAD --redact --report-format json --report-path <temp folder>/gitleaks.json --exit-code 1 --ignore-gitleaks-allow --gitleaks-ignore-path <temp folder>/ignore`, with `GITLEAKS_CONFIG` naming a copy of the merge base's `.gitleaks.toml` (gitleaks' own rules when the base has none); never `detect` or `protect`. The ignore folder holds the merge base's `.gitleaksignore`, if any. gitleaks also reads `.gitleaksignore` in its working folder and resolves a relative `[extend] path` against it, so it runs in the prepared worktree at HEAD; only suppressions the base already had apply | exit 0 passes, 1 fails, naming each finding's file, line and rule from the redacted report; any other code is not measured | `runtime/rubric/security.py::secrets_check` |
| semgrep | 1.186.0 | `semgrep scan --baseline-commit <merge-base sha> --severity ERROR --error --disable-nosem --metrics=off --json --config <rubric.semgrepConfig>` gates; the same without `--severity ERROR --error` is shown only. The layer rules run `semgrep scan --baseline-commit <merge-base sha> --config <rubric.layerRules> --error --disable-nosem --metrics=off --json` (`runtime/rubric/lint.py::layers_check`), so only violations new since the base count. All three run in the prepared worktree at HEAD, its preparation committed | new ERROR results fail (exit 1); new WARNING results are shown; any other exit, or no readable JSON, is not measured. The default config `p/default` loads rules from the semgrep registry, so it needs the network | `runtime/rubric/security.py::static_check` |
| osv-scanner | 2.7.1 | `osv-scanner scan source -r --format json .` in prepared worktrees at HEAD and at the merge base, both holding the base's `osv-scanner.toml` files and no `.gitignore` file, which osv-scanner honours, so every tracked lockfile is scanned | a (lockfile, package, vulnerability id) at head and not at the base fails, with the lockfile path taken relative to the scanned worktree and the version left out, so a bump keeping the same advisory is not new; exit 128 (no lockfile) at head is not applicable. It queries the online OSV database | `runtime/rubric/security.py::deps_check` |
| lychee | 0.24.2 | `lychee --offline --no-progress <changed docs>` for `doc-links` (for `rubric intake-check docs`, on the intake docs instead); the same without `--offline` for the shown `doc-links-external`, which reaches every external link. A release binary, sha256 checked by the install script | exit 0 passes, 2 fails, naming `<doc>: <target>` from its `[<doc>]:` and `[ERROR]` lines; any other code is not measured | `runtime/rubric/docgate.py::_lychee` |
| markdownlint-cli2 | 0.24.2 | `markdownlint-cli2 <changed docs>` (the intake docs, for `rubric intake-check docs`), with the project's own config when it has one at the root or a `"markdownlint-cli2"` key in `package.json`, else with `--config` naming rubric's default, written to a temporary folder ([configuration.md](../operations/configuration.md)). Its `--help` exits 2, so `runtime/rubric/result.py::_probe` also counts a tool as found when its help names it | exit 0 passes, 1 fails with the output lines, 2 is not measured | `runtime/rubric/docgate.py::_lint` |
| mmdc (`@mermaid-js/mermaid-cli`) | 12.2.0 | `mmdc -i <doc> -o <temp folder>/out.md` for each changed doc (each intake doc, for `rubric intake-check docs`) with a `` ```mermaid `` line, the temp folder as its working folder. It renders through puppeteer's Chrome, which the install script fetches with `node node_modules/puppeteer/install.mjs`, since npm 11 skips puppeteer's postinstall | exit 0 passes; exit 1 with `Parse error`, `Syntax error` or `Lexical error` fails, naming the doc; any other failure, such as a browser that will not start, is not measured | `runtime/rubric/docgate.py::_mermaid` |
| pre-commit | 4.2.0 | `pre-commit run --from-ref <merge-base sha> --to-ref HEAD`, in a worktree at HEAD after the `setup` commands, when no `rubric.lint` is set; a project hook from a remote repository makes it fetch that repository | exit 0 passes; otherwise each `- hook id:` block names the hook and its `file:line` files, and a failure naming none is not measured | `runtime/rubric/lint.py::lint_check` |

`scripts/install-rubric-tools.sh` also pins the two text-tracker readers that `rubric tickets` runs: tiki 0.6.1, a release binary checked against a per-platform sha256 kept in the script, and Backlog.md 2.0.0 from npm (`backlog.md`). Neither is found through `runtime/rubric/result.py::lookup`. `runtime/rubric/tracker.py::_cli` starts each one from PATH, and when the binary is missing it names the install script.

## Developer tooling (not part of any runtime)

- `pre-commit` with ruff, prettier and pyright (`.pre-commit-config.yaml`).
- `puppeteer`, fetched by `npx` when a maintainer regenerates the social preview with `assets/capture-screenshot.js`. It opens a local file only.
- Dependabot for GitHub Actions (`.github/dependabot.yml`).

## Gotchas for implementers

- The three browser calls on the site run on every visitor's machine. A new one changes what the site's privacy page has to say.
- IndexNow submits only from the deploy build. A local or pull request build never does.
- The star count fails silently when its host is unreachable.
- `plugin/README.md` says the plugin's own code reaches the network only through the tools it runs: semgrep, osv-scanner and pre-commit in `rubric check`, buf in `rubric check` (`buf breaking` can fetch a module's declared deps from the Buf Schema Registry, `runtime/rubric/api.py::_compare`), lychee in `rubric check --docs`, `gh` in `spec:status`, the `claude` process `rubric run-batches` starts, which talks to Anthropic, and `uv` when it downloads a Python. That list predates `rubric tickets`. `runtime/rubric/tracker.py` imports `urllib.request` and calls Jira and Linear itself (`runtime/rubric/tracker.py::_post_json`), and it reads GitHub issues through `gh api` (`runtime/rubric/tracker.py::_gh`). The README names neither. In rubric, semgrep with `p/default` fetches its rules from the registry, and osv-scanner queries the online OSV database (`runtime/rubric/security.py::_semgrep`, `runtime/rubric/security.py::_vulns`). The README also names the network call `rubric check --docs` adds: its shown `doc-links-external` check runs lychee without `--offline`, which requests every external link in the changed docs (`runtime/rubric/docgate.py::external`). The `claude` process `rubric run-batches` starts talks to Anthropic, as any Claude Code session does (`runtime/rubric/batches.py::run_batches`).

## Accuracy audit

- 2026-11-28, corrected by `intake:document-config`: added the GitHub CLI, which `runtime/rubric/specstatus.py::gh_pr` starts and the first audit missed because it searched for network imports only. The site's privacy page (`site/src/content/docs/privacy.md`, owner-written) lists the same browser services and was not in the existing-docs inventory, which left `site/` out.
- 2026-11-28, at 3cbebfd. Checked: the head entries in `site/astro.config.mjs`; the fetch in `site/src/components/SocialIcons.astro`; the form action and the IndexNow file; `scripts/eol_check.py::fetch_releases`; every `secrets.` name and `gh` call under `.github/workflows/`; the versions in `site/package.json` and the skill-linter pin. `runtime/ticket_guard/` was searched for `urllib`, `http`, `socket` and `requests` imports and has none. No secret value appears in this doc: the ids quoted in the code are public and are not repeated here. Findings raised: F-004.
- 2026-12-03, at a5d98bc, after the merge with `main`. A partial pass: only the statements that the fixes for the intake findings changed were rewritten (mermaid, the malformed-date failure mode and the skill-linter pin), each checked against the code or test named. The rest of the doc was not re-verified, so `verified:` still names the earlier commit.
- 2026-12-07, at 606a0ea, ticket 512. A full pass by a read-only agent, whose report was checked against the code before each edit. Every program and service the doc names was traced to the call that starts it, and every citation was resolved. Six statements changed: the inbound `repository_dispatch` event and the handbook row's trigger, the project's own commands among the programs the guard starts, the direct `git` calls outside `runtime/rubric/gitutil.py::git`, the failure mode of a git call, and the two folders the hook line looks in for `uv`. The `raw` flag that `git` gained in ticket 520 contradicts nothing here, since the doc says nothing about trimming. Not checked: the behaviour of outside services, and where the user's git, claude and gh credentials live.
- 2026-12-12, spec guard-removal, on the working tree after 3771aa3. A partial pass: the claude CLI row, the diagram's local node and the section on the programs started for the workflow commands now name rubric, read against `runtime/rubric/batches.py::run_batches`, `runtime/rubric/batches.py::_claude`, `runtime/rubric/junit.py::run_at` and the shim's `main`; `runtime/` was searched for `urllib`, `http`, `socket` and `requests` imports and has none. The `uv` sentence lost its hook clause with `plugin/hooks/`. The rest of the doc was not re-checked.
- 2026-12-18, on `release/v0.6.2-prep`. A partial pass for the removal of the `guard` shim: the sentence on what the shim starts went with `runtime/ticket_guard/`, and the tool-install sentence names `make rubric-test`. Nothing else was re-checked.
- 2026-12-18, at 87782b6. A rerun for `rubric docs-drift`, which reported hand edits since 606a0ea. Every program and service was traced again to the code at HEAD: the tool pins in the table against the `Tool` pins under `runtime/rubric/` and `scripts/install-rubric-tools.sh`, the metric tools against `runtime/rubric/metrics.py::TOOLS`, the lookup against `runtime/rubric/result.py::lookup`, the `gh` call against `runtime/rubric/specstatus.py::gh_pr`, the secret names against `.github/workflows/handbook-update.yml`, and Dependabot against `.github/dependabot.yml`. The hand edits for the guard removal were kept. Corrected: the `uv` sentence named two archives, and now names `rubric.pyz` and the `uv` refusal that `rubric launch` and `rubric run-batches` gained; the markdownlint-cli2 row said it reads `.markdownlint-cli2.jsonc`, and now says rubric uses the project's config or its own default. Not changed: `plugin/README.md` still says the commands start "both runtimes", an owner doc this command does not edit. No secret value appears in this doc. Not checked: the behaviour of outside services. Findings raised: none.
- 2026-12-19, at 577c67f4, ticket #597, with the Linear reader in the same commit. A rerun for the new tracker reads. `runtime/rubric/tracker.py` was read in full: the GitHub listings against `runtime/rubric/tracker.py::_gh_issues` and `runtime/rubric/tracker.py::github`, the Jira search against `runtime/rubric/tracker.py::_jira_search` and `runtime/rubric/tracker.py::jira`, the Linear endpoint and auth header against `runtime/rubric/tracker.py::_linear` and `runtime/rubric/tracker.py::LINEAR_ORIGIN`, the HTTPS limits against `runtime/rubric/tracker.py::_post_json`, and the text readers against `runtime/rubric/tracker.py::_tiki`, `runtime/rubric/tracker.py::_backlog` and `runtime/rubric/tracker.py::_cli`. The tiki and Backlog.md pins were checked against `scripts/install-rubric-tools.sh`, and `GH_TOKEN` against `.github/workflows/validate.yml`. `rubric next --json` was traced to `runtime/rubric/actions.py::build`, which gives spec-status a lookup that returns nothing. `runtime/rubric/batches.py::_spec_files` still refuses when `uv` is not on PATH, so that citation holds. Corrected: the intro, the sources of truth, the claim that rubric has no network code and the gotcha that no runtime module imports a network library. Discrepancy kept: the owner's `plugin/README.md` still lists the plugin's network reach without `rubric tickets`, and this command does not edit it. No secret value appears in this doc; it names environment variables only. Not checked: the behaviour of GitHub, Jira, Linear, tiki and Backlog.md themselves. Observations recorded: none.
