---
command: intake:document-security
verified: 87782b6
sources: [runtime/rubric/batches.py, runtime/rubric/decisions.py, runtime/rubric/red.py, runtime/rubric/settings.py, runtime/rubric/files.py, runtime/rubric/gitutil.py, .github/workflows/*.yml, site/astro.config.mjs]
related: [architecture/data-model.md, architecture/api-reference.md, domain/user-model.md, architecture/external-integrations.md, security/authorization.md, operations/configuration.md, system-description.md]
---
# Security Mechanisms

Nothing in this repository serves requests. rubric is a local program that runs with the user's own rights, the docs site is static files on GitHub Pages, and the scripts run on a maintainer's machine or in CI. The controls that exist are guardrails on an AI agent working unattended, plus ordinary CI hygiene. v0.6.0 removed the ticket guard, whose hooks gated edits while a ticket ran; what keeps a goal run in bounds now is the deny rules its launch passes to Claude Code and the checks `spec:review` runs after it. This doc describes those mechanisms; the per-operation matrix is written by `intake:document-authorization`.

**Sources of truth (read these if this doc and the code disagree):**
- `runtime/rubric/batches.py::DENY` and `runtime/rubric/batches.py::_edit_denies`: the tools and paths a goal run is denied.
- `runtime/rubric/red.py::check` and `runtime/rubric/cli.py::cmd_check`: the after-the-fact checks.
- `.github/workflows/`: the permissions and secrets of each CI job.

> Related: the [data model](../architecture/data-model.md) (the files rubric keeps) and the [caller model](../domain/user-model.md).

## Defense layers at a glance

| Layer | Where | Authoritative? | Enforced |
|---|---|---|---|
| Tool deny list | `runtime/rubric/batches.py::DENY` | Yes, enforced by Claude Code, for sessions `rubric run-batches` starts and sessions started with the command `rubric launch` prints. It holds the rules for every call form of `decide` and `decisions import`: the archive path, the `rubric` and `guard` shell functions, and `python -m rubric` | For the whole headless session |
| Edit deny on the decision store and ticket files | `runtime/rubric/batches.py::_edit_denies` | Yes for the edit tools, enforced by Claude Code; not for Bash | For the whole headless session; the ticket-files rule only when `text.ticketsDir` is set |
| RED at the parent | `runtime/rubric/red.py::check` | After the fact | When `rubric check` runs over the spec branch |
| Branch checks | `runtime/rubric/cli.py::cmd_check` | After the fact; `spec:review` reads the result | When `spec:review` runs |
| Workflow permissions | the `permissions:` key in seven of the nine files under `.github/workflows/`; `ci.yml` and `validate.yml` set none and use the repository default | Yes, enforced by GitHub | Per job |
| Pinned actions | each `uses:` line that names an action carries a commit SHA (the two calls to the local `validate.yml` are by path) | Yes | At workflow run |

## Authentication and verification gates

Not present. No code authenticates a caller, and since v0.6.0 no code checks a session id either: `rubric decide` records the id it is given and compares it with nothing. See [user-model.md](../domain/user-model.md).

## Tokens

The code issues no token of any kind: no session, API key, reset link or signed value. `runtime/`, `scripts/` and `site/src/` were searched for token creation and signing and hold none.

| Token | Issued by | Expiry | Single use | Bound to user | Bound to purpose | Voided by | Observation |
|---|---|---|---|---|---|---|---|
| none issued by project code | n/a | n/a | n/a | n/a | n/a | n/a | none |

CI uses tokens it does not issue: the `GITHUB_TOKEN` of each run, the OIDC token `.github/workflows/docs-deploy.yml` may request (`id-token: write`) to publish to GitHub Pages, and GitHub App tokens that `.github/workflows/handbook-update.yml` mints through a pinned action from repository secrets. Their lifetime and scope are GitHub's.

## Input and field validation

- **Arguments.** `runtime/rubric/decisions.py::decide` checks the status against its list and requires `--spec`. `spec` and `ticket` must each be a single path segment (`runtime/rubric/gitutil.py::require_path_segment`) before they are used to build file names under the specs root and rubric's folders.
- **Commands to run.** The commands rubric reads from the settings file run through `/bin/sh -c` (`cmd.exe /c` on Windows) in a throwaway worktree, since they use `&&`, pipes and globs (`runtime/rubric/gitutil.py::shell`): the `setup` list, checked to be a list of strings (`runtime/rubric/settings.py::setup_commands`), `rubric.test`, `rubric.testNamed`, `rubric.testShuffled`, `rubric.coverageCommand` and each `rubric.lint` entry. All of them are read as committed at HEAD. The test names `runtime/rubric/red.py::_command` puts into `rubric.testNamed` must be plain identifiers, else it runs `rubric.test`; `rubric cached` and `rubric intake-check` run their argv with no shell (`runtime/rubric/gitutil.py::cached_run`).
- **Settings.** `runtime/rubric/settings.py::load` rejects a file that is not JSON. `runtime/rubric/batches.py::claude_args` checks the types of `goal.permissionMode`, `goal.extraArgs`, `goal.deny` and `goal.allow` (an empty `goal.deny` or `goal.allow` of any type reads as an empty list; for `goal.allow` that drops the default `Skill` rule), and refuses a `goal.extraArgs` entry that is exactly `--`, which would end the options ahead of the deny rules. `runtime/rubric/batches.py::_batch_size` refuses a batch size below 1. `runtime/rubric/files.py::gate_patterns` refuses a test-pattern list that is not a list of non-empty strings. Keys rubric does not know, `guard.testPatterns` (no fallback reads it since the shim's removal), the dropped `guard.markerWarnHours`, `guard.greenFailLimit` and `guard.verifyWarnSeconds` among them, are ignored.
- **Imported decisions.** `runtime/rubric/decisions.py::import_` checks every record's status and row, and that a `round` is a string, before appending any.
- **Baseline check.** Product names are URL-quoted before they go into the address (`scripts/eol_check.py::fetch_releases`). A release whose end-of-support date is malformed is reported as not checked.

## Rate limiting and quota

Not present as a service control. The nearest things are fixed counts: `goal.batchSize` (3) tickets per batch, and one retry after a 429 from endoflife.date with the wait capped at 120 seconds (`scripts/eol_check.py::_retry_after_seconds`).

## Content moderation

Not present. The contact form's handling belongs to the handbook's site piece and to Formspree.

## Secrets and attestation

- No secret value is in the repository. The ids in `site/astro.config.mjs`, the contact form and the IndexNow file are public by design.
- CI secrets are referenced by name only: `HANDBOOK_APP_PRIVATE_KEY` and `ORG_APP_PRIVATE_KEY` in `.github/workflows/handbook-update.yml`.
- rubric reads no secret and no credential.
- rubric's Python code imports no network library, though two tools its checks start do reach the network: semgrep with the default config `p/default` fetches its rules from the Semgrep registry (`runtime/rubric/security.py::DEFAULT_SEMGREP_CONFIG`), and osv-scanner queries the online OSV database (`runtime/rubric/security.py::_vulns`). A local rule file in `rubric.semgrepConfig` keeps semgrep offline.
- rubric's secret and static checks write their raw reports to a temporary folder outside the repository, never under it: gitleaks runs with `--redact`, and semgrep's report quotes the matched code. The secrets, duplication and API checks delete their temporary folder (the gitleaks report, jscpd's report quoting code, the merge-base schema copies) before they return, whatever the outcome (`runtime/rubric/structure.py::duplication_check`, `runtime/rubric/api.py::check`). The record keeps the file, line and rule id of each finding, never the value (`runtime/rubric/security.py::secrets_check`, `runtime/rubric/security.py::static_check`).
- Suppressions the reviewed branch adds do not hide a finding from a gating check that runs in a prepared worktree at HEAD. gitleaks, semgrep (the static check, the shown-only warnings and the layer rules), jscpd, lizard and osv-scanner get that worktree from one preparation step that puts back the merge base's ignore and config files (`.gitleaksignore`, `.gitleaks.toml` and the files it extends, `.semgrepignore`, `osv-scanner.toml`, `whitelizard.txt`, jscpd's config) and removes every `.gitignore` and `.ignore` file (`runtime/rubric/gitutil.py::prepare`, through `runtime/rubric/gitutil.py::prepared_head`). The lint check (`runtime/rubric/lint.py::lint_check`) and the coverage runs (`runtime/rubric/coverage.py::_measure`) use a plain worktree at HEAD without that step; Known limits says what the branch controls there. That step writes and deletes only real paths inside its throwaway worktree, never through a symlink the branch adds, and a folder or symlink the branch puts at `.jscpd.json` or `osv-scanner.toml` fails the check that reads it. The API check runs in the same step: buf takes its breaking rules from the base's `buf.yaml`, and oasdiff runs with an empty config, so no `.oasdiff.*` or ignore file in the repository applies (`runtime/rubric/api.py::check`). gitleaks also runs with the merge base's `.gitleaks.toml` and `.gitleaksignore` passed in, and ignores `gitleaks:allow` comments; every semgrep run, the shown-only warnings included, ignores `nosemgrep` comments, and the layer rules count only violations new since the base. Suppressions present at the merge base keep working (`runtime/rubric/security.py::secrets_check`, `runtime/rubric/security.py::deps_check`, `runtime/rubric/lint.py::layers_check`).
- No attestation or bot defense exists or is scaffolded.

## Abuse controls

Not present in the usual sense. The controls on an unattended agent are the deny rules and the after-the-fact checks above: `rubric check` reruns each ticket's RED tests at the parent of its commit, and `spec:review` grades the branch. `rubric block` is the sanctioned way out of a ticket that cannot pass, and resets only to HEAD, after proving its saved patch applies.

## Deny-by-default

The posture is allow by default. No hook runs: `plugin/hooks/` was deleted, and so was the `guard` shim a hook entry left in a user's settings once reached, so such an entry now fails to start. A goal session started through `rubric launch` or `rubric run-batches` is denied the tools in the deny list and edits to the decision store and the ticket files; every other session is denied nothing by this project.

## Third-party code on the docs site

Every page loads the Google Analytics script. Mermaid is bundled with the site at an exact version; until #417 it was imported from a public CDN. The site sets no Content-Security-Policy; GitHub Pages serves it and the repository holds no header configuration.

## Known limits

The deny rules and the review raise the cost of skipping a step in a goal run. They do not make one impossible. The session they constrain writes the Markdown it reads and can reach, through the shell, the files rubric keeps its state in. The review panel that `spec:review` runs, and the owner's reading of the diff, are the checks behind it. As of v0.6.0 these limits are known and accepted:

- **Nothing watches a ticket while it runs.** With the guard gone, no hook freezes tests at RED, checks GREEN at a stop or blocks an edit to a test. `rubric check` judges the branch after the run, and RED only at each ticket's parent commit.
- **Shell writes.** The edit rules cover the edit tools. A shell redirect into the decision store or a ticket file is not denied (`runtime/rubric/batches.py::_edit_denies` records the limit).
- **Deny rules match command text.** A call form of `decide` or `decisions import` that no pattern in `runtime/rubric/batches.py::DENY` matches runs in a goal session. A goal prompt pasted into a session started by hand gets no deny rules at all.
- **Suppressions written into code and rule files.** jscpd honours `jscpd:ignore-start` comments and lizard honours `#lizard forgives` comments, and neither has a flag to turn them off, so a branch can still hide a new clone or a new complex function that way. The layer rules file, a local `rubric.semgrepConfig` file and the `.pre-commit-config.yaml` the lint check runs (when `rubric.lint` is unset) are read from the HEAD worktree, so a branch can edit the rules that gate it. The coverage runs apply the merge base's coverage.py settings, written into the worktree as `.coveragerc` so a runner such as tox cannot drop them (`runtime/rubric/coverage.py::measure`), but another coverage tool's config (jest, nyc) and `# pragma: no cover` comments are still the branch's. The coverage command itself runs the branch's runner config and test code, so the branch can still point coverage.py at settings of its own: pytest-cov's `--cov-config` in its pytest `addopts`, or `setenv = COVERAGE_RCFILE=…` or `coverage run --rcfile=…` in its `tox.ini`, outrank the `.coveragerc` rubric writes; its tests could also rewrite the coverage data. Read a change to those files in the diff. A submodule gitlink the branch commits at `osv-scanner.toml` checks out as an empty folder, which stops osv-scanner, so dependencies is not measured and the run is flagged rather than failed (`runtime/rubric/gitutil.py::not_files` reports folders and symlinks, not gitlinks).
- **Settings are ordinary files.** A gitignored `.claude/workflow-config.json` sits in the working tree, and nothing protects it from a goal session. rubric reads its own `rubric.*` gate settings, and the `setup` commands it runs before them, as committed at HEAD (`runtime/rubric/settings.py::get`, `runtime/rubric/settings.py::setup_commands`), so an uncommitted edit to them changes nothing. Its red check and `rubric plan-check` read `rubric.testPatterns` as committed at HEAD, and only that key (`runtime/rubric/files.py::gate_patterns`), its docs-check gate and ticket checks read `docsRoot` and `specsRoot` the same way, and the ticket checks read the plan as committed too (`runtime/rubric/tickets.py::status_check`).
- **Hand-written tables.** Changed-assumption rows and Completion Status rows are Markdown the agent types. `rubric plan-check` and `rubric tally` refuse the shapes they cannot read whole, and an unusual shape they have not met can still be read short.
- **History rubric cannot see.** Checks that read git history trust it. A squashed or amended pair of commits, a rewritten branch, or a file renamed and rewritten in one commit hides what was there before.
- **The decision store is not signed.** An owner decision is bound to the content it ruled on. Someone who can write the store, or edit an exported file before an import, can add a record. Since v0.6.0 no check reads the store to decide anything; `spec:review` shows its records to the owner, flag-only.
- **Goal settings are the owner's.** `rubric launch` and `rubric run-batches` read `goal.*` from the working-tree `.claude/workflow-config.json`, which a goal session can write. They refuse a broken value and print a warning for a permission mode other than the default and for extra arguments. They do not refuse either, so read the warnings before starting a run.
- **Unusual git environments.** A relative `GIT_WORK_TREE`, a symlinked working folder that leads into another repository, and a nested untracked repository are not handled.
- **The planning evals.** The scorers for the triage and create-gate evals match prose. They can pass a wrong run and fail a correct one, so their scores are a signal for the maintainer and not a release gate.

## Gotchas for implementers

- The edit rules do not see Bash. A shell command that writes the decision store or a ticket file goes through.
- No code here checks that a goal run was started with the command `rubric launch` prints (`runtime/rubric/batches.py::launch`), so a run started another way has only the denies its own launch gave it.
- A new owner-only command needs a pattern in `runtime/rubric/batches.py::DENY` for each call form; no handler refusal backs it up.

## Accuracy audit

- 2026-11-28, at 7f9cafe. Checked each layer against the function cited; ran the guard in a throwaway repository to confirm the two behaviors behind F-005 and F-006; searched for token creation, signing and network imports in `runtime/`, `scripts/` and `site/src/`; read the `permissions:` and `secrets.` lines of every workflow; confirmed every `uses:` line in the workflows this repository owns is pinned to a commit. `gate` of the guard's review module and the tamper scan are described from their signatures and call sites. Findings raised: F-005, F-006.
- 2026-12-03, at a5d98bc, after the merge with `main`. A partial pass: only the statements that the fixes for the intake findings changed were rewritten (the owner-decision refusal, the name checks, the hooks on unreadable state, the guard's own files and the mermaid import), each checked against the code or test named. The rest of the doc was not re-verified, so `verified:` still names the earlier commit.
- 2026-12-03, at 4025e2d, after a second merge with `main`. A partial pass again: the bullet on clearing and resuming the marker follows 4025e2d, and the layer row for the guard's own files follows 04ecca2. Checked by running the shipped archive in a throwaway repository and against the marker tests v0.6.0 removed.
- 2026-12-07, at 606a0ea, ticket 512. A full pass by a read-only agent, whose report was checked against the code and the workflow files before each edit. Each mechanism row and each statement with never, always, only or no was compared with the symbol it cites, and every citation was resolved. Eight statements changed: what the owner-decision refusal reads, which workflow files set `permissions:`, the two local `uses:` lines, the sentence on identifying a caller, a hook payload that is not a JSON object, the ticket folder's protection (goal mode only), a hook error in a goal run, which the posture bullet contradicted, and the Bash calls the missing-`uv` line blocks. Some of these passages were edited by hand after the first audit and are corrected like any other claim. Mechanisms the code has and this doc gives no row, left for the owner: the refusal to clear or resume a marker from the goal session (the goal-session refusal of the guard's marker module), the RED rules, the clean rerun and the RED replay. Not checked: anything an earlier entry confirmed by running the guard, and what GitHub and Claude Code enforce on their side.
- 2026-12-12, spec guard-removal, on the working tree after 3771aa3. The guard's layers (the frozen-test gate, the goal-mode hook denies, the owner-decision refusal, the frozen-test digest, the tamper scan, the stop check and the review gate) were removed with the code, and so were the known limits and posture bullets that only described them. The deny list and the new edit rules were read against `runtime/rubric/batches.py::DENY`, `runtime/rubric/batches.py::_edit_denies` and `runtime/rubric/batches.py::claude_args`; the input checks against `runtime/rubric/decisions.py::decide`, `runtime/rubric/decisions.py::import_`, `runtime/rubric/files.py::gate_patterns` and the shim's `main`. The workflow, token, secrets and site sections were not re-checked.
- 2026-12-18, on `release/v0.6.2-prep`. A partial pass for the removal of the `guard` shim: the shim's input-validation and secrets bullets went with `runtime/ticket_guard/`, the posture paragraph says what a leftover hook entry does now, and the settings limit was read against `runtime/rubric/files.py::gate_patterns`. Nothing else was re-checked.
- 2026-12-18, at 87782b6, a rerun of `intake:document-security` after `rubric docs-drift` listed the doc as edited outside the workflow (v0.6.0's release and the removal of the `guard` shim). A full pass: each layer, each input check, the secrets and suppression bullets and each known limit were read against the symbols they cite at 87782b6; the workflow files were read again for `permissions:`, `uses:` pins and `secrets.`, and `site/astro.config.mjs` for the analytics script. Hand edits since 606a0ea were kept where the code bears them out. Corrected: the workflow count (seven of nine files set `permissions:`, after `contribution-pacing.yml` was added); the commands-to-run bullet, which named only `setup` where every configured command runs through `runtime/rubric/gitutil.py::shell`; and the token table's last column, renamed to Observation as the template has it. Added: the OIDC token of the docs deploy, and that `guard.testPatterns` is ignored now that `runtime/rubric/files.py::gate_patterns` reads only `rubric.testPatterns`. Not checked: what GitHub and Claude Code enforce on their side. Observations: none recorded, since this repository has no `docs/intake-observations/` folder; the Gotchas section keeps its hand-written bullets and has no markers.
