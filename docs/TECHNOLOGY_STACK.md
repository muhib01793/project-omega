# Technology Stack — PROJECT Ω

## MVP Implemented Stack (Lean Core)

| Layer | Technology | Version / Target | Purpose |
| --- | --- | --- | --- |
| Frontend | Next.js (App Router) | `15.5.12` | SSR/SPA research workbench |
| UI Runtime | React / TypeScript (strict) | `19.0.0` / `^5.7.3` | Typed interactive components |
| Styling & Icons | Tailwind CSS / Lucide | `^3.4.17` / `^0.475.0` | Dark navy/cyan research theme |
| Data & Forms | TanStack Query, RHF, Zod | `^5.66` / `^7.54` / `^3.24` | Server state & validation |
| Charts | Recharts | `^2.15.1` | ML & World Lab visualization |
| Backend | FastAPI + Pydantic v2 | `0.163.0` / `2.14.3` | Typed REST API & OpenAPI |
| ORM & Migrations | SQLAlchemy 2.x + Alembic | `2.1.8` / `1.20.1` | Schema management & queries |
| Security | `argon2-cffi`, `PyJWT` | `25.1.0` / `2.15.1` | Argon2id hashing & JWT auth |
| Database | PostgreSQL 16 + pgvector | Docker `pgvector/pgvector:pg16` | Primary relational + vector DB |
| Local Test DB | SQLite (WAL + FK ON) | stdlib | Zero-Docker fast dev/tests |
| PDF Extraction | `pypdf` | `6.21.4` | Safe text extraction per page |
| CPU ML / Graphs | `numpy`, `scikit-learn`, `networkx` | `2.4.6` / `1.9.1` / `3.6.1` | Baselines & graph analytics |
| Image Validation | `Pillow` | `13.0.0` | Perception metadata validation |
| HTTP Client | `httpx` | `0.28.1` | Vendor-agnostic REST adapters |
| Testing | `pytest`, `vitest`, Testing Library | `9.2.0` / `^3.0.5` | Unit & integration tests |

## Optional / Planned Later Integrations (Not Required for MVP)
- Vector/Graph scale-out: Qdrant, Neo4j
- Async queue & cache: Redis, Celery/ARQ
- Object storage: MinIO / S3-compatible bucket
- Heavy ML / Distributed: PyTorch, JAX, Hugging Face Transformers, MLflow, Ray, vLLM
- Quantum simulators: Qiskit, PennyLane, Cirq (classical simulation only)
- Robotics / 3D Physics: Gymnasium, MuJoCo, ROS 2, Unity, Unreal Engine, NVIDIA Isaac Sim
- Observability: Prometheus, Grafana, OpenTelemetry
