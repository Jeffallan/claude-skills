# Hooks and Guard Commands

What each ticket-guard hook does, and the guard commands the ticket commands call. The guard ships with the plugin as one Python file, `runtime/guard.pyz`; every call is written `guard ...` and runs as `uv run -q --no-project --python ">=3.11" "${CLAUDE_PLUGIN_ROOT}/runtime/guard.pyz" ...`. uv supplies a Python 3.11 or later when the machine has none, and nothing is fetched from PyPI. Active markers, run evidence, logs and blocked patches live under `$(git rev-parse --git-dir)/ticket-guard/`, so nothing written there is committed and each worktree has its own. Owner decisions (`decisions.jsonl`) live in the common git directory, `$(git rev-parse --git-common-dir)/ticket-guard/decisions.jsonl`, so decisions recorded in one worktree are shared across every worktree of the repository (any legacy per-worktree `decisions.jsonl` is moved there once on first access); `guard decisions export` copies a spec's decisions to its `review/` folder for git history, and on another clone the owner runs `guard decisions import` to add them to that clone's store. Both carry each record's `kind` and `digest`, which bind a decision to what the owner ruled on. The gate reads only the local store.

## When to use this reference

- A hook denied an edit, asked for approval, or blocked a stop, and you need to know why.
- You are resuming a ticket and need the meaning of a marker field.
- You are checking which guard command a ticket step calls.

## When not to use it

- To decide what a ticket should do: the ticket's section of the plan decides that.
- To record an owner decision: `guard decide` and `guard decisions import` are attended only and never part of a ticket. `guard decide <id> <status> --spec <spec>` needs the spec (the flag, or an active marker that names it) and refuses an id the spec does not hold; the rollup and gate reference that `spec:review` reads has the rules. A session that held a goal-mode marker in any worktree of the repository is refused both, from every worktree, also after the marker is gone.

## The marker gate

Every hook runs the same shell test first:

```sh
m="$(git -C "${CLAUDE_PROJECT_DIR:-.}" rev-parse --absolute-git-dir 2>/dev/null)/ticket-guard/marker.json"
[ -f "$m" ] || exit 0
exec uv run -q --no-project --python ">=3.11" "${CLAUDE_PLUGIN_ROOT}/runtime/guard.pyz" hook <event>
```

A session with no ticket pays about 2 ms per hooked call for the file test (1.9 ms measured 2026-11-11); ticket work pays about 80 ms to start Python and the guard (median of 20 runs, 2026-11-12), with nothing fetched from the network. Outside a git repo the path doesn't exist and the hook exits 0.

The runtime then stands down (prints nothing, exits 0) when the marker belongs to another session, another branch, or the input is malformed. The first hook call after `guard marker start` claims the marker for its session; a new session re-claims it only through `ticket:execute`.

Unreadable guard state is different from a missing marker: when `marker.json`, a guard JSONL file or `.claude/workflow-config.json` exists but does not parse, the hooks fail safe rather than standing down. `PreToolUse` denies the tool call and `Stop` blocks the stop, each with a one-line message naming the file. `Stop` blocks once per fault: the next stop goes through with a warning that the guard did not run and GREEN was not checked, because a session cannot repair the file and would only loop; `PostToolUse` cannot undo a write that already ran, so it and `SessionStart` surface the same warning. Repair the file and retry; remove `marker.json` by hand only when discarding the in-progress ticket is safe.

An error inside a hook is handled by mode. In a goal run it fails safe the same way, with a message that quotes the error and tells the session to end with `BLOCKED: guard could not run`: nobody is watching, so the call is not let through unchecked. A marker that cannot be read counts as a goal run. In an attended session the hook prints `ticket-guard hook error` and lets the call through, so a guard bug cannot lock the owner out of their own edits.

In goal mode, `PreToolUse` also denies an edit-tool call that targets the guard's own files: the worktree's `ticket-guard/` folder and the shared one that holds `decisions.jsonl`. Guard commands are the only writers. The hook sees edit tools only. A shell command that writes those files is outside the guard.

When `uv` is missing or can't get a Python 3.11 or later, the hook exits non-zero, Claude Code treats that as a non-blocking error, and the edit goes through. The boundary checks in `ticket:complete` still catch what the hook missed.

## Hooks

