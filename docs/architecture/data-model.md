---
command: intake:document-data-model
verified: 57c998f5
sources: [runtime/rubric/decisions.py, runtime/rubric/block.py, runtime/rubric/gitutil.py, runtime/rubric/cli.py, runtime/rubric/observations.py]
related: [architecture/api-reference.md, domain/user-model.md, domain/features.md, domain/glossary.md, security/security.md, security/authorization.md, system-description.md]
---
# Data Model

The repository has no database. rubric, the one program left since the ticket guard was removed in v0.6.0, persists data in the project it runs in: owner decisions in `<git-common-dir>/ticket-guard/decisions.jsonl`, what `rubric block` saves, a patch and a tarball under `<git-dir>/rubric/blocked/`, and a run cache under `<git-common-dir>/rubric/cache/`; `rubric check` writes its tool reports to temporary folders outside the repository. Owner decisions and the run cache live under the common git directory, which every worktree of the repository shares. These files are created on a user's machine and are never committed. rubric's intake commands also read and write the observation files under `docs/intake-observations/` (`runtime/rubric/observations.py::DIR`), which are committed with the intake item that writes them. This doc describes those files.

**Sources of truth:** `runtime/rubric/decisions.py::decide` (decisions), `runtime/rubric/block.py::save_and_restore` (the blocked save), `runtime/rubric/gitutil.py::kept` (the run cache), `runtime/rubric/gitutil.py::guard_dir` and `runtime/rubric/gitutil.py::common_guard_dir` (the `ticket-guard` folder in each git directory), `runtime/rubric/observations.py::observation_problems` and `runtime/rubric/observations.py::verdict_problems` (the intake observation files, whose full shape `plugin/references/intake/observations.md` sets).

> The settings file rubric reads, `.claude/workflow-config.json`, `version.json` and the git setting `branch.<branch>.specBase` (written by `spec:triage`, read by `runtime/rubric/metrics.py::base_ref`) are configuration; rubric writes none of them. The files rubric writes into a spec folder (`review/metrics.md`, `review/decisions.jsonl` from `rubric decisions export`, `INDEX.md`), `docs/current-state.json`, and the intake tracker and Gotchas sections that `rubric intake-file` rewrites are reports rebuilt from other sources and are left out here (`runtime/rubric/cli.py::cmd_metrics`, `runtime/rubric/cli.py::cmd_spec_index`, `runtime/rubric/currentstate.py::write`).

## Entity relationship diagram

```mermaid
erDiagram
  SPEC ||--o{ DECISION : "spec"
  SPEC ||--o{ BLOCKED_SAVE : "ticket of"
  DECISION {
    string row
    string status
    string spec
    string kind
    string digest
    string round
  }
  BLOCKED_SAVE {
    string patch
    string untracked
  }
  OBSERVATION ||--|| VERDICT : "id"
  OBSERVATION ||--o| FINDING_ID : "id in ids.json"
  OBSERVATION {
    string id
    string doc
    string where
    string does
  }
  VERDICT {
    string id
    string verdict
    string same_as
  }
  FINDING_ID {
    string finding
    string where
    string does
  }
```

## Entities

### Decision (`<git-common-dir>/ticket-guard/decisions.jsonl`, append-only)

An owner's ruling on a review finding, a PR-feedback row, a Blocked ticket or a changed-assumption row. `runtime/rubric/decisions.py::decide` and `runtime/rubric/decisions.py::import_` append; nothing edits or deletes a line. A worktree's earlier `<git-dir>/ticket-guard/decisions.jsonl` is merged into the shared file in time order, and deleted, the first time rubric reads or writes decisions there (`runtime/rubric/decisions.py::_ensure_shared_store`). The file keeps the folder name and the record shape the v0.5.4 guard used, so a v0.5.4 store reads as it is. No check gates on the store any more: `rubric decisions export` copies it out, and `spec:review` shows that copy beside the committed `review/decisions.jsonl` for the owner to read.

