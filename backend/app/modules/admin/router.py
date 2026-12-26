"""Health check, dashboard real DB-backed summary, and admin system status API."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_admin
from app.core.config import get_settings
from app.core.rate_limit import rate_limiter
from app.db.models import (
    AgentRun,
    AuditEvent,
    Conversation,
    Document,
    ExperimentRun,
    KnowledgeEdge,
    KnowledgeNode,
    ResearchProject,
    SafetyIncident,
    User,
)
from app.db.session import check_db_connection, get_db
from app.db.types import HAS_PGVECTOR
from app.providers.registry import list_provider_statuses

router = APIRouter(tags=["system"])


@router.get("/health")
def health_check(db: Session = Depends(get_db)) -> dict[str, Any]:
    settings = get_settings()
    db_ok, dialect = check_db_connection(db)
    return {
        "status": "ok" if db_ok else "degraded",
        "app": settings.app_name,
        "version": settings.code_version,
        "environment": settings.app_env,
        "database": {"connected": db_ok, "dialect": dialect, "pgvector_installed": HAS_PGVECTOR},
        "timestamp": datetime.now(UTC).isoformat(),
    }


@router.get("/dashboard/summary")
def dashboard_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    uid = current_user.id
    counts = {
        "projects": int(
            db.scalar(
                select(func.count()).select_from(ResearchProject).where(ResearchProject.owner_id == uid)
            )
            or 0
        ),
        "conversations": int(
            db.scalar(
                select(func.count()).select_from(Conversation).where(Conversation.user_id == uid)
            )
            or 0
        ),
        "documents": int(
            db.scalar(select(func.count()).select_from(Document).where(Document.owner_id == uid))
            or 0
        ),
        "indexed_documents": int(
            db.scalar(
                select(func.count())
                .select_from(Document)
                .where(Document.owner_id == uid, Document.status == "indexed")
            )
            or 0
        ),
        "agent_runs": int(
            db.scalar(select(func.count()).select_from(AgentRun).where(AgentRun.owner_id == uid))
            or 0
        ),
        "experiments": int(
            db.scalar(
                select(func.count()).select_from(ExperimentRun).where(ExperimentRun.owner_id == uid)
            )
            or 0
        ),
        "knowledge_nodes": int(
            db.scalar(
                select(func.count()).select_from(KnowledgeNode).where(KnowledgeNode.owner_id == uid)
            )
            or 0
        ),
        "knowledge_edges": int(
            db.scalar(
                select(func.count()).select_from(KnowledgeEdge).where(KnowledgeEdge.owner_id == uid)
            )
            or 0
        ),
    }

    recent_projects = [
        {"id": p.id, "title": p.title, "status": p.status, "updated_at": p.updated_at}
        for p in db.scalars(
            select(ResearchProject)
            .where(ResearchProject.owner_id == uid)
            .order_by(desc(ResearchProject.updated_at))
            .limit(5)
        ).all()
    ]
    recent_conversations = [
        {"id": c.id, "title": c.title, "updated_at": c.updated_at}
        for c in db.scalars(
            select(Conversation)
            .where(Conversation.user_id == uid)
            .order_by(desc(Conversation.updated_at))
            .limit(5)
        ).all()
    ]
    recent_runs = [
        {"id": r.id, "goal": r.goal[:120], "status": r.status, "created_at": r.created_at}
        for r in db.scalars(
            select(AgentRun)
            .where(AgentRun.owner_id == uid)
            .order_by(desc(AgentRun.created_at))
            .limit(5)
        ).all()
    ]
    recent_experiments = [
        {
            "id": e.id,
            "name": e.name,
            "lab": e.lab,
            "status": e.status,
            "created_at": e.created_at,
        }
        for e in db.scalars(
            select(ExperimentRun)
            .where(ExperimentRun.owner_id == uid)
            .order_by(desc(ExperimentRun.created_at))
            .limit(5)
        ).all()
    ]
    db_ok, dialect = check_db_connection(db)
    return {
        "counts": counts,
        "recent_projects": recent_projects,
        "recent_conversations": recent_conversations,
        "recent_agent_runs": recent_runs,
        "recent_experiments": recent_experiments,
        "providers": list_provider_statuses(),
        "system": {
            "database_connected": db_ok,
            "database_dialect": dialect,
            "pgvector_installed": HAS_PGVECTOR,
        },
    }


@router.get("/admin/system-status")
def admin_system_status(
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    _ = admin_user
    settings = get_settings()
    db_ok, dialect = check_db_connection(db)
    return {
        "app": settings.app_name,
        "version": settings.code_version,
        "environment": settings.app_env,
        "database": {
            "connected": db_ok,
            "dialect": dialect,
            "pgvector_installed": HAS_PGVECTOR,
        },
        "storage": {"backend": settings.storage_backend, "max_upload_mb": settings.max_upload_mb},
        "rate_limiter": {
            "requests_per_minute": settings.rate_limit_requests_per_minute,
            "total_limited": rate_limiter.total_limited,
            "redis_configured": bool(settings.redis_url),
        },
        "totals": {
            "users": int(db.scalar(select(func.count()).select_from(User)) or 0),
            "projects": int(db.scalar(select(func.count()).select_from(ResearchProject)) or 0),
            "documents": int(db.scalar(select(func.count()).select_from(Document)) or 0),
            "agent_runs": int(db.scalar(select(func.count()).select_from(AgentRun)) or 0),
            "experiments": int(db.scalar(select(func.count()).select_from(ExperimentRun)) or 0),
            "audit_events": int(db.scalar(select(func.count()).select_from(AuditEvent)) or 0),
            "open_incidents": int(
                db.scalar(
                    select(func.count())
                    .select_from(SafetyIncident)
                    .where(SafetyIncident.status != "resolved")
                )
                or 0
            ),
        },
        "providers": list_provider_statuses(),
        "agent_limits": {
            "max_steps": settings.agent_max_steps,
            "max_runtime_seconds": settings.agent_max_runtime_seconds,
            "max_token_budget": settings.agent_max_token_budget,
        },
        "timestamp": datetime.now(UTC).isoformat(),
    }
