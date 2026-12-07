from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.routes import agent as agent_routes
from app.utils.errors import error_payload


def test_error_payload_keeps_detail_for_legacy_clients() -> None:
    payload = error_payload("Run not found", 404)
    assert payload["error"] == "http_404"
    assert payload["message"] == "Run not found"
    assert payload["detail"] == "Run not found"


def test_error_payload_preserves_structured_details() -> None:
    payload = error_payload(
        {"error": "workspace_not_selected", "message": "No active workspace selected."},
        400,
    )
    assert payload["error"] == "workspace_not_selected"
    assert payload["message"] == "No active workspace selected."
    assert payload["detail"]["error"] == "workspace_not_selected"


def test_agent_capabilities_are_discoverable() -> None:
    app = FastAPI()
    app.include_router(agent_routes.router)

    with TestClient(app) as client:
        response = client.get("/agent/capabilities")

    assert response.status_code == 200
    body = response.json()
    assert body["auth"]["api_key"]["workspace_header"] == "X-Workspace-Id"
    assert "streamable-http" in body["mcp"]["transports"]
    assert body["autonomy"]["policies"] == ["manual", "auto_safe", "auto_all"]