| Field | Type | Constraint | Flags | Notes |
|---|---|---|---|---|
| `row` | string | must be non-empty on import; in `decide`, for every status but `revoke`, must be an id the spec holds on exactly one row of exactly one kind (`runtime/rubric/decisions.py::subjects`; for a PR-feedback id, exactly one row of the round the decision is for, `runtime/rubric/decisions.py::feedback_rows`), or a `<spec>:R<n>` id the history of the spec's `assumptions.md` holds | | A finding, PR-feedback or ticket id such as F3, P1 or T2, or a changed-assumption row id |
| `status` | string | one of `runtime/rubric/decisions.py::STATUSES` | privilege | Owner-only statuses. The code refuses no caller; goal runs are kept out of `decide` and `decisions import` by the deny rules of a goal launch (`runtime/rubric/batches.py::DENY`) |
| `spec` | string; null only on a record an older guard wrote | `decide` refuses without `--spec`. Import does not check it | | A record with no spec is read for every spec (`runtime/rubric/decisions.py::for_spec`) |
| `session_id` | string | `unknown` when none is found | | From `--session`, else the environment (`runtime/rubric/decisions.py::caller_sessions`) |
| `session_source` | string | `flag`, `environment` or `unknown`; `marker` on a record the v0.5.4 guard wrote | | Where `session_id` came from; absent on records written before it was added |
| `at` | string | UTC ISO time, seconds (`runtime/rubric/decisions.py::now`) | | Orders the records |
| `imported_from` | string | only on imported records | | The path of the exported file |
| `kind` | string | `finding`, `feedback`, `ticket` or `changed`, the keys of `runtime/rubric/decisions.py::NAMES`; on every record `decide` writes except a `revoke` | | What the owner ruled on, worked out from the spec's files and never from the status |
| `digest` | string | sha256, 64 hex characters; on every record `decide` writes except a `revoke` | | Binds the decision to the content ruled on, ignoring spacing (`runtime/rubric/decisions.py::digest`). A finding: ID, the higher of Tier and Suggested, Location and Claim (`runtime/rubric/decisions.py::finding_digest`). A PR-feedback row: ID, Location and Claim. A Blocked ticket: its id and its Notes cell. A changed-assumption row: its cells with its table's header cells |
| `round` | string | on every record `decide` writes for a PR-feedback row, and on a `revoke` given `--round`; import refuses a value that is not a string | | The PR-feedback round the decision is for: the text after `pr-feedback-` in the name of `review/pr-feedback-<round>.md` (`runtime/rubric/decisions.py::feedback_round`). The same id in two rounds is two rows |
| `removed` | boolean | only with `kind: changed`, and only `true` | | The row was in the branch's history and not in the file when the owner ruled; the digest is of the row as it last read (`runtime/rubric/decisions.py::row_digest`) |

A record with neither a `kind` key nor a `digest` key has the shape the v0.5.4 guard wrote (`runtime/rubric/decisions.py::legacy`). `rubric decisions export` writes such records with the rest.

### Blocked save (`<git-dir>/rubric/blocked/<ticket>.patch`, `<ticket>-untracked.tar.gz`, `<ticket>-assumptions.md`)

The diff against HEAD and, when there are any, a tarball of untracked files, written by `runtime/rubric/block.py::save_and_restore` before the tree is reset. The spec's `implementation-plan.md` and `assumptions.md` are left out of both. The plan is kept as it is across the reset. Of `assumptions.md`, the changed-assumption rows the ticket added are kept and the rest of the file is restored (`runtime/rubric/plan.py::keep_added_rows`); when that drops any other edit, the ticket's copy is saved first as `<ticket>-assumptions.md`. A saved non-empty patch is kept when a retry finds nothing left to save, and a saved `<ticket>-assumptions.md` is kept when a retry drops no edit. `rubric block` names each saved file in its output (`runtime/rubric/cli.py::cmd_block`, `runtime/rubric/block.py::block`).

### Leftover marker (`<git-dir>/ticket-guard/marker.json`)

