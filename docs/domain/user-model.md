---
command: intake:document-user-model
verified: 606a0ea
sources: [runtime/ticket_guard/marker.py, runtime/ticket_guard/hooks.py, runtime/ticket_guard/decisions.py]
related: [architecture/api-reference.md, architecture/data-model.md, domain/features.md, security/security.md, security/authorization.md, system-description.md]
---
# Caller Model

The code has no user accounts, no sign-up, no login and no stored identity. The docs site is static and the guard is a local program. The guard does tell two kinds of caller apart, by the marker's `mode` and by which Claude Code session claimed the marker, and this doc records those two distinctions because the access matrix needs them as columns.

**Sources of truth:** `runtime/ticket_guard/marker.py::for_hook` (which session a hook acts for), `runtime/ticket_guard/marker.py::MODES`, `runtime/ticket_guard/decisions.py::_refuse_goal` (the refusal of owner decisions for a goal run).

## Representations

| Representation | Shape | Where used | Enforced |
|---|---|---|---|
| Mode | `mode` in the marker: `attended` or `goal` | Hooks deny in goal mode where they ask in attended mode; `guard decide` and `guard decisions import` refuse in goal mode, and stay refused for a session that held a goal-mode marker after that marker ends, and for a caller whose session is unknown once the repository has run in goal mode; `guard test-files --set` refuses while a ticket runs in goal mode (`runtime/ticket_guard/files.py::set_patterns`), and the full list is in [authorization.md](../security/authorization.md) | In the guard, from the marker and from the session ids the evidence holds for goal-mode markers |
| Claiming session | `session_id` in the marker | Hooks act only for the session whose id matches | In the guard, from the id in the hook payload |
| Decision author | `session_id` on a decision record | Recorded with where it came from (`session_source`), and compared with the sessions that ran in goal mode | In `_refuse_goal`; `unknown` when none is found |

The workflow's documents speak of an "owner" who answers questions and rules on review rows. The code has no representation of the owner. An owner is a caller with no goal-mode marker in place whose session never held one in the repository, and whose session id is known if the repository has ever run in goal mode.

## Identity

There is no stable key for a person. The only identifier is the Claude Code session id, which arrives in a hook's JSON payload (`runtime/ticket_guard/hooks.py::_edit_target`) and is written to the marker by the first hook call after `guard marker start` (`runtime/ticket_guard/marker.py::claim`). Commands read it from the environment (`runtime/ticket_guard/marker.py::caller_sessions`), and `guard marker start` records it in the evidence. A command-line caller has no identity beyond the session id its environment gives it, and may have none: `guard decide` takes a session id from `--session`, then the environment, then the marker, and records it with where it came from. The id is taken as given.

## Lifecycle state machine

Callers have no lifecycle. The marker has one, and it decides what a caller's session may do.

```mermaid
stateDiagram-v2
  [*] --> Unclaimed: guard marker start
  Unclaimed --> Claimed: first hook call of a session
  Claimed --> Unclaimed: guard marker start (same ticket, resume)
  Claimed --> [*]: guard marker clear / guard block
  Unclaimed --> [*]: guard marker clear / guard block
```

### States

| State | Runtime condition | What it grants | Where defined |
|---|---|---|---|
| No marker | `marker.json` absent | Every hook stands down; no command is refused on account of the caller, except the two owner-decision commands for a session that ran in goal mode or whose session is unknown after a goal run, and a fresh start of a ticket that already has its commit, which is refused in goal mode and for a session that ran the ticket in goal mode | `runtime/ticket_guard/marker.py::read` |
| Unclaimed | marker present, `session_id` empty | The next hook call on the marker's branch claims it for its session | `runtime/ticket_guard/marker.py::for_hook` |
| Claimed | marker present, `session_id` set | Hooks enforce for that session only, on the marker's branch | `runtime/ticket_guard/marker.py::for_hook` |

### Transitions

