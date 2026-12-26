# Testing Strategy — PROJECT Ω

## Backend (`backend/tests/`)
Run with `python -m pytest -v` from `backend/`:
- `test_auth_and_isolation.py` — Health check, registration, duplicate conflict, bad password, refresh rotation/revocation, logout, CSRF protection on cookie mutations, strict cross-user data isolation (Alice vs Bob across projects/conversations/docs/experiments/nodes/audit), admin RBAC (`403` vs `200`).
- `test_documents_rag_and_providers.py` — Upload rejection (`.exe`, fake PDF header, empty TXT), ingest/chunk/embed/retrieve, grounded chat citation mapping to real `chunk_id`, deletion cleanup, mocked HTTPX tests for Gemini (chat + embed), OpenAI-compatible, and Ollama adapters, honest `503` when unconfigured.
- `test_labs_and_governance.py` — Agent default-deny (`execute_shell` -> `403`), bounded 4-role run pausing at approval gate, approve saving project report, cancel flow, audit log assertions, sklearn experiment metrics, all 3 World Lab simulations, Knowledge Graph CRUD & stats, Cognition planner, Perception PNG validation, Safety secret scanner, citation verifier, and static red-team suite.

## Frontend (`frontend/`)
- `npm.cmd run lint` — ESLint (`next/core-web-vitals`, `next/typescript`)
- `npm.cmd run typecheck` — `tsc --noEmit` (strict + `noUncheckedIndexedAccess`)
- `npm.cmd test` — Vitest + Testing Library unit tests (`src/test/components.test.tsx`)
- `npm.cmd run build` — Production standalone Next.js build

## Static Checks & CI
GitHub Actions (`.github/workflows/ci.yml`) runs Ruff, mypy, Alembic upgrade check, pytest, ESLint, TypeScript check, Vitest, and production Next.js build on pushes and PRs to `main`/`develop`.
