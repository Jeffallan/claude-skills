---
command: intake:document-user-flow
verified: 87782b6
sources: [site/astro.config.mjs, site/src/components/cta-text.ts, site/src/components/Footer.astro, site/src/components/Header.astro, site/src/components/Hero.astro, site/src/middleware.ts, site/src/scripts/mermaid.ts]
related: [domain/features.md, architecture/api-reference.md, system-description.md]
---
# User Flows

The only navigation layer in the repository is the docs site: static pages, a sidebar and one contact dialog. rubric is a command line with no screens; the order its commands are run in is covered by [features.md](../domain/features.md) and [api-reference.md](../architecture/api-reference.md), and the journeys through the workflow commands are the subject of the owner's `docs/WORKFLOW_COMMANDS.md` and the pages under `docs/workflow/`. An intake run's journey, with its observe-then-judge steps (writers record observations, `adjudicator` agents judge them, the `rubric intake-*` commands file the verdicts), is in the owner's `docs/workflow/intake-phase.md`; the commands themselves are in [features.md](../domain/features.md).

**Sources of truth:** `site/astro.config.mjs` (the sidebar and the component overrides), `site/scripts/sync-content.mjs` (which pages exist), `site/src/components/cta-text.ts::ctaFor` (where the call to action appears).

No routing model section: the site has no guard, no sign-in and no redirect of its own. Every page is reachable by its address.

## 1. Reading the docs

Covers every content page. It starts at the home page or at any page a search engine links to, and it has no end state.

1. A page under `site/src/content/docs/` is served at the same path below `/claude-skills/`. The home page is `index.mdx`, the only page that uses the hero.
2. The sidebar is the list in the `sidebar` option of `site/astro.config.mjs`: Home, Getting Started, Skills Guide, a Guides group, a collapsed Workflows group with a collapsed group per phase (Intake, Discovery, Spec, Ticket) plus `common-ground` and the workflow definition schema, one collapsed group of skills per domain, each listed from its folder, and a Project group (README, Contributing, Changelog, Roadmap).
3. The header (`site/src/components/Header.astro`) adds search, a menu of the maintainer's other sites, a link to the repository with its star count (`site/src/components/SocialIcons.astro`), a "View as Markdown" link to the page's `index.html.md` mirror, the theme selector and the language selector.
4. Mermaid code blocks are redrawn as diagrams in the browser on each page load. The header loads `site/src/scripts/mermaid.ts`, which imports the bundled `mermaid` package only on a page that has a diagram.

```mermaid
flowchart TD
  Entry["/claude-skills/ (index.mdx)"] -->|"sidebar"| Start["/getting-started/"]
  Entry -->|"sidebar"| Guide["/skills-guide/"]
  Entry -->|"sidebar"| Guides["/guides/<name>/"]
  Entry -->|"sidebar"| Workflows["/workflows/<name>/"]
  Entry -->|"sidebar"| Skills["/skills/<domain>/<name>/"]
  Guides -->|"links in the page"| Workflows
```

## 2. Contacting the maintainer

Starts on any page that shows a call to action and ends with a message sent or the dialog closed.

1. `site/src/components/cta-text.ts::ctaFor` decides the placement from the page's path. Reference pages (readme, changelog, contributing, roadmap, privacy) get none. Workflow pages, Getting Started, skill pages, the Skills Guide and the guides get it near the top. Every other page gets it at the end.
2. Near the top means `site/src/middleware.ts::onRequest` inserts the block into the built HTML before the first second-level heading. At the end means `site/src/components/Footer.astro` renders it. The home page shows it in the hero (`site/src/components/Hero.astro`).
3. Pressing the button opens the page's one contact dialog. The dialog, the form and the post to Formspree belong to the handbook's `site-contact` piece. The button's `data-cta` value (`hero`, `page-end`, `footer` and so on) is sent with the message so the maintainer can see where it came from.
4. The footer's Contact link opens the same dialog on every page, including the pages with no call to action.

```mermaid
flowchart TD
  Page["any page"] --> Where{"ctaFor(path)"}
  Where -->|"intro"| Top["block before the first h2 (middleware)"]
  Where -->|"end"| End["block in the footer"]
  Where -->|"none"| Footer["footer Contact link only"]
  Top --> Dialog["contact dialog"]
  End --> Dialog
  Footer --> Dialog
  Dialog -->|"submit"| Sent["message posted to Formspree"]
  Dialog -->|"close"| Page
```

## Gotchas for implementers

- A page exists on the site only when the sync step copies it. A new file under `docs/` needs an entry in `site/scripts/sync-content.mjs`, and a sidebar entry in `site/astro.config.mjs` to be reachable by navigation.
- The call to action "near the top" is injected into HTML after rendering. A page with no second-level heading in its content is returned unchanged and shows none (`site/src/components/site-contact/cta-html.mjs`).
- The sidebar is written by hand. `scripts/tests/test_intake_user_flows.py::test_F010_guides_group_lists_each_link_once` checks the Guides group for duplicates, and nothing checks the other groups; `skill-linter` reports workflow pages missing from it as a warning only (`sidebar-links-workflows` in `pyproject.toml`).

## Accuracy audit

- 2026-11-28, at 45a3478. The sidebar groups and the duplicate entries were read from the `sidebar` option of `site/astro.config.mjs`. Each placement rule was checked against `site/src/components/cta-text.ts::ctaFor`, and the three places that render the call to action against `site/src/middleware.ts`, `site/src/components/Footer.astro` and `site/src/components/Hero.astro`. The site was not built or opened in a browser in this run, so the journeys are traced from code only. The dialog and form are handbook code and are described from their comments. Findings raised: F-010.
- 2026-12-03, at a5d98bc, after the merge with `main`. A partial pass: only the statements that the fixes for the intake findings changed were rewritten (the duplicate sidebar entries, removed in f0bd7ca), each checked against the code or test named. The rest of the doc was not re-verified, so `verified:` still names the earlier commit.
- 2026-12-18, at 87782b6, a rerun after `rubric docs-drift` reported the doc as edited outside the workflow since 45a3478. The commits since then that edited the doc (the intake add and v0.6.0's release) and the changes to `site/astro.config.mjs` and `site/src/components/Header.astro` were read, and each step was checked again against `site/astro.config.mjs`, `site/src/components/Header.astro`, `site/src/components/SocialIcons.astro`, `site/src/scripts/mermaid.ts`, `site/src/components/cta-text.ts::ctaFor`, `site/src/middleware.ts::onRequest` and `site/src/components/site-contact/cta-html.mjs`. Changed: the sidebar step, since the Workflows group nests one group per phase, the skills are one group per domain, and the Project group was missing; the header step, which left out the Markdown link and the language selector; and the Mermaid step, since the CDN script in `astro.config.mjs` gave way to the bundled `site/src/scripts/mermaid.ts` (the F-004 fix). The intro now points to the owner's `docs/workflow/intake-phase.md` for an intake run's journey, observe-then-judge included, rather than repeating it: that page covers it, and the doc's scope is the site's navigation. `sources:` gained the header and the Mermaid script. The call-to-action journey and the gotchas hold. The site was not built or opened in a browser, so the journeys are traced from code only. Observations recorded: none (this repository's intake predates observation files).
