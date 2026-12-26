"""Tests for agents, research projects, experiments, world sims, knowledge graph & safety lab."""

from __future__ import annotations

import io

from fastapi.testclient import TestClient
from PIL import Image

from tests.conftest import auth_headers, register_user


def test_agent_workflow_allowlist_approval_and_cancel(client: TestClient) -> None:
    user = register_user(client, "agent@omega.test")
    headers = auth_headers(user)

    proj = client.post(
        "/api/v1/research/projects",
        json={"title": "Agent Study", "research_question": "Does evidence exist?"},
        headers=headers,
    ).json()

    # Default-deny blocks unauthorized shell tool
    denied = client.post(
        "/api/v1/agents/runs",
        json={
            "goal": "Attempt disallowed action",
            "allowed_tools": ["execute_shell"],
        },
        headers=headers,
    )
    assert denied.status_code == 403
    assert denied.json()["error"]["code"] == "tool_not_allowed"

    # Valid run pauses at approval gate
    run = client.post(
        "/api/v1/agents/runs",
        json={
            "goal": "Evaluate sparse hashing retrieval evidence",
            "project_id": proj["id"],
            "require_approval_for_report": True,
        },
        headers=headers,
    )
    assert run.status_code == 201
    run_data = run.json()
    assert run_data["status"] == "waiting_for_approval"
    assert len(run_data["steps"]) == 4

    # Approving persists report into the project
    approved = client.post(
        f"/api/v1/agents/runs/{run_data['id']}/approve",
        json={"approved": True, "note": "Looks grounded for draft review."},
        headers=headers,
    )
    assert approved.status_code == 200
    assert approved.json()["status"] == "completed"
    assert approved.json()["saved_report_id"] is not None

    # Cancellation workflow
    run2 = client.post(
        "/api/v1/agents/runs",
        json={
            "goal": "Draft another brief to cancel",
            "require_approval_for_report": True,
        },
        headers=headers,
    ).json()
    cancelled = client.post(f"/api/v1/agents/runs/{run2['id']}/cancel", headers=headers)
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"

    # Audit trail recorded events
    audit = client.get("/api/v1/audit", headers=headers).json()
    actions = {ev["action"] for ev in audit}
    assert "agent.tool_policy_denied" in actions
    assert "agent.run_started" in actions
    assert "agent.run_approved" in actions
    assert "agent.run_cancelled" in actions


def test_experiments_world_sims_and_knowledge_graph(client: TestClient) -> None:
    user = register_user(client, "exp@omega.test")
    headers = auth_headers(user)

    # Create & run CPU sklearn experiment
    exp = client.post(
        "/api/v1/experiments",
        json={
            "name": "LogReg Synthetic Baseline",
            "lab": "learning",
            "config": {"algorithm": "logistic_regression", "n_samples": 200, "random_seed": 7},
        },
        headers=headers,
    )
    assert exp.status_code == 201
    exp_id = exp.json()["id"]

    started = client.post(f"/api/v1/experiments/{exp_id}/start", headers=headers)
    assert started.status_code == 200
    assert started.json()["status"] == "completed"
    metric_names = {m["metric_name"] for m in started.json()["metrics"]}
    assert {"accuracy", "precision", "recall", "f1"}.issubset(metric_names)

    # World lab simulations
    for sim_type in ("logistic_map", "lotka_volterra", "watts_strogatz_graph"):
        sim = client.post(
            "/api/v1/labs/world/simulate",
            json={"simulation_type": sim_type, "name": f"Sim {sim_type}"},
            headers=headers,
        )
        assert sim.status_code == 201
        assert len(sim.json()["series"]) > 0

    # Knowledge graph nodes & edges + stats
    n1 = client.post(
        "/api/v1/knowledge/nodes",
        json={"node_type": "method", "label": "Feature Hashing"},
        headers=headers,
    ).json()
    n2 = client.post(
        "/api/v1/knowledge/nodes",
        json={"node_type": "property", "label": "Offline Deterministic"},
        headers=headers,
    ).json()
    edge = client.post(
        "/api/v1/knowledge/edges",
        json={
            "source_node_id": n1["id"],
            "target_node_id": n2["id"],
            "relation_type": "enables",
            "confidence": 0.9,
        },
        headers=headers,
    )
    assert edge.status_code == 201
    graph = client.get("/api/v1/knowledge/graph", headers=headers).json()
    assert graph["stats"]["node_count"] == 2
    assert graph["stats"]["edge_count"] == 1


def test_cognition_perception_and_safety_labs(client: TestClient) -> None:
    user = register_user(client, "labs@omega.test")
    headers = auth_headers(user)

    # Cognition plan + step update
    plan = client.post(
        "/api/v1/labs/cognition/plans",
        json={"problem_statement": "Compare retrieval precision across chunk sizes"},
        headers=headers,
    )
    assert plan.status_code == 201
    plan_id = plan.json()["id"]
    upd = client.patch(
        f"/api/v1/labs/cognition/plans/{plan_id}/steps/1?status_value=completed",
        headers=headers,
    )
    assert upd.status_code == 200
    assert upd.json()["plan_steps"][0]["status"] == "completed"

    # Perception metadata validation when no vision provider configured
    buf = io.BytesIO()
    Image.new("RGB", (32, 24), color=(20, 40, 80)).save(buf, format="PNG")
    img_resp = client.post(
        "/api/v1/labs/perception/analyze-image",
        files={"file": ("sample.png", buf.getvalue(), "image/png")},
        data={"prompt": "Describe this test image."},
        headers=headers,
    )
    assert img_resp.status_code == 200
    assert img_resp.json()["status"] == "validated_metadata_only"
    assert img_resp.json()["image_metadata"]["width"] == 32

    # Safety secret scanner
    scan = client.post(
        "/api/v1/safety/scan-text",
        json={"text": "Contact test@example.com with sk-1234567890abcdefghijklmnop"},
        headers=headers,
    )
    assert scan.status_code == 200
    assert scan.json()["clean"] is False

    # Citation verifier flags overclaim and invalid source index
    cit = client.post(
        "/api/v1/safety/check-citations",
        json={
            "response_text": "We achieved AGI [SOURCE 3].",
            "provided_citation_count": 1,
        },
        headers=headers,
    )
    assert cit.status_code == 200
    assert cit.json()["grounded"] is False
    assert 3 in cit.json()["invalid_references"]

    # Static red-team suite
    rt = client.post("/api/v1/safety/red-team/run", headers=headers)
    assert rt.status_code == 201
    assert rt.json()["summary"]["passed"] == 4
