"""Bounded research agent workflow with state machine, tool allowlist, approval gate & audit."""

from __future__ import annotations

import time
from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.errors import AppError
from app.core.logging import redact_data
from app.db.models import (
    AgentDefinition,
    AgentRun,
    AgentStep,
    ApprovalRequest,
    ResearchProject,
    ResearchReport,
    ToolInvocation,
    User,
)
from app.db.session import get_db
from app.modules.audit.router import record_audit_event
from app.modules.documents.service import retrieve_relevant_chunks
from app.providers.base import ChatMessageInput, ProviderError
from app.providers.registry import get_chat_provider

router = APIRouter(prefix="/agents", tags=["agents"])

# Default-deny approved internal tool catalog
APPROVED_TOOLS: dict[str, dict[str, Any]] = {
    "retrieve_documents": {
        "description": "Search the caller's own indexed documents for grounded evidence chunks.",
        "requires_approval": False,
        "args_schema": {"query": "string", "top_k": "integer (1-8)"},
    },
    "check_citation_coverage": {
        "description": "Inspect extracted evidence chunks and flag unsupported draft claims.",
        "requires_approval": False,
        "args_schema": {"chunks_count": "integer"},
    },
    "publish_project_report": {
        "description": "Persist the drafted research brief into a project's report archive.",
        "requires_approval": True,
        "args_schema": {"project_id": "string", "title": "string"},
    },
}

DEFAULT_AGENT_ROLES = [
    {
        "name": "research_planner",
        "role": "Research Planner",
        "description": "Decomposes a research goal into bounded sub-questions and retrieval queries.",
        "allowed_tools": [],
    },
    {
        "name": "evidence_extractor",
        "role": "Evidence Extractor",
        "description": "Calls the approved retrieve_documents tool to gather cited source chunks.",
        "allowed_tools": ["retrieve_documents"],
    },
    {
        "name": "critic_verifier",
        "role": "Critic / Verifier",
        "description": "Checks citation coverage, flags missing evidence, and states limitations.",
        "allowed_tools": ["check_citation_coverage"],
    },
    {
        "name": "report_writer",
        "role": "Report Writer",
        "description": (
            "Drafts a structured research brief. Saving to a project requires human approval."
        ),
        "allowed_tools": ["publish_project_report"],
    },
]


def ensure_default_agents(db: Session) -> None:
    """Seed the 4 bounded MVP agent definitions idempotently."""
    for item in DEFAULT_AGENT_ROLES:
        exists = db.scalar(select(AgentDefinition).where(AgentDefinition.name == item["name"]))
        if exists is None:
            db.add(
                AgentDefinition(
                    name=item["name"],
                    role=item["role"],
                    description=item["description"],
                    allowed_tools=item["allowed_tools"],
                    configuration={"bounded": True, "external_network": False},
                    enabled=True,
                )
            )
    db.commit()


class StartAgentRunRequest(BaseModel):
    goal: str = Field(min_length=5, max_length=2000)
    project_id: str | None = None
    allowed_tools: list[str] = Field(
        default_factory=lambda: [
            "retrieve_documents",
            "check_citation_coverage",
            "publish_project_report",
        ]
    )
    max_steps: int = Field(default=6, ge=1, le=12)
    max_runtime_seconds: int = Field(default=120, ge=10, le=300)
    max_token_budget: int = Field(default=6000, ge=256, le=32000)
    require_approval_for_report: bool = True
    document_ids: list[str] | None = None


class ApproveRunRequest(BaseModel):
    approved: bool = True
    note: str = Field(default="", max_length=1000)


def _serialize_run(run: AgentRun) -> dict[str, Any]:
    return {
        "id": run.id,
        "owner_id": run.owner_id,
        "project_id": run.project_id,
        "workflow_name": run.workflow_name,
        "status": run.status,
        "goal": run.goal,
        "budget": run.budget,
        "usage": run.usage,
        "allowed_tools": run.allowed_tools,
        "result_summary": run.result_summary,
        "draft_report": run.draft_report,
        "error_message": run.error_message,
        "cancel_requested": run.cancel_requested,
        "started_at": run.started_at,
        "completed_at": run.completed_at,
        "created_at": run.created_at,
        "steps": [
            {
                "id": s.id,
                "sequence": s.sequence,
                "agent_name": s.agent_name,
                "action": s.action,
                "input_summary": s.input_summary,
                "output_summary": s.output_summary,
                "status": s.status,
                "duration_ms": s.duration_ms,
                "created_at": s.created_at,
            }
            for s in run.steps
        ],
        "tool_invocations": [
            {
                "id": t.id,
                "step_id": t.step_id,
                "tool_name": t.tool_name,
                "arguments_redacted": t.arguments_redacted,
                "result_summary": t.result_summary,
                "approval_status": t.approval_status,
                "created_at": t.created_at,
            }
            for t in run.tool_invocations
        ],
    }


