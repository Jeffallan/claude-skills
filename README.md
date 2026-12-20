<p align="center">
  <img alt="Claude Skills" src="https://capsule-render.vercel.app/api?type=waving&color=gradient&customColorList=12,14,25,27&height=200&section=header&text=Claude%20Skills&fontSize=80&fontColor=ffffff&animation=fadeIn&fontAlignY=35&desc=71%20Skills%20%E2%80%A2%2013%20Workflows%20%E2%80%A2%20Built%20for%20Full-Stack%20Devs&descSize=20&descAlignY=55" width="100%"/>
</p>

<p align="center">
<a href="https://trendshift.io/repositories/20667" target="_blank"><img src="https://trendshift.io/api/badge/repositories/20667" alt="Jeffallan%2Fclaude-skills | Trendshift" style="width: 200px; height: 44px;" width="200" height="44"/></a>
<a href="https://github.com/hesreallyhim/awesome-claude-code"><img src="https://awesome.re/mentioned-badge.svg" alt="Mentioned in Awesome Claude Code" style="width: 200px; height: 44px;" width="200" height="44"/></a>
</p>

<p align="center">
  <a href="https://github.com/jeffallan/claude-skills"><img src="https://img.shields.io/badge/version-0.7.1-blue.svg?style=for-the-badge" alt="Version"/></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-green.svg?style=for-the-badge" alt="License"/></a>
  <a href="https://github.com/jeffallan/claude-skills"><img src="https://img.shields.io/badge/Claude_Code-Plugin-purple.svg?style=for-the-badge" alt="Claude Code"/></a>
  <a href="https://github.com/jeffallan/claude-skills/stargazers"><img src="https://img.shields.io/github/stars/jeffallan/claude-skills?style=for-the-badge&color=yellow" alt="Stars"/></a>
  <a href="https://github.com/jeffallan/claude-skills/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/jeffallan/claude-skills/ci.yml?branch=main&style=for-the-badge&label=CI" alt="CI"/></a>
</p>

---

## Quick Start

```bash
/plugin marketplace add jeffallan/claude-skills
```
**Then, install the skills:**
```bash
/plugin install fullstack-dev-skills@fullstack-dev-skills
```

For all installation methods and first steps, see the [**Quick Start Guide**](QUICKSTART.md).

