from __future__ import annotations

import json
import re
import time
import urllib.request
from typing import AsyncIterator

import httpx

from app.services.ai.provider_base import AiEvent, AiProvider, AiProviderRequest
from app.services.ai.providers.openai_compat import apply_tools, parse_message

DEFAULT_BASE_URL = "https://api.deeprelay.ai/v1"
DEFAULT_MODEL = "deeprelay/deepseek-v4.1-flash-1214"

_MODEL_TTL_SECONDS = 3600
_MODEL_CACHE: dict[str, tuple[str, float]] = {}


def _model_rank(model_id: str) -> tuple[tuple[int, ...], int]:
    """Order deepseek-flash ids: version first, then checkpoint suffix."""
    name = model_id.rsplit("/", 1)[-1]
    version = re.search(r"-v(\d+(?:\.\d+)*)-flash", name)
    checkpoint = re.search(r"-(\d+)$", name)
    return (
        tuple(int(part) for part in version.group(1).split(".")) if version else (),
        int(checkpoint.group(1)) if checkpoint else 0,
    )


def _latest_from(ids: list[str]) -> str:
    """Newest deepseek-flash checkpoint among advertised ids."""
    candidates = [
        model_id
        for model_id in ids
        if model_id.split("/")[-1].startswith("deepseek-") and "-flash" in model_id
    ]
    return max(candidates, key=_model_rank, default=DEFAULT_MODEL)


def latest_model(base_url: str, api_key: str) -> str:
    """Newest advertised deepseek-flash checkpoint, cached for 1h.

    Falls back to DEFAULT_MODEL on any failure; an explicit model pins one.
    """
    cached = _MODEL_CACHE.get(base_url)
    if cached and cached[1] > time.monotonic():
        return cached[0]

    model = DEFAULT_MODEL
    if api_key:
        try:
            request = urllib.request.Request(
                f"{base_url.rstrip('/')}/models",
                headers={"Authorization": f"Bearer {api_key}"},
            )
            with urllib.request.urlopen(request, timeout=5) as response:
                payload = json.loads(response.read() or b"{}")
            entries = payload.get("data") if isinstance(payload, dict) else payload
            ids = [
                str(entry["id"])
                for entry in entries or []
                if isinstance(entry, dict) and entry.get("id") and entry.get("modality", "chat") == "chat"
            ]
            model = _latest_from(ids)
        except Exception:  # ponytail: any probe failure keeps the static fallback
            pass

    # ponytail: failures cached for the TTL too; retrying a 5s timeout per call is worse.
    _MODEL_CACHE[base_url] = (model, time.monotonic() + _MODEL_TTL_SECONDS)
    return model


class DeepRelayProvider(AiProvider):
    """OpenAI-compatible DeepRelay client.

    DeepRelay accepts the modern chat-completions shape at
    ``{base_url}/chat/completions``. Reasoning models spend the token budget on
    reasoning first, so ``max_tokens`` defaults high enough for a real answer.
    """

    supports_tools = True

    def __init__(
        self,
        api_key: str | None,
        base_url: str | None = None,
        model: str | None = None,
        timeout_seconds: int = 60,
        max_tokens: int = 4096,
    ):
        self.api_key = api_key
        self.base_url = (base_url or DEFAULT_BASE_URL).rstrip("/")
        # Empty = follow the newest deepseek-flash checkpoint at call time.
        self.model = model or ""
        self.timeout_seconds = timeout_seconds
        self.max_tokens = max_tokens

    async def stream_chat(self, request: AiProviderRequest) -> AsyncIterator[AiEvent]:
        model = request.model_name or self.model or latest_model(self.base_url, self.api_key or "")
        if not self.api_key:
            text = self._fallback_text(request.prompt)
            for chunk in self._chunk(text):
                yield AiEvent(event="token", data={"text": chunk})
            return

        messages = list(request.messages)
        if not messages:
            messages = [{"role": "user", "content": request.prompt}]

        payload = {
            "model": model,
            "messages": messages,
            "temperature": 0.2,
            "max_tokens": self.max_tokens,
        }
        apply_tools(payload, request.tools)
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        try:
            async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
                response = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers=headers,
                    json=payload,
                )
            response.raise_for_status()
            data = response.json()
            message = data.get("choices", [{}])[0].get("message", {})
            tool_events, text = parse_message(message)
            if tool_events:
                for event in tool_events:
                    yield event
                return
            if not text:
                text = self._fallback_text(request.prompt)
        except Exception:
            text = self._fallback_text(request.prompt)

        for chunk in self._chunk(text):
            yield AiEvent(event="token", data={"text": chunk})

    def _fallback_text(self, prompt: str) -> str:
        return (
            "DeepRelay provider is not configured or unavailable. "
            "This is a local fallback response for prompt: "
            f"{prompt[:500]}"
        )

    def _chunk(self, text: str, size: int = 48):
        for i in range(0, len(text), size):
            yield text[i : i + size]
