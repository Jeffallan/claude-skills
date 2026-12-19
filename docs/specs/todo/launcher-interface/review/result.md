# Review result

**Result:** failed
**Head:** 8b590beb
**Round:** 1

## Blocked

| Gate | Finding | Run 1 | Run 2 |
|------|---------|-------|-------|
| secrets | gitleaks `generic-api-key` on the fake `LINEAR_API_KEY` sentinel in `runtime/tests/test_rubric_tickets_linear.py:10` and its `red/` reference copy; the check reads only the base's suppressions and scans every commit since the base, so no branch change clears it (launcher-interface-rv-3 Blocked with the question) | failed at bc8f888d: 2 secrets | failed at 8b590beb: 2 secrets |
| red | #593: `runtime/tests/test_rubric_goal_write_denies.py::test_a_tickets_dir_a_rule_cannot_hold_is_refused` passed at the parent of its first Ticket: commit; it is an existing test the ticket extended with new values, a control for the owner to rule on | not run (`--skip red`) | failed at 8b590beb |
| changed-line-coverage | diff-cover matched no coverage for `site/scripts/sync-content.mjs`, which no suite runs; the Python changed lines measured 92% locally after launcher-interface-rv-4 | failed at bc8f888d: below 80% | not measured at 8b590beb |
