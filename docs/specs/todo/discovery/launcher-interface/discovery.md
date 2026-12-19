# Launcher interface

**Topic:** launcher-interface
**Status:** Tickets created (#590 to #598)
**Input:** Owner decisions of 2026-12-18, relayed by the afk session: a launcher interface in rubric so any outside program (AFK first) can find rubric, read what can run next in a repo, and start it. Related existing issues join the spec in `spec:triage`, not here: #569, #574, #577, #578, #576, #562, #563, #570, #571, #572, #573, #579, #586, #587, #588 and the question #585. Out of scope: #519.

## Features

| # | Item | Route | Feature Forge file |
|---|------|-------|--------------------|
| F1 | Documented discovery: find the rubric the launched session loads (`claude plugin list --json`, narrowest enabled scope, `uv run <installPath>/runtime/rubric.pyz`) | Clear | - |
| F2 | `rubric tickets --json`: tracker snapshot in rubric's own format | Clear | - |
| F3 | `rubric next --json [--tickets <file>]`: offline, deterministic action list | Clear | - |
| F4 | JSON Schemas shipped in the plugin, tests that validate real output, a determinism test | Clear | - |
| F5 | Contract docs: api-reference entries and a short page for outside callers | Clear | - |
| F6 | `spec:triage` closes `open-in-completed-spec` tickets after checking the work landed, with the owner's OK | Clear | - |

F4 has no tickets of its own: each command ticket ships its schema and the tests against it.

## Existing code

**F1.** Every command defines rubric as `uv run -q --no-project --python ">=3.11" "${CLAUDE_PLUGIN_ROOT}/runtime/rubric.pyz"` (`plugin/commands/spec/status.md`, `plugin/references/specs/launch.md` §The runtime). Nothing documents finding the install path from outside a session; `docs/local_skill_development.md` reads `installed_plugins.json` directly. Constraints: uv must be on PATH (`runtime/rubric/batches.py::_spec_files`); the cwd must be inside the repo (`runtime/rubric/cli.py::run` maps `NotARepo` to exit 2).

**F2.** The Python runtime has no tracker code: the adapters are markdown instructions (`plugin/references/adapters/operations.md`, `github-issues.md`, `jira.md`, `linear.md`, `text.md`). The `Spec:` rule (last `Spec:` line wins, a later `Released from <spec>:` line releases it) lives in `operations.md` §Vocabulary; no code parses ticket bodies. Reuse: `runtime/rubric/settings.py::get` for tracker keys, `runtime/rubric/specstatus.py::gh_pr` as the pattern for shelling out to `gh --json`. Constraints: the runtime is standard library only; the config never holds credentials; the text tracker has no fixed format (`text.md`). `runtime/rubric/tickets.py` already exists and holds plan checks, so the new module needs another name.

**F3.** Reuse: `runtime/rubric/specstatus.py::collect` and `NEXT` (spec branches to state to next step; `pr_lookup` is injectable), `runtime/rubric/plan.py::status_rows`, `execution_order`, `runtime/rubric/currentstate.py::check` (`missing` decides intake), `runtime/rubric/batches.py::claude_args`, `kickoff`, `whole_kickoff`, `_remaining`, `_batch_size`, `runtime/rubric/specindex.py::scan`. Registration in `runtime/rubric/cli.py::add_parser`; exit codes `EXIT_*` in `cli.py`. Constraints: rubric has no version constant (`runtime/rubric/__init__.py`); `claude_args` prints warnings to stderr and `_edit_denies` puts absolute paths in the args; `specstatus._lookup` calls `gh pr list` unless the code host is not GitHub.

**F4.** `scripts/build-rubric.py::sources` bundles only `.py` files, so `plugin/runtime/schemas/*.json` ship as loose files in `plugin/`; `scripts/test-plugin-tree.sh` does not forbid them. No JSON Schema validation exists anywhere; `runtime/rubric/currentstate.py::validate` is a hand-written validator. Tests run the shipped pyz through `rubric_cli` against the real `git_repo` fixture (`runtime/tests/conftest.py`) under xdist.

**F5.** `docs/architecture/api-reference.md` (an intake doc with `verified:` and `sources:`; the next op id is OP-051; its route count is stated). Guides are listed by hand in `site/scripts/sync-content.mjs` (`category: 'guides'`). Changing `cli.py` or `batches.py` makes `rubric docs-drift` flag the api-reference.

**F6.** `plugin/commands/spec/triage.md` releases such tickets today (Step 2 row "Open, in a spec that sits in `completed/`") and says it never closes a ticket. Its flag checks (`gh pr list --state merged --search <id>`, `git grep <id> <specsRoot>/completed`) can serve as the "work landed" check. The same rule sits in `plugin/commands/spec/triage.yaml` (`adapter-operations` has no `close`), `plugin/references/adapters/operations.md` §Rules ("Only `spec:complete` closes or reopens tickets") and `docs/workflow/spec-triage.md`.

## Open questions

None needing research. The decisions below are the owner's.

## Blocking decisions

| # | Decision | Options | Recommendation | Blocks | Chosen |
|---|----------|---------|----------------|--------|--------|
| D1 | Which trackers `rubric tickets` reads, and how it gets credentials outside a session | A) GitHub only through `gh auth`; any other tracker exits 2 with a clear message, and the others follow as their own tickets. B) GitHub plus Jira and Linear with tokens from documented environment variables; text tracker exits 2. C) All four, with the text tracker limited to the tiki and Backlog.md mappings | A: the request names all four, but Jira and Linear have no credential path a plain process can use, and the text tracker has no fixed format to parse | P2 | C, 2026-12-18 (P2 split into P2, P7, P8, P9) |
| D2 | Where `rubric_version` comes from | A) Read `.claude-plugin/plugin.json` beside the archive (the `plan.py::check` parents trick), falling back to `plugin/.claude-plugin/plugin.json` when run from source. B) `build-rubric.py` stamps a constant into the archive | A: the version is already stamped in plugin.json, and B makes every release rebuild the pyz | P1 | A, 2026-12-18 |
| D3 | How an offline `next` decides review and complete | A) Files only: `review/result.md` and the Completion Status table; PR state is never read (`spec:complete` handles the PR). B) Read PR state when `gh` is available | A: decision 3 of the request says offline, and B breaks "same inputs, same bytes" | P3 | A, 2026-12-18 |
| D4 | The absolute paths `_edit_denies` puts in `args` | A) Keep them; determinism means same bytes for the same checkout, and the docs say so. B) Make the deny paths repo-relative | A, unless the owner wants `next` output compared across machines | P3 | B, 2026-12-18 (changes `rubric launch` too) |
| D5 | How tests validate output against the schemas | A) `jsonschema` as a test-only dependency (`--with jsonschema` in `make rubric-test`); the runtime stays standard library only. B) A hand-written validator like `currentstate.validate` | A: the schema is the contract callers pin, so the tests should read the same file they do | P2, P3, P4 | A, 2026-12-18 |

