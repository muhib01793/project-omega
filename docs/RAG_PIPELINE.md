# RAG Pipeline — PROJECT Ω

## Supported Upload Formats
- `.pdf` (validated `%PDF-` magic header, page-by-page extraction via `pypdf`)
- `.txt` (validated UTF-8 text without null bytes)
- `.md` (validated UTF-8 Markdown without null bytes)

## Pipeline Stages
1. **Upload Validation** — Extension allowlist, MIME type consistency check, size cap (`MAX_UPLOAD_MB`), magic signature check, filename sanitization.
2. **Confined Storage** — Saved under random UUID key inside `LOCAL_STORAGE_PATH` with path-traversal guard (`Path.relative_to`) and SHA-256 checksum. Never executed.
3. **Text Extraction** — Page-numbered extraction preserving document provenance.
4. **Chunking** — Configurable overlapping segments (`RAG_CHUNK_SIZE=900`, `RAG_CHUNK_OVERLAP=150`) preferring sentence/word boundaries.
5. **Embedding** — Active `EmbeddingProvider` (`local-hash` offline lexical feature hashing by default, or neural embeddings via Gemini/OpenAI/Ollama).
6. **Storage** — Stored in `document_chunks` using `PortableEmbedding(384)` (`pgvector` on PostgreSQL, JSON array on SQLite).
7. **Retrieval** — Owner-scoped cosine similarity ranking (with light lexical tie-breaker for short queries). Returns explicit `found: false` when no chunk meets threshold.
8. **Citation Persistence** — `message_sources` records exact `document_chunk_id`, filename, page number, chunk index, score, and excerpt.
9. **Deletion** — Deletes original file on disk and cascades deletion to all derived chunks and ingestion jobs.

## Known Limitation
Default `local-lexical-hash-v1` embeddings capture token/character n-gram overlap deterministically without GPU or downloads, but are **not** deep neural semantic embeddings. Switch `EMBEDDING_PROVIDER` to `gemini`, `openai`, or `ollama` for semantic retrieval.
