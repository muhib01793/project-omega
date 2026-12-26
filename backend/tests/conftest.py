"""Shared pytest fixtures using an isolated temporary SQLite database and upload directory."""

from __future__ import annotations

import os
import tempfile
from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

_TMP_DIR = tempfile.TemporaryDirectory(prefix="omega_tests_")
_TMP_DB = Path(_TMP_DIR.name) / "test_omega.db"
_TMP_UPLOADS = Path(_TMP_DIR.name) / "uploads"

os.environ["APP_ENV"] = "test"
os.environ["SECRET_KEY"] = "pytest-secret-key-for-testing-only-0123456789abcdef"
os.environ["DATABASE_URL"] = f"sqlite:///{_TMP_DB.as_posix()}"
os.environ["LOCAL_STORAGE_PATH"] = _TMP_UPLOADS.as_posix()
os.environ["LLM_PROVIDER"] = "unconfigured"
os.environ["ALLOW_DEMO_PROVIDER"] = "true"
os.environ["EMBEDDING_PROVIDER"] = "local-hash"

from app.core.config import get_settings  # noqa: E402

get_settings.cache_clear()

from app.core.security import hash_password  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.db.models import User  # noqa: E402
from app.db.session import create_db_engine, get_db  # noqa: E402
from app.main import create_app  # noqa: E402

test_engine = create_db_engine(f"sqlite:///{_TMP_DB.as_posix()}")
TestingSessionLocal = sessionmaker(
    bind=test_engine, autoflush=False, autocommit=False, expire_on_commit=False
)


def pytest_sessionfinish() -> None:
    test_engine.dispose()
    try:
        _TMP_DIR.cleanup()
    except OSError:
        pass


def _override_get_db() -> Generator[Session, None, None]:
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(autouse=True)
def reset_database() -> Generator[None, None, None]:
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)
    yield


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture()
def client() -> Generator[TestClient, None, None]:
    app = create_app()
    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as tc:
        yield tc


def register_user(
    client: TestClient, email: str, password: str = "StrongPass!123", name: str = "Researcher"
) -> dict[str, str]:
    resp = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "display_name": name},
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    return {
        "access_token": data["access_token"],
        "refresh_token": data["refresh_token"],
        "csrf_token": data["csrf_token"],
        "user_id": data["user"]["id"],
    }


def auth_headers(tokens: dict[str, str]) -> dict[str, str]:
    return {"Authorization": f"Bearer {tokens['access_token']}"}


@pytest.fixture()
def admin_headers(db_session: Session, client: TestClient) -> dict[str, str]:
    admin = User(
        email="admin@omega.local",
        password_hash=hash_password("AdminPass!123"),
        display_name="Omega Admin",
        role="admin",
        is_active=True,
    )
    db_session.add(admin)
    db_session.commit()
    resp = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@omega.local", "password": "AdminPass!123"},
    )
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}
