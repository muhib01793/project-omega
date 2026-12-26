"""Local Ollama REST adapter (chat & embeddings) via HTTPX."""

from __future__ import annotations

from typing import Any

import httpx

from app.providers.base import (
    ChatCompletionResult,
    ChatMessageInput,
    ChatModelProvider,
    EmbeddingProvider,
    ProviderCapabilities,
)
from app.providers.gemini import _post_with_retries


class OllamaProvider(ChatModelProvider):
    """Local Ollama chat adapter."""

    provider_id = "ollama"
    capability_status = "experimental"

    def __init__(
        self,
        base_url: str = "http://localhost:11434",
        model_name: str = "llama3.2",
        timeout_seconds: float = 60.0,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model_name = model_name.strip() or "llama3.2"
        self.timeout_seconds = timeout_seconds
        self._transport = transport

    def capabilities(self) -> ProviderCapabilities:
        return ProviderCapabilities(chat=True, vision=False, embeddings=False)

    def is_configured(self) -> bool:
        return bool(self.base_url)

    def generate(
        self,
        messages: list[ChatMessageInput],
        temperature: float = 0.2,
        max_tokens: int = 1024,
        system_prompt: str | None = None,
    ) -> ChatCompletionResult:
        payload_messages: list[dict[str, str]] = []
        if system_prompt:
            payload_messages.append({"role": "system", "content": system_prompt})
        for msg in messages:
            payload_messages.append({"role": msg.role, "content": msg.content})

        payload: dict[str, Any] = {
            "model": self.model_name,
            "messages": payload_messages,
            "stream": False,
            "options": {"temperature": temperature, "num_predict": max_tokens},
        }
        data = _post_with_retries(
            f"{self.base_url}/api/chat",
            {"Content-Type": "application/json"},
            payload,
            self.timeout_seconds,
            1,
            "ollama",
            self._transport,
        )
        content = str(data.get("message", {}).get("content", "")).strip()
        prompt_eval = int(data.get("prompt_eval_count", 0))
        eval_count = int(data.get("eval_count", 0))
        return ChatCompletionResult(
            content=content,
            provider=self.provider_id,
            model=self.model_name,
            token_usage={
                "prompt_tokens": prompt_eval,
                "completion_tokens": eval_count,
                "total_tokens": prompt_eval + eval_count,
            },
        )


class OllamaEmbeddingProvider(EmbeddingProvider):
    """Local Ollama embeddings adapter."""

    provider_id = "ollama"
    capability_status = "experimental"

    def __init__(
        self,
        base_url: str = "http://localhost:11434",
        model_name: str = "nomic-embed-text",
        dimension: int = 384,
        timeout_seconds: float = 30.0,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model_name = model_name.strip() or "nomic-embed-text"
        self.dimension = dimension
        self.timeout_seconds = timeout_seconds
        self._transport = transport

    def is_configured(self) -> bool:
        return bool(self.base_url)

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        vectors: list[list[float]] = []
        for text in texts:
            data = _post_with_retries(
                f"{self.base_url}/api/embeddings",
                {"Content-Type": "application/json"},
                {"model": self.model_name, "prompt": text[:8000]},
                self.timeout_seconds,
                1,
                "ollama",
                self._transport,
            )
            vec = [float(v) for v in data.get("embedding", [])]
            vectors.append(vec)
        return vectors
