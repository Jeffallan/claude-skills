# Trim Recording Reference

Trims raw Playwright codegen output to an exact marker URL entry point, removing pre-feature navigation noise (login forms, dashboard clicks, sidebar traversal).

## Why Trim?

`npx playwright codegen` captures everything from the moment the browser opens. Running raw recordings as tests creates:
- **Fragile tests** that break when unrelated UI changes (e.g. login form redesigns)
- **Slow tests** that repeat authentication flows already handled by custom fixtures
- **Noisy tests** that obscure the actual feature coverage

Trimming isolates feature-specific actions starting from the exact entry point.

## Marker URL Path Convention

A marker URL is the URL path where the feature under test begins. Examples:
- `/reports/export` — export feature page
- `/settings/billing` — billing settings
- `/invoices/new` — invoice creation flow

### Path Matching vs. Substring Matching

The trimmer matches the URL **pathname exactly**, not via substring matching.
For example, if your marker URL is `/reports/export`:
- A recording navigating to `/reports/export-history` first will **not** match.
- Only the navigation targeting `/reports/export` triggers the trim point.

Assume `baseURL` is configured in `playwright.config.ts`. The trimmer normalizes matching absolute URLs (`https://app.example.com/reports/export`) to relative paths (`/reports/export`).

## Trimming Methods

You can trim recordings using either the automated script or direct manual steps.

### Method A: Automated Script (`scripts/trim-recording.ts`)

#### Setup

Save the script below to `scripts/trim-recording.ts` in your project repository:

```bash
# Run with tsx
npx tsx scripts/trim-recording.ts <input> <marker-url> <output> [fixture-name] [fixture-import-path] [tag]
```

**Arguments:**
- `input` — Path to raw codegen recording (`.spec.ts`)
- `marker-url` — URL pathname to trim to (e.g. `/reports/export` or `/reports/export?tab=1`)
- `output` — Path for trimmed output file (e.g. `e2e/report-export.spec.ts`)
- `fixture-name` — Custom fixture name (default: `authenticatedPage`)
- `fixture-import-path` — Import path for project fixtures, relative to the output file (default: `./fixtures`, which fits a spec in `e2e/`; for a spec in `integration/`, pass the path from that folder to `e2e/fixtures.ts`)
- `tag` — Test tag to append (default: `@happy-path`, pass `@bug-repro` for bug reproductions)

#### `trim-recording.ts` Implementation

```typescript
/**
 * scripts/trim-recording.ts
 * Trims a raw Playwright codegen recording to an exact marker URL pathname.
 */
import * as fs from 'fs';
import * as path from 'path';

const [
  inputFile,
  markerUrl,
  outputFile,
  fixtureName = 'authenticatedPage',
  fixturePath = './fixtures',
  testTag = '@happy-path',
] = process.argv.slice(2);

if (!inputFile || !markerUrl || !outputFile) {
  console.error('Usage: npx tsx scripts/trim-recording.ts <input> <markerUrl> <output> [fixtureName] [fixturePath] [tag]');
  console.error('');
  console.error('  input        Path to raw codegen recording (.spec.ts)');
  console.error('  markerUrl    Exact pathname to trim to, e.g. /reports/export');
  console.error('  output       Path for trimmed output file');
  console.error('  fixtureName  Custom fixture name (default: authenticatedPage)');
  console.error('  fixturePath  Import path for fixtures (default: ./fixtures)');
  console.error('  tag          Test tag (default: @happy-path)');
  process.exit(1);
}

if (!fs.existsSync(inputFile)) {
  console.error(`Input file not found: ${inputFile}`);
  process.exit(1);
}

const raw = fs.readFileSync(inputFile, 'utf-8');
const lines = raw.trimEnd().split('\n');

function extractGotoUrl(line: string): string | null {
  const match = line.match(/page\.goto\(\s*['"`]([^'"`]+)['"`]/);
  return match ? match[1] : null;
}

function parseUrlComponents(rawUrl: string): { pathname: string; search: string; hash: string } {
  try {
    const parsed = new URL(rawUrl, 'http://localhost');
    const pathname = parsed.pathname.replace(/\/+$/, '') || '/';
    return { pathname, search: parsed.search, hash: parsed.hash };
  } catch {
    const [pathAndSearch, hash = ''] = rawUrl.split('#');
    const [rawPath, search = ''] = pathAndSearch.split('?');
    const pathname = rawPath.replace(/\/+$/, '') || '/';
    return {
      pathname,
      search: search ? `?${search}` : '',
      hash: hash ? `#${hash}` : '',
    };
  }
}

const target = parseUrlComponents(markerUrl);

// Find line where pathname (and query string if provided) matches target
const markerIndex = lines.findIndex(line => {
  const url = extractGotoUrl(line);
  if (!url) return false;
  const recorded = parseUrlComponents(url);
  if (target.search) {
    return recorded.pathname === target.pathname && recorded.search === target.search;
  }
  return recorded.pathname === target.pathname;
});

if (markerIndex === -1) {
  console.error(`Marker URL "${markerUrl}" not found in any page.goto() call.`);
  console.error('');
  console.error('URLs found in recording:');
  lines
    .map(extractGotoUrl)
    .filter((u): u is string => u !== null)
    .forEach(u => {
      const p = parseUrlComponents(u);
      console.error(`  - ${u} (pathname: ${p.pathname}${p.search})`);
    });
  process.exit(1);
}

// Normalize matching goto call to relative URL preserving query and hash
const markerLine = lines[markerIndex];
const rawMarkerUrl = extractGotoUrl(markerLine);
let normalizedMarkerLine = markerLine;
if (rawMarkerUrl) {
  const recorded = parseUrlComponents(rawMarkerUrl);
  const relativeTarget = recorded.pathname + recorded.search + recorded.hash;
  normalizedMarkerLine = markerLine.replace(rawMarkerUrl, relativeTarget);
}

const body = [normalizedMarkerLine, ...lines.slice(markerIndex + 1)];

// Strip empty lines and closing braces at end of raw recording
while (body.length > 0 && (body[body.length - 1].trim() === '' || body[body.length - 1].trim().match(/^}\);?$/))) {
  body.pop();
}

