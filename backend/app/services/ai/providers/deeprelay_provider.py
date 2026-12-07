from __future__ import annotations

from typing import AsyncIterator

import httpx

from app.services.ai.provider_base import AiEvent, AiProvider, AiProviderRequest
from app.services.ai.providers.openai_compat import apply_tools, parse_message

DEFAULT_BASE_URL = "https://api.deeprelay.ai/v1"
DEFAULT_MODEL = "deeprelay/deepseek-v4.1-flash"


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
        self.model = model or DEFAULT_MODEL
        self.timeout_seconds = timeout_seconds
        self.max_tokens = max_tokens

    async def stream_chat(self, request: AiProviderRequest) -> AsyncIterator[AiEvent]:
        model = request.model_name or self.model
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
