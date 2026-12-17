# Common Ground: Context Engineering for Claude

> Surface, validate, and track Claude's hidden assumptions about your project.

---

## Overview

Claude works from assumptions about your tech stack, coding standards, architecture decisions and preferences. These assumptions are often correct. When one is wrong, the work built on it has to be redone.

Common Ground makes these assumptions explicit. When Claude would otherwise assume "this project uses TypeScript strict mode" or "we prefer functional components" without a word, it shows you the belief to confirm before it goes on.

---

## Background & Motivation

This command came out of a conversation about an imbalance in working with an AI: Claude builds an internal model of reality (assumptions, inferences, premises) that shapes everything it produces, but users have no way to see or correct that model until something goes wrong downstream.

The result is a steering problem: once Claude commits to a path, correcting its course feels like fighting momentum. This command writes Claude's assumptions down as a file you can edit, so you and Claude can agree on them before work begins.

### Origin Story

The idea came from asking Claude a simple question: *"If you could write any application, what would it be and why?"*

> I think I'd build a collaborative reasoning environment—something like a shared thinking space where humans and AI can work through genuinely hard problems together, with the reasoning process itself becoming visible and manipulable.
>
> Most interfaces treat AI as a question-answering machine—you ask, I respond, repeat. But the interesting work happens in the middle: the assumptions we're making, the frames we're using, the paths not taken. Right now that's mostly invisible. You see my output but not the structure underneath.
>
> I'd want something where you could see a problem decomposed spatially—not just as a chat log but as a network of considerations, trade-offs, and dependencies. You could grab a node and say "actually, let's assume X instead" and watch the downstream reasoning update.

This resonated with a user frustration: *"I don't have an ergonomic way to say 'hey Claude, let's try this reality.' Once you've gone down a path, it's difficult to steer the ship."*

### Why "Common Ground"?

The command was first called `/reality-check`. It was renamed to fit what it does.

A reality check suggests verifying against the truth. This command builds common ground: a shared place to stand, where we still see it differently but at least point at the same patch of earth.

The idea comes from intersubjectivity: two minds can never be fully transparent to each other, but they can narrow the gap by iterating. Each cycle of *surface → interpret → respond → correct* leaves us closer.

The ground file is a coordination point, and it can still be wrong. It limits how far our misunderstandings drift and gives us something concrete to build from together.

---

## Quick Start

```bash
# Surface and validate assumptions (interactive)
/common-ground

# View all tracked assumptions
/common-ground --list

# Quick validation check
/common-ground --check

# Generate reasoning visualization
/common-ground --graph
```

---

## How It Works

### The Two-Phase Flow

When you run `/common-ground` without flags, Claude runs an interactive process in two phases:

```
┌─────────────────────────────────────────────────────────────┐
│                    PHASE 1: Surface & Select                │
├─────────────────────────────────────────────────────────────┤
│  1. Check outstanding specs' assumptions (spec check)       │
│  2. Analyze current state, config files and conversation    │
│  3. Identify assumptions Claude is making                   │
│  4. Classify by type and proposed confidence tier           │
│  5. Present for user selection                              │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    PHASE 2: Adjust Tiers                    │
├─────────────────────────────────────────────────────────────┤
│  1. Show selected assumptions with proposed tiers           │
│  2. User promotes/demotes confidence levels                 │
│  3. Add any missing assumptions                             │
│  4. Save ground file and index, commit both                 │
└─────────────────────────────────────────────────────────────┘
```

### Modes

| Command | Purpose | Interactive |
|---------|---------|-------------|
| `/common-ground` | Full surface & adjust flow | Yes |
| `/common-ground --list` | Read-only view of all assumptions | No |
| `/common-ground --check` | Spec assumptions check, then a quick "still valid?" validation | Yes |
| `/common-ground <spec> ...` | The default flow or `--check`, checking only these specs' assumptions | Yes |
| `/common-ground --graph` | Visualize reasoning structure | Yes |

Every mode but `--list` needs you there. Inside a goal run they write nothing and ask nothing: the command prints the spec assumptions check as a read-only report and stops with `BLOCKED: common-ground needs the owner`.

---

## Confidence Tiers

Assumptions are organized into three confidence tiers that govern how Claude treats them:

### ESTABLISHED (High Confidence)

Treat as premises. Claude will not second-guess these unless you explicitly contradict them.

**Example:**
```
ESTABLISHED: TypeScript strict mode enabled [inferred from tsconfig.json]
ESTABLISHED: Jest for unit testing [stated by user]
```

**Behavior:** Claude proceeds confidently, references these as ground truth.

### WORKING (Medium Confidence)

Use as defaults, but flag if contradicted. Claude will mention when deviating.

**Example:**
```
WORKING: Prefer functional components over classes [inferred from codebase patterns]
WORKING: Use Tailwind for styling [assumed from dependencies]
```

