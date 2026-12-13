from pathlib import Path
from fastapi.testclient import TestClient

from app.main import create_app


def test_v85_v88_workspace_isolation_and_backend_rbac(tmp_path: Path):
    client = TestClient(create_app(db_path=tmp_path / "phase1.db"))

    # 1. v87: Workspace context & creating isolated bank project space
    ctx0 = client.get("/api/workspace/context").json()
    assert ctx0["active_project_id"] == "default" and ctx0["active_role"] == "PMO"
    assert len(ctx0["projects"]) >= 2

    created = client.post(
        "/api/workspace/projects",
        json={"project_id": "suzhou_bank", "name": "苏州银行 · 1104/EAST5 实施空间", "bank_type": "城商行"},
    ).json()
    assert created["status"] == "created"
    assert any(p["project_id"] == "suzhou_bank" for p in created["projects"])

    # 2. v87: Verify strict data isolation between default and suzhou_bank
    client.post(
        "/api/core-prod/asr/rules",
        headers={"X-RegPilot-Project-Id": "default"},
        json={"wrong": "默认行黑话", "right": "DEFAULT_CORE_TBL"},
    )
    client.post(
        "/api/core-prod/asr/rules",
        headers={"X-RegPilot-Project-Id": "suzhou_bank"},
        json={"wrong": "苏州行黑话", "right": "SUZHOU_CORE_TBL"},
    )
    rules_def = client.get("/api/core-prod/asr/rules", headers={"X-RegPilot-Project-Id": "default"}).json()
    rules_sz = client.get("/api/core-prod/asr/rules", headers={"X-RegPilot-Project-Id": "suzhou_bank"}).json()
    assert any(r["right"] == "DEFAULT_CORE_TBL" for r in rules_def["rules"])
    assert not any(r["right"] == "SUZHOU_CORE_TBL" for r in rules_def["rules"])
    assert any(r["right"] == "SUZHOU_CORE_TBL" for r in rules_sz["rules"])
    assert not any(r["right"] == "DEFAULT_CORE_TBL" for r in rules_sz["rules"])

    # 3. v88: Backend mandatory RBAC enforcement
    r_deny_etl = client.post(
        "/api/core-prod/ledgers/LDG-001/validate-and-approve",
        headers={"X-RegPilot-Role": "ETL_DEV"},
        json={"approver": "研发人员"},
    )
    assert r_deny_etl.status_code == 403 and "RBAC 拦截" in r_deny_etl.json()["detail"]

    r_deny_qa = client.post(
        "/api/sandbox/reset",
        headers={"X-RegPilot-Role": "QA_TESTER"},
    )
    assert r_deny_qa.status_code == 403 and "RBAC 拦截" in r_deny_qa.json()["detail"]

    r_allow_approver = client.post(
        "/api/core-prod/ledgers/LDG-001/validate-and-approve",
        headers={"X-RegPilot-Role": "BANK_APPROVER"},
        json={"approver": "李媛(行方风控)"},
    )
    assert r_allow_approver.status_code == 200
    assert r_allow_approver.headers["X-RegPilot-Active-Role"] == "BANK_APPROVER"

    # 4. v85-v88: OpenAPI count >= 158
    openapi = client.get("/openapi.json").json()
    assert len(openapi["paths"]) >= 158
