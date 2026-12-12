from __future__ import annotations

import json
from typing import Any, Dict, Optional

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

router = APIRouter(prefix="/api")


class MappingUpdateBody(BaseModel):
    transform_expr: str
    status: Optional[str] = None
    rebuild: bool = True


class AgentRunBody(BaseModel):
    prompt: Optional[str] = None
    policy_id: Optional[str] = None
    mapping_id: Optional[str] = None
    issue_key: Optional[str] = None
    doc_type: Optional[str] = None
    week_label: Optional[str] = None
    host_id: Optional[str] = None
    package_version: Optional[str] = None


class HitlDecisionBody(BaseModel):
    approved: bool
    reviewer: str = "资深实施顾问(桌面端)"
    comment: str = ""


class EtlApplyBody(BaseModel):
    mapping_id: str
    apply_recommended: bool = True
    hitl_token: Optional[str] = None


class DeployExecuteBody(BaseModel):
    mode: str = "SSH_REMOTE"
    host_id: str = "PROD-REG-APP-02"
    package_version: str = "reg-platform-v5.4.2-2026Q4"
    hitl_token: Optional[str] = None
    ssh_override: Optional[Dict[str, Any]] = None


class RollbackBody(BaseModel):
    host_id: str
    target_version: str = "reg-platform-v5.4.1-2026Q3"


class LlmSettingsBody(BaseModel):
    mode: str
    base_url: Optional[str] = None
    api_key: Optional[str] = None
    model: Optional[str] = None


def _sse_line(payload: Dict[str, Any]) -> str:
    return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"


