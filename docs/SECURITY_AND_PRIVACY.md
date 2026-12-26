# Security and Privacy — PROJECT Ω

## Authentication & Authorization
- **Password Hashing:** Argon2id (`argon2-cffi`, `time_cost=2`, `memory_cost=65536`, `parallelism=2`).
- **Tokens:** Short-lived HS256 JWT access tokens (`ACCESS_TOKEN_EXPIRE_MINUTES=30`) plus opaque rotating refresh tokens stored solely as SHA-256 hashes in `refresh_tokens`.
- **Cookies & CSRF:** HttpOnly `SameSite=Lax` cookies with double-submit `X-CSRF-Token` validation enforced on mutating cookie-authenticated endpoints.
- **RBAC:** `researcher` (default on registration) and `admin` (bootstrap env/seed only).
- **Ownership Isolation:** Every database query filters by `owner_id`/`user_id == current_user.id`.

## Transport, Input & File Security
- Strict CORS allowlist via `CORS_ORIGINS`.
- Sliding-window rate limiting (tighter cap on `/auth/login` and `/auth/register`).
- Response headers: `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy`.
- Safe uploads: allowlisted extensions, MIME consistency check, PDF magic byte check, null-byte check for text, size limit, UUID storage key, `Path.relative_to` traversal guard, SHA-256 checksum, no execution.
- Safe error envelopes: no stack traces, SQL errors, or secrets returned to clients.

## Privacy by Design
- User documents are **never** used to train models by default (`allow_model_training_on_data: false`).
- Retention settings and audit redaction preferences are visible in `/settings`.
- Secret redaction filters logs and tool invocation records before persistence.
