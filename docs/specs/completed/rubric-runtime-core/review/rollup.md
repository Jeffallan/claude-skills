# Review rollup: rubric-runtime-core

A short form of the rollup `guard rollup` built from the verifier verdicts over the first review and five rechecks: ids, tiers, verdicts and statuses. Location and Claim are kept only for the rows the owner ruled on, since `guard gate` checks each ruling against them; the other claims, the evidence, the reproductions and the reviewer files are kept by the owner outside the repository. The Status column shows each row's status after the owner's rulings, which are in `decisions.jsonl` beside this file.

| ID | Tier | Suggested | Location | Claim | Verdict | Status |
|---|---|---|---|---|---|---|
| F1 | blocking | blocking | - | - | confirmed | fixed-verified |
| F2 | blocking | blocking | - | - | confirmed | fixed-verified |
| F3 | blocking | blocking | - | - | confirmed | fixed-verified |
| F4 | warning | advisory | - | - | confirmed | fixed-verified |
| F5 | warning | warning | - | - | confirmed | fixed-verified |
| F6 | warning | advisory | - | - | confirmed | fixed-verified |
| F7 | warning | warning | - | - | confirmed | fixed-verified |
| F8 | warning | warning | - | - | confirmed | fixed-verified |
| F9 | warning | warning | - | - | confirmed | fixed-verified |
| F10 | warning | warning | - | - | confirmed | fixed-verified |
| F11 | warning | blocking | - | - | confirmed | fixed-verified |
| F12 | warning | warning | - | - | confirmed | fixed-verified |
| F13 | warning | warning | - | - | confirmed | fixed-verified |
| F14 | warning | advisory | - | - | confirmed | fixed-verified |
| F15 | warning | advisory | - | - | confirmed | fixed-verified |
| F16 | warning | advisory | - | - | confirmed | fixed-verified |
| F17 | warning | advisory | - | - | confirmed | fixed-verified |
| F18 | warning | advisory | - | - | confirmed | fixed-verified |
| F19 | warning | advisory | - | - | confirmed | fixed-verified |
| F20 | warning | advisory | - | - | confirmed | fixed-verified |
| F21 | warning | advisory | - | - | confirmed | fixed-verified |
| F22 | warning | advisory | - | - | confirmed | fixed-verified |
| F23 | warning | advisory | - | - | confirmed | fixed-verified |
| F24 | warning | warning | - | - | confirmed | fixed-verified |
| F25 | warning | warning | - | - | confirmed | fixed-verified |
| F26 | warning | warning | - | - | confirmed | fixed-verified |
| F27 | warning | warning | - | - | confirmed | fixed-verified |
| F28 | warning | advisory | - | - | confirmed | fixed-verified |
| F29 | warning | advisory | runtime/rubric/result.py:74-75, 129-136 | CHECKS is filled only when rubric.checks is imported, and overall() returns passed for an empty result list, so a caller that imports only rubric.result and runs run_all(ctx, CHECKS) runs no check and reports passed. | rejected | rejection-accepted |
| F30 | warning | advisory | - | - | confirmed | fixed-verified |
| F31 | warning | warning | - | - | confirmed | fixed-verified |
| F32 | warning | warning | - | - | confirmed | fixed-verified |
| F33 | warning | advisory | runtime/rubric/security.py:59-60 | Both semgrep runs use the owner's working tree, unlike the worktree-based delta checks; semgrep's --baseline-commit mode refuses to run on a tree with uncommitted changes, so the check is not measured and the run is flagged whenever the owner has local edits. | rejected | rejection-accepted |
| F34 | warning | advisory | - | - | confirmed | fixed-verified |
| F35 | warning | warning | - | - | confirmed | fixed-verified |
| F36 | advisory | advisory | - | - | confirmed | open |
| F37 | advisory | advisory | - | - | confirmed | open |
| F38 | advisory | advisory | - | - | confirmed | open |
| F39 | advisory | advisory | - | - | confirmed | open |
| F40 | advisory | advisory | - | - | confirmed | open |
| F41 | advisory | advisory | - | - | confirmed | open |
| F42 | advisory | advisory | - | - | confirmed | open |
| F43 | advisory | advisory | - | - | confirmed | open |
| F44 | advisory | advisory | - | - | confirmed | open |
| F45 | advisory | advisory | - | - | confirmed | open |
| F46 | advisory | advisory | - | - | confirmed | open |
| F47 | advisory | advisory | - | - | confirmed | open |
| F48 | advisory | advisory | - | - | confirmed | open |
| F49 | advisory | advisory | - | - | confirmed | open |
| F50 | advisory | advisory | - | - | confirmed | open |
| F51 | advisory | advisory | - | - | confirmed | open |
| F52 | advisory | advisory | - | - | confirmed | open |
| F53 | advisory | advisory | - | - | confirmed | open |
| F54 | advisory | advisory | - | - | unresolved | open |
| F55 | advisory | advisory | - | - | confirmed | open |
| F56 | advisory | advisory | - | - | confirmed | open |
| F57 | advisory | advisory | - | - | confirmed | open |
| F58 | advisory | advisory | - | - | confirmed | open |
| F59 | advisory | advisory | - | - | confirmed | open |
| F60 | advisory | advisory | - | - | confirmed | open |
| F61 | advisory | advisory | - | - | confirmed | open |
| F62 | advisory | advisory | - | - | confirmed | open |
| F63 | advisory | advisory | - | - | confirmed | open |
| F64 | advisory | advisory | - | - | confirmed | open |
| F65 | advisory | advisory | - | - | confirmed | open |
| F66 | advisory | advisory | - | - | confirmed | open |
| F67 | blocking | blocking | - | - | confirmed | fixed-verified |
| F68 | blocking | blocking | - | - | confirmed | fixed-verified |
| F69 | warning | blocking | - | - | confirmed | fixed-verified |
| F70 | warning | warning | - | - | confirmed | fixed-verified |
| F71 | warning | blocking | - | - | confirmed | fixed-verified |
| F72 | warning | warning | - | - | confirmed | fixed-verified |
| F73 | advisory | advisory | - | - | confirmed | open |
| F74 | advisory | advisory | - | - | confirmed | open |
| F75 | advisory | advisory | - | - | confirmed | open |
| F76 | advisory | advisory | - | - | confirmed | open |
| F77 | advisory | advisory | - | - | confirmed | open |
| F78 | advisory | advisory | - | - | confirmed | open |
| F79 | advisory | advisory | - | - | confirmed | open |
| F80 | advisory | advisory | - | - | confirmed | open |
| F81 | advisory | advisory | - | - | confirmed | open |
| F82 | advisory | advisory | - | - | confirmed | open |
| F83 | advisory | advisory | - | - | confirmed | open |
| F84 | blocking | blocking | - | - | confirmed | fixed-verified |
| F85 | warning | blocking | - | - | confirmed | fixed-verified |
| F86 | warning | blocking | - | - | confirmed | fixed-verified |
| F87 | warning | blocking | - | - | confirmed | fixed-verified |
| F88 | warning | warning | - | - | confirmed | fixed-verified |
| F89 | warning | warning | - | - | confirmed | fixed-verified |
| F90 | warning | warning | - | - | confirmed | fixed-verified |
| F91 | warning | advisory | runtime/rubric/api.py:311 | A multi-tool api-breaks record keeps only the first non-zero exit code, unpaired with its argv; later tools' codes are dropped. | rejected | rejection-accepted |
| F92 | advisory | advisory | - | - | confirmed | open |
| F93 | advisory | advisory | - | - | confirmed | open |
| F94 | advisory | advisory | - | - | confirmed | open |
| F95 | advisory | advisory | - | - | confirmed | open |
| F96 | blocking | blocking | - | - | confirmed | fixed-verified |
| F97 | warning | warning | - | - | confirmed | fixed-verified |
| F98 | warning | warning | - | - | confirmed | fixed-verified |
| F99 | advisory | advisory | - | - | confirmed | open |
| F100 | blocking | blocking | - | - | confirmed | fixed-verified |
| F101 | warning | warning | - | - | confirmed | fixed-verified |
| F102 | warning | warning | - | - | confirmed | fixed-verified |
| F103 | warning | warning | runtime/rubric/red.py:21; runtime/rubric/checks.py:10; runtime/rubric/docs.py:60-67 | With .claude/workflow-config.json untracked, the gates read guard.testPatterns, docsRoot and specsRoot at HEAD as missing and silently use the defaults. | rejected | rejection-accepted |
| F104 | warning | warning | runtime/rubric/docs.py:64-74 | The docs gate reads doc text and untracked docs from the working tree, so an uncommitted fix to a committed docs problem makes the gate pass while HEAD fails it. | rejected | rejection-accepted |
| F105 | warning | warning | runtime/rubric/gitutil.py:222-233 | not_files reports a folder only through a tracked path inside it and a symlink only by mode 120000, so a submodule gitlink (mode 160000) named osv-scanner.toml passes; the worktree checks it out as an empty folder, osv-scanner 2.7.1 exits 130 and dependencies is not measured instead of failed. | confirmed | wontfix |
| F106 | blocking | blocking | - | - | confirmed | fixed-verified |
| F107 | warning | warning | runtime/rubric/api.py:241-247 | oasdiff 1.42.0 may not honour OASDIFF_CONFIG, or may read a config name the empty file does not override (such as a plain oasdiff.yaml), so a branch config with err-ignore hides a removed path. | rejected | rejection-accepted |
| F108 | advisory | advisory | - | - | rejected | open |
| F109 | warning | blocking | runtime/rubric/coverage.py:158-168 | The coverage command runs the branch's own runner config, which can name an explicit coverage.py config file (pytest-cov --cov-config through pyproject addopts, tox setenv COVERAGE_RCFILE, or coverage run --rcfile in tox commands); coverage.py then skips both the .coveragerc rubric writes and COVERAGE_RCFILE, so a branch omit makes overall-coverage pass though real coverage fell. | confirmed | wontfix |
| F110 | advisory | advisory | - | - | confirmed | open |