def register_routes(ctx: Dict[str, Any]) -> APIRouter:
    r = APIRouter(prefix="/api")
    specs = ctx["specs"]
    wh = ctx["warehouse"]
    etl = ctx["etl"]
    recon = ctx["recon"]
    ssh = ctx["ssh"]
    hitl = ctx["hitl"]
    audit = ctx["audit"]
    llm = ctx["llm"]
    orch = ctx["orchestrator"]

    @r.get("/health")
    def health() -> Dict[str, Any]:
        return {
            "status": "ok",
            "sandbox_plane": "DuckDB 3-Layer + Virtual/Paramiko SSH Sandbox",
            "agents_loaded": len(specs.list_agents()),
            "table_counts": wh.get_table_counts(),
            "hosts_online": len(ssh.list_hosts()),
            "llm": llm.get_status(),
        }

    @r.get("/specs")
    def get_specs() -> Dict[str, Any]:
        return {
            "agents": [a.model_dump() for a in specs.list_agents()],
            "domain": specs.raw_domain_yamls,
            "metadata_schema": specs.metadata_schema,
            "cross_regime_rules": specs.cross_regime_rules,
        }

    @r.get("/project/overview")
    def project_overview() -> Dict[str, Any]:
        qa = recon.run_quality_tests()
        hist = recon.compare_init_vs_history()
        detail = recon.reconcile_detail_tables()
        comp = recon.run_compliance_audit()
        xreg = recon.run_cross_regime_checks()
        return {
            "project_name": specs.metadata_schema.get("project_name"),
            "regimes": specs.metadata_schema.get("regimes", []),
            "kpis": {
                "policies_parsed": len(wh.policies),
                "mappings_total": len(wh.mappings),
                "quality_pass_rate": qa["pass_rate_pct"],
                "detail_match_rate": detail["match_rate_pct"],
                "hist_anomalies": hist["anomalies_count"],
                "compliance_high_risks": comp["high_risk_count"],
                "cross_regime_passed": f"{xreg['passed_or_explained']}/{xreg['total_checks']}",
                "deployments_count": len(ssh.list_history()),
            },
            "table_counts": wh.get_table_counts(),
            "pending_hitl": sum(1 for x in hitl.list_requests() if x["status"] == "PENDING"),
            "recent_audit": audit.list_logs(limit=10),
        }

    @r.get("/workspace/policies")
    def list_policies() -> Dict[str, Any]:
        return {"policies": wh.list_policies()}

    @r.get("/workspace/metadata")
    def get_metadata() -> Dict[str, Any]:
        return {
            "schema": specs.metadata_schema,
            "table_counts": wh.get_table_counts(),
        }

    @r.get("/workspace/mappings")
    def list_mappings() -> Dict[str, Any]:
        return {"mappings": wh.list_mappings()}

    @r.put("/workspace/mappings/{mapping_id}")
    def update_mapping(mapping_id: str, body: MappingUpdateBody) -> Dict[str, Any]:
        try:
            updated = wh.update_mapping(mapping_id, body.transform_expr, body.status)
            if body.rebuild:
                wh.rebuild_rdm_and_rpt()
            audit.record("desktop-user", "UPDATE_MAPPING", mapping_id, "SUCCESS", {"rebuild": body.rebuild})
            return {"mapping": updated}
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc))

    @r.get("/sandbox/etl/{mapping_id}")
    def preview_etl(mapping_id: str, use_recommended: bool = False) -> Dict[str, Any]:
        try:
            return {
                "generated": etl.generate_etl_sql(mapping_id, use_recommended=use_recommended),
                "synthetic": etl.synthesize_test_data(mapping_id),
            }
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc))

    @r.post("/sandbox/etl/execute")
    def execute_etl(body: EtlApplyBody) -> Dict[str, Any]:
        if body.apply_recommended:
            try:
                hitl.consume_token(body.hitl_token)
            except PermissionError as exc:
                raise HTTPException(status_code=403, detail=str(exc))
        res = etl.execute_sandbox_etl(body.mapping_id, apply_recommended=body.apply_recommended)
        audit.record(
            "03_etl_synth_engineer",
            "SANDBOX_ETL_EXEC",
            body.mapping_id,
            "SUCCESS",
            {"applied": body.apply_recommended, "rows": res["rows_affected"]},
        )
        return res

    @r.get("/sandbox/quality-tests")
    def quality_tests() -> Dict[str, Any]:
        return recon.run_quality_tests()

    @r.get("/sandbox/reconcile/init-hist")
    def reconcile_init_hist(threshold_pct: float = 5.0) -> Dict[str, Any]:
        return recon.compare_init_vs_history(threshold_pct=threshold_pct)

    @r.get("/sandbox/reconcile/detail")
    def reconcile_detail() -> Dict[str, Any]:
        return recon.reconcile_detail_tables()

    @r.get("/sandbox/attribution/{issue_key}")
    def attribute_issue(issue_key: str) -> Dict[str, Any]:
        return recon.attribute_issue(issue_key)

    @r.get("/sandbox/compliance")
    def compliance_audit() -> Dict[str, Any]:
        return recon.run_compliance_audit()

    @r.get("/sandbox/cross-regime")
    def cross_regime() -> Dict[str, Any]:
        return recon.run_cross_regime_checks()

    @r.get("/docs/delivery/{doc_type}")
    def delivery_doc(doc_type: str) -> Dict[str, Any]:
        return orch.build_delivery_document(doc_type.upper())

    @r.get("/docs/weekly")
    def weekly_report(week_label: str = "2026年第50周") -> Dict[str, Any]:
        return orch.build_weekly_report(week_label=week_label)

    @r.post("/agents/{agent_id}/run")
    def run_agent(agent_id: str, body: AgentRunBody) -> StreamingResponse:
        try:
            specs.get_agent(agent_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc))

        def gen():
            for evt in orch.run_agent_stream(agent_id, body.model_dump(exclude_none=True)):
                yield _sse_line(evt)

        return StreamingResponse(gen(), media_type="text/event-stream")

    @r.get("/hitl/requests")
    def list_hitl() -> Dict[str, Any]:
        return {"requests": hitl.list_requests()}

    @r.post("/hitl/{req_id}/decision")
    def decide_hitl(req_id: str, body: HitlDecisionBody) -> Dict[str, Any]:
        try:
            req = hitl.decide(req_id, body.approved, body.reviewer, body.comment)
            return {"request": req}
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc))
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    @r.get("/deploy/hosts")
    def list_hosts() -> Dict[str, Any]:
        return {"hosts": ssh.list_hosts(), "history": ssh.list_history()}

    @r.post("/deploy/ssh/execute")
    def execute_deploy(body: DeployExecuteBody) -> StreamingResponse:
        try:
            hitl.consume_token(body.hitl_token)
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc))

        def gen():
            for evt in ssh.stream_deploy(
                mode=body.mode,
                host_id=body.host_id,
                package_version=body.package_version,
                ssh_override=body.ssh_override,
            ):
                yield _sse_line(evt)

        return StreamingResponse(gen(), media_type="text/event-stream")

    @r.post("/deploy/ssh/rollback")
    def rollback_deploy(body: RollbackBody) -> StreamingResponse:
        def gen():
            for evt in ssh.stream_rollback(body.host_id, body.target_version):
                yield _sse_line(evt)

        return StreamingResponse(gen(), media_type="text/event-stream")

    @r.get("/audit/logs")
    def get_audit_logs(limit: int = 50) -> Dict[str, Any]:
        return {"logs": audit.list_logs(limit=limit)}

    @r.get("/settings/llm")
    def get_llm_settings() -> Dict[str, Any]:
        return llm.get_status()

    @r.post("/settings/llm")
    def update_llm_settings(body: LlmSettingsBody) -> Dict[str, Any]:
        try:
            return llm.configure(body.mode, body.base_url, body.api_key, body.model)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    return r
