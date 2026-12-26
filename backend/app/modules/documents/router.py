"""Document upload, ingestion, listing, deletion, and retrieval endpoints."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, File, Query, UploadFile, status
from pydantic import BaseModel, Field
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.errors import AppError
from app.db.models import Document, User
from app.db.session import get_db
from app.modules.audit.router import record_audit_event
from app.modules.documents.service import (
    get_latest_ingestion_job,
    ingest_document,
    retrieve_relevant_chunks,
    validate_document_upload,
)
from app.providers.storage import LocalObjectStorage

router = APIRouter(tags=["documents"])


class DocumentOut(BaseModel):
    id: str
    filename: str
    mime_type: str
    size_bytes: int
    checksum: str
    status: str
    page_count: int
    chunk_count: int
    error_message: str | None
    created_at: datetime
    updated_at: datetime
    latest_job: dict[str, Any] | None = None


class RetrievalQueryRequest(BaseModel):
    query: str = Field(min_length=2, max_length=2000)
    top_k: int = Field(default=5, ge=1, le=20)
    document_ids: list[str] | None = None


class RetrievalChunkOut(BaseModel):
    chunk_id: str
    document_id: str
    filename: str
    page_number: int | None
    chunk_index: int
    score: float
    text: str
    embedding_model: str | None


class RetrievalResponse(BaseModel):
    query: str
    results: list[RetrievalChunkOut]
    found: bool
    note: str


def _doc_out(db: Session, doc: Document) -> DocumentOut:
    job = get_latest_ingestion_job(db, doc.id)
    job_data = None
    if job is not None:
        job_data = {
            "id": job.id,
            "status": job.status,
            "embedding_provider": job.embedding_provider,
            "embedding_model": job.embedding_model,
            "chunks_created": job.chunks_created,
            "error": job.error,
            "completed_at": job.completed_at.isoformat() if job.completed_at else None,
        }
    return DocumentOut(
        id=doc.id,
        filename=doc.filename,
        mime_type=doc.mime_type,
        size_bytes=doc.size_bytes,
        checksum=doc.checksum,
        status=doc.status,
        page_count=doc.page_count,
        chunk_count=doc.chunk_count,
        error_message=doc.error_message,
        created_at=doc.created_at,
        updated_at=doc.updated_at,
        latest_job=job_data,
    )


@router.post("/documents", response_model=DocumentOut, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DocumentOut:
    settings = get_settings()
    data = await file.read(settings.max_upload_bytes + 1)
    safe_name, ext = validate_document_upload(
        file.filename or "upload.txt",
        file.content_type or "application/octet-stream",
        data,
    )
    storage = LocalObjectStorage()
    storage_key, checksum = storage.save(data, ext)

    doc = Document(
        owner_id=current_user.id,
        filename=safe_name,
        mime_type=(file.content_type or "application/octet-stream").split(";")[0].strip(),
        size_bytes=len(data),
        checksum=checksum,
        storage_key=storage_key,
        status="uploaded",
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    record_audit_event(
        db,
        user_id=current_user.id,
        action="document.uploaded",
        resource_type="document",
        resource_id=doc.id,
        metadata={"filename": doc.filename, "size_bytes": doc.size_bytes},
    )
    return _doc_out(db, doc)


@router.get("/documents", response_model=list[DocumentOut])
def list_documents(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[DocumentOut]:
    rows = db.scalars(
        select(Document)
        .where(Document.owner_id == current_user.id)
        .order_by(desc(Document.created_at))
        .offset(offset)
        .limit(limit)
    ).all()
    return [_doc_out(db, d) for d in rows]


@router.get("/documents/{document_id}", response_model=DocumentOut)
def get_document(
    document_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DocumentOut:
    doc = db.get(Document, document_id)
    if doc is None or doc.owner_id != current_user.id:
        raise AppError("Document not found.", code="not_found", status_code=404)
    return _doc_out(db, doc)


@router.post("/documents/{document_id}/ingest", response_model=DocumentOut)
def ingest_document_route(
    document_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DocumentOut:
    doc = db.get(Document, document_id)
    if doc is None or doc.owner_id != current_user.id:
        raise AppError("Document not found.", code="not_found", status_code=404)

    job = ingest_document(db, doc)
    record_audit_event(
        db,
        user_id=current_user.id,
        action="document.ingested",
        resource_type="document",
        resource_id=doc.id,
        outcome="success" if job.status == "completed" else "failure",
        metadata={"chunks_created": job.chunks_created, "embedding_model": job.embedding_model},
    )
    db.refresh(doc)
    return _doc_out(db, doc)


@router.delete("/documents/{document_id}")
def delete_document(
    document_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    doc = db.get(Document, document_id)
    if doc is None or doc.owner_id != current_user.id:
        raise AppError("Document not found.", code="not_found", status_code=404)

    storage = LocalObjectStorage()
    storage.delete(doc.storage_key)
    filename = doc.filename
    db.delete(doc)
    db.commit()
    record_audit_event(
        db,
        user_id=current_user.id,
        action="document.deleted",
        resource_type="document",
        resource_id=document_id,
        metadata={"filename": filename},
    )
    return {"status": "deleted", "id": document_id}


@router.post("/retrieval/query", response_model=RetrievalResponse)
def retrieval_query(
    payload: RetrievalQueryRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RetrievalResponse:
    matches = retrieve_relevant_chunks(
        db,
        owner_id=current_user.id,
        query=payload.query,
        top_k=payload.top_k,
        document_ids=payload.document_ids,
    )
    if not matches:
        return RetrievalResponse(
            query=payload.query,
            results=[],
            found=False,
            note="No supporting indexed source chunks were found for this query.",
        )
    return RetrievalResponse(
        query=payload.query,
        results=[RetrievalChunkOut(**m) for m in matches],
        found=True,
        note=f"Retrieved {len(matches)} matching chunk(s) scoped to your workspace.",
    )
