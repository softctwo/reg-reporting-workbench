from __future__ import annotations

import io
import json
from pathlib import Path
from fastapi.testclient import TestClient

from app.main import create_app


def _parse_sse(raw: str):
    return [json.loads(line[6:]) for line in raw.splitlines() if line.startswith("data: ")]


def test_v8_dialects_packet_inspect_wbs_rbac_and_signed_audit(tmp_path: Path):
    client = TestClient(create_app(db_path=tmp_path / "v8.db"))

    # 1. Multi-dialect ETL compilation + Airflow/DolphinScheduler DAG on mounted catalog
    m_dir = tmp_path / "map"
    m_dir.mkdir()
    (m_dir / "存款表.csv").write_text(
        "编号,字段名称,类型,主键,是否可空,中文名称,值域,表英文名称,字段英文名称,加工逻辑,使用位置\n"
        "1,ACCT_NO,VARCHAR(30),pk,f,账号,,D_DEP A,a.NO,COALESCE(a.NO, '0'),EAST5.0:存款表\n",
        encoding="utf-8-sig",
    )
    client.post("/api/mapping-catalog/mount", json={"dir_path": str(m_dir)})
    etl_dm = client.post("/api/mapping-catalog/tables/存款表/generate-etl?dialect=oracle_dm8&scheduler=dolphinscheduler").json()
    assert "NVL(" in etl_dm["sql_code"]
    assert etl_dm["scheduler"]["engine"] == "dolphinscheduler"

    # 2. Reverse inspect uploaded 1104 XML & EAST 5.0 |$| TXT against sandbox
    xml_bytes = b'<?xml version="1.0"?><Report1104><Item code="G01_101" amount="132500000.00"/><Item code="G01_205" amount="33200000.00"/></Report1104>'
    xml_res = client.post(
        "/api/packets/inspect-upload",
        files={"file": ("old_g01.xml", io.BytesIO(xml_bytes), "application/xml")},
    ).json()
    assert xml_res["packet_type"] == "1104_XML"
    assert xml_res["format_valid"] is True
    assert xml_res["matched_count"] >= 1

    east_txt = b"LN20260001|$|Test|$|15000000.00|$|0.00|$|0|$|\xe6\xad\xa3\xe5\xb8\xb8|$|C3910|$|NORMAL\n"
    txt_res = client.post(
        "/api/packets/inspect-upload",
        files={"file": ("old_xdjj.txt", io.BytesIO(east_txt), "text/plain")},
    ).json()
    assert txt_res["packet_type"] == "EAST5_TXT"
    assert txt_res["matched_count"] == 1

    # 3. AI WBS Effort Estimator & Excel schedule export
    wbs = client.get("/api/project/wbs?team_size=5").json()
    assert wbs["total_person_days"] > 0
    assert len(wbs["tasks"]) == 6
    wbs_xlsx = client.get("/api/project/wbs/export.xlsx?team_size=5")
    assert wbs_xlsx.status_code == 200
    assert wbs_xlsx.content[:4] == b"PK\x03\x04"

    # 4. RBAC enforcement on HITL deploy approval (QA_TESTER blocked with 403, BANK_APPROVER allowed)
    a_resp = client.post("/api/agents/13_ssh_remote_deployer/run", json={"host_id": "PROD-REG-APP-02"})
    req_id = next(e for e in _parse_sse(a_resp.text) if e["event"] == "hitl_required")["request"]["id"]
    denied = client.post(f"/api/hitl/{req_id}/decision", json={"approved": True, "reviewer_role": "QA_TESTER"})
    assert denied.status_code == 403
    allowed = client.post(f"/api/hitl/{req_id}/decision", json={"approved": True, "reviewer_role": "BANK_APPROVER"})
    assert allowed.status_code == 200

    # 5. Tamper-evident SHA-256 hash-chained audit report export (.docx & .json)
    audit_json = client.get("/api/audit/export?format=json").json()
    assert len(audit_json["chain_head_sha256"]) == 64
    audit_docx = client.get("/api/audit/export?format=docx")
    assert audit_docx.status_code == 200
    assert audit_docx.content[:4] == b"PK\x03\x04"
