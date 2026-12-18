<!-- Read CONTRIBUTING.md before you submit: https://github.com/jeffallan/claude-skills/blob/main/CONTRIBUTING.md -->

## What this changes

<!-- One defect type per pull request. Name the defect and list every file changed. Link the issue if there is one. -->

## How it was checked

- [ ] The skill-linter check for each changed skill passes (the command is in CONTRIBUTING.md)
- [ ] `make validate` reports 0 errors
- [ ] I ran the changed examples, or checked them against the upstream documentation. Which one:

## AI tools

<!-- Name the AI tool that wrote or helped write this change, or write "none". -->

## Before you submit

- [ ] I have no more than 3 open pull requests in this repository
- [ ] The issue this fixes is unassigned or assigned to me
- [ ] The change is under `plugin/skills/`, or the maintainer agreed to it on an issue
- [ ] No rebuilt `plugin/runtime/rubric.pyz` is included
- [ ] If this raises a skill's `baseline`: the upstream breaking changes between the old and new floor are listed above, with the examples changed or confirmed unaffected
