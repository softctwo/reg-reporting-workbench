from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import Response, StreamingResponse
from pydantic import BaseModel

from app.core.rbac import check_hitl_permission, list_roles
from app.sandbox.data_factory import generate_synthetic_dataset
from app.sandbox.etl_dialects import SUPPORTED_DIALECTS, compile_etl_for_dialect, generate_scheduler_dag
from app.sandbox.mapping_diff import diff_mapping_csv_bytes
from app.sandbox.penalty_kb import search_penalties
from app.sandbox.sql_linter import lint_etl_sql
from app.sandbox.office_io import (
    compare_uploaded_tables,
    export_detail_diffs_to_xlsx,
    export_mappings_to_xlsx,
    extract_text_from_upload,
    parse_policy_document,
    render_markdown_to_docx,
)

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
    reviewer_role: str = "PMO"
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
    fault_inject: str = "none"


class MappingDiffBody(BaseModel):
    mapping_id: str
    candidate_expr: str


class SqlConsoleBody(BaseModel):
    sql: str
    mask_pii: bool = True
    limit: int = 50


class DagRunBody(BaseModel):
    start_step: int = 1
    pause_on_hitl: bool = True
    mapping_id: str = "IT-MAP-002"
    host_id: str = "PROD-REG-APP-02"


class MountCatalogBody(BaseModel):
    dir_path: str


class AdoptMappingsBody(BaseModel):
    items: list[Dict[str, Any]]


class DbProbeBody(BaseModel):
    db_type: str = "sandbox_duckdb"
    dsn: str = ""


class CreateProjectBody(BaseModel):
    name: str
    bank_type: str = "商业银行"
    regimes: list[str] = ["1104", "EAST 5.0"]


class CreateTicketBody(BaseModel):
    title: str
    category: str = "质量测试缺陷"
    severity: str = "MEDIUM"
    owner: str = "实施顾问"
    ref_key: str = ""


class TicketStatusBody(BaseModel):
    status: str


class CreateRuleBody(BaseModel):
    rule_name: str
    regime: str = "EAST 5.0"
    table: str = "rdm_loan_detail"
    sql: str
    category: str = "自定义SQL规则"


class ToggleRuleBody(BaseModel):
    enabled: bool


class Nl2SqlBody(BaseModel):
    question: str
    execute: bool = True
    mask_pii: bool = True


class CreateBatchBody(BaseModel):
    name: str
    regime: str = "1104"
    report_period: str = "2026-12-31"
    owner: str = "张楠"
    reviewer: str = "李媛"


class BatchItemStatusBody(BaseModel):
    status: str


class BatchAcceptanceBody(BaseModel):
    checked: bool


class SqlLintBody(BaseModel):
    sql: str


class DataFactoryBody(BaseModel):
    model: str = "loan_detail"
    rows: int = 30
    defect_rate_pct: float = 10.0
    output_format: str = "csv"


class CalendarAddBody(BaseModel):
    regime: str
    title: str
    due_date: str
    frequency: str = "月报"
    owner: str = "实施顾问"


class CutoverToggleBody(BaseModel):
    done: bool


class DdlParseBody(BaseModel):
    ddl_sql: str


class ReceiptParseBody(BaseModel):
    receipt_text: str
    auto_create_tickets: bool = True


class InquiryBody(BaseModel):
    question: str


class ArchiveBody(BaseModel):
    label: str = "2026Q4 正式报送归档"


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


class InterviewExtractBody(BaseModel):
    interview_notes: str
    target_table: str = "rpt_east5_xdjj"
    department: str = "公司金融部/科技部"


class AdoptInterviewMappingBody(BaseModel):
    item: Dict[str, Any]


class PolicyCompileDqBody(BaseModel):
    policy_text: str
    regime: str = "EAST 5.0 / 1104"


class DispatchGovernanceBody(BaseModel):
    rules: List[Dict[str, Any]]


class CreateLedgerBody(BaseModel):
    table_name: str
    display_name: str
    owner_dept: str = "总行业务部"
    fields: Optional[List[Dict[str, Any]]] = None


class AddLedgerRecordBody(BaseModel):
    record: Dict[str, Any]


class VerifyInterviewSchemaBody(BaseModel):
    mappings: List[Dict[str, Any]]


class OverrideDiffBody(BaseModel):
    root_cause_code: str
    reviewer_note: str = "行方风控部已复核确认"


class ImportAssetsBody(BaseModel):
    assets: List[Dict[str, Any]]


class InterviewGenerateEtlBody(BaseModel):
    mappings: List[Dict[str, Any]]
    target_table: str = "rpt_east5_xdjj"
    dialect: str = "GaussDB/PG"


class BootstrapBankBody(BaseModel):
    bank_name: str
    bank_type: str = "城商行"
    regimes: Optional[List[str]] = None


class InterviewSnapshotBody(BaseModel):
    label: str = ""


class ApproveLedgerBody(BaseModel):
    approver: str = "李媛(行方风控)"


class TranscriptParseBody(BaseModel):
    transcript_text: str
    target_table: str = "rpt_east5_xdjj"


class BranchDispatchBody(BaseModel):
    branches: Optional[List[str]] = None
    deadline: str = "2026-12-31 18:00"


class AsrCorrectBody(BaseModel):
    raw_transcript: str


class AsrCustomRuleBody(BaseModel):
    wrong: str
    right: str
    reason: str = "行方专属元数据词典"


