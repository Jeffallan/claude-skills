# Full-Stack Dev Skills

Specialized skills for Claude Code across languages, backend and frontend frameworks, infrastructure, APIs, testing, DevOps, security, and data and ML, plus a project workflow that takes tracker tickets to a reviewed pull request, test first.

## What's included

Each skill covers one language, framework or discipline. Claude loads a skill when your request matches it and reads the skill's deeper reference files only when the task needs them.

The workflow commands cover a project from intake to merge:

- `intake` documents an existing codebase and pins its current behavior in tests
- `discovery:` turns rough input into tickets
- `spec:` groups tickets into specs, then plans, reviews and completes each one; `spec:current` and `spec:diff` show the system as it is and what the outstanding specs change
- `ticket:execute` and `ticket:complete` build one ticket test first
- `common-ground` checks the assumptions your specs and Claude make against the system's current state so you can correct them

## Install

```bash
/plugin marketplace add jeffallan/claude-skills
/plugin install fullstack-dev-skills@fullstack-dev-skills
```

The workflow commands need [uv](https://docs.astral.sh/uv/) and a `.claude/workflow-config.json`, which the first command that needs the tracker offers to create.

## What the plugin reads, writes and runs

Skills are Markdown instructions, so they read and write only what you ask Claude to work on.

Workflow commands write specs and docs into your repository. Some of that work runs in the plugin's agents (`agents/`): readers that only read, and writers that edit docs and tests in your repository, several at once in `intake`'s waves and testing batch, and never commit; the command reviews each writer's diff and commits it. They change tickets in your tracker through the tools you already have connected, and ask before each tracker change.

`common-ground` keeps its ground file in your repository, next to the system description (`docs/COMMON-GROUND.md`). The plugin's own code reaches the network only through the tools it runs: `rubric check` runs semgrep, which fetches its default `p/default` rules from the Semgrep registry, and osv-scanner, which queries the OSV database about the project's dependencies (`runtime/rubric/security.py::_semgrep`, `::_vulns`); its API check runs `buf breaking`, which can fetch a module's declared deps from the Buf Schema Registry (`runtime/rubric/api.py::_compare`); `rubric check --docs` shows a `doc-links-external` record, which runs lychee without `--offline` and so requests every external link in the changed docs (`runtime/rubric/docgate.py::external`); `spec:status` asks GitHub about each spec's pull request through `gh` (`runtime/rubric/specstatus.py::gh_pr`); `rubric check`'s lint record runs pre-commit when the project sets no `rubric.lint`, and pre-commit fetches any hook repository the project's `.pre-commit-config.yaml` names (`runtime/rubric/lint.py::lint_check`); `rubric run-batches` starts a headless `claude` process for each batch, which talks to Anthropic as any Claude Code session does (`runtime/rubric/batches.py::run_batches`); the commands start both runtimes with `uv run --python ">=3.11"`, and uv downloads a Python when none on the machine fits.

## Documentation

Full documentation: <https://jeffallan.github.io/claude-skills/>

Source and issues: <https://github.com/jeffallan/claude-skills>

## License

MIT
