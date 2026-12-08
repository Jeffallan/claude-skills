---
command: intake:document-security
verified: 606a0ea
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
| Frozen-test gate | `runtime/ticket_guard/hooks.py::pre_tool_use` | Yes for the four edit tools; not for Bash. A later ticket's edit that only adds lines to a file an earlier ticket froze passes; one that changes or removes a recorded line is denied or asked | Before each Write, Edit, MultiEdit or NotebookEdit while a claimed marker exists |
| Goal-mode deny of ticket files | `runtime/ticket_guard/hooks.py::pre_tool_use` | Yes for the edit tools | When `text.ticketsDir` is set and the mode is `goal` |
| Goal-mode deny of the guard's own files | `runtime/ticket_guard/hooks.py::pre_tool_use` | Yes for the edit tools; not for Bash: a shell write to those files is outside the guard | When the mode is `goal` |
| Tool deny list | `runtime/ticket_guard/batches.py::DENY` | Yes, enforced by Claude Code, for sessions `guard run-batches` starts and sessions started with the command `guard launch` prints | For the whole headless session |
| Owner-decision refusal | `runtime/ticket_guard/decisions.py::_refuse_goal` | Yes for a run that follows the commands: it reads the marker, the caller's session ids (the `--session` flag and the environment) and the goal-mode sessions in the evidence of every worktree, all taken as given; a caller with no known session is refused once the clone has run in goal mode | When `guard decide` or `guard decisions import` runs |
| Frozen-test digest | `runtime/ticket_guard/runs.py::green` | After the fact | At each GREEN run, including the stop hook's |
| Tamper scan and evidence summary | `runtime/ticket_guard/boundary.py::tamper_scan`, `runtime/ticket_guard/boundary.py::summary` | After the fact | When `ticket:complete` runs them |
| Stop check | `runtime/ticket_guard/hooks.py::stop` | Yes up to `guard.greenFailLimit` blocks, then it lets go | When a goal-mode session stops |
| Review gate | `runtime/ticket_guard/review.py::gate` | Yes for `spec:complete`, which calls it | Before a spec is completed |
| Workflow permissions | the `permissions:` key in six of the eight files under `.github/workflows/`; `ci.yml` and `validate.yml` set none and use the repository default | Yes, enforced by GitHub | Per job |
| Pinned actions | each `uses:` line that names an action carries a commit SHA (the two calls to the local `validate.yml` are by path) | Yes | At workflow run |

## Authentication and verification gates

Not present. No code authenticates a caller. The guard's hooks trust the `session_id` in the payload Claude Code sends, and the command line trusts whoever runs it, apart from the unauthenticated session checks in the Owner-decision refusal row above and under Deny-by-default. See [user-model.md](../domain/user-model.md).

## Tokens

The code issues no token of any kind: no session, API key, reset link or signed value. `runtime/`, `scripts/` and `site/src/` were searched for token creation and signing and hold none.

| Token | Issued by | Expiry | Single use | Bound to user | Bound to purpose | Voided by | Finding |
|---|---|---|---|---|---|---|---|
| none issued by project code | n/a | n/a | n/a | n/a | n/a | n/a | none |

CI uses tokens it does not issue: the `GITHUB_TOKEN` of each run, and GitHub App tokens that `.github/workflows/handbook-update.yml` mints through a pinned action from repository secrets. Their lifetime and scope are GitHub's.

## Input and field validation

- **Arguments.** argparse checks the choices for `--mode` and `--type`; `runtime/ticket_guard/decisions.py::decide` checks the status. `spec` and `ticket` must each be a single path segment (`runtime/ticket_guard/gitutil.py::require_path_segment`) before they are used to build file names under the guard's folder and the specs root.
- **Commands to run.** `guard run red` and `guard run green` run the command they are given. `runtime/ticket_guard/cli.py::_command` rejects one malformed shape (a shell with `-c` followed by several words). The `setup` list in the settings file is checked to be a list of strings and then run in a shell (`runtime/ticket_guard/boundary.py::_setup_commands`).
- **Settings.** `runtime/ticket_guard/settings.py::load` rejects a file that is not JSON, and the hooks treat that as unreadable guard state. `runtime/ticket_guard/batches.py::claude_args` checks the types of `goal.permissionMode`, `goal.extraArgs`, `goal.deny` and `goal.allow` (an empty `goal.deny` or `goal.allow` of any type reads as an empty list; for `goal.allow` that drops the default rule for the ticket-guard skill), and refuses a `goal.extraArgs` entry that is exactly `--`, which would end the options ahead of the deny rules. `runtime/ticket_guard/batches.py::_batch_size` refuses a batch size below 1.
- **Hook payloads.** `runtime/ticket_guard/cli.py::cmd_hook` accepts any JSON object and treats anything else as a hook error (see Deny-by-default).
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

