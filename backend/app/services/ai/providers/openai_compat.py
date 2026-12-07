from __future__ import annotations

from typing import Any, Dict, List, Tuple

from app.services.ai.provider_base import AiEvent


def apply_tools(payload: Dict[str, Any], tools: List[Dict[str, Any]]) -> None:
    if tools:
        payload["tools"] = tools
        payload["tool_choice"] = "auto"


def parse_message(message: Dict[str, Any]) -> Tuple[List[AiEvent], str]:
    """Split an OpenAI-style assistant message into tool-call events and text."""
    events: List[AiEvent] = []
    for call in message.get("tool_calls") or []:
        function = call.get("function") or {}
        events.append(
            AiEvent(
                event="tool_call",
                data={
                    "id": call.get("id"),
                    "name": function.get("name"),
                    "arguments": function.get("arguments") or "{}",
                },
            )
        )
    return events, message.get("content") or ""
