from __future__ import annotations

from pathlib import Path
from typing import Optional
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.agents.orchestrator import MasterOrchestrator
from app.core.workspace_context import ACTIVE_PROJECT_ID, ACTIVE_ROLE, check_rbac_access
from app.agents.workflow_dag import PolicyToDeployDagEngine
from app.api.routes import register_routes
from app.core.audit import AuditLedger
from app.core.auth_jwt import BankingAuthManager
from app.core.backup_ops import BackupAndAuditOps
from app.core.hitl import HitlGateManager
from app.core.job_queue import AsyncJobQueue
from app.core.llm_engine import DualModeLlmEngine
from app.core.project_tickets import ProjectTicketManager
from app.core.spec_loader import SpecRegistry
from app.core.state_store import StateStore
from app.sandbox.code_dictionary import CodeDictionaryExplorer
from app.sandbox.cutover_runbook import CutoverRunbookManager
from app.sandbox.data_governance import DataGovernanceEngine
from app.sandbox.db_connector import ExternalDbConnector
from app.sandbox.delivery_batches import DeliveryBatchManager
from app.sandbox.delivery_kit import DeliveryKitEngine
from app.sandbox.etl_synth import EtlSynthEngine
from app.sandbox.executive_ops import ExecutiveOpsEngine
from app.sandbox.gl_reconciler import GlTrialBalanceReconciler
from app.sandbox.interview_kit import InterviewKitGenerator
from app.sandbox.mapping_catalog import MappingCatalogEngine
from app.sandbox.nl2sql import Nl2SqlEngine
from app.sandbox.operations_suite import OperationsSuiteEngine
from app.sandbox.packet_builder import RegulatoryPacketBuilder
from app.sandbox.reconcile import ReconciliationEngine
from app.sandbox.regulatory_analytics import RegulatoryAnalyticsEngine
from app.sandbox.reporting_calendar import ReportingCalendarManager
from app.sandbox.rule_studio import DynamicRuleStudio
from app.sandbox.sql_console import SqlSandboxConsole
from app.sandbox.ssh_deploy import SshDeployEngine
from app.sandbox.specialized_reg import SpecializedRegEngine
from app.sandbox.etl_engineering import EtlEngineeringEngine
from app.sandbox.delivery_collab import DeliveryCollabEngine
from app.sandbox.smart_patrol import SmartPatrolEngine
from app.sandbox.core_productivity import CoreProductivityEngine
from app.sandbox.asr_optimizer import BankingAsrOptimizer
from app.sandbox.ai_intelligence import AiIntelligenceEngine
from app.sandbox.production_bridge import ProductionBridgeEngine
from app.sandbox.enterprise_governance_v2 import EnterpriseGovernanceV2Engine
from app.sandbox.v3_precheck_engine import PreSubmissionV3Engine
from app.sandbox.warehouse import SandboxWarehouse
from app.sandbox.wbs_planner import WbsPlannerEngine


