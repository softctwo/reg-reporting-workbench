from __future__ import annotations

from app.sandbox.warehouse import SandboxWarehouse
from app.sandbox.etl_synth import EtlSynthEngine
from app.sandbox.reconcile import ReconciliationEngine


def test_all_five_planted_defects_detected_by_duckdb():
    wh = SandboxWarehouse()
    recon = ReconciliationEngine(wh)

    # Defect A: 2 NULL industry_code rows in EAST 5.0
    qa = recon.run_quality_tests()
    ind_rule = next(c for c in qa["checks"] if c["rule_id"] == "QA-EAST-002")
    assert ind_rule["status"] == "FAIL"
    assert ind_rule["failed_count"] == 2
    assert set(ind_rule["sample_keys"]) == {"LN20260005", "LN20260012"}

    # Defect B: 1104 G01_205 spike > 10% vs history
    hist = recon.compare_init_vs_history(threshold_pct=5.0)
    assert hist["anomalies_count"] >= 1
    g01_205 = next(m for m in hist["metrics"] if m["item_code"] == "G01_205")
    assert g01_205["status"] == "ANOMALY"
    assert g01_205["variance_pct"] > 10.0

    # Defect C: Detail diff catches LN20260009 (42500 interest diff) and LN20260020 (LEFT_ONLY)
    detail = recon.reconcile_detail_tables()
    diff_map = {r["xdjjh"]: r for r in detail["diff_rows"]}
    assert "LN20260009" in diff_map
    assert diff_map["LN20260009"]["legacy_qxje"] - diff_map["LN20260009"]["new_qxje"] == 42500.0
    assert "LN20260020" in diff_map
    assert diff_map["LN20260020"]["diff_type"] == "LEFT_ONLY"

    # Defect D: Compliance catches LN20260014 overdue 112 days still '关注'
    comp = recon.run_compliance_audit()
    assert comp["overall_risk"] == "HIGH"
    comp1 = next(f for f in comp["findings"] if f["finding_id"] == "COMP-001")
    assert comp1["records"][0]["xdjjh"] == "LN20260014"
    assert comp1["records"][0]["yqts"] == 112

    # Defect E: Cross-regime 1104 vs EAST5 delta == 12,000,000 explained by ENTRUST loan
    xreg = recon.run_cross_regime_checks()
    x1 = next(c for c in xreg["checks"] if c["rule_id"] == "XREG-001")
    assert x1["delta"] == 12000000.0
    assert x1["status"] == "SCOPE_EXPLAINED"
    x2 = next(c for c in xreg["checks"] if c["rule_id"] == "XREG-002")
    assert x2["delta"] == 0.0
    assert x2["status"] == "PASS"


def test_attribution_and_etl_fix_closes_defect():
    wh = SandboxWarehouse()
    etl = EtlSynthEngine(wh)
    recon = ReconciliationEngine(wh)

    attr = recon.attribute_issue("LN20260009")
    assert attr["mapping_id"] == "IT-MAP-001"
    assert len(attr["evidence_chain"]) == 4

    synth_before = etl.synthesize_test_data("IT-MAP-002")
    assert synth_before["failed_cases"] == 1

    # Apply recommended fix in sandbox for IT-MAP-002
    res = etl.execute_sandbox_etl("IT-MAP-002", apply_recommended=True)
    assert res["applied_to_sandbox"] is True
    assert res["rows_affected"] == 20

    # Defect A should now be closed!
    qa_after = recon.run_quality_tests()
    ind_rule = next(c for c in qa_after["checks"] if c["rule_id"] == "QA-EAST-002")
    assert ind_rule["status"] == "PASS"
    assert ind_rule["failed_count"] == 0
