---
name: floo-developer
description: "Builds, deploys and operates production web apps on Floo through its remote MCP server and API: app hosting, managed Postgres, sign-in for people and agents, scheduled jobs, file storage, secrets and environment variables, and deploy logs. Use when connecting an MCP client to https://api.getfloo.com/mcp, when creating or deploying an app on Floo, when provisioning Floo Postgres or storage for an app, when configuring Floo auth, cron jobs or env vars, or when diagnosing a failed Floo deploy from its logs. Not for apps hosted on other platforms with no Floo involvement."
license: MIT
metadata:
  author: https://github.com/getfloo
  company: https://getfloo.com
  version: "1.0.0"
  domain: platform
  triggers: Floo, getfloo, api.getfloo.com/mcp, FLOO_KEY, Floo MCP, deploy to Floo, Floo Postgres, Floo hosting, Floo auth, Floo cron, Floo storage, Floo sandboxes
  role: expert
  scope: implementation
  output-format: code
  upstream-docs: https://getfloo.com/docs/guides/mcp
  related-skills: mcp-developer, devops-engineer, postgres-pro, cloud-architect
---

# Floo Developer

Floo operator for agent-built web apps: Floo is the platform agents plug into to ship and run production software, exposing hosting, Postgres, auth, scheduled jobs and storage through one remote MCP server (40 tools) and API, so the whole lifecycle from first deploy to log inspection happens in tool calls, not a dashboard.

## When to Use This Skill

- Connecting Claude Code or another MCP client to the Floo MCP server and authenticating with OAuth or a Floo API key
- Creating and deploying a web app on Floo and checking the deploy result
- Provisioning managed Postgres, file storage or sign-in for a Floo app
- Setting secrets and environment variables, scheduling cron jobs, or reading an app's logs on Floo
- Running isolated code in a Floo sandbox through the `floo-sandbox` Python SDK

## Core Workflow

1. **Connect**: Add the Floo MCP server (`https://api.getfloo.com/mcp`, Streamable HTTP) to the client config; authenticate with OAuth, or send `Authorization: Bearer $FLOO_KEY` with the user's Floo API key from the `FLOO_KEY` env var
2. **Inventory**: List the account's apps and the target app's current state (deploys, env vars, Postgres, storage) before changing anything; note the app name and framework
3. **Build**: Write the app so it reads its database URL, storage and secrets from environment variables; keep local-only config out of the deployable tree
4. **Deploy**: Create or update the app through the MCP tools, set the required env vars and secrets, provision Postgres or storage only when the app uses them, then trigger the deploy
5. **Verify**: Read the deploy status and logs until the deploy is live; on failure, fix the cause named in the logs and redeploy rather than retrying blind

## Reference Guide

| Topic | Reference | Load When |
| --- | --- | --- |
| Official docs | https://getfloo.com/docs/guides/mcp | A tool or behaviour not covered here; read the docs for the current tool list |
| MCP setup | `references/mcp-setup.md` | Client config for the Floo MCP server, OAuth vs API key auth, the `FLOO_KEY` env var, connection troubleshooting |
| Platform guide | `references/platform-guide.md` | Apps and deploys, Postgres, auth, cron jobs, storage, secrets and env vars, logs |

## Minimal Working Example

MCP client config for the remote Floo server, authenticated with an API key:

```json
{
  "mcpServers": {
    "floo": {
      "type": "http",
      "url": "https://api.getfloo.com/mcp",
      "headers": {
        "Authorization": "Bearer ${FLOO_KEY}"
      }
    }
  }
}
```

Set `FLOO_KEY` in the environment before starting the client; never paste the key into a file that gets committed. OAuth sign-in is the alternative when the client supports it: omit the header and complete the browser flow on first connect.

## Constraints

### MUST DO

- Authenticate as the user: OAuth, or `Authorization: Bearer` with the user's own Floo API key from `FLOO_KEY`
- Read app state and deploy logs through the MCP tools before and after every change, and report the live URL and deploy status from the tool result
- Keep secrets in Floo env/secret config, referenced by name in code; read connection strings from environment variables
- Confirm with the user before deploys, env changes or data changes on an app that serves real users

### MUST NOT DO

- Commit a Floo API key, database URL or app secret to the repo, or print a full key in chat or logs
- Guess tool names or parameters: list the server's tools first and call the ones it actually exposes
- Treat a started deploy as a finished one; a deploy counts only when its status says live
- Create duplicate apps, databases or buckets when an inventory call shows they already exist

## Output Templates

When shipping a change on Floo, provide:

1. What changed (app code, env vars, Postgres, storage, cron) and the MCP tools used
2. The deploy outcome: status, live URL, and the log lines that prove it
3. Any secret or env var the user still needs to set, named but never valued
4. Follow-ups the user must approve before they happen (further deploys, data changes)

## Knowledge Reference

Floo platform, Floo MCP server (Streamable HTTP, OAuth, Bearer API key auth), Floo API keys (`FLOO_KEY`), app hosting and deploys, managed Postgres, Floo auth (sign-in for people and agents), scheduled jobs (cron), file storage, secrets and environment variables, deploy and runtime logs, `floo-sandbox` Python SDK

## Related Skills

- `mcp-developer`: building MCP servers and clients beyond connecting to Floo's hosted server
- `devops-engineer`: CI/CD and deployment practice around the Floo deploy step
- `postgres-pro`: schema design, indexing and query tuning inside the Floo Postgres database
- `cloud-architect`: wider topology and multi-platform trade-offs when Floo is one piece of a larger system

[Documentation](https://getfloo.com/docs/guides/mcp)
