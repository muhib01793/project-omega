# PROJECT Ω — Implementation Plan

> **Document version:** 1.0  
> **Prepared:** 2026-12-26  
> **Workspace:** `d:\PROJECT-OMEGA`  
> **Status:** Active Execution

## 1. Workspace Inspection Summary

During Stage A inspection, `d:\PROJECT-OMEGA` was empty (no existing user files to preserve or overwrite).

### Detected Host Environment
| Tool | Status | Path / Version | Notes |
| --- | --- | --- | --- |
| Python | Available | Python `3.11.9` (`python.exe`) | Host uses 3.11.9; Docker backend image targets Python `3.12-slim`. Code maintains compatibility with Python `>=3.11`. |
| Python Launcher (`py`) | Available | `py.exe` (`-0p` reported no registered Pythons in sandbox) | Document both `python -m venv .venv` and `py -m venv .venv` in Windows setup. |
| pip | Available | `pip 26.3` | Standard Python package manager. |
| Node.js | Available | `v26.13.1` | Modern Node runtime. |
| npm | Available | `11.20.0` via `npm.cmd` | PowerShell execution policy blocks `npm.ps1`; use `npm.cmd` / `npx.cmd` in PS or allow local script execution. |
| Git | Available | `2.56.1.windows.1` | Available for local version control. |
| Docker | CLI Available | `29.9.3` | Docker config access is restricted inside sandbox; Docker Compose targets `pgvector/pgvector:pg16`. |
| uv / pnpm | Missing | — | Use standard `pip` + `npm`. |

## 2. Architecture Decisions

1. **Modular Monolith (`docs/ADR/0001-modular-monolith.md`)**: Single FastAPI service organized by domain modules (`auth`, `users`, `chat`, `documents`, `research`, `agents`, `experiments`, `knowledge_graph`, `labs`, `evaluations`, `audit`, `admin`) plus a single Next.js App Router frontend.
2. **Database Portability**:
   - Production / Docker Compose default: **PostgreSQL 16 + pgvector** (`pgvector/pgvector:pg16`).
   - Fast test / zero-Docker local fallback: **SQLite** with automatic JSON-encoded vector storage and in-Python cosine similarity.
   - All schema changes managed via **Alembic** migrations using UUID string/native keys and dialect-aware embedding columns.
3. **Honest Provider Abstraction**:
   - Real provider adapters implemented over HTTPX (no vendor lock-in): **Google Gemini**, **OpenAI-compatible**, and **Ollama**.
   - Unconfigured providers honestly report `unavailable` with configuration instructions and return HTTP 503 for generation calls unless `ALLOW_DEMO_PROVIDER=true` is explicitly enabled.
   - Explicit offline test mode (`offline-test` / `deterministic-rag-extractive-v1`) is disabled by default unless opted into, and is visibly labeled **Experimental — Deterministic Offline Test Mode (Not an LLM)**.
   - Embedding adapters support Gemini, OpenAI, Ollama, and a deterministic offline pure-Python lexical feature-hash embedding adapter (`local-lexical-hash-v1`, labeled **Experimental**).
4. **Honest Capability Labels**:
   Every feature and lab card displays one of `Implemented`, `Experimental`, `Planned`, or `Unavailable`. No inert buttons or fabricated metrics.
5. **Security by Default**:
   - Argon2id password hashing (`argon2-cffi`).
   - Short-lived JWT access tokens + SHA-256-hashed rotating refresh tokens stored in PostgreSQL/SQLite.
   - Support for Bearer tokens and HttpOnly SameSite cookies with double-submit CSRF token protection.
   - Strict per-user ownership enforcement and role-based access (`researcher`, `admin`).
   - Safe file upload validation (extension allowlist, MIME check, magic byte check, size limit, UUID storage key, path traversal guard, SHA-256 checksum).
   - Secret redaction in logs and tool invocation audit records.
   - Bounded agent state machine (`queued -> running -> waiting_for_approval -> completed | failed | cancelled`) with default-deny tool allowlist, step/time/token budgets, approval gate, and cancellation.

## 3. Prerequisites & Key Risks

| Risk / Prerequisite | Mitigation |
| --- | --- |
| No live PostgreSQL daemon inside sandbox | Verify Alembic migrations & full test suite on SQLite; provide & validate Docker Compose config for `pgvector/pgvector:pg16` and document verification status honestly in `docs/BUILD_STATUS.md`. |
| No live LLM API keys configured | Test real adapters (`Gemini`, `OpenAI`, `Ollama`) via mocked HTTPX transports in pytest; support opt-in deterministic offline test mode for interactive UX/E2E walkthroughs. |
| PowerShell blocks `npm.ps1` | Use `npm.cmd` / `npx.cmd` in scripts and document troubleshooting in `docs/WINDOWS_SETUP.md`. |
| Python 3.11 on host vs 3.12 in spec | Use syntax and pinned packages compatible with both Python 3.11 and 3.12; target `python:3.12-slim` in Dockerfile. |
| Node 26 compatibility with npm ecosystem | Verify exact compatible Next.js, React, Tailwind, ESLint, and Playwright versions during `npm install` and lock via `package-lock.json`. |
| Heavy ML/quantum/robotics packages | Keep MVP lean (no PyTorch/CUDA/ROS2/MuJoCo/Qiskit forced installs). Implement lightweight pure-NumPy/Python ML & simulation demos and mark heavy engines as `Planned` / `Unavailable`. |

