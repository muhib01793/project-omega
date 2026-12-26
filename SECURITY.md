# Security Policy

## Reporting a Vulnerability
Please do **not** open a public issue containing credentials, exploit payloads, or private user data. Contact the repository maintainers privately with steps to reproduce, affected component, and potential impact.

## Implemented MVP Controls
- Argon2id password hashing (`argon2-cffi`).
- Signed JWT access tokens + SHA-256-hashed rotating refresh tokens.
- Cookie double-submit CSRF protection and CORS allowlist.
- Strict per-user ownership checks and role-based access control (`researcher`, `admin`).
- Safe upload validation (extension allowlist, MIME check, magic signatures, UUID storage keys, path traversal protection, no execution).
- Automatic secret redaction in logs and audit records.
- Default-deny bounded agent tool allowlist (no shell execution in API process).
- Security response headers (`nosniff`, `DENY`, `strict-origin-when-cross-origin`, `Permissions-Policy`).
