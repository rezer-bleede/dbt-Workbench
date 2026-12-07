<img src="assets/brand.svg" width="340" height="90" alt="dbt-Workbench">

# dbt-Workbench: Self-Hosted dbt UI & Control Plane

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![CI](https://github.com/rezer-bleede/dbt-Workbench/actions/workflows/ci.yml/badge.svg)](https://github.com/rezer-bleede/dbt-Workbench/actions/workflows/ci.yml)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)](docker-compose.yml)

[**Live demo**](https://rezer-bleede.github.io/dbt-Workbench/app/?utm_source=readme&utm_medium=organic&utm_campaign=repo_readme) ·
[**Documentation**](https://rezer-bleede.github.io/dbt-Workbench/?utm_source=readme&utm_medium=organic&utm_campaign=repo_readme) ·
[**Docker quickstart**](#try-it-in-about-a-minute) ·
[**Star on GitHub**](https://github.com/rezer-bleede/dbt-Workbench/stargazers)

dbt-Workbench is an open source, self-hosted dbt UI and control plane for lineage
visualization, run orchestration, catalog and docs workflows, SQL exploration, and
workspace management. Deploy it locally, on-prem, or air-gapped with Docker.

## Contents

- [What is dbt-Workbench?](#what-is-dbt-workbench)
- [Try it in about a minute](#try-it-in-about-a-minute)
- [Features](#features)
- [Programmatic access (REST and MCP)](#programmatic-access-rest-and-mcp)
- [How it compares](#how-it-compares)
- [Who it is for](#who-it-is-for)
- [FAQ](#faq)
- [Documentation](#documentation)
- [Local development](#local-development)
- [Contributing](#contributing)

## What is dbt-Workbench?

dbt-Workbench is a self-hosted dbt UI and control plane - an open source
alternative to dbt Cloud for teams that want to keep their dbt project, artifacts,
and data inside their own infrastructure. It reads your dbt artifacts and turns
them into an operational workspace: interactive lineage, run history and logs, a
searchable catalog, docs previews, a SQL workspace, cron scheduling, RBAC, and an
API/MCP surface for automation.

- **See the whole project** - [model and column lineage](https://rezer-bleede.github.io/dbt-Workbench/docs/lineage-overview/), impact analysis, and grouping controls.
- **Operate it** - [run orchestration](https://rezer-bleede.github.io/dbt-Workbench/docs/run-orchestration/), streaming logs, a [cron scheduler](https://rezer-bleede.github.io/dbt-Workbench/docs/scheduler/), and run history.
- **Explore it** - [catalog search](https://rezer-bleede.github.io/dbt-Workbench/docs/catalog/), [dbt docs previews](https://rezer-bleede.github.io/dbt-Workbench/docs/docs-viewer/), and a [SQL workspace](https://rezer-bleede.github.io/dbt-Workbench/docs/sql-workspace/).
- **Automate it** - REST API, MCP server, and an [agent mode](docs/agent-mode.md) for headless AI automation.

## Product Preview

<p align="center">
  <img src="assets/demo.gif" alt="dbt-Workbench demo showing lineage, runs, catalog, and SQL workspace" width="100%">
</p>

## Try It in About a Minute

Try the real Workbench UI with the bundled sample project - no install, account,
or database required:
[Open the live demo](https://rezer-bleede.github.io/dbt-Workbench/app/?utm_source=readme&utm_medium=organic&utm_campaign=repo_readme).

Then run the full stack locally. Prerequisites: Docker and Docker Compose.

```bash
docker compose up --build
```

Open:

- UI: `http://localhost:3080`
- API: `http://localhost:8080`
- API docs: `http://localhost:8080/docs`

The repository includes a ready-to-run demo dbt project in `./dbt_project` so you
can run models, inspect lineage, and explore catalog metadata immediately.

## Features

<table>
  <tr>
    <td width="50%">
      <img src="assets/lineage-usecase.gif" alt="dbt lineage graph with model and column-level impact analysis"><br>
      <strong>Lineage and impact analysis</strong><br>
      Deterministic DAG layout, grouping, expand/collapse, and upstream/downstream impact.
    </td>
    <td width="50%">
      <img src="assets/run-usecase.gif" alt="dbt run orchestration with streaming logs"><br>
      <strong>Run orchestration</strong><br>
      Run dbt commands from the UI with live logs, artifact capture, and history.
    </td>
  </tr>
  <tr>
    <td width="50%">
      <img src="assets/catalog-usecase.gif" alt="dbt catalog viewer with searchable metadata"><br>
      <strong>Catalog and docs</strong><br>
      Search dbt entities, inspect enriched metadata, and preview dbt docs assets.
    </td>
    <td width="50%">
      <img src="assets/sql-usecase.gif" alt="SQL workspace executing queries against dbt models"><br>
      <strong>SQL workspace</strong><br>
      Run custom SQL and compiled dbt SQL with history and safety controls.
    </td>
  </tr>
</table>

Additional capabilities:

- **Scheduler:** cron-style runs, environment-specific configs, retries, and notifications.
- **Workspaces and RBAC:** optional JWT auth, Viewer/Developer/Admin roles, and workspace isolation.
- **Git integration:** workspace-aware repository workflows for dbt projects.
- **Plugins and AI:** hot-reloadable plugin system and a workspace-aware AI copilot.

## Programmatic Access (REST and MCP)

The UI uses the same REST API available to other programs. Browse its OpenAPI
reference at `http://localhost:8080/docs`; API routes cover projects, runs,
lineage, catalog, schedules, SQL, and artifacts.

When `AUTH_ENABLED=true`, an admin can create a workspace-scoped API key with
`POST /auth/api-keys` (the plaintext key is returned only once):

```bash
curl -X POST http://localhost:8080/auth/api-keys \
  -H "Authorization: Bearer $ADMIN_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name":"automation","role":"developer","workspace_ids":[1]}'
```

Manage keys with `GET /auth/api-keys` and revoke with
`DELETE /auth/api-keys/{id}`. Use the returned key as a Bearer token. With the
default `AUTH_ENABLED=false`, the local API is open and API-key management is
disabled; enable authentication before exposing it to a network.

The optional MCP server proxies the REST API and inherits its workspace checks and
role permissions. It provides tools for lineage/catalog/artifacts, run
status/history/cancellation, schedule CRUD/triggering, dbt commands, SQL
execution, and a generic `api_request` passthrough. Install backend dependencies:

```bash
cd backend && python3 -m pip install -r requirements.txt
```

Then add it to an MCP client configuration:

```json
{
  "mcpServers": {
    "dbt-workbench": {
      "command": "python3",
      "args": ["-m", "app.mcp_server", "--api-url", "http://localhost:8080"],
      "env": {
        "PYTHONPATH": "/absolute/path/to/dbt-Workbench/backend",
        "DBT_WORKBENCH_API_KEY": "dbw_your_key"
      }
    }
  }
}
```

Set `DBT_WORKBENCH_WORKSPACE_ID` to select a default workspace, or pass
`workspace_id` to a tool. For an auth-disabled local instance, omit
`DBT_WORKBENCH_API_KEY`. The server also runs over streamable HTTP:
`python -m app.mcp_server --transport http`.

### Agent mode (no human in the loop)

Set `AGENT_API_KEY` (plus optional `AGENT_API_KEY_NAME`, `AGENT_API_KEY_ROLE`, and
`AGENT_API_KEY_WORKSPACE_IDS`) to seed an API-key principal at startup - no admin
user needed. API-key principals follow the workspace autonomy policy (`manual`,
`auto_safe`, or `auto_all`; default `auto_safe`), while human users keep the manual
confirmation flow. The copilot can use configured MCP servers as a tool belt when
it runs on a direct OpenAI-compatible provider.

See [docs/agent-mode.md](docs/agent-mode.md) for bootstrap, transports, autonomy,
run-then-poll, and the capabilities endpoint.

## How It Compares

### dbt-Workbench vs dbt Cloud

| Area | dbt-Workbench | dbt Cloud |
|------|---------------|-----------|
| Operating model | Self-hosted (local, on-prem, air-gapped) | Managed cloud service |
| License model | MIT open source | Commercial SaaS |
| Data and infra control | Stays in your environment | Managed by vendor environment |
| Lineage and docs | Model and column lineage + docs viewer | Available |
| Run orchestration | Built-in run controls and history | Available |
| Scheduling | Cron scheduler with notifications | Available |
| SQL workspace | Built-in SQL editor and execution controls | Available |
| Auth and RBAC | Optional JWT auth + Viewer/Developer/Admin roles | Available |
| Extensibility | Open plugin system with source access | Vendor extension model |

Detailed comparison:
[dbt Cloud vs dbt-Workbench](https://rezer-bleede.github.io/dbt-Workbench/docs/comparisons/dbt-cloud-vs-dbt-workbench/).

### dbt-Workbench vs dbt docs

| Area | dbt-Workbench | dbt docs |
|------|---------------|----------|
| Lineage | Interactive DAG + column lineage | Static graph |
| Search | Catalog search and validation | Not included |
| Runs | Orchestration, logs, and history | Not included |
| Scheduling | Cron scheduler with notifications | Not included |
| Deployment | Self-hosted web app | Static site |

## Who It Is For

- **Analytics engineers:** Explore lineage, run models, inspect artifacts, and browse documentation without switching between terminal commands and static docs.
- **Data platform teams:** Provide a governed dbt workspace with RBAC, run history, scheduling, and workspace isolation inside your own infrastructure.
- **Regulated teams:** Keep dbt workflows local, on-prem, or air-gapped while retaining searchable lineage, catalog, and operational diagnostics.

## Why Teams Choose dbt-Workbench

- Full control of deployment and data boundaries
- No per-seat or per-run pricing model
- Interactive model and column-level lineage
- Built-in run orchestration with logs and history
- Catalog workflows with search, metadata, and validation
- Workspace-aware Git integration for dbt project workflows
- Optional authentication and role-based access control
- Plugin system, AI copilot, and agent automation

## FAQ

### Is dbt-Workbench a free dbt Cloud alternative?

Yes. dbt-Workbench is MIT-licensed and self-hosted, with no per-seat or per-run
pricing. It covers the operational UI around dbt Core: lineage, runs, scheduling,
catalog, docs, SQL workspace, and RBAC.

### Can I self-host dbt docs and lineage?

Yes. Point Workbench at your dbt artifacts and it serves searchable docs, a
catalog, and interactive model and column lineage from your own infrastructure.

### Does it work air-gapped or on-premises?

Yes. The stack is Docker Compose with PostgreSQL, so it runs locally, on-prem, or
in an air-gapped network. See the
[deployment guide](https://rezer-bleede.github.io/dbt-Workbench/docs/air-gapped-on-prem/).

### Does it work with dbt Core?

Yes. Workbench runs dbt Core commands against your project and profiles, reads
the generated artifacts, and keeps the execution history in its own database.

### Can AI agents drive dbt-Workbench?

Yes. API keys, a REST API, an MCP server (stdio or HTTP), and an autonomy policy
let agents run models, query SQL, inspect lineage, and manage schedules without a
human in the loop. See [agent mode](docs/agent-mode.md).

### What dbt artifacts does it need?

`manifest.json` for models and lineage, `catalog.json` for column metadata, and
`run_results.json` for run history. The demo project ships with sample artifacts
so you can explore the UI immediately.

## Documentation

- Quickstart: [Quickstart with Docker Compose](https://rezer-bleede.github.io/dbt-Workbench/docs/quickstart-docker/)
- dbt UI: [dbt UI overview](https://rezer-bleede.github.io/dbt-Workbench/docs/dbt-ui/)
- Lineage: [Lineage Overview](https://rezer-bleede.github.io/dbt-Workbench/docs/lineage-overview/)
- Run orchestration: [Run Orchestration](https://rezer-bleede.github.io/dbt-Workbench/docs/run-orchestration/)
- Scheduler: [Scheduler](https://rezer-bleede.github.io/dbt-Workbench/docs/scheduler/)
- SQL workspace: [SQL Workspace](https://rezer-bleede.github.io/dbt-Workbench/docs/sql-workspace/)
- Authentication: [Auth and RBAC](https://rezer-bleede.github.io/dbt-Workbench/docs/auth-rbac/)
- Air-gapped and on-prem: [Deployment Guide](https://rezer-bleede.github.io/dbt-Workbench/docs/air-gapped-on-prem/)
- AI and agents: [AI overview](https://rezer-bleede.github.io/dbt-Workbench/docs/ai-overview/) · [agent mode](docs/agent-mode.md)
- Plugin system: [Plugin System](PLUGIN_SYSTEM.md)
- Architecture: [ARCHITECTURE.md](ARCHITECTURE.md)
- Roadmap: [ROADMAP.md](ROADMAP.md)

## Production Readiness Checklist

Before adopting the tool for a production evaluation, verify the items that matter to your team:

- [ ] Docker image and Compose deployment run successfully in the target environment.
- [ ] Authentication and Viewer/Developer/Admin RBAC match the team access model.
- [ ] dbt artifacts, logs, and project paths are stored according to your retention policy.
- [ ] Scheduler notifications, retries, and timezone behavior are tested.
- [ ] Backup, upgrade, and rollback procedures are documented.
- [ ] Air-gapped or restricted-network dependencies are mirrored and tested if applicable.

See the [production deployment guides](https://rezer-bleede.github.io/dbt-Workbench/docs/air-gapped-on-prem/)
and open an issue if a checklist item is unclear.

## Local Development

Backend:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8080
```

Frontend:

```bash
cd frontend
npm install
npm run dev -- --host --port 3080
```

Docs site:

```bash
cd website
npm install
npm run start
```

## Testing

Backend:

```bash
cd backend
pytest
```

Frontend:

```bash
cd frontend
npm test
npm run test:e2e
```

Docs site:

```bash
cd website
npm test
```

## Contributing

Contributions are welcome.
See [CONTRIBUTING.md](CONTRIBUTING.md) for workflow, style, and PR expectations.

## Security

Please review [SECURITY.md](SECURITY.md) for responsible vulnerability reporting.

## License

MIT License. See [LICENSE](LICENSE).

## Star History

[![Star History Chart](https://api.star-history.com/svg?repos=rezer-bleede/dbt-Workbench&type=Date)](https://star-history.com/#rezer-bleede/dbt-Workbench&Date)
