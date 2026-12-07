# Contributing to Fullstack Dev Skills Plugin

## How to Contribute

People and AI agents both contribute here, and the same rules apply whether you write a change yourself or an agent writes it for you. Find your change in the table below, then read [Pacing](#pacing) and the section for your lane.

### Which lane your change is in

Work is split into two lanes. Lane 1 is open to everyone. Lane 2 is maintainer work.

| What you want to change | Lane | What to do first |
|-------------------------|------|------------------|
| Markdown under `plugin/skills/`: a wrong code example, an outdated API, a broken link, a missing section | [Lane 1](#lane-1-skill-fixes) | For a small correction, open a pull request that describes the defect. For anything larger, open an issue and wait for a reply. |
| A skill's `baseline` version | [Lane 1](#lane-1-skill-fixes) | Read [Baselines](#baselines). A new upstream release is no reason to raise it. |
| `runtime/`, `scripts/`, `plugin/commands/`, `plugin/references/`, `plugin/agents/`, `plugin/hooks/`, or the docs that describe them | [Lane 2](#lane-2-runtime-and-workflow-changes) | Open an issue that describes the problem and wait for the maintainer. Do not send code first. |
| A new skill | See [Suggesting new skills](#suggesting-new-skills) | Open a New Skill issue and wait for a reply. |
| The list of supported agents | See [Adding supported agents](#adding-supported-agents) | Follow the Supported Agents guide. |
| Anything else | Ask first | Open an issue and ask before you start. |

### Pacing

A person reads every issue and pull request, so the repository limits how fast they arrive.

- At most 3 open pull requests per contributor. A fourth is closed until one of the others is merged or closed. You can reopen it then.
- At most 3 new issues per person in 24 hours. Further ones are closed. Reopen them the next day, or add them to an issue you already have open.
- One issue and one pull request per defect type, not per file. Ten wrong code-fence languages are one issue and one pull request that lists all ten files.
- No pull request for an issue assigned to someone else, because that work is taken. Pick an unassigned issue, or ask on the issue first.

A workflow (`.github/workflows/contribution-pacing.yml`) applies the two limits and the assigned-issue rule automatically to everyone who is not a collaborator. It comments and closes. Nothing is deleted, and a closed item can be reopened later.

### Lane 1: skill fixes

Lane 1 covers corrections to the Markdown under `plugin/skills/`: a wrong code example, an outdated API, a broken link, a missing section. Anyone can send these.

#### Issues

- A small correction needs no separate issue. Describe the defect in the pull request.
- For anything larger, open an issue and wait for a reply before you start. The reply tells you whether the change fits, before you spend time on it.
- Group by defect type. If the same defect is in ten files, open one issue that lists all ten.

An issue for a skill fix names four things:

1. The file and lines.
2. The defect.
3. How to tell it is fixed, written as "done when ...".
4. The checks to run: `uvx skill-linter@0.5.1 check --skill <name>` and `make validate`.

#### Pull requests

- Send one pull request per defect type, listing every file it changes.
- Do not open a pull request for an issue assigned to someone else. Pick an unassigned issue, or ask on the issue first.
- Run both checks from the list above before you submit. [Submitting a pull request](#submitting-a-pull-request) has the full steps.

#### AI tools

If an AI tool wrote or helped write the change, name the tool in the pull request description.

Verify what the tool produced before you submit, because an example can read well and still be wrong. Either run the example, or check it against the upstream documentation (most skills link theirs in `metadata.upstream-docs`). Say in the description which of the two you did.

#### Baselines

A skill's `baseline`, under `metadata` in its frontmatter, is the oldest version the skill's examples are written for. It is a floor, and a new upstream release is no reason to move it.

Raise a baseline only in one of these cases:

- The current floor is out of upstream support, or will be within 90 days.
- The skill's examples need a newer version to run.

A pull request that raises a baseline must:

- List the upstream breaking changes between the old floor and the new one.
- Say which examples were changed and which were confirmed unaffected.
- Set the new floor to the oldest supported version the examples work on.

### Lane 2: runtime and workflow changes

Lane 2 covers changes to `runtime/`, `scripts/`, `plugin/commands/`, `plugin/references/`, `plugin/agents/`, `plugin/hooks/` and the docs that describe them. This is maintainer work.

The maintainer plans this work as specs. A spec is a parent issue labelled `spec`, with its tickets as sub-issues, each one assigned. Those issues are not open for outside pull requests.

To propose a change in this lane:

1. Open an issue that describes the problem. For a bug, give the steps to reproduce it, what you expected, what happened, your Claude Code version, and any error messages or logs.
2. Wait for the maintainer. Do not send code first.

Never include a rebuilt `plugin/runtime/guard.pyz` in a pull request. That archive is built only from reviewed source in this repository.

### Suggesting new skills

Check the existing skills for overlap first, then open an issue with the New Skill template and wait for a reply before you write the skill. The issue should give:

1. The use case and who the skill is for.
2. What the skill should do.
3. The technologies or frameworks it covers.
4. Examples of prompts that should trigger it.

[Skill Writing Guidelines](#skill-writing-guidelines) describes the structure a new skill must follow.

### Adding supported agents

To add an agent that implements the Agent Skills specification, follow the [Supported Agents guide](docs/SUPPORTED_AGENTS.md#submit-a-new-agent). It lists what the pull request must contain and gives a description template.

### Submitting a pull request

1. Fork the repository on GitHub, then clone your fork and create a branch:

   ```bash
   git clone https://github.com/<your-username>/claude-skills.git
   cd claude-skills
   git checkout -b fix/short-description
   ```

2. Make the change. Keep it to one defect type.

3. Try it in Claude Code. [Local Skill Development](docs/local_skill_development.md) shows how to load your working copy.

4. Run the checks. Both need [uv](https://docs.astral.sh/uv/). `make validate` must report 0 errors.

   ```bash
   uvx skill-linter@0.5.1 check --skill <name>
   make validate
   ```

5. Push the branch and open a pull request. The description says:
   - What changed and why, with every file listed.
   - The issue it fixes, if there is one (for example "Fixes #123").
   - Which AI tool wrote or helped write the change, if any.
   - How you verified it: you ran the example, or you checked it against the upstream documentation.

### What happens to your contribution

- Every external issue and pull request gets the `gratitude` label, whatever its outcome.
- Pull requests are squash-merged with a subject of the form `type(scope): title (#N)`, for example `fix(react-expert): correct the useActionState example (#123)`.
- The maintainer records each merge in the changelog, so you do not need to edit `CHANGELOG.md`.
- Contributors, issue reporters included, are credited by handle in the release notes.

## Linting & Formatting

This is a polyglot repo. All formatting is enforced via pre-commit hooks and CI.

### Setup

```bash
pip install pre-commit
pre-commit install
```

Hooks run automatically on `git commit`. To run manually:

```bash
pre-commit run --all-files

# Or use Make targets:
make lint      # Check formatting (Python, JS/TS, Astro)
make format    # Auto-fix all formatting
make validate  # skill-linter release (skills, commands, Markdown structure) and stamp --check
```

### Conventions

| Language | Linter | Formatter | Config | Scope |
|----------|--------|-----------|--------|-------|
| Python | ruff | ruff-format | `ruff.toml` | `scripts/*.py` |
| Python | pyright | — | `pyrightconfig.json` | `scripts/*.py` |
| JS/TS/CSS | — | prettier | `.prettierrc` | `site/`, `assets/` |
| Astro | — | prettier + prettier-plugin-astro | — | `site/src/**/*.astro` |

### Key settings

- **Line length:** 120 (Python and Prettier)
- **Python target:** 3.11+
- **Quote style:** double (Python), single (JS/TS)
- **Markdown** isn't auto-formatted; `skill-linter` checks its structure (fences, tables, comments)

### CI

The `validate.yml` workflow runs pre-commit and Prettier checks on all PRs. Your PR will fail if formatting doesn't pass.

## Skill Writing Guidelines

### Frontmatter Schema

```yaml
---
name: my-skill-name
description: [Brief capability statement]. Use when [triggering conditions].
license: MIT
metadata:
  author: https://github.com/YourGitHub
  company: https://your-company.example
  version: "1.0.0"
  triggers: keyword1, keyword2, phrase1
  role: specialist
  scope: implementation
  output-format: code
  domain: frontend
  related-skills: react-expert, typescript-pro, nextjs-developer
---
```

**Description Formula:**
```
[Brief capability statement]. Use when [triggering conditions].
```

skill-linter fails a description that lacks "Use when" or runs past 1024 characters. Say what the skill does and when to use it, never how: agents follow process steps written in a description instead of reading the skill.

**Example:**
```yaml
description: Builds React 19 components, hooks, and state management with Server Components and Suspense. Use when working in .jsx or .tsx files, Next.js App Router projects, or React performance and testing tasks.
```

`company` is optional. Omit it unless you want your company credited.

### Sections (In Order)

skill-linter checks these H2 sections in this order: Role Definition, When to Use This Skill, Core Workflow, Reference Guide, Constraints, Output Templates, Knowledge Reference, Related Skills. Core Workflow and Reference Guide are required, and Core Workflow must have exactly 5 numbered steps. The skill also needs a `references/` folder with at least one `.md` file. The others are optional, but any you include must keep that order. Other H2 sections, such as code patterns, can go between them.

```markdown
# [Skill Name]

[One-sentence role definition]

## When to Use This Skill

- [Bullet list of specific scenarios]
- [When this skill should be triggered]

## Core Workflow

1. **Step** - Brief description
2. **Step** - Brief description
3. **Step** - Brief description
4. **Step** - Brief description
5. **Step** - Brief description

## Reference Guide

| Topic | Reference | Load When |
|-------|-----------|-----------|
| [Topic] | `references/topic.md` | [Trigger conditions] |

## Key Patterns

[Framework-specific patterns, code examples, tables]

### Subsection Title

| Column | Column |
|--------|--------|
| Data   | Data   |

```language
// Code examples with comments
```

## Constraints

### MUST DO
- [Required practices - strong directive language]
- [Use imperative form]

### MUST NOT DO
- [Things to avoid - strong directive language]
- [Use imperative form]

## Output Templates

When implementing [X], provide:
1. [Expected output format]
2. [Additional deliverables]

## Knowledge Reference

[Comma-separated keywords only - no sentences]

[Documentation](https://jeffallan.github.io/claude-skills/skills/{domain}/{skill-name}/)
```

The Documentation link must be the last line of every `SKILL.md`. `{domain}` is `metadata.domain` and `{skill-name}` is the skill's directory name. Skills maintained by @jeffallan also carry a `Maintained by [@jeffallan](...)` credit line directly above it, separated by a blank line; contributed skills leave it out.

### Progressive Disclosure Pattern

For skills with extensive reference material, use the progressive disclosure pattern to reduce initial token load:

**Structure:**
```text
plugin/skills/my-skill/
├── SKILL.md           # Lean main file (~80-100 lines)
└── references/        # Domain-specific reference files
    ├── topic-a.md     # Loaded when topic A is relevant
    ├── topic-b.md     # Loaded when topic B is relevant
    └── topic-c.md     # Loaded when topic C is relevant
```

**Main SKILL.md includes a routing table:**
```markdown
## Reference Guide

Load detailed guidance based on context:

| Topic | Reference | Load When |
|-------|-----------|-----------|
| State Management | `references/state-management.md` | Using Redux, Zustand, Context |
| Server Components | `references/server-components.md` | Next.js App Router, RSC |
| Testing | `references/testing.md` | Writing tests, jest, RTL |
```

**Reference File Format:**

Reference files need no special header. skill-linter rejects the old `> Reference for:` and `> Load when:` lines.

```markdown
# Topic Title

## Section

[Detailed content, code examples, tables...]

## Quick Reference

| Item | Description |
|------|-------------|
| Key  | Value       |
```

**When to Use Progressive Disclosure:**
- Skill has 5+ distinct topic areas
- Original content exceeds 100 lines
- Topics are contextually independent
- Code examples are extensive

**Benefits:**
- 40-50% reduction in initial token load
- Contextual loading of relevant information
- Easier maintenance of domain-specific content

### Token Efficiency Guidelines

1. **Use Tables** - Convert lists to tables where comparing options
2. **One Example Per Pattern** - One comprehensive example instead of many small ones
3. **Keywords Only** - Knowledge Reference should be comma-separated terms, not sentences
4. **Remove Redundancy** - Don't repeat information across sections
5. **Avoid Obvious Comments** - Code should be self-explanatory where possible
6. **Link Don't Reproduce** - Reference external docs instead of copying content
7. **Use Progressive Disclosure** - Split large skills into main file + references/

### Code Examples Best Practices

```typescript
// ❌ Bad: Unclear or anti-pattern
function badExample() {
  // Why this is bad
}

// ✅ Good: Clear, follows best practices
function goodExample() {
  // Why this is good
}
```

**Guidelines:**
- Include both bad and good examples for common mistakes
- Use language tags on all code blocks
- Keep examples practical and real-world
- Remove unnecessary comments that state the obvious

### Framework Version Requirements

Write examples for the version in the skill's `metadata.baseline`. That version is a floor, and a new upstream release is no reason to move it. [Baselines](#baselines) says when to raise it.

### Testing Your Skill

Before submitting:
1. **Trigger Test**: Does it activate with appropriate prompts?
2. **Code Test**: Do all code examples compile/run?
3. **Completeness**: Does it cover main use cases?
4. **Accuracy**: Is information correct and up-to-date?
5. **Token Efficiency**: Is content concise without redundancy?
6. **Integration**: Does it reference related skills?

## Code of Conduct

This project follows the [Contributor Covenant v2.1](https://www.contributor-covenant.org/version/2/1/code_of_conduct/).

### Our Pledge

We as members, contributors, and leaders pledge to make participation in our community a harassment-free experience for everyone, regardless of age, body size, visible or invisible disability, ethnicity, sex characteristics, gender identity and expression, level of experience, education, socio-economic status, nationality, personal appearance, race, caste, color, religion, or sexual identity and orientation.

We pledge to act and interact in ways that contribute to an open, welcoming, diverse, inclusive, and healthy community.

### Our Standards

Examples of behavior that contributes to a positive environment:

- Demonstrating empathy and kindness toward other people
- Being respectful of differing opinions, viewpoints, and experiences
- Giving and gracefully accepting constructive feedback
- Accepting responsibility and apologizing to those affected by our mistakes, and learning from the experience
- Focusing on what is best not just for us as individuals, but for the overall community

Examples of unacceptable behavior:

- The use of sexualized language or imagery, and sexual attention or advances of any kind
- Trolling, insulting or derogatory comments, and personal or political attacks
- Public or private harassment
- Publishing others' private information, such as a physical or email address, without their explicit permission
- Other conduct which could reasonably be considered inappropriate in a professional setting

### Enforcement

Project maintainers are responsible for clarifying and enforcing standards of acceptable behavior and will take appropriate and fair corrective action in response to any behavior that they deem inappropriate, threatening, offensive, or harmful.

Instances of abusive, harassing, or otherwise unacceptable behavior may be reported by opening an issue or contacting the maintainers directly. All complaints will be reviewed and investigated promptly and fairly.

## Questions

- Open a [GitHub Discussion](https://github.com/jeffallan/claude-skills/discussions)
- Comment on relevant issues
- Reach out to maintainers

## Recognition

Contributors will be recognized in:
- [GitHub contributors page](https://github.com/Jeffallan/claude-skills/graphs/contributors)
- Release notes, by handle, issue reporters included


