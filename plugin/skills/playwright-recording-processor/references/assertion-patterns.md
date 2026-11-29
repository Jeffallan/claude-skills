# Assertion Patterns Reference

Common `expect()` patterns by UI element type. Use during the optimization pass to inject meaningful assertions into trimmed codegen recordings.

## URL & Navigation

```typescript
// Exact path navigation (assumes baseURL configured in playwright.config.ts)
await expect(page).toHaveURL('/dashboard');

// Regex for dynamic parameters or IDs
await expect(page).toHaveURL(/\/invoices\/\d+/);

// Ensure not unexpectedly redirected to login
await expect(page).not.toHaveURL('/login');
```

## Visibility & Presence

```typescript
// Feedback and alerts
await expect(page.getByText('Submission successful')).toBeVisible();
await expect(page.getByRole('alert')).toBeVisible();

// Loading states
await expect(page.getByTestId('loading-spinner')).toBeHidden();

// Modals and dialogs
await expect(page.getByRole('dialog')).not.toBeVisible();
```

## Form Controls & Interactive State

```typescript
// Form field values
await expect(page.getByLabel('Email')).toHaveValue('user@example.com');

// Checkbox selection
await expect(page.getByRole('checkbox', { name: 'Remember me' })).toBeChecked();

// Button enabled / disabled state
await expect(page.getByRole('button', { name: 'Submit' })).toBeDisabled();
await expect(page.getByRole('button', { name: 'Submit' })).toBeEnabled();
```

## Text Content & Headings

```typescript
// Exact heading text
await expect(page.getByRole('heading', { level: 1 })).toHaveText('Invoice Export');

// Status messages
await expect(page.getByRole('status')).toContainText('3 items selected');

// Table content
await expect(page.locator('table')).toContainText('Q1 2024');
```

## Lists, Tables & Counts

```typescript
// List items
await expect(page.getByRole('listitem')).toHaveCount(5);

// Table rows (header + data rows)
await expect(page.locator('tr')).toHaveCount(11);

// Specific table cell in a named row
const row = page.getByRole('row', { name: /Invoice #1042/ });
await expect(row.getByRole('cell', { name: 'Paid' })).toBeVisible();
```

## Downloads & File Exports

```typescript
// Await download event in parallel with the trigger click
const downloadPromise = page.waitForEvent('download');
await page.getByRole('button', { name: 'Download' }).click();
const download = await downloadPromise;

// Verify file extension or pattern
expect(download.suggestedFilename()).toMatch(/\.csv$/);
```

## Transient Notifications & Toasts

```typescript
// Toasts disappear quickly; assert immediately after the action
const toast = page.getByRole('status');
await expect(toast).toBeVisible();
await expect(toast).toContainText('Changes saved');
```

---

## Locator Priority Hierarchy

When replacing recorded CSS or positional selectors, apply this priority order:

1. `page.getByRole('button', { name: '...' })` — Most semantic and resilient; matches accessibility tree.
2. `page.getByLabel('...')` — Ideal for labeled form controls (`input`, `textarea`, `select`).
3. `page.getByPlaceholder('...')` — Fallback for inputs lacking explicit `<label>` tags.
4. `page.getByText('...')` — For static text, badges, and read-only paragraphs.
5. `page.getByTestId('...')` — When custom `data-testid` attributes exist on complex components.
6. `page.locator('...')` — Last resort. Avoid `nth-child`, fragile tag chains, or CSS class selectors.

---

## Bug Repro: State Capture Snippets

In bug reproduction flows, combine pre-action element snapshots with post-action telemetry attached in a `finally` block:

### Pre-Action Element State

```typescript
const elementSnapshot = await page.getByRole('button', { name: 'Download' }).evaluate(el => ({
  disabled: (el as HTMLButtonElement).disabled,
  visible: (el as HTMLElement).offsetParent !== null,
  text: el.textContent?.trim(),
  classes: el.className,
  ariaLabel: el.getAttribute('aria-label'),
  boundingBox: el.getBoundingClientRect().toJSON(),
}));
```

### Telemetry Listeners

```typescript
const consoleErrors: string[] = [];
page.on('console', m => { if (m.type() === 'error') consoleErrors.push(m.text()); });

const failedRequests: { method: string; url: string; error: string }[] = [];
page.on('requestfailed', r => {
  failedRequests.push({ method: r.method(), url: r.url(), error: r.failure()?.errorText ?? 'unknown' });
});
```

### Attaching `diagnostic-report` in `finally`

```typescript
try {
  // Action and expected behavior assertion
  const downloadPromise = page.waitForEvent('download', { timeout: 5000 });
  await page.getByRole('button', { name: 'Download' }).click();
  await downloadPromise;
} finally {
  await test.info().attach('diagnostic-report', {
    body: JSON.stringify({
      consoleErrors,
      failedRequests,
      elementSnapshot,
      timestamp: new Date().toISOString(),
    }, null, 2),
    contentType: 'application/json',
  });
}
```