const testName = path.basename(outputFile, '.spec.ts')
  .replace(/-/g, ' ')
  .replace(/\b\w/g, c => c.toUpperCase());

const output = [
  `import { test, expect } from '${fixturePath}';`,
  '',
  `// Source recording: ${inputFile} (lines ${markerIndex + 1}-${lines.length - 1})`,
  `test('${testName} ${testTag}', async ({ ${fixtureName}: page }) => {`,
  body.join('\n'),
  `});`,
].join('\n').trimEnd();

const outputDir = path.dirname(outputFile);
if (!fs.existsSync(outputDir)) {
  fs.mkdirSync(outputDir, { recursive: true });
}

fs.writeFileSync(outputFile, output + '\n');

console.log('Recording trimmed successfully:');
console.log(`  Input:         ${inputFile}`);
console.log(`  Output:        ${outputFile}`);
console.log(`  Marker URL:    ${markerUrl} (line ${markerIndex + 1})`);
console.log(`  Fixture:       { ${fixtureName}: page } from '${fixturePath}'`);
console.log(`  Lines removed: ${markerIndex} (pre-feature setup)`);
console.log(`  Lines kept:    ${body.length}`);
console.log('');
console.log('Next steps:');
console.log('  1. Review assertions at key checkpoints (see references/assertion-patterns.md)');
console.log('  2. Harden brittle or positional locators with semantic getByRole / getByLabel');
console.log('  3. Parameterize dynamic test data');
console.log('  4. Remove any page.waitForTimeout() calls (replace with web-first assertions or waitForURL)');
console.log('  5. Tag with @happy-path or @bug-repro');
```

---

### Method B: Manual Trimming Steps

When executing without a TypeScript runner:
1. Open the raw `.spec.ts` recording.
2. Locate the first `await page.goto(...)` where the URL pathname equals your marker URL (e.g. `/reports/export`). Ignore partial prefix matches such as `/reports/export-history`.
3. Delete all lines before that `page.goto(...)` navigation.
4. Replace the imports with your project fixture import (e.g. `import { test, expect } from './fixtures';`).
5. Update the test signature to accept your auth fixture (e.g. `async ({ authenticatedPage: page }) => {`).
6. Normalize the initial `goto` call to a relative path assuming `baseURL` is set.
7. Add a source recording comment above the test: `// Source recording: recordings/<name>.spec.ts (lines X-Y)`.

---

### Project Fixtures Setup (`e2e/fixtures.ts`)

Generated tests import `{ test, expect }` from one fixture file, `e2e/fixtures.ts`. The import path is relative to the spec: `./fixtures` from a spec in `e2e/`, and one folder up and into `e2e/` from a spec in `integration/` (the Complete Example in `references/bug-repro-diagnostics.md` shows that import). The fixture provides `authenticatedPage` with pre-configured session credentials:

```typescript
import { test as base, expect, Page } from '@playwright/test';

// Extend base test with custom project fixtures
export const test = base.extend<{ authenticatedPage: Page }>({
  authenticatedPage: async ({ page }, use) => {
    // Apply session cookies, load storageState, or perform pre-feature login
    await page.goto('/login');
    // ... apply session auth state
    await use(page);
  },
});

export { expect };
```

If your project uses a different fixture name (e.g. `userPage`) or keeps the fixture file elsewhere, pass the name and the path as arguments to `trim-recording.ts` or adjust the imports during manual trimming.

---

## Before & After Examples

### Example 1: Avoiding Substring False Positives

**Raw Recording (`recordings/raw-session.spec.ts`):**
```typescript
import { test, expect } from '@playwright/test';

test('test', async ({ page }) => {
  await page.goto('https://app.example.com/login');
  await page.getByLabel('Email').fill('admin@example.com');
  await page.getByRole('button', { name: 'Log in' }).click();
  // Navigates to history first (must NOT trigger trim for /reports/export)
  await page.goto('https://app.example.com/reports/export-history');
  await page.getByRole('link', { name: 'New Export' }).click();
  // Target entry point (line 11)
  await page.goto('https://app.example.com/reports/export');
  await page.getByLabel('Date Range').fill('Q1-2024');
  await page.getByRole('button', { name: 'Generate' }).click();
});
```

**Trimmed Output (`e2e/report-export.spec.ts`):**
```typescript
import { test, expect } from './fixtures';

// Source recording: recordings/raw-session.spec.ts (lines 11-13)
test('Report Export @happy-path', async ({ authenticatedPage: page }) => {
  await page.goto('/reports/export');
  await page.getByLabel('Date Range').fill('Q1-2024');
  await page.getByRole('button', { name: 'Generate' }).click();
});
```

*Result:* The pre-feature navigation (lines 3–10, including `/login` and `/reports/export-history`) is cleanly discarded. Only the true `/reports/export` flow (lines 11–13) remains.
