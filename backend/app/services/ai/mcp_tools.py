from __future__ import annotations

import asyncio
import json
import logging
from contextlib import AsyncExitStack
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.database.models import models as db_models
from app.services.ai.secrets_service import AiSecretsService

logger = logging.getLogger(__name__)

MAX_TOOL_OUTPUT_CHARS = 8000


def local_allowlist(settings: Settings) -> Dict[str, Any]:
    raw = settings.ai_mcp_local_allowlist_json or "{}"
    try:
        parsed = json.loads(raw)
        if isinstance(parsed, dict):
            return parsed
    except Exception:
        logger.warning("Failed to parse AI_MCP_LOCAL_ALLOWLIST_JSON; defaulting to empty allowlist")
    return {}


def resolve_local_stdio_command(settings: Settings, config: Dict[str, Any]) -> List[str]:
    template_key = config.get("template_key")
    if not template_key:
        raise RuntimeError("MCP local stdio config requires template_key")

    template = local_allowlist(settings).get(template_key)
    if not isinstance(template, dict):
        raise RuntimeError(f"Template '{template_key}' is not allowlisted")

    command = template.get("command")
    if not isinstance(command, list) or not command or not all(isinstance(item, str) for item in command):
        raise RuntimeError(f"Allowlist template '{template_key}' has invalid command")

    requested_args = config.get("args") or []
    if not isinstance(requested_args, list) or not all(isinstance(item, str) for item in requested_args):
        raise RuntimeError("Local MCP args must be a list of strings")

    allowed_args = template.get("allowed_args")
    if isinstance(allowed_args, list):
        disallowed = [arg for arg in requested_args if arg not in allowed_args]
        if disallowed:
            raise RuntimeError(f"Local MCP args not allowlisted: {disallowed}")

    return command + requested_args


def build_mcp_headers(config: Dict[str, Any], secret_values: Dict[str, str]) -> Dict[str, str]:
    headers: Dict[str, str] = {}
    configured = config.get("headers") or {}
    if isinstance(configured, dict):
        headers.update({str(key): str(value) for key, value in configured.items()})

    header_secrets = config.get("header_secrets") or []
    if isinstance(header_secrets, list):
        for item in header_secrets:
            if not isinstance(item, dict):
                continue
            name = item.get("header")
            secret_key = item.get("secret_key")
            if name and secret_key and secret_key in secret_values:
                headers[str(name)] = secret_values[secret_key]
    return headers


@dataclass
class _ToolRoute:
    session: Any
    tool_name: str
    server_name: str


class McpToolBelt:
    """Expose tools from the workspace's enabled MCP servers to the copilot."""

    def __init__(
        self,
        *,
        db: Session,
        workspace_id: int,
        servers: List[db_models.AiMcpServer],
        secrets: AiSecretsService,
        settings: Settings,
    ):
        self.db = db
        self.workspace_id = workspace_id
        self.servers = servers
        self.secrets = secrets
        self.settings = settings
        self._stack: Optional[AsyncExitStack] = None
        self._routes: Dict[str, _ToolRoute] = {}
        self._schemas: List[Dict[str, Any]] = []

    @property
    def schemas(self) -> List[Dict[str, Any]]:
        return self._schemas

    async def __aenter__(self) -> "McpToolBelt":
        self._stack = AsyncExitStack()
        await self._stack.__aenter__()
        for server in self.servers:
            try:
                await self._register_server(server)
            except Exception:
                logger.exception("Failed to connect MCP server %r; skipping its tools.", server.name)
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        if self._stack is not None:
            await self._stack.__aexit__(exc_type, exc, tb)
            self._stack = None

    async def call(self, exposed_name: str, arguments: Dict[str, Any]) -> str:
        route = self._routes.get(exposed_name)
        if route is None:
            raise RuntimeError(f"Unknown MCP tool: {exposed_name}")
        result = await asyncio.wait_for(
            route.session.call_tool(route.tool_name, arguments),
            timeout=self.settings.ai_mcp_tool_timeout_seconds,
        )
        texts: List[str] = []
        for item in getattr(result, "content", []) or []:
            text = getattr(item, "text", None)
            texts.append(text if text is not None else str(item))
        output = "\n".join(texts).strip()
        if getattr(result, "isError", False):
            raise RuntimeError(output or "MCP tool failed")
        return output[:MAX_TOOL_OUTPUT_CHARS]

    async def _register_server(self, server: db_models.AiMcpServer) -> None:
        session = await self._connect(server)
        result = await session.list_tools()
        for tool in result.tools:
            exposed = tool.name
            if exposed in self._routes:
                exposed = f"{server.name}__{tool.name}"
            self._routes[exposed] = _ToolRoute(
                session=session,
                tool_name=tool.name,
                server_name=server.name,
            )
            self._schemas.append(
                {
                    "type": "function",
                    "function": {
                        "name": exposed,
                        "description": tool.description or "",
                        "parameters": tool.inputSchema
                        or {"type": "object", "properties": {}},
                    },
                }
            )

    async def _connect(self, server: db_models.AiMcpServer) -> Any:
        assert self._stack is not None
        config = server.config if isinstance(server.config, dict) else {}
        secret_values: Dict[str, str] = {}
        for ref in server.secret_refs or []:
            value = self.secrets.get_workspace_secret(self.db, self.workspace_id, str(ref))
            if value:
                secret_values[str(ref)] = value
        headers = build_mcp_headers(config, secret_values)

        if server.mode == "remote_http":
            from mcp.client.streamable_http import streamablehttp_client

            url = config.get("url")
            if not url:
                raise RuntimeError("MCP remote HTTP server missing URL")
            read, write, _ = await self._stack.enter_async_context(
                streamablehttp_client(url, headers=headers)
            )
        elif server.mode == "remote_sse":
            from mcp.client.sse import sse_client

            url = config.get("url")
            if not url:
                raise RuntimeError("MCP remote SSE server missing URL")
            read, write = await self._stack.enter_async_context(sse_client(url, headers=headers))
        elif server.mode == "local_stdio":
            from mcp import StdioServerParameters
            from mcp.client.stdio import stdio_client

            command = resolve_local_stdio_command(self.settings, config)
            read, write = await self._stack.enter_async_context(
                stdio_client(StdioServerParameters(command=command[0], args=command[1:]))
            )
        else:
            raise RuntimeError(f"Unsupported MCP server mode: {server.mode}")

        from mcp import ClientSession

        session = await self._stack.enter_async_context(ClientSession(read, write))
        await session.initialize()
        return session
