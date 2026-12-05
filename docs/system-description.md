---
command: intake:create-system-description
verified: bc7ef84
sources: [runtime/ticket_guard/cli.py, plugin/hooks/hooks.json, scripts/build-guard.py, scripts/eol_check.py, site/astro.config.mjs, Makefile, .github/workflows/*.yml]
related: [architecture/file-tree.md, architecture/data-model.md, architecture/external-integrations.md, architecture/api-reference.md, domain/user-model.md, domain/features.md, domain/glossary.md, security/security.md, security/authorization.md, flows/user-flow.md, operations/configuration.md, operations/analytics-events.md]
---
# System Description

The repository produces a Claude Code plugin for developers: 72 skills and 13 workflow commands written in Markdown, and a local runtime, the guard, that keeps ticket work test first. It also holds the tools its maintainer uses and the public docs site.

**Sources:** intake docs under `docs/`, the spec index, completed specs. **Last updated:** 2026-11-28 at bc7ef84

## 1. Purpose and scope

The product is the `plugin/` folder, installed through the Claude Code marketplace. Its skills and commands are instructions Claude reads; the owner's `README.md` and `docs/WORKFLOW_COMMANDS.md` describe them. This description covers the parts that are code: the guard (`runtime/`, shipped as `plugin/runtime/guard.pyz`), the maintainer scripts (`scripts/`), the docs site (`site/`) and CI. Nothing here runs as a service. Sources: [file-tree.md](architecture/file-tree.md), [features.md](domain/features.md).

## 2. Components

```mermaid
flowchart LR
  subgraph user[User's machine]
    cc[Claude Code session] -->|hooks| pyz[guard.pyz]
    cmds[Workflow commands] -->|guard subcommands| pyz
    pyz --> store[(.git/ticket-guard)]
    pyz --> repo[(user's repository)]
  end
  subgraph maint[Maintainer and CI]
    build[build-guard.py] --> pyz
    tests[make test]
    eol[baseline check]
    scorers[eval scorers]
    sync[site sync] --> site[docs site build]
  end
  site --> pages[GitHub Pages]
```

| Component | What it does | Status |
|---|---|---|
| Skills and commands (`plugin/skills/`, `plugin/commands/`, `plugin/references/`, `plugin/agents/`) | The instructions Claude follows | wired |
| Guard (`runtime/ticket_guard/`, shipped as `plugin/runtime/guard.pyz`) | Marker, RED and GREEN evidence, frozen tests, blocking, completion checks, review gate, doc drift, spec status, headless batches | wired |
| Hooks (`plugin/hooks/hooks.json`) | Start the guard on edits, stops and compactions while a marker exists | wired |
| Guard store (`<git-dir>/ticket-guard/` in the user's repository; decisions in `<git-common-dir>/ticket-guard/`) | Marker, evidence, decisions, logs, saved work | wired |
| Guard build (`scripts/build-guard.py`) | Packs the guard and checks the committed archive | wired (`make guard`, `make test`) |
| Baseline check (`scripts/skill_baselines.py`, `scripts/eol_check.py`) | Weekly end-of-support report | wired (`.github/workflows/baseline-eol.yml`) |
| Eval scorers (`scripts/eval_*.py`) | Score finished runs against gold sets | wired for maintainers (`make eval-*`); no CI job runs them |
| Test suites (`runtime/tests/`, `scripts/tests/`, `scripts/test-*.sh`) | `make test` | wired locally and in CI (the `test` job of `.github/workflows/validate.yml`) |
| Docs site (`site/`) | Static site built from the root docs | wired (`.github/workflows/docs-deploy.yml`) |
| `scripts/migrate-frontmatter.py` | One-off migration | built, not wired |

Sources: [features.md](domain/features.md), [file-tree.md](architecture/file-tree.md). Open findings: none.

## 3. Data flow

```mermaid
flowchart TD
  payload[Hook payload from Claude Code] --> guard
  args[Command arguments] --> guard
  cfg[.claude/workflow-config.json] --> guard
  guard --> marker[marker.json]
  guard --> evidence[evidence/*.jsonl and logs]
  guard --> decisions[decisions.jsonl]
  guard --> review[review files and the plan in the spec folder]
  review --> committed[(committed by the workflow commands)]
  skills[SKILL.md baselines] --> eol[baseline check] --> issue[one tracking issue]
  rootdocs[root docs and SKILL.md files] --> sync[site sync] --> pages[published pages]
  visitor[Site visitor] --> ga[Google Analytics]
  visitor --> form[Formspree contact form]
```

The guard's data stays in the user's repository, most of it under `.git` and never committed. It holds command output, file paths and a Claude session id. The only personal data in the system is what a site visitor types into the contact form, which goes to Formspree, and the page-view data Google Analytics collects. Sources: [data-model.md](architecture/data-model.md), [analytics-events.md](operations/analytics-events.md), [external-integrations.md](architecture/external-integrations.md). Open findings: none.

## 4. Security architecture

- **Authentication:** none. The guard is a local program and the site is static.
- **Authorization:** decisions read the marker's mode, session and branch. The refusal of owner decisions also compares the caller's session id with the sessions that ran in goal mode. The matrix of all 30 operations is in [authorization.md](security/authorization.md).
- **Guardrails on unattended work:** the edit hook on frozen tests, the tool deny list for headless batches, the edit hook's goal-mode deny on the guard's own files, the refusal of owner decisions for a goal run, the digest check at GREEN, the tamper scan and the review gate. Hooks fail safe on unreadable guard state and, in a goal run, on errors of their own; in an attended session such an error lets the call through.
- **Secrets:** none in the repository or the code. CI reads two repository secrets by name, for the handbook update only.
- **Encryption:** none of its own. Outbound calls use https.
- **Supply chain:** every third-party action is pinned to a commit; the site's dependencies are locked; the guard imports the standard library only.

Open security findings: none. F-006 and F-007 are fixed with one stated limit each, given in the [tracker](intake-findings.md). Sources: [security.md](security/security.md), [authorization.md](security/authorization.md).

## 5. API surface

No network interface. The guard's command line has 27 subcommands and 4 hook entry points, inventoried as OP-001 to OP-031 in [api-reference.md](architecture/api-reference.md). The workflow commands call it; nothing outside the plugin is meant to.

## 6. External dependencies

| Dependency | Used by | What breaks without it |
|---|---|---|
| `uv` and Python 3.11 or newer | hooks and commands, to run the guard | With a ticket in progress, edits are blocked and GREEN is not checked |
| `git` | every guard operation | The guard cannot run |
| `claude` CLI | `guard run-batches` | Headless batches only |
| GitHub CLI | `guard spec-status`, the baseline workflow | Pull request status; the tracking issue |
| jscpd, knip, vulture, lizard | `guard metrics` | A metrics report with missing tools, exit 3 when none ran |
| endoflife.date | the weekly baseline check | Products reported "not checked" |
| GitHub Actions and Pages | CI, releases, the site | No validation, release or deploy |
| skill-linter 0.5.1 | `make validate`, CI | No lint or stamp check |
| The private handbook (Copier) | shared site code and workflows | No updates to those files |
| Google Analytics, GitHub API, Formspree | the site in the browser | Analytics, the star count, the contact form; pages still load |

Source: [external-integrations.md](architecture/external-integrations.md). Open findings: none.

## 7. Infrastructure and operations

One environment. The plugin ships from `main`; the site deploys to GitHub Pages from a workflow; a release is cut by pushing a version tag. The guard is configured per user repository through `.claude/workflow-config.json`. Monitoring: Google Analytics on the site and the weekly baseline issue; nothing monitors the guard, which runs on users' machines and reports nowhere. Sources: [configuration.md](operations/configuration.md), [analytics-events.md](operations/analytics-events.md). Open findings: none.

## 8. Change management

Changes go through pull requests. CI (`.github/workflows/validate.yml`) runs skill-linter, three shell suites, pre-commit and a prettier check, and its `test` job runs `make test`: the archive check, both pytest suites and every shell suite. A change under `runtime/` must come with a rebuilt archive. Skills follow the authoring rules and the release checklist in the owner's `CLAUDE.md`. Planned work lives as specs under `docs/specs/`, indexed in [specs/INDEX.md](specs/INDEX.md); two are open (`intake`, `workflow-rewrite`) and the baseline is the only completed one. Open findings: none.

## Change history

| Spec | Folded in | Sections changed |
|------|-----------|------------------|
| baseline | 2026-11-28 | all |

## Accuracy audit

- 2026-11-28, at bc7ef84. Full pass, first run. Every component row was checked against the path it names and its status against a Makefile target or a workflow; the eval scorers and the pytest suites were searched for in `.github/workflows/` and are in none. The security bullets were checked against `docs/security/security.md` and the tests in `scripts/tests/test_intake_owasp.py`. The dependency table was checked against `docs/architecture/external-integrations.md`. The finding ids in each section were taken from the tracker; all 13 findings are open. `docs/specs/INDEX.md` was stale against `guard spec-index --check` before this item (its header named an older command); it was regenerated with `guard spec-index`, which also added the baseline spec. Findings raised: F-013.
- 2026-12-03, at a5d98bc, after the merge with `main`. A partial pass: only the statements that the fixes for the intake findings changed were rewritten (the test-suite row, the security bullets, the skill-linter version and the open-findings lines, all 13 findings being fixed, F-006 and F-007 with stated limits), each checked against the code or test named. The rest of the doc was not re-verified, so `verified:` still names the earlier commit.
