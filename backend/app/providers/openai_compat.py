"""OpenAI-compatible REST adapter (OpenAI, vLLM, LM Studio) via HTTPX."""

from __future__ import annotations

import base64
from typing import Any

import httpx

from app.providers.base import (
    ChatCompletionResult,
    ChatMessageInput,
    ChatModelProvider,
    EmbeddingProvider,
    ProviderCapabilities,
    ProviderError,
    VisionProvider,
)
from app.providers.gemini import _post_with_retries


class OpenAICompatProvider(ChatModelProvider, VisionProvider):
    """OpenAI-compatible chat & vision provider."""

    provider_id = "openai"
    capability_status = "implemented"

    def __init__(
        self,
        api_key: str,
        base_url: str = "https://api.openai.com/v1",
        model_name: str = "gpt-4o-mini",
        timeout_seconds: float = 45.0,
        max_retries: int = 2,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._api_key = api_key.strip()
        self.base_url = base_url.rstrip("/")
        self.model_name = model_name.strip() or "gpt-4o-mini"
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self._transport = transport

    def capabilities(self) -> ProviderCapabilities:
        return ProviderCapabilities(chat=True, vision=True, embeddings=False)

    def is_configured(self) -> bool:
        return bool(self._api_key)

    def generate(
        self,
        messages: list[ChatMessageInput],
        temperature: float = 0.2,
        max_tokens: int = 1024,
        system_prompt: str | None = None,
    ) -> ChatCompletionResult:
        if not self.is_configured():
            raise ProviderError(
                "OPENAI_API_KEY is not configured on the backend.",
                provider=self.provider_id,
                code="provider_not_configured",
                status_code=503,
            )
        payload_messages: list[dict[str, str]] = []
        if system_prompt:
            payload_messages.append({"role": "system", "content": system_prompt})
        for msg in messages:
            payload_messages.append({"role": msg.role, "content": msg.content})

        payload: dict[str, Any] = {
            "model": self.model_name,
            "messages": payload_messages,
            "temperature": max(0.0, min(2.0, temperature)),
            "max_tokens": max(16, min(8192, max_tokens)),
        }
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }
        data = _post_with_retries(
            f"{self.base_url}/chat/completions",
            headers,
            payload,
            self.timeout_seconds,
            self.max_retries,
            "openai",
            self._transport,
        )
        choices = data.get("choices") or []
        if not choices:
            raise ProviderError("OpenAI-compatible provider returned no choices.", "openai")
        text = str(choices[0].get("message", {}).get("content", "")).strip()
        usage = data.get("usage") or {}
        return ChatCompletionResult(
            content=text,
            provider=self.provider_id,
            model=str(data.get("model", self.model_name)),
            token_usage={
                "prompt_tokens": int(usage.get("prompt_tokens", 0)),
                "completion_tokens": int(usage.get("completion_tokens", 0)),
                "total_tokens": int(usage.get("total_tokens", 0)),
            },
        )

    def analyze_image(
        self,
        image_bytes: bytes,
        mime_type: str,
        prompt: str,
    ) -> ChatCompletionResult:
        if not self.is_configured():
            raise ProviderError(
                "OPENAI_API_KEY is not configured for vision analysis.",
                provider=self.provider_id,
                code="provider_not_configured",
                status_code=503,
            )
        b64 = base64.b64encode(image_bytes).decode("ascii")
        payload = {
            "model": self.model_name,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": {"url": f"data:{mime_type};base64,{b64}"}},
                    ],
                }
            ],
            "max_tokens": 800,
        }
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }
        data = _post_with_retries(
            f"{self.base_url}/chat/completions",
            headers,
            payload,
            self.timeout_seconds,
            self.max_retries,
            "openai",
            self._transport,
        )
        choices = data.get("choices") or []
        text = str(choices[0].get("message", {}).get("content", "")).strip() if choices else ""
        usage = data.get("usage") or {}
        return ChatCompletionResult(
            content=text or "No description returned.",
            provider=self.provider_id,
            model=str(data.get("model", self.model_name)),
            token_usage={
                "prompt_tokens": int(usage.get("prompt_tokens", 0)),
                "completion_tokens": int(usage.get("completion_tokens", 0)),
                "total_tokens": int(usage.get("total_tokens", 0)),
            },
        )


class OpenAIEmbeddingProvider(EmbeddingProvider):
    """OpenAI-compatible embeddings adapter."""

    provider_id = "openai"
    capability_status = "implemented"

    def __init__(
        self,
        api_key: str,
        base_url: str = "https://api.openai.com/v1",
        model_name: str = "text-embedding-3-small",
        dimension: int = 384,
        timeout_seconds: float = 30.0,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._api_key = api_key.strip()
        self.base_url = base_url.rstrip("/")
        self.model_name = model_name.strip() or "text-embedding-3-small"
        self.dimension = dimension
        self.timeout_seconds = timeout_seconds
        self._transport = transport

    def is_configured(self) -> bool:
        return bool(self._api_key)

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not self.is_configured():
            raise ProviderError(
                "OPENAI_API_KEY is required for OpenAI embeddings.",
                provider=self.provider_id,
                code="provider_not_configured",
                status_code=503,
            )
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.model_name,
            "input": [t[:8000] for t in texts],
            "dimensions": self.dimension,
        }
        data = _post_with_retries(
            f"{self.base_url}/embeddings",
            headers,
            payload,
            self.timeout_seconds,
            1,
            "openai",
            self._transport,
        )
        items = sorted(data.get("data") or [], key=lambda x: x.get("index", 0))
        return [[float(v) for v in item.get("embedding", [])] for item in items]
