from __future__ import annotations

from typing import Any, Dict, List
from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel


class SqlLineageBody(BaseModel):
    sql: str


class SchemaDriftBody(BaseModel):
    table_name: str = "rdm_loan_detail"
    baseline_columns: List[Dict[str, str]] = []


class UatStatusBody(BaseModel):
    status: str


class ChangeRequestBody(BaseModel):
    title: str
    requester: str = "总行风控部"
    impact_tables: int = 2


class ClosureDocxBody(BaseModel):
    project_name: str = "2026年Q4 1104/EAST 5.0 监管报送项目"


class LoadBenchmarkBody(BaseModel):
    target_rows: int = 1000000


def build_specialized_router(ctx: Dict[str, Any]) -> APIRouter:
    """SDD v85.0: 模块化拆分后的专项监管制度、ETL工程化、交付协同与智能巡检路由组 (v33-v52)。"""
    r = APIRouter()
    audit = ctx["audit"]
    specialized_reg = ctx["specialized_reg"]
    etl_eng = ctx["etl_eng"]
    delivery_collab = ctx["delivery_collab"]
    smart_patrol = ctx["smart_patrol"]

    # --- v33.0 ~ v37.0: Specialized Banking Regulatory Engines ---

    @r.get("/specialized/rwa-car")
    def spec_rwa_car(tier1_capital: float = 120000000.0, total_capital: float = 150000000.0) -> Dict[str, Any]:
        return specialized_reg.compute_rwa_car(tier1_capital=tier1_capital, total_capital=total_capital)

    @r.get("/specialized/lpr-pricing")
    def spec_lpr_pricing(lpr_1y: float = 3.10, lpr_5y: float = 3.60) -> Dict[str, Any]:
        return specialized_reg.check_lpr_pricing(lpr_1y=lpr_1y, lpr_5y=lpr_5y)

    @r.get("/specialized/credit-bureau")
    def spec_credit_bureau() -> Dict[str, Any]:
        return specialized_reg.validate_credit_bureau_v2()

    @r.get("/specialized/green-inclusive")
    def spec_green_inclusive() -> Dict[str, Any]:
        return specialized_reg.analyze_green_and_inclusive()

    @r.get("/specialized/reconcile-matrix")
    def spec_reconcile_matrix() -> Dict[str, Any]:
        return specialized_reg.build_reconcile_matrix()

    # --- v38.0 ~ v42.0: Enterprise ETL Engineering & Data Lineage ---

    @r.post("/engineering/sql-lineage")
    def eng_sql_lineage(body: SqlLineageBody) -> Dict[str, Any]:
        return etl_eng.parse_sql_lineage(body.sql)

    @r.get("/engineering/cleansing-patch")
    def eng_cleansing_patch() -> Dict[str, Any]:
        return etl_eng.generate_cleansing_patch()

    @r.get("/engineering/batch-cpm")
    def eng_batch_cpm() -> Dict[str, Any]:
        return etl_eng.analyze_batch_cpm()

    @r.post("/engineering/schema-drift")
    def eng_schema_drift(body: SchemaDriftBody) -> Dict[str, Any]:
        return etl_eng.detect_schema_drift(body.table_name, body.baseline_columns)

    @r.get("/engineering/masking-preview")
    def eng_masking_preview(limit: int = 8) -> Dict[str, Any]:
        return etl_eng.preview_masking(limit=limit)

    # --- v43.0 ~ v47.0: On-Site Delivery Collaboration & UAT Sign-Off ---

    @r.get("/delivery-collab/uat-cases")
    def collab_list_uat() -> Dict[str, Any]:
        return delivery_collab.list_uat_cases()

    @r.post("/delivery-collab/uat-cases/{case_id}/status")
    def collab_update_uat(case_id: str, body: UatStatusBody) -> Dict[str, Any]:
        try:
            res = delivery_collab.update_uat_case(case_id, body.status)
            audit.record("desktop-user", "UAT_CASE_UPDATE", case_id, body.status, {})
            return res
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc))

    @r.get("/delivery-collab/change-requests")
    def collab_list_crs() -> Dict[str, Any]:
        return delivery_collab.list_change_requests()

    @r.post("/delivery-collab/change-requests")
    def collab_create_cr(body: ChangeRequestBody) -> Dict[str, Any]:
        res = delivery_collab.create_change_request(body.title, body.requester, body.impact_tables)
        audit.record("desktop-user", "CREATE_CR", res["created"]["cr_id"], "PENDING_REVIEW", {"title": body.title})
        return res

    @r.get("/delivery-collab/playbook")
    def collab_playbook(q: str = "") -> Dict[str, Any]:
        return delivery_collab.search_playbook(query=q)

    @r.get("/delivery-collab/env-config-diff")
    def collab_env_diff() -> Dict[str, Any]:
        return delivery_collab.diff_env_configs()

    @r.post("/delivery-collab/closure-report.docx")
    def collab_closure_docx(body: ClosureDocxBody) -> Response:
        payload = delivery_collab.export_closure_docx(project_name=body.project_name)
        audit.record("desktop-user", "EXPORT_CLOSURE_DOCX", body.project_name, "SUCCESS", {})
        return Response(
            content=payload,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers={"Content-Disposition": 'attachment; filename="RegPilot_UAT_Closure_Report.docx"'},
        )

    # --- v48.0 ~ v50.0: Smart Patrol, Load Benchmark & Unified Timeline ---

    @r.get("/patrol/run")
    def patrol_run() -> Dict[str, Any]:
        res = smart_patrol.run_patrol()
        audit.record("system-patrol", "SMART_PATROL", "Full-Stack Health Check", res["grade"], {"score": res["health_score"]})
        return res

    @r.post("/patrol/load-benchmark")
    def patrol_load_benchmark(body: LoadBenchmarkBody) -> Dict[str, Any]:
        return smart_patrol.run_load_benchmark(target_rows=body.target_rows)

    @r.get("/patrol/timeline")
    def patrol_timeline(limit: int = 30) -> Dict[str, Any]:
        return smart_patrol.get_timeline(limit=limit)


    return r
