"""Authentication routes: register, login, refresh rotation, logout, me."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, Request, Response, status
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.errors import AppError
from app.core.security import (
    create_access_token,
    generate_csrf_token,
    generate_opaque_token,
    hash_password,
    hash_token,
    normalize_email,
    verify_password,
)
from app.db.models import RefreshToken, User, UserSettings
from app.db.session import get_db
from app.modules.audit.router import record_audit_event

router = APIRouter(prefix="/auth", tags=["auth"])


class RegisterRequest(BaseModel):
    email: str
    password: str = Field(min_length=8, max_length=128)
    display_name: str = Field(min_length=2, max_length=120)

    @field_validator("email")
    @classmethod
    def _check_email(cls, v: str) -> str:
        return normalize_email(v)


class LoginRequest(BaseModel):
    email: str
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def _check_email(cls, v: str) -> str:
        return normalize_email(v)


class RefreshRequest(BaseModel):
    refresh_token: str | None = None


class UserOut(BaseModel):
    id: str
    email: str
    display_name: str
    role: str
    is_active: bool
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_at: datetime
    csrf_token: str
    user: UserOut


def _user_out(user: User) -> UserOut:
    return UserOut(
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        role=user.role,
        is_active=user.is_active,
        created_at=user.created_at,
    )


def _issue_tokens(db: Session, user: User, response: Response) -> TokenResponse:
    settings = get_settings()
    access_token, access_exp = create_access_token(user.id, user.role)
    raw_refresh = generate_opaque_token()
    refresh_exp = datetime.now(UTC) + timedelta(days=settings.refresh_token_expire_days)
    db.add(
        RefreshToken(
            token_hash=hash_token(raw_refresh),
            user_id=user.id,
            expires_at=refresh_exp,
        )
    )
    db.commit()

    csrf_token = generate_csrf_token()
    response.set_cookie(
        key=settings.access_cookie_name,
        value=access_token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        max_age=settings.access_token_expire_minutes * 60,
        path="/",
    )
    response.set_cookie(
        key=settings.refresh_cookie_name,
        value=raw_refresh,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        max_age=settings.refresh_token_expire_days * 86400,
        path="/",
    )
    response.set_cookie(
        key=settings.csrf_cookie_name,
        value=csrf_token,
        httponly=False,
        secure=settings.cookie_secure,
        samesite="lax",
        max_age=settings.refresh_token_expire_days * 86400,
        path="/",
    )

    return TokenResponse(
        access_token=access_token,
        refresh_token=raw_refresh,
        expires_at=access_exp,
        csrf_token=csrf_token,
        user=_user_out(user),
    )


def _clear_cookies(response: Response) -> None:
    settings = get_settings()
    for name in (
        settings.access_cookie_name,
        settings.refresh_cookie_name,
        settings.csrf_cookie_name,
    ):
        response.delete_cookie(key=name, path="/")


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(
    payload: RegisterRequest,
    response: Response,
    db: Session = Depends(get_db),
) -> TokenResponse:
    existing = db.scalar(select(User).where(User.email == payload.email))
    if existing is not None:
        raise AppError(
            "An account with this email already exists.",
            code="email_already_registered",
            status_code=409,
        )

    user = User(
        email=payload.email,
        password_hash=hash_password(payload.password),
        display_name=payload.display_name.strip(),
        role="researcher",
        is_active=True,
    )
    db.add(user)
    db.flush()
    db.add(UserSettings(user_id=user.id, preferences={"theme": "dark-omega"}))
    db.commit()
    db.refresh(user)

    tokens = _issue_tokens(db, user, response)
    record_audit_event(
        db,
        user_id=user.id,
        action="auth.register",
        resource_type="user",
        resource_id=user.id,
        metadata={"role": user.role},
    )
    return tokens


@router.post("/login", response_model=TokenResponse)
def login(
    payload: LoginRequest,
    response: Response,
    db: Session = Depends(get_db),
) -> TokenResponse:
    user = db.scalar(select(User).where(User.email == payload.email))
    if user is None or not verify_password(payload.password, user.password_hash):
        record_audit_event(
            db,
            user_id=user.id if user else None,
            actor_type="user",
            action="auth.login_failed",
            resource_type="user",
            resource_id=user.id if user else None,
            outcome="denied",
            metadata={"reason": "invalid_credentials"},
        )
        raise AppError(
            "Invalid email or password.",
            code="invalid_credentials",
            status_code=401,
        )
    if not user.is_active:
        raise AppError("Account is disabled.", code="account_disabled", status_code=403)

    tokens = _issue_tokens(db, user, response)
    record_audit_event(
        db,
        user_id=user.id,
        action="auth.login",
        resource_type="user",
        resource_id=user.id,
    )
    return tokens


@router.post("/refresh", response_model=TokenResponse)
def refresh_session(
    request: Request,
    response: Response,
    payload: RefreshRequest | None = None,
    db: Session = Depends(get_db),
) -> TokenResponse:
    settings = get_settings()
    raw_token = (payload.refresh_token if payload else None) or request.cookies.get(
        settings.refresh_cookie_name
    )
    if not raw_token:
        raise AppError("Refresh token is required.", code="missing_refresh_token", status_code=401)

    token_rec = db.scalar(
        select(RefreshToken).where(RefreshToken.token_hash == hash_token(raw_token))
    )
    now = datetime.now(UTC)
    if token_rec is None or token_rec.revoked_at is not None:
        raise AppError("Invalid or revoked refresh token.", code="invalid_refresh", status_code=401)

    expires_at = token_rec.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=UTC)
    if expires_at < now:
        raise AppError("Refresh token has expired.", code="refresh_expired", status_code=401)

    user = db.get(User, token_rec.user_id)
    if user is None or not user.is_active:
        raise AppError("User account is inactive.", code="unauthorized", status_code=401)

    # Rotate refresh token
    token_rec.revoked_at = now
    db.commit()
    return _issue_tokens(db, user, response)


@router.post("/logout")
def logout(
    request: Request,
    response: Response,
    payload: RefreshRequest | None = None,
    db: Session = Depends(get_db),
) -> dict[str, str]:
    settings = get_settings()
    raw_token = (payload.refresh_token if payload else None) or request.cookies.get(
        settings.refresh_cookie_name
    )
    if raw_token:
        token_rec = db.scalar(
            select(RefreshToken).where(RefreshToken.token_hash == hash_token(raw_token))
        )
        if token_rec is not None and token_rec.revoked_at is None:
            token_rec.revoked_at = datetime.now(UTC)
            db.commit()
    _clear_cookies(response)
    return {"status": "logged_out"}


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)) -> UserOut:
    return _user_out(current_user)