**Behavior:** Claude uses these but will note "I'm assuming X based on..." when relevant.

### OPEN (Low Confidence)

Ask before assuming. Claude will explicitly seek clarification.

**Example:**
```
OPEN: Server-side rendering required? [uncertain - needs clarification]
OPEN: Target browser support? [uncertain - no browserlist found]
```

**Behavior:** Claude asks a clarifying question before making decisions that depend on these.

### Tier Transitions

```
         promote                    promote
OPEN ─────────────► WORKING ─────────────► ESTABLISHED
     ◄─────────────         ◄─────────────
         demote                     demote
```

- **Promote** when you gain confidence (user confirms, evidence found)
- **Demote** when circumstances change (new requirements, contradictions)

---

## Assumption Types

Every assumption has a **type** that records its origin. Types are immutable, which makes them an audit trail.

| Type | Meaning | Example |
|------|---------|---------|
| `[stated]` | User explicitly said this | "We use PostgreSQL" |
| `[inferred]` | Derived from code/config | Found in package.json |
| `[assumed]` | Best practice default | "Use semantic versioning" |
| `[uncertain]` | Needs clarification | No clear evidence either way |

**Why types matter:**
- `[stated]` assumptions have user authority behind them
- `[inferred]` assumptions can be verified by checking the source
- `[assumed]` assumptions are reasonable defaults that may not fit your project
- `[uncertain]` assumptions should be clarified before relying on them

---

## Grounding File

Assumptions are stored in a **grounding file** in your repository, next to the system description, so the whole team sees and versions the same one:

```
docs/COMMON-GROUND.md
docs/ground.index.json
```

`docs` is the `docsRoot` from `.claude/workflow-config.json`. Every change is committed. Earlier versions kept the file under `~/.claude/common-ground/<project>/`; when one exists for the repository, `common-ground` offers to move its assumptions in.

## Checking spec assumptions

Each outstanding spec rests on assumptions about the system as it stands: a component is wired, a route has a shape, a finding is fixed, another spec lands first. `common-ground` lists them (the same list `spec:diff` prints) and checks each against `docs/current-state.json`, the compiled state `spec:current` writes. The `assumption-checker` agent marks each one holds, conflicts or unknown and names the source that settles it. The report is one table, conflicts first; a conflict points to `spec:create <spec>` to rework that spec, or to `spec:current` when the state is what's wrong. Name specs to check only those: `common-ground billing-v2 sso`. The check runs first in the default flow, when any outstanding spec exists. When `docs/current-state.json` is missing, was compiled from an older `docs/system-description.md` than the one committed, or no longer matches the open findings or the docs drift list, it stops and suggests `spec:current`, since a stale state flags the wrong specs. When code the description covers changed after the compile, it prints a warning and carries on.

The same check runs inside planning, so you rarely need to start it yourself:

- `spec:triage` runs it on the groupings it proposes and shows each conflict as a flag. It writes nothing.
- `spec:create` runs it on the spec it is planning and asks you about each conflict before you approve the overview. Your answers are recorded in the spec's own `assumptions.md` and copied into the goal prompt, so a goal run starts from settled assumptions.

Neither writes the ground file, which two spec branches would otherwise change at the same time. Every count comes from `rubric tally`, a script that refuses a table with a missing, repeated or unknown row. For one spec's table it also refuses a row that sits outside the table, an empty table, and a row count that differs from the number listed before the check.

### File Format

```markdown
# Common Ground: {project_name}

> Last updated: {timestamp}

---

## ESTABLISHED

### TypeScript Configuration
TypeScript strict mode with no implicit any [inferred]
- Source: tsconfig.json
- Confidence: 0.95
- Added: 2026-01-15

### Testing Framework
Jest for unit testing, Playwright for E2E [stated]
- Source: User confirmation
- Confidence: 1.0
- Added: 2026-01-15

---

## WORKING

### Component Patterns
Prefer functional components with hooks over class components [inferred]
- Source: Codebase analysis (95% functional)
- Confidence: 0.75
- Added: 2026-01-15

---

## OPEN

### Deployment Target
Server-side rendering vs static export [uncertain]
- Source: No clear indication in config
- Confidence: 0.3
- Added: 2026-01-15
- Note: Clarify before implementing routing

---

## History

| Date | Change | Assumption | From | To |
|------|--------|------------|------|-----|
| 2026-01-15 | promoted | Component Patterns | OPEN | WORKING |
| 2026-01-15 | added | TypeScript Configuration | — | ESTABLISHED |
```

### Machine-Readable Index

A companion `ground.index.json` provides structured access:

```json
{
  "last_updated": "2026-01-15T10:30:00Z",
  "assumptions": [
    {
      "id": "ts-strict",
      "title": "TypeScript Configuration",
      "content": "TypeScript strict mode with no implicit any",
      "type": "inferred",
      "tier": "ESTABLISHED",
      "confidence": 0.95,
      "source": "tsconfig.json",
      "added": "2026-01-15T10:30:00Z"
    }
  ]
}
```

