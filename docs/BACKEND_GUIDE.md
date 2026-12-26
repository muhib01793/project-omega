# Backend Guide — PROJECT Ω

Built with **FastAPI**, **Pydantic v2**, **SQLAlchemy 2.x**, **Alembic**, and **Python 3.11+ / 3.12**.

## Structure
- `app/main.py` — FastAPI factory, lifespan, CORS, security headers, request IDs, rate limiting
- `app/core/` — Typed config (`config.py`), Argon2id/JWT/CSRF (`security.py`), redacted logging (`logging.py`), safe error handlers (`errors.py`), sliding-window limiter (`rate_limit.py`)
- `app/db/` — Declarative base, portable pgvector/JSON embedding column, session factory, 28 ORM models
- `app/providers/` — Abstract provider interfaces and concrete Gemini, OpenAI-compatible, Ollama, local lexical-hash, and safe local storage adapters
- `app/modules/<module>/` — Self-contained domain routers & services
- `alembic/` — Migrations (`alembic upgrade head`, `alembic downgrade base`)

## Adding a New Module
1. Create `app/modules/<name>/router.py` with `APIRouter`.
2. Add ORM models (if needed) in `app/db/models.py` and generate an Alembic migration.
3. Enforce `Depends(get_current_user)` and explicit `owner_id` filtering on every resource query.
4. Register the router in `app/api/router.py`.
5. Add unit/isolation tests under `backend/tests/`.
