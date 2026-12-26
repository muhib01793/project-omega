"""Provider adapter interfaces and normalized types."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


class ProviderError(Exception):
    """Safe provider error suitable for returning to callers without leaking secrets."""

    def __init__(
        self,
        message: str,
        provider: str,
        code: str = "provider_error",
        status_code: int = 502,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.provider = provider
        self.code = code
        self.status_code = status_code


@dataclass
class ChatMessageInput:
    role: str
    content: str


@dataclass
class ChatCompletionResult:
    content: str
    provider: str
    model: str
    token_usage: dict[str, int] = field(default_factory=dict)
    is_offline_test: bool = False
    warnings: list[str] = field(default_factory=list)


@dataclass
class ProviderCapabilities:
    chat: bool = False
    vision: bool = False
    embeddings: bool = False
    speech: bool = False
    streaming: bool = False


class ChatModelProvider(ABC):
    """Abstract interface for text chat model providers."""

    provider_id: str
    model_name: str
    capability_status: str = "implemented"

    @abstractmethod
    def capabilities(self) -> ProviderCapabilities: ...

    @abstractmethod
    def is_configured(self) -> bool: ...

    @abstractmethod
    def generate(
        self,
        messages: list[ChatMessageInput],
        temperature: float = 0.2,
        max_tokens: int = 1024,
        system_prompt: str | None = None,
    ) -> ChatCompletionResult: ...


class VisionProvider(ABC):
    """Abstract interface for image analysis providers."""

    provider_id: str
    model_name: str

    @abstractmethod
    def is_configured(self) -> bool: ...

    @abstractmethod
    def analyze_image(
        self,
        image_bytes: bytes,
        mime_type: str,
        prompt: str,
    ) -> ChatCompletionResult: ...


class EmbeddingProvider(ABC):
    """Abstract interface for text embedding providers."""

    provider_id: str
    model_name: str
    dimension: int
    capability_status: str = "implemented"

    @abstractmethod
    def is_configured(self) -> bool: ...

    @abstractmethod
    def embed_texts(self, texts: list[str]) -> list[list[float]]: ...


class SpeechProvider(ABC):
    """Optional interface for speech-to-text / text-to-speech providers."""

    provider_id: str

    @abstractmethod
    def is_configured(self) -> bool: ...

    @abstractmethod
    def transcribe(self, audio_bytes: bytes, mime_type: str) -> str: ...


class ToolProvider(ABC):
    """Abstract interface for explicitly allowlisted internal/MCP tools."""

    name: str
    description: str
    requires_approval: bool = False

    @abstractmethod
    def schema(self) -> dict[str, Any]: ...

    @abstractmethod
    def invoke(self, arguments: dict[str, Any], context: dict[str, Any]) -> dict[str, Any]: ...
