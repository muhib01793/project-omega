"""Provider factory and honest status registry."""

from __future__ import annotations

from typing import Any

from app.core.config import get_settings
from app.providers.base import ChatModelProvider, EmbeddingProvider, ProviderError, VisionProvider
from app.providers.gemini import GeminiEmbeddingProvider, GeminiProvider
from app.providers.local_hash import (
    DeterministicOfflineTestProvider,
    LocalLexicalHashEmbeddingProvider,
)
from app.providers.ollama import OllamaEmbeddingProvider, OllamaProvider
from app.providers.openai_compat import OpenAICompatProvider, OpenAIEmbeddingProvider


def get_chat_provider(provider_override: str | None = None) -> ChatModelProvider:
    """Resolve the active chat provider without silently faking unconfigured keys."""
    settings = get_settings()
    choice = (provider_override or settings.llm_provider or "unconfigured").strip().lower()

    if choice == "gemini":
        provider: ChatModelProvider = GeminiProvider(
            api_key=settings.gemini_api_key,
            model_name=settings.gemini_model,
            timeout_seconds=settings.provider_timeout_seconds,
            max_retries=settings.provider_max_retries,
        )
        if provider.is_configured():
            return provider
        raise ProviderError(
            "LLM_PROVIDER is set to 'gemini' but GEMINI_API_KEY is empty.",
            provider="gemini",
            code="provider_not_configured",
            status_code=503,
        )

    if choice == "openai":
        provider = OpenAICompatProvider(
            api_key=settings.openai_api_key,
            base_url=settings.openai_base_url,
            model_name=settings.openai_model,
            timeout_seconds=settings.provider_timeout_seconds,
            max_retries=settings.provider_max_retries,
        )
        if provider.is_configured():
            return provider
        raise ProviderError(
            "LLM_PROVIDER is set to 'openai' but OPENAI_API_KEY is empty.",
            provider="openai",
            code="provider_not_configured",
            status_code=503,
        )

    if choice == "ollama":
        return OllamaProvider(
            base_url=settings.ollama_base_url,
            model_name=settings.ollama_model,
            timeout_seconds=settings.provider_timeout_seconds,
        )

    if choice == "offline-test" and settings.allow_demo_provider:
        return DeterministicOfflineTestProvider()

    if choice == "unconfigured" and settings.allow_demo_provider:
        return DeterministicOfflineTestProvider()

    raise ProviderError(
        "No AI model provider is configured. Set LLM_PROVIDER (gemini, openai, or ollama) "
        "and credentials in backend .env, or set ALLOW_DEMO_PROVIDER=true for deterministic "
        "offline testing.",
        provider="unconfigured",
        code="provider_not_configured",
        status_code=503,
    )


def get_vision_provider() -> VisionProvider | None:
    """Return a configured vision-capable provider, or None if unavailable."""
    settings = get_settings()
    if settings.llm_provider == "gemini" and settings.gemini_api_key:
        return GeminiProvider(
            api_key=settings.gemini_api_key,
            model_name=settings.gemini_model,
            timeout_seconds=settings.provider_timeout_seconds,
        )
    if settings.llm_provider == "openai" and settings.openai_api_key:
        return OpenAICompatProvider(
            api_key=settings.openai_api_key,
            base_url=settings.openai_base_url,
            model_name=settings.openai_model,
            timeout_seconds=settings.provider_timeout_seconds,
        )
    return None


def get_embedding_provider() -> EmbeddingProvider:
    """Resolve the active embedding provider."""
    settings = get_settings()
    choice = (settings.embedding_provider or "local-hash").strip().lower()

    if choice == "gemini" and settings.gemini_api_key:
        return GeminiEmbeddingProvider(
            api_key=settings.gemini_api_key,
            model_name=settings.gemini_embedding_model,
            dimension=settings.embedding_dimension,
        )
    if choice == "openai" and settings.openai_api_key:
        return OpenAIEmbeddingProvider(
            api_key=settings.openai_api_key,
            base_url=settings.openai_base_url,
            model_name=settings.openai_embedding_model,
            dimension=settings.embedding_dimension,
        )
    if choice == "ollama":
        return OllamaEmbeddingProvider(
            base_url=settings.ollama_base_url,
            model_name=settings.ollama_embedding_model,
            dimension=settings.embedding_dimension,
        )
    return LocalLexicalHashEmbeddingProvider(
        model_name=settings.embedding_model or "local-lexical-hash-v1",
        dimension=settings.embedding_dimension,
    )


def list_provider_statuses() -> list[dict[str, Any]]:
    """Return honest runtime configuration status for all adapters (never exposes keys)."""
    settings = get_settings()
    gemini_ready = bool(settings.gemini_api_key.strip())
    openai_ready = bool(settings.openai_api_key.strip())
    ollama_configured = settings.llm_provider == "ollama"

    return [
        {
            "provider": "gemini",
            "display_name": "Google Gemini API",
            "configured": gemini_ready,
            "active": settings.llm_provider == "gemini" and gemini_ready,
            "model": settings.gemini_model,
            "capabilities": {"chat": True, "vision": True, "embeddings": True, "speech": False},
            "capability_status": "implemented" if gemini_ready else "unavailable",
            "setup_hint": "Set LLM_PROVIDER=gemini and GEMINI_API_KEY in backend .env.",
        },
        {
            "provider": "openai",
            "display_name": "OpenAI-Compatible API",
            "configured": openai_ready,
            "active": settings.llm_provider == "openai" and openai_ready,
            "model": settings.openai_model,
            "capabilities": {"chat": True, "vision": True, "embeddings": True, "speech": False},
            "capability_status": "implemented" if openai_ready else "unavailable",
            "setup_hint": "Set LLM_PROVIDER=openai, OPENAI_API_KEY (and optional OPENAI_BASE_URL).",
        },
        {
            "provider": "ollama",
            "display_name": "Ollama (Local Inference)",
            "configured": ollama_configured,
            "active": ollama_configured,
            "model": settings.ollama_model,
            "capabilities": {"chat": True, "vision": False, "embeddings": True, "speech": False},
            "capability_status": "experimental",
            "setup_hint": "Run Ollama locally and set LLM_PROVIDER=ollama in backend .env.",
        },
        {
            "provider": "offline-test",
            "display_name": "Deterministic Offline Test Adapter (Not an LLM)",
            "configured": settings.allow_demo_provider,
            "active": settings.allow_demo_provider
            and settings.llm_provider in {"unconfigured", "offline-test"},
            "model": "deterministic-rag-extractive-v1",
            "capabilities": {"chat": True, "vision": False, "embeddings": False, "speech": False},
            "capability_status": "experimental" if settings.allow_demo_provider else "unavailable",
            "setup_hint": "Set ALLOW_DEMO_PROVIDER=true only for local testing without API keys.",
        },
        {
            "provider": "local-hash",
            "display_name": "Local Lexical Feature-Hash Embeddings",
            "configured": True,
            "active": settings.embedding_provider == "local-hash",
            "model": settings.embedding_model,
            "capabilities": {"chat": False, "vision": False, "embeddings": True, "speech": False},
            "capability_status": "experimental",
            "setup_hint": "Enabled offline by default; switch to gemini/openai/ollama for neural embeddings.",
        },
    ]