## 4. Phased Delivery Checklist

### Stage A — Inspect & Plan
- [x] Inspect workspace (`d:\PROJECT-OMEGA`)
- [x] Check installed developer tools and versions
- [x] Write `docs/IMPLEMENTATION_PLAN.md`

### Stage B — Foundation
- [ ] Create monorepo structure (`frontend/`, `backend/`, `packages/shared-types/`, `infra/`, `docs/`, `scripts/`, `.github/workflows/`)
- [ ] Add `.env.example`, `.gitignore`, `docker-compose.yml`, Dockerfiles, pgvector init SQL
- [ ] Add GitHub Actions CI workflow (`.github/workflows/ci.yml`)
- [ ] Configure backend (`pyproject.toml`, `requirements.txt`, `requirements-dev.txt`, `alembic.ini`)
- [ ] Configure frontend (`package.json`, TypeScript strict, Tailwind CSS, ESLint, Prettier, Vitest/Playwright)

### Stage C — MVP Vertical Slice & All 7 Labs
- [ ] Backend core: config, security (Argon2id/JWT/refresh/CSRF), redacted logging, error envelope, rate limiting
- [ ] SQLAlchemy models (28 tables across identity, conversations, documents, research, agents, experiments, knowledge graph, cognition, governance) + initial Alembic migration
- [ ] AI Provider & Embedding abstraction + local safe object storage
- [ ] Modules & `/api/v1` routes:
  - `auth` & `users` (register, login, refresh, logout, me, settings)
  - `chat` & `models` (completions, conversations, messages, source citations)
  - `documents` & `retrieval` (upload, validate, extract PDF/TXT/MD, chunk, embed, retrieve, delete)
  - `research` (projects, sources, hypotheses, notes, reports)
  - `agents` (bounded 4-role workflow, state machine, tool allowlist, approval gate, cancel, audit)
  - `experiments`, `datasets`, `model_registry`, `evaluations`
  - `knowledge_graph` (nodes, edges, graph query, stats)
  - `labs` (Cognition planner, Perception image validation/vision gate, Science workbench, Learning tabular ML benchmark, World ODE/Gridworld/Graph sims, Safety scanner/red-team/approvals/incidents)
  - `audit`, `health`, `admin/system-status`
- [ ] Frontend Next.js App Router:
  - Dark navy/charcoal design system with restrained indigo/violet/cyan accents, high contrast, responsive sidebar + topbar
  - Auth pages (Login / Register) with validation & error states
  - Overview dashboard (real DB-backed stats & empty states)
  - AI Workspace (Chat + optional RAG grounding + citation drawer + provider status)
  - Conversations history & detail
  - Research Projects (list + detail with sources, hypotheses, notes, reports, checklist)
  - Documents & Knowledge (upload, ingest, status, search/retrieval test, interactive SVG/Canvas Knowledge Graph explorer)
  - Dedicated pages for all 7 labs: Agent Lab, Science Lab, Learning Lab, World Lab, Perception Lab, Cognition Lab, Safety Lab
  - Experiments, Model Registry, Evaluations, Settings, Admin (RBAC-protected)
  - Capability status badges (`Implemented`, `Experimental`, `Planned`, `Unavailable`) on every lab & feature
- [ ] Synthetic sample dataset + seed script (`scripts/seed_synthetic.py`), clearly labeled synthetic

### Stage D — Verification & Documentation
- [ ] Complete all 20 documentation files in `docs/` + root governance files (`README.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`)
- [ ] Install backend deps, run Alembic migration from clean DB, run `ruff`, `mypy`, `pytest`
- [ ] Install frontend deps, run ESLint, TypeScript `tsc --noEmit`, unit tests, production `npm run build`
- [ ] Run end-to-end API + browser smoke test (Playwright if browser binary installs cleanly) covering MVP acceptance flow
- [ ] Record exact commands and truthful results in `docs/BUILD_STATUS.md`

### Stage E — Package
- [ ] Verify Windows setup scripts and `README.md` accuracy
- [ ] Create clean distributable ZIP excluding `.env`, API keys, `node_modules`, `.next`, `.venv`, caches, local DBs, and `.git`
- [ ] Report exact paths, implemented vs planned summary, setup instructions, env vars, real test outputs, and known limitations
