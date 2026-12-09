# Floo Platform Guide

---

Floo runs agents' web apps in production. Everything below is managed through the Floo MCP server (see `mcp-setup.md`) or the Floo API with the same credential.

## Apps and Deploys

- An app is a deployable web service with a live URL. Create it once through the MCP tools, then deploy new versions to the same app.
- A deploy is finished only when its status reads live. Always read the deploy status and logs after triggering one; a queued or building deploy is not a result.
- On a failed deploy, the logs name the failing step (install, build, start). Fix that cause and redeploy; do not retry the identical tree.

## Postgres

- Floo provides managed Postgres per app. Provision it only when the app stores relational data.
- The connection string is injected as an environment variable. App code reads it from the environment; it is never hard-coded or committed.
- Schema and query work inside the database follows normal Postgres practice (migrations, indexes, bounded queries).

## Auth

- Floo auth provides sign-in for the app's users, for both people and agents.
- The app checks the signed-in identity server-side; do not trust identity claims sent from the client without verification.

## Scheduled Jobs

- Cron jobs run on a schedule inside the app's environment, with access to the same env vars and Postgres.
- Keep jobs idempotent: a retried or overlapping run must not double-apply its effects.

## Storage

- File storage holds uploads and generated files that do not belong in Postgres or the deployable tree.
- Store the object reference (bucket and key) in Postgres; keep the file bytes in storage.

## Secrets and Environment Variables

- Secrets and per-environment config live in the app's env config on Floo, set through the MCP tools.
- Name every secret the app needs when reporting a deploy; never print its value.
- Changing an env var takes effect on the next deploy or restart; say which one the change needs.

## Logs

- Deploy logs explain build failures; runtime logs explain request errors. Read the relevant one for the symptom.
- Quote the specific log lines that support a diagnosis rather than summarizing from memory.

## Sandboxes

- For isolated code execution rather than a deployed app, Floo exposes sandboxes through its API and the `floo-sandbox` Python package on PyPI.
- Sandboxes are ephemeral: persist anything worth keeping to the app, Postgres or storage before the sandbox ends.
