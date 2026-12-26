"""Tests for authentication, token rotation, RBAC, CSRF, and strict user data isolation."""

from __future__ import annotations

from fastapi.testclient import TestClient

from tests.conftest import auth_headers, register_user


def test_health_endpoint(client: TestClient) -> None:
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["database"]["connected"] is True


def test_register_login_refresh_logout(client: TestClient) -> None:
    tokens = register_user(client, "alice@omega.test", name="Alice")
    me = client.get("/api/v1/auth/me", headers=auth_headers(tokens))
    assert me.status_code == 200
    assert me.json()["email"] == "alice@omega.test"
    assert me.json()["role"] == "researcher"

    # Duplicate register fails cleanly
    dup = client.post(
        "/api/v1/auth/register",
        json={"email": "alice@omega.test", "password": "StrongPass!123", "display_name": "Alice2"},
    )
    assert dup.status_code == 409

    # Wrong password returns safe error without internal details
    bad = client.post(
        "/api/v1/auth/login",
        json={"email": "alice@omega.test", "password": "WrongPassword!"},
    )
    assert bad.status_code == 401
    assert "error" in bad.json()

    # Refresh token rotation
    refreshed = client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert refreshed.status_code == 200
    new_refresh = refreshed.json()["refresh_token"]
    assert new_refresh != tokens["refresh_token"]

    # Reusing rotated token fails
    reuse = client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert reuse.status_code == 401

    # Logout revokes current refresh token
    out = client.post("/api/v1/auth/logout", json={"refresh_token": new_refresh})
    assert out.status_code == 200
    after_logout = client.post("/api/v1/auth/refresh", json={"refresh_token": new_refresh})
    assert after_logout.status_code == 401


def test_csrf_required_for_cookie_mutations(client: TestClient) -> None:
    register_user(client, "cookie@omega.test", name="Cookie User")
    # TestClient automatically stores cookies from register response
    no_csrf = client.post("/api/v1/research/projects", json={"title": "Blocked Project"})
    assert no_csrf.status_code == 403
    assert no_csrf.json()["error"]["code"] == "csrf_invalid"


def test_strict_user_data_isolation(client: TestClient) -> None:
    alice = register_user(client, "alice.iso@omega.test", name="Alice")
    bob = register_user(client, "bob.iso@omega.test", name="Bob")

    # Alice creates project, conversation, document, experiment, knowledge node
    proj = client.post(
        "/api/v1/research/projects",
        json={"title": "Alice Private Study"},
        headers=auth_headers(alice),
    )
    assert proj.status_code == 201
    proj_id = proj.json()["id"]

    conv = client.post(
        "/api/v1/conversations",
        json={"title": "Alice Secret Chat"},
        headers=auth_headers(alice),
    )
    conv_id = conv.json()["id"]

    doc = client.post(
        "/api/v1/documents",
        files={"file": ("alice.txt", b"Proprietary synthetic notes for Alice.", "text/plain")},
        headers=auth_headers(alice),
    )
    doc_id = doc.json()["id"]

    exp = client.post(
        "/api/v1/experiments",
        json={"name": "Alice Run", "lab": "learning"},
        headers=auth_headers(alice),
    )
    exp_id = exp.json()["id"]

    node = client.post(
        "/api/v1/knowledge/nodes",
        json={"node_type": "concept", "label": "Alice Node"},
        headers=auth_headers(alice),
    )
    assert node.status_code == 201

    # Bob cannot read Alice's resources
    assert client.get(f"/api/v1/research/projects/{proj_id}", headers=auth_headers(bob)).status_code == 404
    assert client.get(f"/api/v1/conversations/{conv_id}", headers=auth_headers(bob)).status_code == 404
    assert client.get(f"/api/v1/documents/{doc_id}", headers=auth_headers(bob)).status_code == 404
    assert client.get(f"/api/v1/experiments/{exp_id}", headers=auth_headers(bob)).status_code == 404
    assert client.get("/api/v1/knowledge/nodes", headers=auth_headers(bob)).json() == []
    assert client.get("/api/v1/audit", headers=auth_headers(bob)).json() == [
        e for e in client.get("/api/v1/audit", headers=auth_headers(bob)).json() if e["user_id"] == bob["user_id"]
    ]


def test_admin_rbac(client: TestClient, admin_headers: dict[str, str]) -> None:
    researcher = register_user(client, "res@omega.test", name="Researcher")
    assert (
        client.get("/api/v1/admin/system-status", headers=auth_headers(researcher)).status_code == 403
    )
    ok = client.get("/api/v1/admin/system-status", headers=admin_headers)
    assert ok.status_code == 200
    assert ok.json()["database"]["connected"] is True