## Proposed tickets

| # | Title | Item | Depends on | Blocked by decisions |
|---|-------|------|------------|----------------------|
| P1 | rubric reports its own version | F3 | - | D2 |
| P2 | `rubric tickets --json` writes a tracker snapshot from GitHub | F2, F4 | - | D1, D5 |
| P3 | `rubric next --json` lists each spec's next action | F3, F4 | P1 | D3, D4, D5 |
| P4 | `rubric next --tickets` adds create and triage actions | F3, F4 | P2, P3 | D5 |
| P5 | Document the launcher contract for outside callers | F1, F5 | P2, P3, P4 | - |
| P6 | `spec:triage` closes open tickets of completed specs after the owner's OK | F6 | - | - |
| P7 | `rubric tickets` reads Jira | F2 | P2, P5 | D1 |
| P8 | `rubric tickets` reads Linear | F2 | P2, P5 | D1 |
| P9 | `rubric tickets` reads the text tracker's tiki and Backlog.md mappings | F2 | P2 | D1 |

### P1: rubric reports its own version

Created as #590

Add one function that returns the plugin version as decision D2 settles it, and a `rubric --version` flag that prints it. `next` puts the value in `rubric_version`. Likely files: `runtime/rubric/__main__.py`, a small helper beside `gitutil.py`, `runtime/tests/`.

**Acceptance criteria:**
- [ ] `rubric --version` run from the shipped `plugin/runtime/rubric.pyz` prints the version in `plugin/.claude-plugin/plugin.json`
- [ ] Run from source, it prints the same version
- [ ] A test covers both runs

### P2: `rubric tickets --json` writes a tracker snapshot from GitHub

Created as #591

A new command reads the configured tracker and prints a snapshot in rubric's own format: `schema: 1`, the open tickets (id, title, spec, updated) sorted by id, and the tracker's spec groups. A ticket's spec follows `operations.md` §Vocabulary (the last `Spec:` line, cleared by a later `Released from` line, or its spec parent issue). Ship `plugin/runtime/schemas/tickets.v1.json`. This ticket defines the format and reads GitHub through `gh auth`; P7, P8 and P9 add the other trackers (D1: C). This is the only command in the interface that touches the network. Use a new module name, since `tickets.py` is taken. Reuse the `specstatus.py::gh_pr` pattern for `gh` calls.

**Acceptance criteria:**
- [ ] Against a real GitHub repo, output validates against `tickets.v1.json`
- [ ] A ticket whose body has a later `Released from <spec>:` line has no spec
- [ ] A tracker whose reader is not built yet, or a text tracker with no supported mapping, exits 2 with a message naming it
- [ ] `scripts/test-plugin-tree.sh` asserts the schema ships in `plugin/runtime/schemas/`

### P3: `rubric next --json` lists each spec's next action

Created as #593

A new offline command prints `schema: 1`, `rubric_version`, `repo`, `inputs` (each spec branch to the commit read) and `actions`, with keys sorted and no timestamps. Actions are ordered by spec name, then step order, each with `id` (`<spec>:<step>`), `spec`, `step`, `mode`, `branch`, `args`, `prompt` and `why`. Steps come from `specstatus.collect` and `NEXT` with PR lookup off (D3); `intake` appears when `currentstate.check` reports missing. `args` come from `batches.claude_args` (deny flags included) and are empty for attended steps; the `claude_args` warnings stay on stderr. Ship `plugin/runtime/schemas/next.v1.json`.