**Full documentation:** [jeffallan.github.io/claude-skills](https://jeffallan.github.io/claude-skills)

## What's New in v0.7.0

v0.7.0 lets other programs drive the workflow, and tightens what a spec branch is measured against.

**Launcher interface**
- `rubric next --json` lists what can run next for each spec: create, a goal run, review, complete or triage, with the arguments and prompt to start it. `rubric tickets --json` writes a snapshot of your tracker (GitHub, Jira, Linear, or a text tracker through tiki or Backlog.md), and `rubric next --tickets <file>` adds the tracker work to the list. Both only read, and their output follows published JSON schemas. See the [Launcher interface](docs/LAUNCHER_INTERFACE.md) guide.

**Specs and review**
- `spec:triage` records the base branch a spec is cut from, and `rubric check` and `rubric metrics` measure the spec against it, so a spec stacked on another counts only its own changes. A `--base` that only the branch holds is refused.
- `spec:triage` proposes closing an open ticket of a completed spec once its work has landed, and closes it only when you say yes.
- `rubric.coverageExclude` leaves a file no test suite runs out of changed-line coverage. It is read from the merge base, so a branch can't exempt its own files.

**Fixes**
- Nested code fences, escaped pipes and tables inside HTML comments no longer confuse plan-check, the intake prose check or the current-state reader, and `docs-drift` no longer flags the docs a review commits. The full list is in the [changelog](CHANGELOG.md).

## What's New in v0.6.0

v0.6.0 replaces the ticket guard with a review after the run, and splits intake into observing and judging.

**Review after the run**
- The ticket guard is removed: its hooks, the `ticket-guard` skill, the ticket marker, the RED and GREEN evidence and the rollup gate. `spec:review` judges finished work with `rubric check` and graders that score it against written anchors, and writes the result to `review/result.md`. See [Review and completion](docs/WORKFLOW_COMMANDS.md#review-and-completion).
- The `guard` commands answered for v0.6.0 and v0.6.1 only; the shim is gone since v0.6.2. Call `rubric <command>` instead.

**Planning**
- `spec:create` checks what the drafted overview and its tickets assume about the current system before you approve it, and asks you about each conflict. A ticket that finds an assumption wrong records it in the spec's `assumptions.md`, or blocks and names it when its steps have to change.

**Intake**
- Doc writers record what the code does as observations, and an adjudicator judges each one as a defect, intended behaviour, debt or an open question. `rubric intake-check` checks each phase on committed HEAD, and `intake:tech-debt` writes a measured debt baseline.

**Upgrading from v0.5.4**
- A spec planned or started under v0.5.4 keeps working. Rerun `spec:review` on it before `spec:complete`, and rename `guard.testPatterns` to `rubric.testPatterns`. See [Upgrading mid-spec from v0.5.4](docs/GOAL_RUNS.md#upgrading-mid-spec-from-v054).

## What's New in v0.5.0

v0.5.0 rebuilds the project workflow around specs. Tickets stay in your tracker, specs live as Markdown in your repo, and each ticket is built with its failing test first, by hand or in an unattended goal run.

**Install**
- The plugin now ships from the `plugin/` folder on `main`, listed by the root marketplace entry. The [Quick Start](#quick-start) commands are unchanged. Updating the plugin installs what `main` holds, and the separate `plugin` distribution branch is gone. See [plugin/README.md](https://github.com/jeffallan/claude-skills/blob/main/plugin/README.md).
- The workflow commands need [uv](https://docs.astral.sh/uv/) and a `.claude/workflow-config.json`, which a setup wizard offers to create. See [Tracker Setup](docs/TRACKER_SETUP.md).

**Adopting an existing codebase**
- `intake` documents the code, pins its current behavior in characterization tests and records each bug it finds as an `F-NNN` finding while leaving the behavior unchanged. It also writes a baseline spec and `docs/system-description.md`, and runs by hand or as one goal with a commit per item. See [Intake](docs/INTAKE.md).

**From tickets to a merged spec**
- `discovery:create` and `discovery:approve` turn rough input into tickets you approve before they reach the tracker. See [Discovery](docs/WORKFLOW_COMMANDS.md#discovery).
- `spec:triage` groups tickets into specs. `spec:create` checks each ticket's readiness against the code, then writes the plan and goal prompt. Specs sit under `docs/specs/{todo,completed}/` with a generated `INDEX.md`. See [Specs](docs/WORKFLOW_COMMANDS.md#specs).
- `ticket:execute` and `ticket:complete` build one ticket test first and commit it with a `Ticket: <id>` trailer. Neither writes to the tracker. See [Tickets](docs/WORKFLOW_COMMANDS.md#tickets).
- `spec:review` runs `rubric check` over the spec diff, then one grader that scores the code against written anchors. When the code passes, a doc writer updates the docs, `rubric check --docs` checks them and two more graders score them; the result goes in `review/result.md`. `spec:complete` folds the spec into the system description, lists each changed section as a box to tick in the PR, opens and merges the PR, and closes the tickets. `spec:status` shows where every spec stands, with each spec's review result. See [Review and completion](docs/WORKFLOW_COMMANDS.md#review-and-completion).

**Goal runs**
- `spec:create` prints launch commands for a goal run over the whole spec or the next batch. The launch denies pushes, PR and issue writes, API writes and questions to you; a stuck ticket is blocked with `rubric block` and the run continues. See [Goal Runs](docs/GOAL_RUNS.md).

**Current state and assumptions**
- `spec:current` checks `docs/system-description.md` against the code and compiles `docs/current-state.json`. `spec:diff [spec ...]` shows what changes if the given specs land in order, with overlaps and each spec's assumptions. See [Current state and assumptions](docs/WORKFLOW_COMMANDS.md#current-state-and-assumptions).
- `common-ground` checks those assumptions against the current state through the `assumption-checker` agent and keeps its ground file in the repo as `docs/COMMON-GROUND.md`. See [Common Ground](docs/COMMON_GROUND.md).

**Agents and trackers**
- Long or parallel work runs in the plugin's agents: `code-reader`, `doc-writer`, `test-writer`, `security-prober`, `architect`, `reviewer`, `verifier`, `assumption-checker` and `adjudicator`. Agents never commit. See [Agents](docs/WORKFLOW_COMMANDS.md#agents).
- Tracker adapters cover Jira, GitHub Issues, GitHub Projects, Linear and text tickets, plus a GitHub code-host adapter. See [Tracker Setup](docs/TRACKER_SETUP.md).

**Upgrading from 0.4.x**
- The `project:<phase>:<command>` names are gone. Commands are now `discovery:*`, `spec:*` and `ticket:*`, and "spec" replaces "epic".
- `create-implementation-plan` folds into `spec:create` and `complete-epic` into `spec:complete`. `complete-sprint` and the retrospective phase are removed.
- `common-ground` used to keep its file under `~/.claude/common-ground/`. When one exists for the repository, it offers to move those assumptions in.

## Skills

<!-- SKILL_COUNT -->71<!-- /SKILL_COUNT --> specialized skills across 12 categories covering languages, backend/frontend frameworks, infrastructure, APIs, testing, DevOps, security, data/ML, and platform specialists.

See [**Skills Guide**](SKILLS_GUIDE.md) for the full list, decision trees, and workflow combinations.

## Usage Patterns

### Context-Aware Activation

Skills activate automatically based on your request:

```bash
# Backend Development
"Implement JWT authentication in my NestJS API"
→ Activates: NestJS Expert → Loads: references/authentication.md

# Frontend Development
"Build a React component with Server Components"
→ Activates: React Expert → Loads: references/server-components.md
```

### Multi-Skill Workflows

Complex tasks combine multiple skills:

```
Feature Development: Feature Forge → Architecture Designer → Fullstack Guardian → Test Master → DevOps Engineer
Bug Investigation:   Debugging Wizard → Framework Expert → Test Master → Code Reviewer
Security Hardening:  Secure Code Guardian → Security Reviewer → Test Master
```

## Context Engineering

Check the assumptions your specs and Claude make against your system's current state with `/common-ground`. See the [**Common Ground Guide**](docs/COMMON_GROUND.md) for full documentation.

## Project Workflow

The <!-- WORKFLOW_COUNT -->13<!-- /WORKFLOW_COUNT --> workflow commands take a group of tickets from your tracker to a reviewed, merged pull request: `spec:triage` groups tickets into specs, `spec:create` plans one, `ticket:execute` and `ticket:complete` build it test-first (by hand or in an unattended goal run), and `spec:review` and `spec:complete` review it and merge it. Specs live as markdown in your repo; tickets stay in Jira, GitHub Issues, GitHub Projects, Linear or text files. See the [**Workflow Commands Reference**](docs/WORKFLOW_COMMANDS.md). `spec:current` and `spec:diff` show the system as it is and what the outstanding specs would change. For an existing codebase, run the `intake` command first. It documents the code, pins its current behavior in tests and tracks its bugs; see [**Intake**](docs/INTAKE.md).

```mermaid
flowchart LR
  disc["discovery:create<br>discovery:approve"] -.->|new tickets| triage
  trk["tickets in<br>your tracker"] --> triage["spec:triage"] --> create["spec:create"]
  create --> work["ticket:execute<br>ticket:complete"] --> done["spec:review<br>spec:complete"]
  done -->|merged PR| check["spec:current<br>spec:diff<br>common-ground"]
  check -.->|conflict| create
```

> [!TIP]
> **Setup:** the workflow needs [uv](https://docs.astral.sh/uv/) and a `.claude/workflow-config.json`, which the first command that needs the tracker offers to create. See [**Tracker Setup**](docs/TRACKER_SETUP.md) and [**Goal Runs**](docs/GOAL_RUNS.md).

## Documentation

- [**Quick Start Guide**](QUICKSTART.md) - Installation and first steps
- [**Skills Guide**](SKILLS_GUIDE.md) - Skill reference and decision trees
- [**Workflow Examples**](https://github.com/jeffallan/claude-skills/blob/main/examples/README.md) - Step-by-step multi-skill walkthroughs
- [**Common Ground**](docs/COMMON_GROUND.md) - Context engineering with `/common-ground`
- [**Workflow Commands**](docs/WORKFLOW_COMMANDS.md) - Project workflow commands guide
- [**Tracker Setup**](docs/TRACKER_SETUP.md) - Configure the workflow for your tracker
- [**Intake**](docs/INTAKE.md) - Adopt an existing codebase
- [**Goal Runs**](docs/GOAL_RUNS.md) - Unattended goal runs over a spec
- [**Atlassian MCP Setup**](docs/ATLASSIAN_MCP_SETUP.md) - Atlassian MCP server setup, for Jira
- [**Local Development**](docs/local_skill_development.md) - Local skill development
- [**Contributing**](CONTRIBUTING.md) - Contribution guidelines
- **plugin/skills/\*/SKILL.md** - Individual skill documentation
- **plugin/skills/\*/references/** - Deep-dive reference materials

## Contributing

See [**Contributing**](CONTRIBUTING.md) for guidelines on adding skills, writing references, and submitting pull requests.

## Changelog

See [Changelog](CHANGELOG.md) for full version history and release notes.

## License

MIT License. See the [LICENSE](LICENSE) file for details.

## Support

- **Issues:** [GitHub Issues](https://github.com/jeffallan/claude-skills/issues)
- **Discussions:** [GitHub Discussions](https://github.com/jeffallan/claude-skills/discussions)
- **Repository:** [github.com/jeffallan/claude-skills](https://github.com/jeffallan/claude-skills)

## Author

Built by [**jeffallan**](https://jeffallan.github.io) [<img src="https://cdn.jsdelivr.net/gh/devicons/devicon/icons/linkedin/linkedin-original.svg" width="16" height="16" alt="LinkedIn"/>](https://www.linkedin.com/in/jeff-smolinski/)

**Principal Consultant** at [**Synergetic Solutions**](https://synergetic.solutions) [<img src="https://cdn.jsdelivr.net/gh/devicons/devicon/icons/linkedin/linkedin-original.svg" width="16" height="16" alt="LinkedIn"/>](https://www.linkedin.com/company/synergetic-holdings)

Fullstack engineering, security engineering, compliance, and technical due diligence.

## Community

[![Stargazers repo roster for @Jeffallan/claude-skills](https://reporoster.com/stars/Jeffallan/claude-skills)](https://github.com/Jeffallan/claude-skills/stargazers)

## Star History

[![Star History Chart](https://api.star-history.com/svg?repos=Jeffallan/claude-skills&type=date&legend=top-left)](https://www.star-history.com/#Jeffallan/claude-skills&type=date&legend=top-left)

---

**Built for Claude Code** | **<!-- WORKFLOW_COUNT -->13<!-- /WORKFLOW_COUNT --> Workflows** | **<!-- REFERENCE_COUNT -->395<!-- /REFERENCE_COUNT --> Reference Files** | **<!-- SKILL_COUNT -->71<!-- /SKILL_COUNT --> Skills**
