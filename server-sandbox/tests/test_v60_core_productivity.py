from __future__ import annotations

from pathlib import Path
from fastapi.testclient import TestClient

from app.main import create_app


def test_v60_five_pillar_core_productivity(tmp_path: Path):
    client = TestClient(create_app(db_path=tmp_path / "v60.db"))

    # Pillar 1: Interview Notes -> IT-Mapping Extraction & Accuracy Audit
    ext = client.post(
        "/api/core-prod/interview/extract-mapping",
        json={
            "interview_notes": (
                "借据余额从 ods_core_loan 的 principal_bal 映射到 dkye\n"
                "行业分类码大概取自 ods_cust_cif 的 ind_cd，不确定是否已按 GB/T 4754 清洗\n"
                "绿色金融子分类标识目前在绿色金融部手工 Excel 台账中维护"
            ),
            "target_table": "rpt_east5_xdjj",
            "department": "公司金融部",
        },
    ).json()
    assert ext["extracted_count"] == 3
    assert ext["high_risk_count"] >= 2
    assert len(ext["clarification_questions"]) >= 2

    adopt = client.post("/api/core-prod/interview/adopt-mapping", json={"item": ext["mappings"][0]}).json()
    assert adopt["status"] == "adopted" and adopt["total_adopted"] == 1

    # Pillar 2: Policy -> DQ Rules Compiler & Governance Dispatch
    dq = client.post(
        "/api/core-prod/policy/compile-dq",
        json={
            "policy_text": "1. EAST 5.0 行业分类码必填且须符合GB/T 4754；2. 逾期超90天贷款须划入不良五级分类；3. 表内外欠息须完整合并报送。",
            "regime": "EAST 5.0 / 1104",
        },
    ).json()
    assert dq["compiled_rule_count"] >= 3 and dq["total_governance_issues"] >= 2

    disp = client.post("/api/core-prod/policy/dispatch-governance", json={"rules": dq["rules"]}).json()
    assert disp["dispatched_count"] >= 1

    # Pillar 3: 5-Way Test Diff Root-Cause Triage & Manual Ledger Builder
    triage = client.get("/api/core-prod/diff/triage").json()
    assert triage["total_diffs"] == 5
    codes = set(triage["breakdown_by_cause"].keys())
    assert {
        "HISTORICAL_REPORTING_ERROR",
        "ETL_LOGIC_BUG",
        "MANUAL_REG_ADJUSTMENT",
        "OFF_SYSTEM_LEDGER_GAP",
        "TIMING_OR_CUTOFF_DIFF",
    }.issubset(codes)

    led = client.post(
        "/api/core-prod/ledgers",
        json={"table_name": "supp_off_balance_guarantee", "display_name": "表外保函专项补录台账", "owner_dept": "国际业务部"},
    ).json()
    ldg_id = led["created"]["ledger_id"]
    assert led["created"]["table_name"].startswith("manual_supp_")

    rec = client.post(
        f"/api/core-prod/ledgers/{ldg_id}/records",
        json={"record": {"report_date": "2026-12-31", "biz_key": "BG20260001", "tag_value": "融资性保函", "supplement_amt": 5000000.0, "remark": "国际部月度台账"}},
    ).json()
    assert rec["record_count"] == 1

    xlsx = client.get(f"/api/core-prod/ledgers/{ldg_id}/template.xlsx")
    assert xlsx.status_code == 200 and xlsx.content[:4] == b"PK\x03\x04"

    # Pillar 4: Process Asset Collection & Reuse Library
    harv = client.post("/api/core-prod/assets/harvest").json()
    assert harv["harvested_count"] >= 2
    assets = client.get("/api/core-prod/assets?q=Mapping").json()
    assert assets["total"] >= 1

    # Pillar 5: AI Delivery Document Factory (6 Core .docx)
    tpls = client.get("/api/core-prod/docs/templates").json()["templates"]
    assert len(tpls) == 6
    for doc_type in ("interview_summary", "dq_governance_report", "diff_triage_report", "manual_ledger_spec"):
        resp = client.get(f"/api/core-prod/docs/{doc_type}/export.docx")
        assert resp.status_code == 200 and resp.content[:4] == b"PK\x03\x04"

    # v61.0 Deep Closed-Loop Tests
    ver = client.post("/api/core-prod/interview/verify-schema", json={"mappings": ext["mappings"]}).json()
    assert ver["total_checked"] == 3

    # Materialize default LDG-001 (already has 3.6M green ledger record) -> resolves DIFF-5W-04 to 0.0!
    mat = client.post("/api/core-prod/ledgers/LDG-001/materialize").json()
    assert mat["diff_resolved"] is True and mat["remaining_diff"] == 0.0
    triage_after = client.get("/api/core-prod/diff/triage").json()
    d4 = next(c for c in triage_after["cases"] if c["diff_id"] == "DIFF-5W-04")
    assert d4.get("resolved") is True and d4["diff_amt"] == 0.0

    # Reviewer override on DIFF-5W-03
    ov = client.post(
        "/api/core-prod/diff/DIFF-5W-03/override",
        json={"root_cause_code": "MANUAL_REG_ADJUSTMENT", "reviewer_note": "行方风控部确认系上期人工压降，需留痕报备"},
    ).json()
    assert ov["diff_id"] == "DIFF-5W-03"

    # Cross-project asset export & import
    exp_json = client.get("/api/core-prod/assets/export.json").json()
    assert exp_json["asset_count"] >= 4
    imp = client.post(
        "/api/core-prod/assets/import",
        json={"assets": [{"category": "IT_MAPPING", "title": "农商行 1104 G01 标杆映射模板", "regime": "1104", "summary": "跨项目导入复用"}]},
    ).json()
    assert imp["imported_new"] == 1

    # 6-in-1 Delivery Docs ZIP bundle & ROI metrics
    z = client.get("/api/core-prod/docs/bundle.zip")
    assert z.status_code == 200 and z.content[:4] == b"PK\x03\x04"

    roi = client.get("/api/core-prod/roi").json()
    assert roi["estimated_man_days_saved"] > 0

    # v62.0 Real File Upload Closed-Loop & Formal Regulator Letter
    up_int = client.post(
        "/api/core-prod/interview/upload-extract",
        files={"file": ("interview_notes.txt", "贷款本金余额从 ods_core_loan 的 principal_bal 映射到 dkye\n城投标识在手工台账维护".encode("utf-8"), "text/plain")},
        data={"target_table": "rpt_east5_xdjj", "department": "授信审批部"},
    ).json()
    assert up_int["extracted_count"] == 2 and up_int["source_filename"] == "interview_notes.txt"

    # Round-trip: export LDG-001 xlsx template and re-import it back!
    tpl_bytes = client.get("/api/core-prod/ledgers/LDG-001/template.xlsx").content
    imp_xlsx = client.post(
        "/api/core-prod/ledgers/LDG-001/import-xlsx",
        files={"file": ("filled_ledger.xlsx", tpl_bytes, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    ).json()
    assert imp_xlsx["imported_rows"] >= 1

    letter = client.get("/api/core-prod/diff/explanation-letter.docx")
    assert letter.status_code == 200 and letter.content[:4] == b"PK\x03\x04"

    # v63.0 End-to-End Automation: Interview->ETL, DQ Rules SQL, Diff Dispatch, Weekly Brief
    etl = client.post(
        "/api/core-prod/interview/generate-etl",
        json={"mappings": ext["mappings"], "target_table": "rpt_east5_xdjj", "dialect": "GaussDB/PG"},
    ).json()
    assert "INSERT INTO rpt_east5_xdjj" in etl["etl_sql"] and etl["field_count"] == 3

    dq_sql = client.get("/api/core-prod/policy/export-rules.sql")
    assert dq_sql.status_code == 200 and "POL-DQ-" in dq_sql.text

    rem = client.post("/api/core-prod/diff/dispatch-remediation").json()
    assert rem["dispatched_count"] >= 2 and rem["skipped_historical_errors"] == 1

    brief = client.get("/api/core-prod/weekly-brief").json()
    assert "人天" in brief["markdown"]

    # v64.0 Auto-Pilot End-to-End Run, Clarification .docx & Asset Reuse
    ap = client.post("/api/core-prod/autopilot/run").json()
    assert ap["status"] == "AUTOPILOT_COMPLETED" and len(ap["steps"]) == 5

    clar = client.get("/api/core-prod/interview/clarification-list.docx")
    assert clar.status_code == 200 and clar.content[:4] == b"PK\x03\x04"

    reused = client.post("/api/core-prod/assets/AST-001/reuse").json()
    assert reused["asset"]["reuse_count"] >= 7

    # v65.0 Ledger RDM Merge SQL & Executive Go-Live Dossier
    msql = client.get("/api/core-prod/ledgers/LDG-001/rdm-merge.sql").json()
    assert "ROW_NUMBER()" in msql["merge_sql"] and "rdm_loan_detail" in msql["merge_sql"]

    dossier = client.get("/api/core-prod/go-live-dossier.docx")
    assert dossier.status_code == 200 and dossier.content[:4] == b"PK\x03\x04"

    # v66.0 Interview Mapping .xlsx, Asset Reuse Stats & Full Snapshot (120+ OpenAPI!)
    mx = client.get("/api/core-prod/interview/export-mapping.xlsx")
    assert mx.status_code == 200 and mx.content[:4] == b"PK\x03\x04"

    ast_stats = client.get("/api/core-prod/assets/stats").json()
    assert ast_stats["total_assets"] >= 4 and ast_stats["total_reuse_hits"] >= 10

    snap = client.get("/api/core-prod/snapshot/export.json").json()
    assert snap["snapshot_version"] == "regpilot-core-prod/v66"

    # v67.0 Readiness Checklist, DQ Auto-Fix SQL & Excel Workpapers ZIP (123+ OpenAPI!)
    rdy = client.get("/api/core-prod/readiness-checklist").json()
    assert rdy["total_steps"] == 5 and rdy["readiness_pct"] == 100.0

    fixes = client.post("/api/core-prod/policy/suggest-fix", json={"rules": dq["rules"]}).json()
    assert fixes["suggestion_count"] >= 1 and "UPDATE" in fixes["suggestions"][0]["fix_sql"]

    xl_zip = client.get("/api/core-prod/excel-pack.zip")
    assert xl_zip.status_code == 200 and xl_zip.content[:4] == b"PK\x03\x04"

    # v68.0 Ultimate 16-in-1 Delivery Pack ZIP (9 Word + 3 Excel + 2 SQL + 2 JSON)
    import io, zipfile
    ult = client.get("/api/core-prod/ultimate-delivery-pack.zip")
    assert ult.status_code == 200 and ult.content[:4] == b"PK\x03\x04"
    with zipfile.ZipFile(io.BytesIO(ult.content), "r") as zf:
        names = zf.namelist()
        assert len(names) >= 19

    # v69.0 Platform Health & Productivity Summary (125+ OpenAPI!)
    hs = client.get("/api/core-prod/health-summary").json()
    assert hs["status"] == "HEALTHY" and hs["readiness_pct"] == 100.0

    # v70.0 Release Manifest & 126+ OpenAPI milestone
    man = client.get("/api/core-prod/release-manifest").json()
    assert man["version"] == "SDD v70.0" and len(man["five_core_pillars"]) == 5

    # v71.0 Cross-regime IT-Mapping conflict detection (127+ OpenAPI!)
    crc = client.post("/api/core-prod/interview/cross-regime-check", json={"mappings": ext["mappings"]}).json()
    assert crc["conflict_count"] >= 2

    # v72.0 6-Regime DQ Coverage Matrix & Manual Ledger Reset (129+ OpenAPI!)
    cov = client.get("/api/core-prod/policy/coverage-matrix").json()
    assert len(cov["regimes"]) == 6 and cov["automation_coverage_pct"] >= 95.0

    rst_lg = client.post(f"/api/core-prod/ledgers/{ldg_id}/reset").json()
    assert rst_lg["status"] == "reset_ok" and rst_lg["record_count"] == 0

    # v73.0 Executive Delivery Whitepaper Markdown & 130+ OpenAPI milestone!
    md_resp = client.get("/api/core-prod/executive-report.md")
    assert md_resp.status_code == 200 and "六大监管制度自动化规则覆盖率" in md_resp.text

    # v74.0 Process Assets Reuse Handbook Markdown & 131+ OpenAPI!
    hb = client.get("/api/core-prod/assets/handbook.md")
    assert hb.status_code == 200 and "过程资产复用手册" in hb.text

    # v75.0 Daily Standup Action Briefing & 132+ OpenAPI milestone!
    st = client.get("/api/core-prod/daily-standup").json()
    assert len(st["actions"]) == 4 and "驻场早会播报" in st["standup_text"]

    # v76.0 6-Dimension Project Delivery Maturity Radar & 133+ OpenAPI!
    mr = client.get("/api/core-prod/maturity-radar").json()
    assert len(mr["dimensions"]) == 6 and mr["overall_score"] >= 85.0

    # v77.0 Regulator On-Site Inspection Q&A Handbook .docx & 134+ OpenAPI!
    qa_doc = client.get("/api/core-prod/audit-qa-handbook.docx")
    assert qa_doc.status_code == 200 and qa_doc.content[:4] == b"PK\x03\x04"

    # v78.0 19-in-1 Delivery Inventory & 135+ OpenAPI!
    inv = client.get("/api/core-prod/delivery-inventory").json()
    assert inv["total_files"] == 19 and len(inv["groups"]) == 5

    # v79.0 New Bank Project Bootstrapper with automatic asset reuse (136+ OpenAPI!)
    boot = client.post(
        "/api/core-prod/bootstrap-bank",
        json={"bank_name": "江南农村商业银行", "bank_type": "农商行", "regimes": ["1104", "EAST 5.0"]},
    ).json()
    assert boot["inherited_asset_count"] >= 4 and boot["estimated_headstart_man_days"] >= 14.0

    # v80.0 Architectural Review Improvements (141+ OpenAPI!)
    s1 = client.post("/api/core-prod/interview/snapshot", json={"label": "V1初版访谈"}).json()
    assert s1["total_snapshots"] >= 1
    vdiff = client.get("/api/core-prod/interview/version-diff").json()
    assert vdiff["base_version"] == "V1" and vdiff["change_count"] >= 1

    gstrat = client.get("/api/core-prod/policy/governance-strategy").json()
    assert gstrat["total_issues"] == 3 and gstrat["total_est_man_days"] > 0

    lapp = client.post("/api/core-prod/ledgers/LDG-001/validate-and-approve", json={"approver": "李媛(行方风控)"}).json()
    assert lapp["passed"] is True and lapp["approval_status"] == "APPROVED"

    cgate = client.get("/api/core-prod/docs/consistency-gate").json()
    assert cgate["gate_status"] == "GREEN_PASS" and cgate["checked_count"] == 4

    # v81.0 Speaker-Aware Transcript Parser & Multi-Branch Ledger Portal (144+ OpenAPI!)
    tr = client.post(
        "/api/core-prod/interview/parse-transcript",
        json={
            "transcript_text": (
                "[00:05:12] 科技部-王工：贷款余额从 ods_core_loan 的 principal_bal 映射到 dkye\n"
                "[00:09:40] 绿色金融部-陈经理：绿色金融标识目前在手工 Excel 台账里维护"
            ),
            "target_table": "rpt_east5_xdjj",
        },
    ).json()
    assert tr["speaker_count"] == 2 and tr["extracted_count"] == 2
    assert tr["mappings"][0]["confirmed_by_speaker"] == "科技部-王工"

    br = client.post(
        "/api/core-prod/ledgers/LDG-001/dispatch-branches",
        json={"branches": ["总行营业部", "上海分行", "苏州分行"], "deadline": "2026-12-31 18:00"},
    ).json()
    assert br["total_branches"] == 3 and br["submitted_branches"] == 2
    br_st = client.get("/api/core-prod/ledgers/LDG-001/branch-status").json()
    assert br_st["total_submitted_amt"] > 0

    # v82.0 Banking Domain ASR Enhancement, Metadata Post-Correction & Whisper LoRA Kit (148+ OpenAPI!)
    hw = client.get("/api/core-prod/asr/hotwords").json()
    assert hw["total_hotwords"] >= 20 and "ods_core_loan" in hw["funasr_hotwords_txt"]

    ac = client.post(
        "/api/core-prod/asr/correct",
        json={
            "raw_transcript": "[00:03:18] 科技部-王工：意思特5.0的贷款余额从欧迪斯考龙的普林西波保映射，行业分类按基比四七五四"
        },
    ).json()
    assert ac["correction_count"] >= 4
    assert "EAST 5.0" in ac["corrected_transcript"]
    assert "ods_core_loan" in ac["corrected_transcript"]
    assert "principal_bal" in ac["corrected_transcript"]
    assert "GB/T 4754" in ac["corrected_transcript"]

    corp = client.get("/api/core-prod/asr/corpus").json()
    assert corp["total_samples"] >= 1

    lora = client.get("/api/core-prod/asr/lora-kit").json()
    assert "whisper-large-v3-turbo" in lora["finetune_script_py"] and "LoRA" in lora["finetune_script_py"]

    # v83.0 Custom ASR Phonetic Rules, Offline LoRA .zip Bundle & E2E ASR->Mapping Pipeline (152+ OpenAPI!)
    add_r = client.post(
        "/api/core-prod/asr/rules",
        json={"wrong": "西比爱斯核心", "right": "CBS核心系统", "reason": "行方核心系统简称"},
    ).json()
    assert add_r["status"] == "saved" and add_r["custom_count"] >= 1
    rules_r = client.get("/api/core-prod/asr/rules").json()
    assert rules_r["custom_count"] >= 1 and rules_r["total_count"] >= 25

    lora_zip = client.get("/api/core-prod/asr/lora-kit.zip")
    assert lora_zip.status_code == 200 and lora_zip.content[:4] == b"PK\x03\x04"

    pipe = client.post(
        "/api/core-prod/interview/asr-pipeline",
        json={
            "raw_transcript": (
                "[00:02:10] 科技部-王工：西比爱斯核心里意思特5.0的贷款余额从欧迪斯考龙的普林西波保映射到 dkye\n"
                "[00:06:30] 绿色金融部-陈经理：绿色金融标识目前在手工 Excel 台账中维护"
            ),
            "target_table": "rpt_east5_xdjj",
        },
    ).json()
    assert pipe["asr_correction"]["correction_count"] >= 4
    assert "CBS核心系统" in pipe["asr_correction"]["corrected_transcript"]
    assert pipe["mapping_extraction"]["extracted_count"] == 2
    assert pipe["schema_verification"]["total_checked"] == 2

    # v84.0 Subtitle (.srt/.vtt) Upload Pipeline, ASR Rules Export & Branch Reminder/Summary Docx (156+ OpenAPI!)
    srt_content = (
        "1\n"
        "00:00:05,000 --> 00:00:10,000\n"
        "科技部-王工：意思特5.0的贷款余额从欧迪斯考龙的普林西波保映射到 dkye\n\n"
        "2\n"
        "00:00:12,000 --> 00:00:18,000\n"
        "绿色金融部-陈经理：绿色金融标识目前在手工 Excel 台账里维护\n"
    ).encode("utf-8")
    sub_res = client.post(
        "/api/core-prod/asr/upload-subtitle",
        files={"file": ("interview.srt", srt_content, "text/plain")},
        data={"target_table": "rpt_east5_xdjj"},
    ).json()
    assert sub_res["asr_correction"]["subtitle_lines_extracted"] == 2
    assert sub_res["asr_correction"]["correction_count"] >= 3
    assert sub_res["mapping_extraction"]["extracted_count"] == 2

    rules_exp = client.get("/api/core-prod/asr/rules/export.json").json()
    assert rules_exp["schema_version"] == "regpilot.asr_phonetic_rules.v1" and rules_exp["total_count"] >= 25

    rem = client.post("/api/core-prod/ledgers/LDG-001/remind-pending").json()
    assert rem["pending_count"] >= 1 and "监管报送补录催办" in rem["reminder_text"]

    sum_doc = client.get("/api/core-prod/ledgers/LDG-001/summary-report.docx")
    assert sum_doc.status_code == 200 and sum_doc.content[:4] == b"PK\x03\x04"

    # OpenAPI endpoint count now >= 156!
    openapi = client.get("/openapi.json").json()
    assert len(openapi["paths"]) >= 156