A v0.5.4 guard kept its ticket marker here. Nothing in v0.6.0 reads it: `rubric block` and the plan commit ignore it, and `rubric spec-status` only warns that it is there and prints the `rm` command that deletes it (`runtime/rubric/cli.py::cmd_spec_status`). The evidence, run logs, rewrite approvals and blocked saves the guard kept beside it under `<git-dir>/ticket-guard/` are not read either.

### Run cache (`<git-common-dir>/rubric/cache/<sha256>.json`, one file per run)

Finished runs that rubric may replay instead of running again: the suite runs of `rubric check` and its RED check (`runtime/rubric/junit.py::run_at`), its coverage runs (`runtime/rubric/coverage.py::measure`), and the commands `rubric cached` runs (`runtime/rubric/cli.py::cmd_cached`, through `runtime/rubric/gitutil.py::cached_run`). `rubric intake-check` runs its suite through the same `cached_run` (`runtime/rubric/intake.py::run_suite`), so a suite either command ran is the other's hit. `runtime/rubric/gitutil.py::kept` reads and writes every entry; each file holds the JSON result of one run, such as the exit code, stdout and stderr and the time of a `rubric cached` run.

| Part | Rule | Code |
|---|---|---|
| File name | sha256 of the rubric build followed by the caller's key. The build is a hash of the `.pyz` rubric runs from, or of the `.py` files beside `gitutil.py` when it runs from source, so a new build never reuses an old build's run | `runtime/rubric/gitutil.py::kept`, `runtime/rubric/gitutil.py::_build` |
| Code part of the key | A hash of every tracked file at a commit or tree except those under the docs root (`docsRoot`, default `docs`), every `*.md` file and the settings file `.claude/workflow-config.json`, plus that file's `rubric` block, which stands in for the whole file. Untracked and ignored files are not in it. `rubric cached` hashes the tracked files as they are on disk, uncommitted changes included, built in a copy of the index | `runtime/rubric/gitutil.py::code_key`, `runtime/rubric/gitutil.py::worktree_tree` |
| Rest of the key | The kind of run (`junit`, `coverage` or `cached`) and its command. A suite run adds the report path and the setup commands; RED adds the overlay it applies at the parent commit. A coverage run adds the report path, the commit whose coverage settings apply, the JUnit report path and the setup commands. `rubric cached` and `rubric intake-check` add the argv and the folder it runs from, relative to the repository root | `runtime/rubric/junit.py::run_at`, `runtime/rubric/red.py`, `runtime/rubric/coverage.py::measure`, `runtime/rubric/gitutil.py::cached_run` |
| Bound | At most `rubric.cacheEntries` entries (default 200) and `rubric.cacheMB` megabytes together (default 200). A hit sets the entry's mtime to now; after each write the entries are sorted by mtime, newest first, and every one past either bound is deleted | `runtime/rubric/gitutil.py::kept`, `runtime/rubric/gitutil.py::_evict` |
| Writes | Atomic: a temp file in the same folder, then a rename (`runtime/rubric/gitutil.py::write_json`). An entry that cannot be read or parsed is run again and overwritten | `runtime/rubric/gitutil.py::kept` |
| Not kept | A run with a problem and no cases: a suite or coverage run that crashed or wrote no report, a `rubric cached` command that could not start (exit 127) or was killed by a signal (exit 128 plus the signal) | `runtime/rubric/gitutil.py::kept`, `runtime/rubric/gitutil.py::cached_run` |
| Bypass | `--no-cache` on `rubric check` or `rubric cached` skips the lookup, runs again and overwrites the entry | `runtime/rubric/cli.py::cmd_check`, `runtime/rubric/cli.py::cmd_cached` |

### Intake observations (`docs/intake-observations/`, committed)

What intake's doc writers observed in the code, the adjudicator's verdict on each observation, and what the five `rubric intake-*` commands file from them. The agents write the observations, verdicts and test results; rubric checks them and writes the rest. Every rubric write goes through `runtime/rubric/observations.py::_write`, which writes only a change, so a second run with the same inputs leaves each file as it was. Nothing in rubric deletes an observation or a verdict.

