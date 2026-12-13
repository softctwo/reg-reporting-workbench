from __future__ import annotations

from typing import Any, Dict, List, Optional
from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel

from app.core.workspace_context import (
    ACTIVE_PROJECT_ID,
    ACTIVE_ROLE,
    DEFAULT_WORKSPACE_PROJECTS,
    RBAC_POLICY,
)
from app.sandbox.office_io import extract_text_from_upload


class CreateWorkspaceProjectBody(BaseModel):
    project_id: str
    name: str
    bank_type: str = "城商行"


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


def build_core_prod_router(ctx: Dict[str, Any]) -> APIRouter:
    """SDD v85.0: 模块化拆分后的五大核心生产力引擎与金融 ASR 路由组。"""
    r = APIRouter()
    audit = ctx["audit"]
    core_prod = ctx["core_prod"]
    asr_opt = ctx["asr_opt"]
    state_store = ctx["state_store"]

    # --- v87.0 & v88.0: Multi-Project Workspace Isolation & Backend RBAC Context ---

    @r.get("/workspace/context")
    def workspace_context() -> Dict[str, Any]:
        projects = state_store.get_kv("global_workspace_projects", None, scoped=False)
        if not isinstance(projects, list) or not projects:
            projects = list(DEFAULT_WORKSPACE_PROJECTS)
            state_store.set_kv("global_workspace_projects", projects, scoped=False)
        return {
            "active_project_id": ACTIVE_PROJECT_ID.get(),
            "active_role": ACTIVE_ROLE.get(),
            "rbac_policy": RBAC_POLICY,
            "projects": projects,
        }

    @r.post("/workspace/projects")
    def workspace_create_project(body: CreateWorkspaceProjectBody) -> Dict[str, Any]:
        pid = body.project_id.strip().lower().replace(" ", "_")
        if not pid:
            raise HTTPException(status_code=400, detail="project_id 不能为空")
        projects = state_store.get_kv("global_workspace_projects", None, scoped=False)
        if not isinstance(projects, list) or not projects:
            projects = list(DEFAULT_WORKSPACE_PROJECTS)
        projects = [p for p in projects if p["project_id"] != pid]
        entry = {"project_id": pid, "name": body.name.strip() or pid, "bank_type": body.bank_type}
        projects.append(entry)
        state_store.set_kv("global_workspace_projects", projects, scoped=False)
        audit.record(ACTIVE_ROLE.get(), "CREATE_WORKSPACE_PROJECT", pid, "SUCCESS", entry)
        return {"status": "created", "project": entry, "projects": projects}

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
