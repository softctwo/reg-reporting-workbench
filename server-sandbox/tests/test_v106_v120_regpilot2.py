import sqlite3
from pathlib import Path
from fastapi.testclient import TestClient

from app.main import create_app


def test_v106_v120_regpilot2_full_capabilities(tmp_path: Path):
    client = TestClient(create_app(db_path=tmp_path / "v120.db"))

    # 1. v107: Real external SQLite read-only DSN probe
    ext_db = tmp_path / "bank_core_ext.db"
    conn = sqlite3.connect(str(ext_db))
    conn.execute("CREATE TABLE ods_ext_loan (loan_id TEXT, bal REAL)")
    conn.execute("INSERT INTO ods_ext_loan VALUES ('EXT-001', 500000.0), ('EXT-002', 800000.0)")
    conn.commit()
    conn.close()

    pr = client.post(
        "/api/prod-bridge/probe-dsn",
        json={"dsn": f"sqlite:///{ext_db}", "table_name": "ods_ext_loan", "sample_limit": 50},
    ).json()
    assert pr["driver"] == "sqlite3_readonly_live" and pr["connected"] is True
    assert "ods_ext_loan" in pr["tables_discovered"] and pr["sampled_rows"] == 2

    # 2. v112: 4-Stage Banking Approval Workflow
    apr = client.post("/api/v2/approvals", json={"title": "2026Q4 绿色信贷补录签发单"}).json()
    aid = apr["approval_id"]
    assert apr["stage_index"] == 1

    # Advance through 部门复核 -> 风控终审 -> 行领导签发 -> 已签发归档
    for _ in range(3):
        apr = client.post(f"/api/v2/approvals/{aid}/advance", json={"decision": "APPROVE"}).json()
    assert apr["status"] == "APPROVED_FINAL" and apr["stage_label"] == "已签发归档"

    # 3. v113: Cross-Period Variance Explainer + Word .docx
    var = client.get("/api/v2/variance/explain").json()
    assert var["alert_count"] >= 2 and len(var["top_driver_loans"]) >= 1
    var_doc = client.get("/api/v2/variance/report.docx")
    assert var_doc.status_code == 200 and var_doc.content[:4] == b"PK\x03\x04"

    # 4. v114: Intelligent SQL Performance & Index Advisor
    opt = client.post(
        "/api/v2/sql/optimize",
        json={
            "sql": "SELECT * FROM rdm_loan_detail WHERE SUBSTR(cust_id, 1, 3) = 'C01' AND loan_id NOT IN (SELECT id FROM tmp)",
            "dialect": "GaussDB/PG",
        },
    ).json()
    assert opt["performance_score"] < 70 and opt["findings_count"] >= 3
    assert any("CREATE INDEX" in ddl for ddl in opt["recommended_indexes"])

    # 5. v116 & v119: Prometheus /api/metrics & Security Self-Check
    met = client.get("/api/metrics")
    assert met.status_code == 200 and "regpilot_sandbox_tables_total" in met.text and "SDD_v120.0_GA" in met.text

    sec = client.get("/api/ops/security-selfcheck").json()
    assert sec["score"] == 100 and sec["passed_count"] == 6

    # 6. OpenAPI count >= 187!
    openapi = client.get("/openapi.json").json()
    assert len(openapi["paths"]) >= 187