| File | Written by | Rule in code | Code |
|---|---|---|---|
| `<slug>.json` | the doc's writer, or a testing writer | A JSON array. Each `id` is `<slug>-<n>` and unique across every file; `doc` must map to the file's slug; `where` must name a file and a symbol joined by `::`; `evidence` needs at least one item; each `evidence` and `intent` item needs a known `kind`, a `ref` and an `outcome`; a field outside `FIELDS` is refused. `<slug>` is the doc's path under `docs/` without `.md`, `/` written as `__` | `runtime/rubric/observations.py::observation_problems`, `runtime/rubric/observations.py::load_observations`, `runtime/rubric/observations.py::slug_of` |
| `<slug>.verdicts.json` | the adjudicator | One verdict per observation id of that slug and no other id. A verdict names one of `VERDICTS` with the fields `NEEDS` lists for it, or a `same_as` that points at another observation with the same `where` and not at another `same_as`. `rubric intake-test-results` sets a defect's `confidence` to `confirmed` when its test confirms it | `runtime/rubric/observations.py::slug_verdict_problems`, `runtime/rubric/observations.py::verdict_problems`, `runtime/rubric/observations.py::_confirm` |
| `ids.json` | `rubric intake-file` | Observation id to `{finding, where, does}`. The defects of one cited symbol (the first word of `where`) share one `F-NNN`: the number a member already holds, matched by `where` and `does`, else the next number above every one in the tracker and in `ids.json` | `runtime/rubric/observations.py::assign` |
| `routes.json` | `rubric intake-route-tests` | Each testing item to its defect ids. A defect taken through `same_as`, and one whose `test_needed` layer is `evidence`, is routed nowhere | `runtime/rubric/observations.py::routes` |
| `results/<item>.json` | each testing writer | A JSON array; each result has an `outcome` of `OUTCOMES`; `blocked` needs a `note`, the others a `test`; an id routed elsewhere is taken only when its outcome is `contradicts` | `runtime/rubric/observations.py::result_problems` |
| `readjudicate.json` | `rubric intake-test-results` | The ids whose test contradicts their verdict, each with the test, the note and the verdict it had; an id listed by an earlier run keeps its earlier entry | `runtime/rubric/observations.py::test_results` |
| `debt.md` | `rubric intake-file` | Every `debt` verdict, rewritten whole | `runtime/rubric/observations.py::debt_md` |

## Enumerations

| Type | Allowed values | Defined | Re-validated |
|---|---|---|---|
| Decision status | `wontfix`, `rejection-accepted`, `accepted`, `answered`, `revoke` | `runtime/rubric/decisions.py::STATUSES` | in `decide` and `import_` |
| Decision kind | `finding`, `feedback`, `ticket`, `changed` | `runtime/rubric/decisions.py::NAMES` | not on import |
| Verdict | `defect`, `intended`, `debt`, `unknown` | `runtime/rubric/observations.py::VERDICTS` | by every `rubric intake-*` command that reads verdicts |
| Defect severity | `Critical`, `High`, `Medium`, `Low` | `runtime/rubric/observations.py::SEVERITIES` | same |
| Defect confidence | `confirmed`, `suspected` | `runtime/rubric/observations.py::verdict_problems` | same |
| Evidence kind | `code`, `probe`, `test`, `config`, `flow` | `runtime/rubric/observations.py::EVIDENCE_KINDS` | by every command that reads observations |
| Intent kind | `test`, `flow`, `config`, `comment`, `doc`, `ui` | `runtime/rubric/observations.py::INTENT_KINDS` | same |
| Test result outcome | `confirms`, `contradicts`, `blocked` | `runtime/rubric/observations.py::OUTCOMES` | in `rubric intake-test-results` |

## Relationships and integrity rules

