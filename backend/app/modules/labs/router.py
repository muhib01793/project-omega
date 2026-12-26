"""Research Labs API: catalog, Cognition planner, Perception vision gate, World simulations."""

from __future__ import annotations

import io
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import networkx as nx
from fastapi import APIRouter, Depends, File, Form, UploadFile, status
from PIL import Image
from pydantic import BaseModel, Field
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.errors import AppError
from app.db.models import CognitionPlan, ExperimentMetric, ExperimentRun, User
from app.db.session import get_db
from app.modules.audit.router import record_audit_event
from app.providers.base import ProviderError
from app.providers.registry import get_vision_provider

router = APIRouter(prefix="/labs", tags=["labs"])

LAB_CATALOG: list[dict[str, Any]] = [
    {
        "slug": "cognition",
        "name": "OMNI Cognition Lab",
        "subtitle": "Reasoning & Cognitive Architectures",
        "status": "experimental",
        "summary": (
            "Structured task decomposition planner and transparent observable execution trace "
            "(records actions, evidence, and checks — never hidden chain-of-thought)."
        ),
        "features": [
            {"name": "Structured task planner", "status": "implemented"},
            {"name": "Observable execution trace", "status": "implemented"},
            {"name": "Reasoning benchmark suite", "status": "planned"},
            {"name": "Long-term semantic memory graph", "status": "planned"},
        ],
    },
    {
        "slug": "perception",
        "name": "OMNI Perception Lab",
        "subtitle": "Multimodal Understanding",
        "status": "experimental",
        "summary": (
            "Validated image inspection and optional vision-model analysis when a vision-capable "
            "provider (Gemini or OpenAI) is configured."
        ),
        "features": [
            {"name": "Image upload validation & metadata", "status": "implemented"},
            {"name": "Vision model analysis (key-dependent)", "status": "experimental"},
            {"name": "Speech-to-text / audio transcription", "status": "planned"},
            {"name": "Video frame analysis", "status": "planned"},
        ],
    },
    {
        "slug": "agents",
        "name": "OMNI Agent Lab",
        "subtitle": "Tool-Using Bounded Agents",
        "status": "implemented",
        "summary": (
            "Four-role bounded research workflow with explicit state machine, tool allowlist, "
            "budgets, human approval gate, cancellation, and full audit trail."
        ),
        "features": [
            {"name": "4-role research workflow", "status": "implemented"},
            {"name": "Default-deny tool allowlist & budgets", "status": "implemented"},
            {"name": "Human approval gate & cancel", "status": "implemented"},
            {"name": "Sandboxed code-execution tool", "status": "planned"},
        ],
    },
    {
        "slug": "science",
        "name": "OMNI Science Lab",
        "subtitle": "Scientific Discovery Workbench",
        "status": "implemented",
        "summary": (
            "Research projects, source libraries, falsifiable hypothesis templates, notes, "
            "reproducibility checklist, and citation-backed reports."
        ),
        "features": [
            {"name": "Projects, sources & hypotheses", "status": "implemented"},
            {"name": "Reproducibility checklist", "status": "implemented"},
            {"name": "Human review workflow states", "status": "implemented"},
            {"name": "Automated literature API connectors", "status": "planned"},
        ],
    },
    {
        "slug": "learning",
        "name": "OMNI Learning Lab",
        "subtitle": "Machine Learning & Model Evaluation",
        "status": "implemented",
        "summary": (
            "CPU-friendly tabular ML baselines (scikit-learn), dataset registry, experiment "
            "metrics tracking, and model registry comparison."
        ),
        "features": [
            {"name": "Synthetic tabular ML runner", "status": "implemented"},
            {"name": "Metrics, confusion matrix & comparison", "status": "implemented"},
            {"name": "MLflow / PyTorch GPU training jobs", "status": "planned"},
            {"name": "Qiskit / PennyLane quantum simulators", "status": "planned"},
        ],
    },
    {
        "slug": "world",
        "name": "OMNI World Lab",
        "subtitle": "Simulation & World Models",
        "status": "experimental",
        "summary": (
            "Safe, CPU-only deterministic simulations (Logistic Map, Lotka-Volterra ODE, "
            "Small-World NetworkX graph metrics) stored as reproducible experiment runs."
        ),
        "features": [
            {"name": "Logistic map & Lotka-Volterra ODE", "status": "experimental"},
            {"name": "NetworkX topology simulator", "status": "experimental"},
            {"name": "Gymnasium / MuJoCo physics engines", "status": "planned"},
            {"name": "NVIDIA Isaac Sim / Unity / Unreal", "status": "unavailable"},
        ],
    },
    {
        "slug": "safety",
        "name": "OMNI Safety Lab",
        "subtitle": "Safety, Evaluation & Governance",
        "status": "implemented",
        "summary": (
            "Secret/PII scanner, citation-grounding verifier, static red-team checks, "
            "approval queue, safety incidents, and audit log viewer."
        ),
        "features": [
            {"name": "Secret scanner & citation verifier", "status": "implemented"},
            {"name": "Static red-team safety suite", "status": "implemented"},
            {"name": "Approval queue & incident tracker", "status": "implemented"},
            {"name": "Continuous bias/fairness benchmark", "status": "planned"},
        ],
    },
]


