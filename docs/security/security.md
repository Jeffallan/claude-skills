---
command: intake:document-security
verified: 7f9cafe
sources: [runtime/ticket_guard/hooks.py, runtime/ticket_guard/marker.py, runtime/ticket_guard/decisions.py, runtime/ticket_guard/batches.py, runtime/ticket_guard/runs.py, runtime/ticket_guard/cli.py, plugin/hooks/hooks.json, .github/workflows/*.yml, site/astro.config.mjs]
related: [architecture/data-model.md, architecture/api-reference.md, domain/user-model.md, architecture/external-integrations.md, security/authorization.md, operations/configuration.md, system-description.md]
---
# Security Mechanisms

Nothing in this repository serves requests. The guard is a local program that runs with the user's own rights, the docs site is static files on GitHub Pages, and the scripts run on a maintainer's machine or in CI. The controls that exist are guardrails on an AI agent working unattended, plus ordinary CI hygiene. This doc describes those mechanisms; the per-operation matrix is written by `intake:document-authorization`.

**Sources of truth (read these if this doc and the code disagree):**
- `runtime/ticket_guard/hooks.py`: the synchronous gate on edit tools, and the stop check.
- `plugin/hooks/hooks.json`: which events reach the guard, and what happens when `uv` is missing.
- `runtime/ticket_guard/batches.py::DENY`: the tools a headless goal run is denied.
- `runtime/ticket_guard/runs.py::green` and `runtime/ticket_guard/boundary.py::scan`: the after-the-fact checks.
- `.github/workflows/`: the permissions and secrets of each CI job.

> Related: the [data model](../architecture/data-model.md) (the files the guard keeps) and the [caller model](../domain/user-model.md).

## Defense layers at a glance

| Layer | Where | Authoritative? | Enforced |
|---|---|---|---|
| Frozen-test gate | `runtime/ticket_guard/hooks.py::pre_tool_use` | Yes for the four edit tools; not for Bash | Before each Write, Edit, MultiEdit or NotebookEdit while a claimed marker exists |
| Goal-mode deny of ticket files | `runtime/ticket_guard/hooks.py::pre_tool_use` | Yes for the edit tools | When `text.ticketsDir` is set and the mode is `goal` |
| Goal-mode deny of the guard's own files | `runtime/ticket_guard/hooks.py::pre_tool_use` | Yes for the edit tools; not for Bash: a shell write to those files is outside the guard | When the mode is `goal` |
| Tool deny list | `runtime/ticket_guard/batches.py::DENY` | Yes, enforced by Claude Code, for sessions `guard run-batches` starts | For the whole headless session |
| Owner-decision refusal | `runtime/ticket_guard/decisions.py::_refuse_goal` | Yes for a run that follows the commands: it reads the marker and the session ids in the evidence, which are taken as given | When `guard decide` or `guard decisions import` runs |
| Frozen-test digest | `runtime/ticket_guard/runs.py::green` | After the fact | At each GREEN run, including the stop hook's |
| Tamper scan and evidence summary | `runtime/ticket_guard/boundary.py::tamper_scan`, `runtime/ticket_guard/boundary.py::summary` | After the fact | When `ticket:complete` runs them |
| Stop check | `runtime/ticket_guard/hooks.py::stop` | Yes up to `guard.greenFailLimit` blocks, then it lets go | When a goal-mode session stops |
| Review gate | `runtime/ticket_guard/review.py::gate` | Yes for `spec:complete`, which calls it | Before a spec is completed |
| Workflow permissions | each file under `.github/workflows/` | Yes, enforced by GitHub | Per job |
| Pinned actions | each `uses:` line carries a commit SHA | Yes | At workflow run |

## Authentication and verification gates

Not present. No code identifies a caller. The guard's hooks trust the `session_id` in the payload Claude Code sends, and the command line trusts whoever runs it. See [user-model.md](../domain/user-model.md).

## Tokens

The code issues no token of any kind: no session, API key, reset link or signed value. `runtime/`, `scripts/` and `site/src/` were searched for token creation and signing and hold none.

| Token | Issued by | Expiry | Single use | Bound to user | Bound to purpose | Voided by | Finding |
|---|---|---|---|---|---|---|---|
| none issued by project code | n/a | n/a | n/a | n/a | n/a | n/a | none |

CI uses tokens it does not issue: the `GITHUB_TOKEN` of each run, and GitHub App tokens that `.github/workflows/handbook-update.yml` mints through a pinned action from repository secrets. Their lifetime and scope are GitHub's.

## Input and field validation

- **Arguments.** argparse checks the choices for `--mode` and `--type`; `runtime/ticket_guard/decisions.py::decide` checks the status. `spec` and `ticket` must each be a single path segment (`runtime/ticket_guard/gitutil.py::require_path_segment`) before they are used to build file names under the guard's folder and the specs root.
- **Commands to run.** `guard run red` and `guard run green` run the command they are given. `runtime/ticket_guard/cli.py::_command` rejects one malformed shape (a shell with `-c` followed by several words). The `setup` list in the settings file is checked to be a list of strings and then run in a shell (`runtime/ticket_guard/boundary.py::_setup_commands`).
- **Settings.** `runtime/ticket_guard/settings.py::load` rejects a file that is not JSON, and the hooks treat that as unreadable guard state. `runtime/ticket_guard/batches.py::claude_args` checks the types of `goal.permissionMode` and `goal.extraArgs`.
- **Hook payloads.** `runtime/ticket_guard/cli.py::cmd_hook` accepts any JSON object and treats anything else as no payload.
- **Imported decisions.** `runtime/ticket_guard/decisions.py::import_` checks every record's status and row before appending any.
- **Baseline check.** Product names are URL-quoted before they go into the address (`scripts/eol_check.py::fetch_releases`). A release whose end-of-support date is malformed is reported as not checked.

## Rate limiting and quota

Not present as a service control. The nearest things are fixed counts: `guard.greenFailLimit` (3) stop blocks per ticket, `goal.batchSize` (3) tickets per batch, and one retry after a 429 from endoflife.date with the wait capped at 120 seconds (`scripts/eol_check.py::_retry_after_seconds`).

## Content moderation

Not present. The contact form's handling belongs to the handbook's site piece and to Formspree.

## Secrets and attestation

- No secret value is in the repository. The ids in `site/astro.config.mjs`, the contact form and the IndexNow file are public by design.
- CI secrets are referenced by name only: `HANDBOOK_APP_PRIVATE_KEY` and `ORG_APP_PRIVATE_KEY` in `.github/workflows/handbook-update.yml`.
- The guard reads no secret and no credential.
- No attestation or bot defense exists or is scaffolded.

## Abuse controls

Not present in the usual sense. The controls on an unattended agent are the deny list, the frozen-test gate and the after-the-fact checks above. `guard block` is the sanctioned way out of a ticket that cannot pass.

## Deny-by-default

The posture is allow by default. With no marker, every hook exits at once and nothing is checked. With a marker, only the frozen files, the ticket folder and, in goal mode, the guard's own folders are protected, and only against the four edit tools. Three behaviors follow from stated intent:

- A hook that hits an error of its own lets the tool call through: `runtime/ticket_guard/cli.py::cmd_hook` prints the error and exits 0. Unreadable guard state is the exception. When the marker, an evidence file or the settings file cannot be read, PreToolUse denies the edit and Stop blocks once.
- When `uv` is missing while a marker exists, the shell line in `plugin/hooks/hooks.json` blocks edits and blocks one stop per ticket, then lets the next stop through with a message that GREEN was not checked.
- The owner can clear the marker, or resume it in another mode, from another session or a terminal. The session that runs a ticket in goal mode cannot do either itself, except to clear the marker once the ticket's commit exists.

## Third-party code on the docs site

Every page loads the Google Analytics script. Mermaid is bundled with the site at an exact version; until #417 it was imported from a public CDN. The site sets no Content-Security-Policy; GitHub Pages serves it and the repository holds no header configuration.

## Gotchas for implementers

- The frozen-test gate does not see Bash. A shell command that rewrites a test file is caught only at the next GREEN and by the tamper scan.
- The owner-decision refusal reads the marker and the goal-mode history in the evidence. In a repository that has never run in goal mode it does not apply, by design: that is the attended case.
- In an attended session hooks fail open on errors of their own; in a goal run they block, as they do on unreadable guard state in either mode. A blocked stop is blocked once, and the stop check gives up after the limit. A report from a run where either happened is unverified, as the owner's `docs/GOAL_RUNS.md` says.
- The deny list is passed only to sessions that `guard run-batches` starts. A goal run started another way gets its denies from the launch command the owner's docs give, which no code here enforces.

## Accuracy audit

- 2026-11-28, at 7f9cafe. Checked each layer against the function cited; ran the guard in a throwaway repository to confirm the two behaviors behind F-005 and F-006; searched for token creation, signing and network imports in `runtime/`, `scripts/` and `site/src/`; read the `permissions:` and `secrets.` lines of every workflow; confirmed every `uses:` line in the workflows this repository owns is pinned to a commit. `runtime/ticket_guard/review.py::gate` and the tamper scan are described from their signatures and call sites. Findings raised: F-005, F-006.
- 2026-12-03, at a5d98bc, after the merge with `main`. A partial pass: only the statements that the fixes for the intake findings changed were rewritten (the owner-decision refusal, the name checks, the hooks on unreadable state, the guard's own files and the mermaid import), each checked against the code or test named. The rest of the doc was not re-verified, so `verified:` still names the earlier commit.
- 2026-12-03, at 4025e2d, after a second merge with `main`. A partial pass again: the bullet on clearing and resuming the marker follows 4025e2d, and the layer row for the guard's own files follows 04ecca2. Checked by running the shipped archive in a throwaway repository and against `runtime/tests/test_guard_marker.py`.