**Acceptance criteria:**
- [ ] Two runs on the same `git_repo` fixture print the same bytes
- [ ] Output validates against `next.v1.json`
- [ ] A spec whose Completion Status has pending rows yields a `goal` action whose `args` equal the `claude_args` that `rubric launch` uses
- [ ] The deny flags hold repo-relative paths (D4: B), in `next` and `rubric launch` alike, and no absolute path of the checkout appears in the output
- [ ] A session launched with those flags in the repo root still refuses an edit the deny rules cover
- [ ] A repo without current state yields an `intake` action with id `intake`
- [ ] A config rubric can't read exits 2; a repo with nothing to do exits 0 with `actions: []`
- [ ] No network call (the test runs under the `safety_guard` socket block)

### P4: `rubric next --tickets` adds create and triage actions

Created as #594

With `--tickets <file>`, `next` reads the snapshot, records its sha256 in `inputs`, adds a `create` action for each tracker spec group that has no spec folder or plan, and adds one repo-level `triage` action listing tickets sorted by id with a reason: `ungrouped` (open, in no active spec's plan, not grouped in the tracker) or `open-in-completed-spec` (open, but in a completed spec's plan or group). Open tickets of an active spec produce no action. Without `--tickets`, neither action appears.

**Acceptance criteria:**
- [ ] A fixture snapshot with one ungrouped ticket, one in a completed spec and one in an active spec yields one `triage` action listing the first two with their reasons
- [ ] A tracker group with no spec folder yields a `create` action
- [ ] The snapshot's sha256 appears in `inputs`, and a snapshot that fails `tickets.v1.json` exits 2
- [ ] Two runs with the same snapshot print the same bytes

### P5: Document the launcher contract for outside callers

Created as #595

Add a guide page for outside callers, listed in `site/scripts/sync-content.mjs`. It covers the discovery rule (`claude plugin list --json`, the enabled `fullstack-dev-skills@fullstack-dev-skills` entry, narrowest scope first, no entry means no actions), the launch rule (`claude <caller's flags> <args> -- <prompt>` on `branch`), the schemas as a stable contract, and the exit codes. Add the new commands to `docs/architecture/api-reference.md` (new OP ids, route count, audit line) through its intake procedure, and to `docs/README.md`.

**Acceptance criteria:**
- [ ] The guide's commands, run in this repo, produce output that matches what the page says
- [ ] `rubric docs-drift` reports no drift for the api-reference
- [ ] The docs site builds with the new page

### P6: `spec:triage` closes open tickets of completed specs after the owner's OK

Created as #592

For a ticket that is open but in a completed spec, `spec:triage` checks that the work landed (a merged PR or a commit naming the ticket, through the existing flag checks), then proposes closing it, and closes it only with the owner's OK. It no longer releases such tickets for regrouping when the work landed. A ticket whose work did not land keeps today's release path. Update `plugin/commands/spec/triage.md`, `triage.yaml` (`close` in `adapter-operations`), the closing rule in `plugin/references/adapters/operations.md` §Rules, and `docs/workflow/spec-triage.md`.

**Acceptance criteria:**
- [ ] `triage.md` Step 2 proposes closing a landed ticket and releasing an unlanded one, and names the check for each
- [ ] `operations.md` §Rules names both `spec:complete` and `spec:triage` (with the owner's OK) as commands that close tickets
- [ ] `make validate` and `make test` pass

### P7: `rubric tickets` reads Jira

Created as #596

Add a Jira Cloud reader to `rubric tickets`, following `plugin/references/adapters/jira.md` (`POST /rest/api/3/search/jql`, the Epic as group). It authenticates with the owner's API token from documented environment variables and never writes it to a file. Same snapshot format and schema as P2.

**Acceptance criteria:**
- [ ] With the environment variables set, output against a real Jira project validates against `tickets.v1.json`
- [ ] With them unset, it exits 2 naming the missing variables
- [ ] The variables are named in the outside-caller guide

### P8: `rubric tickets` reads Linear

Created as #597

Add a Linear reader following `plugin/references/adapters/linear.md` (GraphQL), with the API key from a documented environment variable. Same snapshot format and schema as P2.

**Acceptance criteria:**
- [ ] With the key set, output against a real Linear team validates against `tickets.v1.json`
- [ ] With it unset, it exits 2 naming the variable
- [ ] The variable is named in the outside-caller guide

### P9: `rubric tickets` reads the text tracker's tiki and Backlog.md mappings

Created as #598

Add a reader for the two fixed mappings in `plugin/references/adapters/text.md` (tiki and Backlog.md). Any other `text.instructions` convention exits 2, because it has no fixed format to parse. Offline, since the tickets live in the repo.

**Acceptance criteria:**
- [ ] A fixture repo in each mapping yields a snapshot that validates against `tickets.v1.json`, with spec taken from the `Spec:` line rule
- [ ] Two runs print the same bytes
- [ ] Another text convention exits 2 naming the supported mappings

