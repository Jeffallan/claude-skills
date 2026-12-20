# Spec Assumptions

How `spec:diff`, `common-ground`, `spec:triage` and `spec:create` list the assumptions a spec makes about the system as it stands, so every command lists the same ones and they can be checked against `docs/current-state.json`.

## When to use

- `spec:diff`: list each selected spec's assumptions beside its changes.
- `common-ground`: list them again for the specs it checks, then hand them to the `assumption-checker` agent.
- `spec:triage`: check the groupings it proposes, as advice, and write nothing.
- `spec:create`: check the spec it is planning before the owner approves the overview, and keep the result in the spec's folder.
- `ticket:execute`: record an assumption the ticket's work showed to be wrong, for `spec:review` to rule on.

Not for assumptions about tools, coding standards or the owner's preferences: those are `common-ground`'s own Surface step (`references/common-ground/assumption-classification.md`).

## Which specs

Spec names given on the command line, in that order. With none, every outstanding spec from `rubric spec-status` (any state but Completed), in its listed order. A spec name that doesn't resolve to `<specsRoot>/todo/<spec>/` is refused with the list of outstanding specs.

Read each spec's `overview.md` and `implementation-plan.md`. A Triaged spec with no overview yet is read from its triage tickets; say so in its row.

Two commands check a spec before `rubric spec-status` can list it that way:

- `spec:triage` checks a grouping it is still proposing, which has no folder yet. Read the grouping's tickets and number the rows under the proposed spec name.
- `spec:create` checks the one spec it is planning, from the overview it has just drafted and the spec's tickets. The plan doesn't exist yet.

## What counts as an assumption

A statement the spec relies on about the current system that the spec itself doesn't create. Look for:

| Kind | Examples |
|------|----------|
| `component` | A component exists, or has a status (`wired`, `built, not wired`): "extends the existing export worker" |
| `interface` | A route, function, schema, event or config key exists with a shape: "`POST /invoices` returns the invoice id" |
| `flow` | Data moves a certain way: "payments reach the ledger through the queue" |
| `finding` | A known bug is still open, or already fixed: "after F-003 is fixed" |
| `doc` | A doc's claim is current: "as `docs/security/authorization.md` describes" |
| `order` | Another spec lands first, or doesn't: "once billing-v2 adds the plan table" |

Skip what the spec builds itself, and restatements of the acceptance criteria.

Two kinds are easy to miss:

- Every sentence that says how the system works now is an assumption, wherever it sits (Purpose, Scope, Design, a ticket): "today", "currently", "already", "existing", "the same X the server uses". Those sentences are the spec's beliefs about the present.
- When a sentence says component A uses B ("the export worker posts through the ledger client"), list "A can reach B" as its own `interface` assumption, beside any row about B itself, unless the spec adds that connection. A spec often relies on wiring that isn't there.

## The list

One row per assumption, numbered per spec (`<spec>:A1`, `<spec>:A2`, ...):

```markdown
| ID | Spec | Kind | Assumption | Quoted from | Checked against |
|----|------|------|------------|-------------|-----------------|
| billing-v2:A1 | billing-v2 | component | The export worker is wired | overview.md, "Approach" | components: Exporter |
```

- **Quoted from** names the file and section the assumption comes from, so the owner can find the sentence.
- **Checked against** names where the answer lives: a `components`, `findings` or `drift` row of `docs/current-state.json`, section 3 of `docs/system-description.md` for a flow, a `path::symbol` for an interface, or another spec for `order`.
- When an open finding in `docs/current-state.json` touches the assumption, name it in **Checked against** as well, beside the code or component (`src/export/worker.ts::postInvoice; F-003`). A long list makes these easy to drop.

## Order between specs

The specs are taken in the given order. A later spec's assumption that an earlier one changes is checked against the state after the earlier spec, and its row says so (`after billing-v2`). Two specs that touch one component, or one that removes what another assumes, go in the overlaps table `spec:diff` prints.

## The check

