from __future__ import annotations

from pathlib import Path
from fastapi.testclient import TestClient

from app.main import create_app


def test_v10_v12_expert_delivery_suite(tmp_path: Path):
    client = TestClient(create_app(db_path=tmp_path / "v12.db"))

    # 1. Code Dictionary search + SQL CASE snippet
    cd = client.get("/api/expert/code-dict?q=C3985").json()
    assert cd["matched_tables"] >= 1
    assert "CASE src_col" in cd["items"][0]["case_sql_snippet"]

    # 2. GL-to-Detail Trial Balance Reconciliation
    gl = client.get("/api/expert/gl-reconcile").json()
    assert gl["total_subjects"] == 3
    assert gl["balanced_count"] == 2
    assert gl["unbalanced_count"] == 1  # off_bs_int_due gap

    # 3. Regulatory Reporting SLA Calendar
    cal = client.get("/api/expert/calendar").json()
    assert cal["total"] >= 5
    added = client.post(
        "/api/expert/calendar",
        json={"regime": "1104", "title": "临时监管专项补报", "due_date": "2027-01-10", "owner": "PMO"},
    )
    assert added.status_code == 200

    # 4. ETL SQL Static Linter catches SELECT * and missing DATA_DATE
    lint = client.post("/api/expert/etl-lint", json={"sql": "SELECT * FROM ods_core_loan_acct"}).json()
    assert lint["score"] < 70
    ids = {i["rule_id"] for i in lint["issues"]}
    assert "LINT-01" in ids and "LINT-02" in ids

    # 5. PII-safe Synthetic Data Factory (CSV & SQL)
    df_csv = client.post("/api/expert/data-factory", json={"rows": 20, "defect_rate_pct": 15.0, "output_format": "csv"}).json()
    assert df_csv["rows_generated"] == 20
    assert "SYN202600001" in df_csv["content"]

    df_sql = client.post("/api/expert/data-factory", json={"rows": 10, "output_format": "sql"}).json()
    assert "INSERT INTO rdm_loan_detail" in df_sql["content"]

    # 6. Regulatory Penalty Knowledge Base
    pen = client.get("/api/expert/penalties?q=五级分类").json()
    assert pen["total"] >= 1
    assert pen["total_reference_fine_wan"] >= 180

    # 7. Production Cutover Runbook + Word .docx Export + SOP Playbook
    rb = client.get("/api/expert/cutover").json()
    assert rb["total_steps"] == 6
    assert len(rb["sop_playbook"]) >= 4
    rb2 = client.post("/api/expert/cutover/CUT-03", json={"done": True}).json()
    assert rb2["done_steps"] == 3
    docx = client.get("/api/expert/cutover/export.docx")
    assert docx.status_code == 200
    assert docx.content[:4] == b"PK\x03\x04"
