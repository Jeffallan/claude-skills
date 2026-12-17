# Capture behavior

The intake step that writes a runnable test suite pinning the codebase's current behavior, through the five `testing-*` procedures, which `intake` runs in the `test-writer` and `security-prober` agents.

**Status:** Step name only. There is no capture-behavior procedure; the step runs as the procedures below.

---

## Commands

`testing-setup` runs first, and the others need its harness and read their paired documentation doc. After it is committed, `testing-features`, `testing-authorization`, `testing-owasp` and `testing-user-flows` write at once as one batch. Each gets the defects routed to it by `rubric intake-route-tests` and writes two tests and a result for each, recording anything new as observations; none edits the findings tracker. The `intake` command commits the four in this order, staging only each item's reported files, then has the results applied and the tracker filed again. `testing-owasp` starts its scanners in the background when the batch starts.

| Order | Command | Reads | Writes |
|-------|---------|-------|--------|
| 1 | [`intake:testing-setup`](intake-testing-setup.md) | the codebase | unit, integration and e2e harness, one smoke test per layer |
| 2 | [`intake:testing-features`](intake-testing-features.md) | `docs/domain/features.md` | unit, component and parity tests |
| 3 | [`intake:testing-authorization`](intake-testing-authorization.md) | `docs/security/authorization.md` | allow and deny tests per resource and verb |
| 4 | [`intake:testing-owasp`](intake-testing-owasp.md) | `docs/security/security.md` | adversarial tests per OWASP category |
| 5 | [`intake:testing-user-flows`](intake-testing-user-flows.md) | `docs/flows/user-flow.md` | backend and UI end-to-end tests |

## Characterize, don't fix

The tests record what the code does today. A known bug gets a passing test that pins the current behavior and a sibling skipped or expected-fail test for the intended behavior, both naming the finding id from `docs/intake-findings.md`. Intake never fixes a bug and never asserts one as correct.

## Why five commands

The v0.5.0 plan had a single `capture-behavior` command. The dogfood pass that produced the intake specs showed each layer needs its own harness checks, fixtures and paired doc, so the step was split. The name stays as the label for the step.
