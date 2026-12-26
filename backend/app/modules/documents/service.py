"""Document validation, extraction, chunking, embedding, and retrieval service."""

from __future__ import annotations

import io
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from pypdf import PdfReader
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AppError
from app.db.models import Document, DocumentChunk, IngestionJob
from app.providers.local_hash import cosine_similarity
from app.providers.registry import get_embedding_provider
from app.providers.storage import LocalObjectStorage

ALLOWED_EXTENSIONS = {".pdf", ".txt", ".md"}
ALLOWED_MIME_PREFIXES = {
    ".pdf": {"application/pdf", "application/octet-stream"},
    ".txt": {"text/plain", "application/octet-stream"},
    ".md": {"text/markdown", "text/plain", "application/octet-stream"},
}
_FILENAME_SAFE_RE = re.compile(r"[^A-Za-z0-9._\- ()]+")


def sanitize_filename(filename: str) -> str:
    base = Path(filename or "upload.txt").name
    cleaned = _FILENAME_SAFE_RE.sub("_", base).strip(" ._")
    return (cleaned or "document.txt")[:200]


def validate_document_upload(filename: str, mime_type: str, data: bytes) -> tuple[str, str]:
    """Validate extension, MIME type, file size, and basic magic signature."""
    settings = get_settings()
    safe_name = sanitize_filename(filename)
    ext = Path(safe_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise AppError(
            f"Unsupported file type '{ext}'. Allowed formats: PDF, TXT, MD.",
            code="unsupported_file_type",
            status_code=400,
        )
    if not data:
        raise AppError("Uploaded file is empty.", code="empty_file", status_code=400)
    if len(data) > settings.max_upload_bytes:
        raise AppError(
            f"File exceeds maximum allowed size of {settings.max_upload_mb} MB.",
            code="file_too_large",
            status_code=413,
        )

    normalized_mime = (mime_type or "application/octet-stream").split(";")[0].strip().lower()
    if normalized_mime not in ALLOWED_MIME_PREFIXES[ext]:
        raise AppError(
            f"MIME type '{normalized_mime}' does not match extension '{ext}'.",
            code="mime_mismatch",
            status_code=400,
        )

    if ext == ".pdf" and not data.startswith(b"%PDF-"):
        raise AppError(
            "File failed PDF signature verification (missing %PDF- header).",
            code="invalid_pdf_signature",
            status_code=400,
        )
    if ext in {".txt", ".md"} and b"\x00" in data[:1024]:
        raise AppError(
            "Text file appears to contain binary null bytes.",
            code="invalid_text_file",
            status_code=400,
        )
    return safe_name, ext


def extract_pages(data: bytes, ext: str) -> list[tuple[int, str]]:
    """Extract (page_number, text) tuples from PDF, TXT, or Markdown."""
    if ext == ".pdf":
        reader = PdfReader(io.BytesIO(data))
        pages: list[tuple[int, str]] = []
        for idx, page in enumerate(reader.pages, start=1):
            text = (page.extract_text() or "").strip()
            if text:
                pages.append((idx, text))
        return pages

    decoded = data.decode("utf-8", errors="replace").strip()
    return [(1, decoded)] if decoded else []


def chunk_pages(
    pages: list[tuple[int, str]],
    chunk_size: int | None = None,
    overlap: int | None = None,
) -> list[dict[str, Any]]:
    """Split extracted pages into overlapping character-bounded chunks with provenance."""
    settings = get_settings()
    size = max(200, chunk_size or settings.rag_chunk_size)
    ovlp = max(0, min(size // 2, overlap if overlap is not None else settings.rag_chunk_overlap))

    chunks: list[dict[str, Any]] = []
    chunk_idx = 0
    for page_num, raw_text in pages:
        normalized = re.sub(r"\s+", " ", raw_text).strip()
        if not normalized:
            continue
        start = 0
        while start < len(normalized):
            end = min(len(normalized), start + size)
            if end < len(normalized):
                boundary = normalized.rfind(". ", start + size // 2, end)
                if boundary == -1:
                    boundary = normalized.rfind(" ", start + size // 2, end)
                if boundary > start:
                    end = boundary + 1
            segment = normalized[start:end].strip()
            if segment:
                chunks.append(
                    {
                        "chunk_index": chunk_idx,
                        "page_number": page_num,
                        "text": segment,
                        "char_start": start,
                        "char_end": end,
                    }
                )
                chunk_idx += 1
            if end >= len(normalized):
                break
            start = max(start + 1, end - ovlp)
    return chunks


def ingest_document(db: Session, doc: Document) -> IngestionJob:
    """Extract text, chunk, embed, and store chunks for a single document."""
    job = IngestionJob(
        document_id=doc.id,
        status="processing",
        started_at=datetime.now(UTC),
    )
    doc.status = "processing"
    doc.error_message = None
    db.add(job)
    db.commit()
    db.refresh(job)

    try:
        storage = LocalObjectStorage()
        raw_bytes = storage.read(doc.storage_key)
        ext = Path(doc.filename).suffix.lower()
        pages = extract_pages(raw_bytes, ext)
        if not pages:
            raise ValueError("No extractable text was found in this document.")

        raw_chunks = chunk_pages(pages)
        if not raw_chunks:
            raise ValueError("Document produced zero chunks after text normalization.")

        embedder = get_embedding_provider()
        texts = [c["text"] for c in raw_chunks]
        vectors = embedder.embed_texts(texts)

        # Replace existing chunks idempotently on re-ingestion
        existing_chunks = db.scalars(
            select(DocumentChunk).where(DocumentChunk.document_id == doc.id)
        ).all()
        for existing in existing_chunks:
            db.delete(existing)
        db.flush()

        for chunk_data, vec in zip(raw_chunks, vectors, strict=True):
            db.add(
                DocumentChunk(
                    document_id=doc.id,
                    chunk_index=chunk_data["chunk_index"],
                    text=chunk_data["text"],
                    page_number=chunk_data["page_number"],
                    embedding=vec,
                    embedding_model=embedder.model_name,
                    metadata_json={
                        "filename": doc.filename,
                        "char_start": chunk_data["char_start"],
                        "char_end": chunk_data["char_end"],
                        "embedding_provider": embedder.provider_id,
                    },
                )
            )

        doc.status = "indexed"
        doc.page_count = len(pages)
        doc.chunk_count = len(raw_chunks)
        job.status = "completed"
        job.embedding_provider = embedder.provider_id
        job.embedding_model = embedder.model_name
        job.chunks_created = len(raw_chunks)
        job.completed_at = datetime.now(UTC)
        db.commit()
        db.refresh(job)
        return job
    except Exception as exc:
        doc.status = "failed"
        doc.error_message = str(exc)[:500]
        job.status = "failed"
        job.error = str(exc)[:500]
        job.completed_at = datetime.now(UTC)
        db.commit()
        db.refresh(job)
        return job


def retrieve_relevant_chunks(
    db: Session,
    owner_id: str,
    query: str,
    top_k: int = 5,
    document_ids: list[str] | None = None,
    min_score: float = 0.05,
) -> list[dict[str, Any]]:
    """Retrieve owner-scoped document chunks ranked by cosine similarity."""
    cleaned_query = (query or "").strip()
    if not cleaned_query:
        return []

    stmt = (
        select(DocumentChunk, Document)
        .join(Document, DocumentChunk.document_id == Document.id)
        .where(Document.owner_id == owner_id, Document.status == "indexed")
    )
    if document_ids:
        stmt = stmt.where(Document.id.in_(document_ids))

    rows = db.execute(stmt).all()
    if not rows:
        return []

    embedder = get_embedding_provider()
    query_vec = embedder.embed_texts([cleaned_query])[0]

    # Exact cosine similarity across candidate chunks (uses pgvector when available at scale)
    scored: list[tuple[float, DocumentChunk, Document]] = []
    query_terms = set(re.findall(r"[a-z0-9]{3,}", cleaned_query.lower()))

    for chunk, doc in rows:
        vec = chunk.embedding or []
        sim = cosine_similarity(query_vec, vec)
        # Light lexical overlap tie-breaker for short queries on hash embeddings
        if query_terms:
            chunk_terms = set(re.findall(r"[a-z0-9]{3,}", chunk.text.lower()))
            overlap = len(query_terms & chunk_terms) / len(query_terms)
            combined = 0.72 * sim + 0.28 * overlap
        else:
            combined = sim
        if combined >= min_score:
            scored.append((combined, chunk, doc))

    scored.sort(key=lambda item: item[0], reverse=True)
    results: list[dict[str, Any]] = []
    for score, chunk, doc in scored[: max(1, min(20, top_k))]:
        results.append(
            {
                "chunk_id": chunk.id,
                "document_id": doc.id,
                "filename": doc.filename,
                "page_number": chunk.page_number,
                "chunk_index": chunk.chunk_index,
                "score": round(float(score), 4),
                "text": chunk.text,
                "embedding_model": chunk.embedding_model,
            }
        )
    return results


def get_latest_ingestion_job(db: Session, document_id: str) -> IngestionJob | None:
    return db.scalar(
        select(IngestionJob)
        .where(IngestionJob.document_id == document_id)
        .order_by(desc(IngestionJob.created_at))
        .limit(1)
    )
