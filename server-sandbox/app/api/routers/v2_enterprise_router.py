from __future__ import annotations

from typing import Any, Dict
from fastapi import APIRouter, HTTPException
from fastapi.responses import PlainTextResponse, Response
from pydantic import BaseModel

from app.core.workspace_context import ACTIVE_ROLE


class CreateApprovalBody(BaseModel):
    title: str
    category: str = "REGULATORY_PACKET"


class AdvanceApprovalBody(BaseModel):
    decision: str = "APPROVE"
    actor: str = "李媛(风控终审)"
    comment: str = "核对无误，同意放行"


class SqlOptimizeBody(BaseModel):
    sql: str
    dialect: str = "GaussDB/PG"


def build_v2_enterprise_router(ctx: Dict[str, Any]) -> APIRouter:
    """SDD 战役三 & 四 (v112-v120): 四级审批流、跨期异动归因、SQL性能诊断、Prometheus指标与等保自查路由。"""
    r = APIRouter()
    eng = ctx["enterprise_v2"]
    audit = ctx["audit"]

    @r.get("/v2/approvals")
    def v2_list_approvals() -> Dict[str, Any]:
        return eng.list_approvals()

    @r.post("/v2/approvals")
    def v2_create_approval(body: CreateApprovalBody) -> Dict[str, Any]:
        res = eng.create_approval(body.title, body.category, actor=ACTIVE_ROLE.get())
        audit.record(ACTIVE_ROLE.get(), "CREATE_4STAGE_APPROVAL", res["approval_id"], "IN_PROGRESS", {"title": body.title})
        return res

    @r.post("/v2/approvals/{approval_id}/advance")
    def v2_advance_approval(approval_id: str, body: AdvanceApprovalBody) -> Dict[str, Any]:
        try:
            res = eng.advance_approval(approval_id, body.decision, body.actor, body.comment)
            audit.record(body.actor, "ADVANCE_4STAGE_APPROVAL", approval_id, res["stage_code"], {"decision": body.decision})
            return res
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc))

    @r.get("/v2/variance/explain")
    def v2_variance_explain() -> Dict[str, Any]:
        return eng.explain_cross_period_variance()

    @r.get("/v2/variance/report.docx")
    def v2_variance_docx() -> Response:
        payload = eng.export_variance_report_docx()
        audit.record("10_delivery_doc_writer", "EXPORT_VARIANCE_DOCX", "RegPilot_Variance_Explainer.docx", "SUCCESS", {})
        return Response(
            content=payload,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers={"Content-Disposition": 'attachment; filename="RegPilot_Variance_Explainer.docx"'},
        )

    @r.post("/v2/sql/optimize")
    def v2_sql_optimize(body: SqlOptimizeBody) -> Dict[str, Any]:
        return eng.diagnose_sql_performance(body.sql, body.dialect)

    @r.get("/metrics", response_class=PlainTextResponse)
    def prometheus_metrics() -> str:
        return eng.render_prometheus_metrics()

    @r.get("/ops/security-selfcheck")
    def security_selfcheck() -> Dict[str, Any]:
        return eng.run_security_selfcheck()

    return r
