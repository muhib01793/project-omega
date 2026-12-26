"""Experiments registry, metrics, datasets, model registry & evaluations API."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import numpy as np
from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel, Field
from sklearn.datasets import make_classification
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.errors import AppError
from app.db.models import (
    Dataset,
    EvaluationRun,
    ExperimentMetric,
    ExperimentRun,
    ModelRegistryEntry,
    User,
)
from app.db.session import get_db
from app.modules.audit.router import record_audit_event

router = APIRouter(tags=["experiments"])


class ExperimentCreate(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    description: str = Field(default="", max_length=2000)
    project_id: str | None = None
    lab: str = Field(default="learning", pattern="^(learning|world|science|safety|cognition)$")
    config: dict[str, Any] = Field(default_factory=dict)


class MetricCreate(BaseModel):
    metric_name: str = Field(min_length=1, max_length=120)
    metric_value: float
    split: str = Field(default="test", max_length=32)
    metadata: dict[str, Any] = Field(default_factory=dict)


class DatasetCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    description: str = Field(default="", max_length=2000)
    license: str = Field(default="CC0-1.0 / Synthetic", max_length=120)
    is_synthetic: bool = True
    metadata: dict[str, Any] = Field(default_factory=dict)


def _serialize_experiment(exp: ExperimentRun) -> dict[str, Any]:
    return {
        "id": exp.id,
        "project_id": exp.project_id,
        "lab": exp.lab,
        "name": exp.name,
        "description": exp.description,
        "status": exp.status,
        "config": exp.config,
        "artifacts": exp.artifacts,
        "code_version": exp.code_version,
        "started_at": exp.started_at,
        "completed_at": exp.completed_at,
        "created_at": exp.created_at,
        "metrics": [
            {
                "id": m.id,
                "metric_name": m.metric_name,
                "metric_value": m.metric_value,
                "split": m.split,
                "metadata": m.metadata_json,
                "created_at": m.created_at,
            }
            for m in exp.metrics
        ],
    }


def run_synthetic_ml_benchmark(db: Session, exp: ExperimentRun) -> ExperimentRun:
    """Execute a small, reproducible CPU-friendly scikit-learn benchmark on synthetic data."""
    cfg = exp.config or {}
    algorithm = str(cfg.get("algorithm", "logistic_regression"))
    n_samples = max(120, min(2000, int(cfg.get("n_samples", 400))))
    n_features = max(4, min(32, int(cfg.get("n_features", 10))))
    seed = int(cfg.get("random_seed", 42))
    test_size = max(0.15, min(0.4, float(cfg.get("test_size", 0.25))))

    exp.status = "running"
    exp.started_at = datetime.now(UTC)
    db.commit()

    x, y = make_classification(
        n_samples=n_samples,
        n_features=n_features,
        n_informative=max(2, n_features // 2),
        n_redundant=1,
        random_state=seed,
    )
    x_train, x_test, y_train, y_test = train_test_split(
        x, y, test_size=test_size, random_state=seed, stratify=y
    )

    if algorithm == "knn":
        k = max(3, min(15, int(cfg.get("n_neighbors", 5))))
        model = KNeighborsClassifier(n_neighbors=k)
        model_label = f"KNeighborsClassifier(n_neighbors={k})"
    else:
        c_val = max(0.01, min(100.0, float(cfg.get("c", 1.0))))
        model = LogisticRegression(C=c_val, max_iter=500, random_state=seed)
        model_label = f"LogisticRegression(C={c_val})"

    model.fit(x_train, y_train)
    train_pred = model.predict(x_train)
    test_pred = model.predict(x_test)

    metrics_data = [
        ("accuracy", float(accuracy_score(y_train, train_pred)), "train"),
        ("accuracy", float(accuracy_score(y_test, test_pred)), "test"),
        ("precision", float(precision_score(y_test, test_pred, zero_division=0)), "test"),
        ("recall", float(recall_score(y_test, test_pred, zero_division=0)), "test"),
        ("f1", float(f1_score(y_test, test_pred, zero_division=0)), "test"),
    ]
    for name, val, split in metrics_data:
        db.add(
            ExperimentMetric(
                run_id=exp.id,
                metric_name=name,
                metric_value=round(val, 4),
                split=split,
                metadata_json={"algorithm": model_label, "dataset": "synthetic-classification"},
            )
        )

    tn = int(np.sum((y_test == 0) & (test_pred == 0)))
    fp = int(np.sum((y_test == 0) & (test_pred == 1)))
    fn = int(np.sum((y_test == 1) & (test_pred == 0)))
    tp = int(np.sum((y_test == 1) & (test_pred == 1)))

    exp.artifacts = {
        "model": model_label,
        "dataset_label": "Synthetic tabular classification (sklearn make_classification)",
        "is_synthetic": True,
        "train_samples": int(len(y_train)),
        "test_samples": int(len(y_test)),
        "confusion_matrix": {"tn": tn, "fp": fp, "fn": fn, "tp": tp},
    }
    exp.status = "completed"
    exp.completed_at = datetime.now(UTC)
    db.commit()
    db.refresh(exp)
    return exp


@router.get("/experiments")
def list_experiments(
    lab: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    stmt = select(ExperimentRun).where(ExperimentRun.owner_id == current_user.id)
    if lab:
        stmt = stmt.where(ExperimentRun.lab == lab)
    rows = db.scalars(stmt.order_by(desc(ExperimentRun.created_at)).limit(limit)).all()
    return [_serialize_experiment(e) for e in rows]


@router.post("/experiments", status_code=status.HTTP_201_CREATED)
def create_experiment(
    payload: ExperimentCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    settings = get_settings()
    exp = ExperimentRun(
        owner_id=current_user.id,
        project_id=payload.project_id,
        lab=payload.lab,
        name=payload.name.strip(),
        description=payload.description.strip(),
        status="created",
        config=payload.config,
        code_version=settings.code_version,
    )
    db.add(exp)
    db.commit()
    db.refresh(exp)
    record_audit_event(
        db,
        user_id=current_user.id,
        action="experiment.created",
        resource_type="experiment_run",
        resource_id=exp.id,
        metadata={"lab": exp.lab, "name": exp.name},
    )
    return _serialize_experiment(exp)


@router.get("/experiments/{experiment_id}")
def get_experiment(
    experiment_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    exp = db.get(ExperimentRun, experiment_id)
    if exp is None or exp.owner_id != current_user.id:
        raise AppError("Experiment not found.", code="not_found", status_code=404)
    return _serialize_experiment(exp)


@router.post("/experiments/{experiment_id}/start")
def start_experiment(
    experiment_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    exp = db.get(ExperimentRun, experiment_id)
    if exp is None or exp.owner_id != current_user.id:
        raise AppError("Experiment not found.", code="not_found", status_code=404)
    if exp.status == "completed":
        raise AppError("Experiment has already completed.", code="already_completed", status_code=409)

    run_synthetic_ml_benchmark(db, exp)
    record_audit_event(
        db,
        user_id=current_user.id,
        action="experiment.completed",
        resource_type="experiment_run",
        resource_id=exp.id,
        metadata={"lab": exp.lab, "metrics_count": len(exp.metrics)},
    )
    return _serialize_experiment(exp)


@router.post("/experiments/{experiment_id}/metrics", status_code=status.HTTP_201_CREATED)
def add_experiment_metric(
    experiment_id: str,
    payload: MetricCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    exp = db.get(ExperimentRun, experiment_id)
    if exp is None or exp.owner_id != current_user.id:
        raise AppError("Experiment not found.", code="not_found", status_code=404)
    metric = ExperimentMetric(
        run_id=exp.id,
        metric_name=payload.metric_name.strip(),
        metric_value=payload.metric_value,
        split=payload.split.strip(),
        metadata_json=payload.metadata,
    )
    db.add(metric)
    db.commit()
    db.refresh(metric)
    return {
        "id": metric.id,
        "run_id": metric.run_id,
        "metric_name": metric.metric_name,
        "metric_value": metric.metric_value,
        "split": metric.split,
        "created_at": metric.created_at,
    }


@router.get("/experiments/{experiment_id}/metrics")
def get_experiment_metrics(
    experiment_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    exp = db.get(ExperimentRun, experiment_id)
    if exp is None or exp.owner_id != current_user.id:
        raise AppError("Experiment not found.", code="not_found", status_code=404)
    return [
        {
            "id": m.id,
            "metric_name": m.metric_name,
            "metric_value": m.metric_value,
            "split": m.split,
            "metadata": m.metadata_json,
            "created_at": m.created_at,
        }
        for m in exp.metrics
    ]


@router.get("/datasets")
def list_datasets(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    rows = db.scalars(
        select(Dataset)
        .where(Dataset.owner_id == current_user.id)
        .order_by(desc(Dataset.created_at))
    ).all()
    return [
        {
            "id": d.id,
            "name": d.name,
            "description": d.description,
            "license": d.license,
            "is_synthetic": d.is_synthetic,
            "metadata": d.metadata_json,
            "created_at": d.created_at,
        }
        for d in rows
    ]


@router.post("/datasets", status_code=status.HTTP_201_CREATED)
def create_dataset(
    payload: DatasetCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    ds = Dataset(
        owner_id=current_user.id,
        name=payload.name.strip(),
        description=payload.description.strip(),
        license=payload.license.strip(),
        is_synthetic=payload.is_synthetic,
        metadata_json=payload.metadata,
    )
    db.add(ds)
    db.commit()
    db.refresh(ds)
    return {
        "id": ds.id,
        "name": ds.name,
        "description": ds.description,
        "license": ds.license,
        "is_synthetic": ds.is_synthetic,
        "metadata": ds.metadata_json,
        "created_at": ds.created_at,
    }


def ensure_default_model_registry(db: Session) -> None:
    defaults = [
        {
            "name": "Google Gemini 2.0 Flash",
            "provider": "gemini",
            "model_identifier": "gemini-2.0-flash",
            "version": "api-v1beta",
            "capability_status": "implemented",
            "capabilities": {"chat": True, "vision": True, "embeddings": False},
        },
        {
            "name": "OpenAI GPT-4o Mini",
            "provider": "openai",
            "model_identifier": "gpt-4o-mini",
            "version": "api-v1",
            "capability_status": "implemented",
            "capabilities": {"chat": True, "vision": True, "embeddings": False},
        },
        {
            "name": "Ollama Llama 3.2 (Local)",
            "provider": "ollama",
            "model_identifier": "llama3.2",
            "version": "local",
            "capability_status": "experimental",
            "capabilities": {"chat": True, "vision": False, "embeddings": False},
        },
        {
            "name": "Local Lexical Feature-Hash Embedder",
            "provider": "local-hash",
            "model_identifier": "local-lexical-hash-v1",
            "version": "0.1.0",
            "capability_status": "experimental",
            "capabilities": {"chat": False, "vision": False, "embeddings": True},
        },
        {
            "name": "scikit-learn Logistic Regression Baseline",
            "provider": "sklearn",
            "model_identifier": "logistic-regression-tabular",
            "version": "1.9.1",
            "capability_status": "implemented",
            "capabilities": {"tabular_classification": True, "cpu_friendly": True},
        },
        {
            "name": "vLLM Distributed Inference Server",
            "provider": "vllm",
            "model_identifier": "planned-gpu-cluster",
            "version": "roadmap",
            "capability_status": "planned",
            "capabilities": {"requires_gpu": True},
        },
    ]
    for item in defaults:
        exists = db.scalar(
            select(ModelRegistryEntry).where(
                ModelRegistryEntry.provider == item["provider"],
                ModelRegistryEntry.model_identifier == item["model_identifier"],
                ModelRegistryEntry.version == item["version"],
            )
        )
        if exists is None:
            db.add(ModelRegistryEntry(**item))
    db.commit()


@router.get("/model-registry")
def list_model_registry(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    _ = current_user
    ensure_default_model_registry(db)
    rows = db.scalars(select(ModelRegistryEntry).order_by(ModelRegistryEntry.provider)).all()
    return [
        {
            "id": m.id,
            "name": m.name,
            "provider": m.provider,
            "model_identifier": m.model_identifier,
            "version": m.version,
            "capability_status": m.capability_status,
            "capabilities": m.capabilities,
            "metadata": m.metadata_json,
        }
        for m in rows
    ]


@router.get("/evaluations")
def list_evaluations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    rows = db.scalars(
        select(EvaluationRun)
        .where(EvaluationRun.owner_id == current_user.id)
        .order_by(desc(EvaluationRun.created_at))
    ).all()
    return [
        {
            "id": e.id,
            "model_identifier": e.model_identifier,
            "suite_name": e.suite_name,
            "status": e.status,
            "config": e.config,
            "summary": e.summary,
            "created_at": e.created_at,
        }
        for e in rows
    ]
