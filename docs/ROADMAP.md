# Roadmap — PROJECT Ω

## Completed (MVP v0.1.0)
- **Milestone 0:** Monorepo structure, `.env.example`, Docker Compose (`pgvector/pgvector:pg16`), Dockerfiles, CI workflow, docs.
- **Milestone 1:** FastAPI + SQLAlchemy 2 + Alembic (28 tables), Argon2id auth, JWT/refresh rotation, CSRF, RBAC, health & admin status, Next.js 15 dark workbench shell.
- **Milestone 2:** Provider-abstracted chat (Gemini, OpenAI-compatible, Ollama, opt-in deterministic offline test mode), conversation persistence.
- **Milestone 3:** Document upload validation, PDF/TXT/MD extraction, chunking, embeddings, cosine retrieval, citation persistence.
- **Milestone 4:** Research projects/sources/hypotheses/notes/reports/checklists + bounded 4-role agent workflow with approval gate, cancel, and audit trail.
- **Milestone 5:** Experiments registry, synthetic CPU tabular ML benchmarks (`scikit-learn`), model registry, comparison charts.
- **Milestone 6 (Core Prototypes):** Cognition planner, Perception image validation + vision gate, World Lab deterministic CPU simulations, Knowledge Graph SVG explorer + NetworkX metrics, Safety Lab scanner/citation verifier/static red-team/incidents.

## Next Milestones (Planned)
- **Milestone 7 — Hardening & Live Infra Validation:** Live PostgreSQL + pgvector container E2E test, Playwright browser suite in CI, Redis-backed rate limiting, S3/MinIO object storage adapter, OpenAPI TypeScript codegen.
- **Post-MVP Research Integrations:** Qdrant, Neo4j, Celery/ARQ async worker, PyTorch/MLflow tracking, literature API connectors (arXiv/Semantic Scholar), speech-to-text/TTS adapters, sandboxed container code execution, quantum simulators (Qiskit/PennyLane), Gymnasium/MuJoCo optional bridges.