| From | To | Trigger | Routes | Who may call | Mechanism |
|------|----|---------|--------|--------------|-----------|
| No marker | Unclaimed | start | OP-001 | any caller, on a clean tree (the spec's `implementation-plan.md` aside); a ticket that already has its commit, and has not been reverted, only from an attended session that did not run it in goal mode | `runtime/ticket_guard/marker.py::start` |
| Unclaimed | Claimed | a hook fires | OP-027 to OP-030 | the first session whose hook runs | `runtime/ticket_guard/marker.py::claim` |
| Claimed | Unclaimed | start again for the same ticket and branch; also sets the mode | OP-001 | any caller, except that the session running the ticket in goal mode cannot resume it as attended | `runtime/ticket_guard/marker.py::start` |
| any | No marker | clear | OP-003 | any caller, except the session running the ticket in goal mode before the ticket's commit | `runtime/ticket_guard/marker.py::clear` |
| any | No marker | block the marker's ticket | OP-006 | any caller | `runtime/ticket_guard/block.py::block` |

No transition names an actor allowed to make it; three name one who is not (the fresh start of a committed ticket, the resume and the clear), as the rows above say. The authorization doc written by `intake:document-authorization` weighs these rows against the access invariants.

## Blocking states

None. No caller can be deactivated, suspended or locked out, and there are no credentials to outlive such a state. Goal mode restricts a session. The marker's mode lasts for the ticket in progress, and the refusal of the two owner-decision commands stays with the session afterwards (`runtime/ticket_guard/decisions.py::_refuse_goal`); neither is a state of an account.

## Completeness and validation rules

None apply to a caller. `guard marker start` validates the mode against `MODES`. About who calls it, it checks two things: a resume as attended is refused for the session running the ticket in goal mode, and a fresh start of a ticket that already has its commit is refused in goal mode and for a session that ran the ticket in goal mode (a ticket whose commit was reverted counts as having none, and the spec's `implementation-plan.md` and `assumptions.md` are left out of that check; an id another spec used in this clone counts as committed, and the owner starts it from an attended session; `runtime/ticket_guard/marker.py::_refuse_committed`) (`runtime/ticket_guard/marker.py::refuse_goal_session`).

## Account lifecycle

There are no accounts to create, verify, suspend or delete.

## Gotchas for implementers

- "Attended" and "goal" describe how a ticket is being run. Code that needs to know whether a person is present has the marker's `mode` and the session ids in the evidence to go on.
- A session id is taken as given. Nothing ties it to a real session.
- Hooks from a second session in the same repository stand down while another session holds the claim.

## Accuracy audit

- 2026-11-28, at cc3a4af. `runtime/`, `scripts/` and `site/src/` were searched for login, password, token, session and role handling; the only hits are the session id fields described here and the tokens CI mints in `.github/workflows/handbook-update.yml`. Each transition row was checked against the function it cites and against the operation ids in `docs/architecture/api-reference.md`. Findings raised: none; the open transitions are assessed by `intake:document-authorization`.
- 2026-12-03, at a5d98bc, after the merge with `main`. A partial pass: only the statements that the fixes for the intake findings changed were rewritten (the mode and decision-author rows, the owner sentence and the identity paragraph), each checked against the code or test named. The rest of the doc was not re-verified, so `verified:` still names the earlier commit.
- 2026-12-03, at 4025e2d, after a second merge with `main`. A partial pass again: the two transition rows for resuming and clearing a goal-mode marker follow 4025e2d. Checked by running the shipped archive in a throwaway repository and against `runtime/tests/test_guard_marker.py`.
- 2026-12-07, at 606a0ea, ticket 512. A pass over the guard modules by a read-only agent, whose report was checked against `runtime/ticket_guard/marker.py` and `runtime/ticket_guard/decisions.py` before each edit. Eight statements changed: the third refusal of owner decisions (a caller with no known session once the repository has run in goal mode), the owner sentence that follows from it, the session id a command reads from its environment, the No marker row, the branch condition on a claim, the plan file left out of the clean-tree check, the blocking-states sentence and the validation sentence, which contradicted the resume row above it. Not checked again: the search of `scripts/` and `site/src/` for login and token handling from the first audit.
