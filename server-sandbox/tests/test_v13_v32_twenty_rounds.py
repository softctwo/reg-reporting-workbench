from __future__ import annotations

from pathlib import Path
from fastapi.testclient import TestClient

from app.main import create_app


def test_v13_v32_twenty_round_capabilities(tmp_path: Path):
    client = TestClient(create_app(db_path=tmp_path / "v32.db"))

    # Train 1 (v13-v17): Core Regulatory Calculation Engines
    le = client.get("/api/analytics/large-exposures").json()
    assert le["breach_count"] >= 1  # LN20260014 18.5M / 120M = 15.42% > 15%

    liq = client.get("/api/analytics/liquidity-gap").json()
    assert liq["lcr_pct"] > 100.0 and len(liq["buckets"]) == 5

    prov = client.get("/api/analytics/provision-coverage").json()
    assert prov["total_loan_balance"] > 0 and len(prov["breakdown"]) >= 2

    rel = client.get("/api/analytics/related-party").json()
    assert rel["related_group_total"] >= 16800000.0

    mp = client.get("/api/analytics/multiperiod-anomalies").json()
    assert mp["anomaly_count"] >= 1

    # Train 2 (v18-v22): Advanced Data Governance
    ddl = client.post(
        "/api/governance/parse-ddl",
        json={"ddl_sql": "CREATE TABLE ods_test_card (card_no VARCHAR(30) PRIMARY KEY, bal DECIMAL(18,2) NOT NULL COMMENT '卡余额');"},
    ).json()
    assert ddl["table_name"] == "ods_test_card" and ddl["column_count"] == 2

    prof = client.get("/api/governance/profile/rpt_east5_xdjj").json()
    assert prof["total_rows"] == 20
    ind_col = next(c for c in prof["columns"] if c["column"] == "industry_code")
    assert ind_col["null_count"] == 2

    assert len(client.get("/api/governance/formulas").json()["formulas"]) >= 7
    pii = client.get("/api/governance/pii-scan").json()
    assert pii["sensitive_fields_count"] >= 10
    trend = client.get("/api/governance/dq-trend").json()
    assert len(trend["points"]) >= 3

    # Train 3 (v23-v27): Operations & Regulator Interaction
    rec = client.post(
        "/api/ops/parse-receipt",
        json={"receipt_text": "EAST-ERR-1002 行业分类码空值 2笔\nG01_205 环比波动超阈值 1笔", "auto_create_tickets": True},
    ).json()
    assert rec["total_errors"] == 2 and len(rec["created_tickets"]) == 2

    fx = client.get("/api/ops/fx-reconcile").json()
    assert fx["diff_count"] == 1

    arc = client.post("/api/ops/archives", json={"label": "2026Q4 首次归档"}).json()["archive"]
    assert len(arc["sha256"]) == 64
    assert len(client.get("/api/ops/archives").json()["archives"]) == 1

    alert = client.get("/api/ops/alert-card?channel=feishu").json()
    assert alert["payload"]["msg_type"] == "interactive"

    inq_docx = client.post("/api/ops/inquiry-response/export.docx", json={"question": "请说明 G01_205 环比波动原因"})
    assert inq_docx.status_code == 200 and inq_docx.content[:4] == b"PK\x03\x04"

    # Train 4 (v28-v31): Executive Deck, Velocity & Sandbox Reset
    deck = client.get("/api/executive/steering-deck").json()
    assert len(deck["slides"]) == 8

    vel = client.get("/api/executive/team-velocity").json()
    assert vel["total_audited_actions"] >= 2

    rst = client.post("/api/sandbox/reset").json()
    assert rst["status"] == "reset_ok"

    # v32 OpenAPI contract scale check (>= 65 endpoints!)
    openapi = client.get("/openapi.json").json()
    assert len(openapi["paths"]) >= 65
