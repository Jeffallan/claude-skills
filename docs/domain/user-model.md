---
command: intake:document-user-model
verified: 57c998f5
sources: [runtime/rubric/batches.py, runtime/rubric/actions.py, runtime/rubric/decisions.py, runtime/rubric/cli.py]
related: [architecture/api-reference.md, architecture/data-model.md, domain/features.md, security/security.md, security/authorization.md, system-description.md]
---
# Caller Model

The code has no user accounts, no sign-up, no login and no stored identity. The docs site is static and rubric is a local program. Until v0.5.4 the ticket guard told two kinds of caller apart by its marker's `mode` and by the Claude Code session that claimed the marker; v0.6.0 removed the guard, its marker and its hooks, so no code reads a caller's mode or session to decide anything. One distinction is left, and it lives in the arguments of the `claude` process, not in rubric: a session started from the command `rubric launch` prints, from the arguments of a goal action `rubric next --json` lists, or by `rubric run-batches`, runs with deny rules, and any other session runs without them. Neither `rubric launch` nor `rubric next` starts a session.

**Sources of truth:** `runtime/rubric/batches.py::claude_args` (the flags a goal session gets; `runtime/rubric/actions.py::_spec_actions` reads its settings as committed at HEAD), `runtime/rubric/batches.py::DENY` and `runtime/rubric/batches.py::_edit_denies` (what it may not do), `runtime/rubric/decisions.py::decide` (the session id a decision records).

## Representations

| Representation | Shape | Where used | Enforced |
|---|---|---|---|
| Goal session | a `claude` process started with the `--disallowedTools` rules of `runtime/rubric/batches.py::claude_args` | Claude Code refuses it the denied tools: pushes, tags, history rewrites, `git config`, pull request and issue writes, `rubric decide`, `rubric decisions import` and their `guard` forms (kept after the shim's removal, because an older plugin version's `guard.pyz` in the plugin cache writes the same store), and edits under `text.ticketsDir` through the repo-relative rule `Edit(./<text.ticketsDir>/**)` (`runtime/rubric/batches.py::_edit_denies`, whose folder `runtime/rubric/batches.py::tickets_dir` refuses when absolute, holding a `..` part or naming the root). Edits to the decision store under `<git-common-dir>/ticket-guard/` are no longer denied | By Claude Code's permission system, not by rubric. The full list is in [authorization.md](../security/authorization.md) |
| Decision author | `session_id` on a decision record | Recorded with where it came from (`session_source`); nothing compares it with anything | Not enforced; `unknown` when none is found |

The workflow's documents speak of an "owner" who answers questions and rules on review rows. The code has no representation of the owner. An owner is a caller whose session was not started with the goal deny rules.

## Identity

There is no stable key for a person. The only identifier is the Claude Code session id, which `rubric decide` takes from `--session`, else from `CLAUDE_SESSION_ID` or `CLAUDE_CODE_SESSION_ID` in its environment (`runtime/rubric/decisions.py::caller_sessions`), and records with where it came from. A command-line caller has no identity beyond that, and may have none. The id is taken as given.

## Lifecycle state machine

Callers have no lifecycle, and since v0.6.0 no marker gives one to a session. A `marker.json` a v0.5.4 guard left in the git directory grants and refuses nothing: `rubric spec-status` warns that it is there (`runtime/rubric/cli.py::cmd_spec_status`).

## Blocking states

None. No caller can be deactivated, suspended or locked out, and there are no credentials to outlive such a state. A goal session's deny rules last as long as that `claude` process.

## Completeness and validation rules

None apply to a caller.

## Account lifecycle

There are no accounts to create, verify, suspend or delete.

## Gotchas for implementers

- "Attended" and "goal" describe how a ticket is being run. No rubric code can tell them apart: the difference is only in the flags the `claude` process was started with.
- A session id is taken as given. Nothing ties it to a real session.
- A goal run started without the command `rubric launch` prints, the arguments of a `rubric next --json` goal action, or `rubric run-batches` gets none of the deny rules.
- The ticket-folder rule is relative to the folder `claude` starts in. `rubric launch` prefixes its command with `cd` to the checkout root (`runtime/rubric/batches.py::CD_TOP`); a caller who runs the arguments from `rubric next --json` some other way has to start `claude` from the root, or the rule names the wrong folder.

## Accuracy audit

