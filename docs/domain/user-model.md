---
command: intake:document-user-model
verified: cc3a4af
sources: [runtime/ticket_guard/marker.py, runtime/ticket_guard/hooks.py, runtime/ticket_guard/decisions.py]
related: [architecture/api-reference.md, architecture/data-model.md, domain/features.md, security/security.md, security/authorization.md, system-description.md]
---
# Caller Model

The code has no user accounts, no sign-up, no login and no stored identity. The docs site is static and the guard is a local program. The guard does tell two kinds of caller apart, by the marker's `mode` and by which Claude Code session claimed the marker, and this doc records those two distinctions because the access matrix needs them as columns.

**Sources of truth:** `runtime/ticket_guard/marker.py::for_hook` (which session a hook acts for), `runtime/ticket_guard/marker.py::MODES`, `runtime/ticket_guard/decisions.py::_refuse_goal` (the refusal of owner decisions for a goal run).

## Representations

| Representation | Shape | Where used | Enforced |
|---|---|---|---|
| Mode | `mode` in the marker: `attended` or `goal` | Hooks deny in goal mode where they ask in attended mode; `guard decide` and `guard decisions import` refuse in goal mode, and stay refused for a session that held a goal-mode marker after that marker ends | In the guard, from the marker and from the session ids the evidence holds for goal-mode markers |
| Claiming session | `session_id` in the marker | Hooks act only for the session whose id matches | In the guard, from the id in the hook payload |
| Decision author | `session_id` on a decision record | Recorded with where it came from (`session_source`), and compared with the sessions that ran in goal mode | In `_refuse_goal`; `unknown` when none is found |

The workflow's documents speak of an "owner" who answers questions and rules on review rows. The code has no representation of the owner. An owner is a caller with no goal-mode marker in place whose session never held one in the repository.

## Identity

There is no stable key for a person. The only identifier is the Claude Code session id, which arrives in a hook's JSON payload (`runtime/ticket_guard/hooks.py::_edit_target`) and is written to the marker by the first hook call after `guard marker start` (`runtime/ticket_guard/marker.py::claim`). A command-line caller has no identity at all: `guard decide` takes a session id from `--session`, then the environment, then the marker, and records it with where it came from. The id is taken as given.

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
| No marker | `marker.json` absent | Every hook stands down; every command runs, except the two owner-decision commands for a session that ran in goal mode | `runtime/ticket_guard/marker.py::read` |
| Unclaimed | marker present, `session_id` empty | The next hook call claims it for its session | `runtime/ticket_guard/marker.py::for_hook` |
| Claimed | marker present, `session_id` set | Hooks enforce for that session only, on the marker's branch | `runtime/ticket_guard/marker.py::for_hook` |

### Transitions

| From | To | Trigger | Routes | Who may call | Mechanism |
|------|----|---------|--------|--------------|-----------|
| No marker | Unclaimed | start | OP-001 | any caller, on a clean tree | `runtime/ticket_guard/marker.py::start` |
| Unclaimed | Claimed | a hook fires | OP-027 to OP-030 | the first session whose hook runs | `runtime/ticket_guard/marker.py::claim` |
| Claimed | Unclaimed | start again for the same ticket and branch; also sets the mode | OP-001 | any caller, except that the session running the ticket in goal mode cannot resume it as attended | `runtime/ticket_guard/marker.py::start` |
| any | No marker | clear | OP-003 | any caller, except the session running the ticket in goal mode before the ticket's commit | `runtime/ticket_guard/marker.py::clear` |
| any | No marker | block the marker's ticket | OP-006 | any caller | `runtime/ticket_guard/block.py::block` |

No transition names an actor allowed to make it; two name one who is not, as the rows above say. The authorization doc written by `intake:document-authorization` weighs these rows against the access invariants.

## Blocking states

None. No caller can be deactivated, suspended or locked out, and there are no credentials to outlive such a state. Goal mode restricts a session; it is a mode of the ticket in progress and not a state of an account.

## Completeness and validation rules

None apply to a caller. `guard marker start` validates the mode against `MODES` and nothing else about who calls it.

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
