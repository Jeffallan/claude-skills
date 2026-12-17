---
command: intake:document-analytics
verified: 607d679
sources: [site/astro.config.mjs]
related: [architecture/external-integrations.md, system-description.md]
---
# Analytics Events

The docs site loads Google Analytics 4 through the gtag script. That is the only analytics in the repository: the guard, the scripts and the plugin's Markdown send no telemetry. The site defines no events of its own, so this catalog is short.

**Sources of truth (read these if this doc and the code disagree):**
- `site/astro.config.mjs`: the two `head` entries that load and configure gtag
- there is no emit wrapper, no event definition and no identify call

> Crash and error telemetry, metrics and tracing are not present anywhere in the repository. The site's privacy page (`site/src/content/docs/privacy.md`, owner-written) tells visitors which services the site uses.

## Setup and enablement

`site/astro.config.mjs` adds two tags to the head of every page Starlight renders: the gtag library loaded from Google with `async`, and an inline script that creates `dataLayer`, defines `gtag` and calls `gtag('js', new Date())` and `gtag('config', '<measurement id>')`. The measurement id is hardcoded in that file.

- **Enabled when:** always. No environment check, consent check or sampling surrounds the tags, so a local `astro dev` session and a pull request preview send page views to the same property as the live site.
- **Wrapper API:** none. The global `gtag` function is the only interface.
- **Delivery:** the library loads asynchronously; a visitor who blocks it sees the site work as usual.
- **Param hygiene:** none applied in this repository.

## Event catalog

The site's code emits no named event. The single `config` call turns on what Google Analytics 4 collects by default for a web stream.

| Event | When it fires | Params | Call site(s) |
|---|---|---|---|
| `page_view` (sent by the library on `config`) | Each full page load | The library's defaults; none set here | `site/astro.config.mjs` (the inline `gtag('config', ...)` script) |

Zero events are defined in code and zero are emitted by name. Whether the property's enhanced measurement adds scroll, outbound-click or site-search events is set in the Google Analytics console and cannot be read from the repository.

## Identity, properties, and screen/page logging

| Wrapper | Purpose | Status |
|---|---|---|
| user id (`gtag('set', 'user_id', ...)` or `gtag('config', ..., { user_id })`) | Tie events to a person | no call site |
| user properties | Segment visitors | no call site |
| manual page or screen logging | Log navigation the library misses | no call site |

## Gotchas for implementers

- Starlight navigates with full page loads here, and the mermaid script also listens for `astro:page-load`. If client-side routing is ever turned on, the single `config` call would no longer count each page.
- The `data-cta` value on a contact button is sent with the contact message to Formspree. It is not an analytics event.
- Local and preview builds are counted with production traffic, because nothing switches the tags off.
- Adding a named event means adding the first call site; there is no definition file to extend.

## Accuracy audit

- 2026-11-28, at 607d679. `site/src/`, `site/astro.config.mjs`, `runtime/` and `scripts/` were searched for `gtag`, `dataLayer` and other analytics calls: the only hits are the two head entries in `site/astro.config.mjs`. The site was searched for a client router and has none, so each navigation is a full page load. The measurement id is not repeated here. What the Google Analytics property is configured to collect was not checked; it is not in the repository. Findings raised: none.
