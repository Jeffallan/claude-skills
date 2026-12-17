# intake:tech-debt

Measure the code as intake leaves it with pinned tools and record the counts, the baseline later spec reviews compare against.

**Step:** quality (intake phase) · **Procedure file:** `references/intake/procedures/tech-debt.md` · **Run:** `intake tech-debt`

---

## Inputs

None. It measures the committed HEAD of the intake branch.

## Outputs

| Name | Type | Path | Description |
|------|------|------|-------------|
| `tech-debt-baseline` | file | docs/quality/tech-debt.md | A `measured:` line naming the commit measured and one row per tool: lizard (functions over CCN 15), jscpd (clones at 50 tokens), gitleaks and semgrep (counts only), the project's linter and type checker, and the coverage rate from `test:all`'s report. |

## How it runs

The procedure makes a throwaway worktree of committed HEAD outside the repo and runs each pinned tool there (lizard 1.26.1, jscpd 5.4.3, semgrep 1.186.0, gitleaks 8.30.1, and the linter and type checker at the versions the lockfile pins), with raw output in a temporary folder it deletes afterwards. The security tools give counts only: a real secret or a confirmed static finding becomes a finding in the tracker, its detail in the restricted findings file, and never appears in the doc. It writes without stopping, attended or not, and ends with an accuracy audit of the counts.

Run it after the testing batch and before `intake:create-system-description`. A rerun replaces the measurement and moves the `measured:` line. In a goal run it never asks a question; see the [intake phase](intake-phase.md).
