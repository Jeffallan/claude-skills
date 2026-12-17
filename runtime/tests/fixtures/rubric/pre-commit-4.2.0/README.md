# pre-commit 4.2.0 config

`pre-commit-config.yaml` holds one `repo: local` pygrep hook, `no-todo`, so the real pre-commit 4.2.0 (installed by `scripts/install-rubric-tools.sh`) fetches no hook repository. `test_rubric_lint.py` commits it as `.pre-commit-config.yaml`.
