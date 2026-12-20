# Launcher Interface

A launcher is a program outside Claude Code that starts workflow sessions for you: it finds the rubric a session would load, asks what can run next in a repository, and starts it. AFK is the first one. The commands below, and the JSON they print, stay stable between releases, so such a program can depend on them.

---

## Finding rubric

Ask Claude Code which plugins it would load:

```bash
claude plugin list --json
```

Take the entry whose `id` is `fullstack-dev-skills@fullstack-dev-skills` and whose `enabled` is `true`. When more than one scope lists it, a `local` entry wins over `project`, and `project` over `user` (the `scope` field). With no enabled entry there is nothing to launch: show no actions. The entry's `installPath` is the plugin folder, and rubric is the archive inside it:

```bash
uv run -q --no-project --python ">=3.11" "<installPath>/runtime/rubric.pyz" --version
```

It prints the plugin's version and exits 0. An archive that exits 2 with a `usage:` message predates this contract; treat it like no entry. Below, `rubric` stands for that `uv run ... rubric.pyz` command, run in the repository's checkout.

## What can run next

```bash
rubric next --json
```

`next` reads the repository and prints one JSON document. It makes no network call and reads no pull request: review and complete come from the spec's `review/result.md` and its plan's Completion Status table. Two runs on the same commits print the same bytes.

