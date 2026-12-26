# PROJECT Ω — Universal Intelligence & Reality Research Initiative

> **Explore intelligence. Test hypotheses. Build with evidence.**

PROJECT Ω is a modular, extensible AI research, experimentation, and scientific collaboration platform. It brings provider-abstracted AI chat, citation-grounded document RAG, bounded tool-using agent workflows, scientific project management, CPU-friendly ML baselines, deterministic simulations, knowledge graphs, and governance controls into one auditable web workbench.

> **Honesty Statement:** PROJECT Ω is **not** a claim to have created AGI, superintelligence, consciousness, or scientifically verified discoveries. Every module carries an explicit capability label: `Implemented`, `Experimental`, `Planned`, or `Unavailable`.

---

## Key Capabilities (MVP v0.1.0)

| Module / Lab | Status | What Works Today |
| --- | --- | --- |
| Auth & Security | `Implemented` | Argon2id password hashing, JWT access tokens, rotating SHA-256-hashed refresh tokens, HttpOnly cookie + CSRF double-submit, RBAC (`researcher`, `admin`), strict owner data isolation, rate limiting |
| AI Workspace & Chat | `Implemented` | Provider adapters for Google Gemini, OpenAI-compatible APIs (OpenAI/vLLM/LM Studio), and local Ollama; conversation persistence; optional RAG citations; honest 503 when unconfigured; opt-in `offline-test` adapter |
| Documents & RAG | `Implemented` | Safe PDF/TXT/MD upload validation (extension, MIME, magic signature, size, UUID storage key), chunking, embeddings, cosine retrieval, citation provenance, delete cleanup |
| Knowledge Graph | `Implemented` | Nodes/edges CRUD, directed SVG graph explorer, NetworkX density & connected component analytics |
| OMNI Agent Lab | `Implemented` | 4-role bounded workflow (`Research Planner`, `Evidence Extractor`, `Critic / Verifier`, `Report Writer`), state machine, default-deny tool allowlist, budgets, approval gate, cancel, tool audit log |
| OMNI Science Lab | `Implemented` | Research projects, source library, falsifiable hypothesis templates, notes, reproducibility checklist, versioned reports |
| OMNI Learning Lab | `Implemented` | Reproducible CPU-friendly tabular ML baselines (`scikit-learn` Logistic Regression / k-NN on clearly labeled synthetic data), metrics chart, model registry |
| OMNI World Lab | `Experimental` | Safe CPU-only deterministic simulations (Lotka-Volterra ODE, 1D Logistic Map, Watts-Strogatz small-world graph); external physics engines honestly marked `Planned` / `Unavailable` |
| OMNI Perception Lab | `Experimental` | Validated PNG/JPEG/WEBP metadata inspection + vision-model analysis when a vision provider key is configured; audio/video marked `Planned` |
| OMNI Cognition Lab | `Experimental` | Structured 5-phase decomposition planner & transparent observable execution trace (no hidden chain-of-thought) |
| OMNI Safety Lab | `Implemented` | Secret/PII regex scanner, citation & overclaim verifier, static red-team policy suite, approval queue, incident tracker, audit log viewer |
| Admin & System Health | `Implemented` | RBAC-protected `/api/v1/admin/system-status` and public `/api/v1/health` |

---

## Repository Layout

```text
PROJECT-OMEGA/
├── frontend/                 # Next.js 15 App Router, TypeScript strict, Tailwind CSS, Recharts
├── backend/                  # FastAPI, Pydantic v2, SQLAlchemy 2.x, Alembic, 28 relational tables
├── packages/shared-types/    # Shared OpenAPI contract generation guide
├── infra/docker/             # Dockerfiles & pgvector init SQL
├── infra/monitoring/         # Planned Prometheus/Grafana notes
├── docs/                     # Complete architecture, setup, safety & API documentation
├── scripts/                  # Synthetic seed script, Windows setup/dev & ZIP packager
├── .github/workflows/ci.yml  # Backend & frontend CI pipeline
├── docker-compose.yml        # PostgreSQL 16 + pgvector (+ optional full-stack profile)
└── .env.example              # Environment configuration template (never commit .env)
```

---

## Quick Start (Windows PowerShell)

See [docs/WINDOWS_SETUP.md](docs/WINDOWS_SETUP.md) for detailed instructions and troubleshooting.

```powershell
# 1. Copy environment template
Copy-Item .env.example .env

# 2. Option A: Start PostgreSQL + pgvector with Docker
docker compose up -d postgres

#    Option B (Zero-Docker local dev): Edit .env and set:
#    DATABASE_URL=sqlite:///./data/project_omega.db
#    (Optionally set ALLOW_DEMO_PROVIDER=true to test RAG citations without API keys.)

# 3. Backend setup & run (Terminal 1)
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000

# 4. Seed clearly labeled synthetic sample data (optional, Terminal 2)
cd ..
python scripts/seed_synthetic.py

# 5. Frontend setup & run (Terminal 2)
cd frontend
npm.cmd install
npm.cmd run dev
```

### Local URLs
- **Frontend UI:** http://localhost:3000
- **Backend API:** http://localhost:8000
- **OpenAPI Docs:** http://localhost:8000/docs
- **Health Check:** http://localhost:8000/api/v1/health

> **Note:** On Windows systems where PowerShell blocks `npm.ps1`, use `npm.cmd` and `npx.cmd`.

---

## Documentation Index

- [Implementation Plan](docs/IMPLEMENTATION_PLAN.md)
- [Build & Verification Status](docs/BUILD_STATUS.md)
- [Product Requirements](docs/PRODUCT_REQUIREMENTS.md)
- [System Architecture](docs/SYSTEM_ARCHITECTURE.md)
- [Technology Stack](docs/TECHNOLOGY_STACK.md)
- [Database Schema](docs/DATABASE_SCHEMA.md)
- [API Reference](docs/API_REFERENCE.md)
- [Frontend Guide](docs/FRONTEND_GUIDE.md)
- [Backend Guide](docs/BACKEND_GUIDE.md)
- [AI Provider Integration](docs/AI_PROVIDER_INTEGRATION.md)
- [RAG Pipeline](docs/RAG_PIPELINE.md)
- [Agent Safety](docs/AGENT_SAFETY.md)
- [Research Labs](docs/RESEARCH_LABS.md)
- [Experiment Reproducibility](docs/EXPERIMENT_REPRODUCIBILITY.md)
- [Security & Privacy](docs/SECURITY_AND_PRIVACY.md)
- [Testing Strategy](docs/TESTING_STRATEGY.md)
- [Windows Setup](docs/WINDOWS_SETUP.md)
- [Deployment Guide](docs/DEPLOYMENT_GUIDE.md)
- [Roadmap](docs/ROADMAP.md)
- [Troubleshooting](docs/TROUBLESHOOTING.md)
- [ADR 0001 — Modular Monolith](docs/ADR/0001-modular-monolith.md)

## Security & Privacy

Never commit `.env`, API keys, access tokens, database dumps, or private datasets. Report vulnerabilities following [SECURITY.md](SECURITY.md).
