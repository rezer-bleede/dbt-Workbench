from __future__ import annotations

import json
import logging
import re
from typing import Any, AsyncIterator, Dict, List, Optional

from fastapi import BackgroundTasks
from sqlalchemy.orm import Session

from app.core.auth import WorkspaceContext
from app.core.config import Settings, get_settings
from app.database.models import models as db_models
from app.services.ai.action_service import AiActionService
from app.services.ai.audit_service import AiAuditService
from app.services.ai.autonomy import (
    autonomy_allows,
    classify_proposal,
    classify_tool_call,
)
from app.services.ai.context_service import AiContextService
from app.services.ai.mcp_tools import McpToolBelt
from app.services.ai.provider_base import AiEvent, AiProviderRequest
from app.services.ai.providers import (
    AnthropicProvider,
    DeepRelayProvider,
    GeminiProvider,
    McpProvider,
    OpenAIProvider,
)
from app.services.ai.providers.deeprelay_provider import (
    DEFAULT_BASE_URL as DEEPRELAY_BASE_URL,
    DEFAULT_MODEL as DEEPRELAY_MODEL,
)
from app.services.ai.secrets_service import AiSecretsService

logger = logging.getLogger(__name__)

MAX_TOOL_STEPS = 8


class AiOrchestrator:
    def __init__(self, settings: Optional[Settings] = None):
        self.settings = settings or get_settings()
        self.audit = AiAuditService(self.settings)
        self.context_service = AiContextService(self.settings)
        self.secrets = AiSecretsService(self.settings)
        self.action_service = AiActionService()

    async def stream_chat(
        self,
        *,
        db: Session,
        workspace: WorkspaceContext,
        user_id: Optional[int],
        username: Optional[str],
        conversation_id: int,
        prompt: str,
        requested_context: Dict[str, Any],
        provider_override: Optional[Dict[str, Any]] = None,
        is_agent: bool = False,
        principal_id: Optional[str] = None,
        background_tasks: Optional[BackgroundTasks] = None,
    ) -> AsyncIterator[AiEvent]:
        setting = self.audit.get_or_create_workspace_settings(db, workspace.id or 0)
        runtime = self._resolve_runtime(setting, provider_override or {})

        context_payload = self.context_service.build_context(
            workspace=workspace,
            db=db,
            requested=requested_context,
        )
        self.audit.add_tool_trace(
            db,
            workspace_id=workspace.id or 0,
            conversation_id=conversation_id,
            message_id=None,
            tool_name="context.build",
            status="ok",
            input_payload=requested_context,
            output_payload={"keys": list(context_payload.keys())},
        )

        message_rows = self.audit.list_messages(db, workspace.id or 0, conversation_id)
        historical_messages = [
            {"role": row.role, "content": row.content}
            for row in message_rows[-20:]
            if row.role in {"user", "assistant", "system"}
        ]

        system_prompt = self._build_system_prompt(runtime, requested_context)
        if not historical_messages or historical_messages[0].get("role") != "system":
            historical_messages.insert(0, {"role": "system", "content": system_prompt})

        provider_request = AiProviderRequest(
            prompt=prompt,
            conversation_id=conversation_id,
            workspace_id=workspace.id or 0,
            provider_mode=runtime["mode"],
            provider_name=runtime["provider_name"],
            model_name=runtime.get("model_name"),
            context=context_payload,
            messages=historical_messages,
        )

        provider = self._build_provider(db=db, workspace_id=workspace.id or 0, runtime=runtime)

        yield AiEvent(
            event="meta",
            data={
                "conversation_id": conversation_id,
                "provider_mode": runtime["mode"],
                "provider_name": runtime["provider_name"],
                "model_name": runtime.get("model_name"),
            },
        )

        autonomy_policy = setting.agent_autonomy or self.settings.ai_agent_autonomy
        tool_belt = None
        tools: List[Dict[str, Any]] = []
        if runtime["mode"] == "direct" and getattr(provider, "supports_tools", False):
            tool_belt = await self._open_tool_belt(db, workspace)
            if tool_belt is not None:
                tools = tool_belt.schemas
                if tools:
                    yield AiEvent(
                        event="tools",
                        data={
                            "count": len(tools),
                            "names": [tool["function"]["name"] for tool in tools],
                        },
                    )

        buffer: List[str] = []
        tool_proposals: List[db_models.AiActionProposal] = []
        try:
            for _step in range(MAX_TOOL_STEPS if tools else 1):
                provider_request.messages = historical_messages
                provider_request.tools = tools
                step_text: List[str] = []
                tool_calls: List[Dict[str, Any]] = []
                async for event in provider.stream_chat(provider_request):
                    if event.event == "token":
                        text = str(event.data.get("text", ""))
                        step_text.append(text)
                        yield event
                    elif event.event == "tool_call":
                        tool_calls.append(event.data)
                        yield AiEvent(event="tool_call", data=event.data)
                    else:
                        yield event

                buffer.extend(step_text)
                if not tool_calls or tool_belt is None:
                    break

                historical_messages.append(
                    {
                        "role": "assistant",
                        "content": "".join(step_text) or None,
                        "tool_calls": [
                            {
                                "id": call.get("id") or f"call_{index}",
                                "type": "function",
                                "function": {
                                    "name": call.get("name") or "",
                                    "arguments": call.get("arguments") or "{}",
                                },
                            }
                            for index, call in enumerate(tool_calls)
                        ],
                    }
                )

                blocked = False
                for index, call in enumerate(tool_calls):
                    call_id = call.get("id") or f"call_{index}"
                    name = str(call.get("name") or "")
                    arguments = self._parse_tool_arguments(call.get("arguments"))
                    risk = classify_tool_call(name, arguments)
                    allowed = risk == "safe" or (
                        is_agent and autonomy_allows(autonomy_policy, risk)
                    )

                    if allowed:
                        try:
                            output = await tool_belt.call(name, arguments)
                            tool_status = "ok"
                        except Exception as exc:  # noqa: BLE001 - surface tool errors to the model
                            output = f"Tool error: {exc}"
                            tool_status = "error"
                        self.audit.add_tool_trace(
                            db,
                            workspace_id=workspace.id or 0,
                            conversation_id=conversation_id,
                            message_id=None,
                            tool_name=name,
                            status=tool_status,
                            input_payload=arguments,
                            output_payload={"output": output[:2000]},
                            error_message=output if tool_status == "error" else None,
                        )
                    else:
                        row = self._create_tool_proposal(
                            db=db,
                            workspace=workspace,
                            conversation_id=conversation_id,
                            user_id=user_id,
                            name=name,
                            arguments=arguments,
                            risk=risk,
                        )
                        if row is not None:
                            tool_proposals.append(row)
                            yield AiEvent(
                                event="proposal",
                                data={
                                    "proposal_id": row.proposal_id,
                                    "proposal_type": row.proposal_type,
                                    "payload": row.payload,
                                    "risk_flags": row.risk_flags,
                                    "risk": risk,
                                    "expires_at": row.expires_at.isoformat() if row.expires_at else None,
                                },
                            )
                            output = (
                                f"Blocked by autonomy policy '{autonomy_policy}': proposed "
                                f"{row.proposal_type} (proposal {row.proposal_id}) awaits confirmation."
                            )
                        else:
                            output = (
                                f"Blocked by autonomy policy '{autonomy_policy}': {name} is a "
                                f"{risk} action. Ask a human to run it."
                            )
                        tool_status = "blocked"
                        self.audit.add_tool_trace(
                            db,
                            workspace_id=workspace.id or 0,
                            conversation_id=conversation_id,
                            message_id=None,
                            tool_name=name,
                            status=tool_status,
                            input_payload=arguments,
                            output_payload={"output": output},
                        )
                        blocked = True

                    yield AiEvent(
                        event="tool_result",
                        data={
                            "name": name,
                            "risk": risk,
                            "status": tool_status,
                            "output": output[:1000],
                        },
                    )
                    historical_messages.append(
                        {"role": "tool", "tool_call_id": call_id, "content": output}
                    )

                if blocked:
                    break
        finally:
            if tool_belt is not None:
                try:
                    await tool_belt.__aexit__(None, None, None)
                except Exception:  # noqa: BLE001 - cleanup must not mask the response
                    logger.exception("Failed to close MCP tool belt")

        assistant_text = "".join(buffer).strip() or "No response generated."
        assistant_message = self.audit.add_message(
            db,
            workspace_id=workspace.id or 0,
            conversation_id=conversation_id,
            user_id=None,
            role="assistant",
            content=assistant_text,
            provider_mode=runtime["mode"],
            provider_name=runtime["provider_name"],
            model_name=runtime.get("model_name"),
            message_metadata={"context_keys": list(context_payload.keys())},
        )

        proposals = (
            []
            if tool_proposals
            else self._extract_action_proposals(
                prompt=prompt,
                assistant_text=assistant_text,
                requested_context=requested_context,
            )
        )
        for proposal in proposals:
            row = self.audit.create_action_proposal(
                db,
                workspace_id=workspace.id or 0,
                conversation_id=conversation_id,
                message_id=assistant_message.id,
                created_by_user_id=user_id,
                proposal_type=proposal["proposal_type"],
                payload=proposal["payload"],
                risk_flags=proposal["risk_flags"],
            )
            risk = classify_proposal(row.proposal_type, row.payload or {})
            if is_agent and autonomy_allows(autonomy_policy, risk):
                result = await self.action_service.confirm_and_execute(
                    db=db,
                    workspace=workspace,
                    proposal=row,
                    user_id=user_id,
                    username=username,
                    background_tasks=background_tasks,
                    is_agent=True,
                    principal_id=principal_id,
                )
                yield AiEvent(
                    event="action",
                    data={
                        "proposal_id": row.proposal_id,
                        "proposal_type": row.proposal_type,
                        "risk": risk,
                        "autonomy": autonomy_policy,
                        "result": result,
                    },
                )
                continue
            yield AiEvent(
                event="proposal",
                data={
                    "proposal_id": row.proposal_id,
                    "proposal_type": row.proposal_type,
                    "payload": row.payload,
                    "risk_flags": row.risk_flags,
                    "risk": risk,
                    "expires_at": row.expires_at.isoformat() if row.expires_at else None,
                },
            )

        self.audit.record_action_audit(
            db,
            workspace_id=workspace.id or 0,
            user_id=user_id,
            username=username,
            action="ai.chat",
            resource="conversation",
            metadata={
                "conversation_id": conversation_id,
                "provider_mode": runtime["mode"],
                "provider_name": runtime["provider_name"],
                "has_proposals": bool(proposals) or bool(tool_proposals),
            },
        )

        yield AiEvent(
            event="done",
            data={
                "conversation_id": conversation_id,
                "message_id": assistant_message.id,
            },
        )

    async def _open_tool_belt(
        self,
        db: Session,
        workspace: WorkspaceContext,
    ) -> Optional[McpToolBelt]:
        servers = (
            db.query(db_models.AiMcpServer)
            .filter(
                db_models.AiMcpServer.workspace_id == workspace.id,
                db_models.AiMcpServer.enabled.is_(True),
            )
            .all()
        )
        if not servers:
            return None

        belt = McpToolBelt(
            db=db,
            workspace_id=workspace.id or 0,
            servers=servers,
            secrets=self.secrets,
            settings=self.settings,
        )
        try:
            await belt.__aenter__()
        except Exception:  # noqa: BLE001 - chat must work without the tool belt
            logger.exception("Failed to open MCP tool belt")
            return None
        return belt

    @staticmethod
    def _parse_tool_arguments(raw: Any) -> Dict[str, Any]:
        if isinstance(raw, dict):
            return raw
        try:
            parsed = json.loads(raw or "{}")
        except (TypeError, json.JSONDecodeError):
            return {}
        return parsed if isinstance(parsed, dict) else {}

    def _create_tool_proposal(
        self,
        *,
        db: Session,
        workspace: WorkspaceContext,
        conversation_id: int,
        user_id: Optional[int],
        name: str,
        arguments: Dict[str, Any],
        risk: str,
    ) -> Optional[db_models.AiActionProposal]:
        if name == "run_sql":
            proposal_type = "sql_execute"
            payload = {
                "sql": arguments.get("sql"),
                "row_limit": arguments.get("row_limit"),
                "environment_id": arguments.get("environment_id"),
            }
        elif name == "run_dbt":
            proposal_type = "dbt_run"
            parameters = {}
            if arguments.get("select"):
                parameters["select"] = arguments["select"]
            payload = {
                "command": arguments.get("command") or "run",
                "parameters": parameters,
            }
        else:
            return None

        return self.audit.create_action_proposal(
            db,
            workspace_id=workspace.id or 0,
            conversation_id=conversation_id,
            message_id=None,
            created_by_user_id=user_id,
            proposal_type=proposal_type,
            payload=payload,
            risk_flags=[f"risk:{risk}", "requires_confirmation"],
        )

    def _resolve_runtime(
        self,
        setting: db_models.AiWorkspaceSetting,
        override: Dict[str, Any],
    ) -> Dict[str, Any]:
        mode = str(override.get("mode") or setting.default_mode or self.settings.ai_default_mode)
        if mode not in {"direct", "mcp"}:
            mode = "direct"

        direct_provider = str(
            override.get("direct_provider")
            or setting.default_direct_provider
            or self.settings.ai_default_direct_provider
        )
        if direct_provider not in {"openai", "anthropic", "gemini", "deeprelay"}:
            direct_provider = "openai"

        model_name = override.get("model_name")
        if not model_name:
            if direct_provider == "openai":
                model_name = setting.default_model_openai or self.settings.ai_default_direct_model_openai
            elif direct_provider == "anthropic":
                model_name = setting.default_model_anthropic or self.settings.ai_default_direct_model_anthropic
            elif direct_provider == "deeprelay":
                model_name = (
                    setting.default_model_deeprelay
                    or self.settings.ai_default_direct_model_deeprelay
                    or self.settings.llm_model
                    or DEEPRELAY_MODEL
                )
            else:
                model_name = setting.default_model_gemini or self.settings.ai_default_direct_model_gemini

        mcp_server_id = override.get("mcp_server_id")

        return {
            "mode": mode,
            "provider_name": direct_provider if mode == "direct" else "mcp",
            "direct_provider": direct_provider,
            "model_name": model_name,
            "mcp_server_id": mcp_server_id,
        }

    def _build_provider(self, *, db: Session, workspace_id: int, runtime: Dict[str, Any]):
        mode = runtime["mode"]
        if mode == "direct":
            provider = runtime["direct_provider"]
            if provider == "openai":
                api_key = self.secrets.get_workspace_secret(db, workspace_id, "openai_api_key")
                return OpenAIProvider(api_key=api_key)
            if provider == "anthropic":
                api_key = self.secrets.get_workspace_secret(db, workspace_id, "anthropic_api_key")
                return AnthropicProvider(api_key=api_key)
            if provider == "deeprelay":
                api_key = self.secrets.get_workspace_secret(db, workspace_id, "deeprelay_api_key")
                base_url = (
                    self.settings.ai_deeprelay_base_url
                    or self.settings.llm_api_base_url
                    or DEEPRELAY_BASE_URL
                )
                return DeepRelayProvider(
                    api_key=api_key,
                    base_url=base_url,
                    timeout_seconds=self.settings.llm_timeout_seconds,
                    max_tokens=self.settings.llm_max_tokens,
                )

            api_key = self.secrets.get_workspace_secret(db, workspace_id, "gemini_api_key")
            return GeminiProvider(api_key=api_key)

        mcp_server = self._resolve_mcp_server(db, workspace_id, runtime.get("mcp_server_id"))
        if mcp_server is None:
            raise RuntimeError("No enabled MCP server configured for workspace")

        secret_values: Dict[str, str] = {}
        refs = mcp_server.secret_refs if isinstance(mcp_server.secret_refs, list) else []
        for secret_key in refs:
            if isinstance(secret_key, str):
                value = self.secrets.get_workspace_secret(db, workspace_id, secret_key)
                if value:
                    secret_values[secret_key] = value

        cfg = mcp_server.config if isinstance(mcp_server.config, dict) else {}
        header_refs = cfg.get("header_secrets")
        if isinstance(header_refs, list):
            for item in header_refs:
                if isinstance(item, dict) and item.get("secret_key"):
                    secret_key = str(item["secret_key"])
                    value = self.secrets.get_workspace_secret(db, workspace_id, secret_key)
                    if value:
                        secret_values[secret_key] = value

        return McpProvider(
            workspace_id=workspace_id,
            mcp_server_id=mcp_server.id,
            server_mode=mcp_server.mode,
            server_config=cfg,
            secret_values=secret_values,
            settings=self.settings,
        )

    def _resolve_mcp_server(
        self,
        db: Session,
        workspace_id: int,
        requested_server_id: Optional[int],
    ) -> Optional[db_models.AiMcpServer]:
        query = db.query(db_models.AiMcpServer).filter(
            db_models.AiMcpServer.workspace_id == workspace_id,
            db_models.AiMcpServer.enabled.is_(True),
        )
        if requested_server_id is not None:
            return query.filter(db_models.AiMcpServer.id == requested_server_id).first()
        return query.order_by(db_models.AiMcpServer.id.asc()).first()

    def _build_system_prompt(self, runtime: Dict[str, Any], requested_context: Dict[str, Any]) -> str:
        return (
            "You are dbt-Workbench AI Copilot. Provide concise, accurate guidance for dbt workflows. "
            "If suggesting executable actions, include clear confirmation language before execution. "
            f"Mode={runtime['mode']}; provider={runtime['provider_name']}; "
            f"context_flags={json.dumps(sorted(requested_context.keys()))}."
        )

    def _extract_action_proposals(
        self,
        *,
        prompt: str,
        assistant_text: str,
        requested_context: Dict[str, Any],
    ) -> List[Dict[str, Any]]:
        proposals: List[Dict[str, Any]] = []

        sql = self._extract_sql_block(assistant_text)
        if sql and self._should_propose_sql(prompt):
            risk_flags = self._sql_risk_flags(sql)
            proposals.append(
                {
                    "proposal_type": "sql_execute",
                    "payload": {
                        "sql": sql,
                        "environment_id": requested_context.get("environment_id"),
                    },
                    "risk_flags": risk_flags,
                }
            )

        dbt_cmd = self._extract_dbt_command(assistant_text)
        if dbt_cmd and self._should_propose_dbt(prompt):
            proposals.append(
                {
                    "proposal_type": "dbt_run",
                    "payload": {
                        "command": dbt_cmd,
                        "parameters": {},
                    },
                    "risk_flags": ["requires_confirmation"],
                }
            )

        return proposals

    def _extract_sql_block(self, text: str) -> Optional[str]:
        block_match = re.search(r"```sql\s*(.*?)```", text, flags=re.IGNORECASE | re.DOTALL)
        if block_match:
            return block_match.group(1).strip()

        if text.strip().lower().startswith("select "):
            return text.strip()
        return None

    def _extract_dbt_command(self, text: str) -> Optional[str]:
        match = re.search(r"\bdbt\s+(run|test|seed|deps|docs\s+generate)\b", text, flags=re.IGNORECASE)
        if not match:
            return None
        cmd = match.group(1).lower().strip()
        cmd = "docs generate" if cmd.startswith("docs") else cmd
        return cmd

    def _should_propose_sql(self, prompt: str) -> bool:
        lower = prompt.lower()
        keywords = ["run sql", "execute sql", "execute this", "query", "run this query"]
        return any(k in lower for k in keywords)

    def _should_propose_dbt(self, prompt: str) -> bool:
        lower = prompt.lower()
        return "dbt" in lower and any(word in lower for word in ["run", "execute", "trigger"])

    def _sql_risk_flags(self, sql: str) -> List[str]:
        flags = ["requires_confirmation"]
        lowered = sql.lower()
        destructive = ["drop ", "truncate ", "delete ", "alter ", "create "]
        if any(token in lowered for token in destructive):
            flags.append("destructive")
        return flags
