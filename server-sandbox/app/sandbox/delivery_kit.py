from __future__ import annotations

import io
import json
import zipfile
from typing import Any, Dict

from app.agents.orchestrator import MasterOrchestrator
from app.core.audit import AuditLedger
from app.core.project_tickets import ProjectTicketManager
from app.sandbox.interview_kit import InterviewKitGenerator
from app.sandbox.office_io import (
    export_detail_diffs_to_xlsx,
    export_mappings_to_xlsx,
    render_markdown_to_docx,
)
from app.sandbox.packet_builder import RegulatoryPacketBuilder
from app.sandbox.reconcile import ReconciliationEngine
from app.sandbox.ssh_deploy import SshDeployEngine
from app.sandbox.warehouse import SandboxWarehouse


class DeliveryKitEngine:
    """Computes real-time Project Delivery Readiness Score (0-100) and builds the One-Click Full Delivery Kit (.zip)."""

    def __init__(
        self,
        warehouse: SandboxWarehouse,
        recon: ReconciliationEngine,
        orchestrator: MasterOrchestrator,
        packet_builder: RegulatoryPacketBuilder,
        interview_gen: InterviewKitGenerator,
        ssh: SshDeployEngine,
        tickets: ProjectTicketManager,
        audit: AuditLedger,
    ) -> None:
        self.wh = warehouse
        self.recon = recon
        self.orch = orchestrator
        self.packets = packet_builder
        self.interviews = interview_gen
        self.ssh = ssh
        self.tickets = tickets
        self.audit = audit

    def compute_readiness(self) -> Dict[str, Any]:
        qa = self.recon.run_quality_tests()
        detail = self.recon.reconcile_detail_tables()
        comp = self.recon.run_compliance_audit()
        xreg = self.recon.run_cross_regime_checks()
        pkt = self.packets.run_packet_preflight()
        tk = self.tickets.list_tickets()

        qa_score = qa["pass_rate_pct"] * 0.25
        detail_score = detail["match_rate_pct"] * 0.20
        xreg_score = (xreg["passed_or_explained"] / max(xreg["total_checks"], 1) * 100.0) * 0.20
        comp_score = max(0.0, 100.0 - comp["high_risk_count"] * 30.0 - (comp["total_findings"] - comp["high_risk_count"]) * 10.0) * 0.20
        ticket_score = tk["closure_rate_pct"] * 0.15

        total_score = round(qa_score + detail_score + xreg_score + comp_score + ticket_score, 1)
        grade = "A (可正式报送)" if total_score >= 90 else ("B (UAT 接近收口)" if total_score >= 75 else "C (存在高危阻断项)")

        return {
            "score": total_score,
            "grade": grade,
            "ready_to_submit": pkt["ready_to_submit"] and comp["high_risk_count"] == 0,
            "dimensions": [
                {"name": "数据质量检核", "score": qa["pass_rate_pct"], "weight": "25%"},
                {"name": "明细对账一致率", "score": detail["match_rate_pct"], "weight": "20%"},
                {"name": "跨制度勾稽核验", "score": round(xreg["passed_or_explained"] / max(xreg["total_checks"], 1) * 100, 1), "weight": "20%"},
                {"name": "监管合规安全度", "score": round(comp_score / 0.20, 1), "weight": "20%"},
                {"name": "缺陷工单闭环率", "score": tk["closure_rate_pct"], "weight": "15%"},
            ],
        }

    def build_full_delivery_kit_zip(self) -> bytes:
        buf = io.BytesIO()
        brd = self.orch.build_delivery_document("BRD")
        mp = self.orch.build_delivery_document("MAPPING")
        test_rep = self.orch.build_delivery_document("TEST_REPORT")
        weekly = self.orch.build_weekly_report()
        interview = self.interviews.generate()
        diff_rep = self.recon.reconcile_detail_tables()
        packet_zip = self.packets.build_submission_zip()
        deploy_scripts = self.ssh.generate_deploy_bundle("PROD-REG-APP-02")
        audit_logs = self.audit.list_logs(limit=200)

        with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("01_业务需求分析说明书_BRD.docx", render_markdown_to_docx(brd["title"], brd["markdown_content"]))
            zf.writestr("02_IT_Mapping映射设计规范.docx", render_markdown_to_docx(mp["title"], mp["markdown_content"]))
            zf.writestr("02_IT_Mapping标准映射表.xlsx", export_mappings_to_xlsx(self.wh.list_mappings()))
            zf.writestr("03_UAT数据测试与合规比对报告.docx", render_markdown_to_docx(test_rep["title"], test_rep["markdown_content"]))
            zf.writestr("03_明细对账差异清单.xlsx", export_detail_diffs_to_xlsx(diff_rep))
            zf.writestr("04_项目实施周报.docx", render_markdown_to_docx(weekly["title"], weekly["markdown_content"]))
            zf.writestr("05_分部门业务调研访谈提纲.docx", render_markdown_to_docx(interview["title"], interview["markdown_content"]))
            zf.writestr("06_标准监管报送报文包_EAST5_1104_金数.zip", packet_zip)
            zf.writestr("07_生产部署脚本_deploy.sh", deploy_scripts["deploy_sh"].encode("utf-8"))
            zf.writestr("07_ansible-playbook.yml", deploy_scripts["ansible_playbook"].encode("utf-8"))
            zf.writestr("08_沙箱操作合规审计账本.json", json.dumps(audit_logs, ensure_ascii=False, indent=2).encode("utf-8"))

        return buf.getvalue()
