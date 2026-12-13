from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List

from app.core.audit import AuditLedger
from app.core.project_tickets import ProjectTicketManager
from app.sandbox.delivery_kit import DeliveryKitEngine
from app.sandbox.mapping_catalog import MappingCatalogEngine


class ExecutiveOpsEngine:
    """Implements v28-v29 Executive PMO Steering Deck & Team Velocity Analytics."""

    def __init__(
        self,
        delivery_kit: DeliveryKitEngine,
        tickets: ProjectTicketManager,
        catalog: MappingCatalogEngine,
        audit: AuditLedger,
    ) -> None:
        self.delivery_kit = delivery_kit
        self.tickets = tickets
        self.catalog = catalog
        self.audit = audit

    def build_steering_deck(self) -> Dict[str, Any]:
        """v28.0: Generates an 8-slide executive presentation outline for bank leadership."""
        rd = self.delivery_kit.compute_readiness()
        tk = self.tickets.list_tickets()
        cs = self.catalog.get_summary()
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%d")

        slides = [
            {"page": 1, "title": "封面：某城商行 2026年Q4 统一监管报送升级项目阶段汇报", "bullets": [f"汇报日期：{ts}", "汇报人：项目实施团队 (PMO)", f"当前综合交付就绪度：{rd['score']} 分 ({rd['grade']})"]},
            {"page": 2, "title": "项目里程碑与整体进展总览", "bullets": ["已完成金规〔2026〕89号等监管政策全文解读与三层元数据差距分析", f"当前纳管企业级 RDM 表 {cs['total_tables']} 张（如未挂载则按沙箱基线），核心报送模型全面打通", "1104 / EAST 5.0 / 人行金数三套制度实现自动化跨制度勾稽"]},
            {"page": 3, "title": "五维交付健康度雷达与质量趋势", "bullets": [f"{d['name']} ({d['weight']})：{d['score']}%" for d in rd["dimensions"]]},
            {"page": 4, "title": "关键数据缺陷四层血缘归因闭环", "bullets": ["LN20260009 表外欠息漏算 ¥42,500 → IT-MAP-001 补丁已就绪", "LN20260005/0012 国标新码 C3985 空值 → IT-MAP-002 补齐即 100% 闭环", "委托贷款 1,200 万元跨制度差额 → 已自动核验留痕解释"]},
            {"page": 5, "title": "高危监管合规风险与行方协同决策项", "bullets": ["[需风险管理部] LN20260014 逾期 112 天下迁次级类", "[需普惠金融部] LN20260018 城投关联企业剔除普惠小微口径确认"]},
            {"page": 6, "title": "缺陷工单闭环与团队吞吐效能", "bullets": [f"累计登记实施缺陷工单 {tk['total']} 张，已闭环 {tk['closed']} 张（闭环率 {tk['closure_rate_pct']}%）", "全流程操作留痕于 SHA-256 不可篡改审计账本"]},
            {"page": 7, "title": "生产割接演练与 SSH 自动化发布方案", "bullets": ["已完成 UAT/准生产节点资源预检、故障注入演练与一键回滚验证 (RTO < 5min)", "严格执行 RBAC + HITL 科技部审批门禁"]},
            {"page": 8, "title": "下阶段工作计划与验收倒计时", "bullets": ["完成全部高危缺陷复测并签署批次验收清单", "一键导出 8 合 1 交付大礼包与标准报送报文包完成正式报送"]},
        ]
        md = "\n\n---\n\n".join(
            f"## Slide {s['page']}: {s['title']}\n" + "\n".join(f"- {b}" for b in s["bullets"])
            for s in slides
        )
        return {"title": "监管报送项目高层汇报 PPT 大纲 (8页)", "slides": slides, "markdown_content": md}

    def compute_team_velocity(self) -> Dict[str, Any]:
        """v29.0: Computes team delivery velocity & throughput from audit ledger & ticket board."""
        logs = self.audit.list_logs(limit=200)
        tk = self.tickets.list_tickets()
        actor_counts: Dict[str, int] = {}
        for lg in logs:
            actor = lg["actor"]
            actor_counts[actor] = actor_counts.get(actor, 0) + 1
        top_contributors = [
            {"actor": k, "actions": v}
            for k, v in sorted(actor_counts.items(), key=lambda x: -x[1])[:8]
        ]
        return {
            "total_audited_actions": len(logs),
            "ticket_closure_rate_pct": tk["closure_rate_pct"],
            "tickets_total": tk["total"],
            "tickets_closed": tk["closed"],
            "top_contributors": top_contributors,
        }