- 2026-11-28, at cc3a4af. `runtime/`, `scripts/` and `site/src/` were searched for login, password, token, session and role handling; the only hits are the session id fields described here and the tokens CI mints in `.github/workflows/handbook-update.yml`. Each transition row was checked against the function it cites and against the operation ids in `docs/architecture/api-reference.md`. Findings raised: none; the open transitions are assessed by `intake:document-authorization`.
- 2026-12-03, at a5d98bc, after the merge with `main`. A partial pass: only the statements that the fixes for the intake findings changed were rewritten (the mode and decision-author rows, the owner sentence and the identity paragraph), each checked against the code or test named. The rest of the doc was not re-verified, so `verified:` still names the earlier commit.
- 2026-12-03, at 4025e2d, after a second merge with `main`. A partial pass again: the two transition rows for resuming and clearing a goal-mode marker follow 4025e2d. Checked by running the shipped archive in a throwaway repository and against the marker tests v0.6.0 removed.
- 2026-12-07, at 606a0ea, ticket 512. A pass over the guard modules by a read-only agent, whose report was checked against the guard's marker module and the guard's decisions module before each edit. Eight statements changed: the third refusal of owner decisions (a caller with no known session once the repository has run in goal mode), the owner sentence that follows from it, the session id a command reads from its environment, the No marker row, the branch condition on a claim, the plan file left out of the clean-tree check, the blocking-states sentence and the validation sentence, which contradicted the resume row above it. Not checked again: the search of `scripts/` and `site/src/` for login and token handling from the first audit.
- 2026-12-12, spec guard-removal, on the working tree after 3771aa3. The marker's mode, claim and lifecycle were removed with the ticket guard; the doc now records the one caller distinction left, the deny rules of a goal launch, read against `runtime/rubric/batches.py::claude_args`, `runtime/rubric/batches.py::DENY` and `runtime/rubric/batches.py::_edit_denies`, and the session id `runtime/rubric/decisions.py::decide` records. `runtime/rubric/` was searched for `marker`, `mode` and `session`: only `runtime/rubric/cli.py::cmd_spec_status` names the marker, to warn about it.
- 2026-12-18, at 87782b6, a rerun after `rubric docs-drift` reported the doc as edited outside the workflow since 606a0ea and citing `runtime/rubric/batches.py::DENY` twice. The change to `DENY` since then is its comments: the `guard` call forms stay because an older plugin version's `guard.pyz` writes the same decision store, which the Goal session row now says. `runtime/rubric/batches.py::claude_args`, `runtime/rubric/batches.py::_edit_denies`, `runtime/rubric/decisions.py::decide` and `runtime/rubric/decisions.py::caller_sessions` were read again at HEAD, and the session sources (`--session`, then `CLAUDE_SESSION_ID` or `CLAUDE_CODE_SESSION_ID`, else `unknown`) still hold. Two sentences said `rubric launch` starts a session; it prints the command, so the intro and the last gotcha now say a session started from that command. The `uv` refusal #563 added to `rubric launch` and `rubric run-batches` gives no caller a new distinction. Not checked again: the search of `scripts/` and `site/src/` for login and token handling from the first audit. Observations recorded: none (this repository's intake predates observation files).
- 2026-12-19, at 57c998f5, a rerun after `rubric docs-drift` reported the doc citing `runtime/rubric/batches.py::claude_args`, `runtime/rubric/batches.py::DENY` and `runtime/rubric/batches.py::_edit_denies`, changed since 87782b6 (not on this branch, so its tree was compared). Read again at HEAD: `DENY` (it gained `Bash(git config:*)`, which the Goal session row already listed), `_edit_denies`, the new `runtime/rubric/batches.py::tickets_dir`, `claude_args` (it now takes an optional commit to read settings from, and can collect warnings instead of printing them) and its callers `runtime/rubric/batches.py::launch`, `runtime/rubric/batches.py::run_batches` and `runtime/rubric/actions.py::_spec_actions`. Changed: the Goal session row no longer claims edits under `<git-common-dir>/ticket-guard/` are denied (commit 50be593f dropped that rule on purpose, and `docs/GOAL_RUNS.md` says why: no check reads the store since v0.6.0) and now names the repo-relative ticket-folder rule and the values it refuses; the intro and the last gotcha add the goal actions of `rubric next --json`, whose arguments carry the same deny rules; a new gotcha notes that the ticket-folder rule depends on where `claude` starts. Two of these are earlier hand edits (the Goal session row and the gotcha from the 2026-12-18 rerun), corrected because the code no longer bears them out. `runtime/rubric/decisions.py` is unchanged since 87782b6, so the Identity section stands. Not checked again: the search of `scripts/` and `site/src/` for login and token handling from the first audit. Observations recorded: none.