The posture is allow by default. With no marker, every hook exits at once and nothing is checked. With a marker, only the frozen files and, in goal mode, the ticket folder (when `text.ticketsDir` is set) and the guard's own folders are protected, and only against the four edit tools. Three behaviors follow from stated intent:

- In an attended session, a hook that hits an error of its own lets the tool call through: `runtime/ticket_guard/cli.py::cmd_hook` prints the error and exits 0. In a goal run the same error blocks (`runtime/ticket_guard/hooks.py::goal_run`). Unreadable guard state blocks in either mode. When the marker or an evidence file cannot be read, or the settings file does not parse, PreToolUse denies the call (an unreadable marker denies Bash calls as well as edits) and Stop blocks once per fault.
- When `uv` is missing while a marker exists, the shell line in `plugin/hooks/hooks.json` blocks edits and Bash calls, and blocks one stop per ticket, then lets the next stop through with a message that GREEN was not checked.
- The owner can clear the marker, or resume it in another mode, from another session or a terminal. The session that runs a ticket in goal mode cannot do either itself, except to clear the marker once the ticket's commit exists. After that commit it cannot start the ticket again while the commit's change stands; the owner does that from an attended session (`runtime/ticket_guard/marker.py::_refuse_committed`).

## Third-party code on the docs site

Every page loads the Google Analytics script. Mermaid is bundled with the site at an exact version; until #417 it was imported from a public CDN. The site sets no Content-Security-Policy; GitHub Pages serves it and the repository holds no header configuration.

## Known limits

The guard raises the cost of skipping a step in a goal run. It does not make one impossible. The session it constrains writes the Markdown it reads and can reach the files it keeps its state in. The review panel that `spec:review` runs, and the owner's reading of the diff, are the checks behind it. As of v0.6.0 these limits are known and accepted:

- **Tests that only gain lines.** A later ticket may add lines to a test file an earlier ticket recorded. The scan flags a changed or removed recorded line. It does not judge whether an added line disables a test.
- **Test detection is by pattern.** The scan finds test cases, skip markers and assertions by text patterns. Unusual declaration forms and assertion helpers are missed, and a helper file under a test folder can be flagged by mistake.
- **Guard state is ordinary files.** The marker and a gitignored `.claude/workflow-config.json` sit in the working tree. In goal mode the edit hooks protect the guard's own folders, and from the edit tools only. They do not protect the config file, and they do not judge a shell command. A setting other than the test patterns is read live during a ticket.
- **Hooks follow the marker.** The hooks act for the session that claimed the marker, on the branch the ticket started on. Work in another session or on another branch is not checked by them, and the first session to send a hook claims an unclaimed marker.
- **Amendments to frozen tests.** A write to a frozen test file is recorded as an amendment by file name. The record is not tied to a request or to what was written.
- **Who is calling.** The refusals that keep a goal session from owner commands read the session ids the caller supplies and take them as given: the decision commands read the `--session` option, the environment and the marker together, and the marker commands read the environment. A caller that presents another id is not recognised as the goal session.
- **Headless batches.** `guard run-batches` does not check whether it was started from inside a goal run. Its deny rules for owner commands match the guard's usual invocation names only.
- **Hand-written tables.** Changed-assumption rows, Completion Status rows and docs waiver lists are Markdown the agent types. The gate refuses the shapes it cannot read whole, and an unusual shape it has not met can still be read short.
- **History the guard cannot see.** Checks that read git history trust it. A squashed or amended pair of commits, a rewritten branch, or a file renamed and rewritten in one commit hides what was there before.
- **The decision store is not signed.** An owner decision is bound to the content it ruled on. Someone who can write the store, or edit an exported file before an import, can add a record. A record from an older version counts by ID alone for a finding, a PR-feedback row or a Blocked ticket, and prints a warning. It never counts for a changed-assumption row.
- **The rollup's Status column.** The gate reads the status the rollup carries. It does not re-run the verifier.
- **Commits inside a ticket.** A change made after the tamper scan and placed in the ticket's own commit is not scanned again. A goal session may also open a ticket in attended mode.
- **The unrelated-failure check on RED.** The check runs only for plain pytest and unittest commands. A bare `uv run` or `poetry run` before such a command is recognised too. Any other wrapped command (`uv run` with an option, `make`, `sh -c`, a path to an interpreter) is accepted unchecked, and the summary says `failed tests: not checked`. A plain command whose output the guard cannot read for failed tests is recorded the same way. The guard reads only the text of a plain command. A local script named `pytest`, or a setting outside the command that moves the runner to another folder, goes unseen.
- **Commits between tickets.** A commit a goal session makes between two tickets is not checked by the tamper scan. The next ticket starts from that commit, so its scan compares against a tree that already holds the change. The start refusal for a committed ticket reads only that ticket's own attempts and the commits that carry its trailer. It counts every recorded attempt of the id, whichever spec the start command names. Its check for a revert leaves out the `implementation-plan.md` and `assumptions.md` of the spec each attempt recorded, so a change a ticket made to those two files does not keep the ticket refused.
- **Goal settings are the owner's.** `guard launch` and `guard run-batches` read `goal.*` from the working-tree `.claude/workflow-config.json`, which a goal session can write. They refuse a broken value and print a warning for a permission mode other than the default and for extra arguments. They do not refuse either, so read the warnings before starting a run.
- **Unusual git environments.** A relative `GIT_WORK_TREE`, a symlinked working folder that leads into another repository, and a nested untracked repository are not handled.
- **The planning evals.** The scorers for the triage and create-gate evals match prose. They can pass a wrong run and fail a correct one, so their scores are a signal for the maintainer and not a release gate.

