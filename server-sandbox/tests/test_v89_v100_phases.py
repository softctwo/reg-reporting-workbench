from pathlib import Path
from fastapi.testclient import TestClient

from app.main import create_app


def test_v89_v96_phase2_ai_and_phase3_production_bridge(tmp_path: Path):
    client = TestClient(create_app(db_path=tmp_path / "v100.db"))

    # --- Phase 2 (v89-v92): Dual-Mode LLM, Audio ASR, Local RAG & Corpus Studio ---
    caps = client.get("/api/ai/capabilities").json()
    assert "llm_mode" in caps and "asr_backend" in caps and len(caps["rag_sources"]) == 3

    sem = client.post(
        "/api/ai/interview/semantic-extract",
        json={
            "interview_notes": "借据余额从 ods_core_loan 的 principal_bal 映射到 dkye",
            "target_table": "rpt_east5_xdjj",
        },
    ).json()
    assert sem["extracted_count"] == 1 and sem["engine_mode"] in ("external_llm_enhanced", "builtin_semantic_fallback")

    aud = client.post(
        "/api/ai/asr/transcribe-audio",
        files={"file": ("interview_clip.wav", b"RIFF0000WAVEfmt ", "audio/wav")},
        data={"target_table": "rpt_east5_xdjj"},
    ).json()
    assert aud["audio_filename"] == "interview_clip.wav"
    assert aud["hotwords_injected_count"] >= 20
    assert aud["asr_correction"]["correction_count"] >= 3
    assert aud["mapping_extraction"]["extracted_count"] == 2

    rag = client.get("/api/ai/rag/search?q=行业分类码&top_k=5").json()
    assert rag["total_indexed_docs"] >= 5 and rag["hit_count"] >= 1

    corpus = client.get("/api/core-prod/asr/corpus").json()
    sid = corpus["samples"][0]["id"]
    ver = client.post(
        f"/api/ai/asr/corpus/{sid}/verify",
        json={
            "gold_reference_text": "EAST 5.0 贷款余额从 ods_core_loan.principal_bal 映射至 dkye",
            "new_wrong": "核心贷款表",
            "new_right": "ods_core_loan",
        },
    ).json()
    assert ver["status"] == "verified" and ver["sample"]["human_verified"] is True
    assert ver["learned_rule"]["right"] == "ods_core_loan"

    # --- Phase 3 (v93-v96): Independent Branch Portal, External DQ Sample, Dual CSV & Policy Impact ---
    br_disp = client.post(
        "/api/core-prod/ledgers/LDG-001/dispatch-branches",
        json={"branches": ["总行营业部", "上海分行", "苏州分行"], "deadline": "2026-12-31 18:00"},
    ).json()
    pending_task = next(t for t in br_disp["tasks"] if t["status"] == "PENDING")
    tok = pending_task["token"]

    sess = client.get(f"/api/branch-portal/LDG-001?token={tok}").json()
    assert sess["branch_task"]["branch"] == pending_task["branch"]

    bad_sess = client.get("/api/branch-portal/LDG-001?token=INVALID-TOK")
    assert bad_sess.status_code == 403

    sub = client.post(
        "/api/branch-portal/LDG-001/submit",
        json={
            "token": tok,
            "submitter": "苏州分行-张经办",
            "rows": [{"loan_id": "LN20269999", "supplement_amt": 880000.0, "green_sub_cat": "G44-01"}],
        },
    ).json()
    assert sub["status"] == "submitted" and sub["accepted_rows"] == 1
    assert sub["branch_summary"]["completion_pct"] == 100.0

    dq_smp = client.post(
        "/api/prod-bridge/external-dq-sample",
        json={"table_name": "rpt_east5_xdjj", "dialect": "Oracle/DM8", "sample_limit": 100},
    ).json()
    assert "ROWNUM <= 100" in dq_smp["readonly_sample_sql"] and dq_smp["sampled_rows"] > 0

    csv_base = b"loan_id,dkye\nL001,100000\nL002,250000\nL003,50000\n"
    csv_curr = b"loan_id,dkye\nL001,100000\nL002,265000\nL004,80000\n"
    rec = client.post(
        "/api/prod-bridge/reconcile-csv",
        files={
            "baseline_file": ("old_east.csv", csv_base, "text/csv"),
            "current_file": ("new_east.csv", csv_curr, "text/csv"),
        },
        data={"key_column": "loan_id", "amount_column": "dkye"},
    ).json()
    assert rec["matched_rows"] == 1 and rec["diff_count"] == 3 and rec["total_abs_diff"] > 0

    imp = client.post(
        "/api/prod-bridge/policy-impact",
        json={"policy_change_text": "新版EAST 5.0要求增补绿色金融G44子分类并将表外欠息合并计入qxje"},
    ).json()
    assert imp["impacted_layers"] >= 4 and imp["total_est_man_days"] >= 4.0

    # OpenAPI endpoint count >= 168!
    openapi = client.get("/openapi.json").json()
    assert len(openapi["paths"]) >= 168
