from __future__ import annotations

import io
import json
from pathlib import Path
from fastapi.testclient import TestClient

from app.main import create_app


def _parse_sse(raw: str):
    return [json.loads(line[6:]) for line in raw.splitlines() if line.startswith("data: ")]


def test_v6_dynamic_rules_self_healing_ticket_and_mapping_diff(tmp_path: Path):
    app = create_app(db_path=tmp_path / "v6.db")
    client = TestClient(app)

    # 1. Dynamic SQL Rule Studio (default 2 custom rules merged into quality tests -> 5+2 = 7)
    qa_before = client.get("/api/sandbox/quality-tests").json()
    assert qa_before["total_rules"] == 7

    # Creating a rule with DROP must be blocked (403)
    bad = client.post("/api/rules", json={"rule_name": "evil", "sql": "DROP TABLE rdm_loan_detail"})
    assert bad.status_code == 403

    # Create valid custom rule catching large loans > 15M
    created = client.post(
        "/api/rules",
        json={
            "rule_name": "单笔贷款超1500万专项关注",
            "regime": "1104",
            "table": "rdm_loan_detail",
            "sql": "SELECT loan_id FROM rdm_loan_detail WHERE principal_bal > 15000000",
        },
    )
    assert created.status_code == 200
    rule_id = created.json()["rule"]["rule_id"]
    qa_after = client.get("/api/sandbox/quality-tests").json()
    assert qa_after["total_rules"] == 8
    custom_chk = next(c for c in qa_after["checks"] if c["rule_id"] == rule_id)
    assert custom_chk["status"] == "FAIL"
    assert custom_chk["failed_count"] == 1

    # 2. Ticket deduplication + self-healing auto-close when IT-MAP-002 ETL fix executes
    dup1 = client.post(
        "/api/tickets",
        json={"title": "C3985 重复测试", "category": "质量测试缺陷", "ref_key": "LN20260005"},
    ).json()["ticket"]
    assert dup1["already_exists"] is True

    # Trigger Agent 03 -> approve HITL -> execute IT-MAP-002 fix -> TKT-001 auto-closes!
    a_resp = client.post("/api/agents/03_etl_synth_engineer/run", json={"mapping_id": "IT-MAP-002"})
    req_id = next(e for e in _parse_sse(a_resp.text) if e["event"] == "hitl_required")["request"]["id"]
    token = client.post(f"/api/hitl/{req_id}/decision", json={"approved": True}).json()["request"]["token"]
    exec_res = client.post(
        "/api/sandbox/etl/execute",
        json={"mapping_id": "IT-MAP-002", "apply_recommended": True, "hitl_token": token},
    ).json()
    assert "TKT-001" in exec_res["auto_closed_tickets"]

    # 3. Cross-version IT-Mapping CSV Diff
    old_csv = (
        "编号,字段名称,类型,主键,是否可空,中文名称,值域,表英文名称,字段英文名称,加工逻辑,使用位置\n"
        "1,ACCT_NUM,VARCHAR(30),pk,f,账号,,D_DEP A,a.NO,直取,CBRC:G15\n"
        "2,OLD_COL,VARCHAR(10),,t,废弃列,,D_DEP A,a.OLD,直取,CBRC:G15\n"
    ).encode("utf-8-sig")
    new_csv = (
        "编号,字段名称,类型,主键,是否可空,中文名称,值域,表英文名称,字段英文名称,加工逻辑,使用位置\n"
        "1,ACCT_NUM,VARCHAR(40),pk,f,账号,,D_DEP A,a.NO,a.NO || a.SUB,CBRC:G15;EAST5.0\n"
        "2,NEW_COL,VARCHAR(20),,f,新增列,参见码表 A0001,D_DEP A,a.NEW,直取,EAST5.0\n"
    ).encode("utf-8-sig")
    diff_res = client.post(
        "/api/mapping-catalog/diff-versions",
        files={
            "old_file": ("v1_mapping.csv", io.BytesIO(old_csv), "text/csv"),
            "new_file": ("v2_mapping.csv", io.BytesIO(new_csv), "text/csv"),
        },
    ).json()
    assert diff_res["added_count"] == 1
    assert diff_res["removed_count"] == 1
    assert diff_res["modified_count"] == 1
    assert "IT-Mapping 跨版本变更对比报告" in diff_res["markdown_summary"]

    # 4. SDD OpenAPI Schema Contract completeness check
    openapi = client.get("/openapi.json").json()
    assert len(openapi["paths"]) >= 38
