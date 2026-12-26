"""Seed clearly labeled SYNTHETIC sample data into PROJECT Ω for local exploration.

Usage (from repo root):
    python scripts/seed_synthetic.py

Optionally set BOOTSTRAP_ADMIN_EMAIL and BOOTSTRAP_ADMIN_PASSWORD in .env
to create an administrator account.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import select  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.core.security import hash_password, normalize_email  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.db.models import (  # noqa: E402
    Dataset,
    Document,
    Hypothesis,
    KnowledgeEdge,
    KnowledgeNode,
    ResearchProject,
    ResearchSource,
    User,
    UserSettings,
)
from app.db.session import SessionLocal, engine  # noqa: E402
from app.modules.agents.router import ensure_default_agents  # noqa: E402
from app.modules.documents.service import ingest_document  # noqa: E402
from app.modules.experiments.router import (  # noqa: E402
    ensure_default_model_registry,
    run_synthetic_ml_benchmark,
)
from app.providers.storage import LocalObjectStorage  # noqa: E402

SYNTHETIC_MEMO = """\
[SYNTHETIC SAMPLE DOCUMENT — FOR LOCAL TESTING ONLY]

Title: Baseline Evaluation of Sparse Lexical Feature-Hashing in Bounded RAG
Date: 2026-12-26
Status: Synthetic demonstration memo (not a peer-reviewed paper)

1. Summary
PROJECT Ω ships with a deterministic 384-dimensional lexical feature-hash embedding
adapter (local-lexical-hash-v1) so researchers can verify document chunking, retrieval,
and citation provenance offline without downloading large neural weights.

2. Observed Properties
- Fully deterministic output across CPU runs and platforms.
- Zero external network calls or GPU dependencies.
- Preserves exact token and character 3-gram overlap signals.

3. Limitations
- Does not capture deep semantic paraphrases or cross-lingual similarity.
- Should be replaced with Gemini, OpenAI, or Ollama embeddings when neural semantic
  retrieval is required.
