# Review rollup: current-state-and-drift

A short form of the rollup `guard rollup` built from the verifier verdicts: ids, tiers, verdicts and statuses. The claims, evidence and reviewer files are kept by the owner outside the repository. F1 keeps its location and claim because the owner's `wontfix` is bound to them. The Status column shows the verifier's status; the owner's rulings are in `decisions.jsonl` beside this file.

| ID | Tier | Suggested | Location | Claim | Verdict | Status |
|---|---|---|---|---|---|---|
| F1 | warning | blocking | runtime/ticket_guard/boundary.py:27 | `TEST_CASE` matches none of `Deno.test(`, `QUnit.test(`, `t.test(` (or any other `<name>.test(`, `<name>.it(`, `<name>.specify(` call), so a non-Python test file whose cases are all declared through such a call gets no `no-assertion` flag from `scan` when it holds no assertion. | confirmed | reopened |
| F2 | warning | warning | - | - | confirmed | open |
| F3 | warning | advisory | - | - | confirmed | open |
| F5 | warning | warning | - | - | confirmed | open |
| F6 | warning | advisory | - | - | confirmed | open |
| F7 | warning | warning | - | - | confirmed | open |
| F8 | warning | advisory | - | - | confirmed | open |
| F9 | warning | advisory | - | - | confirmed | open |
| F4 | warning | blocking | - | - | confirmed | fixed-verified |
| F10 | warning | warning | - | - | confirmed | open |
| F11 | warning | blocking | - | - | confirmed | fixed-verified |
| F12 | warning | warning | - | - | confirmed | open |
| F13 | warning | advisory | - | - | confirmed | open |
| F14 | warning | advisory | - | - | confirmed | open |
| F15 | warning | advisory | - | - | confirmed | open |
| F16 | warning | warning | - | - | confirmed | open |
| F17 | warning | advisory | - | - | unresolved | open |
| F18 | warning | warning | - | - | confirmed | open |
| F19 | warning | advisory | - | - | confirmed | open |
| F20 | warning | warning | - | - | confirmed | open |
| F21 | warning | advisory | - | - | confirmed | open |
| F22 | warning | warning | - | - | confirmed | open |
| F23 | warning | warning | - | - | confirmed | open |
| F24 | warning | warning | - | - | confirmed | open |
| F25 | warning | advisory | - | - | confirmed | open |
| A1 | advisory | advisory | - | - | confirmed | open |
| A2 | advisory | advisory | - | - | confirmed | open |
| A3 | advisory | advisory | - | - | confirmed | open |
| A4 | advisory | advisory | - | - | confirmed | open |
| A5 | advisory | advisory | - | - | confirmed | open |
| A6 | advisory | advisory | - | - | confirmed | open |
| A7 | advisory | advisory | - | - | confirmed | open |
| A8 | advisory | advisory | - | - | confirmed | open |
| A9 | advisory | advisory | - | - | confirmed | open |
| A10 | advisory | advisory | - | - | confirmed | open |
| A11 | advisory | advisory | - | - | confirmed | open |
| A12 | advisory | advisory | - | - | confirmed | open |
| A13 | advisory | advisory | - | - | confirmed | open |
| A14 | advisory | advisory | - | - | confirmed | open |
| A15 | advisory | advisory | - | - | confirmed | open |
| A16 | advisory | advisory | - | - | confirmed | open |
| A17 | advisory | advisory | - | - | confirmed | open |
| A18 | advisory | advisory | - | - | confirmed | open |
| A19 | advisory | advisory | - | - | confirmed | open |
| A20 | advisory | advisory | - | - | confirmed | open |
| A21 | advisory | advisory | - | - | confirmed | open |
| A22 | advisory | advisory | - | - | confirmed | open |
| A23 | advisory | advisory | - | - | confirmed | open |
| A24 | advisory | advisory | - | - | confirmed | open |
| A25 | advisory | advisory | - | - | confirmed | open |
| A26 | advisory | advisory | - | - | confirmed | open |
| A27 | advisory | advisory | - | - | confirmed | open |
| A28 | advisory | advisory | - | - | confirmed | open |
| A29 | advisory | advisory | - | - | confirmed | open |
| A30 | advisory | advisory | - | - | rejected | open |
| A31 | advisory | advisory | - | - | confirmed | open |
| A32 | advisory | advisory | - | - | confirmed | open |
