---
command: intake:create-system-description
verified: a87cbde
sources: [runtime/ticket_guard/cli.py, plugin/hooks/hooks.json, scripts/build-guard.py, scripts/eol_check.py, site/astro.config.mjs, Makefile, .github/workflows/*.yml]
related: [architecture/file-tree.md, architecture/data-model.md, architecture/external-integrations.md, architecture/api-reference.md, domain/user-model.md, domain/features.md, domain/glossary.md, security/security.md, security/authorization.md, flows/user-flow.md, operations/configuration.md, operations/analytics-events.md]
---
# System Description

The repository produces a Claude Code plugin for developers: 72 skills and 13 workflow commands written in Markdown, and a local runtime, the guard, that keeps ticket work test first. It also holds the tools its maintainer uses and the public docs site.

**Sources:** intake docs under `docs/`, the spec index, completed specs. **Last updated:** 2026-12-08 at a87cbde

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

| Component | What it does | Status | Wired by |
|---|---|---|---|
| Skills and commands (`plugin/skills/`, `plugin/commands/`, `plugin/references/`, `plugin/agents/`) | The instructions Claude follows | wired | `.claude-plugin/marketplace.json` lists `./plugin` as the plugin source |
| Guard (`runtime/ticket_guard/`, shipped as `plugin/runtime/guard.pyz`) | Marker, RED and GREEN evidence, frozen tests, blocking, completion checks, owner decisions, review gate, metrics, doc drift, the current-state compile and its freshness check, table tallies, spec status, the spec index, plan checks before a run, the list of files the test patterns match, headless batches and the command that starts a goal run | wired | The hooks and the workflow commands run `guard.pyz` |
| Hooks (`plugin/hooks/hooks.json`) | Start the guard on edits, shell commands, stops and compactions while a marker exists | wired | Claude Code reads `plugin/hooks/hooks.json` |
| Guard store (`<git-dir>/ticket-guard/` in the user's repository; decisions in `<git-common-dir>/ticket-guard/`) | Marker, evidence, decisions, logs, saved work | wired | Most guard operations read or write it; `guard tally` reads only the file it is given |
| Guard build (`scripts/build-guard.py`) | Packs the guard and checks the committed archive | wired | `make guard`, `make test` |
| Baseline check (`scripts/skill_baselines.py`, `scripts/eol_check.py`) | Weekly end-of-support report | wired | `.github/workflows/baseline-eol.yml` |
| Eval scorers (`scripts/eval_*.py`) | Score finished runs against gold sets | wired | Maintainers run `make eval-*`; no CI job runs them |
| Test suites (`runtime/tests/`, `scripts/tests/`, `scripts/test-*.sh`) | `make test` | wired | Locally, and in CI by the `test` job of `.github/workflows/validate.yml` |
| Docs site (`site/`) | Static site built from the root docs | wired | `.github/workflows/docs-deploy.yml` |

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
  guard --> review[review files, the plan and assumptions.md in the spec folder]
  guard --> state[docs/current-state.json]
  review --> committed[(committed by the workflow commands)]
  state --> committed
  skills[SKILL.md baselines] --> eol[baseline check] --> issue[one tracking issue]
  rootdocs[root docs and SKILL.md files] --> sync[site sync] --> pages[published pages]
  visitor[Site visitor] --> ga[Google Analytics]
  visitor --> form[Formspree contact form]
```

The guard's data stays in the user's repository, most of it under `.git` and never committed. It holds command output, file paths and a Claude session id. The files it writes outside `.git` are meant to be committed: the review files, the plan and `assumptions.md` in the spec folder, `guard.testPatterns` in `.claude/workflow-config.json` when `guard test-files --set` is run, the spec index (`INDEX.md` under the specs root), and `docs/current-state.json`, compiled from this description, the findings tracker and the doc drift check. The only personal data in the system is what a site visitor types into the contact form, which goes to Formspree, and the page-view data Google Analytics collects. Sources: [data-model.md](architecture/data-model.md), [analytics-events.md](operations/analytics-events.md), [external-integrations.md](architecture/external-integrations.md). Open findings: none.

## 4. Security architecture

- **Authentication:** none. The guard is a local program and the site is static.
- **Authorization:** decisions read the marker's mode, session and branch. The refusal of owner decisions also compares the caller's session id with the sessions that ran in goal mode, and the start refusal for a committed ticket makes the same comparison against that ticket's recorded attempts. The matrix of all 34 operations is in [authorization.md](security/authorization.md).
- **Guardrails on unattended work:** the edit hook on frozen tests, the tool deny list for headless batches, the edit hook's goal-mode deny on the guard's own files, the refusal of owner decisions for a goal run, the refusal to start a ticket again in a goal run once it has its commit, the digest check at GREEN, the tamper scan and the review gate. A later ticket may add lines to a test file an earlier ticket froze; an edit that changes or removes a recorded line is denied in a goal run and asked about in an attended session, and the tamper scan flags it. A ticket's test patterns are fixed when it starts, and the scan reports a change to them; `guard test-files --set` is refused while a goal-mode ticket is open. At RED, a failing test in a file the ticket did not add or change makes the record invalid. That check reads plain pytest and unittest commands only; for any other command the run is accepted and the summary says `failed tests: not checked`. `guard run-batches` and `guard launch` refuse a broken `goal.*` setting and print a warning for a permission mode other than the default and for extra arguments, without refusing either. Every new owner decision is bound to the content of the row it was given for, so the gate refuses a row that changed after the ruling. The gate also refuses while an assumption that a run changed has no `accepted` owner decision for the row as it reads now, and on a shallow clone it refuses to run. Blocking a ticket keeps the rows that ticket added to record a change. Hooks fail safe on unreadable guard state and, in a goal run, on errors of their own; in an attended session such an error lets the call through.
- **Secrets:** none in the repository or the code. CI reads two repository secrets by name, for the handbook update only.
- **Encryption:** none of its own. Outbound calls use https.
- **Supply chain:** every third-party action is pinned to a commit; the site's dependencies are locked; the guard imports the standard library only.

Open security findings: none. F-006 and F-007 are fixed with one stated limit each, given in the [tracker](intake-findings.md). The guard raises the cost of skipping a step in a goal run and does not make one impossible; its accepted limits are listed under "Known limits" in [security.md](security/security.md). Sources: [security.md](security/security.md), [authorization.md](security/authorization.md).

## 5. API surface

No network interface. The guard's command line has 30 subcommands and 4 hook entry points, inventoried as OP-001 to OP-034 in [api-reference.md](architecture/api-reference.md). The workflow commands call it; nothing outside the plugin is meant to.

## 6. External dependencies

| Dependency | Used by | What breaks without it |
|---|---|---|
| `uv` and Python 3.11 or newer | hooks and commands, to run the guard | With a ticket in progress, edits are blocked and GREEN is not checked |
| `git` | every guard operation except `guard tally` | The guard cannot run |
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

One environment. The plugin ships from `main`; the site deploys to GitHub Pages from a workflow; a release is cut by pushing a version tag. The guard is configured per user repository through `.claude/workflow-config.json`; this repository has carried its own since b972a0e. Monitoring: Google Analytics on the site and the weekly baseline issue; nothing monitors the guard, which runs on users' machines and reports nowhere. Sources: [configuration.md](operations/configuration.md), [analytics-events.md](operations/analytics-events.md). Open findings: none.

## 8. Change management

Changes go through pull requests. CI (`.github/workflows/validate.yml`) runs skill-linter, three shell suites, the prettier pin check, pre-commit and a prettier check, and its `test` job runs `make test`: the archive check, both pytest suites and every shell suite. A change under `runtime/` must come with a rebuilt archive. Skills follow the authoring rules and the release checklist in the owner's `CLAUDE.md`. Planned work lives as specs under `docs/specs/`, indexed in [specs/INDEX.md](specs/INDEX.md); two are open (`intake`, `workflow-rewrite`) and three are completed (the baseline, `current-state-and-drift` and `plan-checks`). Open findings: none.

## Change history

| Spec | Folded in | Sections changed |
|------|-----------|------------------|
| baseline | 2026-11-28 | all |
| current-state-and-drift | 2026-12-08 | 2, 3, 4, 6, 8 |
| plan-checks | 2026-12-08 | 2, 3, 4, 5, 8 |

## Accuracy audit

- 2026-11-28, at bc7ef84. Full pass, first run. Every component row was checked against the path it names and its status against a Makefile target or a workflow; the eval scorers and the pytest suites were searched for in `.github/workflows/` and are in none. The security bullets were checked against `docs/security/security.md` and the tests in `scripts/tests/test_intake_owasp.py`. The dependency table was checked against `docs/architecture/external-integrations.md`. The finding ids in each section were taken from the tracker; all 13 findings are open. `docs/specs/INDEX.md` was stale against `guard spec-index --check` before this item (its header named an older command); it was regenerated with `guard spec-index`, which also added the baseline spec. Findings raised: F-013.
- 2026-12-03, at a5d98bc, after the merge with `main`. A partial pass: only the statements that the fixes for the intake findings changed were rewritten (the test-suite row, the security bullets, the skill-linter version and the open-findings lines, all 13 findings being fixed, F-006 and F-007 with stated limits), each checked against the code or test named. The rest of the doc was not re-verified, so `verified:` still names the earlier commit.
- 2026-12-06, at b972a0e. A pass by `spec:current` over the code changed since bc7ef84; no spec was completed in that time, so the Change history has no new row. Each component row's status was checked against the call path now in its `Wired by` column, and the table was run through the guard's own parser (`runtime/ticket_guard/currentstate.py::components`), which accepts all 10 rows. The subcommand and hook counts were recounted in `runtime/ticket_guard/cli.py`, and the operation count taken from `docs/security/authorization.md`. The security bullets were checked against `runtime/ticket_guard/hooks.py`, `batches.py`, `boundary.py` and `review.py`, the repository secrets and action pins against `.github/workflows/`, the dependency table against the code that calls each tool, and sections 7 and 8 against the workflows, the `Makefile` and `docs/specs/INDEX.md`. Not re-checked: the intake docs this description links to, which `guard docs-drift` reports as drifted.
- 2026-12-06, at 7d93887, ticket 513. The one-off migration script was removed, and its component row with it; nothing called it. The guard's parser (`runtime/ticket_guard/currentstate.py::components`) accepts the 9 rows left. Nothing else in the description was re-checked in this pass; `verified:` and the `Last updated` line moved to this commit so the compiled state matches the table.
- 2026-12-07, at 26119c9, ticket 524. The guard gained `guard plan-check` (OP-032), so the operation count is 32 and the subcommand count 28. Nothing else in the description was re-checked in this pass; `verified:` and the `Last updated` line moved to this commit so the compiled state matches.
- 2026-12-07, at 3c1d7c0, ticket 528. The guard gained `guard test-files` (OP-034), which can write `guard.testPatterns` to the workflow config, so the operation count is 33 and the subcommand count 29. OP-033 is held for `guard launch` (ticket 531, blocked in the plan-checks run) and has no row yet. Nothing else in the description was re-checked in this pass; `verified:` and the `Last updated` line moved to this commit so the compiled state matches.
- 2026-12-07, at 828cb62, ticket 531. The guard gained `guard launch` (OP-033), which prints the command that starts a goal run and starts nothing itself, so the operation count is 34 and the subcommand count 30. Nothing else in the description was re-checked in this pass; `verified:` and the `Last updated` line moved to this commit so the compiled state matches.
- 2026-12-07, at 11aed78, on `spec/current-state-and-drift` before its merge into `spec/plan-checks`, so the counts below are that branch's. A pass by `spec:current` over the code changed since 7d93887; no spec was completed in that time, so the Change history has no new row. Each component row's status was checked against the call path in its `Wired by` column, and the guard's parser (`runtime/ticket_guard/currentstate.py::components`) accepts the 9 rows. The subcommand and hook counts were recounted in `runtime/ticket_guard/cli.py` (27 and 4) and the operation count taken from `docs/security/authorization.md` (31). The security bullets were rewritten against `runtime/ticket_guard/marker.py::_refuse_committed`, `runtime/ticket_guard/hooks.py::lost_line`, `runtime/ticket_guard/boundary.py::scan`, `runtime/ticket_guard/decisions.py::digest` and `runtime/ticket_guard/review.py::gate`, and now point to the known limits in `docs/security/security.md`. The open spec count in section 8 was corrected from `docs/specs/INDEX.md`. `plugin/hooks/`, `site/`, the `Makefile` and `.github/` did not change in the range. Not re-checked: the intake docs this description links to, and the dependency table beyond the files that changed.
- 2026-12-07, at f8e5037, after the merge of `spec/current-state-and-drift`. A pass by `spec:current` over the code changed since 828cb62; no spec was completed in that time, so the Change history has no new row. The statements the merge combined were checked first: the files written outside `.git`, the operation count (34 rows in `docs/security/authorization.md`), and the subcommand and hook counts (30 and 4 in `runtime/ticket_guard/cli.py::add_parser`). Each component row's status was checked against the call path in its `Wired by` column, and the guard's parser (`runtime/ticket_guard/currentstate.py::components`) accepts the 9 rows. The Guard row and the guardrails bullet now cover `guard plan-check`, `guard test-files` and `guard launch`, the failed-test check at RED (`runtime/ticket_guard/runs.py::red`), the refusal of `--set` in a goal-mode ticket (`runtime/ticket_guard/files.py::set_patterns`) and the goal settings check (`runtime/ticket_guard/batches.py::claude_args`). The open spec count in section 8 was corrected to four from `docs/specs/INDEX.md`. `plugin/hooks/`, `site/`, the `Makefile` and `.github/` did not change in the range. Not re-checked: the intake docs this description links to, which `guard docs-drift` reports as drifted, and the dependency table.
- 2026-12-08, at 52d042f, the completion of `current-state-and-drift`. The spec was folded in: the Change history has its row, the open spec count in section 8 was corrected for the move to `completed/`, and two statements that `spec:complete`'s docs verify found too broad were narrowed (the Guard store row and the `git` dependency row now except `guard tally`, checked against `runtime/ticket_guard/cli.py::cmd_tally`). The rest of the description rests on the pass at 11aed78 and the corrections recorded since; it was not read again in this pass.
- 2026-12-08, at a87cbde, the completion of `plan-checks`. The spec was folded in: the Change history has its row and the open spec count in section 8 was corrected for the move to `completed/`. `spec:complete`'s docs verify read sections 3 to 6 and 8 against the code this spec changed and found every statement to hold, the counts among them (30 subcommands and 4 hook entry points in `runtime/ticket_guard/cli.py::add_parser`, 34 operations). The rest of the description rests on the passes at f8e5037 and 52d042f; it was not read again in this pass.
