# Floo MCP Server Setup

---

## Server Overview

Floo hosts the MCP server. There is nothing to install: clients connect over Streamable HTTP to

```
https://api.getfloo.com/mcp
```

**Capabilities:**

- 40 tools covering apps and deploys, managed Postgres, auth, scheduled jobs, file storage, secrets and environment variables, and logs
- OAuth sign-in, or an API key sent as `Authorization: Bearer <key>`
- Acts with the connected user's own Floo permissions; apps and data are scoped to their account

Full guide: https://getfloo.com/docs/guides/mcp

## Authentication

### API key (headless clients, CI, scripts)

1. Get a Floo API key from the user's Floo account.
2. Export it as an environment variable; never write it into a committed file:

```bash
export FLOO_KEY="<the user's Floo API key>"
```

3. Reference it from the client config so the secret stays in the environment:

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

### OAuth (interactive clients)

Omit the `Authorization` header. On first connect the client opens the Floo sign-in flow in the browser; the resulting token is stored by the client, not in the project.

## Troubleshooting

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| `401 Unauthorized` on connect | `FLOO_KEY` unset, expired, or the header was not expanded by the client | Re-export the key, restart the client, confirm the client supports `${VAR}` expansion in headers |
| Server connects but no Floo tools appear | Client cached an old server list, or connected to the wrong URL | Reconnect and list tools again; the URL is exactly `https://api.getfloo.com/mcp` |
| Tool call succeeds but the app state looks wrong | Connected as a different Floo account than expected | Check which account the key or OAuth session belongs to before making changes |
| Deploy or write tools missing | The credential is read-only or lacks the app's permissions | Use a key or sign-in with write access to that app |