def create_app(db_path: Optional[Path] = None) -> FastAPI:
    specs_dir = Path(__file__).resolve().parents[2] / "specs"
    specs = SpecRegistry.load(specs_dir)
    audit = AuditLedger(db_path=db_path)
    state_store = StateStore(db_path=db_path)
    hitl = HitlGateManager(audit)
    llm = DualModeLlmEngine()
    warehouse = SandboxWarehouse()
    rule_studio = DynamicRuleStudio(warehouse, state_store)
    etl = EtlSynthEngine(warehouse)
    recon = ReconciliationEngine(warehouse, rule_studio=rule_studio)
    ssh = SshDeployEngine(audit)
    sql_console = SqlSandboxConsole(warehouse, audit)
    mapping_catalog = MappingCatalogEngine(state_store=state_store)
    db_connector = ExternalDbConnector(warehouse)
    packet_builder = RegulatoryPacketBuilder(warehouse)
    project_tickets = ProjectTicketManager(state_store)
    orchestrator = MasterOrchestrator(
        specs=specs,
        warehouse=warehouse,
        etl_engine=etl,
        recon_engine=recon,
        ssh_engine=ssh,
        hitl=hitl,
        audit=audit,
        llm=llm,
        mapping_catalog=mapping_catalog,
        project_tickets=project_tickets,
    )
    dag_engine = PolicyToDeployDagEngine(orchestrator)
    nl2sql = Nl2SqlEngine(sql_console, llm)
    interview_gen = InterviewKitGenerator(warehouse, mapping_catalog)
    wbs_planner = WbsPlannerEngine(mapping_catalog)
    batch_manager = DeliveryBatchManager(state_store, recon)
    code_dict = CodeDictionaryExplorer(mapping_catalog)
    gl_reconciler = GlTrialBalanceReconciler(warehouse)
    calendar_mgr = ReportingCalendarManager(state_store)
    cutover_mgr = CutoverRunbookManager(state_store)
    reg_analytics = RegulatoryAnalyticsEngine(warehouse)
    data_gov = DataGovernanceEngine(warehouse, state_store)
    ops_suite = OperationsSuiteEngine(state_store, project_tickets, recon, packet_builder)
    delivery_kit = DeliveryKitEngine(
        warehouse=warehouse,
        recon=recon,
        orchestrator=orchestrator,
        packet_builder=packet_builder,
        interview_gen=interview_gen,
        ssh=ssh,
        tickets=project_tickets,
        audit=audit,
    )
    exec_ops = ExecutiveOpsEngine(delivery_kit, project_tickets, mapping_catalog, audit)
    specialized_reg = SpecializedRegEngine(warehouse)
    etl_eng = EtlEngineeringEngine(warehouse)
    delivery_collab = DeliveryCollabEngine(state_store, project_tickets)
    smart_patrol = SmartPatrolEngine(warehouse, specs, reg_analytics, specialized_reg, delivery_collab, audit)
    core_prod = CoreProductivityEngine(warehouse, state_store, project_tickets)
    asr_opt = BankingAsrOptimizer(warehouse, state_store)
    ai_intelligence = AiIntelligenceEngine(llm, asr_opt, core_prod, delivery_collab, state_store)
    prod_bridge = ProductionBridgeEngine(warehouse, state_store, core_prod)
    auth_mgr = BankingAuthManager(state_store=state_store)
    job_queue = AsyncJobQueue(max_workers=4)
    backup_ops = BackupAndAuditOps(state_store, audit)
    enterprise_v2 = EnterpriseGovernanceV2Engine(warehouse, state_store, audit, job_queue)
    precheck_v3 = PreSubmissionV3Engine(warehouse, state_store)

    audit.record(
        actor="system",
        action="SANDBOX_BOOT",
        target="DuckDB 3-Layer & 13-Agent Registry",
        status="READY",
        detail={"agents": len(specs.list_agents())},
    )

    app = FastAPI(
        title="RegPilot Server Sandbox API",
        version="1.0.0",
        description="监管报送项目实施工作台 — 服务端安全沙箱与 13-Agent SDD 编排引擎",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def workspace_and_rbac_middleware(request: Request, call_next):
        project_id = (request.headers.get("X-RegPilot-Project-Id") or "default").strip() or "default"
        role = (request.headers.get("X-RegPilot-Role") or "PMO").strip().upper() or "PMO"
        auth_header = request.headers.get("Authorization") or ""
        if auth_header.lower().startswith("bearer "):
            raw_token = auth_header[7:].strip()
            try:
                claims = auth_mgr.verify_jwt(raw_token)
                role = str(claims.get("role", "PMO")).upper()
            except ValueError as exc:
                audit.record("anonymous", "JWT_INVALID", request.url.path, "UNAUTHORIZED", {"error": str(exc)})
                return JSONResponse(status_code=401, content={"detail": f"认证失败：{exc}"})

        denied_reason = check_rbac_access(role, request.method, request.url.path)
        if denied_reason:
            audit.record(role, "RBAC_DENIED", request.url.path, "FORBIDDEN", {"project_id": project_id, "reason": denied_reason})
            return JSONResponse(status_code=403, content={"detail": denied_reason, "role": role, "project_id": project_id})

        tok_proj = ACTIVE_PROJECT_ID.set(project_id)
        tok_role = ACTIVE_ROLE.set(role)
        try:
            response = await call_next(request)
            response.headers["X-RegPilot-Active-Project"] = project_id
            response.headers["X-RegPilot-Active-Role"] = role
            return response
        finally:
            ACTIVE_PROJECT_ID.reset(tok_proj)
            ACTIVE_ROLE.reset(tok_role)

    app.include_router(
        register_routes(
            {
                "state_store": state_store,
                "specs": specs,
                "warehouse": warehouse,
                "etl": etl,
                "recon": recon,
                "ssh": ssh,
                "hitl": hitl,
                "audit": audit,
                "llm": llm,
                "orchestrator": orchestrator,
                "sql_console": sql_console,
                "dag_engine": dag_engine,
                "mapping_catalog": mapping_catalog,
                "db_connector": db_connector,
                "packet_builder": packet_builder,
                "project_tickets": project_tickets,
                "rule_studio": rule_studio,
                "nl2sql": nl2sql,
                "interview_gen": interview_gen,
                "delivery_kit": delivery_kit,
                "wbs_planner": wbs_planner,
                "batch_manager": batch_manager,
                "code_dict": code_dict,
                "gl_reconciler": gl_reconciler,
                "calendar_mgr": calendar_mgr,
                "cutover_mgr": cutover_mgr,
                "reg_analytics": reg_analytics,
                "data_gov": data_gov,
                "ops_suite": ops_suite,
                "exec_ops": exec_ops,
                "specialized_reg": specialized_reg,
                "etl_eng": etl_eng,
                "delivery_collab": delivery_collab,
                "smart_patrol": smart_patrol,
                "core_prod": core_prod,
                "asr_opt": asr_opt,
                "ai_intelligence": ai_intelligence,
                "prod_bridge": prod_bridge,
                "auth_mgr": auth_mgr,
                "job_queue": job_queue,
                "backup_ops": backup_ops,
                "enterprise_v2": enterprise_v2,
                "precheck_v3": precheck_v3,
            }
        )
    )
    return app


_default_db = Path(__file__).resolve().parents[1] / ".regpilot_state.db"
app = create_app(db_path=_default_db)
