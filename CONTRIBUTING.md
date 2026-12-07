# Contributing to Fullstack Dev Skills Plugin

## How to Contribute

### Pacing

Every issue and pull request is read by a person, so the repository limits how fast they arrive. A workflow applies these limits automatically to everyone who is not a collaborator. It comments and closes; nothing is deleted.

- **At most 3 open pull requests per contributor.** A fourth is closed until one of the others is merged or closed, then you can reopen it.
- **At most 3 new issues per person in 24 hours.** Further ones are closed; reopen them the next day, or add them to an open issue.
- **One issue and one pull request per defect type, not per file.** Ten wrong code-fence languages are one issue and one pull request that lists all ten files.
- **Don't open a pull request for an issue assigned to someone else.** That work is taken. Pick an unassigned issue, or ask on the issue first. Issues under a `spec` parent issue are maintainer work.

These rules apply the same way whether you write the change yourself or an AI agent writes it for you.

### Reporting Issues
- Use GitHub Issues to report bugs or suggest features
- Check existing issues before creating a new one
- Provide detailed information:
  - Steps to reproduce (for bugs)
  - Expected vs actual behavior
  - Claude Code version
  - Relevant error messages or logs

### Suggesting New Skills
When suggesting a new skill:
1. Explain the use case and target audience
2. Describe what the skill should do
3. List relevant technologies/frameworks
4. Provide examples of when it would be triggered

### Adding Supported Agents
To add a new agent that implements the Agent Skills specification, see the [Supported Agents guide](docs/SUPPORTED_AGENTS.md#submit-a-new-agent) for submission instructions and PR template.

### Submitting Changes

#### 1. Fork and Clone
```bash
# Fork on GitHub, then:
git clone https://github.com/jeffallan/claude-skills.git
cd claude-skills
```

#### 2. Create a Branch
```bash
git checkout -b feature/your-feature-name
# or
git checkout -b fix/your-bug-fix
```

#### 3. Make Your Changes

**For New Skills:**
```bash
# Create skill directory
mkdir -p plugin/skills/my-new-skill

# Create SKILL.md following the structure below
```

#### 4. Test Your Changes
```bash
# Copy skills to test location
cp -r plugin/skills/* ~/.claude/skills/

# Restart Claude Code and test
# Verify your skill activates correctly
# Test all examples in the SKILL.md
```

#### 4.5. Validate Your Skill

Run skill-linter to catch issues before CI:

```bash
uvx skill-linter@0.5.1 check --skill your-skill-name
```

#### 5. Commit Your Changes
```bash
git add .
git commit -m "Add: My New Skill for XYZ framework"
```

**Commit Message Format:**
- `Add:` for new features/skills
- `Fix:` for bug fixes
- `Update:` for improvements to existing content
- `Docs:` for documentation changes
- `Refactor:` for code restructuring

#### 6. Push and Create Pull Request
```bash
git push origin feature/your-feature-name
```

Then create a Pull Request on GitHub with:
- Clear title describing the change
- Description of what changed and why
- Any relevant issue numbers (e.g., "Fixes #123")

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

Keep examples current with latest stable versions:
- **React**: 19+ (Server Components, use() hook, form actions)
- **Python**: 3.11+ (X | None syntax, match/case)
- **FastAPI/Pydantic**: V2 (field_validator, Annotated pattern)
- **Django**: 5.0+ (async views, async ORM)
- **TypeScript**: 5.x (satisfies operator, const type parameters)
- **Node.js**: 20+ LTS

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
- Release notes for significant contributions


