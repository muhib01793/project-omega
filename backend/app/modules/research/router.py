"""Research workbench API (OMNI Science Lab): projects, sources, hypotheses, notes, reports."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.errors import AppError
from app.db.models import (
    Document,
    Hypothesis,
    ResearchNote,
    ResearchProject,
    ResearchReport,
    ResearchSource,
    User,
)
from app.db.session import get_db
from app.modules.audit.router import record_audit_event

router = APIRouter(prefix="/research", tags=["research"])


class ProjectCreate(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    description: str = Field(default="", max_length=4000)
    research_question: str = Field(default="", max_length=2000)


class ProjectUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=200)
    description: str | None = Field(default=None, max_length=4000)
    research_question: str | None = Field(default=None, max_length=2000)
    status: str | None = Field(default=None, pattern="^(active|review|archived)$")
    reproducibility_checklist: dict[str, bool] | None = None


class SourceCreate(BaseModel):
    document_id: str | None = None
    external_url: str | None = Field(default=None, max_length=1000)
    title: str = Field(min_length=2, max_length=300)
    authors: str = Field(default="", max_length=400)
    publication_date: str | None = Field(default=None, max_length=32)
    source_type: str = Field(
        default="document", pattern="^(document|paper|dataset|web|synthetic)$"
    )
    metadata: dict[str, Any] = Field(default_factory=dict)


class HypothesisCreate(BaseModel):
    statement: str = Field(min_length=5, max_length=2000)
    rationale: str = Field(default="", max_length=4000)
    predictions: str = Field(default="", max_length=4000)
    limitations: str = Field(default="", max_length=2000)
    origin: str = Field(default="human", pattern="^(human|ai_assisted_proposal)$")


class HypothesisUpdate(BaseModel):
    status: str | None = Field(
        default=None, pattern="^(proposed|testing|supported|refuted|inconclusive)$"
    )
    review_status: str | None = Field(
        default=None, pattern="^(unreviewed|pending_review|human_reviewed)$"
    )
    limitations: str | None = None


class NoteCreate(BaseModel):
    content: str = Field(min_length=1, max_length=8000)


class ReportCreate(BaseModel):
    title: str = Field(min_length=2, max_length=250)
    content: str = Field(min_length=1, max_length=50000)
    citations: list[dict[str, Any]] = Field(default_factory=list)
    status: str = Field(default="draft", pattern="^(draft|pending_review|human_reviewed)$")


def _get_owned_project(db: Session, project_id: str, owner_id: str) -> ResearchProject:
    project = db.get(ResearchProject, project_id)
    if project is None or project.owner_id != owner_id:
        raise AppError("Research project not found.", code="not_found", status_code=404)
    return project


def _project_summary(p: ResearchProject) -> dict[str, Any]:
    return {
        "id": p.id,
        "title": p.title,
        "description": p.description,
        "research_question": p.research_question,
        "status": p.status,
        "reproducibility_checklist": p.reproducibility_checklist,
        "counts": {
            "sources": len(p.sources),
            "hypotheses": len(p.hypotheses),
            "notes": len(p.notes),
            "reports": len(p.reports),
        },
        "created_at": p.created_at,
        "updated_at": p.updated_at,
    }


def _project_detail(p: ResearchProject) -> dict[str, Any]:
    data = _project_summary(p)
    data["sources"] = [
        {
            "id": s.id,
            "document_id": s.document_id,
            "external_url": s.external_url,
            "title": s.title,
            "authors": s.authors,
            "publication_date": s.publication_date,
            "source_type": s.source_type,
            "metadata": s.metadata_json,
            "created_at": s.created_at,
        }
        for s in p.sources
    ]
    data["hypotheses"] = [
        {
            "id": h.id,
            "statement": h.statement,
            "rationale": h.rationale,
            "predictions": h.predictions,
            "limitations": h.limitations,
            "status": h.status,
            "origin": h.origin,
            "review_status": h.review_status,
            "created_at": h.created_at,
        }
        for h in p.hypotheses
    ]
    data["notes"] = [
        {"id": n.id, "content": n.content, "author_id": n.author_id, "created_at": n.created_at}
        for n in p.notes
    ]
    data["reports"] = [
        {
            "id": r.id,
            "title": r.title,
            "content": r.content,
            "citations": r.citations,
            "status": r.status,
            "version": r.version,
            "created_at": r.created_at,
        }
        for r in p.reports
    ]
    return data


@router.get("/projects")
def list_projects(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    rows = db.scalars(
        select(ResearchProject)
        .where(ResearchProject.owner_id == current_user.id)
        .order_by(desc(ResearchProject.updated_at))
        .offset(offset)
        .limit(limit)
    ).all()
    return [_project_summary(p) for p in rows]


@router.post("/projects", status_code=status.HTTP_201_CREATED)
def create_project(
    payload: ProjectCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    project = ResearchProject(
        owner_id=current_user.id,
        title=payload.title.strip(),
        description=payload.description.strip(),
        research_question=payload.research_question.strip(),
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    record_audit_event(
        db,
        user_id=current_user.id,
        action="research.project_created",
        resource_type="research_project",
        resource_id=project.id,
        metadata={"title": project.title},
    )
    return _project_detail(project)


@router.get("/projects/{project_id}")
def get_project(
    project_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    project = _get_owned_project(db, project_id, current_user.id)
    return _project_detail(project)


@router.patch("/projects/{project_id}")
def update_project(
    project_id: str,
    payload: ProjectUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    project = _get_owned_project(db, project_id, current_user.id)
    if payload.title is not None:
        project.title = payload.title.strip()
    if payload.description is not None:
        project.description = payload.description.strip()
    if payload.research_question is not None:
        project.research_question = payload.research_question.strip()
    if payload.status is not None:
        project.status = payload.status
    if payload.reproducibility_checklist is not None:
        project.reproducibility_checklist = {
            **project.reproducibility_checklist,
            **payload.reproducibility_checklist,
        }
    project.updated_at = datetime.now(project.created_at.tzinfo)
    db.commit()
    db.refresh(project)
    return _project_detail(project)


@router.delete("/projects/{project_id}")
def delete_project(
    project_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    project = _get_owned_project(db, project_id, current_user.id)
    db.delete(project)
    db.commit()
    record_audit_event(
        db,
        user_id=current_user.id,
        action="research.project_deleted",
        resource_type="research_project",
        resource_id=project_id,
    )
    return {"status": "deleted", "id": project_id}


@router.post("/projects/{project_id}/sources", status_code=status.HTTP_201_CREATED)
def add_source(
    project_id: str,
    payload: SourceCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    project = _get_owned_project(db, project_id, current_user.id)
    if payload.document_id:
        doc = db.get(Document, payload.document_id)
        if doc is None or doc.owner_id != current_user.id:
            raise AppError("Referenced document not found.", code="not_found", status_code=404)
    src = ResearchSource(
        project_id=project.id,
        document_id=payload.document_id,
        external_url=payload.external_url,
        title=payload.title.strip(),
        authors=payload.authors.strip(),
        publication_date=payload.publication_date,
        source_type=payload.source_type,
        metadata_json=payload.metadata,
    )
    db.add(src)
    db.commit()
    db.refresh(src)
    return {
        "id": src.id,
        "title": src.title,
        "source_type": src.source_type,
        "authors": src.authors,
        "document_id": src.document_id,
        "external_url": src.external_url,
        "created_at": src.created_at,
    }


@router.post("/projects/{project_id}/hypotheses", status_code=status.HTTP_201_CREATED)
def add_hypothesis(
    project_id: str,
    payload: HypothesisCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    project = _get_owned_project(db, project_id, current_user.id)
    hyp = Hypothesis(
        project_id=project.id,
        statement=payload.statement.strip(),
        rationale=payload.rationale.strip(),
        predictions=payload.predictions.strip(),
        limitations=payload.limitations.strip(),
        origin=payload.origin,
    )
    db.add(hyp)
    db.commit()
    db.refresh(hyp)
    record_audit_event(
        db,
        user_id=current_user.id,
        action="research.hypothesis_created",
        resource_type="hypothesis",
        resource_id=hyp.id,
        metadata={"project_id": project.id, "origin": hyp.origin},
    )
    return {
        "id": hyp.id,
        "statement": hyp.statement,
        "rationale": hyp.rationale,
        "predictions": hyp.predictions,
        "limitations": hyp.limitations,
        "status": hyp.status,
        "origin": hyp.origin,
        "review_status": hyp.review_status,
        "created_at": hyp.created_at,
    }


@router.patch("/projects/{project_id}/hypotheses/{hypothesis_id}")
def update_hypothesis(
    project_id: str,
    hypothesis_id: str,
    payload: HypothesisUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    project = _get_owned_project(db, project_id, current_user.id)
    hyp = db.get(Hypothesis, hypothesis_id)
    if hyp is None or hyp.project_id != project.id:
        raise AppError("Hypothesis not found.", code="not_found", status_code=404)
    if payload.status is not None:
        hyp.status = payload.status
    if payload.review_status is not None:
        hyp.review_status = payload.review_status
    if payload.limitations is not None:
        hyp.limitations = payload.limitations
    db.commit()
    db.refresh(hyp)
    return {
        "id": hyp.id,
        "statement": hyp.statement,
        "status": hyp.status,
        "review_status": hyp.review_status,
        "limitations": hyp.limitations,
    }


@router.post("/projects/{project_id}/notes", status_code=status.HTTP_201_CREATED)
def add_note(
    project_id: str,
    payload: NoteCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    project = _get_owned_project(db, project_id, current_user.id)
    note = ResearchNote(project_id=project.id, author_id=current_user.id, content=payload.content)
    db.add(note)
    db.commit()
    db.refresh(note)
    return {"id": note.id, "content": note.content, "created_at": note.created_at}


@router.post("/projects/{project_id}/reports", status_code=status.HTTP_201_CREATED)
def add_report(
    project_id: str,
    payload: ReportCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    project = _get_owned_project(db, project_id, current_user.id)
    version = len(project.reports) + 1
    report = ResearchReport(
        project_id=project.id,
        title=payload.title.strip(),
        content=payload.content,
        citations=payload.citations,
        status=payload.status,
        version=version,
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    record_audit_event(
        db,
        user_id=current_user.id,
        action="research.report_created",
        resource_type="research_report",
        resource_id=report.id,
        metadata={"project_id": project.id, "version": version, "citations": len(report.citations)},
    )
    return {
        "id": report.id,
        "title": report.title,
        "content": report.content,
        "citations": report.citations,
        "status": report.status,
        "version": report.version,
        "created_at": report.created_at,
    }
