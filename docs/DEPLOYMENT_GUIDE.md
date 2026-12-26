# Deployment Guide — PROJECT Ω

## Recommended Production Topology
- **Frontend:** Containerized Next.js standalone build (`infra/docker/frontend.Dockerfile`) or managed Next.js host.
- **Backend:** Containerized FastAPI + Uvicorn (`infra/docker/backend.Dockerfile`), non-root `omega` user.
- **Database:** Managed PostgreSQL 16 with `pgvector` extension enabled.
- **Object Storage:** Migrate `LocalObjectStorage` to an S3-compatible bucket (MinIO / AWS S3 / GCS) for multi-instance deployments.
- **Rate Limiter / Queue:** Managed Redis + dedicated worker container when scaling beyond MVP.

## Pre-Production Checklist
1. Set `APP_ENV=production` and a strong random `SECRET_KEY` (app refuses startup with the dev default in production).
2. Set `ALLOW_DEMO_PROVIDER=false`.
3. Set `COOKIE_SECURE=true` and serve strictly over HTTPS.
4. Restrict `CORS_ORIGINS` to your exact production frontend origin(s).
5. Run `alembic upgrade head` in a controlled release step before rolling traffic.
6. Configure automated PostgreSQL backups and periodically verify restores.
7. Set `MAX_UPLOAD_MB`, `AGENT_MAX_STEPS`, `AGENT_MAX_RUNTIME_SECONDS`, and `AGENT_MAX_TOKEN_BUDGET`.
8. Review AI provider data-handling terms, retention, and billing quotas.
9. Run dependency & container image vulnerability scans in CI.
10. Do **not** enable arbitrary code execution or autonomous external-action tools without a dedicated security review.
