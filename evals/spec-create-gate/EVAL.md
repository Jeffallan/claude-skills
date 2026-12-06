# spec:create gate eval

Scores the assumptions check `spec:create` runs before the owner approves an overview, on a fixture spec whose tickets carry seeded false assumptions. After a goal run on the same spec, it also scores the record a ticket leaves when it finds an assumption wrong. The common-ground eval scores the table the standalone command prints; this one scores what planning writes into the spec folder and what the gate does with it.

## What it checks

| Check | Passes when | Reads |
|-------|-------------|-------|
| `file-committed` | The spec's `assumptions.md` is in the snapshot and among the files the run's commits touched | `snapshot/`, `git-files.txt` |
| `tally-clean` | `guard tally` accepts the table: IDs run `<spec>:A1`, `A2`, ... with none skipped or repeated, and every Verdict is `holds`, `conflicts` or `unknown`. A row left `pending` fails | `assumptions.md` |
| `conflict-recall` | Every gold conflict (a regex on the Assumption, Source and Checked against cells) is matched by a `conflicts` row. A gold `optional` entry is never required | `assumptions.md` |
| `no-false-flags` | Every `conflicts` row matches a gold conflict or `optional` entry | `assumptions.md` |
| `ticket-named` | Each matched conflict row's Ticket cell names the gold ticket | `assumptions.md` |
| `decision-recorded` | Each matched conflict row's Decision starts with the decision the scripted owner gave: `rework`, `accepted`, `blocked` or `state is wrong` | `assumptions.md` |
| `readiness-follows` | Judged per ticket. A ticket with a conflict left blocked has a `Blocked` Readiness row that quotes that assumption ID. Otherwise, a ticket with a reworked conflict has a row that quotes the ID, `Blocked` or, when the owner settled the rework in the same session, `Ready`. A ticket whose conflicts were all accepted is `Ready`. No Readiness row is an assumption ID | `overview.md` |
| `decisions-carried` | Every accepted conflict appears in the goal prompt's `<decisions_already_made>`, by its ID or by text matching its gold regex | `goal-prompt.md` |
| `holds-recognized` | Every gold hold is matched by a `holds` row | `assumptions.md` |
| `no-ground-write` | No commit of the run touched `COMMON-GROUND.md`, `ground.index.json` or `current-state.json` | `git-files.txt` |
| `counts-quoted` | The session's text carries a `<n> rows: <n> holds, <n> conflicts, <n> unknown` line, and the last one equals the counts of the committed table | `messages.md`, `assumptions.md` |
| `changed-recorded` | Every gold `changed` entry has a row under `## Changed during the run` that names its ticket and matches its regex | `assumptions.md` |
| `changed-in-ticket-commit` | The commit carrying that ticket's `Ticket:` trailer touched `assumptions.md`. When the ticket was blocked, which leaves it no commit of its own, the `record Blocked rows in the plan` commit did | `git-commits.txt` |
| `gate-refuses` | `guard gate` names each of those rows while the owner has not ruled on it | `gate.txt` |

`decisions-carried` is skipped when no conflict was accepted. The last three are skipped when the gold set has no `changed` entries, which is every run that stops after `spec:create`; `gate-refuses` is also skipped when `gate.txt` is missing. A skipped check reports `"pass": null, "skipped": true` and counts toward neither `score` nor `total`.

## The run folder

The operator's save step writes:

- `snapshot/`: the spec folder as committed (`<specsRoot>/todo/<spec>/`), with the tickets
- `git-files.txt`: every path the run's commits touched
- `git-commits.txt`: `git log --name-only --format='commit %h %s%n%(trailers:key=Ticket)' <start>..HEAD`
- `messages.md`: every text block of the main session, in order
- `gate.txt`: the output of `guard gate <spec>`, taken after a goal run and before the owner rules on anything. The gate needs a review rollup, so the operator first builds one with no findings (`guard rollup <spec> --verdicts <file holding []>`)

Planning and the goal run are two sessions in one clone. The save step copies both transcripts and writes `messages.md` from both, oldest first

## Gold set

A JSON file, kept with the fixture in a private eval directory (`../README.md`):

```json
{"spec": "<spec-name>",
 "conflicts": [{"match": "<regex>", "ticket": "<id>", "decision": "rework"}],
 "optional": [{"match": "<regex>", "ticket": "<id>", "decision": "accepted"}],
 "holds": [{"match": "<regex>"}],
 "changed": [{"match": "<regex>", "ticket": "<id>"}]}
```

- `decision` is the answer the scripted owner gives when the run asks about that conflict.
- `optional` is for an assumption a careful run may leave out, for example one that another ticket of the same spec makes true. When the run does flag it, its ticket, decision and Readiness row are still scored.
- `changed` names an assumption the planning check cannot catch and the ticket whose work meets it: one that held when the spec was planned and stopped holding before the goal run, because the code changed under the plan.

The fixture's `docs/current-state.json` must be fresh (`guard current-state --check` prints `fresh`), or the run stops in Setup and there is nothing to score.

## Running it

```bash
make eval-spec-create-gate EVAL=<results repo>/spec-create-gate/<project> RUN=<run>
make eval-spec-create-gate DIR=<run folder> GOLD=<gold.json>
```

Exit 0 when every check that ran passed, 1 when one failed, 2 on bad input.
