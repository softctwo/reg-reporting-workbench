from __future__ import annotations

from typing import Any, Dict, List
from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from pydantic import BaseModel


class BranchPortalSubmitBody(BaseModel):
    token: str
    rows: List[Dict[str, Any]]
    submitter: str = "分行经办人"


class ExternalDqSampleBody(BaseModel):
    table_name: str = "rpt_east5_xdjj"
    dialect: str = "PostgreSQL/GaussDB"
    sample_limit: int = 500


class PolicyImpactBody(BaseModel):
    policy_change_text: str


class ProbeDsnBody(BaseModel):
    dsn: str = "duckdb://sandbox"
    table_name: str = ""
    sample_limit: int = 100


def build_phase3_router(ctx: Dict[str, Any]) -> APIRouter:
    """SDD Phase 3 (v93-v96): 独立分行补录门户、外库只读采样 DQ、双 CSV 大表对账与政策变更血缘穿透路由。"""
    r = APIRouter()
    bridge = ctx["prod_bridge"]
    audit = ctx["audit"]

    @r.get("/branch-portal/{ledger_id}")
    def bp_get_session(ledger_id: str, token: str = "") -> Dict[str, Any]:
        try:
            return bridge.get_branch_portal_session(ledger_id, token)
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc))
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc))

    @r.post("/branch-portal/{ledger_id}/submit")
    def bp_submit_rows(ledger_id: str, body: BranchPortalSubmitBody) -> Dict[str, Any]:
        try:
            res = bridge.submit_branch_portal_rows(ledger_id, body.token, body.rows, body.submitter)
            audit.record(body.submitter, "BRANCH_PORTAL_SUBMIT", ledger_id, "SUBMITTED", {"branch": res["branch"], "rows": res["accepted_rows"]})
            return res
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc))

    @r.post("/prod-bridge/external-dq-sample")
    def pb_external_dq_sample(body: ExternalDqSampleBody) -> Dict[str, Any]:
        res = bridge.run_external_dq_sample(body.table_name, body.dialect, body.sample_limit)
        audit.record("05_reg_data_tester", "EXTERNAL_DQ_SAMPLE", body.table_name, "SUCCESS", {"alerts": res["alert_columns"]})
        return res

    @r.post("/prod-bridge/reconcile-csv")
    async def pb_reconcile_csv(
        baseline_file: UploadFile = File(...),
        current_file: UploadFile = File(...),
        key_column: str = Form("loan_id"),
        amount_column: str = Form("dkye"),
    ) -> Dict[str, Any]:
        b_raw = await baseline_file.read()
        c_raw = await current_file.read()
        res = bridge.reconcile_dual_csv(b_raw, c_raw, key_column=key_column, amount_column=amount_column)
        audit.record("06_reconcile_analyst", "DUAL_CSV_RECONCILE", f"{baseline_file.filename} vs {current_file.filename}", "SUCCESS", {"diffs": res["diff_count"]})
        return res

    @r.post("/prod-bridge/policy-impact")
    def pb_policy_impact(body: PolicyImpactBody) -> Dict[str, Any]:
        res = bridge.analyze_policy_lineage_impact(body.policy_change_text)
        audit.record("01_policy_interpreter", "POLICY_LINEAGE_IMPACT", "6-Layer Lineage", "SUCCESS", {"assets": res["impacted_assets_count"]})
        return res

    @r.post("/prod-bridge/probe-dsn")
    def pb_probe_dsn(body: ProbeDsnBody) -> Dict[str, Any]:
        try:
            res = bridge.probe_external_readonly_dsn(body.dsn, body.table_name, body.sample_limit)
            audit.record("02_metadata_analyst", "PROBE_EXTERNAL_DSN", res["driver"], "CONNECTED", {"tables": len(res["tables_discovered"])})
            return res
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    return r
