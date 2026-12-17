# intake:existing-docs

List the docs a project already has and map them to the intake doc set: an inventory and topic map.

**Step:** documentation (intake phase) · **Procedure file:** `references/intake/procedures/existing-docs.md` · **Run:** `intake existing-docs`

---

## Inputs

| Name | Type | Required | Description |
|------|------|----------|-------------|
| `directory` | string | no | Root directory to analyze. Defaults to the project root. |

## Outputs

| Name | Type | Path | Description |
|------|------|------|-------------|
| `existing-docs-inventory` | file | docs/intake-existing-docs.md | Every doc the project already had and the intake topics it covers, with a topic map of what each intake doc must add. |

## How it runs

It runs first in the documentation step, before the docstrings. It lists your docs (README, `docs/`, ADRs, runbooks), and maps each one to the intake topics it covers. It checks no claims and has no accuracy audit: the later procedure for each topic reads your doc beside the code, and a claim the code contradicts becomes a finding there. It writes without stopping, attended or not, and puts its scope in the checklist note.

Intake never edits your docs. Later intake procedures link to a doc of yours that already covers their topic and write only what it lacks. When one of your docs sits at an intake doc's path, the intake doc goes beside it as `<name>-intake.md`. The intake docs index lists your docs too, marked as owner-written. When you already have a `docs/README.md`, the index is `docs/README-intake.md`.

On a project with no docs, the inventory says so and every intake topic gets its own doc. In a goal run it never asks a question; see the [intake phase](intake-phase.md).