- A decision joins to a spec by its `spec` field and to a review row by `row`, and for a PR-feedback row by `round` and `row`. A `revoke` with no round withdraws the row's records of every kind; one that names a round withdraws that round's decision only. These rules describe what a record means; since v0.6.0 no rubric command acts on them.
- An observation joins to its verdict by `id`, a verdict to another observation by `same_as`, and an `ids.json` entry to a finding in `docs/intake-findings.md` by `finding`. A verdict file with a missing, extra or repeated id stops every command that files verdicts (`runtime/rubric/observations.py::resolved`).
- Nothing cascades. A blocked save stays until someone deletes it.
- `spec` and `ticket` must each be a single path segment before they reach a file path (`runtime/rubric/gitutil.py::require_path_segment`).

## Gotchas for implementers

- The store lives inside `.git`, so a fresh clone or a deleted working tree has none of it. `runtime/rubric/decisions.py::export` is the only path that copies anything into the committed tree, and only when it writes to the default `review/decisions.jsonl` instead of an `--out` path.
- The decision store is not authenticated. A goal launch denies the `decide` and `decisions import` command forms (`runtime/rubric/batches.py::DENY`), but no rule denies a goal run's edit tools or a shell redirect the store's file: `runtime/rubric/batches.py::_edit_denies` now covers only the text tracker's ticket folder.
- JSON Lines appends are not locked. Two sessions appending decisions at once could interleave.

## Accuracy audit