- All findings produced in Offline Test Mode require independent human verification.
"""


def main() -> None:
    settings = get_settings()
    if settings.is_sqlite:
        Base.metadata.create_all(bind=engine)

    with SessionLocal() as db:
        ensure_default_agents(db)
        ensure_default_model_registry(db)

        # Optional bootstrap admin from env
        if settings.bootstrap_admin_email and settings.bootstrap_admin_password:
            admin_email = normalize_email(settings.bootstrap_admin_email)
            existing_admin = db.scalar(select(User).where(User.email == admin_email))
            if existing_admin is None:
                admin = User(
                    email=admin_email,
                    password_hash=hash_password(settings.bootstrap_admin_password),
                    display_name="PROJECT Ω Admin",
                    role="admin",
                    is_active=True,
                )
                db.add(admin)
                db.flush()
                db.add(UserSettings(user_id=admin.id, preferences={"theme": "dark-omega"}))
                db.commit()
                print(f"[seed] Created bootstrap admin: {admin_email}")

        # Demo researcher account (clearly labeled synthetic demo user)
        demo_email = "researcher.demo@omega.local"
        user = db.scalar(select(User).where(User.email == demo_email))
        if user is None:
            user = User(
                email=demo_email,
                password_hash=hash_password("OmegaDemo!2026"),
                display_name="Demo Researcher (Synthetic)",
                role="researcher",
                is_active=True,
            )
            db.add(user)
            db.flush()
            db.add(UserSettings(user_id=user.id, preferences={"theme": "dark-omega"}))
            db.commit()
            db.refresh(user)
            print(f"[seed] Created synthetic demo user: {demo_email} / OmegaDemo!2026")
        else:
            print(f"[seed] Demo user already exists: {demo_email}")

        # Synthetic project
        proj = db.scalar(
            select(ResearchProject).where(
                ResearchProject.owner_id == user.id,
                ResearchProject.title == "[SYNTHETIC] Sparse vs Neural RAG Baseline",
            )
        )
        if proj is None:
            proj = ResearchProject(
                owner_id=user.id,
                title="[SYNTHETIC] Sparse vs Neural RAG Baseline",
                research_question=(
                    "How accurately does 384-dim lexical feature hashing recover exact-term "
                    "citations compared with neural embeddings on technical memos?"
                ),
                description="Synthetic demonstration project created by scripts/seed_synthetic.py.",
                status="active",
            )
            db.add(proj)
            db.commit()
            db.refresh(proj)

            storage = LocalObjectStorage()
            data = SYNTHETIC_MEMO.encode("utf-8")
            key, checksum = storage.save(data, ".txt")
            doc = Document(
                owner_id=user.id,
                filename="synthetic_rag_memo.txt",
                mime_type="text/plain",
                size_bytes=len(data),
                checksum=checksum,
                storage_key=key,
                status="uploaded",
            )
            db.add(doc)
            db.commit()
            db.refresh(doc)
            ingest_document(db, doc)

            db.add(
                ResearchSource(
                    project_id=proj.id,
                    document_id=doc.id,
                    title="[SYNTHETIC] Sparse Lexical Feature-Hashing Memo",
                    authors="PROJECT Ω Seed Script",
                    source_type="synthetic",
                )
            )
            db.add(
                Hypothesis(
                    project_id=proj.id,
                    statement=(
                        "Lexical feature hashing achieves high recall on exact-terminology "
                        "queries while degrading on paraphrased queries."
                    ),
                    rationale="Hash embeddings preserve token/trigram counts without semantic tuning.",
                    predictions="Exact keyword queries retrieve source chunks in top-3.",
                    limitations="Synthetic test memo only; requires real benchmark corpus.",
                    origin="human",
                    status="proposed",
                )
            )
            db.add(
                Dataset(
                    owner_id=user.id,
                    name="[SYNTHETIC] Tabular Classification Benchmark",
                    description="Generated dynamically by scikit-learn make_classification.",
                    license="CC0-1.0 / Synthetic",
                    is_synthetic=True,
                )
            )

            # Seed small knowledge graph
            n1 = KnowledgeNode(
                owner_id=user.id,
                project_id=proj.id,
                node_type="method",
                label="Lexical Feature Hashing",
                description="384-dim deterministic offline embedder",
                source_reference="synthetic_rag_memo.txt",
            )
            n2 = KnowledgeNode(
                owner_id=user.id,
                project_id=proj.id,
                node_type="property",
                label="Offline Reproducibility",
                description="Runs without network or GPU",
                source_reference="synthetic_rag_memo.txt",
            )
            n3 = KnowledgeNode(
                owner_id=user.id,
                project_id=proj.id,
                node_type="limitation",
                label="No Deep Semantics",
                description="Cannot resolve synonyms or cross-lingual meaning",
                source_reference="synthetic_rag_memo.txt",
            )
            db.add_all([n1, n2, n3])
            db.flush()
            db.add_all(
                [
                    KnowledgeEdge(
                        owner_id=user.id,
                        project_id=proj.id,
                        source_node_id=n1.id,
                        target_node_id=n2.id,
                        relation_type="enables",
                        confidence=0.95,
                    ),
                    KnowledgeEdge(
                        owner_id=user.id,
                        project_id=proj.id,
                        source_node_id=n1.id,
                        target_node_id=n3.id,
                        relation_type="exhibits",
                        confidence=0.9,
                    ),
                ]
            )
            db.commit()

            # Create and run one synthetic baseline experiment
            from app.db.models import ExperimentRun

            exp = ExperimentRun(
                owner_id=user.id,
                project_id=proj.id,
                lab="learning",
                name="[SYNTHETIC] Logistic Regression Baseline",
                description="Synthetic CPU tabular demo seeded by seed_synthetic.py.",
                status="created",
                config={"algorithm": "logistic_regression", "n_samples": 300, "random_seed": 42},
                code_version=settings.code_version,
            )
            db.add(exp)
            db.commit()
            db.refresh(exp)
            run_synthetic_ml_benchmark(db, exp)
            print("[seed] Seeded synthetic project, document, graph, and ML baseline.")
        else:
            print("[seed] Synthetic project already present.")


if __name__ == "__main__":
    main()