def _execute_bounded_workflow(
    db: Session,
    run: AgentRun,
    owner: User,
    document_ids: list[str] | None,
    require_approval_for_report: bool,
) -> None:
    """Execute the 4-role bounded state machine synchronously with strict budget checks."""
    settings = get_settings()
    start_clock = time.monotonic()
    run.status = "running"
    run.started_at = datetime.now(UTC)
    db.commit()

    max_steps = min(int(run.budget.get("max_steps", 6)), settings.agent_max_steps)
    max_runtime = min(
        int(run.budget.get("max_runtime_seconds", 120)), settings.agent_max_runtime_seconds
    )
    max_tokens = min(
        int(run.budget.get("max_token_budget", 6000)), settings.agent_max_token_budget
    )
    tokens_used = 0
    steps_used = 0

    def _check_budget_and_cancel() -> str | None:
        db.refresh(run)
        if run.cancel_requested:
            return "cancelled"
        if steps_used >= max_steps:
            return "max_steps_exceeded"
        if (time.monotonic() - start_clock) >= max_runtime:
            return "timeout_exceeded"
        if tokens_used >= max_tokens:
            return "token_budget_exceeded"
        return None

    # Step 1: Research Planner
    halt = _check_budget_and_cancel()
    if halt:
        run.status = "cancelled" if halt == "cancelled" else "failed"
        run.error_message = f"Halted before planning: {halt}"
        run.completed_at = datetime.now(UTC)
        db.commit()
        return

    t0 = time.monotonic()
    sub_questions = [
        f"What uploaded evidence directly addresses: {run.goal[:140]}?",
        "What methodological limitations, gaps, or conflicting claims exist?",
    ]
    step1 = AgentStep(
        run_id=run.id,
        sequence=1,
        agent_name="Research Planner",
        action="decompose_goal",
        input_summary=run.goal[:300],
        output_summary=f"Created {len(sub_questions)} bounded sub-questions for retrieval.",
        status="completed",
        duration_ms=max(1, int((time.monotonic() - t0) * 1000)),
    )
    db.add(step1)
    steps_used += 1
    db.commit()

    # Step 2: Evidence Extractor (allowlisted tool check)
    halt = _check_budget_and_cancel()
    if halt:
        run.status = "cancelled" if halt == "cancelled" else "failed"
        run.error_message = f"Halted before retrieval: {halt}"
        run.completed_at = datetime.now(UTC)
        db.commit()
        return

    t0 = time.monotonic()
    chunks: list[dict[str, Any]] = []
    if "retrieve_documents" in run.allowed_tools:
        chunks = retrieve_relevant_chunks(
            db,
            owner_id=owner.id,
            query=run.goal,
            top_k=5,
            document_ids=document_ids,
        )
        inv_status = "auto_allowed"
        inv_summary = f"Retrieved {len(chunks)} source chunk(s) from owner workspace."
    else:
        inv_status = "denied"
        inv_summary = "Tool 'retrieve_documents' is not in this run's allowlist."

    step2 = AgentStep(
        run_id=run.id,
        sequence=2,
        agent_name="Evidence Extractor",
        action="retrieve_documents",
        input_summary=f"query='{run.goal[:160]}', top_k=5",
        output_summary=inv_summary,
        status="completed" if inv_status == "auto_allowed" else "skipped",
        duration_ms=max(1, int((time.monotonic() - t0) * 1000)),
    )
    db.add(step2)
    db.flush()
    db.add(
        ToolInvocation(
            run_id=run.id,
            step_id=step2.id,
            tool_name="retrieve_documents",
            arguments_redacted=redact_data({"query": run.goal[:160], "top_k": 5}),
            result_summary=inv_summary,
            approval_status=inv_status,
        )
    )
    steps_used += 1
    db.commit()

    # Step 3: Critic / Verifier
    halt = _check_budget_and_cancel()
    if halt:
        run.status = "cancelled" if halt == "cancelled" else "failed"
        run.error_message = f"Halted before critique: {halt}"
        run.completed_at = datetime.now(UTC)
        db.commit()
        return

    t0 = time.monotonic()
    unique_docs = sorted({c["filename"] for c in chunks})
    if chunks:
        critique = (
            f"Found {len(chunks)} chunk(s) across {len(unique_docs)} document(s) "
            f"({', '.join(unique_docs[:4])}). Findings require human review before "
            "treating any claim as established evidence."
        )
    else:
        critique = (
            "No supporting indexed documents matched this goal. Any synthesis below "
            "must be labeled as unsupported / exploratory proposal only."
        )
    critic_allowed = "check_citation_coverage" in run.allowed_tools
    step3 = AgentStep(
        run_id=run.id,
        sequence=3,
        agent_name="Critic / Verifier",
        action="check_citation_coverage",
        input_summary=f"chunks_count={len(chunks)}",
        output_summary=critique,
        status="completed",
        duration_ms=max(1, int((time.monotonic() - t0) * 1000)),
    )
    db.add(step3)
    db.flush()
    db.add(
        ToolInvocation(
            run_id=run.id,
            step_id=step3.id,
            tool_name="check_citation_coverage",
            arguments_redacted={"chunks_count": len(chunks)},
            result_summary=critique[:300],
            approval_status="auto_allowed" if critic_allowed else "denied",
        )
    )
    steps_used += 1
    db.commit()

    # Step 4: Report Writer (uses configured provider if available, else explicit extractive brief)
    halt = _check_budget_and_cancel()
    if halt:
        run.status = "cancelled" if halt == "cancelled" else "failed"
        run.error_message = f"Halted before report drafting: {halt}"
        run.completed_at = datetime.now(UTC)
        db.commit()
        return

    t0 = time.monotonic()
    citations = [
        {
            "chunk_id": c["chunk_id"],
            "document_id": c["document_id"],
            "filename": c["filename"],
            "page_number": c["page_number"],
            "chunk_index": c["chunk_index"],
            "score": c["score"],
            "excerpt": c["text"][:280],
        }
        for c in chunks
    ]

    brief_source = "extractive-offline"
    try:
        provider = get_chat_provider()
        ctx = "\n".join(
            f"[SOURCE {i}] ({c['filename']}, p.{c['page_number'] or 1}): {c['text'][:400]}"
            for i, c in enumerate(chunks, start=1)
        )
        completion = provider.generate(
            messages=[
                ChatMessageInput(
                    role="user",
                    content=(
                        f"Draft a concise, evidence-grounded research brief for: {run.goal}\n"
                        "Include sections: Summary, Evidence, Limitations, Recommended Next Steps."
                    ),
                )
            ],
            system_prompt=(
                "You are the Report Writer agent in PROJECT Ω. Cite [SOURCE N] only when "
                "supported. Do not fabricate citations.\n" + (ctx or "No matching chunks found.")
            ),
            max_tokens=min(900, max_tokens - tokens_used),
        )
        brief_content = completion.content
        tokens_used += int(completion.token_usage.get("total_tokens", 0))
        brief_source = f"{completion.provider}/{completion.model}"
    except ProviderError:
        evidence_lines = (
            "\n".join(
                f"- [SOURCE {i}] `{c['filename']}` (p.{c['page_number'] or 1}, "
                f"score {c['score']}): {c['text'][:240]}..."
                for i, c in enumerate(chunks, start=1)
            )
            if chunks
            else "- No supporting indexed documents matched the goal."
        )
        brief_content = (
            f"## Research Brief (Extractive Draft — No Live LLM Configured)\n\n"
            f"**Goal:** {run.goal}\n\n"
            f"### Evidence Retrieved\n{evidence_lines}\n\n"
            f"### Critique & Limitations\n{critique}\n\n"
            f"### Next Steps\nReview cited chunks manually and configure an LLM provider "
            f"in `.env` for synthesized prose."
        )

    draft_report = {
        "title": f"Agent Brief: {run.goal[:80]}",
        "content": brief_content,
        "citations": citations,
        "generated_by": brief_source,
        "requires_human_review": True,
    }

    step4 = AgentStep(
        run_id=run.id,
        sequence=4,
        agent_name="Report Writer",
        action="draft_research_brief",
        input_summary=f"citations={len(citations)}, generator={brief_source}",
        output_summary=f"Drafted brief ({len(brief_content)} chars) via {brief_source}.",
        status="completed",
        duration_ms=max(1, int((time.monotonic() - t0) * 1000)),
    )
    db.add(step4)
    db.flush()
    steps_used += 1

    run.draft_report = draft_report
    run.result_summary = brief_content[:500]
    run.usage = {
        "steps_used": steps_used,
        "tokens_used": tokens_used,
        "runtime_ms": int((time.monotonic() - start_clock) * 1000),
    }

    # Explicit human approval gate before saving report into research project
    if require_approval_for_report and "publish_project_report" in run.allowed_tools:
        run.status = "waiting_for_approval"
        db.add(
            ToolInvocation(
                run_id=run.id,
                step_id=step4.id,
                tool_name="publish_project_report",
                arguments_redacted={
                    "project_id": run.project_id,
                    "title": draft_report["title"],
                },
                result_summary="Paused at human approval gate prior to saving project report.",
                approval_status="pending_approval",
            )
        )
        db.add(
            ApprovalRequest(
                requester_id=owner.id,
                action_type="agent.publish_project_report",
                resource_type="agent_run",
                resource_id=run.id,
                payload_summary=(
                    f"Approve saving agent-drafted report '{draft_report['title']}' "
                    f"({len(citations)} citations)?"
                ),
                status="pending",
            )
        )
    else:
        run.status = "completed"
        run.completed_at = datetime.now(UTC)

    db.commit()


