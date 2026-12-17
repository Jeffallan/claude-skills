# Judgment: code

| Item | Score | Anchor | Evidence | Status |
|------|-------|--------|----------|--------|
| C1 | 1 | 1 | `scripts/tests/test_prior_rulings_text.py::test_review_shows_prior_rulings_flag_only`; `scripts/tests/test_eval_shared_helpers.py::test_scorers_import_the_shared_module`; `scripts/tests/test_changelog_guard_removal.py::test_unreleased_tells_v054_users_what_changed`; `runtime/tests/test_rubric_moved_guard_commands.py::test_each_moved_command_matches_the_guard`; `runtime/tests/test_guard_shims.py::test_moved_commands_forward_with_the_same_exit_code` | flag-only |
| C2 | 1 | 1 | `runtime/rubric/batches.py::DENY`; `plugin/references/specs/launch.md`; `runtime/ticket_guard/cli.py::REMOVED`; `runtime/rubric/cli.py::cmd_spec_status`; `runtime/rubric/files.py::gate_patterns` | flag-only |
| C3 | 2 | 2 | `runtime/rubric/batches.py::DENY`; `runtime/rubric/batches.py::_edit_denies`; `runtime/rubric/decisions.py::decide`; `runtime/rubric/decisions.py::import_`; `runtime/tests/test_rubric_moved_guard_commands.py::test_deny_set_blocks_every_rubric_decide_form`; `runtime/tests/test_rubric_goal_write_denies.py::test_goal_launch_denies_edits_to_the_store_and_ticket_files` | flag-only |
| C4 | 1 | 1 | `runtime/rubric/batches.py::_edit_denies`; `runtime/rubric/batches.py::claude_args` | flag-only |
| C5 | 2 | 2 | `runtime/ticket_guard/cli.py::main`; `runtime/rubric/cli.py::run`; `runtime/rubric/cli.py::cmd_metrics`; `runtime/rubric/decisions.py::export` | flag-only |
| C6 | 2 | 2 | `scripts/tests/test_build_rubric.py::test_the_default_build_is_a_guard_that_starts`; `scripts/tests/test_review_red_at_end_text.py::test_complete_reruns_the_check_only_when_code_changed_after_the_review`; `docs/specs/INDEX.md`; `ROADMAP.md`; `QUICKSTART.md`; `site/astro.config.mjs` | flag-only |
| C7 | 2 | 2 | `runtime/tests/test_rubric_moved_guard_commands.py::_no_metric_tools`; `runtime/tests/test_guard_shims.py::_run`; `runtime/tests/conftest.py` | flag-only |
| C8 | 1 | 1 | `runtime/rubric/files.py::gate_patterns`; `runtime/ticket_guard/cli.py::main`; `runtime/tests/test_rubric_test_patterns_key.py`; `runtime/tests/test_guard_shims.py` | flag-only |
| C9 | 1 | 1 | `runtime/rubric/decisions.py::decide`; `runtime/rubric/metrics.py::report`; `runtime/rubric/decisions.py::latest`; `runtime/rubric/decisions.py::last_records` | flag-only |
| C10 | 1 | 1 | `runtime/rubric/batches.py::_strings`; `runtime/rubric/settings.py::strings` | flag-only |
| C11 | 2 | 2 | `runtime/ticket_guard/cli.py::main`; `runtime/rubric/plan.py::check`; `runtime/rubric/metrics.py::report`; `runtime/rubric/cli.py` | flag-only |
| C12 | 2 | 2 | nothing to judge | flag-only |