class AsrPipelineBody(BaseModel):
    raw_transcript: str
    target_table: str = "rpt_east5_xdjj"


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
    sql_console = ctx["sql_console"]
    dag_engine = ctx["dag_engine"]
    mapping_catalog = ctx["mapping_catalog"]
    db_connector = ctx["db_connector"]
    packet_builder = ctx["packet_builder"]
    project_tickets = ctx["project_tickets"]
    rule_studio = ctx["rule_studio"]
    nl2sql = ctx["nl2sql"]
    interview_gen = ctx["interview_gen"]
    delivery_kit = ctx["delivery_kit"]
    wbs_planner = ctx["wbs_planner"]
    batch_manager = ctx["batch_manager"]
    code_dict = ctx["code_dict"]
    gl_reconciler = ctx["gl_reconciler"]
    calendar_mgr = ctx["calendar_mgr"]
    cutover_mgr = ctx["cutover_mgr"]
    reg_analytics = ctx["reg_analytics"]
    data_gov = ctx["data_gov"]
    ops_suite = ctx["ops_suite"]
    exec_ops = ctx["exec_ops"]
    specialized_reg = ctx["specialized_reg"]
    etl_eng = ctx["etl_eng"]
    delivery_collab = ctx["delivery_collab"]
    smart_patrol = ctx["smart_patrol"]
    core_prod = ctx["core_prod"]
    asr_opt = ctx["asr_opt"]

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
        closed_tickets = project_tickets.auto_close_by_mapping(body.mapping_id) if body.apply_recommended else []
        res["auto_closed_tickets"] = closed_tickets
        audit.record(
            "03_etl_synth_engineer",
            "SANDBOX_ETL_EXEC",
            body.mapping_id,
            "SUCCESS",
            {"applied": body.apply_recommended, "rows": res["rows_affected"], "auto_closed_tickets": closed_tickets},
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
            existing = hitl.get_request(req_id)
            if body.approved:
                check_hitl_permission(body.reviewer_role, existing["action_type"])
            req = hitl.decide(req_id, body.approved, f"{body.reviewer} [{body.reviewer_role}]", body.comment)
            return {"request": req}
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc))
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
                fault_inject=body.fault_inject,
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

    # --- v2.0 Direction A: Real Office File Loop (Import / Dynamic Diff / Docx & Xlsx Export) ---

    @r.post("/workspace/policies/import")
    async def import_policy(
        title: str = Form(""),
        raw_text: str = Form(""),
        regime: str = Form("1104 / EAST 5.0"),
        file: Optional[UploadFile] = File(None),
    ) -> Dict[str, Any]:
        content_text = raw_text.strip()
        final_title = title.strip()
        if file is not None:
            raw_bytes = await file.read()
            content_text = extract_text_from_upload(file.filename or "policy.txt", raw_bytes)
            if not final_title:
                final_title = (file.filename or "导入监管发文").rsplit(".", 1)[0]
        if not content_text:
            raise HTTPException(status_code=400, detail="请上传文件或粘贴监管发文内容。")
        policy = parse_policy_document(final_title, content_text, regime)
        wh.policies.insert(0, policy)
        audit.record("desktop-user", "IMPORT_POLICY", policy["doc_no"], "SUCCESS", {"clauses": len(policy["clauses"])})
        return {"policy": policy}

    @r.post("/sandbox/etl/preview-diff")
    def preview_mapping_diff(body: MappingDiffBody) -> Dict[str, Any]:
        try:
            return etl.preview_mapping_diff(body.mapping_id, body.candidate_expr)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc))

    @r.post("/sandbox/reconcile/upload-compare")
    async def upload_compare(
        left_file: UploadFile = File(...),
        right_file: UploadFile = File(...),
        key_col: str = Form(""),
        value_col: str = Form(""),
        threshold_pct: float = Form(5.0),
    ) -> Dict[str, Any]:
        l_bytes = await left_file.read()
        r_bytes = await right_file.read()
        try:
            res = compare_uploaded_tables(
                left_file.filename or "left.csv",
                l_bytes,
                right_file.filename or "right.csv",
                r_bytes,
                key_col=key_col.strip(),
                value_col=value_col.strip(),
                threshold_pct=threshold_pct,
            )
            audit.record(
                "desktop-user",
                "UPLOAD_COMPARE",
                f"{left_file.filename} vs {right_file.filename}",
                "SUCCESS",
                {"total_rows": res["total_rows"], "diff_count": res["diff_count"]},
            )
            return res
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    @r.get("/docs/delivery/{doc_type}/export")
    def export_delivery_doc(doc_type: str, format: str = "docx") -> Response:
        doc = orch.build_delivery_document(doc_type.upper())
        if format.lower() == "docx":
            payload = render_markdown_to_docx(doc["title"], doc["markdown_content"])
            return Response(
                content=payload,
                media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                headers={"Content-Disposition": f'attachment; filename="RegPilot_{doc_type.upper()}.docx"'},
            )
        return Response(
            content=doc["markdown_content"].encode("utf-8"),
            media_type="text/markdown; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="RegPilot_{doc_type.upper()}.md"'},
        )

    @r.get("/docs/weekly/export")
    def export_weekly_doc(week_label: str = "2026年第50周", format: str = "docx") -> Response:
        rep = orch.build_weekly_report(week_label=week_label)
        if format.lower() == "docx":
            payload = render_markdown_to_docx(rep["title"], rep["markdown_content"])
            return Response(
                content=payload,
                media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                headers={"Content-Disposition": 'attachment; filename="RegPilot_Weekly_Report.docx"'},
            )
        return Response(
            content=rep["markdown_content"].encode("utf-8"),
            media_type="text/markdown; charset=utf-8",
            headers={"Content-Disposition": 'attachment; filename="RegPilot_Weekly_Report.md"'},
        )

    @r.get("/workspace/mappings/export.xlsx")
    def export_mappings_xlsx() -> Response:
        payload = export_mappings_to_xlsx(wh.list_mappings())
        return Response(
            content=payload,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": 'attachment; filename="RegPilot_IT_Mapping.xlsx"'},
        )

    @r.get("/sandbox/reconcile/detail/export.xlsx")
    def export_detail_diff_xlsx() -> Response:
        diff_report = recon.reconcile_detail_tables()
        payload = export_detail_diffs_to_xlsx(diff_report)
        return Response(
            content=payload,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": 'attachment; filename="RegPilot_Detail_Diffs.xlsx"'},
        )

    # --- v2.0 Direction B: Multi-Agent Policy-to-Deploy DAG Workflow ---

    @r.get("/workflow/dag")
    def get_dag_def() -> Dict[str, Any]:
        return dag_engine.get_definition()

    @r.post("/workflow/dag/run")
    def run_dag(body: DagRunBody) -> StreamingResponse:
        def gen():
            for evt in dag_engine.run_stream(
                start_step=body.start_step,
                pause_on_hitl=body.pause_on_hitl,
                mapping_id=body.mapping_id,
                host_id=body.host_id,
            ):
                yield _sse_line(evt)

        return StreamingResponse(gen(), media_type="text/event-stream")

    # --- v2.0 Direction C: Read-Only Masked SQL Sandbox & Deploy Script Generator ---

    @r.post("/sandbox/sql/query")
    def run_sql_console(body: SqlConsoleBody) -> Dict[str, Any]:
        try:
            return sql_console.execute_readonly(body.sql, mask_pii=body.mask_pii, limit=body.limit)
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc))
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    @r.get("/deploy/scripts/{host_id}")
    def get_deploy_scripts(host_id: str, package_version: str = "reg-platform-v5.4.2-2026Q4") -> Dict[str, Any]:
        try:
            return ssh.generate_deploy_bundle(host_id, package_version)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc))

    # --- v3.0: Enterprise IT-Mapping Directory Catalog & Dictionary-Backed ETL/Synth ---

    @r.post("/mapping-catalog/mount")
    def mount_mapping_catalog(body: MountCatalogBody) -> Dict[str, Any]:
        try:
            summary = mapping_catalog.mount_directory(body.dir_path)
            audit.record(
                "desktop-user",
                "MOUNT_MAPPING_CATALOG",
                body.dir_path,
                "SUCCESS",
                {"tables": summary["total_tables"], "code_tables": summary["code_tables_loaded"]},
            )
            return summary
        except (FileNotFoundError, ValueError) as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    @r.get("/mapping-catalog/summary")
    def mapping_catalog_summary() -> Dict[str, Any]:
        return mapping_catalog.get_summary()

    @r.get("/mapping-catalog/tables")
    def mapping_catalog_tables(search: str = "", regime: str = "", limit: int = 200) -> Dict[str, Any]:
        return {
            "tables": mapping_catalog.list_tables(search=search, regime=regime, limit=limit),
            "summary": mapping_catalog.get_summary(),
        }

    @r.get("/mapping-catalog/tables/{table_name}")
    def mapping_catalog_table_detail(table_name: str) -> Dict[str, Any]:
        try:
            return mapping_catalog.get_table_detail(table_name)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc))

    @r.post("/mapping-catalog/tables/{table_name}/generate-etl")
    def mapping_catalog_generate_etl(
        table_name: str,
        dialect: str = "hive_spark",
        scheduler: str = "airflow",
    ) -> Dict[str, Any]:
        try:
            res = mapping_catalog.generate_production_etl(table_name)
            compiled = compile_etl_for_dialect(res["sql_code"], res["target_table"], dialect=dialect)
            dag = generate_scheduler_dag(res["target_table"], dialect=dialect, engine=scheduler)
            res["dialect"] = compiled["dialect"]
            res["dialect_label"] = compiled["dialect_label"]
            res["sql_code"] = compiled["sql_code"]
            res["scheduler"] = dag
            res["supported_dialects"] = SUPPORTED_DIALECTS
            audit.record("03_etl_synth_engineer", "CATALOG_GEN_ETL", table_name, "SUCCESS", {"coverage": res["coverage_pct"], "dialect": dialect})
            return res
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc))

    @r.post("/mapping-catalog/tables/{table_name}/synth-validate")
    def mapping_catalog_synth_validate(table_name: str, sample_size: int = 8) -> Dict[str, Any]:
        try:
            res = mapping_catalog.synth_and_validate_table(table_name, sample_size=sample_size)
            audit.record("03_etl_synth_engineer", "CATALOG_SYNTH_VALIDATE", table_name, "SUCCESS", {"rows": res["rows_generated"]})
            return res
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc))

    # --- v4.0: Batch Regime ZIP, AI Missing-Mapping Recommendations, ODS Impact Analysis ---

    @r.get("/mapping-catalog/export-bundle.zip")
    def export_regime_bundle(regime: str = "") -> Response:
        payload = mapping_catalog.export_regime_etl_bundle_zip(regime=regime)
        tag = regime.replace("/", "_") or "ALL"
        audit.record("03_etl_synth_engineer", "EXPORT_REGIME_ZIP", tag, "SUCCESS", {"bytes": len(payload)})
        return Response(
            content=payload,
            media_type="application/zip",
            headers={"Content-Disposition": f'attachment; filename="RegPilot_ETL_Bundle_{tag}.zip"'},
        )

    @r.get("/mapping-catalog/tables/{table_name}/recommendations")
    def get_mapping_recommendations(table_name: str) -> Dict[str, Any]:
        try:
            return mapping_catalog.recommend_missing_mappings(table_name)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc))

    @r.post("/mapping-catalog/tables/{table_name}/adopt")
    def adopt_mappings(table_name: str, body: AdoptMappingsBody) -> Dict[str, Any]:
        try:
            res = mapping_catalog.adopt_mapping_recommendations(table_name, body.items)
            audit.record(
                "desktop-user",
                "ADOPT_AI_MAPPINGS",
                table_name,
                "SUCCESS",
                {"adopted": res["adopted_count"], "new_coverage": res["coverage_pct"]},
            )
            return res
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc))

    @r.get("/mapping-catalog/sources")
    def list_catalog_sources() -> Dict[str, Any]:
        return {"sources": mapping_catalog.list_source_tables()}

    @r.get("/mapping-catalog/impact")
    def analyze_catalog_impact(query: str = "") -> Dict[str, Any]:
        return mapping_catalog.analyze_source_impact(query)

    # --- v5.0: External DB Schema Probe, Submission Packet Builder & Multi-Project Tickets ---

    @r.post("/db/introspect")
    def db_introspect(body: DbProbeBody) -> Dict[str, Any]:
        try:
            return db_connector.introspect_schema(db_type=body.db_type, dsn=body.dsn)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    @r.post("/db/verify-mappings")
    def db_verify_mappings(body: DbProbeBody) -> Dict[str, Any]:
        try:
            res = db_connector.verify_mappings_against_db(db_type=body.db_type, dsn=body.dsn)
            audit.record("02_metadata_analyst", "DB_SCHEMA_VERIFY", res["target"], "SUCCESS", {"pass_rate": res["pass_rate_pct"]})
            return res
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    @r.get("/packets/preflight")
    def packets_preflight() -> Dict[str, Any]:
        return packet_builder.run_packet_preflight()

    @r.get("/packets/export.zip")
    def packets_export(org_code: str = "C5007831000017", report_date: str = "20261231") -> Response:
        payload = packet_builder.build_submission_zip(org_code=org_code, report_date=report_date)
        audit.record("10_delivery_doc_writer", "EXPORT_REG_PACKET_ZIP", f"{org_code}_{report_date}", "SUCCESS", {"bytes": len(payload)})
        return Response(
            content=payload,
            media_type="application/zip",
            headers={"Content-Disposition": f'attachment; filename="RegPilot_Submission_{org_code}_{report_date}.zip"'},
        )

    @r.get("/projects")
    def list_projects() -> Dict[str, Any]:
        return project_tickets.list_projects()

    @r.post("/projects")
    def create_project(body: CreateProjectBody) -> Dict[str, Any]:
        proj = project_tickets.create_project(body.name, body.bank_type, body.regimes)
        audit.record("desktop-user", "CREATE_PROJECT", proj["name"], "SUCCESS", {"id": proj["id"]})
        return {"project": proj}

    @r.post("/projects/{project_id}/switch")
    def switch_project(project_id: str) -> Dict[str, Any]:
        try:
            return project_tickets.switch_project(project_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc))

    @r.get("/tickets")
    def list_tickets() -> Dict[str, Any]:
        return project_tickets.list_tickets()

    @r.post("/tickets")
    def create_ticket(body: CreateTicketBody) -> Dict[str, Any]:
        t = project_tickets.create_ticket(body.title, body.category, body.severity, body.owner, body.ref_key)
        audit.record("desktop-user", "CREATE_TICKET", t["id"], "OPEN", {"title": t["title"]})
        return {"ticket": t}

    @r.put("/tickets/{ticket_id}/status")
    def update_ticket(ticket_id: str, body: TicketStatusBody) -> Dict[str, Any]:
        try:
            t = project_tickets.update_ticket_status(ticket_id, body.status)
            audit.record("desktop-user", "UPDATE_TICKET", ticket_id, body.status, {})
            return {"ticket": t}
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc))
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    # --- v6.0: Dynamic SQL Rule Studio & Mapping Version Diff ---

    @r.get("/rules")
    def list_custom_rules() -> Dict[str, Any]:
        return {"rules": rule_studio.list_rules()}

    @r.post("/rules")
    def create_custom_rule(body: CreateRuleBody) -> Dict[str, Any]:
        try:
            rule = rule_studio.create_rule(body.rule_name, body.regime, body.table, body.sql, body.category)
            audit.record("desktop-user", "CREATE_CUSTOM_RULE", rule["rule_id"], "SUCCESS", {"name": rule["rule_name"]})
            return {"rule": rule}
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc))
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    @r.put("/rules/{rule_id}/toggle")
    def toggle_custom_rule(rule_id: str, body: ToggleRuleBody) -> Dict[str, Any]:
        try:
            return {"rule": rule_studio.toggle_rule(rule_id, body.enabled)}
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc))

    @r.delete("/rules/{rule_id}")
    def delete_custom_rule(rule_id: str) -> Dict[str, Any]:
        try:
            rule_studio.delete_rule(rule_id)
            return {"deleted": rule_id}
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc))

    @r.post("/mapping-catalog/diff-versions")
    async def diff_mapping_versions(
        old_file: UploadFile = File(...),
        new_file: UploadFile = File(...),
    ) -> Dict[str, Any]:
        old_bytes = await old_file.read()
        new_bytes = await new_file.read()
        try:
            res = diff_mapping_csv_bytes(old_file.filename or "old.csv", old_bytes, new_file.filename or "new.csv", new_bytes)
            audit.record(
                "02_metadata_analyst",
                "MAPPING_VERSION_DIFF",
                f"{old_file.filename} -> {new_file.filename}",
                "SUCCESS",
                {"added": res["added_count"], "removed": res["removed_count"], "modified": res["modified_count"]},
            )
            return res
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    # --- v7.0: NL2SQL, Bank Dept Interview Kit, Delivery Readiness & One-Click Full Delivery Kit ---

    @r.post("/sandbox/sql/nl2sql")
    def ask_nl2sql(body: Nl2SqlBody) -> Dict[str, Any]:
        try:
            res = nl2sql.ask(body.question, execute=body.execute, mask_pii=body.mask_pii)
            audit.record("desktop-nl2sql", "NL2SQL_ASK", body.question[:100], "SUCCESS", {"engine": res["engine"]})
            return res
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    @r.get("/docs/interview-kit")
    def get_interview_kit() -> Dict[str, Any]:
        return interview_gen.generate()

    @r.get("/docs/interview-kit/export")
    def export_interview_kit(format: str = "docx") -> Response:
        kit = interview_gen.generate()
        if format.lower() == "docx":
            payload = render_markdown_to_docx(kit["title"], kit["markdown_content"])
            return Response(
                content=payload,
                media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                headers={"Content-Disposition": 'attachment; filename="RegPilot_Bank_Interview_Kit.docx"'},
            )
        return Response(
            content=kit["markdown_content"].encode("utf-8"),
            media_type="text/markdown; charset=utf-8",
            headers={"Content-Disposition": 'attachment; filename="RegPilot_Bank_Interview_Kit.md"'},
        )

    @r.get("/project/readiness")
    def get_project_readiness() -> Dict[str, Any]:
        return delivery_kit.compute_readiness()

    @r.get("/delivery/full-kit.zip")
    def download_full_delivery_kit() -> Response:
        payload = delivery_kit.build_full_delivery_kit_zip()
        audit.record("10_delivery_doc_writer", "EXPORT_FULL_DELIVERY_KIT", "8-in-1 ZIP", "SUCCESS", {"bytes": len(payload)})
        return Response(
            content=payload,
            media_type="application/zip",
            headers={"Content-Disposition": 'attachment; filename="RegPilot_Full_Project_Delivery_Kit.zip"'},
        )

    # --- v8.0: Packet Reverse Inspection, WBS Planner, RBAC Roles & Signed Audit Export ---

    @r.post("/packets/inspect-upload")
    async def inspect_uploaded_packet(file: UploadFile = File(...)) -> Dict[str, Any]:
        raw = await file.read()
        try:
            res = packet_builder.inspect_uploaded_packet(file.filename or "packet.txt", raw)
            audit.record("06_detail_reconciler", "PACKET_REVERSE_INSPECT", file.filename or "packet", "SUCCESS", {"type": res["packet_type"], "diff_count": res["diff_count"]})
            return res
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    @r.get("/project/wbs")
    def get_project_wbs(team_size: int = 4) -> Dict[str, Any]:
        return wbs_planner.build_plan(team_size=team_size)

    @r.get("/project/wbs/export.xlsx")
    def export_project_wbs_xlsx(team_size: int = 4) -> Response:
        payload = wbs_planner.export_wbs_to_xlsx(team_size=team_size)
        return Response(
            content=payload,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": 'attachment; filename="RegPilot_WBS_Schedule.xlsx"'},
        )

    @r.get("/rbac/roles")
    def get_rbac_roles() -> Dict[str, Any]:
        return {"roles": list_roles()}

    @r.get("/audit/export")
    def export_signed_audit(format: str = "docx") -> Response:
        signed = audit.export_signed_chain(limit=200)
        if format.lower() == "docx":
            payload = render_markdown_to_docx("操作合规审计证据报告", signed["markdown_content"])
            return Response(
                content=payload,
                media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                headers={"Content-Disposition": 'attachment; filename="RegPilot_Audit_Evidence_Report.docx"'},
            )
        return Response(
            content=json.dumps(signed, ensure_ascii=False, indent=2).encode("utf-8"),
            media_type="application/json",
            headers={"Content-Disposition": 'attachment; filename="RegPilot_Signed_Audit_Chain.json"'},
        )

    # --- v9.0: First-Class Delivery Batch Workbench ---

    @r.get("/batches")
    def list_batches() -> Dict[str, Any]:
        return {"batches": batch_manager.list_batches()}

    @r.get("/batches/{batch_id}")
    def get_batch(batch_id: str) -> Dict[str, Any]:
        try:
            return batch_manager.get_batch(batch_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc))

    @r.post("/batches")
    def create_batch(body: CreateBatchBody) -> Dict[str, Any]:
        batch = batch_manager.create_batch(body.name, body.regime, body.report_period, body.owner, body.reviewer)
        audit.record("desktop-user", "CREATE_DELIVERY_BATCH", batch["name"], "SUCCESS", {"batch_id": batch["batch_id"]})
        return batch

    @r.post("/batches/{batch_id}/items/{item_id}/status")
    def update_batch_item_status(batch_id: str, item_id: str, body: BatchItemStatusBody) -> Dict[str, Any]:
        try:
            res = batch_manager.update_item_status(batch_id, item_id, body.status)
            audit.record("desktop-user", "BATCH_ITEM_STATUS", f"{batch_id}/{item_id}", body.status, {})
            return res
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc))

    @r.post("/batches/{batch_id}/retest")
    def trigger_batch_retest(batch_id: str) -> Dict[str, Any]:
        try:
            res = batch_manager.trigger_retest(batch_id)
            audit.record("desktop-user", "BATCH_RETEST", batch_id, "SUCCESS", {"version": res["version"]})
            return res
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc))

    @r.post("/batches/{batch_id}/acceptance/{check_id}")
    def toggle_batch_acceptance(batch_id: str, check_id: str, body: BatchAcceptanceBody) -> Dict[str, Any]:
        try:
            return batch_manager.toggle_acceptance(batch_id, check_id, body.checked)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc))

    @r.get("/batches/{batch_id}/export.xlsx")
    def export_batch_xlsx(batch_id: str) -> Response:
        try:
            payload = batch_manager.export_batch_xlsx(batch_id)
            return Response(
                content=payload,
                media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                headers={"Content-Disposition": f'attachment; filename="RegPilot_{batch_id}_Diffs.xlsx"'},
            )
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc))

    # --- v10.0 ~ v12.0: Expert Delivery Suite (Code Dict, GL Reconcile, SLA Calendar, SQL Linter, Data Factory, Penalties, Cutover Runbook) ---

    @r.get("/expert/code-dict")
    def search_code_dict(q: str = "", limit: int = 30) -> Dict[str, Any]:
        return code_dict.search(query=q, limit=limit)

    @r.get("/expert/gl-reconcile")
    def run_gl_reconcile() -> Dict[str, Any]:
        return gl_reconciler.run_gl_reconcile()

    @r.get("/expert/calendar")
    def get_reporting_calendar() -> Dict[str, Any]:
        return calendar_mgr.list_events()

    @r.post("/expert/calendar")
    def add_calendar_event(body: CalendarAddBody) -> Dict[str, Any]:
        ev = calendar_mgr.add_event(body.regime, body.title, body.due_date, body.frequency, body.owner)
        return {"event": ev}

    @r.post("/expert/etl-lint")
    def run_sql_linter(body: SqlLintBody) -> Dict[str, Any]:
        return lint_etl_sql(body.sql)

    @r.post("/expert/data-factory")
    def run_data_factory(body: DataFactoryBody) -> Dict[str, Any]:
        res = generate_synthetic_dataset(body.model, body.rows, body.defect_rate_pct, body.output_format)
        audit.record("03_etl_synth_engineer", "DATA_FACTORY_GEN", res["filename"], "SUCCESS", {"rows": res["rows_generated"]})
        return res

    @r.get("/expert/penalties")
    def get_penalty_kb(q: str = "", regime: str = "") -> Dict[str, Any]:
        return search_penalties(query=q, regime=regime)

    @r.get("/expert/cutover")
    def get_cutover_runbook() -> Dict[str, Any]:
        return cutover_mgr.get_runbook()

    @r.post("/expert/cutover/{step_id}")
    def toggle_cutover_step(step_id: str, body: CutoverToggleBody) -> Dict[str, Any]:
        try:
            return cutover_mgr.toggle_step(step_id, body.done)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc))

    @r.get("/expert/cutover/export.docx")
    def export_cutover_docx() -> Response:
        md = cutover_mgr.render_markdown()
        payload = render_markdown_to_docx("监管报送系统投产割接方案与应急回退手册", md)
        return Response(
            content=payload,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers={"Content-Disposition": 'attachment; filename="RegPilot_Production_Cutover_Runbook.docx"'},
        )

    # --- v13.0 ~ v17.0: Regulatory Calculation Engines ---

    @r.get("/analytics/large-exposures")
    def analytics_large_exposures(tier1_capital: float = 120000000.0) -> Dict[str, Any]:
        return reg_analytics.calc_large_exposures(tier1_capital=tier1_capital)

    @r.get("/analytics/liquidity-gap")
    def analytics_liquidity_gap() -> Dict[str, Any]:
        return reg_analytics.calc_liquidity_gap()

    @r.get("/analytics/provision-coverage")
    def analytics_provision_coverage() -> Dict[str, Any]:
        return reg_analytics.calc_provision_coverage()

    @r.get("/analytics/related-party")
    def analytics_related_party(tier1_capital: float = 120000000.0) -> Dict[str, Any]:
        return reg_analytics.calc_related_party_exposure(tier1_capital=tier1_capital)

    @r.get("/analytics/multiperiod-anomalies")
    def analytics_multiperiod() -> Dict[str, Any]:
        return reg_analytics.detect_multiperiod_anomalies()

    # --- v18.0 ~ v22.0: Advanced Data Governance ---

    @r.post("/governance/parse-ddl")
    def gov_parse_ddl(body: DdlParseBody) -> Dict[str, Any]:
        return data_gov.parse_ddl(body.ddl_sql)

    @r.get("/governance/profile/{table_name}")
    def gov_profile_table(table_name: str) -> Dict[str, Any]:
        try:
            return data_gov.profile_table(table_name)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    @r.get("/governance/formulas")
    def gov_formulas() -> Dict[str, Any]:
        return {"formulas": data_gov.list_formulas()}

    @r.get("/governance/pii-scan")
    def gov_pii_scan() -> Dict[str, Any]:
        return data_gov.classify_sensitive_fields()

    @r.get("/governance/dq-trend")
    def gov_dq_trend() -> Dict[str, Any]:
        qa = recon.run_quality_tests()
        return data_gov.record_and_list_dq_trend(qa["pass_rate_pct"])

    # --- v23.0 ~ v27.0: Regulatory Operations & Interaction ---

    @r.post("/ops/parse-receipt")
    def ops_parse_receipt(body: ReceiptParseBody) -> Dict[str, Any]:
        return ops_suite.parse_regulator_receipt(body.receipt_text, body.auto_create_tickets)

    @r.get("/ops/fx-reconcile")
    def ops_fx_reconcile() -> Dict[str, Any]:
        return ops_suite.reconcile_multi_currency()

    @r.get("/ops/archives")
    def ops_list_archives() -> Dict[str, Any]:
        return {"archives": ops_suite.list_archives()}

    @r.post("/ops/archives")
    def ops_create_archive(body: ArchiveBody) -> Dict[str, Any]:
        entry = ops_suite.archive_current_submission(body.label)
        audit.record("desktop-user", "ARCHIVE_SUBMISSION", entry["archive_id"], "SUCCESS", {"sha256": entry["sha256"][:16]})
        return {"archive": entry}

    @r.get("/ops/alert-card")
    def ops_alert_card(channel: str = "feishu", event_type: str = "high_compliance_risk") -> Dict[str, Any]:
        return ops_suite.build_alert_card(channel=channel, event_type=event_type)

    @r.post("/ops/inquiry-response")
    def ops_inquiry_response(body: InquiryBody) -> Dict[str, Any]:
        return ops_suite.draft_regulator_inquiry_response(body.question)

    @r.post("/ops/inquiry-response/export.docx")
    def ops_inquiry_export_docx(body: InquiryBody) -> Response:
        draft = ops_suite.draft_regulator_inquiry_response(body.question)
        payload = render_markdown_to_docx(draft["title"], draft["markdown_content"])
        return Response(
            content=payload,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers={"Content-Disposition": 'attachment; filename="RegPilot_Regulator_Inquiry_Response.docx"'},
        )

    # --- v28.0 ~ v31.0: Executive PMO Steering Deck, Team Velocity & Sandbox Reset ---

    @r.get("/executive/steering-deck")
    def exec_steering_deck() -> Dict[str, Any]:
        return exec_ops.build_steering_deck()

    @r.get("/executive/team-velocity")
    def exec_team_velocity() -> Dict[str, Any]:
        return exec_ops.compute_team_velocity()

    @r.post("/sandbox/reset")
    def reset_sandbox() -> Dict[str, Any]:
        from app.sandbox.warehouse import DEFAULT_MAPPINGS
        import copy
        wh.mappings = copy.deepcopy(DEFAULT_MAPPINGS)
        wh.rebuild_rdm_and_rpt()
        audit.record("desktop-user", "SANDBOX_RESET", "DuckDB 3-Layer Sandbox", "RESET_OK", {})
        return {"status": "reset_ok", "message": "内存 DuckDB 沙箱已一键重置为初始 5 类缺陷演示基线！"}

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

    # --- v60.0: 5-Pillar Core Regulatory Delivery Productivity Suite ---

    @r.post("/core-prod/interview/extract-mapping")
    def cp_extract_mapping(body: InterviewExtractBody) -> Dict[str, Any]:
        res = core_prod.extract_mapping_from_interview(body.interview_notes, body.target_table, body.department)
        audit.record("02_metadata_analyst", "INTERVIEW_TO_MAPPING", body.target_table, "SUCCESS", {"count": res["extracted_count"], "accuracy": res["accuracy_score_pct"]})
        return res

    @r.post("/core-prod/interview/adopt-mapping")
    def cp_adopt_mapping(body: AdoptInterviewMappingBody) -> Dict[str, Any]:
        res = core_prod.adopt_extracted_mapping(body.item)
        audit.record("desktop-user", "ADOPT_INTERVIEW_MAPPING", str(body.item.get("target_field", "")), "ADOPTED", {})
        return res

    @r.post("/core-prod/policy/compile-dq")
    def cp_compile_dq(body: PolicyCompileDqBody) -> Dict[str, Any]:
        res = core_prod.compile_policy_to_dq_rules(body.policy_text, body.regime)
        audit.record("01_policy_interpreter", "POLICY_TO_DQ_RULES", body.regime, "SUCCESS", {"rules": res["compiled_rule_count"], "issues": res["total_governance_issues"]})
        return res

    @r.post("/core-prod/policy/dispatch-governance")
    def cp_dispatch_governance(body: DispatchGovernanceBody) -> Dict[str, Any]:
        res = core_prod.dispatch_governance_tickets(body.rules)
        audit.record("08_compliance_analyst", "DISPATCH_DQ_GOVERNANCE", "Governance Tickets", "SUCCESS", {"dispatched": res["dispatched_count"]})
        return res

    @r.get("/core-prod/diff/triage")
    def cp_diff_triage() -> Dict[str, Any]:
        return core_prod.triage_test_diffs()

    @r.get("/core-prod/ledgers")
    def cp_list_ledgers() -> Dict[str, Any]:
        return core_prod.list_manual_ledgers()

    @r.post("/core-prod/ledgers")
    def cp_create_ledger(body: CreateLedgerBody) -> Dict[str, Any]:
        res = core_prod.create_manual_ledger(body.table_name, body.display_name, body.owner_dept, body.fields)
        audit.record("desktop-user", "CREATE_MANUAL_LEDGER", res["created"]["table_name"], "SUCCESS", {})
        return res

    @r.post("/core-prod/ledgers/{ledger_id}/records")
    def cp_add_ledger_record(ledger_id: str, body: AddLedgerRecordBody) -> Dict[str, Any]:
        try:
            res = core_prod.add_manual_ledger_record(ledger_id, body.record)
            audit.record("desktop-user", "ADD_LEDGER_RECORD", ledger_id, "SUCCESS", {"count": res["record_count"]})
            return res
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc))

    @r.get("/core-prod/ledgers/{ledger_id}/template.xlsx")
    def cp_export_ledger_xlsx(ledger_id: str) -> Response:
        try:
            payload = core_prod.export_manual_ledger_xlsx(ledger_id)
            return Response(
                content=payload,
                media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                headers={"Content-Disposition": f'attachment; filename="RegPilot_{ledger_id}_Template.xlsx"'},
            )
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc))

    @r.get("/core-prod/assets")
    def cp_list_assets(category: str = "", q: str = "") -> Dict[str, Any]:
        return core_prod.list_reusable_assets(category=category, q=q)

    @r.post("/core-prod/assets/harvest")
    def cp_harvest_assets() -> Dict[str, Any]:
        res = core_prod.harvest_current_project_assets()
        audit.record("desktop-user", "HARVEST_PROCESS_ASSETS", "Asset Reuse Hub", "SUCCESS", {"harvested": res["harvested_count"]})
        return res

    @r.get("/core-prod/docs/templates")
    def cp_doc_templates() -> Dict[str, Any]:
        return {"templates": core_prod.list_doc_templates()}

    @r.get("/core-prod/docs/{doc_type}/export.docx")
    def cp_export_doc(doc_type: str) -> Response:
        try:
            res = core_prod.generate_delivery_docx(doc_type)
            audit.record("10_delivery_doc_writer", "EXPORT_DELIVERY_DOCX", res["filename"], "SUCCESS", {})
            return Response(
                content=res["bytes"],
                media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                headers={"Content-Disposition": f'attachment; filename="{res["filename"]}"'},
            )
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc))

    # --- v61.0: Deep Closed-Loop Enhancements for 5 Pillars ---

    @r.post("/core-prod/interview/verify-schema")
    def cp_verify_interview_schema(body: VerifyInterviewSchemaBody) -> Dict[str, Any]:
        return core_prod.verify_interview_mappings_against_schema(body.mappings)

    @r.post("/core-prod/ledgers/{ledger_id}/materialize")
    def cp_materialize_ledger(ledger_id: str) -> Dict[str, Any]:
        try:
            res = core_prod.materialize_ledger_and_retest(ledger_id)
            audit.record("desktop-user", "MATERIALIZE_MANUAL_LEDGER", res["materialized_table"], "RESOLVED" if res["diff_resolved"] else "PARTIAL", {"rows": res["rows_loaded"]})
            return res
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc))

    @r.post("/core-prod/diff/{diff_id}/override")
    def cp_override_diff(diff_id: str, body: OverrideDiffBody) -> Dict[str, Any]:
        res = core_prod.override_diff_triage(diff_id, body.root_cause_code, body.reviewer_note)
        audit.record("desktop-user", "OVERRIDE_DIFF_TRIAGE", diff_id, body.root_cause_code, {"note": body.reviewer_note})
        return res

    @r.get("/core-prod/assets/export.json")
    def cp_export_assets_json() -> Dict[str, Any]:
        return core_prod.export_assets_bundle_json()

    @r.post("/core-prod/assets/import")
    def cp_import_assets(body: ImportAssetsBody) -> Dict[str, Any]:
        res = core_prod.import_assets_bundle(body.assets)
        audit.record("desktop-user", "IMPORT_PROCESS_ASSETS", "Asset Reuse Hub", "SUCCESS", res)
        return res

    @r.get("/core-prod/docs/bundle.zip")
    def cp_export_all_docs_zip() -> Response:
        payload = core_prod.export_all_docs_zip()
        audit.record("10_delivery_doc_writer", "EXPORT_ALL_6_DOCS_ZIP", "RegPilot_6in1_Delivery_Docs.zip", "SUCCESS", {})
        return Response(
            content=payload,
            media_type="application/zip",
            headers={"Content-Disposition": 'attachment; filename="RegPilot_6in1_Delivery_Docs.zip"'},
        )

    @r.get("/core-prod/roi")
    def cp_roi_metrics() -> Dict[str, Any]:
        return core_prod.get_roi_metrics()

    # --- v62.0: Real Office File Upload Closed-Loop & Formal Regulator Letter ---

    @r.post("/core-prod/interview/upload-extract")
    async def cp_upload_interview_extract(
        file: UploadFile = File(...),
        target_table: str = Form("rpt_east5_xdjj"),
        department: str = Form("公司金融部/科技部"),
    ) -> Dict[str, Any]:
        raw = await file.read()
        text = extract_text_from_upload(file.filename or "interview.txt", raw)
        res = core_prod.extract_mapping_from_interview(text, target_table=target_table, department=department)
        res["source_filename"] = file.filename
        audit.record("02_metadata_analyst", "UPLOAD_INTERVIEW_TO_MAPPING", file.filename or "upload", "SUCCESS", {"count": res["extracted_count"]})
        return res

    @r.post("/core-prod/ledgers/{ledger_id}/import-xlsx")
    async def cp_import_ledger_xlsx(ledger_id: str, file: UploadFile = File(...)) -> Dict[str, Any]:
        raw = await file.read()
        try:
            res = core_prod.import_manual_ledger_xlsx(ledger_id, raw)
            audit.record("desktop-user", "IMPORT_LEDGER_XLSX", ledger_id, "SUCCESS", {"imported": res["imported_rows"]})
            return res
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc))

    @r.get("/core-prod/diff/explanation-letter.docx")
    def cp_export_explanation_letter() -> Response:
        payload = core_prod.export_regulator_explanation_letter_docx()
        audit.record("10_delivery_doc_writer", "EXPORT_REGULATOR_LETTER", "RegPilot_Regulator_Explanation_Letter.docx", "SUCCESS", {})
        return Response(
            content=payload,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers={"Content-Disposition": 'attachment; filename="RegPilot_Regulator_Explanation_Letter.docx"'},
        )

    # --- v63.0: Interview->ETL SQL, DQ Rules SQL Export, Diff Remediation Dispatch & Weekly Brief ---

    @r.post("/core-prod/interview/generate-etl")
    def cp_interview_generate_etl(body: InterviewGenerateEtlBody) -> Dict[str, Any]:
        res = core_prod.generate_etl_from_interview_mappings(body.mappings, body.target_table, body.dialect)
        audit.record("03_etl_synth_engineer", "INTERVIEW_TO_ETL_SQL", body.target_table, "SUCCESS", {"dialect": body.dialect, "fields": res["field_count"]})
        return res

    @r.get("/core-prod/policy/export-rules.sql")
    def cp_export_dq_rules_sql() -> Response:
        sql_text = core_prod.export_compiled_dq_rules_sql()
        return Response(
            content=sql_text.encode("utf-8"),
            media_type="text/plain; charset=utf-8",
            headers={"Content-Disposition": 'attachment; filename="RegPilot_Policy_DQ_Rules.sql"'},
        )

    @r.post("/core-prod/diff/dispatch-remediation")
    def cp_dispatch_diff_remediation() -> Dict[str, Any]:
        res = core_prod.dispatch_diff_remediation_tickets()
        audit.record("07_root_cause_attributor", "DISPATCH_DIFF_REMEDIATION", "Diff Triage Board", "SUCCESS", {"dispatched": res["dispatched_count"]})
        return res

    @r.get("/core-prod/weekly-brief")
    def cp_weekly_brief() -> Dict[str, Any]:
        return core_prod.generate_weekly_executive_brief()

    # --- v64.0: Auto-Pilot End-to-End Run, Clarification .docx & Asset Reuse ---

    @r.post("/core-prod/autopilot/run")
    def cp_autopilot_run() -> Dict[str, Any]:
        res = core_prod.run_autopilot_pipeline()
        audit.record("master-autopilot", "AUTOPILOT_5_PILLAR_RUN", "End-to-End Pipeline", "COMPLETED", {"steps": len(res["steps"])})
        return res

    @r.get("/core-prod/interview/clarification-list.docx")
    def cp_export_clarification_docx() -> Response:
        payload = core_prod.export_clarification_list_docx()
        audit.record("02_metadata_analyst", "EXPORT_CLARIFICATION_DOCX", "RegPilot_Mapping_Clarification_List.docx", "SUCCESS", {})
        return Response(
            content=payload,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers={"Content-Disposition": 'attachment; filename="RegPilot_Mapping_Clarification_List.docx"'},
        )

    @r.post("/core-prod/assets/{asset_id}/reuse")
    def cp_reuse_asset(asset_id: str) -> Dict[str, Any]:
        try:
            res = core_prod.mark_asset_reused(asset_id)
            audit.record("desktop-user", "REUSE_PROCESS_ASSET", asset_id, "SUCCESS", {"reuse_count": res["asset"]["reuse_count"]})
            return res
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc))

    # --- v65.0: Ledger RDM Merge SQL & Executive Go-Live Dossier ---

    @r.get("/core-prod/ledgers/{ledger_id}/rdm-merge.sql")
    def cp_ledger_rdm_merge_sql(ledger_id: str) -> Dict[str, Any]:
        try:
            return core_prod.generate_ledger_rdm_merge_sql(ledger_id)
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc))

    @r.get("/core-prod/go-live-dossier.docx")
    def cp_export_go_live_dossier() -> Response:
        payload = core_prod.export_go_live_dossier_docx()
        audit.record("10_delivery_doc_writer", "EXPORT_GOLIVE_DOSSIER", "RegPilot_GoLive_Dossier.docx", "SUCCESS", {})
        return Response(
            content=payload,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers={"Content-Disposition": 'attachment; filename="RegPilot_GoLive_Dossier.docx"'},
        )

    # --- v66.0: Interview Mapping .xlsx, Asset Reuse Stats & Full Project Snapshot ---

    @r.get("/core-prod/interview/export-mapping.xlsx")
    def cp_export_interview_mapping_xlsx() -> Response:
        payload = core_prod.export_interview_mapping_xlsx()
        audit.record("02_metadata_analyst", "EXPORT_INTERVIEW_MAPPING_XLSX", "RegPilot_Interview_Mapping.xlsx", "SUCCESS", {})
        return Response(
            content=payload,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": 'attachment; filename="RegPilot_Interview_Mapping.xlsx"'},
        )

    @r.get("/core-prod/assets/stats")
    def cp_asset_reuse_stats() -> Dict[str, Any]:
        return core_prod.get_asset_reuse_stats()

    @r.get("/core-prod/snapshot/export.json")
    def cp_export_full_snapshot() -> Dict[str, Any]:
        return core_prod.export_full_snapshot_json()

    # --- v67.0: Readiness Checklist, DQ Auto-Fix SQL & Excel Workpapers ZIP ---

    @r.get("/core-prod/readiness-checklist")
    def cp_readiness_checklist() -> Dict[str, Any]:
        return core_prod.get_readiness_checklist()

    @r.post("/core-prod/policy/suggest-fix")
    def cp_policy_suggest_fix(body: DispatchGovernanceBody) -> Dict[str, Any]:
        return core_prod.suggest_dq_fix_sql(body.rules)

    @r.get("/core-prod/excel-pack.zip")
    def cp_export_excel_pack_zip() -> Response:
        payload = core_prod.export_excel_workpapers_zip()
        audit.record("10_delivery_doc_writer", "EXPORT_EXCEL_WORKPAPERS_ZIP", "RegPilot_Excel_Workpapers.zip", "SUCCESS", {})
        return Response(
            content=payload,
            media_type="application/zip",
            headers={"Content-Disposition": 'attachment; filename="RegPilot_Excel_Workpapers.zip"'},
        )

    @r.get("/core-prod/ultimate-delivery-pack.zip")
    def cp_export_ultimate_pack() -> Response:
        payload = core_prod.export_ultimate_delivery_pack_zip()
        audit.record("10_delivery_doc_writer", "EXPORT_ULTIMATE_PACK_ZIP", "RegPilot_Ultimate_16in1_Delivery_Pack.zip", "SUCCESS", {})
        return Response(
            content=payload,
            media_type="application/zip",
            headers={"Content-Disposition": 'attachment; filename="RegPilot_Ultimate_16in1_Delivery_Pack.zip"'},
        )

    @r.get("/core-prod/health-summary")
    def cp_health_summary() -> Dict[str, Any]:
        return core_prod.get_platform_health_summary()

    @r.get("/core-prod/release-manifest")
    def cp_release_manifest() -> Dict[str, Any]:
        return core_prod.get_release_manifest()

    @r.post("/core-prod/interview/cross-regime-check")
    def cp_cross_regime_mapping_check(body: VerifyInterviewSchemaBody) -> Dict[str, Any]:
        return core_prod.check_cross_regime_mapping_conflicts(body.mappings)

    @r.get("/core-prod/policy/coverage-matrix")
    def cp_policy_coverage_matrix() -> Dict[str, Any]:
        return core_prod.get_regime_dq_coverage_matrix()

    @r.post("/core-prod/ledgers/{ledger_id}/reset")
    def cp_reset_ledger(ledger_id: str) -> Dict[str, Any]:
        try:
            res = core_prod.reset_manual_ledger_records(ledger_id)
            audit.record("desktop-user", "RESET_MANUAL_LEDGER", ledger_id, "RESET_OK", {})
            return res
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc))

    @r.get("/core-prod/executive-report.md")
    def cp_export_executive_md() -> Response:
        md = core_prod.export_executive_report_md()
        return Response(
            content=md.encode("utf-8"),
            media_type="text/markdown; charset=utf-8",
            headers={"Content-Disposition": 'attachment; filename="RegPilot_Executive_Delivery_Whitepaper.md"'},
        )

    @r.get("/core-prod/assets/handbook.md")
    def cp_export_assets_handbook_md() -> Response:
        md = core_prod.export_assets_handbook_md()
        return Response(
            content=md.encode("utf-8"),
            media_type="text/markdown; charset=utf-8",
            headers={"Content-Disposition": 'attachment; filename="RegPilot_Process_Assets_Handbook.md"'},
        )

    @r.get("/core-prod/daily-standup")
    def cp_daily_standup() -> Dict[str, Any]:
        return core_prod.generate_daily_standup_brief()

    @r.get("/core-prod/maturity-radar")
    def cp_maturity_radar() -> Dict[str, Any]:
        return core_prod.compute_delivery_maturity_radar()

    @r.get("/core-prod/audit-qa-handbook.docx")
    def cp_export_audit_qa_docx() -> Response:
        payload = core_prod.export_audit_qa_handbook_docx()
        audit.record("10_delivery_doc_writer", "EXPORT_AUDIT_QA_HANDBOOK", "RegPilot_Audit_QA_Handbook.docx", "SUCCESS", {})
        return Response(
            content=payload,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers={"Content-Disposition": 'attachment; filename="RegPilot_Audit_QA_Handbook.docx"'},
        )

    @r.get("/core-prod/delivery-inventory")
    def cp_delivery_inventory() -> Dict[str, Any]:
        return core_prod.get_delivery_inventory()

    @r.post("/core-prod/bootstrap-bank")
    def cp_bootstrap_bank(body: BootstrapBankBody) -> Dict[str, Any]:
        res = core_prod.bootstrap_new_bank_project(body.bank_name, body.bank_type, body.regimes)
        audit.record("desktop-user", "BOOTSTRAP_NEW_BANK", body.bank_name, "SUCCESS", {"inherited": res["inherited_asset_count"]})
        return res

    # --- v80.0: Multi-Round Mapping Diff, Governance Strategy, Ledger QA Approval & Doc Consistency Gate ---

    @r.post("/core-prod/interview/snapshot")
    def cp_interview_snapshot(body: InterviewSnapshotBody) -> Dict[str, Any]:
        return core_prod.save_interview_mapping_snapshot(label=body.label)

    @r.get("/core-prod/interview/version-diff")
    def cp_interview_version_diff() -> Dict[str, Any]:
        return core_prod.diff_interview_mapping_versions()

    @r.get("/core-prod/policy/governance-strategy")
    def cp_policy_governance_strategy() -> Dict[str, Any]:
        return core_prod.analyze_governance_strategy()

    @r.post("/core-prod/ledgers/{ledger_id}/validate-and-approve")
    def cp_validate_approve_ledger(ledger_id: str, body: ApproveLedgerBody) -> Dict[str, Any]:
        try:
            res = core_prod.validate_and_approve_ledger(ledger_id, approver=body.approver)
            audit.record("desktop-user", "LEDGER_VALIDATE_APPROVE", ledger_id, res["approval_status"], {"checked": res["checked_rows"]})
            return res
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc))

    @r.get("/core-prod/docs/consistency-gate")
    def cp_docs_consistency_gate() -> Dict[str, Any]:
        return core_prod.run_delivery_consistency_gate()

    # --- v81.0: Speaker-Aware Transcript Parser & Multi-Branch Ledger Portal ---

    @r.post("/core-prod/interview/parse-transcript")
    def cp_parse_transcript(body: TranscriptParseBody) -> Dict[str, Any]:
        res = core_prod.parse_speaker_transcript(body.transcript_text, target_table=body.target_table)
        audit.record("02_metadata_analyst", "PARSE_SPEAKER_TRANSCRIPT", body.target_table, "SUCCESS", {"speakers": res["speaker_count"], "fields": res["extracted_count"]})
        return res

    @r.post("/core-prod/ledgers/{ledger_id}/dispatch-branches")
    def cp_dispatch_branches(ledger_id: str, body: BranchDispatchBody) -> Dict[str, Any]:
        try:
            res = core_prod.dispatch_branch_ledger_tasks(ledger_id, branches=body.branches, deadline=body.deadline)
            audit.record("desktop-user", "DISPATCH_BRANCH_LEDGER", ledger_id, "SUCCESS", {"branches": res["total_branches"]})
            return res
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc))

    @r.get("/core-prod/ledgers/{ledger_id}/branch-status")
    def cp_branch_status(ledger_id: str) -> Dict[str, Any]:
        try:
            return core_prod.get_branch_ledger_status(ledger_id)
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc))

    # --- v82.0: Banking Domain ASR Enhancement, Metadata Post-Correction & Whisper LoRA Kit ---

    @r.get("/core-prod/asr/hotwords")
    def cp_asr_hotwords() -> Dict[str, Any]:
        return asr_opt.generate_metadata_hotwords()

    @r.post("/core-prod/asr/correct")
    def cp_asr_correct(body: AsrCorrectBody) -> Dict[str, Any]:
        res = asr_opt.correct_asr_transcript(body.raw_transcript)
        audit.record("02_metadata_analyst", "ASR_METADATA_CORRECTION", "interview_transcript", "SUCCESS", {"corrections": res["correction_count"]})
        return res

    @r.get("/core-prod/asr/corpus")
    def cp_asr_corpus() -> Dict[str, Any]:
        return asr_opt.list_finetune_corpus()

    @r.get("/core-prod/asr/lora-kit")
    def cp_asr_lora_kit() -> Dict[str, Any]:
        return asr_opt.export_whisper_lora_kit()

    # --- v83.0: Custom ASR Phonetic Rules, Offline LoRA .zip Bundle & E2E ASR->Mapping Pipeline ---

    @r.get("/core-prod/asr/rules")
    def cp_asr_list_rules() -> Dict[str, Any]:
        return asr_opt.list_phonetic_rules()

    @r.post("/core-prod/asr/rules")
    def cp_asr_add_rule(body: AsrCustomRuleBody) -> Dict[str, Any]:
        try:
            res = asr_opt.add_custom_phonetic_rule(body.wrong, body.right, body.reason)
            audit.record("desktop-user", "ADD_ASR_PHONETIC_RULE", f"{body.wrong}->{body.right}", "SUCCESS", {})
            return res
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    @r.get("/core-prod/asr/lora-kit.zip")
    def cp_asr_lora_kit_zip() -> Response:
        payload = asr_opt.export_whisper_lora_kit_zip()
        audit.record("desktop-user", "EXPORT_ASR_LORA_ZIP", "RegPilot_Banking_ASR_LoRA_Kit.zip", "SUCCESS", {})
        return Response(
            content=payload,
            media_type="application/zip",
            headers={"Content-Disposition": 'attachment; filename="RegPilot_Banking_ASR_LoRA_Kit.zip"'},
        )

    @r.post("/core-prod/interview/asr-pipeline")
    def cp_interview_asr_pipeline(body: AsrPipelineBody) -> Dict[str, Any]:
        asr_res = asr_opt.correct_asr_transcript(body.raw_transcript)
        parsed = core_prod.parse_speaker_transcript(asr_res["corrected_transcript"], target_table=body.target_table)
        schema_verify = core_prod.verify_interview_mappings_against_schema(parsed.get("mappings", []))
        audit.record(
            "02_metadata_analyst",
            "ASR_TO_MAPPING_PIPELINE",
            body.target_table,
            "SUCCESS",
            {
                "asr_fixes": asr_res["correction_count"],
                "extracted": parsed["extracted_count"],
                "verified": schema_verify["verified_in_db"],
            },
        )
        return {
            "asr_correction": asr_res,
            "mapping_extraction": parsed,
            "schema_verification": schema_verify,
        }

    # --- v84.0: Subtitle (.srt/.vtt) Upload Pipeline, ASR Rules Export & Branch Reminder/Summary Docx ---

    @r.post("/core-prod/asr/upload-subtitle")
    async def cp_asr_upload_subtitle(
        file: UploadFile = File(...),
        target_table: str = Form("rpt_east5_xdjj"),
    ) -> Dict[str, Any]:
        raw = await file.read()
        asr_res = asr_opt.parse_subtitle_and_correct(file.filename or "meeting.srt", raw)
        parsed = core_prod.parse_speaker_transcript(asr_res["corrected_transcript"], target_table=target_table)
        schema_verify = core_prod.verify_interview_mappings_against_schema(parsed.get("mappings", []))
        audit.record(
            "02_metadata_analyst",
            "UPLOAD_SUBTITLE_ASR_PIPELINE",
            file.filename or "meeting.srt",
            "SUCCESS",
            {"lines": asr_res["subtitle_lines_extracted"], "fixes": asr_res["correction_count"], "fields": parsed["extracted_count"]},
        )
        return {
            "asr_correction": asr_res,
            "mapping_extraction": parsed,
            "schema_verification": schema_verify,
        }

    @r.get("/core-prod/asr/rules/export.json")
    def cp_asr_export_rules() -> Dict[str, Any]:
        return asr_opt.export_phonetic_rules_bundle()

    @r.post("/core-prod/ledgers/{ledger_id}/remind-pending")
    def cp_remind_pending_branches(ledger_id: str) -> Dict[str, Any]:
        try:
            res = core_prod.remind_pending_branches(ledger_id)
            audit.record("desktop-user", "REMIND_PENDING_BRANCHES", ledger_id, "SUCCESS", {"pending": res["pending_count"]})
            return res
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc))

    @r.get("/core-prod/ledgers/{ledger_id}/summary-report.docx")
    def cp_branch_summary_docx(ledger_id: str) -> Response:
        try:
            payload = core_prod.export_branch_ledger_summary_docx(ledger_id)
            audit.record("10_delivery_doc_writer", "EXPORT_BRANCH_LEDGER_SUMMARY", ledger_id, "SUCCESS", {})
            return Response(
                content=payload,
                media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                headers={"Content-Disposition": f'attachment; filename="RegPilot_{ledger_id}_Branch_Summary.docx"'},
            )
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc))

    return r