| Event | Matcher | What the runtime does |
|-------|---------|------------------------|
| `PreToolUse` | `Write`, `Edit`, `MultiEdit`, `NotebookEdit`, `Bash` | Claims the marker on first call. On an edit to a frozen RED test: goal mode denies it; attended mode asks and logs `amendment_requested`. In goal mode it also denies edits under `text.ticketsDir`. `Bash` is matched only so the claim happens early; Bash calls are never denied in normal operation |
| `PostToolUse` | `Write`, `Edit`, `MultiEdit`, `NotebookEdit` | After an approved edit to a frozen RED test runs, logs `amendment_applied`. GREEN accepts a frozen test changed after RED only when such a record covers it, and the summary names the file |
| `Stop` | none | Goal mode only. Re-runs the latest GREEN command (else the RED one) and blocks the stop while it fails or a frozen test changed, naming the command and the log tail. It ignores `stop_hook_active`. After `guard.greenFailLimit` consecutive failures (default 3) it lets the stop through and records `green_failure`, so `ticket:complete` fails the ticket. A final message starting with `BLOCKED:` always passes |
| `SessionStart` | `compact` | Prints the ticket, the mode and the next step, so the session can continue after a compaction drops earlier context. It runs in every session start after a compaction, and costs a file check when no ticket is in progress |

All four hooks ship in the plugin's `hooks/hooks.json` (F11, 2026-11-11). They used to live in this skill's frontmatter, which registered them only once the skill was invoked, so a resumed session had no guard until its next ticket. Plugin hooks run in every session of every plugin user: with no marker each one costs one `git rev-parse` and a file test, about 1.9 ms per hooked call (measured 2026-11-11; a bare `bash -c true` is 0.8 ms).

## Marker fields

| Field | Meaning |
|-------|---------|
| `mode` | `goal` or `attended`, from `guard marker start --mode` |
| `spec`, `ticket`, `branch` | What is in progress, and where |
| `start_sha` | HEAD when the ticket started; everything after it belongs to the ticket |
| `session_id`, `claimed_at` | The claiming session |
| `green_failures` | Consecutive GREEN failures counted by the Stop hook |
| `blocked_at`, `blocked_stop` | Set when a final message started with `BLOCKED:` |

`guard marker status` prints the marker and warns when it is older than `guard.markerWarnHours` (default 24).

## Commands by ticket step

