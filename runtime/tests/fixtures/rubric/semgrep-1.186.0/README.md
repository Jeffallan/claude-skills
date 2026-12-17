# semgrep 1.186.0 rule files

Local rule files the rubric tests give the real semgrep 1.186.0 (installed by `scripts/install-rubric-tools.sh`), so no registry rule set changes what the tests find.

| File | Rules | Used by |
|------|-------|---------|
| `rules.yml` | `no-eval` (ERROR), `no-print` (WARNING) | `test_rubric_security.py`, committed as `rules.yml` and named in `rubric.semgrepConfig` |
| `layers.yml` | `domain-imports-web`: `src/domain/` may not import `src.web` | `test_rubric_lint.py`, as `rubric.layerRules` |
