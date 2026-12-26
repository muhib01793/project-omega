"""Audit logging service and read API."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.logging import redact_data
from app.db.models import AuditEvent, User
from app.db.session import get_db

router = APIRouter(prefix="/audit", tags=["audit"])


class AuditEventOut(BaseModel):
    id: str
    user_id: str | None
    actor_type: str
    action: str
    resource_type: str
    resource_id: str | None
    outcome: str
    metadata_redacted: dict[str, Any]
    created_at: datetime


def record_audit_event(
    db: Session,
    *,
    action: str,
    resource_type: str,
    resource_id: str | None = None,
    user_id: str | None = None,
    actor_type: str = "user",
    outcome: str = "success",
    metadata: dict[str, Any] | None = None,
) -> AuditEvent:
    """Persist a redacted audit event."""
    sanitized = redact_data(metadata or {})
    event = AuditEvent(
        user_id=user_id,
        actor_type=actor_type,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        outcome=outcome,
        metadata_redacted=sanitized if isinstance(sanitized, dict) else {"value": sanitized},
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


@router.get("", response_model=list[AuditEventOut])
def list_audit_events(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    action: str | None = Query(default=None),
    scope: str = Query(default="mine"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[AuditEventOut]:
    """List audit events scoped to the user (or globally for admins with scope=all)."""
    stmt = select(AuditEvent)
    if not (current_user.role == "admin" and scope == "all"):
        stmt = stmt.where(AuditEvent.user_id == current_user.id)
    if action:
        stmt = stmt.where(AuditEvent.action.ilike(f"%{action}%"))
    stmt = stmt.order_by(desc(AuditEvent.created_at)).offset(offset).limit(limit)
    rows = db.scalars(stmt).all()
    return [
        AuditEventOut(
            id=r.id,
            user_id=r.user_id,
            actor_type=r.actor_type,
            action=r.action,
            resource_type=r.resource_type,
            resource_id=r.resource_id,
            outcome=r.outcome,
            metadata_redacted=r.metadata_redacted,
            created_at=r.created_at,
        )
        for r in rows
    ]
