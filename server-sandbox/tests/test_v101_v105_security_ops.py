import time
from pathlib import Path
from fastapi.testclient import TestClient

from app.main import create_app


def test_v101_v105_jwt_auth_async_jobs_backup_and_audit_csv(tmp_path: Path):
    client = TestClient(create_app(db_path=tmp_path / "v105.db"))

    # 1. v101: JWT Auth login, valid token verification, tampered token 401 & JWT-enforced RBAC
    accts = client.get("/api/auth/demo-accounts").json()
    assert len(accts["accounts"]) == 4

    bad_login = client.post("/api/auth/login", json={"username": "pmo", "password": "wrong"})
    assert bad_login.status_code == 401

    etl_login = client.post("/api/auth/login", json={"username": "etldev", "password": "EtlDev@2026"}).json()
    etl_jwt = etl_login["access_token"]
    assert etl_login["user"]["role"] == "ETL_DEV"

    me_etl = client.get("/api/auth/me", headers={"Authorization": f"Bearer {etl_jwt}"}).json()
    assert me_etl["active_role"] == "ETL_DEV" and me_etl["permissions"]["can_approve_ledger"] is False

    # Tampered JWT must be rejected with 401
    tampered = client.get("/api/auth/me", headers={"Authorization": f"Bearer {etl_jwt}tamper"})
    assert tampered.status_code == 401

    # Even if client tries to spoof X-RegPilot-Role=PMO, signed JWT role (ETL_DEV) wins -> 403!
    spoof = client.post(
        "/api/core-prod/ledgers/LDG-001/validate-and-approve",
        headers={"Authorization": f"Bearer {etl_jwt}", "X-RegPilot-Role": "PMO"},
        json={"approver": "伪造审批"},
    )
    assert spoof.status_code == 403

    # 2. v102: Async Job Queue submit & poll until COMPLETED
    sub = client.post(
        "/api/jobs/submit",
        json={"job_type": "policy_impact_scan", "title": "后台六层血缘影响评估"},
    ).json()
    job_id = sub["job_id"]
    final_job = sub
    for _ in range(30):
        final_job = client.get(f"/api/jobs/{job_id}").json()
        if final_job["status"] in ("COMPLETED", "FAILED"):
            break
        time.sleep(0.05)
    assert final_job["status"] == "COMPLETED" and final_job["progress_pct"] == 100
    assert final_job["result"]["impacted_layers"] >= 4
    assert client.get("/api/jobs").json()["total"] >= 1

    # 3. v103: SQLite Snapshot Backup & Restore (with data rollback verification)
    client.post("/api/core-prod/asr/rules", json={"wrong": "备份前词条", "right": "BEFORE_BKP"})
    bkp = client.post("/api/ops/backup", json={"label": "单元测试快照"}).json()
    bkp_id = bkp["backup_id"]
    assert bkp["size_bytes"] > 0

    client.post("/api/core-prod/asr/rules", json={"wrong": "备份后脏词条", "right": "AFTER_BKP"})
    assert any(r["right"] == "AFTER_BKP" for r in client.get("/api/core-prod/asr/rules").json()["rules"])

    # ETL_DEV cannot restore backup (403)
    deny_res = client.post(f"/api/ops/restore/{bkp_id}", headers={"Authorization": f"Bearer {etl_jwt}"})
    assert deny_res.status_code == 403

    # PMO restores backup -> AFTER_BKP disappears!
    pmo_login = client.post("/api/auth/login", json={"username": "pmo", "password": "RegPilot@2026"}).json()
    ok_res = client.post(
        f"/api/ops/restore/{bkp_id}",
        headers={"Authorization": f"Bearer {pmo_login['access_token']}"},
    )
    assert ok_res.status_code == 200 and ok_res.json()["status"] == "restored"
    rules_after = client.get("/api/core-prod/asr/rules").json()["rules"]
    assert any(r["right"] == "BEFORE_BKP" for r in rules_after)
    assert not any(r["right"] == "AFTER_BKP" for r in rules_after)

    # 4. v104: Signed Compliance Audit CSV Export
    csv_resp = client.get("/api/ops/audit/export.csv")
    assert csv_resp.status_code == 200
    assert "#SHA256_SIGNATURE" in csv_resp.text and "SQLITE_BACKUP_RESTORE" in csv_resp.text

    # 5. OpenAPI count >= 178!
    openapi = client.get("/openapi.json").json()
    assert len(openapi["paths"]) >= 178
