from __future__ import annotations

import io
import sqlite3
import zipfile
from pathlib import Path
from fastapi.testclient import TestClient

from app.main import create_app


def test_v5_db_probe_packet_builder_and_project_tickets(tmp_path: Path):
    db_file = tmp_path / "v5_state.db"
    client = TestClient(create_app(db_path=db_file))

    # 1. Verify IT-Mappings against built-in DuckDB Sandbox schema
    verify = client.post("/api/db/verify-mappings", json={"db_type": "sandbox_duckdb"}).json()
    assert verify["db_table_count"] >= 7
    assert verify["pass_rate_pct"] == 100.0

    # Also verify SQLite external DB introspection
    ext_sqlite = tmp_path / "ext_uat.db"
    conn = sqlite3.connect(str(ext_sqlite))
    conn.execute("CREATE TABLE ods_core_loan_acct (loan_id TEXT, principal_bal REAL)")
    conn.commit()
    conn.close()
    sq_schema = client.post("/api/db/introspect", json={"db_type": "sqlite", "dsn": f"sqlite:///{ext_sqlite}"}).json()
    assert "ods_core_loan_acct" in sq_schema["tables"]

    # 2. Regulatory Submission Packet Preflight & Standard ZIP Export
    pf = client.get("/api/packets/preflight").json()
    assert pf["record_counts"]["EAST5_XDJJ"] == 20
    # Defect A (NULL industry_code) should be caught by PKT-002
    assert pf["ready_to_submit"] is False

    zip_res = client.get("/api/packets/export.zip?org_code=C5007831000017&report_date=20261231")
    assert zip_res.status_code == 200
    zf = zipfile.ZipFile(io.BytesIO(zip_res.content))
    names = zf.namelist()
    assert "EAST5/C5007831000017_20261231_XDJJ.txt" in names
    assert "EAST5/manifest.xml" in names
    assert "1104/C5007831000017_20261231_G01.xml" in names
    assert "PBOC_FIN/C5007831000017_20261231_DKMX.csv" in names
    east_txt = zf.read("EAST5/C5007831000017_20261231_XDJJ.txt").decode("utf-8")
    assert "|$|" in east_txt

    # 3. Multi-Project & Defect Ticket Board persistence
    projs = client.get("/api/projects").json()
    assert len(projs["projects"]) == 3

    tk = client.get("/api/tickets").json()
    assert tk["total"] == 4
    upd = client.put("/api/tickets/TKT-001/status", json={"status": "CLOSED"}).json()
    assert upd["ticket"]["status"] == "CLOSED"

    wk = client.get("/api/docs/weekly").json()
    assert "缺陷整改工单闭环进度" in wk["markdown_content"]