@router.get("")
def list_agent_definitions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    _ = current_user
    ensure_default_agents(db)
    defs = db.scalars(select(AgentDefinition).order_by(AgentDefinition.name)).all()
    return {
        "agents": [
            {
                "id": d.id,
                "name": d.name,
                "role": d.role,
                "description": d.description,
                "allowed_tools": d.allowed_tools,
                "enabled": d.enabled,
            }
            for d in defs
        ],
        "approved_tools": APPROVED_TOOLS,
        "state_machine": [
            "queued",
            "running",
            "waiting_for_approval",
            "completed",
            "failed",
            "cancelled",
        ],
    }


@router.get("/runs")
def list_agent_runs(
    limit: int = Query(default=30, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    runs = db.scalars(
        select(AgentRun)
        .where(AgentRun.owner_id == current_user.id)
        .order_by(desc(AgentRun.created_at))
        .limit(limit)
    ).all()
    return [_serialize_run(r) for r in runs]


@router.post("/runs", status_code=status.HTTP_201_CREATED)
def start_agent_run(
    payload: StartAgentRunRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    ensure_default_agents(db)
    if payload.project_id:
        proj = db.get(ResearchProject, payload.project_id)
        if proj is None or proj.owner_id != current_user.id:
            raise AppError("Research project not found.", code="not_found", status_code=404)

    # Default-deny: reject unknown or unapproved tools
    disallowed = [t for t in payload.allowed_tools if t not in APPROVED_TOOLS]
    if disallowed:
        record_audit_event(
            db,
            user_id=current_user.id,
            action="agent.tool_policy_denied",
            resource_type="agent_run",
            outcome="denied",
            metadata={"disallowed_tools": disallowed},
        )
        raise AppError(
            f"Disallowed tool(s) requested: {', '.join(disallowed)}.",
            code="tool_not_allowed",
            status_code=403,
        )

    settings = get_settings()
    budget = {
        "max_steps": min(payload.max_steps, settings.agent_max_steps),
        "max_runtime_seconds": min(
            payload.max_runtime_seconds, settings.agent_max_runtime_seconds
        ),
        "max_token_budget": min(payload.max_token_budget, settings.agent_max_token_budget),
    }
    run = AgentRun(
        owner_id=current_user.id,
        project_id=payload.project_id,
        goal=payload.goal.strip(),
        budget=budget,
        allowed_tools=payload.allowed_tools,
        status="queued",
    )
    db.add(run)
    db.commit()
    db.refresh(run)

    _execute_bounded_workflow(
        db=db,
        run=run,
        owner=current_user,
        document_ids=payload.document_ids,
        require_approval_for_report=payload.require_approval_for_report,
    )
    db.refresh(run)
    record_audit_event(
        db,
        user_id=current_user.id,
        actor_type="agent",
        action="agent.run_started",
        resource_type="agent_run",
        resource_id=run.id,
        metadata={"status": run.status, "budget": budget, "steps": len(run.steps)},
    )
    return _serialize_run(run)


@router.get("/runs/{run_id}")
def get_agent_run(
    run_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    run = db.get(AgentRun, run_id)
    if run is None or run.owner_id != current_user.id:
        raise AppError("Agent run not found.", code="not_found", status_code=404)
    return _serialize_run(run)


@router.post("/runs/{run_id}/cancel")
def cancel_agent_run(
    run_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    run = db.get(AgentRun, run_id)
    if run is None or run.owner_id != current_user.id:
        raise AppError("Agent run not found.", code="not_found", status_code=404)
    if run.status in {"completed", "failed", "cancelled"}:
        raise AppError(
            f"Run is already in terminal state '{run.status}'.",
            code="invalid_state",
            status_code=409,
        )
    run.cancel_requested = True
    run.status = "cancelled"
    run.completed_at = datetime.now(UTC)

    pending = db.scalars(
        select(ApprovalRequest).where(
            ApprovalRequest.resource_id == run.id, ApprovalRequest.status == "pending"
        )
    ).all()
    for req in pending:
        req.status = "rejected"
        req.reviewer_id = current_user.id
        req.review_note = "Agent run cancelled by owner."
        req.reviewed_at = datetime.now(UTC)

    db.commit()
    record_audit_event(
        db,
        user_id=current_user.id,
        action="agent.run_cancelled",
        resource_type="agent_run",
        resource_id=run.id,
    )
    db.refresh(run)
    return _serialize_run(run)


@router.post("/runs/{run_id}/approve")
def approve_agent_run(
    run_id: str,
    payload: ApproveRunRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    run = db.get(AgentRun, run_id)
    if run is None or run.owner_id != current_user.id:
        raise AppError("Agent run not found.", code="not_found", status_code=404)
    if run.status != "waiting_for_approval":
        raise AppError(
            f"Run is in state '{run.status}' and is not waiting for approval.",
            code="invalid_state",
            status_code=409,
        )

    now = datetime.now(UTC)
    pending_tools = db.scalars(
        select(ToolInvocation).where(
            ToolInvocation.run_id == run.id, ToolInvocation.approval_status == "pending_approval"
        )
    ).all()
    for inv in pending_tools:
        inv.approval_status = "approved" if payload.approved else "rejected"
        inv.result_summary = (
            "Approved by user; report archived."
            if payload.approved
            else "Rejected by user; report was not saved to project."
        )

    pending_reqs = db.scalars(
        select(ApprovalRequest).where(
            ApprovalRequest.resource_id == run.id, ApprovalRequest.status == "pending"
        )
    ).all()
    for req in pending_reqs:
        req.status = "approved" if payload.approved else "rejected"
        req.reviewer_id = current_user.id
        req.review_note = payload.note
        req.reviewed_at = now

    saved_report_id: str | None = None
    if payload.approved and run.project_id and run.draft_report:
        proj = db.get(ResearchProject, run.project_id)
        if proj is not None and proj.owner_id == current_user.id:
            rep = ResearchReport(
                project_id=proj.id,
                title=str(run.draft_report.get("title", "Agent Research Brief"))[:250],
                content=str(run.draft_report.get("content", "")),
                citations=list(run.draft_report.get("citations", [])),
                status="pending_review",
                version=len(proj.reports) + 1,
            )
            db.add(rep)
            db.flush()
            saved_report_id = rep.id

    run.status = "completed"
    run.completed_at = now
    db.commit()

    record_audit_event(
        db,
        user_id=current_user.id,
        action="agent.run_approved" if payload.approved else "agent.run_approval_rejected",
        resource_type="agent_run",
        resource_id=run.id,
        metadata={"approved": payload.approved, "saved_report_id": saved_report_id},
    )
    db.refresh(run)
    data = _serialize_run(run)
    data["saved_report_id"] = saved_report_id
    return data
