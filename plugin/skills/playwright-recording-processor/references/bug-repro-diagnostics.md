# Bug Repro Diagnostics Reference

Diagnostic injection patterns for converting codegen recordings into bug reproduction tests with runtime environment capture, telemetry listeners, and failure state snapshots.

## When to Use Bug Repro Flow

Use the bug reproduction flow when:
- A user reports that an interaction fails, freezes, or produces an unexpected error.
- The goal is an automated, reproducible test that fails while the bug is active and passes once resolved.
- You need deep runtime diagnostics (console logs, unhandled page errors, HTTP 4xx/5xx responses, failed network requests, and DOM element snapshots) captured at the point of failure.

## Core Principles

1. **Assert the Expected Behavior**: A bug reproduction test must contain an assertion that verifies the intended behavior (e.g., download event, alert visibility, navigation). Without an assertion, an interaction that silently fails will falsely pass.
2. **Attach Diagnostics in `finally`**: Test failures or timeouts terminate the test body immediately. Attaching `diagnostic-report` inside a `finally` block guarantees telemetry is preserved and attached to `test.info()` regardless of whether the test passes, fails, or times out.
3. **Unified Attachment Structure**: All diagnostics are attached under the canonical name `diagnostic-report`.

---

## 6-Step Diagnostic Injection Workflow

### Step 1: Add Comment Header
Record metadata linking the test to the original bug report and raw recording:

```typescript
/**
 * BUG REPRODUCTION TEST
 * Reported: 2024-03-15
 * Symptom: Download button click triggers no response after selecting date range
 * Expected: CSV download starts
 * Actual: Button click triggers no response, timeout on download event
 * Source recording: recordings/raw-session-20240315.spec.ts (lines 14-28)
 */
```

### Step 2: Set Up Environment Telemetry
Capture browser metadata before user interactions start:

```typescript
const browserName = page.context().browser()?.browserType().name();
const viewport = page.viewportSize();
const userAgent = await page.evaluate(() => navigator.userAgent);
```

### Step 3: Listen for Console & Page Errors
Capture console errors and uncaught browser exceptions:

```typescript
const consoleErrors: string[] = [];
page.on('console', msg => {
  if (msg.type() === 'error') consoleErrors.push(msg.text());
});

const pageErrors: string[] = [];
page.on('pageerror', err => pageErrors.push(err.message));
```

### Step 4: Track Network Failures & HTTP Errors
Capture failed requests (CORS, network drop, timeout) and 4xx/5xx responses:

```typescript
const failedRequests: { method: string; url: string; error: string }[] = [];
page.on('requestfailed', req => {
  failedRequests.push({
    method: req.method(),
    url: req.url(),
    error: req.failure()?.errorText ?? 'unknown',
  });
});

const badResponses: { status: number; url: string }[] = [];
page.on('response', res => {
  if (res.status() >= 400) {
    badResponses.push({ status: res.status(), url: res.url() });
  }
});
```

### Step 5: Capture Element State Snapshot
Immediately before executing the action reported as failing, evaluate the element's DOM state:

```typescript
let elementSnapshot: Record<string, unknown> | null = null;
const targetButton = page.getByRole('button', { name: 'Download' });

elementSnapshot = await targetButton.evaluate(el => ({
  disabled: (el as HTMLButtonElement).disabled,
  visible: (el as HTMLElement).offsetParent !== null,
  text: el.textContent?.trim(),
  classes: el.className,
  ariaLabel: el.getAttribute('aria-label'),
  boundingBox: el.getBoundingClientRect().toJSON(),
}));
```

### Step 6: Assert Expected Outcome & Attach in `finally`
Execute the action, assert the expected outcome, and attach the report in `finally`:

```typescript
try {
  const downloadPromise = page.waitForEvent('download', { timeout: 5000 });
  await targetButton.click();
  const download = await downloadPromise;
  expect(download.suggestedFilename()).toMatch(/\.csv$/);
} finally {
  await test.info().attach('diagnostic-report', {
    body: JSON.stringify({
      browser: browserName,
      viewport,
      userAgent,
      consoleErrors,
      pageErrors,
      failedRequests,
      badResponses,
      elementSnapshot,
      timestamp: new Date().toISOString(),
    }, null, 2),
    contentType: 'application/json',
  });
}
```

#### Failure Screenshot Capture
Do not call `page.screenshot()` inside the test body's `finally` block. During test execution `test.info().status` is not yet set, and on test-level timeouts the page context is already closed.

Instead, capture failure screenshots via `test.afterEach` hook (or by configuring `use: { screenshot: 'only-on-failure' }` in `playwright.config.ts`):