| Field | What it holds |
|-------|---------------|
| `schema` | `1` |
| `rubric_version` | The plugin version, as `--version` prints it, or `null` with a warning when `plugin.json` can't be read |
| `repo` | `owner/repo` from `github.repo` in `.claude/workflow-config.json` as committed at `HEAD`, else from the `origin` remote with any userinfo dropped, else `null` |
| `inputs` | `default_branch`; `refs`, each ref the output depends on (`HEAD`, the default branch and every listed spec's `spec/<name>` branch) mapped to its full commit hash; `tickets`, the sha256 of the `--tickets` file, or `null` |
| `warnings` | Sorted strings. Read them before an unattended launch (below) |
| `actions` | What can run, in order |

Each action:

| Field | What it holds |
|-------|---------------|
| `id` | `<spec>:<step>`, or the step alone for a repository-level action |
| `spec` | The spec's name (lowercase letters, digits and hyphens), or `null` |
| `step` | One of the steps below |
| `mode` | `attended` or `unattended` |
| `branch` | The branch to switch to before starting, or `null` to stay put |
| `args` | Flags for `claude`, in order; empty for an attended action |
| `prompt` | The prompt to start the session with |
| `why` | One line saying why the action is listed |
| `tickets` | On `triage` only: `{id, reason}` for each ticket to triage |

### Steps and modes

| Step | Mode | Listed when | Prompt |
|------|------|-------------|--------|
| `intake` | `attended` | `docs/current-state.json` is not committed at `HEAD` | `/fullstack-dev-skills:intake` |
| `triage` | `attended` | With `--tickets`: open tickets that belong to no active spec | `/fullstack-dev-skills:spec:triage` |
| `create` | `attended` | A spec has no plan yet, or with `--tickets`, an open tracker group has no spec | `/fullstack-dev-skills:spec:create <spec>` |
| `goal` | `unattended` | A spec has tickets that are neither Done nor Blocked | The whole-spec `/goal` kickoff |
| `goal-batch` | `unattended` | The same, for the next batch of tickets | The next-batch `/goal` kickoff |
| `review` | `attended` | Every ticket is Done or Blocked and the review has not passed | `/fullstack-dev-skills:spec:review <spec>` |
| `complete` | `attended` | The spec passed its review | `/fullstack-dev-skills:spec:complete <spec>` |

Repository-level actions come first (`intake`, then `triage`), then spec actions by spec name, each spec's in the order of the table. A spec name that isn't kebab-case, a branch that has no `goal-prompt.md`, or a ticket id unfit for a prompt gives no action and a warning instead. Prompts are fixed templates filled with checked names; no ticket title or body ever reaches one.

## Adding tracker work

`next` alone never reads the tracker. To list tickets that need a spec, take a snapshot first and pass it in:

```bash
rubric tickets --json > snap.json
rubric next --json --tickets snap.json
```

`tickets` reads the tracker the config names and writes nothing to it. Its document has `schema`, `tracker`, `scope`, `tickets` (each `{id, title, spec, group, updated}`, in natural id order) and `groups` (each `{id, name, state}`, open and closed). With the snapshot, `next` adds a `create` action for each open group with no plan yet, and one `triage` action whose `tickets` give a reason for each:

- `ungrouped`: the ticket is in no group and in no active plan
- `open-in-completed-spec`: the ticket is still open, but its spec sits in the specs root's `completed/` folder

`next` checks the snapshot before using it and exits 2 when it is over 10 MiB, isn't JSON, or breaks `tickets.v1.json`.

## Starting an action

1. When `branch` is not `null`, run `git switch <branch>` in the checkout.
2. From the checkout's root folder, start `claude` with your own flags, then `args`, then `--`, then `prompt`, as an argument list. Never join them into one shell string: `prompt` holds spaces and quotes.

```bash
cd "$(git rev-parse --show-toplevel)"
```

Start from the root because the deny rule for `text.ticketsDir` in `args` is relative (`Edit(./<dir>/**)`): a session started in a subfolder would leave the ticket files unprotected. Keep the `--` because `args` ends with flags that take a list of values, and without it they swallow the prompt. An attended action has empty `args`; start an interactive session with its `prompt`.

## Warnings

`warnings` names anything a launcher should show before it starts an unattended action. `next` reads the goal settings as committed at `HEAD`, so an uncommitted edit never changes `args`, and a committed `goal.permissionMode` other than `auto` or a non-empty `goal.extraArgs` adds a warning. Don't start `goal` or `goal-batch` on your own while a warning names `goal.permissionMode` or `goal.extraArgs`: those settings change what the session may do, so show them and wait for your user's OK. This repository's own config sets `goal.extraArgs` to load the plugin from its source, so its `next` always carries that warning.

Lines on stderr that start with `warning:` are for people, even when the exit code is 0. Parse only stdout.

## Schemas

`plugin/runtime/schemas/next.v1.json` and `plugin/runtime/schemas/tickets.v1.json` (JSON Schema draft 2020-12) describe the two documents, and every object in them is closed. They are a stable contract. A removed or renamed field, a changed type, a new required field, a new enum value or a changed sort order is a breaking change: it ships as `v2` beside `v1` for one release, with `schema` set to `2`. The schemas ship with the plugin, at `<installPath>/runtime/schemas/`.

## Exit codes

| Code | Meaning | stdout |
|------|---------|--------|
| 0 | Success | The JSON document |
| 2 | A usage error, not a git repository, a config rubric can't read, an unsupported tracker or `text.instructions` convention, missing credentials, a bad snapshot, or, for `tickets`, a failed read (a network, `gh` or tracker CLI failure) | Empty |
| 1 | A crash: an error rubric didn't expect. Report it | Empty |

For `tickets`, exit 2 means no snapshot, whatever the cause; stderr says why. Before 0.7.1 a failed read exited 1.

## Credentials

Only `tickets` reads credentials, and only from its environment:

- `JIRA_EMAIL` and `JIRA_API_TOKEN` for a Jira tracker
- `LINEAR_API_KEY` for a Linear tracker

A missing one exits 2 and names it, never its value. GitHub trackers use your `gh auth` login, and text trackers (tiki or Backlog.md) need none. Run `tickets` with the variables set and start `claude` without them: a session has no use for tracker keys.

## What `inputs` doesn't cover

`inputs` names the commits and the snapshot the output depends on. `next` reads `specsRoot`, the docs folder and whether `current-state.json` exists as committed at `HEAD`, so uncommitted edits never change its actions. The [API reference](architecture/api-reference.md) lists every rubric command.
