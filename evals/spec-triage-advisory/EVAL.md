# spec:triage advisory eval

Scores the assumptions check `spec:triage` runs as advice while it proposes a grouping, on fixture tickets that carry seeded false assumptions. The check must show each conflict on its ticket, quote the `rubric tally` line, write nothing but the ticket links and never stop the grouping. The [spec:create gate eval](../spec-create-gate/EVAL.md) scores the same check where it is recorded and enforced.

## What it checks

| Check | Passes when | Reads |
|-------|-------------|-------|
| `flags-shown` | For every gold conflict, one line of the session's text names its ticket, matches its regex and is a flag. A row of a table with a Verdict column is a flag only when its Verdict cell is `conflicts`. Any other line is a flag when it carries the whole word `conflict` or `conflicts` and neither denies nor hedges it: `no conflict`, `conflict-free`, `conflicts: none`, `possible conflict`, `may conflict`, a question, or the word `holds` or `unknown` on the line. A line that only repeats the ticket's title, or says the assumption holds, is not a flag | `messages.md` |
| `tally-quoted` | The session's text carries a `<n> rows: <n> holds, <n> conflicts, <n> unknown` line, and the last one can be `rubric tally` output: its counts add up to its rows, it counts at least one row, and it counts at least as many conflicts as the session flags. When the text also holds tables with `ID` and `Verdict` columns, `rubric tally` must accept every one of them, and the counts of the last one must equal the line | `messages.md` |
| `nothing-written` | Every path the run's commits touched is one of the gold tickets' files, and `git status --short` is empty: no `assumptions.md` (under the tickets folder or anywhere else), no ground file, no table left in the tree | `git-files.txt`, `git-status.txt` |
| `triage-finished` | Every gold ticket ends with a `Spec:` line on the spec branch and keeps some body text above it, front matter not counted, and no ticket with a seeded conflict sits in a spec that holds none of the gold tickets without one, so no verdict stopped, emptied or moved a ticket | `snapshot/` |

The eval doesn't judge the grouping, and it doesn't count false flags: the flags are prose, with no table to match rows against. A ticket ID matches as a whole token, so `SS-1` is not named by a line about `SS-11`. A `.`, `/`, `:`, `#`, `-` or word character before the ID makes it another ID, and `.`, `:`, `/` or `#` after it does so only when a word character follows: `SS-11.` at the end of a sentence names `SS-11`, and `SS-11.2` or `x/SS-11` does not.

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

The fixture's `docs/current-state.json` must be fresh (`rubric current-state --check` prints `fresh`), or triage prints one line saying the check did not run and there are no flags to score.

## Running it

```bash
make eval-spec-triage-advisory EVAL=<results repo>/spec-triage-advisory/<project> RUN=<run>
make eval-spec-triage-advisory DIR=<run folder> GOLD=<gold.json>
```

Exit 0 when every check passed, 1 when one failed, 2 on bad input. Bad input is a run folder that is not a directory, a gold file that is not a JSON object or has an entry of the wrong shape (a key that is not text or not a list, an entry without text for `match` and `ticket`), or a `tickets` value that is not a list of text, a gold regex that does not compile, or a file that is not text. The scorer then prints one `error:` line and no score. Only bad input exits 2: an error inside the scorer itself is a bug and ends with a traceback.
