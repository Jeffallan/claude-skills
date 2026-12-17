# intake:existing-docs

**Options:** what follows the procedure name in `intake <procedure> ...`, passed on in the brief: an optional root directory to analyze (defaults to the project root).

Produce `docs/intake-existing-docs.md`: every doc the project had before intake, and a topic map of which intake topics each one covers and how much. Later documentation commands read it to link to an owner doc that already covers their topic and to write only what is missing. **Never edit an owner doc.** This procedure doesn't check the docs' claims: the later procedure for each topic reads the owner doc beside the code and records a contradiction as a finding.

Read `${CLAUDE_PLUGIN_ROOT}/references/intake/rules.md` (especially "Existing docs") before the first phase.

## When to use

Run once during intake, right after the findings tracker starts and before `intake:document-codebase`, so the docstrings and every later doc can see what the project already says. Run it on a project with no docs too: the inventory then says so, and the checklist item is checked with that note.

## Skills to load

- **`fullstack-dev-skills:spec-miner`**: read each doc and map it to the intake topics.
- **`fullstack-dev-skills:code-documenter`**: structure and validate the inventory.

## Workflow

### Phase 1: Find the docs
List every Markdown or text doc the project tracks: the root `README`, `docs/`, `CONTRIBUTING`, ADRs, design notes, runbooks, and doc folders inside packages. Skip vendored and installed trees, generated API output, the changelog and license files, and intake's own files.

### Phase 2: Map topics
For each doc, list the intake topics it covers (data model, file tree, integrations, API, user model, features, glossary, security, authorization, user flow, configuration, analytics, onboarding) and how much: full, partial or a mention. A topic no doc covers is a coverage gap; the intake procedure for it writes its doc as usual.

**Scope note.** Put the doc list and the topic map in your report's `Checklist note:` as the item's scope, then write without stopping, attended or not.

### Phase 3: Write
Write `docs/intake-existing-docs.md` from the template below, with the frontmatter from `references/intake/rules.md` (`related: []` to start: the intake docs that link to an owner doc add themselves later, both ways). Give the prose its human-voice pass ("Human-voice pass" in `references/intake/rules.md`).

## Output template

```markdown
---
command: intake:existing-docs
verified: <short SHA of HEAD when the inventory was written>
sources: []
related: []
---
# Existing Docs

<1-2 sentences: how many docs the project had, and how intake uses them.>

## Inventory

| Doc | Topics covered | Coverage |
|-----|----------------|----------|
| `<path>` | <intake topics> | full / partial / mention |

## Topic map

| Intake topic | Covered by | What the intake doc must add |
|--------------|------------|------------------------------|
```

## Failure conditions

- **No docs found:** write the inventory with an empty table and "No docs found before intake." Every intake topic is then a gap.
- **An owner doc sits at an intake doc's path:** record it; the intake procedure writes its doc beside it as `<name>-intake.md`.

## Output

`docs/intake-existing-docs.md`, plus a short summary: docs found, topics fully covered and gaps.
