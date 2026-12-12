from __future__ import annotations

import io
import json
from fastapi.testclient import TestClient

from app.main import create_app


def _parse_sse(raw: str):
    return [json.loads(line[6:]) for line in raw.splitlines() if line.startswith("data: ")]


def test_direction_a_office_import_diff_and_exports():
    client = TestClient(create_app())

    # 1. Import policy text
    resp = client.post(
        "/api/workspace/policies/import",
        data={
            "title": "关于加强绿色金融统计报送的补充通知",
            "raw_text": "金规〔2026〕105号\n一、严禁将高耗能项目纳入1104绿色信贷统计口径。\n二、新增EAST 5.0 绿色债券明细字段校验。",
            "regime": "1104 / EAST 5.0",
        },
    )
    assert resp.status_code == 200
    pol = resp.json()["policy"]
    assert pol["doc_no"] == "金规〔2026〕105号"
    assert len(pol["clauses"]) >= 2

    # 2. Mapping online preview SQL diff
    diff_resp = client.post(
        "/api/sandbox/etl/preview-diff",
        json={
            "mapping_id": "IT-MAP-001",
            "candidate_expr": "COALESCE(a.on_bs_int_due, 0) + COALESCE(a.off_bs_int_due, 0)",
        },
    )
    assert diff_resp.status_code == 200
    diff = diff_resp.json()
    assert diff["valid"] is True
    assert diff["rows_previewed"] == 20
    assert "off_bs_int_due" in diff["after_sql"]

    # 3. Upload two CSV files for live DuckDB comparison
    left_csv = b"item_code,amount\nG01_101,132500000\nG01_205,38100000\nG01_999,500000\n"
    right_csv = b"item_code,amount\nG01_101,132500000\nG01_205,33200000\n"
    cmp_resp = client.post(
        "/api/sandbox/reconcile/upload-compare",
        files={
            "left_file": ("init_q4.csv", io.BytesIO(left_csv), "text/csv"),
            "right_file": ("hist_q3.csv", io.BytesIO(right_csv), "text/csv"),
        },
        data={"key_col": "item_code", "value_col": "amount", "threshold_pct": "5.0"},
    )
    assert cmp_resp.status_code == 200
    cmp_data = cmp_resp.json()
    assert cmp_data["total_rows"] == 3
    assert cmp_data["matched_count"] == 1
    assert cmp_data["diff_count"] == 2

    # 4. Real .docx & .xlsx binary exports (ZIP magic bytes PK\x03\x04)
    docx_res = client.get("/api/docs/delivery/TEST_REPORT/export?format=docx")
    assert docx_res.status_code == 200
    assert docx_res.content[:4] == b"PK\x03\x04"

    wk_docx = client.get("/api/docs/weekly/export?format=docx")
    assert wk_docx.status_code == 200
    assert wk_docx.content[:4] == b"PK\x03\x04"

    map_xlsx = client.get("/api/workspace/mappings/export.xlsx")
    assert map_xlsx.status_code == 200
    assert map_xlsx.content[:4] == b"PK\x03\x04"

    diff_xlsx = client.get("/api/sandbox/reconcile/detail/export.xlsx")
    assert diff_xlsx.status_code == 200
    assert diff_xlsx.content[:4] == b"PK\x03\x04"


def test_direction_b_policy_to_deploy_dag_with_hitl_pause():
    client = TestClient(create_app())
    dag_def = client.get("/api/workflow/dag").json()
    assert len(dag_def["nodes"]) == 12

    # Run from step 1 with pause_on_hitl=True -> should pause at step 3 (03_etl_synth_engineer)
    r1 = client.post("/api/workflow/dag/run", json={"start_step": 1, "pause_on_hitl": True})
    assert r1.status_code == 200
    evts = _parse_sse(r1.text)
    paused = next(e for e in evts if e["event"] == "dag_paused_hitl")
    assert paused["step"] == 3
    assert paused["next_step"] == 4
    assert paused["hitl_request"]["status"] == "PENDING"

    # Run full pipeline without pausing
    r2 = client.post("/api/workflow/dag/run", json={"start_step": 9, "pause_on_hitl": False})
    evts2 = _parse_sse(r2.text)
    assert evts2[-1]["event"] == "dag_complete"


def test_direction_c_sql_console_masking_and_ssh_fault_drill():
    client = TestClient(create_app())

    # 1. SQL console blocks DROP/DELETE
    blocked = client.post("/api/sandbox/sql/query", json={"sql": "DROP TABLE rdm_loan_detail"})
    assert blocked.status_code == 403

    # 2. SQL console runs SELECT with PII masking
    ok = client.post(
        "/api/sandbox/sql/query",
        json={"sql": "SELECT loan_id, cust_name, principal_bal FROM rdm_loan_detail LIMIT 5", "mask_pii": True},
    )
    assert ok.status_code == 200
    body = ok.json()
    assert len(body["rows"]) == 5
    assert "****" in body["rows"][0]["cust_name"]

    # 3. Deploy scripts bundle generator
    scripts = client.get("/api/deploy/scripts/PROD-REG-APP-02").json()
    assert "systemctl restart" in scripts["deploy_sh"] or "systemctl start" in scripts["deploy_sh"]
    assert "ansible" in scripts["ansible_playbook"].lower() or "systemd:" in scripts["ansible_playbook"]

    # 4. SSH fault injection drill with HITL token
    a_resp = client.post("/api/agents/13_ssh_remote_deployer/run", json={"host_id": "PROD-REG-APP-02"})
    req_id = next(e for e in _parse_sse(a_resp.text) if e["event"] == "hitl_required")["request"]["id"]
    token = client.post(f"/api/hitl/{req_id}/decision", json={"approved": True}).json()["request"]["token"]

    drill = client.post(
        "/api/deploy/ssh/execute",
        json={
            "mode": "SSH_REMOTE",
            "host_id": "PROD-REG-APP-02",
            "hitl_token": token,
            "fault_inject": "port_conflict",
        },
    )
    assert drill.status_code == 200
    d_evts = _parse_sse(drill.text)
    assert d_evts[-1]["record"]["status"] == "FAILED"
    assert "8080" in d_evts[-1]["record"]["ai_diagnosis"]