- 2026-11-28, at d57e929. Each marker field was checked against the dict in `start` of the guard's marker module and its writers in `stop` of the guard's hooks module and `claim` of the guard's marker module. Run fields were checked against `execute`, `red` and `green`. Event names were collected by searching `runtime/ticket_guard/` for calls to `evidence.append`. The flag search was repeated for state, owner, privilege and money fields; no money field exists. Findings raised: none.
- 2026-12-03, at a5d98bc, after the merge with `main`. A partial pass: only the statements that the fixes for the intake findings changed were rewritten (where decisions live, the checks on `spec` and `ticket`, the new record fields and the `decision_refused` event, and how an unreadable file is handled), each checked against the code or test named. The rest of the doc was not re-verified, so `verified:` still names the earlier commit.
- 2026-12-07, at 606a0ea, ticket 512. A full pass over the guard modules by a read-only agent, whose report was checked against the code before each edit. Each record's field list was compared with the code that writes it and every citation was resolved. Nine statements changed: the resume rule on `mode`, the plan file left out of the clean-tree check, `session_id` emptied on a resume, the run fields on `boundary` records, the marker-event fields (`lost`, `action`, `sessions`), the runs that write a log, what a blocked ticket's save leaves out, the new `marker_refused` event and the spec-level recheck file. Left as they are, because they are true and only narrower than the code: the fields of the `blocked`, `green_failure`, `boundary`, tamper scan and `docs_checked` events, which this doc names without listing, and the `corrupt-stop` flag file. Not checked: that no code outside `runtime/ticket_guard/` persists data.
- 2026-12-08, ticket current-state-and-drift-rv-13, on the working tree after 595001e. A partial pass over the Decision entity only: its field table (`row`, `spec`, the new `kind`, `digest` and `removed`), the older record shape, the two relationship bullets and one gotcha, each read against `decide` of the guard's decisions module, `subjects` of the guard's decisions module, `standing` of the guard's decisions module, `legacy` of the guard's decisions module and `gate` of the guard's review module, and against the tests in `runtime/tests/test_guard_review.py` that name them. The citation of a function that no longer exists was removed. The rest of the doc was not re-verified, so `verified:` still names the earlier commit.
- 2026-12-11, spec rubric-review-flow, on the working tree after acc4f10. A partial pass: the Run cache entity was added and the opening paragraph now names it. Each row was read against `runtime/rubric/gitutil.py::kept`, `runtime/rubric/gitutil.py::code_key`, `runtime/rubric/gitutil.py::worktree_tree`, `runtime/rubric/gitutil.py::_evict`, `runtime/rubric/gitutil.py::_build`, `runtime/rubric/gitutil.py::write_json`, `runtime/rubric/cli.py::cmd_cached`, `runtime/rubric/junit.py::run_at`, `runtime/rubric/red.py` and `runtime/rubric/coverage.py::measure`. The rest of the doc was not re-verified, so `verified:` still names the earlier commit.
- 2026-12-12, spec guard-removal, on the working tree after 3771aa3. The Marker, Evidence record, Rewrite approval and Run log entities were removed with the guard modules that wrote them; a Leftover marker entry says what v0.6.0 does with a v0.5.4 file. The Decision entity was read again against `runtime/rubric/decisions.py::decide`, `runtime/rubric/decisions.py::_ensure_shared_store`, `runtime/rubric/decisions.py::export` and `runtime/rubric/decisions.py::import_`: the marker as a spec and session source, the goal-run refusal and the gate rules went. The Blocked save now describes `rubric block` only. The Run cache entity was not re-checked.
- 2026-12-18, at 87782b6. A rerun for `rubric docs-drift`, which reported hand edits since 606a0ea and a change to `runtime/rubric/batches.py::DENY`. Every claim was read again against the code at HEAD. The Decision entity matches `runtime/rubric/decisions.py::decide`, `runtime/rubric/decisions.py::_ensure_shared_store`, `runtime/rubric/decisions.py::import_` and `runtime/rubric/decisions.py::export`; `DENY` still holds the `decide` and `decisions import` rules for the rubric, guard and `runtime` call forms, so the `status` row stands. The Blocked save was read against `runtime/rubric/block.py::save_and_restore` and `runtime/rubric/block.py::block`, the Leftover marker against `runtime/rubric/cli.py::cmd_spec_status`, and the Run cache against `runtime/rubric/gitutil.py::kept`, `runtime/rubric/gitutil.py::code_key`, `runtime/rubric/gitutil.py::_evict` and `runtime/rubric/gitutil.py::cached_run`; the hand edits there are kept as they were. Added: the Intake observations entity, its enumerations and its relationship bullet, read against `runtime/rubric/observations.py`, and the opening paragraph, ERD and sources now name it. The flag search found no money, owner or privilege field in the new files; `confidence` is the one state field. This repository has no `docs/intake-observations/` folder, so this doc has no observations file and its citations were checked against the code only. Findings raised: none.
- 2026-12-19, at 57c998f5. A rerun for `rubric docs-drift`, which reported changes since 87782b6 to `runtime/rubric/block.py::save_and_restore`, `runtime/rubric/block.py::block`, `runtime/rubric/cli.py::cmd_metrics`, `runtime/rubric/batches.py::DENY`, `runtime/rubric/batches.py::_edit_denies` and `runtime/rubric/gitutil.py::_build`; 87782b6 is not on this branch, so its tree was compared with HEAD. Each was read at HEAD. Changed: the gotcha on the decision store, because `_edit_denies` no longer denies edits under `<git-common-dir>/ticket-guard/` and returns only the `text.ticketsDir` rule; the Blocked save, which now says a retry that drops no edit keeps the earlier `<ticket>-assumptions.md` and that `rubric block` names it; and the configuration note, which now names `branch.<branch>.specBase`, the git setting `DENY` keeps goal runs from writing through `git config` and `runtime/rubric/metrics.py::base_ref` reads. Unchanged and still true: the `status` row, since `DENY` keeps the `decide` and `decisions import` rules; the Run cache, since `_build` hashes the same files through the new `runtime/rubric/gitutil.py::_archive`; and the reports note, since `cmd_metrics` still writes `review/metrics.md` and only checks `--base` first. `runtime/rubric/decisions.py` and `runtime/rubric/observations.py` did not change. No hand-edited passage was contradicted. The flag search found no new stored field. Findings raised: none; `docs/security/authorization.md` still says the goal edit rules cover the decision store, which is reported to the command, not edited here.
