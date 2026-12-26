"""Shared FastAPI dependencies for authentication, authorization, and CSRF checks."""

from __future__ import annotations

import jwt
from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AppError
from app.core.security import decode_access_token, verify_csrf_token
from app.db.models import User
from app.db.session import get_db

_SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


def _extract_token(request: Request) -> tuple[str | None, bool]:
    """Extract access token from Authorization header or HttpOnly cookie.

    Returns (token, from_cookie).
    """
    auth_header = request.headers.get("Authorization", "")
    if auth_header.lower().startswith("bearer "):
        token = auth_header[7:].strip()
        if token:
            return token, False
    settings = get_settings()
    cookie_token = request.cookies.get(settings.access_cookie_name)
    if cookie_token:
        return cookie_token, True
    return None, False


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    """Authenticate the caller via Bearer JWT or HttpOnly cookie (with CSRF check)."""
    settings = get_settings()
    token, from_cookie = _extract_token(request)
    if not token:
        raise AppError(
            "Authentication required.",
            code="unauthorized",
            status_code=401,
        )

    # Enforce double-submit CSRF token when using cookie authentication on mutating routes
    if from_cookie and request.method.upper() not in _SAFE_METHODS:
        csrf_cookie = request.cookies.get(settings.csrf_cookie_name)
        csrf_header = request.headers.get("X-CSRF-Token")
        if not verify_csrf_token(csrf_cookie, csrf_header):
            raise AppError(
                "CSRF validation failed.",
                code="csrf_invalid",
                status_code=403,
            )

    try:
        payload = decode_access_token(token)
    except jwt.ExpiredSignatureError as exc:
        raise AppError("Access token has expired.", code="token_expired", status_code=401) from exc
    except jwt.InvalidTokenError as exc:
        raise AppError("Invalid access token.", code="invalid_token", status_code=401) from exc

    user_id = str(payload.get("sub", ""))
    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise AppError("User account not found or inactive.", code="unauthorized", status_code=401)
    return user


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    """Ensure the authenticated user holds the admin role."""
    if current_user.role != "admin":
        raise AppError(
            "Administrator privileges are required for this action.",
            code="forbidden",
            status_code=403,
        )
    return current_user
