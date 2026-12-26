"""Knowledge graph nodes, edges, query & NetworkX analytics API."""

from __future__ import annotations

from typing import Any

import networkx as nx
from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.errors import AppError
from app.db.models import KnowledgeEdge, KnowledgeNode, User
from app.db.session import get_db
from app.modules.audit.router import record_audit_event

router = APIRouter(prefix="/knowledge", tags=["knowledge-graph"])


class NodeCreate(BaseModel):
    project_id: str | None = None
    node_type: str = Field(min_length=2, max_length=64)
    label: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=2000)
    source_reference: str = Field(default="", max_length=400)
    metadata: dict[str, Any] = Field(default_factory=dict)


class EdgeCreate(BaseModel):
    project_id: str | None = None
    source_node_id: str
    target_node_id: str
    relation_type: str = Field(min_length=2, max_length=80)
    confidence: float = Field(default=0.5, ge=0.0, le=1.0)
    source_reference: str = Field(default="", max_length=400)


@router.get("/nodes")
def list_nodes(
    project_id: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    stmt = select(KnowledgeNode).where(KnowledgeNode.owner_id == current_user.id)
    if project_id:
        stmt = stmt.where(KnowledgeNode.project_id == project_id)
    rows = db.scalars(stmt.order_by(desc(KnowledgeNode.created_at))).all()
    return [
        {
            "id": n.id,
            "project_id": n.project_id,
            "node_type": n.node_type,
            "label": n.label,
            "description": n.description,
            "source_reference": n.source_reference,
            "metadata": n.metadata_json,
            "created_at": n.created_at,
        }
        for n in rows
    ]


@router.post("/nodes", status_code=status.HTTP_201_CREATED)
def create_node(
    payload: NodeCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    node = KnowledgeNode(
        owner_id=current_user.id,
        project_id=payload.project_id,
        node_type=payload.node_type.strip().lower(),
        label=payload.label.strip(),
        description=payload.description.strip(),
        source_reference=payload.source_reference.strip(),
        metadata_json=payload.metadata,
    )
    db.add(node)
    db.commit()
    db.refresh(node)
    record_audit_event(
        db,
        user_id=current_user.id,
        action="knowledge.node_created",
        resource_type="knowledge_node",
        resource_id=node.id,
        metadata={"label": node.label, "type": node.node_type},
    )
    return {
        "id": node.id,
        "project_id": node.project_id,
        "node_type": node.node_type,
        "label": node.label,
        "description": node.description,
        "source_reference": node.source_reference,
        "created_at": node.created_at,
    }


@router.delete("/nodes/{node_id}")
def delete_node(
    node_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    node = db.get(KnowledgeNode, node_id)
    if node is None or node.owner_id != current_user.id:
        raise AppError("Knowledge node not found.", code="not_found", status_code=404)
    db.delete(node)
    db.commit()
    return {"status": "deleted", "id": node_id}


@router.post("/edges", status_code=status.HTTP_201_CREATED)
def create_edge(
    payload: EdgeCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    src = db.get(KnowledgeNode, payload.source_node_id)
    dst = db.get(KnowledgeNode, payload.target_node_id)
    if src is None or src.owner_id != current_user.id:
        raise AppError("Source node not found.", code="not_found", status_code=404)
    if dst is None or dst.owner_id != current_user.id:
        raise AppError("Target node not found.", code="not_found", status_code=404)
    if src.id == dst.id:
        raise AppError("Self-loop edges are not allowed.", code="invalid_edge", status_code=400)

    edge = KnowledgeEdge(
        owner_id=current_user.id,
        project_id=payload.project_id or src.project_id,
        source_node_id=src.id,
        target_node_id=dst.id,
        relation_type=payload.relation_type.strip().lower(),
        confidence=payload.confidence,
        source_reference=payload.source_reference.strip(),
    )
    db.add(edge)
    db.commit()
    db.refresh(edge)
    return {
        "id": edge.id,
        "source_node_id": edge.source_node_id,
        "target_node_id": edge.target_node_id,
        "relation_type": edge.relation_type,
        "confidence": edge.confidence,
        "source_reference": edge.source_reference,
    }


@router.get("/graph")
def get_graph(
    project_id: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    node_stmt = select(KnowledgeNode).where(KnowledgeNode.owner_id == current_user.id)
    edge_stmt = select(KnowledgeEdge).where(KnowledgeEdge.owner_id == current_user.id)
    if project_id:
        node_stmt = node_stmt.where(KnowledgeNode.project_id == project_id)
        edge_stmt = edge_stmt.where(KnowledgeEdge.project_id == project_id)

    nodes = db.scalars(node_stmt).all()
    edges = db.scalars(edge_stmt).all()

    g = nx.DiGraph()
    for n in nodes:
        g.add_node(n.id, label=n.label, node_type=n.node_type)
    for e in edges:
        if g.has_node(e.source_node_id) and g.has_node(e.target_node_id):
            g.add_edge(e.source_node_id, e.target_node_id, relation_type=e.relation_type)

    density = round(float(nx.density(g)), 4) if len(g.nodes) > 1 else 0.0
    components = int(nx.number_weakly_connected_components(g)) if len(g.nodes) > 0 else 0

    return {
        "nodes": [
            {
                "id": n.id,
                "project_id": n.project_id,
                "node_type": n.node_type,
                "label": n.label,
                "description": n.description,
                "source_reference": n.source_reference,
                "degree": int(g.degree(n.id)),
            }
            for n in nodes
        ],
        "edges": [
            {
                "id": e.id,
                "source_node_id": e.source_node_id,
                "target_node_id": e.target_node_id,
                "relation_type": e.relation_type,
                "confidence": e.confidence,
                "source_reference": e.source_reference,
            }
            for e in edges
        ],
        "stats": {
            "node_count": len(nodes),
            "edge_count": len(edges),
            "density": density,
            "connected_components": components,
        },
    }
