---
command: intake:document-data-model
verified: 606a0ea
sources: [runtime/ticket_guard/marker.py, runtime/ticket_guard/evidence.py, runtime/ticket_guard/decisions.py, runtime/ticket_guard/runs.py, runtime/ticket_guard/block.py, runtime/ticket_guard/gitutil.py]
related: [architecture/api-reference.md, domain/user-model.md, domain/features.md, domain/glossary.md, security/security.md, security/authorization.md, system-description.md]
---
# Data Model

The repository has no database. The only code that persists data is the guard runtime, which keeps JSON and JSON Lines files under `<git-dir>/ticket-guard/` of the project it runs in. This doc describes those files. Owner decisions are the exception: they live under `<git-common-dir>/ticket-guard/`, which every worktree of the repository shares. All of these files are created on a user's machine and are never committed.

**Sources of truth:** `runtime/ticket_guard/marker.py::start` (the marker's fields), `runtime/ticket_guard/evidence.py::append` (the record envelope), `runtime/ticket_guard/runs.py::execute`, `runtime/ticket_guard/runs.py::red` and `runtime/ticket_guard/runs.py::green` (run records), `runtime/ticket_guard/decisions.py::decide` (decisions), `runtime/ticket_guard/gitutil.py::guard_dir` and `runtime/ticket_guard/gitutil.py::common_guard_dir` (the two folders).

> The settings file the guard reads, `.claude/workflow-config.json`, and `version.json` are configuration. The guard writes one key of the settings file, `guard.testPatterns`, and only when `guard test-files --set` is run (`runtime/ticket_guard/settings.py::write`). The files the guard writes into a spec folder (`review/metrics.md`, `review/rollup.md`, `INDEX.md`, `current-state.json`) are reports rebuilt from other sources and are left out here.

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
    string kind
    string digest
    string round
  }
