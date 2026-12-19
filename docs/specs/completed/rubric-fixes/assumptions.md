# Assumptions: rubric-fixes

**Checked:** 2026-12-19 against `docs/current-state.json` built at 56322682

| ID | Ticket | Kind | Assumption | Quoted from | Checked against | Verdict | Source | Decision |
|----|--------|------|------------|-------------|-----------------|---------|--------|----------|
| rubric-fixes:A1 | #604 | interface | `intake.py::tell_problems` toggles a fence flag on any backtick or tilde line | overview.md, "Readiness" | runtime/rubric/intake.py::tell_problems | holds | runtime/rubric/intake.py::tell_problems | - |
| rubric-fixes:A2 | #604 | interface | `plan.py::fenced` gives a per-line inside-fence flag with the length and character rule | overview.md, "Reuse" | runtime/rubric/plan.py::fenced | holds | runtime/rubric/plan.py::fenced | - |
| rubric-fixes:A3 | #605 | interface | `currentstate.py::_tables` splits every pipe and reads commented tables | overview.md, "Readiness" | runtime/rubric/currentstate.py::_tables | holds | runtime/rubric/currentstate.py::_tables | - |
| rubric-fixes:A4 | #605 | interface | `_tables` is called by `currentstate.components`, `currentstate.findings` and `docgate._user_names` | overview.md, "Design" | runtime/rubric/docgate.py::_user_names | holds | runtime/rubric/docgate.py::_user_names | - |
| rubric-fixes:A5 | #605 | component | The compiled state's component rows parse the same after the change (no row in `docs/system-description.md` §2 holds an escaped pipe or sits in a comment) | overview.md, "Risks" | components: rubric | holds | components: rubric; docs/system-description.md has no escaped pipe or comment | - |
| rubric-fixes:A6 | #606 | interface | `metrics.py::default_base` takes the merge base with `origin/HEAD`, `main` or `master` and no runtime code reads `specBase` | overview.md, "Readiness" | runtime/rubric/metrics.py::default_base | holds | runtime/rubric/metrics.py::default_base | - |
| rubric-fixes:A7 | #606 | flow | `spec:triage` records the base as `git config branch.spec/<name>.specBase` | #606, "Files" | plugin/commands/spec/triage.md | holds | plugin/commands/spec/triage.md Step 5; system description §8 | - |
| rubric-fixes:A8 | #606 | interface | The goal deny set is `batches.py::DENY`, mirrored in `plugin/references/specs/launch.md`, and holds no `git config` rule | overview.md, "Design" | runtime/rubric/batches.py::DENY | holds | runtime/rubric/batches.py::DENY | - |
| rubric-fixes:A9 | #607 | interface | `docs.py::drift` counts a doc commit as a workflow update only with an `Intake:` or `Ticket:` line | overview.md, "Design" | runtime/rubric/docs.py::drift | holds | runtime/rubric/docs.py::drift | - |
| rubric-fixes:A10 | #607 | doc | `spec:review` commits the doc writer's docs with no trailer | #607 | plugin/commands/spec/review.md | holds | plugin/commands/spec/review.md, Docs after a pass | - |
| rubric-fixes:A11 | #609 | interface | `coverage.py::changed_lines_check` leaves out only `TOOL_CONFIG` matches among unmatched files | #609 | runtime/rubric/coverage.py::TOOL_CONFIG | holds | runtime/rubric/coverage.py::changed_lines_check | - |
| rubric-fixes:A12 | #609 | interface | `settings.py::strings` reads a list-of-strings key as committed at a given sha | overview.md, "Design" | runtime/rubric/settings.py::strings | holds | runtime/rubric/settings.py::strings | - |
| rubric-fixes:A13 | #611 | interface | `tracker.py::_linear_connection` returns `{}` for an empty `teams.nodes`, so `linear` exits 0 with no tickets | #611 | runtime/rubric/tracker.py::_linear_connection | holds | runtime/rubric/tracker.py::_linear_connection | - |
| rubric-fixes:A14 | #611 | interface | A config error in `rubric tickets` is `BadInput`, exit 2 | overview.md, "Design" | runtime/rubric/cli.py::run | holds | runtime/rubric/cli.py::run | - |
