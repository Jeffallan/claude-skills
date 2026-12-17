# Intake Access Control

How the intake procedures find access-control and business-logic bugs: one operation inventory, one access matrix that joins it with every principal and state, a set of default rules that say what "wrong" looks like, and table-driven tests that execute every cell. Each procedure named below reads this file before its first phase. Findings follow `references/intake/findings.md`; everything else follows `references/intake/rules.md`.

## Why a matrix and not a reminder

A run can hold every fact it needs and still miss a bug, because the facts sit in different docs: the API reference lists an account route a library mounts, the user model lists a blocked state, and nothing crosses the two. A sentence asking the run to "probe lifecycle paths" produces nothing anyone can check. The matrix is that check. Every operation meets every principal, every cell gets an expected outcome and a status, and a cell no one examined says so.

## Who owns what

| Artifact | Owner | Section |
|---|---|---|
| Operation inventory | `intake:document-api` | `## Operations` in `docs/architecture/api-reference.md` |
| Library security settings | `intake:document-config` | `## Library security settings` in `docs/operations/configuration.md` |
| Test versus deployed settings | `intake:document-config` | `## Security settings: test versus deployed` in `docs/operations/configuration.md` |
| Security-relevant fields | `intake:document-data-model` | the `Flags` column of each entity table in `docs/architecture/data-model.md` |
| Actor states and transitions | `intake:document-user-model` | `## Lifecycle state machine` and `## Blocking states` in `docs/domain/user-model.md` |
| Domain-entity states and transitions, project invariants | `intake:document-features` | `## State machines` and `## Project invariants` in `docs/domain/features.md` |
| Access matrix, invariants, channels | `intake:document-authorization` | `## Access invariants`, `## Access matrix`, `## Channels per protected object` in `docs/security/authorization.md` |
| Token properties | `intake:document-security` | `## Tokens` in `docs/security/security.md` |
| Matrix tests, route ratchet | `intake:testing-authorization` | the project's test tree |
| Logic, credential and configuration tests, and the access-control cases a cell can't hold (server-side request forgery, path traversal, CSRF and CORS under deployed settings) | `intake:testing-owasp` | the project's test tree |
| UI and API parity | `intake:testing-user-flows` | the project's test tree |

The matrix is the one place facts from other docs are joined on purpose. It cites the operation ids and the state names; it doesn't restate the routes' details or the states' definitions ("Keep each fact in one doc", `rules.md`).

## Principals

The matrix's columns. Start from this list and keep the ones the project has:

- `anonymous`: no credentials.
- `authenticated`: a valid account with no relation to the object.
- `owner`: the account that owns the object (or its tenant).
- one column per role or privilege level the code checks (`admin`, `staff`, `manager`).
- one column per **blocking state** of the actor (`deactivated`, `unverified`, `suspended`, `deleted`), holding the credentials the account had before it entered that state.

A state the code never checks still gets a column when the model has it: the matrix then shows that nothing stops it.

## Access invariants

The default rules every cell is checked against. They hold unless the code states otherwise, with evidence:

1. **INV-1** Anonymous changes nothing, apart from the operations listed as public (sign-up, login, password reset request).
2. **INV-2** A blocking state allows no operation, no self-service way out of the state, and no credential that outlives entering it.
3. **INV-3** A non-owner neither reads nor changes the object, and every list returns only what the caller may read.
4. **INV-4** No principal raises its own privilege or writes its own role, state or ownership fields.
5. **INV-5** The server refuses whatever the UI hides, and whatever the UI offers changes server state.
6. **INV-6** Every state transition has a named actor allowed to make it; no route reaches a transition its actor list omits.

A project adds its own invariants (a booking can't overlap another, a refund never exceeds the charge) as `INV-7` onward, each citing the code, test, comment or doc that states the intent. `intake:document-features` numbers them in `## Project invariants`; `intake:document-authorization` lists INV-1 to INV-6 with the source "intake default", cites the project's invariants by id, and continues the numbering for any access-only invariant it adds.

A cell that breaks an invariant is an observation with the invariant as its hint (`references/intake/observations.md`), and any evidence of intent for it (a comment, a test, a doc, a setting the project chose) goes in its `intent`. "The library does it by default" is not evidence of intent. The writer never rules on the cell: the adjudicator does, and an `unknown` verdict becomes an Open question with a draft answer, so no cell stays silent.

## Transitions and blocking states

`intake:document-user-model` (for the actor) and `intake:document-features` (for domain entities with a status: orders, invoices, subscriptions) find transitions by listing every writer of each state field: app code, library code, the admin site, background jobs, signals and hooks, migrations. A transition the code never names but a library performs (a payment library's webhook handler that marks an invoice paid) is a transition.

| From | To | Trigger | Routes | Who may call | Mechanism |
|------|----|---------|--------|--------------|-----------|
| issued | paid | provider webhook | OP-022 | the payment provider (signed request) | `path::symbol` |

Each blocking state gets a section: the operations still allowed in it, every way out of it with its routes and callers, and the credentials (sessions, tokens, API keys, reset or activation links) that survive entering it.

## Findings from the matrix

A matrix observation names the operation ids and the principal column in its `reach` and the invariant broken in its `hint`: "OP-031, OP-032 as `authenticated`: INV-3, any account can download another account's invoice export". One observation per root cause: when one missing guard opens ten rows, it's one observation citing ten rows, and the finding filed from it keeps that shape. The characterization test is the table row as it behaves today; the intended-behavior test is the same row expected to fail. A matrix finding is a security finding: the observation, the tracker entry and the matrix give the rows and the invariant in plain terms, and the requests, ids, tokens and steps that exploit it go only in `docs/intake-findings-restricted.md` (`findings.md`, "Security detail stays out of git").