```

## Entities

### Marker (`<git-dir>/ticket-guard/marker.json`, one per worktree)

Records the ticket in progress. `runtime/ticket_guard/marker.py::start` writes it, the hooks claim and update it, and `runtime/ticket_guard/marker.py::clear` deletes it. Every hook stands down when the file is missing. Writes go through `runtime/ticket_guard/gitutil.py::write_json`, a temp file renamed into place.

| Field | Type | Constraint | Flags | Notes |
|---|---|---|---|---|
| `version` | int | always 1 | | `runtime/ticket_guard/marker.py::VERSION`; never read back |
| `mode` | string | `attended` or `goal`, checked in `start` | state, privilege | Set from `--mode`. Goal mode makes the hooks deny instead of ask, and makes `decide` and `decisions import` refuse; the full list of places that read the mode is in [authorization.md](../security/authorization.md). A resume of the same ticket rewrites it, except that a session that ran the ticket in goal mode cannot resume it as attended (`runtime/ticket_guard/marker.py::refuse_goal_session`); the refusal stays for the session that ran in goal mode |
| `spec` | string | a single path segment (`runtime/ticket_guard/gitutil.py::require_path_segment`) | | Used to build the spec folder path |
| `ticket` | string | a single path segment, same check | | Used to build the evidence and log file names |
| `branch` | string | the current branch at start | | Hooks stand down on any other branch |
| `clean_start` | bool | always true | | `start` refuses a dirty tree first; the spec's `implementation-plan.md` does not count |
| `start_sha` | string | HEAD at start | | What `block` restores to |
| `started_at` | string | UTC ISO time, seconds | state | Read by `runtime/ticket_guard/marker.py::age_warning` |
| `session_id` | string | empty until claimed, and emptied again on a resume | owner | Written by `runtime/ticket_guard/marker.py::claim` from the hook payload; hooks from another session stand down |
| `claimed_at` | string or null | | | Set with `session_id` |
| `blocked_at`, `blocked_stop` | string or null | | state | Written by the stop hook when the final message starts with `BLOCKED:`; cleared on claim |
| `green_failures` | int | starts at 0 | state | Counted by the stop hook against `guard.greenFailLimit` |
| `green_failed_at` | string or null | | state | Set once the limit is passed |
| `test_patterns` | list of strings, or the string `default` | set at start, left alone on a resume; absent in a marker an older guard wrote | | `guard.testPatterns` as the working tree held it when the ticket started (`runtime/ticket_guard/marker.py::start`). RED and the tamper scan decide which files are tests from this field. The scan reads the settings file again only to compare, and adds a `patterns-changed` flag when the working tree or HEAD holds a different list. For a marker an older guard wrote, which has no such field, the patterns come from the settings file as committed at the start SHA, or from the working tree when the file is not tracked there |

### Evidence record (`<git-dir>/ticket-guard/evidence/<ticket>.jsonl`, append-only)

One JSON object per line, written only through `runtime/ticket_guard/evidence.py::append`. Every record has `event` and `at`. On reading, a line that is not a JSON object raises an error naming the file and the line (`runtime/ticket_guard/gitutil.py::read_jsonl`); the fields are not validated.

| Field | Type | Constraint | Flags | Notes |
|---|---|---|---|---|
| `event` | string | one of the values under Enumerations | state | Positional argument of `append` |
| `at` | string | UTC ISO time, seconds | | `runtime/ticket_guard/evidence.py::now` |
| run fields | mixed | on `event: run` and `event: boundary` | | `phase`, `command`, `argv`, `cwd`, `exit_code`, `head_sha`, `tree_hash`, `log_path`, `log_sha256`, `started_at`, `duration_s` (seconds the command took, one decimal) from `execute`. A RED refused before its command ran (`runtime/ticket_guard/runs.py::red`) holds only `phase` and `command` of these |
| `red_type`, `valid`, `reason`, `test_link`, `failed_tests`, `test_files`, `test_files_digest`, `test_file_digests` | mixed | on a RED run | state | `valid` decides whether the run counts as RED; `test_link` says whether the command or its output named a changed test file (`verified`, `unverified` or null); `failed_tests` lists the failing tests the output named as `<repo path>::<name>`, or is `not checked` when the command is not a plain pytest or unittest command (the recognised forms are listed under `run red` in the API reference), when the guard could read no failing test, or when it cannot place one of them, or null when the check did not apply. `not checked` covers the whole run. There is one exception. When the command is plain and the guard places another failing test in a file the ticket did not add or change, the run is refused and the record holds the tests it did place. The digests freeze the test files |
| `source`, `tests_changed`, `amended_tests` | mixed | on a GREEN run | state | `source` is `wrapper` or `stop-hook` |
| `file`, `tool`, `owner_ticket`, `from_ticket` | string | on amendment events | owner | Written by the edit hooks |
| `mode`, `spec`, `start_sha`, `test_patterns`, `session_id`, `caller_sessions`, `head`, `lost`, `action`, `sessions` | mixed | on marker events | | Copied from the marker; `spec` and `test_patterns` are on `marker_start`; `caller_sessions` holds the session ids in the caller's environment. `head` is HEAD as `guard marker clear` found it, on its `marker_clear` record (`runtime/ticket_guard/marker.py::clear`), and `guard marker start` reads it as where that attempt of the ticket ended (`runtime/ticket_guard/marker.py::_refuse_committed`). `spec` on `marker_start` names the spec whose `implementation-plan.md` and `assumptions.md` that check leaves out when it decides whether the ticket was reverted (`runtime/ticket_guard/marker.py::_guard_files`); the start refusal itself counts the record whichever spec it names. `lost` is set on a `marker_clear` that `block` writes for a lost marker; `action` and `sessions` are on `marker_refused` |
| `command`, `row`, `status`, `spec`, `reason`, `sessions` | mixed | on `decision_refused` | | A `decide` or `decisions import` the guard refused |

### Decision (`<git-common-dir>/ticket-guard/decisions.jsonl`, append-only)

An owner's ruling on a review finding, a PR-feedback row, a Blocked ticket or a changed-assumption row. `runtime/ticket_guard/decisions.py::decide` and `runtime/ticket_guard/decisions.py::import_` append; nothing edits or deletes a line. A worktree's earlier `decisions.jsonl` is merged into the shared file in time order the first time the guard reads or writes decisions there.

| Field | Type | Constraint | Flags | Notes |
|---|---|---|---|---|
| `row` | string | must be non-empty on import; in `decide`, for every status but `revoke`, must be an id the spec holds on exactly one row of exactly one kind (`runtime/ticket_guard/decisions.py::subjects`; for a PR-feedback id, exactly one row of the round the decision is for, `runtime/ticket_guard/decisions.py::feedback_rows`), or a `<spec>:R<n>` id the history of the spec's `assumptions.md` holds | | A finding, PR-feedback or ticket id such as F3, P1 or T2, or a changed-assumption row id |
| `status` | string | one of `runtime/ticket_guard/decisions.py::STATUSES` | privilege | The gate treats these as owner-only statuses. Both writers refuse a goal run (`runtime/ticket_guard/decisions.py::_refuse_goal`) |
| `spec` | string; null only on a record an older guard wrote | `decide` refuses without one: `--spec`, or the spec of an active marker. Import does not check it | | A record with no spec is read for every spec, and counts only as an older record (see below) |
| `session_id` | string | `unknown` when none is found | | From `--session`, the environment, then the marker |
| `session_source` | string | `flag`, `environment`, `marker` or `unknown` | | Where `session_id` came from; absent on records written before it was added |
| `at` | string | UTC ISO time | | Orders the records |
| `imported_from` | string | only on imported records | | The path of the exported file |
| `kind` | string | one of `runtime/ticket_guard/decisions.py::KINDS`: `finding`, `feedback`, `ticket`, `changed`; on every record `decide` writes except a `revoke` | | What the owner ruled on, worked out from the spec's files and never from the status |
| `digest` | string | sha256, 64 hex characters; on every record `decide` writes except a `revoke` | | Binds the decision to the content ruled on, ignoring spacing (`runtime/ticket_guard/decisions.py::digest`). A finding: ID, the higher of Tier and Suggested, Location and Claim (`runtime/ticket_guard/decisions.py::finding_digest`). A PR-feedback row: ID, Location and Claim. A Blocked ticket: its id and its Notes cell. A changed-assumption row: its cells with its table's header cells |
| `round` | string | on every record `decide` writes for a PR-feedback row, and on a `revoke` given `--round`; import refuses a value that is not a string | | The PR-feedback round the decision is for: the text after `pr-feedback-` in the name of `review/pr-feedback-<round>.md` (`runtime/ticket_guard/decisions.py::feedback_round`). The same id in two rounds is two rows |
| `removed` | boolean | only with `kind: changed`, and only `true` | | The row was in the branch's history and not in the file when the owner ruled; the digest is of the row as it last read (`runtime/ticket_guard/decisions.py::row_digest`) |

A record with neither a `kind` key nor a `digest` key has the shape an older guard wrote (`runtime/ticket_guard/decisions.py::legacy`). A record with one of the two, or with an empty value for either, is neither bound nor older, and never counts.

### Run log (`<git-dir>/ticket-guard/logs/<ticket>-<phase>-<started>.log`)

The combined stdout and stderr of one run (RED, GREEN, or a boundary rerun, RED replay or one of their setup commands), written by `runtime/ticket_guard/runs.py::execute`. The evidence record holds its path and sha256, except for a setup command that passed, which leaves a log and no record.

### Blocked save (`<git-dir>/ticket-guard/blocked/<ticket>.patch`, `<ticket>-untracked.tar.gz`)

The diff against the start SHA and, when there are any, a tarball of untracked files, written by `runtime/ticket_guard/block.py::_save_and_restore` before the tree is reset. The spec's `implementation-plan.md` and `assumptions.md` are left out of both. The plan is kept as it is across the reset. Of `assumptions.md`, the changed-assumption rows added since the start SHA are kept and the rest of the file is restored. An `assumptions.md` that is a symlink is saved and removed like any other work.

## Enumerations

| Type | Allowed values | Defined | Re-validated |
|---|---|---|---|
| Marker mode | `attended`, `goal` | `runtime/ticket_guard/marker.py::MODES` | argparse choices in `runtime/ticket_guard/cli.py::add_parser`, and in `start` |
| RED type | `test`, `stand-in`, `refactor` | `runtime/ticket_guard/runs.py::RED_TYPES` | argparse choices only |
| Decision status | `wontfix`, `rejection-accepted`, `accepted`, `answered`, `revoke` | `runtime/ticket_guard/decisions.py::STATUSES` | in `decide` and `import_` |
| Evidence event | `marker_start`, `marker_resume`, `marker_claim`, `marker_clear`, `marker_refused`, `run`, `amendment_requested`, `amendment_applied`, `blocked_stop`, `green_failure`, `blocked`, `docs_checked`, `decision_refused`, `boundary`, `tamper_scan` | no list; each is a literal at its call site | not validated |

## Relationships and integrity rules

- One marker per worktree. `start` refuses a second ticket while one exists, and resumes when the ticket and branch match.
- An evidence file belongs to the ticket in its file name, except `<spec>-recheck.jsonl`, which holds a spec-level `guard rerun --spec` (`runtime/ticket_guard/boundary.py::rerun`). `runtime/ticket_guard/evidence.py::current` reads only the records from the last `marker_start` on.
- A decision joins to a spec by its `spec` field and to a review row by `row`, and for a PR-feedback row by `round` and `row`. A record that names a round counts only for that round's row. A `feedback` record with a digest and no round counts for the round whose row its digest matches. The gate reads the most recent record per kind and row that names the spec, a kind and a digest (`runtime/ticket_guard/decisions.py::standing`), and accepts it only while its digest equals the digest of the content as the spec reads now (`runtime/ticket_guard/decisions.py::subjects`). A `revoke` withdraws the row's records of every kind; one that names a round withdraws that round's decision only. A decision for one kind never clears a row of another kind.
- A row with no such record whose most recent record is an older one is still cleared by id, a PR-feedback id in every round that holds it, when the row is a finding, a PR-feedback row or a Blocked ticket and the status is one that clears that kind. The gate prints a `warning:` line for each. An older record never clears a changed-assumption row.
- Nothing cascades. Clearing the marker leaves the evidence, logs and saves in place.
- `spec` and `ticket` must each be a single path segment before they reach a file path.

## Gotchas for implementers

- The store lives inside `.git`, so a fresh clone or a deleted working tree has none of it. `runtime/ticket_guard/decisions.py::export` is the only path that copies anything into the committed tree.
- The decision store is not authenticated. A bound record with its `kind` and `digest` keys removed reads as an older record and clears its row by id again, and the gate's warning is the only sign.
- JSON Lines appends are not locked. Two sessions writing the same ticket's evidence at once could interleave.
- `runtime/ticket_guard/marker.py::read` raises `CorruptGuardFile`, naming the file, when the marker is not a JSON object. A command prints it as one line; the hooks treat it as unreadable guard state.

## Accuracy audit

- 2026-11-28, at d57e929. Each marker field was checked against the dict in `runtime/ticket_guard/marker.py::start` and its writers in `runtime/ticket_guard/hooks.py::stop` and `runtime/ticket_guard/marker.py::claim`. Run fields were checked against `execute`, `red` and `green`. Event names were collected by searching `runtime/ticket_guard/` for calls to `evidence.append`. The flag search was repeated for state, owner, privilege and money fields; no money field exists. Findings raised: none.
- 2026-12-03, at a5d98bc, after the merge with `main`. A partial pass: only the statements that the fixes for the intake findings changed were rewritten (where decisions live, the checks on `spec` and `ticket`, the new record fields and the `decision_refused` event, and how an unreadable file is handled), each checked against the code or test named. The rest of the doc was not re-verified, so `verified:` still names the earlier commit.
- 2026-12-07, at 606a0ea, ticket 512. A full pass over the guard modules by a read-only agent, whose report was checked against the code before each edit. Each record's field list was compared with the code that writes it and every citation was resolved. Nine statements changed: the resume rule on `mode`, the plan file left out of the clean-tree check, `session_id` emptied on a resume, the run fields on `boundary` records, the marker-event fields (`lost`, `action`, `sessions`), the runs that write a log, what a blocked ticket's save leaves out, the new `marker_refused` event and the spec-level recheck file. Left as they are, because they are true and only narrower than the code: the fields of the `blocked`, `green_failure`, `boundary`, `tamper_scan` and `docs_checked` events, which this doc names without listing, and the `corrupt-stop` flag file. Not checked: that no code outside `runtime/ticket_guard/` persists data.
- 2026-12-08, ticket current-state-and-drift-rv-13, on the working tree after 595001e. A partial pass over the Decision entity only: its field table (`row`, `spec`, the new `kind`, `digest` and `removed`), the older record shape, the two relationship bullets and one gotcha, each read against `runtime/ticket_guard/decisions.py::decide`, `runtime/ticket_guard/decisions.py::subjects`, `runtime/ticket_guard/decisions.py::standing`, `runtime/ticket_guard/decisions.py::legacy` and `runtime/ticket_guard/review.py::gate`, and against the tests in `runtime/tests/test_guard_review.py` that name them. The citation of a function that no longer exists was removed. The rest of the doc was not re-verified, so `verified:` still names the earlier commit.
