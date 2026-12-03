---
command: intake:document-data-model
verified: d57e929
sources: [runtime/ticket_guard/marker.py, runtime/ticket_guard/evidence.py, runtime/ticket_guard/decisions.py, runtime/ticket_guard/runs.py, runtime/ticket_guard/block.py, runtime/ticket_guard/gitutil.py]
related: [architecture/api-reference.md, domain/user-model.md, domain/features.md, domain/glossary.md, security/security.md, security/authorization.md, system-description.md]
---
# Data Model

The repository has no database. The only code that persists data is the guard runtime, which keeps JSON and JSON Lines files under `<git-dir>/ticket-guard/` of the project it runs in. This doc describes those files. Owner decisions are the exception: they live under `<git-common-dir>/ticket-guard/`, which every worktree of the repository shares. All of these files are created on a user's machine and are never committed.

**Sources of truth:** `runtime/ticket_guard/marker.py::start` (the marker's fields), `runtime/ticket_guard/evidence.py::append` (the record envelope), `runtime/ticket_guard/runs.py::execute`, `runtime/ticket_guard/runs.py::red` and `runtime/ticket_guard/runs.py::green` (run records), `runtime/ticket_guard/decisions.py::decide` (decisions), `runtime/ticket_guard/gitutil.py::guard_dir` and `runtime/ticket_guard/gitutil.py::common_guard_dir` (the two folders).

> The settings file the guard reads, `.claude/workflow-config.json`, and `version.json` are configuration. The files the guard writes into a spec folder (`review/metrics.md`, `review/rollup.md`, `INDEX.md`, `current-state.json`) are reports rebuilt from other sources and are left out here.

## Entity relationship diagram

```mermaid
erDiagram
  MARKER ||--o{ EVIDENCE_RECORD : "names the ticket of"
  EVIDENCE_RECORD ||--o| RUN_LOG : "log_path"
  EVIDENCE_RECORD ||--o| BLOCKED_SAVE : "patch, untracked"
  DECISION }o--o| MARKER : "takes spec and session from"
  MARKER {
    string ticket
    string spec
    string mode
    string session_id
    string start_sha
  }
  EVIDENCE_RECORD {
    string event
    string at
  }
  DECISION {
    string row
    string status
    string spec
  }
```

## Entities

### Marker (`<git-dir>/ticket-guard/marker.json`, one per worktree)

Records the ticket in progress. `runtime/ticket_guard/marker.py::start` writes it, the hooks claim and update it, and `runtime/ticket_guard/marker.py::clear` deletes it. Every hook stands down when the file is missing. Writes go through `runtime/ticket_guard/gitutil.py::write_json`, a temp file renamed into place.

| Field | Type | Constraint | Flags | Notes |
|---|---|---|---|---|
| `version` | int | always 1 | | `runtime/ticket_guard/marker.py::VERSION`; never read back |
| `mode` | string | `attended` or `goal`, checked in `start` | state, privilege | Set from `--mode`. Goal mode makes the hooks deny instead of ask, and makes `decide` and `decisions import` refuse. A resume of the same ticket rewrites it; the refusal stays for the session that ran in goal mode |
| `spec` | string | a single path segment (`runtime/ticket_guard/gitutil.py::require_path_segment`) | | Used to build the spec folder path |
| `ticket` | string | a single path segment, same check | | Used to build the evidence and log file names |
| `branch` | string | the current branch at start | | Hooks stand down on any other branch |
| `clean_start` | bool | always true | | `start` refuses a dirty tree first |
| `start_sha` | string | HEAD at start | | What `block` restores to |
| `started_at` | string | UTC ISO time, seconds | state | Read by `runtime/ticket_guard/marker.py::age_warning` |
| `session_id` | string | empty until claimed | owner | Written by `runtime/ticket_guard/marker.py::claim` from the hook payload; hooks from another session stand down |
| `claimed_at` | string or null | | | Set with `session_id` |
| `blocked_at`, `blocked_stop` | string or null | | state | Written by the stop hook when the final message starts with `BLOCKED:`; cleared on claim |
| `green_failures` | int | starts at 0 | state | Counted by the stop hook against `guard.greenFailLimit` |
| `green_failed_at` | string or null | | state | Set once the limit is passed |

### Evidence record (`<git-dir>/ticket-guard/evidence/<ticket>.jsonl`, append-only)

One JSON object per line, written only through `runtime/ticket_guard/evidence.py::append`. Every record has `event` and `at`. On reading, a line that is not a JSON object raises an error naming the file and the line (`runtime/ticket_guard/gitutil.py::read_jsonl`); the fields are not validated.

| Field | Type | Constraint | Flags | Notes |
|---|---|---|---|---|
| `event` | string | one of the values under Enumerations | state | Positional argument of `append` |
| `at` | string | UTC ISO time, seconds | | `runtime/ticket_guard/evidence.py::now` |
| run fields | mixed | on `event: run` | | `phase`, `command`, `argv`, `cwd`, `exit_code`, `head_sha`, `tree_hash`, `log_path`, `log_sha256`, `started_at` from `execute` |
| `red_type`, `valid`, `reason`, `test_link`, `test_files`, `test_files_digest`, `test_file_digests` | mixed | on a RED run | state | `valid` decides whether the run counts as RED; `test_link` says whether the command or its output named a changed test file (`verified`, `unverified` or null); the digests freeze the test files |
| `source`, `tests_changed`, `amended_tests` | mixed | on a GREEN run | state | `source` is `wrapper` or `stop-hook` |
| `file`, `tool`, `owner_ticket`, `from_ticket` | string | on amendment events | owner | Written by the edit hooks |
| `mode`, `start_sha`, `session_id`, `caller_sessions` | mixed | on marker events | | Copied from the marker; `caller_sessions` holds the session ids in the caller's environment |
| `command`, `row`, `status`, `spec`, `reason`, `sessions` | mixed | on `decision_refused` | | A `decide` or `decisions import` the guard refused |

### Decision (`<git-common-dir>/ticket-guard/decisions.jsonl`, append-only)

An owner's ruling on a review row. `runtime/ticket_guard/decisions.py::decide` and `runtime/ticket_guard/decisions.py::import_` append; nothing edits or deletes a line. A worktree's earlier `decisions.jsonl` is merged into the shared file in time order the first time the guard reads or writes decisions there.

| Field | Type | Constraint | Flags | Notes |
|---|---|---|---|---|
| `row` | string | must be non-empty on import; not validated in `decide` | | A finding or ticket id such as F3 or T2 |
| `status` | string | one of `runtime/ticket_guard/decisions.py::STATUSES` | privilege | The gate treats these as owner-only statuses. Both writers refuse a goal run (`runtime/ticket_guard/decisions.py::_refuse_goal`) |
| `spec` | string or null | | | Null applies to every spec |
| `session_id` | string | `unknown` when none is found | | From `--session`, the environment, then the marker |
| `session_source` | string | `flag`, `environment`, `marker` or `unknown` | | Where `session_id` came from; absent on records written before it was added |
| `at` | string | UTC ISO time | | Orders the records |
| `imported_from` | string | only on imported records | | The path of the exported file |

### Run log (`<git-dir>/ticket-guard/logs/<ticket>-<phase>-<started>.log`)

The combined stdout and stderr of one RED or GREEN run, written by `runtime/ticket_guard/runs.py::execute`. The evidence record holds its path and sha256.

### Blocked save (`<git-dir>/ticket-guard/blocked/<ticket>.patch`, `<ticket>-untracked.tar.gz`)

The diff against the start SHA and a tarball of untracked files, written by `runtime/ticket_guard/block.py::_save_and_restore` before the tree is reset.

## Enumerations

| Type | Allowed values | Defined | Re-validated |
|---|---|---|---|
| Marker mode | `attended`, `goal` | `runtime/ticket_guard/marker.py::MODES` | argparse choices in `runtime/ticket_guard/cli.py::add_parser`, and in `start` |
| RED type | `test`, `stand-in`, `refactor` | `runtime/ticket_guard/runs.py::RED_TYPES` | argparse choices only |
| Decision status | `wontfix`, `rejection-accepted`, `accepted`, `answered`, `revoke` | `runtime/ticket_guard/decisions.py::STATUSES` | in `decide` and `import_` |
| Evidence event | `marker_start`, `marker_resume`, `marker_claim`, `marker_clear`, `run`, `amendment_requested`, `amendment_applied`, `blocked_stop`, `green_failure`, `blocked`, `docs_checked`, `decision_refused`, `boundary`, `tamper_scan` | no list; each is a literal at its call site | not validated |

## Relationships and integrity rules

- One marker per worktree. `start` refuses a second ticket while one exists, and resumes when the ticket and branch match.
- An evidence file belongs to the ticket in its file name. `runtime/ticket_guard/evidence.py::current` reads only the records from the last `marker_start` on.
- A decision joins to a spec by its `spec` field and to a review row by `row`. The most recent record per row wins, and a `revoke` removes the row (`runtime/ticket_guard/decisions.py::latest`).
- Nothing cascades. Clearing the marker leaves the evidence, logs and saves in place.
- `spec` and `ticket` must each be a single path segment before they reach a file path.

## Gotchas for implementers

- The store lives inside `.git`, so a fresh clone or a deleted working tree has none of it. `runtime/ticket_guard/decisions.py::export` is the only path that copies anything into the committed tree.
- JSON Lines appends are not locked. Two sessions writing the same ticket's evidence at once could interleave.
- `runtime/ticket_guard/marker.py::read` raises `CorruptGuardFile`, naming the file, when the marker is not a JSON object. A command prints it as one line; the hooks treat it as unreadable guard state.

## Accuracy audit

- 2026-11-28, at d57e929. Each marker field was checked against the dict in `runtime/ticket_guard/marker.py::start` and its writers in `runtime/ticket_guard/hooks.py::stop` and `runtime/ticket_guard/marker.py::claim`. Run fields were checked against `execute`, `red` and `green`. Event names were collected by searching `runtime/ticket_guard/` for calls to `evidence.append`. The flag search was repeated for state, owner, privilege and money fields; no money field exists. Findings raised: none.
- 2026-12-03, at a5d98bc, after the merge with `main`. A partial pass: only the statements that the fixes for the intake findings changed were rewritten (where decisions live, the checks on `spec` and `ticket`, the new record fields and the `decision_refused` event, and how an unreadable file is handled), each checked against the code or test named. The rest of the doc was not re-verified, so `verified:` still names the earlier commit.