```typescript
test.afterEach(async ({ authenticatedPage: page }, testInfo) => {
  if (testInfo.status !== testInfo.expectedStatus) {
    await testInfo.attach('screenshot-on-failure', {
      body: await page.screenshot(),
      contentType: 'image/png',
    });
  }
});
```

---

## Complete Example: Bug Reproduction Spec

**Scenario:** A user recorded a flow where selecting a date range and clicking "Download" fails to start the CSV export.

**Generated Test (`integration/invoice-export-bug.spec.ts`):**

```typescript
// The spec is in integration/ and the fixture file is e2e/fixtures.ts
import { test, expect } from '../e2e/fixtures';

/**
 * BUG REPRODUCTION TEST
 * Reported: 2024-03-15
 * Symptom: Download button click triggers no response after selecting date range
 * Expected: CSV download starts
 * Actual: Button click triggers no response, timeout on download event
 * Source recording: recordings/raw-session-20240315.spec.ts (lines 14-28)
 */
// Attach failure screenshot if test fails
test.afterEach(async ({ authenticatedPage: page }, testInfo) => {
  if (testInfo.status !== testInfo.expectedStatus) {
    await testInfo.attach('screenshot-on-failure', {
      body: await page.screenshot(),
      contentType: 'image/png',
    });
  }
});

test('invoice-export-bug-repro @bug-repro', async ({ authenticatedPage: page }) => {
  // Step 2 & 3: Environment telemetry & console listeners
  const browserName = page.context().browser()?.browserType().name();
  const viewport = page.viewportSize();
  const userAgent = await page.evaluate(() => navigator.userAgent);

  const consoleErrors: string[] = [];
  page.on('console', msg => {
    if (msg.type() === 'error') consoleErrors.push(msg.text());
  });

  const pageErrors: string[] = [];
  page.on('pageerror', err => pageErrors.push(err.message));

  // Step 4: Network failure tracking
  const failedRequests: { method: string; url: string; error: string }[] = [];
  page.on('requestfailed', req => {
    failedRequests.push({
      method: req.method(),
      url: req.url(),
      error: req.failure()?.errorText ?? 'unknown',
    });
  });

  const badResponses: { status: number; url: string }[] = [];
  page.on('response', res => {
    if (res.status() >= 400) {
      badResponses.push({ status: res.status(), url: res.url() });
    }
  });

  let elementSnapshot: Record<string, unknown> | null = null;

  try {
    // Trimmed user actions (assumes baseURL configured)
    await page.goto('/invoices/export');
    await page.getByLabel('Date Range').fill('last-30-days');
    await page.getByLabel('Format').selectOption('CSV');

    // Step 5: Element state snapshot immediately before the failing action
    const downloadBtn = page.getByRole('button', { name: 'Download' });
    elementSnapshot = await downloadBtn.evaluate(el => ({
      disabled: (el as HTMLButtonElement).disabled,
      visible: (el as HTMLElement).offsetParent !== null,
      text: el.textContent?.trim(),
      classes: el.className,
      ariaLabel: el.getAttribute('aria-label'),
      boundingBox: el.getBoundingClientRect().toJSON(),
    }));

    // Step 6: Assert expected outcome (fails if bug is present)
    const downloadPromise = page.waitForEvent('download', { timeout: 5000 });
    await downloadBtn.click();
    const download = await downloadPromise;
    expect(download.suggestedFilename()).toMatch(/\.csv$/);
  } finally {
    // Attach canonical diagnostic report in finally so failures/timeouts keep telemetry
    await test.info().attach('diagnostic-report', {
      body: JSON.stringify({
        browser: browserName,
        viewport,
        userAgent,
        consoleErrors,
        pageErrors,
        failedRequests,
        badResponses,
        elementSnapshot,
        timestamp: new Date().toISOString(),
      }, null, 2),
      contentType: 'application/json',
    });
  }
});
```

---

## Quick Reference: Diagnostic Capture APIs

| Data Point | Capture Mechanism | Notes |
|------------|-------------------|-------|
| Console errors | `page.on('console', ...)` | Filter `msg.type() === 'error'` |
| Uncaught exceptions | `page.on('pageerror', ...)` | Captures unhandled script exceptions |
| Failed requests | `page.on('requestfailed', ...)` | Network drops, CORS, connection refused |
| Bad HTTP responses | `page.on('response', ...)` | Filter `res.status() >= 400` |
| Pre-action DOM state | `locator.evaluate(...)` | Checks disabled, visible, boundingBox, classes |
| Screenshot on failure | `test.afterEach` hook or config | Use `test.afterEach` or `use: { screenshot: 'only-on-failure' }` |
| Browser metadata | `browser().browserType().name()` | Context level browser info |
| Viewport geometry | `page.viewportSize()` | Dimensions at session start |
| Full User Agent | `page.evaluate(() => navigator.userAgent)` | Runtime UA string |
