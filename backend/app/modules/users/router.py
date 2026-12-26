"""User profile & privacy settings routes."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.models import User, UserSettings
from app.db.session import get_db
from app.modules.audit.router import record_audit_event

router = APIRouter(prefix="/users", tags=["users"])


class UserSettingsOut(BaseModel):
    user_id: str
    display_name: str
    email: str
    role: str
    preferences: dict[str, Any]
    privacy_settings: dict[str, Any]


class UpdateSettingsRequest(BaseModel):
    display_name: str | None = Field(default=None, min_length=2, max_length=120)
    preferences: dict[str, Any] | None = None
    privacy_settings: dict[str, Any] | None = None


@router.get("/settings", response_model=UserSettingsOut)
def get_settings_route(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserSettingsOut:
    us = db.get(UserSettings, current_user.id)
    if us is None:
        us = UserSettings(user_id=current_user.id, preferences={"theme": "dark-omega"})
        db.add(us)
        db.commit()
        db.refresh(us)
    return UserSettingsOut(
        user_id=current_user.id,
        display_name=current_user.display_name,
        email=current_user.email,
        role=current_user.role,
        preferences=us.preferences,
        privacy_settings=us.privacy_settings,
    )


@router.put("/settings", response_model=UserSettingsOut)
def update_settings_route(
    payload: UpdateSettingsRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserSettingsOut:
    if payload.display_name:
        current_user.display_name = payload.display_name.strip()
    us = db.get(UserSettings, current_user.id)
    if us is None:
        us = UserSettings(user_id=current_user.id, preferences={})
        db.add(us)
        db.flush()
    if payload.preferences is not None:
        us.preferences = {**us.preferences, **payload.preferences}
    if payload.privacy_settings is not None:
        us.privacy_settings = {**us.privacy_settings, **payload.privacy_settings}
    db.commit()
    db.refresh(us)
    record_audit_event(
        db,
        user_id=current_user.id,
        action="user.settings_updated",
        resource_type="user_settings",
        resource_id=current_user.id,
    )
    return UserSettingsOut(
        user_id=current_user.id,
        display_name=current_user.display_name,
        email=current_user.email,
        role=current_user.role,
        preferences=us.preferences,
        privacy_settings=us.privacy_settings,
    )
