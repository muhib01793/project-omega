"""Chat completion, RAG citation grounding, models list, and conversations API."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.errors import AppError
from app.db.models import Conversation, Message, MessageSource, User
from app.db.session import get_db
from app.modules.audit.router import record_audit_event
from app.modules.documents.service import retrieve_relevant_chunks
from app.providers.base import ChatMessageInput, ProviderError
from app.providers.registry import get_chat_provider, list_provider_statuses

router = APIRouter(tags=["chat"])


class ModelInfoOut(BaseModel):
    provider: str
    display_name: str
    configured: bool
    active: bool
    model: str
    capabilities: dict[str, bool]
    capability_status: str
    setup_hint: str


class CreateConversationRequest(BaseModel):
    title: str = Field(default="New Research Chat", min_length=1, max_length=200)
    project_id: str | None = None


class CitationOut(BaseModel):
    chunk_id: str | None
    document_id: str | None
    filename: str
    page_number: int | None
    chunk_index: int | None
    score: float | None
    excerpt: str


class MessageOut(BaseModel):
    id: str
    role: str
    content: str
    provider: str | None
    model: str | None
    token_usage: dict[str, Any]
    created_at: datetime
    citations: list[CitationOut] = []


class ConversationOut(BaseModel):
    id: str
    title: str
    project_id: str | None
    created_at: datetime
    updated_at: datetime
    message_count: int = 0


class ConversationDetailOut(ConversationOut):
    messages: list[MessageOut]


class ChatCompletionRequest(BaseModel):
    conversation_id: str | None = None
    message: str = Field(min_length=1, max_length=12000)
    use_rag: bool = True
    document_ids: list[str] | None = None
    temperature: float = Field(default=0.2, ge=0.0, le=2.0)
    max_tokens: int = Field(default=1024, ge=32, le=4096)
    provider: str | None = None


class ChatCompletionResponse(BaseModel):
    conversation_id: str
    user_message: MessageOut
    assistant_message: MessageOut
    rag_used: bool
    supporting_sources_found: bool
    is_offline_test: bool
    warnings: list[str] = []


def _message_out(msg: Message) -> MessageOut:
    citations = [
        CitationOut(
            chunk_id=src.document_chunk_id,
            document_id=src.citation_metadata.get("document_id"),
            filename=str(src.citation_metadata.get("filename", "Unknown")),
            page_number=src.citation_metadata.get("page_number"),
            chunk_index=src.citation_metadata.get("chunk_index"),
            score=src.citation_metadata.get("score"),
            excerpt=str(src.citation_metadata.get("excerpt", "")),
        )
        for src in msg.sources
    ]
    return MessageOut(
        id=msg.id,
        role=msg.role,
        content=msg.content,
        provider=msg.provider,
        model=msg.model,
        token_usage=msg.token_usage,
        created_at=msg.created_at,
        citations=citations,
    )


@router.get("/models", response_model=list[ModelInfoOut])
def get_models(current_user: User = Depends(get_current_user)) -> list[ModelInfoOut]:
    _ = current_user
    return [ModelInfoOut(**item) for item in list_provider_statuses()]


@router.get("/conversations", response_model=list[ConversationOut])
def list_conversations(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ConversationOut]:
    convs = db.scalars(
        select(Conversation)
        .where(Conversation.user_id == current_user.id)
        .order_by(desc(Conversation.updated_at))
        .offset(offset)
        .limit(limit)
    ).all()
    return [
        ConversationOut(
            id=c.id,
            title=c.title,
            project_id=c.project_id,
            created_at=c.created_at,
            updated_at=c.updated_at,
            message_count=len(c.messages),
        )
        for c in convs
    ]


@router.post("/conversations", response_model=ConversationOut, status_code=status.HTTP_201_CREATED)
def create_conversation(
    payload: CreateConversationRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ConversationOut:
    conv = Conversation(
        user_id=current_user.id,
        title=payload.title.strip(),
        project_id=payload.project_id,
    )
    db.add(conv)
    db.commit()
    db.refresh(conv)
    return ConversationOut(
        id=conv.id,
        title=conv.title,
        project_id=conv.project_id,
        created_at=conv.created_at,
        updated_at=conv.updated_at,
        message_count=0,
    )


@router.get("/conversations/{conversation_id}", response_model=ConversationDetailOut)
def get_conversation(
    conversation_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ConversationDetailOut:
    conv = db.get(Conversation, conversation_id)
    if conv is None or conv.user_id != current_user.id:
        raise AppError("Conversation not found.", code="not_found", status_code=404)
    return ConversationDetailOut(
        id=conv.id,
        title=conv.title,
        project_id=conv.project_id,
        created_at=conv.created_at,
        updated_at=conv.updated_at,
        message_count=len(conv.messages),
        messages=[_message_out(m) for m in conv.messages],
    )


@router.delete("/conversations/{conversation_id}")
def delete_conversation(
    conversation_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    conv = db.get(Conversation, conversation_id)
    if conv is None or conv.user_id != current_user.id:
        raise AppError("Conversation not found.", code="not_found", status_code=404)
    db.delete(conv)
    db.commit()
    record_audit_event(
        db,
        user_id=current_user.id,
        action="conversation.deleted",
        resource_type="conversation",
        resource_id=conversation_id,
    )
    return {"status": "deleted", "id": conversation_id}


@router.post("/chat/completions", response_model=ChatCompletionResponse)
def chat_completion(
    payload: ChatCompletionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ChatCompletionResponse:
    # Verify provider availability first before persisting partial messages
    try:
        provider = get_chat_provider(payload.provider)
    except ProviderError as exc:
        raise AppError(exc.message, code=exc.code, status_code=exc.status_code) from exc

    if payload.conversation_id:
        conv = db.get(Conversation, payload.conversation_id)
        if conv is None or conv.user_id != current_user.id:
            raise AppError("Conversation not found.", code="not_found", status_code=404)
    else:
        title = payload.message.strip().splitlines()[0][:80] or "New Research Chat"
        conv = Conversation(user_id=current_user.id, title=title)
        db.add(conv)
        db.commit()
        db.refresh(conv)

    user_msg = Message(
        conversation_id=conv.id,
        role="user",
        content=payload.message.strip(),
        token_usage={},
    )
    db.add(user_msg)
    db.commit()
    db.refresh(user_msg)

    retrieved: list[dict[str, Any]] = []
    if payload.use_rag:
        retrieved = retrieve_relevant_chunks(
            db,
            owner_id=current_user.id,
            query=payload.message,
            top_k=5,
            document_ids=payload.document_ids,
        )

    base_system = (
        "You are a factual research assistant inside PROJECT Ω. "
        "Distinguish evidence from hypotheses, state limitations clearly, "
        "never claim AGI or scientifically proven discoveries without evidence, "
        "and cite [SOURCE N] references strictly when supported by provided excerpts."
    )
    if retrieved:
        source_blocks = [
            f"[SOURCE {idx}] ({item['filename']}, p.{item['page_number'] or 1}, "
            f"chunk {item['chunk_index']}, score {item['score']}): {item['text'][:550]}"
            for idx, item in enumerate(retrieved, start=1)
        ]
        system_prompt = base_system + "\n\nRetrieved Context:\n" + "\n".join(source_blocks)
    else:
        system_prompt = base_system
        if payload.use_rag:
            system_prompt += (
                "\n\nNo supporting chunks were found in the user's indexed documents "
                "for this query. Explicitly state that no uploaded source matched."
            )

    history = [
        ChatMessageInput(role=m.role, content=m.content)
        for m in conv.messages[-12:]
        if m.role in {"user", "assistant"}
    ]
    if not history or history[-1].content != user_msg.content:
        history.append(ChatMessageInput(role="user", content=user_msg.content))

    try:
        result = provider.generate(
            messages=history,
            temperature=payload.temperature,
            max_tokens=payload.max_tokens,
            system_prompt=system_prompt,
        )
    except ProviderError as exc:
        record_audit_event(
            db,
            user_id=current_user.id,
            action="chat.completion",
            resource_type="conversation",
            resource_id=conv.id,
            outcome="failure",
            metadata={"provider": exc.provider, "code": exc.code},
        )
        raise AppError(exc.message, code=exc.code, status_code=exc.status_code) from exc

    warnings = list(result.warnings)
    if payload.use_rag and not retrieved:
        warnings.append("No supporting indexed document chunks matched this query.")

    assistant_msg = Message(
        conversation_id=conv.id,
        role="assistant",
        content=result.content,
        provider=result.provider,
        model=result.model,
        token_usage=result.token_usage,
    )
    db.add(assistant_msg)
    db.flush()

    for item in retrieved:
        db.add(
            MessageSource(
                message_id=assistant_msg.id,
                document_chunk_id=item["chunk_id"],
                citation_metadata={
                    "document_id": item["document_id"],
                    "filename": item["filename"],
                    "page_number": item["page_number"],
                    "chunk_index": item["chunk_index"],
                    "score": item["score"],
                    "excerpt": item["text"][:320],
                },
            )
        )

    conv.updated_at = datetime.now(assistant_msg.created_at.tzinfo)
    db.commit()
    db.refresh(assistant_msg)

    record_audit_event(
        db,
        user_id=current_user.id,
        action="chat.completion",
        resource_type="conversation",
        resource_id=conv.id,
        metadata={
            "provider": result.provider,
            "model": result.model,
            "rag_chunks": len(retrieved),
            "total_tokens": result.token_usage.get("total_tokens", 0),
        },
    )

    return ChatCompletionResponse(
        conversation_id=conv.id,
        user_message=_message_out(user_msg),
        assistant_message=_message_out(assistant_msg),
        rag_used=payload.use_rag,
        supporting_sources_found=bool(retrieved),
        is_offline_test=result.is_offline_test,
        warnings=warnings,
    )
