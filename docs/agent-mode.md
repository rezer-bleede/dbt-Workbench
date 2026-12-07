# Agent mode

dbt-Workbench supports two modes side by side:

- **User mode** - the browser UI with JWT login and human confirmation of AI actions.
- **Agent mode** - API-key principals that can drive every capability without a human.

Agent mode does not change user mode. Human users keep the existing approval flow.

## Bootstrap without a human

Set an agent key in the environment (backend or `docker compose`):

```bash
AGENT_API_KEY=dbw_...            # required to enable seeding
AGENT_API_KEY_NAME=agent         # optional, default "agent"
AGENT_API_KEY_ROLE=developer    # viewer | developer | admin, default developer
AGENT_API_KEY_WORKSPACE_IDS=[1]  # optional JSON list, default: all active workspaces
```

Generate a key with:

```bash
python3 -c "import secrets; print('dbw_' + secrets.token_urlsafe(32))"
```

At startup the backend stores only the SHA-256 hash and (re)applies the configured
role and workspace scope. Remove the variable to stop managing the key. A revoked key
is never silently un-revoked. Rotate by revoking the old key through
`DELETE /auth/api-keys/{id}` and setting a new `AGENT_API_KEY`.

## Authentication

```bash
curl http://localhost:8080/models \
  -H "Authorization: Bearer $AGENT_API_KEY" \
  -H "X-Workspace-Id: 1"
```

`X-Workspace-Id` selects the workspace (or pass `?workspace_id=1`). The key's role
and workspace scope are enforced exactly like a user's RBAC.

Discover the instance contract at `GET /agent/capabilities` and the full API at
`/openapi.json` (Swagger UI at `/docs`).

## Autonomy policy

API-key principals follow the workspace autonomy policy:

| Policy | Behavior |
|---|---|
| `manual` | Nothing runs automatically; every AI action needs explicit confirmation |
| `auto_safe` (default) | Read-only SQL, `dbt test`, `dbt deps`, `docs generate` run automatically |
| `auto_all` | Any action allowed by the key's role runs automatically |

Set it per workspace with `PUT /ai/settings` (`{"agent_autonomy": "auto_safe"}`) or
change the default with `AI_AGENT_AUTONOMY`. Destructive SQL (`DROP`, `DELETE`,
`UPDATE`, `INSERT`, `ALTER`, ...) is always classified `high`.

The policy is enforced in both the chat orchestrator and
`POST /ai/actions/{proposal_id}/confirm`, so an agent cannot bypass it by calling the
confirm endpoint directly. Human users are not subject to the policy.

## MCP

The MCP server proxies the REST API and inherits the key's RBAC and workspace scope.

### stdio (local clients)

```json
{
  "mcpServers": {
    "dbt-workbench": {
      "command": "python3",
      "args": ["-m", "app.mcp_server", "--api-url", "http://localhost:8080"],
      "env": {
        "PYTHONPATH": "/absolute/path/to/dbt-Workbench/backend",
        "DBT_WORKBENCH_API_KEY": "dbw_...",
        "DBT_WORKBENCH_WORKSPACE_ID": "1"
      }
    }
  }
}
```

### HTTP (remote agents)

`docker compose` runs an MCP sidecar on `http://127.0.0.1:8095/mcp`
(streamable HTTP). Run it manually with:

```bash
python -m app.mcp_server --transport http --host 127.0.0.1 --port 8095 \
  --api-url http://localhost:8080 --api-key "$AGENT_API_KEY"
```

`--transport sse` is also supported. The HTTP transport holds the configured API
key, so keep it bound to localhost or put it behind your own authentication.

Tools cover workspace/project discovery, lineage, catalog search, artifacts, models,
run history/status/logs/cancel, schedules, SQL, dbt commands, plugins, profiles, and
`api_request` - a generic passthrough for any REST endpoint
(`method`, `path`, `query`, `body`). `api_request` only accepts relative paths, so it
cannot proxy to another host.

## Agentic copilot

When the copilot uses a direct LLM provider (OpenAI or DeepRelay) and the workspace
has enabled MCP servers, the copilot gets those tools for the duration of a chat:

1. The model requests a tool call.
2. Read-only tools execute immediately.
3. Mutating tools are executed only when the principal is an agent and the autonomy
   policy allows the risk. Otherwise the call becomes a pending proposal (for
   `run_sql`/`run_dbt`) or is blocked with an explanation.
4. Results are fed back to the model, up to 8 steps. Every call is recorded in
   `ai_tool_traces`.

## Run-then-poll

```bash
curl -X POST http://localhost:8080/execution/runs \
  -H "Authorization: Bearer $AGENT_API_KEY" -H "X-Workspace-Id: 1" \
  -H "Content-Type: application/json" \
  -d '{"command": "run", "parameters": {"select": "stg_orders"}}'

curl http://localhost:8080/execution/runs/<run_id> \
  -H "Authorization: Bearer $AGENT_API_KEY" -H "X-Workspace-Id: 1"

curl http://localhost:8080/execution/runs/<run_id>/logs \
  -H "Authorization: Bearer $AGENT_API_KEY" -H "X-Workspace-Id: 1"
```

Run creation is not idempotent yet: before retrying a timed-out request, list
`GET /execution/runs` and reuse the existing run id instead of starting a second run.

## Errors

All HTTP errors use one envelope while keeping the original `detail`:

```json
{"error": "workspace_not_selected", "message": "No active workspace selected.", "detail": "..."}
```

Validation errors return `422` with `error: "validation_error"` and the field errors in
`detail`.
