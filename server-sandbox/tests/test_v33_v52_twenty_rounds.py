from __future__ import annotations

from pathlib import Path
from fastapi.testclient import TestClient

from app.main import create_app


def test_v33_v52_twenty_round_capabilities(tmp_path: Path):
    client = TestClient(create_app(db_path=tmp_path / "v52.db"))

    # Train 1 (v33-v37): Specialized Banking Regulatory Engines
    rwa = client.get("/api/specialized/rwa-car").json()
    assert rwa["credit_rwa"] > 0 and rwa["capital_adequacy_ratio_pct"] > 10.5

    lpr = client.get("/api/specialized/lpr-pricing").json()
    assert lpr["total_checked"] == 20 and lpr["weighted_avg_rate_pct"] > 0

    cr2 = client.get("/api/specialized/credit-bureau").json()
    assert cr2["total_accounts"] == 20 and cr2["violation_count"] >= 2

    grn = client.get("/api/specialized/green-inclusive").json()
    assert grn["total_loan_balance"] > 0 and grn["inclusive_sme"]["two_increases_met"] is True

    mat = client.get("/api/specialized/reconcile-matrix").json()
    assert mat["total_checks"] == 4 and len(mat["checks"]) == 4

    # Train 2 (v38-v42): Enterprise ETL Engineering & Data Lineage
    lin = client.post(
        "/api/engineering/sql-lineage",
        json={
            "sql": "INSERT INTO rpt_east5_xdjj SELECT a.loan_id AS loan_id, COALESCE(a.industry_code, 'F5199') AS industry_code, b.cust_name AS cust_name FROM ods_core_loan a LEFT JOIN ods_cust_cif b ON a.cust_id = b.cust_id"
        },
    ).json()
    assert lin["target_table"] == "rpt_east5_xdjj" and lin["column_count"] == 3
    assert "ods_core_loan" in lin["source_tables"] and "ods_cust_cif" in lin["source_tables"]

    cln = client.get("/api/engineering/cleansing-patch").json()
    assert cln["total_patches"] >= 1 and cln["total_affected_rows"] >= 2

    cpm = client.get("/api/engineering/batch-cpm").json()
    assert cpm["total_duration_min"] > 0 and len(cpm["critical_path"]) >= 4

    drift = client.post(
        "/api/engineering/schema-drift",
        json={
            "table_name": "rdm_loan_detail",
            "baseline_columns": [
                {"name": "loan_id", "type": "VARCHAR"},
                {"name": "legacy_dropped_col", "type": "INTEGER"},
            ],
        },
    ).json()
    assert drift["drift_count"] >= 1 and any(d["drift_type"] == "DROPPED" for d in drift["drifts"])

    msk = client.get("/api/engineering/masking-preview").json()
    assert len(msk["samples"]) >= 5 and msk["samples"][0]["cust_id_masked"].startswith("TOK_")

    # Train 3 (v43-v47): On-Site Delivery Collaboration & UAT Sign-Off
    uat = client.get("/api/delivery-collab/uat-cases").json()
    assert uat["total"] == 8
    uat2 = client.post("/api/delivery-collab/uat-cases/UAT-04/status", json={"status": "PASSED"}).json()
    assert uat2["passed"] == 8 and uat2["pass_rate_pct"] == 100.0

    cr = client.post(
        "/api/delivery-collab/change-requests",
        json={"title": "新增普惠涉农贷款子指标映射", "requester": "总行普惠金融部", "impact_tables": 4},
    ).json()
    assert cr["created"]["cr_id"].startswith("CR-2026-") and cr["created"]["risk"] == "MEDIUM"

    kb = client.get("/api/delivery-collab/playbook?q=EAST5").json()
    assert kb["count"] >= 1

    env = client.get("/api/delivery-collab/env-config-diff").json()
    assert env["high_risk_count"] == 1

    closure = client.post("/api/delivery-collab/closure-report.docx", json={"project_name": "2026Q4 商业银行监管项目"})
    assert closure.status_code == 200 and closure.content[:4] == b"PK\x03\x04"

    # Train 4 (v48-v52): Smart Patrol, Load Benchmark, Timeline & OpenAPI Scale
    patrol = client.get("/api/patrol/run").json()
    assert len(patrol["checks"]) == 10 and 0 <= patrol["health_score"] <= 100

    bench = client.post("/api/patrol/load-benchmark", json={"target_rows": 2000000}).json()
    assert bench["estimated_batch_seconds"] > 0 and bench["recommended_parallel_shards"] == 16

    tl = client.get("/api/patrol/timeline").json()
    assert tl["total"] >= 3

    # v52 OpenAPI contract scale check (>= 85 endpoints!)
    openapi = client.get("/openapi.json").json()
    assert len(openapi["paths"]) >= 85