Start one `fullstack-dev-skills:assumption-checker` agent with the list, the path of `docs/current-state.json`, and section 3 of `docs/system-description.md` for flow assumptions. This is the brief `common-ground` uses:

```
Use the fullstack-dev-skills:architecture-designer skill to check each assumption below against docs/current-state.json; for a flow, section 3 of docs/system-description.md.
For each, return: ID, holds | conflicts | unknown, the source that settles it, and the spec that rests on it. Write nothing.
<the assumption table>
End your report with "Skills loaded: ...".
```

The brief carries only the assumption list and the checker's fixed rules, never hints about what a verdict should be. The Verdict is exactly one of `holds`, `conflicts` or `unknown`; a caveat goes in another column.

**Counts come from `rubric tally`, never from reading the table.** Once every row has its verdict, run it on the file that holds the table (`rubric` is `uv run -q --no-project --python ">=3.11" "${CLAUDE_PLUGIN_ROOT}/runtime/rubric.pyz"`):

```bash
rubric tally <file> --allowed holds,conflicts,unknown --sequence "<spec-name>:A" --count <n>   # one spec
rubric tally <file> --allowed holds,conflicts,unknown --expected <ids-file>                   # several specs in one table
```

- `--sequence` requires the IDs to run `<spec-name>:A1`, `A2`, ... with none skipped or repeated. It requires `--count <n>` too: without it the command exits 2 with `rubric tally: error: --sequence requires --count <n>`.
- `--count <n>` is the number of rows listed when the list was made, before the checker fills in verdicts. A count read from the file after the check would agree with a table that had already lost a row.
- `--kinds component,interface,flow,finding,doc,order` also refuses a `Kind` cell outside those kinds, and a table with no `Kind` column. `spec:create` passes it; the `common-ground` and `spec:triage` tables have no `Kind` column.
- `--decisions` also reads the Decision column and refuses a cell its verdict does not allow (the forms are under "The spec's assumptions file" below), naming the row and the forms it wants. Run it only after the owner has settled every conflict.
- `--expected` names a file with every ID from the list, one per line; write it when the list is made, before the checker runs.
- It prints `<n> rows: <n> holds, <n> conflicts, <n> unknown`. Quote that line wherever a count is shown: a report, a summary or a question to the owner.
- When it refuses, a row is missing, repeated, outside the list or carries something other than the three verdicts. Under `--sequence` it also refuses a row outside the table (a row in a second table, or in a run of rows with no header, included), an empty table, a row count that differs from `--count`, and an ID the file mentions beyond the last row counted. An ID that differs from a counted one only in letter case or leading zeros (`s:a3`, `s:A03`) is the same ID. A table inside a code fence or an HTML comment (`<!-- ... -->`, unclosed to the end of the file) is never the one counted. A fence opens on a line of three or more backticks or tildes, at any indentation; only a line of the same character, at least as many of them and with nothing after them closes it, and a fence that never closes runs to the end of the file. Rerun the checker for the rows it names and run the tally again. Never repair a count by hand.

## The spec's assumptions file

`spec:create` writes `<specsRoot>/todo/<spec-name>/assumptions.md` and commits it with the plan. It records what the spec assumed, what the check found and what the owner decided. The shared ground file is never written from a spec branch, where two specs would collide on it.

