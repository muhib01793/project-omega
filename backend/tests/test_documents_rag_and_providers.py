"""Tests for document upload validation, ingestion, retrieval, citations, and AI adapters."""

from __future__ import annotations

import json

import httpx
import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.providers.base import ChatMessageInput, ProviderError
from app.providers.gemini import GeminiEmbeddingProvider, GeminiProvider
from app.providers.ollama import OllamaProvider
from app.providers.openai_compat import OpenAICompatProvider
from app.providers.registry import get_chat_provider
from tests.conftest import auth_headers, register_user


def test_document_upload_validation_rejects_bad_files(client: TestClient) -> None:
    user = register_user(client, "docval@omega.test")
    headers = auth_headers(user)

    # Unsupported extension
    bad_ext = client.post(
        "/api/v1/documents",
        files={"file": ("evil.exe", b"MZ\x90\x00", "application/octet-stream")},
        headers=headers,
    )
    assert bad_ext.status_code == 400

    # Fake PDF magic signature
    fake_pdf = client.post(
        "/api/v1/documents",
        files={"file": ("fake.pdf", b"not a real pdf", "application/pdf")},
        headers=headers,
    )
    assert fake_pdf.status_code == 400
    assert fake_pdf.json()["error"]["code"] == "invalid_pdf_signature"

    # Empty TXT
    empty = client.post(
        "/api/v1/documents",
        files={"file": ("empty.txt", b"", "text/plain")},
        headers=headers,
    )
    assert empty.status_code == 400


def test_rag_ingest_retrieve_cite_and_delete(client: TestClient) -> None:
    user = register_user(client, "rag@omega.test")
    headers = auth_headers(user)

    content = (
        "Synthetic Research Memo: Project Omega evaluates sparse retrieval pipelines. "
        "Section 2: Lexical feature hashing uses 384 normalized dimensions for offline testing. "
        "Key limitation: hash embeddings do not perform deep semantic reasoning."
    ).encode("utf-8")

    up = client.post(
        "/api/v1/documents",
        files={"file": ("omega_memo.txt", content, "text/plain")},
        headers=headers,
    )
    assert up.status_code == 201
    doc_id = up.json()["id"]

    ing = client.post(f"/api/v1/documents/{doc_id}/ingest", headers=headers)
    assert ing.status_code == 200
    assert ing.json()["status"] == "indexed"
    assert ing.json()["chunk_count"] >= 1

    # Retrieval matches real chunk
    ret = client.post(
        "/api/v1/retrieval/query",
        json={"query": "How many normalized dimensions does lexical feature hashing use?", "top_k": 3},
        headers=headers,
    )
    assert ret.status_code == 200
    ret_body = ret.json()
    assert ret_body["found"] is True
    chunk_id = ret_body["results"][0]["chunk_id"]
    assert "384 normalized dimensions" in ret_body["results"][0]["text"]

    # Chat with RAG persists message and maps citation back to real chunk_id
    chat = client.post(
        "/api/v1/chat/completions",
        json={
            "message": "Summarize the lexical feature hashing dimensions and limitation.",
            "use_rag": True,
        },
        headers=headers,
    )
    assert chat.status_code == 200
    chat_body = chat.json()
    assert chat_body["supporting_sources_found"] is True
    assert chat_body["is_offline_test"] is True
    citations = chat_body["assistant_message"]["citations"]
    assert len(citations) >= 1
    assert any(c["chunk_id"] == chunk_id for c in citations)

    # Deletion removes document cleanly
    deleted = client.delete(f"/api/v1/documents/{doc_id}", headers=headers)
    assert deleted.status_code == 200
    assert client.get(f"/api/v1/documents/{doc_id}", headers=headers).status_code == 404


def test_mocked_provider_adapters() -> None:
    def gemini_handler(request: httpx.Request) -> httpx.Response:
        if "embedContent" in str(request.url):
            return httpx.Response(200, json={"embedding": {"values": [0.1, 0.2, 0.3]}})
        return httpx.Response(
            200,
            json={
                "candidates": [{"content": {"parts": [{"text": "Gemini mock reply"}]}}],
                "usageMetadata": {
                    "promptTokenCount": 10,
                    "candidatesTokenCount": 5,
                    "totalTokenCount": 15,
                },
            },
        )

    gemini = GeminiProvider(api_key="test-key", transport=httpx.MockTransport(gemini_handler))
    res = gemini.generate([ChatMessageInput(role="user", content="Hello")])
    assert res.content == "Gemini mock reply"
    assert res.token_usage["total_tokens"] == 15

    emb = GeminiEmbeddingProvider(
        api_key="test-key", dimension=3, transport=httpx.MockTransport(gemini_handler)
    )
    assert emb.embed_texts(["test"]) == [[0.1, 0.2, 0.3]]

    def openai_handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "model": "gpt-4o-mini",
                "choices": [{"message": {"content": "OpenAI mock reply"}}],
                "usage": {"prompt_tokens": 8, "completion_tokens": 4, "total_tokens": 12},
            },
        )

    openai_p = OpenAICompatProvider(
        api_key="sk-test", transport=httpx.MockTransport(openai_handler)
    )
    assert openai_p.generate([ChatMessageInput(role="user", content="Hi")]).content == "OpenAI mock reply"

    def ollama_handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode())
        assert body["stream"] is False
        return httpx.Response(
            200,
            json={"message": {"content": "Ollama mock reply"}, "prompt_eval_count": 4, "eval_count": 6},
        )

    ollama_p = OllamaProvider(transport=httpx.MockTransport(ollama_handler))
    o_res = ollama_p.generate([ChatMessageInput(role="user", content="Ping")])
    assert o_res.content == "Ollama mock reply"
    assert o_res.token_usage["total_tokens"] == 10


def test_unconfigured_provider_raises_honest_503(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_PROVIDER", "unconfigured")
    monkeypatch.setenv("ALLOW_DEMO_PROVIDER", "false")
    get_settings.cache_clear()
    try:
        with pytest.raises(ProviderError) as exc_info:
            get_chat_provider()
        assert exc_info.value.status_code == 503
    finally:
        monkeypatch.setenv("ALLOW_DEMO_PROVIDER", "true")
        get_settings.cache_clear()
