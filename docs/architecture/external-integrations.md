---
command: intake:document-integrations
verified: 606a0ea
sources: [scripts/eol_check.py, site/astro.config.mjs, site/src/components/SocialIcons.astro, site/package.json, .github/workflows/*.yml, runtime/ticket_guard/batches.py, runtime/ticket_guard/metrics.py]
related: [security/security.md, operations/configuration.md, operations/analytics-events.md, system-description.md]
---
# External Integrations

What this repository's own code talks to, on three sides: the published docs site (in the visitor's browser), CI, and the guard runtime on a user's machine. The trackers and code hosts a plugin user connects through the workflow commands are described for users in the owner's `docs/TRACKER_SETUP.md`; the commands reach them through the user's own tools, and no code here calls them.

**Sources of truth (read these if this doc and the code disagree):**
- `site/astro.config.mjs` holds the tags and scripts every site page loads
- `site/src/components/SocialIcons.astro` holds the one browser call this site's own code makes
- `scripts/eol_check.py::fetch_releases` is the only network call in the Python code
- `.github/workflows/` holds what CI calls and the names of the secrets it reads
- `runtime/ticket_guard/batches.py::run_batches` and `runtime/ticket_guard/metrics.py::TOOLS` hold the programs the guard starts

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
    guard[guard.pyz]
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
  guard --> gitcli[git]
  guard --> claude[claude CLI]
  guard --> ghcli[gh CLI: pull request status]
  guard --> tools[jscpd, knip, vulture, lizard]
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
| git | subprocess | user's machine | `runtime/ticket_guard/gitutil.py::git` | the user's own git setup |
| claude CLI | subprocess | user's machine | `runtime/ticket_guard/batches.py::_claude` | the user's own Claude Code login |
| GitHub CLI | subprocess (`gh pr list`) | user's machine | `runtime/ticket_guard/specstatus.py::gh_pr` | the user's own `gh` login |
| Metric tools | subprocess, found with `shutil.which` | user's machine | `runtime/ticket_guard/metrics.py::TOOLS` | none |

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

## Programs the guard starts

**What they are.** The guard has no network code. It starts `git` for every repository question, the `claude` binary for headless batches, the GitHub CLI when `spec-status` asks for pull request status (on by default for a GitHub code host, `runtime/ticket_guard/specstatus.py::prs_enabled`), up to four metric tools, and the project's own test, `verify` and setup commands (`runtime/ticket_guard/runs.py::execute`, through the shell when given as one string).
**Where they are configured.** `runtime/ticket_guard/gitutil.py::git` (a few modules also call `git` directly with `subprocess.run`). `runtime/ticket_guard/gitutil.py::git`, `runtime/ticket_guard/gitutil.py::git_bytes` and `runtime/ticket_guard/gitutil.py::git_paths` run every command from the worktree root, whatever folder the guard was started in (`runtime/ticket_guard/gitutil.py::_root`); `runtime/ticket_guard/batches.py::run_batches` (the binary name comes from `--claude`, default `claude`); `runtime/ticket_guard/metrics.py::TOOLS`.
**Failure mode.** A failed git call made through `runtime/ticket_guard/gitutil.py::git` raises a GuardError with git's message, unless the caller passes `check=False`. A metric tool that is not installed is reported as missing with its install hint, and `guard metrics` exits 3 when code changed and none ran. Unreadable output from `claude` raises a GuardError.
**Credentials / setup.** None of the guard's own. `uv` must be on the PATH, or in `~/.local/bin` or `~/.cargo/bin`, for the hooks to start the guard at all.

## Developer tooling (not part of any runtime)

- `pre-commit` with ruff, prettier and pyright (`.pre-commit-config.yaml`).
- `puppeteer`, fetched by `npx` when a maintainer regenerates the social preview with `assets/capture-screenshot.js`. It opens a local file only.
- Dependabot for GitHub Actions (`.github/dependabot.yml`).

## Gotchas for implementers

- The three browser calls on the site run on every visitor's machine. A new one changes what the site's privacy page has to say.
- IndexNow submits only from the deploy build. A local or pull request build never does.
- The star count fails silently when its host is unreachable.
- `plugin/README.md` says the plugin sends nothing anywhere. That holds for `runtime/ticket_guard/`, where no module imports a network library. The `claude` process it starts does talk to Anthropic, as any Claude Code session does.

## Accuracy audit

- 2026-11-28, corrected by `intake:document-config`: added the GitHub CLI, which `runtime/ticket_guard/specstatus.py::gh_pr` starts and the first audit missed because it searched for network imports only. The site's privacy page (`site/src/content/docs/privacy.md`, owner-written) lists the same browser services and was not in the existing-docs inventory, which left `site/` out.
- 2026-11-28, at 3cbebfd. Checked: the head entries in `site/astro.config.mjs`; the fetch in `site/src/components/SocialIcons.astro`; the form action and the IndexNow file; `scripts/eol_check.py::fetch_releases`; every `secrets.` name and `gh` call under `.github/workflows/`; the versions in `site/package.json` and the skill-linter pin. `runtime/ticket_guard/` was searched for `urllib`, `http`, `socket` and `requests` imports and has none. No secret value appears in this doc: the ids quoted in the code are public and are not repeated here. Findings raised: F-004.
- 2026-12-03, at a5d98bc, after the merge with `main`. A partial pass: only the statements that the fixes for the intake findings changed were rewritten (mermaid, the malformed-date failure mode and the skill-linter pin), each checked against the code or test named. The rest of the doc was not re-verified, so `verified:` still names the earlier commit.
- 2026-12-07, at 606a0ea, ticket 512. A full pass by a read-only agent, whose report was checked against the code before each edit. Every program and service the doc names was traced to the call that starts it, and every citation was resolved. Six statements changed: the inbound `repository_dispatch` event and the handbook row's trigger, the project's own commands among the programs the guard starts, the direct `git` calls outside `runtime/ticket_guard/gitutil.py::git`, the failure mode of a git call, and the two folders the hook line looks in for `uv`. The `raw` flag that `git` gained in ticket 520 contradicts nothing here, since the doc says nothing about trimming. Not checked: the behaviour of outside services, and where the user's git, claude and gh credentials live.