## Gotchas for implementers

- The frozen-test gate does not see Bash. A shell command that rewrites a test file is caught only at the next GREEN and by the tamper scan, whose `frozen-test-changed` flag covers a file an earlier ticket froze. The GREEN comparison accepts a changed file that has an amendment on record.
- The rule for an earlier ticket's file holds its recorded lines only: an added line that disables a recorded test (an early return, a second definition with the same name, quote marks around a test) is not caught by it.
- The owner-decision refusal reads the marker and the goal-mode history in the evidence. In a repository that has never run in goal mode it does not apply, by design: that is the attended case.
- In an attended session hooks fail open on errors of their own; in a goal run they block, as they do on unreadable guard state in either mode. A blocked stop is blocked once, and the stop check gives up after the limit. A report from a run where either happened is unverified, as the owner's `docs/GOAL_RUNS.md` says.
- The deny list is passed to sessions that `guard run-batches` starts, and `guard launch` prints it in the command the owner runs (`runtime/ticket_guard/batches.py::launch`). No code here checks that a goal run was started with that command, so a run started another way has only the denies its own launch gave it.

## Accuracy audit

- 2026-11-28, at 7f9cafe. Checked each layer against the function cited; ran the guard in a throwaway repository to confirm the two behaviors behind F-005 and F-006; searched for token creation, signing and network imports in `runtime/`, `scripts/` and `site/src/`; read the `permissions:` and `secrets.` lines of every workflow; confirmed every `uses:` line in the workflows this repository owns is pinned to a commit. `runtime/ticket_guard/review.py::gate` and the tamper scan are described from their signatures and call sites. Findings raised: F-005, F-006.
- 2026-12-03, at a5d98bc, after the merge with `main`. A partial pass: only the statements that the fixes for the intake findings changed were rewritten (the owner-decision refusal, the name checks, the hooks on unreadable state, the guard's own files and the mermaid import), each checked against the code or test named. The rest of the doc was not re-verified, so `verified:` still names the earlier commit.
- 2026-12-03, at 4025e2d, after a second merge with `main`. A partial pass again: the bullet on clearing and resuming the marker follows 4025e2d, and the layer row for the guard's own files follows 04ecca2. Checked by running the shipped archive in a throwaway repository and against `runtime/tests/test_guard_marker.py`.
- 2026-12-07, at 606a0ea, ticket 512. A full pass by a read-only agent, whose report was checked against the code and the workflow files before each edit. Each mechanism row and each statement with never, always, only or no was compared with the symbol it cites, and every citation was resolved. Eight statements changed: what the owner-decision refusal reads, which workflow files set `permissions:`, the two local `uses:` lines, the sentence on identifying a caller, a hook payload that is not a JSON object, the ticket folder's protection (goal mode only), a hook error in a goal run, which the posture bullet contradicted, and the Bash calls the missing-`uv` line blocks. Some of these passages were edited by hand after the first audit and are corrected like any other claim. Mechanisms the code has and this doc gives no row, left for the owner: the refusal to clear or resume a marker from the goal session (`runtime/ticket_guard/marker.py::refuse_goal_session`), the RED rules, the clean rerun and the RED replay. Not checked: anything an earlier entry confirmed by running the guard, and what GitHub and Claude Code enforce on their side.
