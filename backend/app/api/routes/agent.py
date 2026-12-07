from fastapi import APIRouter

from app.core.config import get_settings


router = APIRouter(prefix="/agent", tags=["agent"])


@router.get("/capabilities")
def agent_capabilities() -> dict:
    """Machine-readable summary of how an agent can drive this instance."""
    settings = get_settings()
    return {
        "name": "dbt-Workbench",
        "version": settings.backend_version,
        "openapi": "/openapi.json",
        "principals": ["user", "api_key"],
        "auth": {
            "jwt": True,
            "api_key": {
                "scheme": "Bearer",
                "prefix": "dbw_",
                "workspace_header": "X-Workspace-Id",
                "bootstrap_env": "AGENT_API_KEY",
            },
        },
        "mcp": {
            "transports": ["stdio", "streamable-http", "sse"],
            "stdio_command": "python -m app.mcp_server",
            "http_path": "/mcp",
            "generic_tool": "api_request",
        },
        "autonomy": {
            "policies": ["manual", "auto_safe", "auto_all"],
            "default": settings.ai_agent_autonomy,
            "applies_to": "api_key",
        },
        "execution": {
            "start_run": "POST /execution/runs",
            "poll": "GET /execution/runs/{run_id}",
            "logs": "GET /execution/runs/{run_id}/logs",
        },
    }