class CognitionPlanCreate(BaseModel):
    problem_statement: str = Field(min_length=5, max_length=2000)
    project_id: str | None = None
    notes: str = Field(default="", max_length=2000)


class WorldSimRequest(BaseModel):
    simulation_type: str = Field(pattern="^(logistic_map|lotka_volterra|watts_strogatz_graph)$")
    name: str = Field(default="CPU Simulation Run", min_length=2, max_length=160)
    project_id: str | None = None
    parameters: dict[str, float | int] = Field(default_factory=dict)


@router.get("/catalog")
def get_lab_catalog(current_user: User = Depends(get_current_user)) -> dict[str, Any]:
    _ = current_user
    vision_ready = get_vision_provider() is not None
    return {"labs": LAB_CATALOG, "vision_provider_ready": vision_ready}


# ---------------------------------------------------------------------------
# OMNI Cognition Lab — Structured Decomposition & Observable Trace
# ---------------------------------------------------------------------------


@router.get("/cognition/plans")
def list_cognition_plans(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    rows = db.scalars(
        select(CognitionPlan)
        .where(CognitionPlan.owner_id == current_user.id)
        .order_by(desc(CognitionPlan.created_at))
        .limit(50)
    ).all()
    return [
        {
            "id": p.id,
            "project_id": p.project_id,
            "problem_statement": p.problem_statement,
            "plan_steps": p.plan_steps,
            "observable_trace": p.observable_trace,
            "status": p.status,
            "notes": p.notes,
            "created_at": p.created_at,
        }
        for p in rows
    ]


@router.post("/cognition/plans", status_code=status.HTTP_201_CREATED)
def create_cognition_plan(
    payload: CognitionPlanCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    stmt = payload.problem_statement.strip()
    steps = [
        {
            "step": 1,
            "phase": "Clarify Question",
            "action": f"Define scope, variables, and falsifiable criteria for: {stmt[:120]}",
            "evidence_required": "Research question record or source specification",
            "status": "pending",
        },
        {
            "step": 2,
            "phase": "Gather Evidence",
            "action": "Upload primary papers/notes and retrieve matching indexed excerpts.",
            "evidence_required": "Indexed document chunks with page/chunk citations",
            "status": "pending",
        },
        {
            "step": 3,
            "phase": "Formulate Hypothesis",
            "action": "State competing hypotheses, baseline assumptions, and counter-examples.",
            "evidence_required": "Hypothesis record labeled human or ai_assisted_proposal",
            "status": "pending",
        },
        {
            "step": 4,
            "phase": "Design Experiment",
            "action": "Select reproducible metrics, seeds, dataset license, and evaluation splits.",
            "evidence_required": "Experiment run record in OMNI Learning or World Lab",
            "status": "pending",
        },
        {
            "step": 5,
            "phase": "Verify & Review",
            "action": "Audit citations, state limitations, and record human review decision.",
            "evidence_required": "Safety Lab citation check + human reviewer sign-off",
            "status": "pending",
        },
    ]
    trace = [
        {
            "timestamp": datetime.now(UTC).isoformat(),
            "event": "plan_generated",
            "actor": "cognition_planner_template_v1",
            "summary": (
                "Generated deterministic 5-phase scientific decomposition. "
                "No hidden chain-of-thought stored; only observable steps."
            ),
        }
    ]
    plan = CognitionPlan(
        owner_id=current_user.id,
        project_id=payload.project_id,
        problem_statement=stmt,
        plan_steps=steps,
        observable_trace=trace,
        notes=payload.notes.strip(),
    )
    db.add(plan)
    db.commit()
    db.refresh(plan)
    record_audit_event(
        db,
        user_id=current_user.id,
        action="cognition.plan_created",
        resource_type="cognition_plan",
        resource_id=plan.id,
    )
    return {
        "id": plan.id,
        "problem_statement": plan.problem_statement,
        "plan_steps": plan.plan_steps,
        "observable_trace": plan.observable_trace,
        "status": plan.status,
        "notes": plan.notes,
        "created_at": plan.created_at,
    }


@router.patch("/cognition/plans/{plan_id}/steps/{step_number}")
def toggle_cognition_step(
    plan_id: str,
    step_number: int,
    status_value: str = "completed",
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    plan = db.get(CognitionPlan, plan_id)
    if plan is None or plan.owner_id != current_user.id:
        raise AppError("Cognition plan not found.", code="not_found", status_code=404)
    if status_value not in {"pending", "in_progress", "completed"}:
        raise AppError("Invalid step status.", code="invalid_status", status_code=400)

    updated_steps = []
    found = False
    for s in plan.plan_steps:
        if int(s.get("step", -1)) == step_number:
            updated_steps.append({**s, "status": status_value})
            found = True
        else:
            updated_steps.append(s)
    if not found:
        raise AppError("Step not found.", code="not_found", status_code=404)

    plan.plan_steps = updated_steps
    plan.observable_trace = [
        *plan.observable_trace,
        {
            "timestamp": datetime.now(UTC).isoformat(),
            "event": "step_updated",
            "actor": current_user.display_name,
            "summary": f"Marked step {step_number} as '{status_value}'.",
        },
    ]
    if all(s.get("status") == "completed" for s in updated_steps):
        plan.status = "completed"
    else:
        plan.status = "active"
    db.commit()
    db.refresh(plan)
    return {
        "id": plan.id,
        "plan_steps": plan.plan_steps,
        "observable_trace": plan.observable_trace,
        "status": plan.status,
    }


# ---------------------------------------------------------------------------
# OMNI Perception Lab — Validated Image Inspection & Vision Gate
# ---------------------------------------------------------------------------

_ALLOWED_IMG_EXT = {".png", ".jpg", ".jpeg", ".webp"}
_ALLOWED_IMG_MIME = {"image/png", "image/jpeg", "image/webp"}


@router.post("/perception/analyze-image")
async def analyze_image_route(
    file: UploadFile = File(...),
    prompt: str = Form(default="Describe the observable visual contents objectively."),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    settings = get_settings()
    max_bytes = min(settings.max_upload_bytes, 10 * 1024 * 1024)
    data = await file.read(max_bytes + 1)
    if not data or len(data) > max_bytes:
        raise AppError("Image must be non-empty and under 10 MB.", code="invalid_image", status_code=400)

    ext = Path(file.filename or "image.png").suffix.lower()
    mime = (file.content_type or "").split(";")[0].strip().lower()
    if ext not in _ALLOWED_IMG_EXT or mime not in _ALLOWED_IMG_MIME:
        raise AppError(
            "Unsupported image type. Allowed formats: PNG, JPEG, WEBP.",
            code="unsupported_image_type",
            status_code=400,
        )

    try:
        with Image.open(io.BytesIO(data)) as img:
            width, height = img.size
            img_format = img.format or ext.lstrip(".").upper()
            mode = img.mode
    except Exception as exc:
        raise AppError("Uploaded file is not a valid image.", code="corrupt_image", status_code=400) from exc

    metadata = {
        "filename": Path(file.filename or "image").name[:120],
        "format": img_format,
        "mime_type": mime,
        "width": width,
        "height": height,
        "color_mode": mode,
        "size_bytes": len(data),
    }

    vision = get_vision_provider()
    if vision is None:
        record_audit_event(
            db,
            user_id=current_user.id,
            action="perception.image_inspected",
            resource_type="image",
            metadata={**metadata, "vision_model_called": False},
        )
        return {
            "status": "validated_metadata_only",
            "capability_status": "unavailable",
            "image_metadata": metadata,
            "analysis": None,
            "note": (
                "Image validated successfully, but no vision-capable LLM provider is configured. "
                "Set LLM_PROVIDER=gemini with GEMINI_API_KEY (or openai with OPENAI_API_KEY) "
                "to enable multimodal image analysis."
            ),
        }

    try:
        res = vision.analyze_image(data, mime, prompt[:1000])
    except ProviderError as exc:
        raise AppError(exc.message, code=exc.code, status_code=exc.status_code) from exc

    record_audit_event(
        db,
        user_id=current_user.id,
        action="perception.image_analyzed",
        resource_type="image",
        metadata={**metadata, "provider": res.provider, "model": res.model},
    )
    return {
        "status": "analyzed",
        "capability_status": "experimental",
        "image_metadata": metadata,
        "analysis": res.content,
        "provider": res.provider,
        "model": res.model,
        "token_usage": res.token_usage,
    }


# ---------------------------------------------------------------------------
# OMNI World Lab — Safe CPU-Only Deterministic Simulations
# ---------------------------------------------------------------------------


@router.post("/world/simulate", status_code=status.HTTP_201_CREATED)
def run_world_simulation(
    payload: WorldSimRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    settings = get_settings()
    params = payload.parameters or {}
    now = datetime.now(UTC)

    series: list[dict[str, Any]] = []
    metrics: list[tuple[str, float]] = []
    notes = ""

    if payload.simulation_type == "logistic_map":
        r = max(0.0, min(4.0, float(params.get("r", 3.7))))
        x = max(0.001, min(0.999, float(params.get("x0", 0.2))))
        steps = max(20, min(200, int(params.get("steps", 60))))
        for t in range(steps):
            series.append({"step": t, "x": round(x, 5)})
            x = r * x * (1.0 - x)
        vals = [pt["x"] for pt in series]
        metrics = [
            ("mean_x", round(sum(vals) / len(vals), 4)),
            ("min_x", round(min(vals), 4)),
            ("max_x", round(max(vals), 4)),
            ("final_x", round(vals[-1], 4)),
        ]
        notes = f"Deterministic 1D logistic map x_(t+1) = r*x_t*(1-x_t) with r={r}."

    elif payload.simulation_type == "lotka_volterra":
        alpha = max(0.1, min(3.0, float(params.get("alpha", 1.1))))
        beta = max(0.05, min(2.0, float(params.get("beta", 0.4))))
        delta = max(0.05, min(2.0, float(params.get("delta", 0.1))))
        gamma = max(0.1, min(3.0, float(params.get("gamma", 0.4))))
        prey = max(1.0, min(100.0, float(params.get("prey0", 10.0))))
        pred = max(1.0, min(100.0, float(params.get("predator0", 5.0))))
        dt = 0.05
        steps = max(50, min(400, int(params.get("steps", 160))))
        for t in range(steps):
            if t % 2 == 0:
                series.append({"step": t, "prey": round(prey, 3), "predator": round(pred, 3)})
            # RK2 midpoint step for numerical stability
            dp = alpha * prey - beta * prey * pred
            dq = delta * prey * pred - gamma * pred
            mid_p = max(0.0, prey + 0.5 * dt * dp)
            mid_q = max(0.0, pred + 0.5 * dt * dq)
            prey = max(0.0, prey + dt * (alpha * mid_p - beta * mid_p * mid_q))
            pred = max(0.0, pred + dt * (delta * mid_p * mid_q - gamma * mid_q))
        metrics = [
            ("peak_prey", round(max(pt["prey"] for pt in series), 3)),
            ("peak_predator", round(max(pt["predator"] for pt in series), 3)),
            ("final_prey", round(series[-1]["prey"], 3)),
            ("final_predator", round(series[-1]["predator"], 3)),
        ]
        notes = "Deterministic Lotka-Volterra predator-prey ODE (RK2 integration, CPU-only)."

    else:
        n_nodes = max(8, min(60, int(params.get("n_nodes", 24))))
        k = max(2, min(n_nodes - 1, int(params.get("k", 4))))
        if k % 2 == 1:
            k = max(2, k - 1)
        p = max(0.0, min(1.0, float(params.get("p", 0.2))))
        seed = int(params.get("seed", 42))
        g = nx.watts_strogatz_graph(n=n_nodes, k=k, p=p, seed=seed)
        clustering = float(nx.average_clustering(g))
        avg_path = float(nx.average_shortest_path_length(g)) if nx.is_connected(g) else -1.0
        degrees = [d for _, d in g.degree()]
        hist: dict[int, int] = {}
        for d in degrees:
            hist[d] = hist.get(d, 0) + 1
        series = [{"degree": deg, "count": cnt} for deg, cnt in sorted(hist.items())]
        metrics = [
            ("nodes", float(g.number_of_nodes())),
            ("edges", float(g.number_of_edges())),
            ("avg_clustering", round(clustering, 4)),
            ("avg_shortest_path", round(avg_path, 4)),
        ]
        notes = f"Watts-Strogatz small-world network (n={n_nodes}, k={k}, p={p}, seed={seed})."

    exp = ExperimentRun(
        owner_id=current_user.id,
        project_id=payload.project_id,
        lab="world",
        name=payload.name.strip(),
        description=notes,
        status="completed",
        config={"simulation_type": payload.simulation_type, "parameters": params},
        artifacts={"simulation_type": payload.simulation_type, "series": series},
        code_version=settings.code_version,
        started_at=now,
        completed_at=datetime.now(UTC),
    )
    db.add(exp)
    db.flush()
    for name, val in metrics:
        db.add(
            ExperimentMetric(
                run_id=exp.id,
                metric_name=name,
                metric_value=val,
                split="simulation",
                metadata_json={"simulation_type": payload.simulation_type},
            )
        )
    db.commit()
    db.refresh(exp)

    record_audit_event(
        db,
        user_id=current_user.id,
        action="world.simulation_completed",
        resource_type="experiment_run",
        resource_id=exp.id,
        metadata={"simulation_type": payload.simulation_type},
    )
    return {
        "id": exp.id,
        "name": exp.name,
        "simulation_type": payload.simulation_type,
        "description": notes,
        "series": series,
        "metrics": {name: val for name, val in metrics},
        "created_at": exp.created_at,
    }
