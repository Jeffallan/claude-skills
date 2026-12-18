# Claude Skills Project Configuration

> This file governs Claude's behavior when working on the claude-skills repository.

---

## Skill Authorship Standards

Skills follow the [Agent Skills specification](https://agentskills.io/specification). This section covers project-specific conventions that go beyond the base spec.

### The Description Trap

**Critical:** Never put process steps or workflow sequences in descriptions. When descriptions contain step-by-step instructions, agents follow the brief description instead of reading the full skill content. This defeats the purpose of detailed skills.

Brief capability statements (what it does) and trigger conditions (when to use it) are both appropriate. Process steps (how it works) are not.

**BAD - Process steps in description:**
```yaml
description: Use for debugging. First investigate root cause, then analyze
patterns, test hypotheses, and implement fixes with tests.
```

**GOOD - Capability + trigger:**
```yaml
description: Diagnoses bugs through root cause analysis and pattern matching.
Use when encountering errors or unexpected behavior requiring investigation.
```

**Format:** `[Brief capability statement]. Use when [triggering conditions].`

Descriptions tell WHAT the skill does and WHEN to use it. The SKILL.md body tells HOW.

---

### Frontmatter Requirements

Per the [Agent Skills specification](https://agentskills.io/specification), only `name` and `description` are top-level required fields. Custom fields go under `metadata`.

```yaml
---
name: skill-name-with-hyphens
description: [Brief capability statement]. Use when [triggering conditions] - max 1024 chars
license: MIT
metadata:
  author: https://github.com/Jeffallan
  company: https://synergetic.solutions
  version: "1.0.0"
  domain: frontend
  triggers: keyword1, keyword2, keyword3
  role: specialist
  scope: implementation
  output-format: code
  related-skills: fullstack-guardian, test-master, devops-engineer
---
```

**Top-level fields (spec-defined):**
- `name`: Letters, numbers, and hyphens only (no parentheses or special characters)
- `description`: Maximum 1024 characters. Capability statement + trigger conditions. No process steps.
- `license`: Always `MIT` for this project
- `allowed-tools`: Space-delimited tool list (only on skills that restrict tools)

**Metadata fields (project-specific):**
- `author`: GitHub profile URL of the skill author
- `company`: Optional. URL of the author's company (`https://synergetic.solutions` on skills authored by @jeffallan); omit for contributed skills unless the contributor supplies one
- `version`: Semantic version string (quoted, e.g., `"1.0.0"`)
- `domain`: Category from the domain list below
- `triggers`: Comma-separated searchable keywords
- `role`: `specialist` | `expert` | `architect` | `engineer`
- `scope`: `implementation` | `review` | `design` | `system-design` | `testing` | `analysis` | `infrastructure` | `optimization` | `architecture`
- `output-format`: `code` | `document` | `report` | `architecture` | `specification` | `schema` | `manifests` | `analysis` | `analysis-and-code`
- `related-skills`: Comma-separated skill directory names (e.g., `fullstack-guardian, test-master`). Must resolve to existing skill directories.

**Domain values:**
`language` · `backend` · `frontend` · `infrastructure` · `api-architecture` · `quality` · `devops` · `security` · `data-ml` · `platform` · `specialized` · `workflow`

---

### Reference File Standards

Reference files follow the [Agent Skills specification](https://agentskills.io/specification). No specific headers are required.

**Guidelines:**
- 100-600 lines per reference file
- Keep files focused on a single topic
- Complete, working code examples with TypeScript types
- Cross-reference related skills where relevant
- Include "when to use" and "when not to use" guidance
- Practical patterns over theoretical explanations

### Framework Idiom Principle

Reference files for framework-specific skills must reflect the idiomatic best practices of that framework, not generic patterns applied uniformly across all skills. If a framework provides a built-in mechanism (e.g., global error handling, middleware, dependency injection), reference examples should use it rather than duplicating that behavior manually. Each framework's conventions for error handling, architecture, and code organization take precedence over cross-project consistency.

---

### Documentation Backlink

Every `SKILL.md` MUST end with a single canonical Documentation link pointing back to the docs site:

```
[Documentation](https://jeffallan.github.io/claude-skills/skills/{domain}/{skill-name}/)
```

- `{domain}` is `metadata.domain` from the frontmatter and must be one of the `domains` in `pyproject.toml` (`[tool.skill-linter]`); the docs site build fails on any other value.
- `{skill-name}` is the skill's directory name.
- Format is exactly markdown link syntax (`[text](url)`), not a bare URL. Strict CommonMark renderers do not auto-link bare URLs, and the line's purpose is to render as a real `<a href>` on aggregators (skills.sh, etc.) for SEO backlinks.

**Why two surfaces, two behaviors:**

- Aggregators consume raw `SKILL.md` from GitHub and render the line as a hyperlink. This is the SEO point.
- The docs site itself would render this line as a self-link, which is redundant. The site's content sync (`site/src/components/site-sync/`, configured by `site/scripts/sync-content.mjs`) strips the line, and the credit line above it, at build time so the docs site, public markdown mirrors, `llms.txt`, and `llms-full.txt` never show it.

**When adding or renaming a skill:** update both the directory name (which becomes `{skill-name}`) and the `metadata.domain` consistently with this URL formula, otherwise the backlink will 404.

**Workflow command files carry the same link.** Each file under `plugin/commands/` ends with one blank line and then:

```
[Documentation](https://jeffallan.github.io/claude-skills/workflows/{slug}/)
```

- `{slug}` is the file name, without `.md`, of the doc that the command's YAML names in its `description:` field (for example `intake-phase` for `intake`)
- The docs site builds workflow pages from `docs/workflow/*.md`, not from the command files, so nothing needs stripping at build time
- `scripts/test-command-docs.sh` (run by `make test`) fails when a command file's last line differs from this link

### Maintainer Credit

Skills authored by @jeffallan (those with `metadata.company: https://synergetic.solutions`) carry one more line, directly above the Documentation backlink, separated by a blank line. It matches the docs site footer credit:

```
Maintained by [@jeffallan](https://github.com/jeffallan), Principal Consultant at [Synergetic Solutions](https://synergetic.solutions)

[Documentation](https://jeffallan.github.io/claude-skills/skills/{domain}/{skill-name}/)
```

- The Documentation backlink stays the last line
- Contributed skills do not get this line unless their `metadata.company` is set to the same URL
- `syncSkillPages` strips it at build time alongside the Documentation backlink, so the docs site, markdown mirrors, and `llms` files never show it (the site footer shows the same credit once per page)

---

### Progressive Disclosure Architecture

**Tier 1 - SKILL.md (~80-100 lines)**
- Role definition and expertise level
- When-to-use guidance (triggers)
- Core workflow (5 steps)
- Constraints (MUST DO / MUST NOT DO)
- Routing table to references

**Tier 2 - Reference Files (100-600 lines each)**
- Deep technical content
- Complete code examples
- Edge cases and anti-patterns
- Loaded only when context requires

**Goal:** 50% token reduction through selective loading.

---

## Project Workflow

### When Creating New Skills

1. Check existing skills for overlap
2. Write SKILL.md with capability + trigger description (no process steps)
3. Create reference files for deep content (100+ lines)
4. Add routing table linking topics to references
5. Append the canonical Documentation backlink as the last line (see Documentation Backlink above)
6. Test skill triggers with realistic prompts
7. Add the skill to SKILLS_GUIDE.md in its category

### When Modifying Skills

1. Read the full current skill before editing
2. Maintain capability + trigger description format (no process steps)
3. Preserve progressive disclosure structure
4. Update related cross-references
5. Verify routing table accuracy

### When Accepting Contributions

Every external contribution (issue or PR) gets the `gratitude` label, whatever its outcome.

For each PR:

1. Discuss fit with project goals before any merge decision (scope, overlap with existing skills, promotional content), then verify the content
2. Squash-merge with subject `type(scope): title (#N)`
   - Conflicted fork PRs: squash locally (`git merge --squash`), add `Co-authored-by:` with the contributor's commit email, then close the PR with a comment pointing at the commit
3. Record it in a separate commit, `docs(changelog): record #N <summary> under Unreleased`, adding an entry under `[Unreleased]` → Added/Changed/Fixed that ends with `(#N)` (append `closing #ISSUE` when it resolves one)
4. If skill or reference counts changed, run `uvx skill-linter@0.5.1 stamp` in the same push, otherwise `stamp --check` fails CI on main
5. Post-merge corrections go in their own commit with their own `### Changed` entry

At release time, credit contributors (including issue reporters) in a `### Contributors` section of the version entry:

```markdown
### Contributors
- @handle: What they contributed (#N)
```

---

## Shared Code from the Handbook

The site code under `site/src/components/site-*/`, the shared CI workflows and `.github/workflows/handbook-update.yml` come from the private handbook through Copier (`.copier-answers.yml`). Change them in the handbook, not here.

The versions of the shared site packages come from the handbook too (`personal-sites/package.json`): `astro`, `@astrojs/starlight`, `@jdevalk/astro-seo-graph`, `astro-og-canvas`, `starlight-links-validator`, the `@fontsource` fonts, `js-yaml`, `smol-toml`, `sharp`, `prettier` and `prettier-plugin-astro`. Don't bump them in `site/package.json`. Bump them in the handbook. **They reach this repo only with a handbook release**, as the update PR that `handbook-update.yml` opens, carrying the new `site/package.json` and lockfile.

The same goes for the actions in the workflows the handbook delivers (`handbook-update.yml`, `docs-site.yml`, `docs-deploy.yml`, `notes-check.yml`). Dependabot here skips those files (`exclude-paths`), and the handbook bumps them.

## Release Checklist

When releasing a new version, follow these steps.

### 1. Update the Current State

Before the version bump, run `spec:current` on the release branch. It folds the code changed since the last release into `docs/system-description.md` and compiles `docs/current-state.json`. Rerun the intake procedure (`intake <procedure>`) for each other doc that `rubric docs-drift` reports, and commit each doc on its own with its `Intake: intake:<procedure>` trailer. Go on only when `rubric docs-drift` reports no drift and `rubric current-state --check` prints `fresh`.

The squash merge drops the commits the docs' `verified:` lines name, so `rubric docs-drift` reports drift on `main` after the merge until #572 is fixed.

### 2. Update Version and Counts

Version and counts are managed through `version.json`:

```json
{
  "version": "0.4.2",
  "skillCount": 65,
  "workflowCount": 9,
  "referenceFileCount": 355
}
```

**To release a new version:**

1. Update the `version` field in `version.json`
2. Stamp the counts and version:

```bash
uvx skill-linter@0.5.1 stamp
```

This computes the counts from the filesystem (skills, per-domain skills, references, workflows), writes them to `version.json`, and stamps the version and counts into the files listed under `[[tool.skill-linter.stamp.files]]` in `pyproject.toml` (README.md, QUICKSTART.md, plugin.json, marketplace.json, the docs site and others).

`uvx skill-linter@0.5.1 stamp --check` reports stale files without writing (CI runs it).

### 3. Update CHANGELOG.md

Add new version entry at the top following Keep a Changelog format:

```markdown
## [X.Y.Z] - YYYY-MM-DD

### Added
- New features, skills, commands

### Changed
- Modified functionality, updated skills

### Fixed
- Bug fixes
```

Add version comparison link at bottom:
```markdown
[X.Y.Z]: https://github.com/jeffallan/claude-skills/compare/vPREVIOUS...vX.Y.Z
```

### 4. Update Documentation for New/Modified Content

**For new skills:**
- Add to `SKILLS_GUIDE.md` in appropriate category
- Add to decision trees if applicable
- Run `uvx skill-linter@0.5.1 stamp` to update counts

**For new commands:**
- Add to `docs/WORKFLOW_COMMANDS.md`
- Run `uvx skill-linter@0.5.1 stamp` to update counts

**For modified skills/commands:**
- Update any cross-references
- Update SKILLS_GUIDE.md if triggers changed

### 5. Generate Social Preview (conditional)

The social preview embeds skill, workflow, and reference counts but **not** the version. Only regenerate when at least one of `skillCount`, `workflowCount`, or `referenceFileCount` in `version.json` changed in this release — patch releases that only fix docs or a single skill normally do not need it.

When regeneration is needed:

```bash
npx -y -p puppeteer sh -c 'NODE_PATH="$(dirname "$(dirname "$(command -v puppeteer)")")" node ./assets/capture-screenshot.js'
```

This creates `assets/social-preview.png` from `assets/social-preview.html`.

The GitHub repository description carries the skill count as well, and `stamp` cannot reach it. When `skillCount` changed, update it in the same release:

```bash
gh repo edit --description "<N> Specialized Skills for Full-Stack Developers. Transform Claude Code into your expert pair programmer."
```

### 6. Validate

**Critical:** Run validation before release to prevent broken skills from being published.

```bash
make validate
```

This runs [skill-linter](https://pypi.org/project/skill-linter/), configured in `pyproject.toml` (`[tool.skill-linter]`), and is the same check CI runs:

- `skill-linter release` checks the shipped plugin tree (manifest, commands map, marketplace entry), then runs every other rule: frontmatter, names and descriptions, sections and references, Markdown syntax (unclosed fences, table separators, comments and column counts), commands, the changelog and stamped counts
- `skill-linter stamp --check` fails when a stamped count or version is stale

CI also runs `make test` (in `.github/workflows/validate.yml`): `make rubric-check` fails when `plugin/runtime/rubric.pyz` was not rebuilt after a change under `runtime/`, then the runtime's and the scripts' pytest suites and the shell suites run.

**Options:**
```bash
uvx skill-linter@0.5.1 check --skill react-expert   # One skill's rules only
uvx skill-linter@0.5.1 check --only markdown        # One rule group
uvx skill-linter@0.5.1 check --format json          # JSON output
uvx skill-linter@0.5.1 rules                        # Every rule, its group and severity
```

**Exit codes:** 0 = no errors (warnings OK), 1 = errors found

### 7. Final Verification

After running validation, manually verify:

```bash
# Check no old version references remain (except historical changelog)
grep -r "OLD_VERSION" --include="*.md" --include="*.json" --include="*.html"
```

### 8. Plugin Folder

The plugin ships from the `plugin/` folder on `main`: `.claude-plugin/marketplace.json` at the repo root lists it with `"source": "./plugin"`, the layout `writing-with-agents` uses. Only what is inside `plugin/` ships (`.claude-plugin/plugin.json`, `skills/`, `agents/`, `commands/`, `references/`, `runtime/rubric.pyz`, `README.md`, `LICENSE`).

- Marketplace users get whatever `main` holds when they update, so merge to `main` only at release
- A file the plugin needs at runtime must live under `plugin/`, or it will be missing from installs
- `plugin/LICENSE` is a copy of the root `LICENSE`; change both together

### 9. Announce the Release

After the tag and the GitHub release are published, and after the social posts are live (the announcement links to them):

1. Post a discussion in the **Announcements** category, titled `vX.Y.Z released: <N> contributors, <M> of them first-time`, from the template below. [Discussion #427](https://github.com/Jeffallan/claude-skills/discussions/427) for v0.5.4 is the worked example
2. Add `Announcement and discussion: <discussion URL>` as the first line of the GitHub release notes

Write the discussion yourself; do not let GitHub create it from the release (`discussion_category_name`). That discussion's body is the release notes, so the notification the contributors receive would carry the changelog and none of the post links.

Counts: contributors are the handles in the version's `### Contributors` section, first-time means no credit in an earlier version's section, and pull requests are the merged contributor PRs that section names.

```markdown
vX.Y.Z is out: https://github.com/Jeffallan/claude-skills/releases/tag/vX.Y.Z

<Two or three sentences: days since the last release, people, merged pull requests, first-time contributors, and the last release's contributor count for comparison. Thank them.>

## What shipped

- **<Area>:** <one line per highlight, at most five, in plain words>

The full list is in the [changelog](https://github.com/Jeffallan/claude-skills/blob/main/CHANGELOG.md).

## Share it

Here are the posts acknowledging everyone's hard work. If you'd like to share or repost:

- LinkedIn: <post URL>
- X: <post URL>
- Bluesky: <post URL>

## Thank you

<an @-mention for every handle in the version's Contributors section>

## Want to help with the next one?

Open issues are here: https://github.com/Jeffallan/claude-skills/issues
```

---

## Codebase Docs

The docs for this repository's own code (the rubric runtime, the scripts and the site) are indexed in [docs/README.md](docs/README.md). Known problems and open questions are in [docs/intake-findings.md](docs/intake-findings.md).

---

## Attribution

Behavioral patterns and process discipline adapted from:
- **[obra/superpowers](https://github.com/obra/superpowers)** by Jesse Vincent (@obra)
- License: MIT

Research documented in: `research/superpowers.md`