| Step | Command | Notes |
|------|---------|-------|
| Start | `guard marker start <spec> <ticket> --mode goal\|attended` | Refuses a dirty tree, except the spec's `implementation-plan.md`. Resumes the same ticket; refuses another ticket's marker. A session that ran the ticket in goal mode cannot resume it as attended; the owner does that from another session. A fresh start of a ticket that already has its commit is refused in goal mode, and from a session that ran it in goal mode; the owner reopens it from an attended session. A ticket whose commit was reverted starts again; the spec's `implementation-plan.md` and `assumptions.md` are left out of that check. A ticket id that already has a commit in this clone is refused whichever spec is named, and the owner starts it from an attended session |
| RED | `guard run red [--type test\|stand-in\|refactor] -- <command>` | RED only when the command fails, no non-test file changed since the start SHA, the failure is not a collection or import error, and the command or its output names a changed test file (repo path, file name, or the name without its extension). When the output reports a failure and names none, RED is recorded with `test_link: unverified`, a note prints, and the summary line says the run was not tied to the test files by name. In a goal run that RED is refused. A `test` run is also refused when a failing test its output names (pytest `FAILED` lines, unittest `FAIL:` lines) sits in a file the ticket did not add or change; the message starts `RED is not valid:` and names the test. That check runs only for a plain runner command: an optional leading `cd <dir> &&` (a relative folder with no `..` part), then, after an optional bare `uv run` or `poetry run`, one call of `pytest`, `py.test`, `python -m pytest`, `python3 -m pytest`, `python3.<n> -m pytest`, `python -m unittest` or `python3 -m unittest`, and nothing after it. The arguments are paths, node ids or module names, and only these options: `-q`, `-v`, `-vv`, `-x`, `-s`, `-l`, `--lf`, `--ff`, `-ra`, `-rN`, `--no-header`, `--tb=<word>`, `--maxfail=<n>`, `-k <word>`, `-m <word>` and `-p <word>` for pytest, and `-v`, `-q`, `-f` and `-b` for unittest. Every other command is accepted without the check: `uv run` or `poetry run` with an option of its own, a wrapper such as `env`, `timeout`, `sh -c`, `make`, `tox`, `nox` or `npm`, a path to an interpreter, a leading `NAME=value`, any other option, `unittest discover`, a word with any character other than a letter, a digit or one of `_ . / : = , + - @` (so every shell character, a brace, a wildcard, a bracket and a tilde; the value of `-k`, `-m` or `-p` may also hold spaces), an empty word, a line break, and a leading `cd` while `CDPATH` is set, unless its folder starts with `./`. Output the guard cannot read is accepted the same way. A plain run with a failing test that maps to no single file under the folder the command ran in is accepted too, unless another failing test the guard did place sits in a file the ticket did not add or change. In each of these cases the record's `failed_tests` says `not checked` for the whole run, and the summary line says `failed tests: not checked`. `stand-in` needs only a failure; `refactor` needs the full suite passing and freezes every test file |
| GREEN | `guard run green -- <command>` | Records command, exit code, HEAD and log digest; refuses when a frozen test changed without an approved amendment |
| Block | `guard block <ticket> "<reason>" [--start <sha>] [--question "<text>"]` | On the marker's ticket: saves the patch and untracked files, restores the start SHA, writes the Blocked row, clears the marker. `--question` also appends a row to the plan's Open questions table (next number, the ticket, the question, `Asked by` the marker's mode or `attended` with no marker), so it lands in the same commit; refuses before changing anything when the plan has no Open questions table. Without a marker (a lost one): the same, from the start SHA of the ticket's last `marker_start` event or `--start`, logging `marker_clear` with `lost: true`. For a dependent with no evidence: writes only the row. Refuses when HEAD moved past the start SHA, and refuses `--start` while another ticket holds the marker |
| Re-run | `guard rerun` | Runs `verify` commands (else the last GREEN) on HEAD plus the uncommitted work in a temporary worktree. `--spec <name>` runs it for a spec-level recheck with no marker and records under `<name>-recheck` |
| RED replay | `guard red-replay` | Copies only the RED test files onto the start SHA and expects them to fail. Refactor tickets skip it |
| Tamper scan | `guard tamper-scan [--reason ID=TEXT ...]` | Flags deleted tests, added skips, changed snapshots, assertion-free tests. Exits 1 until each flag has a reason; goal mode ignores `--reason` |
| Docs affected | `guard docs-affected [--base <sha>] [--json]` | Lists docs under the docs root (`docsRoot`, default `docs`, the specs root excluded) that cite a symbol the diff touches as `` `path::symbol` `` or whose `sources:` globs match a file the diff adds, and the docs a changed doc names in its `related:` frontmatter, one hop. Each is `updated`, `checked` or `pending`. Default base: the ticket's start SHA |
| Docs checked | `guard docs-checked <doc> --reason "<why it still holds>"` | Records that an affected doc needs no change, with the run mode. The reason is stored on one line, with `)` written as `]` and a pipe as `/`, and a doc name with other characters is written with `%XX` escapes, so the plan's notes always read back whole. Allowed in goal mode, because it never stands alone: `spec:review` lists every waiver, and `guard gate` refuses until its docs reviewer rules on each one |
| Docs waivers | `guard docs-waivers <spec> [--base <sha>]` | Writes `docs-waivers.md` in the spec's `review/` folder: the plan's waivers and every doc changed by three words or fewer, each for the docs reviewer to rule `holds` or `wrong`. Exits 1 and writes nothing when a ticket's notes hold a `docs:` part it cannot read to the end |
| Docs drift | `guard docs-drift [--json]` | Lists each doc whose code changed since its `verified:` commit (a cited symbol, or any file a `sources:` glob matches), in commits that didn't also update the doc, and each doc edited by a commit with no `Intake:` or `Ticket:` trailer |
| Docs check | `guard docs-check` | Exits 1 on a `related:` doc that is missing or doesn't link back, a citation whose file or symbol is gone, and a `verified:` that isn't a commit |
| Plan check | `guard plan-check <spec> [--skills-dir <dir>]` | Exits 1 and names each ticket not yet Done, Already done or Blocked whose plan section is missing, lacks a `Skill:`, `Docs:`, `Depends on:`, `Type:`, `RED:` or `RED files:` line, a `Proved:` line when its type is `test`, or its acceptance criteria, names a RED file the guard's test patterns do not match, has a `Type:` that is not one of `test`, `test-gap`, `stand-in` and `refactor`, or names a skill this plugin does not have, and each ticket whose `Depends on:` line names a ticket that runs later, is not in the plan, forms a cycle or differs from the Execution Order table. It names a status that is not one of Pending, Done, Already done and Blocked and, when the Execution Order table has rows, a ticket that only one of the two tables has. It also refuses a goal prompt that lists a ticket the plan has as Done, Blocked or not at all, omits one that is not yet Done, Already done or Blocked, or marks a check as needing a ticket outside the plan, so it is true only before a run starts. Another plugin's skill only gets a warning. Writes nothing |
| Timings | (no command) | Every recorded run carries `duration_s`. `guard rerun` prints each command's seconds and a total, and warns on stderr when the `verify` commands take longer than `guard.verifyWarnSeconds` (default 90); the warning never changes the exit code |
| Launch command | `guard launch <spec> [--batch] [--batch-size N] [--claude BIN]` | Prints the shell command that starts a goal run, one flag per line and shell-quoted, with the flags `guard run-batches` passes. `--batch` prints the next-batch form and exits 1 when every ticket is Done or Blocked. It starts no session |
| Test files | `guard test-files [--json] [--set <pattern> ...]` | Lists the tracked files the test patterns match, by folder with a count, and under the default patterns an `explicit:` line holding the defaults written as patterns. `--set`, once per pattern, first writes `guard.testPatterns` to the workflow config; it is refused while a ticket runs in goal mode |
| Summary | `guard summary [--accept-lost-marker]` | Prints the Completion Status notes line, with the docs updated or checked; exits 1 listing missing evidence, including an affected doc still pending. `--accept-lost-marker` is attended only |
| Finish | `guard marker clear` | Called by `ticket:complete` after the commit. From the session that ran the ticket in goal mode it is refused until a commit since the start carries `Ticket: <id>`; the owner clears a stale marker from another session or a terminal |
| Owner decisions | `guard decisions export <spec>`, `guard decisions import <spec>` | Not a ticket step: `spec:review` and `spec:complete` call them. `export` overwrites the spec's `review/decisions.jsonl` with every local decision the gate reads for that spec, sorted by time. `import` is attended only. It refuses in goal mode and in a session that held a goal-mode marker in this clone, as `guard decide` does. Once a clone has run in goal mode, both also refuse a caller whose session id is unknown; outside Claude Code the owner names the session with `guard decide --session`. Each decision records where its session id came from (`session_source`). `import` appends each exported record the local log lacks, tagged `imported_from`, and prints them. Records travel whole, `kind`, `digest` and `round` included, so an imported decision is bound to the same content as the one recorded. A PR-feedback row is identified by its round and its ID, so a decision on an ID that several rounds hold is recorded with `guard decide <id> <status> --spec <spec> --round <n>` |

Exit codes: 0 success, 1 refusal, 2 outside a git repo. Hooks always exit 0 and block through their output.

## Evidence record

`ticket-guard/evidence/<ticket>.jsonl` holds one JSON object per event: `marker_start`, `marker_claim`, `red`, `green`, `amendment_requested`, `amendment_applied`, `green_failure`, `blocked`, `marker_clear`, `docs_checked`, `decision_refused` and the boundary results. A `decision_refused` record is a `guard decide` or `guard decisions import` the guard refused: the command, the row and status asked for, the spec, the reason and the caller's session ids. It goes to the ticket that holds the goal-mode marker, or to the ticket of the clone's latest goal-mode marker when none is active. Logs of each run sit in `ticket-guard/logs/` with their sha256 in the record. `ticket:complete` copies the summary line into the plan; the record itself stays local and is never committed.

## Troubleshooting

| Symptom | Cause | What to do |
|---------|-------|------------|
| Every edit to a test is denied | The test was frozen by RED in goal mode | Fix the code, not the test. When the test itself is wrong, block the ticket |
| The stop keeps getting blocked | GREEN fails | Fix the failure; after the limit the stop is let through and the ticket fails at `ticket:complete`, so block it instead of looping |
| Hooks do nothing | No marker, another session's marker, or another branch | Run `guard marker status`; resume through `ticket:execute` |
| `guard summary` reports a lost marker | The marker vanished without `marker clear` | Goal mode: `guard block <ticket> "marker lost"`, which saves and restores without the marker. Attended: the owner may accept after the boundary checks pass |
| `uv` not found | uv isn't installed | Install uv; the config wizard checks for it |

## Related

- `test-master` for writing the RED tests the guard records.
- `debugging-wizard` when GREEN keeps failing and the cause isn't obvious.
