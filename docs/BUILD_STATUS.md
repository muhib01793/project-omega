# PROJECT Ω — Build & Verification Status

> **Version:** `0.1.0`  
> **Verified on:** `2026-12-26`  
> **Host Environment:** Windows (PowerShell 5.1), Python `3.11.9`, Node.js `v26.13.1`, npm `11.20.0` (`npm.cmd`)

Every command and outcome below reflects actual execution results in this workspace — nothing is simulated or fabricated.

## Executed Verification Commands & Real Outcomes

| Area | Command | Exit Code | Real Result |
| --- | --- | --- | --- |
| Alembic autogenerate | `python -m alembic revision --autogenerate -m "initial_schema"` | `0` | Generated `bea0f0653ca4_initial_schema.py` (fixed missing `import app.db.types` in both migration & template). |
| Alembic migration cycle (SQLite) | `alembic upgrade head` → `alembic downgrade base` → `alembic upgrade head` | `0` | All 28 tables created, dropped cleanly, and recreated from a clean SQLite DB. |
| Backend unit & integration tests | `python -m pytest -v` (in `backend/`) | `0` | **`12 passed in 6.58s`** — covers auth, refresh rotation, CSRF, cross-user data isolation, admin RBAC, upload validation, RAG ingest/retrieve/cite/delete, mocked Gemini/OpenAI/Ollama adapters, unconfigured 503 check, agent default-deny/approval/cancel/audit, sklearn experiments, all 3 World Lab sims, knowledge graph CRUD & stats, Cognition planner, Perception PNG metadata, Safety scanner/verifier/red-team. |
| Synthetic seed script | `python ..\scripts\seed_synthetic.py` (temp SQLite DB) | `0` | Created synthetic demo user, project, indexed document, knowledge graph, and logistic regression baseline cleanly. |
| Live HTTP E2E acceptance smoke | `python scratch/e2e_smoke.py` (spawned `uvicorn` on `127.0.0.1:8017`) | `0` | **`LIVE E2E ACCEPTANCE SMOKE PASSED`** — health, register, project, document upload + ingest, RAG chat + citation, bounded agent pause + approve saving report, sklearn experiment start + metrics, dashboard summary (`projects=1, conversations=1, documents=1, indexed_documents=1, agent_runs=1, experiments=1`), audit (`9` events). |
| Frontend dependency install | `npm.cmd install --no-audit --no-fund` (in `frontend/`) | `0` | Installed 532 packages and generated `package-lock.json`. |
| Frontend TypeScript check | `npm.cmd run typecheck` (`tsc --noEmit`) | `0` | Passed with zero errors (fixed narrowing in `status-badge.tsx`). |
| Frontend ESLint | `npm.cmd run lint` (`next lint`) | `0` | **`✔ No ESLint warnings or errors`** (notes Next.js 16 deprecation warning for `next lint`). |
| Frontend unit tests | `npm.cmd test` (`vitest run`) | `0` | **`Test Files 1 passed (1), Tests 4 passed (4)`** in `3.64s`. |
| Frontend production build | `npm.cmd run build` (`next build`) | `0` | **`✓ Compiled successfully in 16.1s`**, **`Generating static pages (22/22)`**, standalone build generated. |

## Not Executed / Environment Limitations (Disclosed Honestly)

| Check / Integration | Status | Reason |
| --- | --- | --- |
| Live PostgreSQL 16 + `pgvector` container migration test | Not executed in sandbox | Docker daemon socket/config access is restricted in the build sandbox (`config.json: Access is denied`). `docker-compose.yml` (`pgvector/pgvector:pg16`), `infra/docker/postgres-init.sql`, and dialect-aware `PortableEmbedding` are included and should be tested after starting Docker Desktop. |
| `ruff` & `mypy` static checks | Not executed locally | Neither `ruff` nor `mypy` is installed in the host Python environment. Both are pinned in `backend/requirements-dev.txt`, configured in `backend/pyproject.toml`, and wired into `.github/workflows/ci.yml`. |
| Live external LLM API calls (Gemini / OpenAI / Ollama) | Mock-tested only | No real API keys or local Ollama server are present. Real HTTPX adapters were verified via `httpx.MockTransport`; interactive offline testing used the explicitly labeled `ALLOW_DEMO_PROVIDER=true` deterministic adapter. |
| Playwright browser E2E suite | Not executed locally | Core UI rendering and primitives were tested with Vitest + Testing Library, and live API flows were tested via HTTPX against Uvicorn. Full Playwright browser tests are planned for Milestone 7. |
