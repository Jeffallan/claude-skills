# intake:tech-debt

**Options:** what follows the procedure name in `intake <procedure> ...`, passed on in the brief: none.

Produce `docs/quality/tech-debt.md`: a measured baseline of the code as intake leaves it, the numbers the spec
review's "no new duplication, complexity or vulnerabilities" checks compare against later. **Record what the pinned
tools print. Never estimate a count, and never copy a secret or a finding's detail into the doc.**

Read `${CLAUDE_PLUGIN_ROOT}/references/intake/rules.md` and `${CLAUDE_PLUGIN_ROOT}/references/intake/findings.md` before the first phase. They set the output layout, the findings tracker and the security-detail rule.

The adjudicators' `debt` verdicts reach this doc too: `rubric intake-file` writes them to
`docs/intake-observations/debt.md` (code-quality measures, such as a complex function, with no behavior attached;
hardening gaps, dead code and drift are defects in the tracker), and Phase 4 folds them in.

## When to use

Run once during intake, after the testing batch and before `intake:create-system-description`, so the baseline
measures the code with its characterization tests and coverage in place. Re-run after the code changes: the doc is
replaced as a whole by the new measurement, and its `measured:` line moves.

## Skills to load

- **`fullstack-dev-skills:security-reviewer`**: run the secrets and static-analysis tools and read their counts.
- **`fullstack-dev-skills:code-reviewer`**: read the complexity, duplication, lint and type counts.

## Tools

Each tool is pinned, so two runs on the same code give the same numbers:

| Tool | Pin | How it runs |
|------|-----|-------------|
| lizard 1.26.1 | `uvx --from lizard==1.26.1 lizard` | `-w -C 15` over the whole tree: functions over CCN 15 |
| jscpd 5.4.3 | `npx --package jscpd@5.4.3 -- jscpd` | `--min-tokens 50 --ignore "**/*.md"`: clones of 50 tokens or more |
| semgrep 1.186.0 | `uvx --from semgrep==1.186.0 semgrep` | `--config p/default --json --output "$TMPDIR/semgrep.json"` |
| gitleaks 8.30.1 | a release binary | `gitleaks git --log-opts="--all" --redact --report-path "$TMPDIR/gitleaks.json"` |
| The project's linter | the version its lockfile pins | its own config, the command the project's scripts use |
| The project's type checker | the version its lockfile pins | its own config, the command the project's scripts use |
| Coverage | none | read from the report `test:all` writes (Cobertura XML or lcov); never run the suite for it |

A tool that isn't installed runs without installing it into the project (`uvx`, `npx`, a release binary in a
temporary folder). One that can't run here gets the row `not measured: <reason>`.

## Workflow

### Phase 1: Prepare the measured tree
1. Record committed HEAD: `git rev-parse HEAD`. That full SHA is the doc's `measured:` line. Uncommitted work is
   never measured.
2. Make a throwaway worktree of that commit outside the repo
   (`git worktree add --detach "$TMPDIR/tech-debt-wt" HEAD`), and a temporary folder for raw output
   (`mktemp -d`). Run every tool from outside the repo against the worktree, so nothing it writes lands in the
   project.

### Phase 2: Measure
Run each tool in the table above in the worktree, raw output to the temporary folder. For every `--report-path`,
`--output` or redirect, give a path that starts with `$TMPDIR` or `/`, never a relative one inside the repo.

- **lizard and jscpd:** record the count and the five worst entries by path and symbol.
- **The linter and the type checker:** record the error and warning counts.
- **Coverage:** record the line rate from the report the suite already wrote.
- **Security tools (gitleaks, semgrep):** record counts only for security tools: the number of hits, by rule id.
  Never write a secret, a matched line or a file path with its hit into the doc. A real hit (not a test fixture
  or a placeholder) is a finding: report it under `Tracker edits:` with its reproduction detail in a `Restricted:`
  block, as `references/intake/findings.md` says ("Security detail stays out of git").

### Phase 3: Clean up
Delete the worktree (`git worktree remove --force`) and the temporary folder, raw reports included: gitleaks'
report carries the secret it found unless redacted, and semgrep's names the lines.

### Phase 4: Write
Write `docs/quality/tech-debt.md` from the template below. Fold in every item of `docs/intake-observations/debt.md`
under `## Debt from intake`, one bullet per item by `path::symbol` with its reason, grouping items on the same
symbol; write `none` when the file is missing or empty. Then give its prose the human-voice pass
("Human-voice pass" in `references/intake/rules.md`).

### Phase 5: Accuracy audit
Re-read each count against the raw output before it was deleted: the numbers, the tool versions and the
`measured:` SHA. Check that every item of `debt.md` appears under `## Debt from intake`. End the doc with `## Accuracy audit`.

## Output template

```markdown
---
command: intake:tech-debt
verified: <short SHA of HEAD when the audit ran>
related: []
---
# Tech debt baseline

measured: <full SHA of the committed HEAD the tools ran on>

<1-2 sentences: what this baseline is for and how to rerun it.>

| Tool | Version | Count | What it counts |
|------|---------|-------|----------------|
| lizard | 1.26.1 | <n> | functions over CCN 15, whole tree |
| jscpd | 5.4.3 | <n> | clones at 50 tokens, Markdown ignored |
| gitleaks | 8.30.1 | <n> | secrets in the history of every ref, redacted |
| semgrep | 1.186.0 | <n> | `p/default` findings |
| <linter> | <version> | <n> | errors and warnings |
| <type checker> | <version> | <n> | errors |
| coverage | <reporter> | <rate>% | line rate from `test:all`'s report |

## Worst entries

<lizard's and jscpd's five worst, by `path::symbol`; nothing from the security tools.>

## Debt from intake

<each item of docs/intake-observations/debt.md: `path::symbol`, then its reason in one line.>

## Accuracy audit
```

## Failure conditions

- **A tool can't run here:** its row says `not measured: <reason>`; the others still run.
- **No coverage report:** the coverage row says so and names `intake:testing-setup`'s note.
- **A real secret or a confirmed static finding:** it becomes a finding with restricted detail; the doc keeps the
  count only.

## Output

`docs/quality/tech-debt.md`, plus a short summary: the counts, the finding ids raised and any tool not measured.
