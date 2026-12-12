from __future__ import annotations

import json
from fastapi.testclient import TestClient

from app.main import create_app


def _parse_sse(raw: str):
    events = []
    for line in raw.splitlines():
        if line.startswith("data: "):
            events.append(json.loads(line[6:]))
    return events


def test_full_api_lifecycle_and_hitl_deploy():
    client = TestClient(create_app())

    # 1. Health & Specs
    h = client.get("/api/health").json()
    assert h["status"] == "ok"
    assert h["agents_loaded"] == 13

    sp = client.get("/api/specs").json()
    assert len(sp["agents"]) == 13

    # 2. Overview & Sandbox endpoints
    ov = client.get("/api/project/overview").json()
    assert ov["kpis"]["compliance_high_risks"] >= 2
    assert client.get("/api/sandbox/quality-tests").status_code == 200
    assert client.get("/api/sandbox/reconcile/init-hist").status_code == 200
    assert client.get("/api/sandbox/reconcile/detail").status_code == 200
    assert client.get("/api/sandbox/cross-regime").status_code == 200

    # 3. Delivery Docs & Weekly Report
    doc = client.get("/api/docs/delivery/TEST_REPORT").json()
    assert "跨监管制度校验矩阵" in doc["markdown_content"]
    wk = client.get("/api/docs/weekly").json()
    assert "LN20260014" in wk["markdown_content"]

    # 4. Run SSH remote deploy Agent -> triggers HITL gate -> approve -> execute SSE deploy
    agent_resp = client.post(
        "/api/agents/13_ssh_remote_deployer/run",
        json={"host_id": "PROD-REG-APP-02", "package_version": "reg-platform-v5.4.2-2026Q4"},
    )
    assert agent_resp.status_code == 200
    evts = _parse_sse(agent_resp.text)
    hitl_evt = next(e for e in evts if e["event"] == "hitl_required")
    req_id = hitl_evt["request"]["id"]

    # Trying to deploy without token must fail with 403
    blocked = client.post(
        "/api/deploy/ssh/execute",
        json={"mode": "SSH_REMOTE", "host_id": "PROD-REG-APP-02"},
    )
    assert blocked.status_code == 403

    # Approve HITL request
    dec = client.post(f"/api/hitl/{req_id}/decision", json={"approved": True, "comment": "同意发布"}).json()
    token = dec["request"]["token"]
    assert token

    # Execute SSH deploy stream with valid HITL token
    dep_resp = client.post(
        "/api/deploy/ssh/execute",
        json={
            "mode": "SSH_REMOTE",
            "host_id": "PROD-REG-APP-02",
            "package_version": "reg-platform-v5.4.2-2026Q4",
            "hitl_token": token,
        },
    )
    assert dep_resp.status_code == 200
    dep_evts = _parse_sse(dep_resp.text)
    assert dep_evts[-1]["event"] == "done"
    assert dep_evts[-1]["record"]["status"] == "SUCCESS"
