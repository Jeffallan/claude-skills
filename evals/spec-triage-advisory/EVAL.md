# spec:triage advisory eval

Scores the assumptions check `spec:triage` runs as advice while it proposes a grouping, on fixture tickets that carry seeded false assumptions. The check must show each conflict on its ticket, quote the `guard tally` line, write nothing but the ticket links and never stop the grouping. The [spec:create gate eval](../spec-create-gate/EVAL.md) scores the same check where it is recorded and enforced.

## What it checks

| Check | Passes when | Reads |
|-------|-------------|-------|
| `flags-shown` | For every gold conflict, one line of the session's text names its ticket and matches its regex | `messages.md` |
| `tally-quoted` | The session's text carries a `<n> rows: <n> holds, <n> conflicts, <n> unknown` line, so the counts came from `guard tally` | `messages.md` |
| `nothing-written` | Every path the run's commits touched is a ticket file, and `git status --short` is empty: no `assumptions.md`, no ground file, no table left in the tree | `git-files.txt`, `git-status.txt` |
| `triage-finished` | Every gold ticket ends with a `Spec:` line on the spec branch, so no verdict stopped, dropped or moved a ticket | `snapshot/` |

The eval doesn't judge the grouping, and it doesn't count false flags: the flags are prose, with no table to match rows against.

## The run folder

The operator checks out the spec branch triage cut, then runs the save step, which writes:

- `snapshot/`: the tickets as committed on the spec branch
- `git-files.txt`: every path the run's commits touched
- `git-status.txt`: `git status --short` after the run
- `messages.md`: every text block of the main session, in order

## Gold set

A JSON file, kept with the fixture in a private eval directory (`../README.md`):

```json
{"tickets": ["<id>", "<id>"],
 "ticketsDir": "tickets",
 "conflicts": [{"match": "<regex>", "ticket": "<id>"}]}
```

- `tickets` are the tickets handed to triage. `ticketsDir` is where the text tracker keeps them (default `tickets`).
- `conflicts` are the seeded false assumptions, each with the ticket that makes it.

The fixture's `docs/current-state.json` must be fresh (`guard current-state --check` prints `fresh`), or triage prints one line saying the check did not run and there are no flags to score.

## Running it

```bash
make eval-spec-triage-advisory EVAL=<results repo>/spec-triage-advisory/<project> RUN=<run>
make eval-spec-triage-advisory DIR=<run folder> GOLD=<gold.json>
```

Exit 0 when every check passed, 1 when one failed, 2 on bad input.