```markdown
# Assumptions: <spec-name>

**Checked:** <YYYY-MM-DD> against `docs/current-state.json` built at <short-sha>

| ID | Ticket | Kind | Assumption | Quoted from | Checked against | Verdict | Source | Decision |
|----|--------|------|------------|-------------|-----------------|---------|--------|----------|
| billing-v2:A1 | BILL-12 | component | The export worker is wired | overview.md, "Design" | components: Exporter | conflicts | components: Exporter (built, not wired) | accepted: BILL-14 wires it |
| billing-v2:A2 | BILL-12 | interface | `POST /invoices` returns the invoice id | BILL-12, "Acceptance" | src/api/invoices.ts::createInvoice | conflicts | src/api/invoices.ts::createInvoice (returns the whole invoice) | rework: BILL-12 reads `id` from the returned invoice |
| billing-v2:A3 | BILL-13 | doc | Late fees are flat, as `docs/billing.md` says | BILL-13, "Rules" | drift: docs/billing.md | conflicts | drift: docs/billing.md (the fee code changed after it) | blocked: the owner sets the fee rule first |
| billing-v2:A4 | BILL-15 | component | The mailer is built | overview.md, "Scope" | components: Mailer | conflicts | components: Mailer (missing) | state is wrong: spec:current |
| billing-v2:A5 | - | flow | Checkout ends on the receipt page | overview.md, "Flows" | system-description.md, section 3 | holds | system-description.md, section 3 (checkout) | - |
| billing-v2:A6 | BILL-15 | flow | Refunds reach the ledger through the queue | BILL-15, "Notes" | system-description.md, section 3 | unknown | section 3 does not cover refunds | - |
```

- **Ticket** names the ticket or tickets that rest on the assumption, comma-separated, or `-` when the whole spec does.
- **Verdict** starts as `pending` and ends as `holds`, `conflicts` or `unknown`. `rubric tally` refuses a `pending` row, so an unchecked assumption can't pass as counted.
- **Decision** is `-` for a row that holds. For a conflict it is exactly one of `rework: <what changes in the ticket>`, `accepted: <what in this spec changes that part of the system>`, `blocked: <why>` or `state is wrong: spec:current`, lower case, with one space after the colon and the detail on the same line. For an unknown it is `-` or the owner's note. Once every conflict is settled, `rubric tally ... --decisions` refuses a row whose Decision is not one of these.
- When the check could not run, the file holds the heading and one line, `**Not checked:** <reason>`, and no table.

### What a run found wrong

A ticket's work can show that an assumption is false, or that the spec relied on one nobody listed. When the ticket can still be finished inside its steps, `ticket:execute` records what it found here and carries on, attended or in a goal run. The row is committed with the ticket.

```markdown
## Changed during the run

| ID | Ticket | Assumption | Found | Did |
|----|--------|------------|-------|-----|
| billing-v2:R1 | BILL-12 | billing-v2:A2 | `POST /invoices` returns the whole invoice, not its id | Read `id` from the returned invoice |
```

- `rubric decide` and `rubric block` read this section with their own reader. The heading is `## Changed during the run` (level 2 or 3). Each table is a header row whose first cell is `ID` (in any letter case), a separator row and rows with the header's cell count, with no blank line inside the table and no line break inside a cell.
- **ID** is `<spec-name>:R1`, `R2`, ... in the order the rows were added.
- **Assumption** is the planning row it overturns (`<spec-name>:A<n>`), or `new` for one that was never listed.
- **Found** says what the code shows, with the `path::symbol` that shows it. **Did** says what the ticket did about it.
- Add the section at the end of the file when it isn't there, and the file with its heading when the spec was planned before this file existed. Never change the planning table above it or an earlier row here; the plan commit refuses a changed planning row and names it.
- When the ticket's steps would have to change, record nothing here: that is a deviation. A goal run blocks the ticket and names the assumption in the reason (`rubric block <ticket> "assumption <ID> is false: <what the code shows>"`).
- A row already written when the ticket is blocked for another reason stays. `rubric block` keeps the rows the ticket added to this section and restores the rest of the file, saving the ticket's whole copy beside its patch as `<ticket>-assumptions.md` when anything else is dropped, then commits it with the Blocked row, so the owner still rules on it.
- The owner rules on every row in `spec:review`, and the ruling is recorded with `rubric decide <R-id> accepted --spec <spec-name>`, never by editing this file. `--spec` is required, and the ruling is bound to the row's content, which is its cells together with the header cells of its table; an id on two rows and an id that is not `<spec-name>:R<n>` are refused.

## Rules

- List, never judge: holds, conflicts and unknown are the `assumption-checker`'s answer, never this list's.
- Quote; never paraphrase into a stronger claim than the spec makes.
- An assumption with no place to check it is still listed, with `Checked against: nothing` so the owner sees the gap.
