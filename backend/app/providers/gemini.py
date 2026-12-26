"""Google Gemini REST API adapter (chat, vision, embeddings) via HTTPX."""

from __future__ import annotations

import base64
import time
from typing import Any

import httpx

from app.core.logging import redact_text
from app.providers.base import (
    ChatCompletionResult,
    ChatMessageInput,
    ChatModelProvider,
    EmbeddingProvider,
    ProviderCapabilities,
    ProviderError,
    VisionProvider,
)

_GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta"


def _post_with_retries(
    url: str,
    headers: dict[str, str],
    payload: dict[str, Any],
    timeout: float,
    max_retries: int,
    provider: str,
    transport: httpx.BaseTransport | None = None,
) -> dict[str, Any]:
    last_exc: Exception | None = None
    for attempt in range(max(1, max_retries + 1)):
        try:
            with httpx.Client(timeout=timeout, transport=transport) as client:
                response = client.post(url, headers=headers, json=payload)
            if response.status_code == 429 and attempt < max_retries:
                time.sleep(min(2.0, 0.4 * (attempt + 1)))
                continue
            if response.status_code >= 500 and attempt < max_retries:
                time.sleep(min(2.0, 0.4 * (attempt + 1)))
                continue
            if response.status_code >= 400:
                detail = redact_text(response.text[:300])
                raise ProviderError(
                    f"{provider} returned HTTP {response.status_code}: {detail}",
                    provider=provider,
                    code="provider_http_error",
                    status_code=502 if response.status_code >= 500 else 400,
                )
            data: dict[str, Any] = response.json()
            return data
        except ProviderError:
            raise
        except httpx.TimeoutException as exc:
            last_exc = exc
            if attempt >= max_retries:
                raise ProviderError(
                    f"{provider} request timed out.",
                    provider=provider,
                    code="provider_timeout",
                    status_code=504,
                ) from exc
        except httpx.HTTPError as exc:
            last_exc = exc
            if attempt >= max_retries:
                raise ProviderError(
                    f"Network error contacting {provider}: {redact_text(str(exc))}",
                    provider=provider,
                    code="provider_network_error",
                    status_code=502,
                ) from exc
    raise ProviderError(
        f"Failed contacting {provider}: {redact_text(str(last_exc))}",
        provider=provider,
    )


class GeminiProvider(ChatModelProvider, VisionProvider):
    """Google Gemini API provider supporting text chat and image understanding."""

    provider_id = "gemini"
    capability_status = "implemented"

    def __init__(
        self,
        api_key: str,
        model_name: str = "gemini-2.0-flash",
        timeout_seconds: float = 45.0,
        max_retries: int = 2,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._api_key = api_key.strip()
        self.model_name = model_name.strip() or "gemini-2.0-flash"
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
                "GEMINI_API_KEY is not configured on the backend.",
                provider=self.provider_id,
                code="provider_not_configured",
                status_code=503,
            )

        contents: list[dict[str, Any]] = []
        for msg in messages:
            role = "model" if msg.role == "assistant" else "user"
            contents.append({"role": role, "parts": [{"text": msg.content}]})

        payload: dict[str, Any] = {
            "contents": contents,
            "generationConfig": {
                "temperature": max(0.0, min(2.0, temperature)),
                "maxOutputTokens": max(16, min(8192, max_tokens)),
            },
        }
        if system_prompt:
            payload["systemInstruction"] = {"parts": [{"text": system_prompt}]}

        url = f"{_GEMINI_API_BASE}/models/{self.model_name}:generateContent"
        headers = {"x-goog-api-key": self._api_key, "Content-Type": "application/json"}
        data = _post_with_retries(
            url, headers, payload, self.timeout_seconds, self.max_retries, "gemini", self._transport
        )
        candidates = data.get("candidates") or []
        if not candidates:
            raise ProviderError(
                "Gemini returned no response candidates.", provider="gemini", status_code=502
            )
        parts = candidates[0].get("content", {}).get("parts") or []
        text = "\n".join(str(p.get("text", "")) for p in parts if p.get("text")).strip()
        usage_meta = data.get("usageMetadata") or {}
        usage = {
            "prompt_tokens": int(usage_meta.get("promptTokenCount", 0)),
            "completion_tokens": int(usage_meta.get("candidatesTokenCount", 0)),
            "total_tokens": int(usage_meta.get("totalTokenCount", 0)),
        }
        return ChatCompletionResult(
            content=text,
            provider=self.provider_id,
            model=self.model_name,
            token_usage=usage,
        )

    def analyze_image(
        self,
        image_bytes: bytes,
        mime_type: str,
        prompt: str,
    ) -> ChatCompletionResult:
        if not self.is_configured():
            raise ProviderError(
                "GEMINI_API_KEY is not configured for image analysis.",
                provider=self.provider_id,
                code="provider_not_configured",
                status_code=503,
            )
        encoded = base64.b64encode(image_bytes).decode("ascii")
        payload = {
            "contents": [
                {
                    "role": "user",
                    "parts": [
                        {"text": prompt},
                        {"inlineData": {"mimeType": mime_type, "data": encoded}},
                    ],
                }
            ]
        }
        url = f"{_GEMINI_API_BASE}/models/{self.model_name}:generateContent"
        headers = {"x-goog-api-key": self._api_key, "Content-Type": "application/json"}
        data = _post_with_retries(
            url, headers, payload, self.timeout_seconds, self.max_retries, "gemini", self._transport
        )
        candidates = data.get("candidates") or []
        parts = candidates[0].get("content", {}).get("parts", []) if candidates else []
        text = "\n".join(str(p.get("text", "")) for p in parts if p.get("text")).strip()
        usage_meta = data.get("usageMetadata") or {}
        return ChatCompletionResult(
            content=text or "No visual description returned by provider.",
            provider=self.provider_id,
            model=self.model_name,
            token_usage={
                "prompt_tokens": int(usage_meta.get("promptTokenCount", 0)),
                "completion_tokens": int(usage_meta.get("candidatesTokenCount", 0)),
                "total_tokens": int(usage_meta.get("totalTokenCount", 0)),
            },
        )


class GeminiEmbeddingProvider(EmbeddingProvider):
    """Google Gemini text embedding provider."""

    provider_id = "gemini"
    capability_status = "implemented"

    def __init__(
        self,
        api_key: str,
        model_name: str = "text-embedding-004",
        dimension: int = 384,
        timeout_seconds: float = 30.0,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._api_key = api_key.strip()
        self.model_name = model_name.strip() or "text-embedding-004"
        self.dimension = dimension
        self.timeout_seconds = timeout_seconds
        self._transport = transport

    def is_configured(self) -> bool:
        return bool(self._api_key)

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not self.is_configured():
            raise ProviderError(
                "GEMINI_API_KEY is required for Gemini embeddings.",
                provider=self.provider_id,
                code="provider_not_configured",
                status_code=503,
            )
        vectors: list[list[float]] = []
        url = f"{_GEMINI_API_BASE}/models/{self.model_name}:embedContent"
        headers = {"x-goog-api-key": self._api_key, "Content-Type": "application/json"}
        for text in texts:
            payload = {
                "model": f"models/{self.model_name}",
                "content": {"parts": [{"text": text[:8000]}]},
                "outputDimensionality": self.dimension,
            }
            data = _post_with_retries(
                url, headers, payload, self.timeout_seconds, 1, "gemini", self._transport
            )
            values = data.get("embedding", {}).get("values") or []
            vectors.append([float(v) for v in values])
        return vectors
