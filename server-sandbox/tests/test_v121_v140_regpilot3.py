from pathlib import Path
from fastapi.testclient import TestClient

from app.main import create_app


def test_v121_v140_regpilot3_auth_lockout_precheck_and_200_openapi(tmp_path: Path):
    client = TestClient(create_app(db_path=tmp_path / "v140.db"))

    # 1. v121: Persistent user creation, password change & 5-attempt brute-force lockout (HTTP 423)
    cu = client.post(
        "/api/auth/users",
        json={"username": "bank_qa_01", "password": "InitPassword1", "role": "QA_TESTER", "display_name": "城商行测试专员"},
    ).json()
    assert cu["username"] == "bank_qa_01"

    cp = client.post(
        "/api/auth/change-password",
        json={"username": "bank_qa_01", "old_password": "InitPassword1", "new_password": "NewPassword2"},
    ).json()
    assert cp["status"] == "password_updated"

    # Trigger 5 failed logins -> HTTP 423 Locked
    last_status = 0
    for _ in range(5):
        r = client.post("/api/auth/login", json={"username": "bank_qa_01", "password": "wrong_password"})
        last_status = r.status_code
    assert last_status == 423

    # PMO unlocks via toggle_user_status(disabled=False)
    un = client.post("/api/auth/users/bank_qa_01/status", json={"disabled": False}).json()
    assert un["disabled"] is False
    ok = client.post("/api/auth/login", json={"username": "bank_qa_01", "password": "NewPassword2"})
    assert ok.status_code == 200 and ok.json()["user"]["role"] == "QA_TESTER"

    # 2. v122: SSO Providers
    sso = client.get("/api/auth/sso/providers").json()
    assert len(sso["providers"]) == 3

    # 3. v126: 5-Dimension Pre-Submission Green-Code Gate & Certificate
    gate = client.post("/api/v3/precheck/run", json={"table_name": "rpt_east5_xdjj", "regime": "EAST 5.0"}).json()
    assert gate["certificate_id"].startswith("CERT-2026Q4-")
    assert len(gate["dimensions"]) == 5 and gate["rows_inspected"] > 0

    cert = client.get("/api/v3/precheck/certificate").json()
    assert cert["certificate_id"] == gate["certificate_id"]

    # 4. v128 & v129: Peer Benchmark & Window Command Board
    bm = client.get("/api/v3/benchmark").json()
    assert len(bm["metrics"]) == 4

    wb = client.get("/api/v3/window-board").json()
    assert len(wb["regimes"]) == 4

    rel = client.get("/api/v3/release-info").json()
    assert rel["version"] == "SDD v140.0 GA"

    # 5. OpenAPI count >= 196!
    openapi = client.get("/openapi.json").json()
    assert len(openapi["paths"]) >= 196
