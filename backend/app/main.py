"""FastAPI application entrypoint for PROJECT Ω."""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from starlette.responses import Response

from app.api.router import api_router
from app.core.config import get_settings
from app.core.errors import register_exception_handlers
from app.core.logging import configure_logging
from app.core.rate_limit import RateLimitMiddleware
from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.modules.agents.router import ensure_default_agents
from app.modules.experiments.router import ensure_default_model_registry


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Initialize logging, optional SQLite dev tables, and idempotent catalog rows."""
    settings = get_settings()
    configure_logging("DEBUG" if settings.app_env == "development" else "INFO")
    # Alembic manages schema in PostgreSQL and migrations; in local tests tables are pre-created.
    try:
        if settings.is_sqlite and settings.app_env in {"development", "test"}:
            Base.metadata.create_all(bind=engine)
        with SessionLocal() as db:
            ensure_default_agents(db)
            ensure_default_model_registry(db)
    except Exception:
        # Allow app startup even if migrations have not run yet; /health reports DB status.
        pass
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    application = FastAPI(
        title="PROJECT Ω API",
        description=(
            "Modular AI research, experimentation, and scientific collaboration platform. "
            "Research prototypes and simulations are honestly labeled; no claims of AGI or "
            "unverified scientific discovery are made."
        ),
        version=settings.code_version,
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
    )

    register_exception_handlers(application)

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-CSRF-Token", "X-Request-ID"],
    )
    application.add_middleware(RateLimitMiddleware)

    @application.middleware("http")
    async def security_headers_and_request_id(request: Request, call_next) -> Response:  # type: ignore[no-untyped-def]
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        request.state.request_id = request_id
        response: Response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        return response

    application.include_router(api_router, prefix=settings.api_v1_prefix)

    @application.get("/", tags=["system"])
    def root() -> dict[str, str]:
        return {
            "name": "PROJECT Ω",
            "tagline": "Explore intelligence. Test hypotheses. Build with evidence.",
            "api": settings.api_v1_prefix,
            "docs": "/docs",
        }

    return application


app = create_app()