---

## Reasoning Graph (`--graph`)

The `--graph` flag generates a mermaid diagram of what Claude assumes and how it arrived at each assumption.

The diagram is stored in `ground.index.json` under `graph`, and `COMMON-GROUND.md` shows it as a `## Reasoning Graph` section each time it is regenerated from the index. A later change to your assumptions keeps the graph.

### Purpose

Make the shape of reasoning visible:
- Decision points where Claude chose between alternatives
- Paths taken vs paths not taken
- Where uncertainty lives in the reasoning chain

### Example Graph

```mermaid
flowchart TD
    ROOT[Task: Build auth system] --> D1{MVP or Production?}
    D1 -->|"0.8 [inferred]"| P1[Production-grade]
    D1 -->|"0.2 [alternative]"| A1[MVP/Prototype]

    P1 --> D2{Stateless required?}
    D2 -->|"0.7 [assumed]"| P2[JWT + refresh tokens]
    D2 -->|"0.3 [uncertain]"| U1[Redis sessions]

    P2 --> I1[Access token: 15min]
    P2 --> I2[Refresh token: 7 days]

    style D1 fill:#ffcc00,stroke:#333,color:#111
    style D2 fill:#ffcc00,stroke:#333,color:#111
    style P1 fill:#90EE90,stroke:#333,color:#111
    style P2 fill:#90EE90,stroke:#333,color:#111
    style A1 fill:#cccccc,stroke:#333,color:#111
    style U1 fill:#FFB366,stroke:#333,color:#111
    style I1 fill:#87CEEB,stroke:#333,color:#111
    style I2 fill:#87CEEB,stroke:#333,color:#111
```

### Node Colors

| Color | Meaning |
|-------|---------|
| Yellow | Decision point (fork in reasoning) |
| Green | Chosen path (high confidence) |
| Gray | Alternative (considered but not taken) |
| Orange | Uncertain (needs clarification) |
| Blue | Implementation detail (concrete action) |

### Conversational Updates

Since the graph is text-based, you can manipulate it through conversation:

| You Say | Claude Does |
|---------|-------------|
| "Expand the MVP branch" | Elaborates that subtree |
| "Why not Redis sessions?" | Explains reasoning, may adjust weights |
| "I actually want Redis sessions" | Updates graph with that branch chosen |
| "What's downstream of token rotation?" | Expands that subtree |

---

## Use Cases

### Starting a New Feature

Before implementing, surface assumptions:

```bash
/common-ground
```

Claude identifies what it's assuming about:
- Architecture patterns to follow
- Error handling conventions
- Testing requirements
- Code style preferences

### Onboarding to a Codebase

When working with an unfamiliar project:

```bash
/common-ground --graph
```

See Claude's mental model of the project structure and make corrections early.

### Before Major Refactoring

Run a quick check that existing assumptions still hold before making sweeping changes:

```bash
/common-ground --check
```

### Debugging Misaligned Output

When Claude produces something unexpected:

```bash
/common-ground --list
```

Check which assumptions led to that output; a wrong premise is often the cause.

---

## Best Practices

### 1. Run Early, Run Often

Surface assumptions at the start of significant work, not after problems appear.

### 2. Promote Deliberately

Don't rush assumptions to ESTABLISHED. WORKING tier is appropriate for most inferences.

### 3. Keep OPEN Items Visible

Keep uncertain assumptions in the OPEN tier, where they remind Claude to ask rather than guess.

### 4. Review After Major Changes

After adding dependencies, changing architecture, or updating requirements, run `/common-ground --check`.

### 5. Use the Graph for Complex Tasks

For multi-step implementations, `--graph` reveals the decision tree and helps catch flawed reasoning early.

---

## Troubleshooting

### "No ground file found"

Normal for first run. Execute `/common-ground` to create one.

### Assumptions seem stale

Run `/common-ground --check` for quick validation, or full `/common-ground` to resurface.

### Graph is too complex

Focus on specific subtrees: "Expand only the authentication branch"

---

## Related Documentation

- [Workflow Commands](WORKFLOW_COMMANDS.md): project workflow commands
- [Atlassian MCP Setup](ATLASSIAN_MCP_SETUP.md): Jira/Confluence integration
- [plugin/commands/common-ground.md](../plugin/commands/common-ground.md): technical implementation
- [Common Ground Workflow](workflow/common-ground.md): workflow integration details

---

## File Locations

| File | Purpose |
|------|---------|
| `docs/COMMON-GROUND.md` | Human-readable assumptions, committed |
| `docs/ground.index.json` | Machine-readable index, committed |
| `docs/current-state.json` | The compiled current state the checks read (`spec:current`) |
| `plugin/commands/common-ground.md` | Command implementation |
| `plugin/references/common-ground/` | Deep-dive reference files |
