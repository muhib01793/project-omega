"""Local deterministic embedding provider and explicit offline test chat adapter.

Neither component claims to be a neural LLM or semantic model. The lexical
feature-hash embedder enables offline RAG indexing with zero external downloads,
while the offline test chat adapter is opt-in (ALLOW_DEMO_PROVIDER=true) strictly
for verifying end-to-end UI, persistence, and citation workflows without keys.
"""

from __future__ import annotations

import hashlib
import math
import re

from app.providers.base import (
    ChatCompletionResult,
    ChatMessageInput,
    ChatModelProvider,
    EmbeddingProvider,
    ProviderCapabilities,
)

_TOKEN_RE = re.compile(r"[a-z0-9]+")


def cosine_similarity(a: list[float], b: list[float]) -> float:
    """Compute cosine similarity between two float vectors."""
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b, strict=False))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


class LocalLexicalHashEmbeddingProvider(EmbeddingProvider):
    """Deterministic feature-hashing vector embedder (Experimental, CPU-only, offline)."""

    provider_id = "local-hash"
    capability_status = "experimental"

    def __init__(self, model_name: str = "local-lexical-hash-v1", dimension: int = 384) -> None:
        self.model_name = model_name
        self.dimension = max(64, min(2048, dimension))

    def is_configured(self) -> bool:
        return True

    def _embed_single(self, text: str) -> list[float]:
        vec = [0.0] * self.dimension
        tokens = _TOKEN_RE.findall((text or "").lower())
        if not tokens:
            return vec

        features: list[tuple[str, float]] = []
        for tok in tokens:
            features.append((f"w:{tok}", 1.0))
            if len(tok) >= 4:
                for i in range(len(tok) - 2):
                    features.append((f"c:{tok[i:i+3]}", 0.35))
        for i in range(len(tokens) - 1):
            features.append((f"b:{tokens[i]}_{tokens[i+1]}", 0.6))

        for feat, weight in features:
            digest = hashlib.blake2b(feat.encode("utf-8"), digest_size=8).digest()
            idx = int.from_bytes(digest[:4], "little") % self.dimension
            sign = 1.0 if (digest[4] & 1) == 0 else -1.0
            vec[idx] += sign * weight

        norm = math.sqrt(sum(v * v for v in vec))
        if norm > 0.0:
            vec = [round(v / norm, 6) for v in vec]
        return vec

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        return [self._embed_single(t) for t in texts]


class DeterministicOfflineTestProvider(ChatModelProvider):
    """Explicit opt-in non-LLM test adapter for verifying RAG citations & persistence."""

    provider_id = "offline-test"
    model_name = "deterministic-rag-extractive-v1"
    capability_status = "experimental"

    def capabilities(self) -> ProviderCapabilities:
        return ProviderCapabilities(chat=True, vision=False, embeddings=False)

    def is_configured(self) -> bool:
        return True

    def generate(
        self,
        messages: list[ChatMessageInput],
        temperature: float = 0.0,
        max_tokens: int = 1024,
        system_prompt: str | None = None,
    ) -> ChatCompletionResult:
        last_user = ""
        for msg in reversed(messages):
            if msg.role == "user":
                last_user = msg.content.strip()
                break

        has_context = bool(system_prompt and "[SOURCE" in system_prompt)
        if has_context and system_prompt:
            marker_lines = [
                line.strip()
                for line in system_prompt.splitlines()
                if line.strip().startswith("[SOURCE")
            ]
            summary = "\n".join(f"- {line}" for line in marker_lines[:5])
            content = (
                "**[Offline Test Mode — Not an AI Model]**\n\n"
                "No external LLM provider is configured. Below are verbatim retrieved "
                f"excerpts matching your query ({last_user[:160]}):\n\n"
                f"{summary}\n\n"
                "Configure `LLM_PROVIDER=gemini`, `openai`, or `ollama` in `.env` "
                "for synthesized model responses."
            )
        else:
            content = (
                "**[Offline Test Mode — Not an AI Model]**\n\n"
                "Your message was persisted successfully, and the chat pipeline is "
                "functioning, but no live AI model provider is configured.\n\n"
                f"Received prompt: \"{last_user[:240]}\"\n\n"
                "To enable real model responses, configure `LLM_PROVIDER` and API "
                "credentials in the backend `.env` file (see Settings → Provider Status)."
            )

        est_prompt = max(1, len((system_prompt or "") + last_user) // 4)
        est_comp = max(1, len(content) // 4)
        return ChatCompletionResult(
            content=content,
            provider=self.provider_id,
            model=self.model_name,
            token_usage={
                "prompt_tokens": est_prompt,
                "completion_tokens": est_comp,
                "total_tokens": est_prompt + est_comp,
            },
            is_offline_test=True,
            warnings=["Deterministic offline test mode active; output is not from an LLM."],
        )
