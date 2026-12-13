from __future__ import annotations

import io
from datetime import datetime
from typing import Any, Dict, List
from docx import Document

from app.core.state_store import StateStore
from app.core.project_tickets import ProjectTicketManager


DEFAULT_UAT_CASES: List[Dict[str, Any]] = [
    {"id": "UAT-01", "category": "口径核对", "title": "1104 G01 各项贷款与总账1301科目余额零差异核对", "owner": "李媛(行方风控)", "status": "PASSED"},
    {"id": "UAT-02", "category": "质量校验", "title": "EAST 5.0 国民经济行业分类码空值自动拦截与归因", "owner": "王强(QA测试)", "status": "PASSED"},
    {"id": "UAT-03", "category": "幂等重跑", "title": "同一会计日期重复跑批不产生重复借据记录", "owner": "张伟(ETL研发)", "status": "PASSED"},
    {"id": "UAT-04", "category": "跨制度勾稽", "title": "EAST 5.0 信贷借据汇总 == 1104 G01_101+205", "owner": "李媛(行方风控)", "status": "PENDING"},
    {"id": "UAT-05", "category": "报文出包", "title": "EAST 5.0 |$| 分隔符防污染及 SHA-256 manifest 验签", "owner": "王强(QA测试)", "status": "PASSED"},
    {"id": "UAT-06", "category": "安全合规", "title": "RBAC 审批隔离：ETL研发无权越权审批生产部署", "owner": "张楠(PMO)", "status": "PASSED"},
    {"id": "UAT-07", "category": "应急回滚", "title": "SSH 生产发布故障注入后 3 分钟内自动回滚至稳定版", "owner": "行方运维", "status": "PASSED"},
    {"id": "UAT-08", "category": "监管互动", "title": "监管校验回执导入后自动建单并关联到责任人", "owner": "张楠(PMO)", "status": "PASSED"},
]

PLAYBOOK_ENTRIES: List[Dict[str, str]] = [
    {"id": "KB-01", "tag": "1104", "title": "1104 G01 与总账 1301 科目不平排查三步法", "solution": "1) 检查贴现/转贴现与垫款是否并入；2) 核对核销贷款表外科目是否误取；3) 核对在途资金切日时点（23:59:59 vs 日终批量）。"},
    {"id": "KB-02", "tag": "EAST5", "title": "EAST 5.0 文本报文出现 |$ | 分隔符错位或换行符污染", "solution": "在 ETL 出口层统一对所有 VARCHAR 字段执行 REPLACE(REPLACE(col, '|', '/'), CHR(10), ' ')，并开启 RegPilot 报文出包前格式质检。"},
    {"id": "KB-03", "tag": "信创SQL", "title": "Oracle 迁移至 GaussDB / 达梦 DM8 常见 SQL 避坑", "solution": "替换 NVL→COALESCE、DECODE→CASE WHEN、SYSDATE→CURRENT_DATE，显式声明 DECIMAL(18,2) 防止隐式精度截断。"},
    {"id": "KB-04", "tag": "金数", "title": "人行金融基础数据 LPR 加点基点报送异常（倒挂预警）", "solution": "确认合同利率表存的是年化百分数还是小数（0.0435 vs 4.35），固定利率贷款需单独标记定价基准类型，勿误套浮动 LPR。"},
    {"id": "KB-05", "tag": "大额暴露", "title": "1104 G14 单一/集团客户大额风险暴露超 15% 红线核查", "solution": "优先排查集团客户合并口径与缓释品（质押存单/国债）扣减逻辑是否已正确计入风险缓释后净暴露。"},
    {"id": "KB-06", "tag": "割接投产", "title": "监管报送新旧系统并行验证与正式割接黄金法则", "solution": "至少连续 2 个月度/季度新旧双轨并行，差异率 < 0.01% 且行方业务部门签署《UAT验收确认单》后方可停旧启新。"},
]

ENV_CONFIG_MATRIX: List[Dict[str, Any]] = [
    {"key": "DB_CHARSET", "dev": "UTF8", "sit": "UTF8", "uat": "UTF8", "prod": "UTF8", "risk": "OK"},
    {"key": "ETL_PARALLEL_WORKERS", "dev": "2", "sit": "4", "uat": "8", "prod": "16", "risk": "OK"},
    {"key": "HITL_ENFORCE_RBAC", "dev": "false", "sit": "true", "uat": "true", "prod": "true", "risk": "OK"},
    {"key": "DEBUG_SQL_LOGGING", "dev": "true", "sit": "true", "uat": "false", "prod": "true", "risk": "HIGH", "note": "生产环境开启 DEBUG SQL 日志存在客户 PII 泄露与磁盘打满风险"},
    {"key": "EAST_DELIMITER_ESCAPE", "dev": "true", "sit": "true", "uat": "true", "prod": "true", "risk": "OK"},
    {"key": "BACKUP_RETENTION_DAYS", "dev": "7", "sit": "14", "uat": "30", "prod": "180", "risk": "OK"},
]


class DeliveryCollabEngine:
    """
    v43.0 ~ v47.0 监管现场实施协同与验收闭环引擎：
    - v43: UAT 用例矩阵与签收率追踪
    - v44: 变更请求 (CR) 影响评估与审批流
    - v45: 银行一线实施避坑知识库检索
    - v46: DEV/SIT/UAT/PROD 多环境配置漂移比对
    - v47: 客户验收签字单与项目结项报告 (.docx)
    """

    def __init__(self, state_store: StateStore, tickets: ProjectTicketManager) -> None:
        self.store = state_store
        self.tickets = tickets

    def list_uat_cases(self) -> Dict[str, Any]:
        """v43.0: 获取 UAT 测试用例与签收通过率。"""
        saved = self.store.get_kv("uat_cases_v43", None)
        cases = saved if isinstance(saved, list) and saved else [dict(c) for c in DEFAULT_UAT_CASES]
        passed = sum(1 for c in cases if c["status"] == "PASSED")
        failed = sum(1 for c in cases if c["status"] == "FAILED")
        return {
            "total": len(cases),
            "passed": passed,
            "failed": failed,
            "pending": len(cases) - passed - failed,
            "pass_rate_pct": round(passed / max(len(cases), 1) * 100.0, 1),
            "cases": cases,
        }

    def update_uat_case(self, case_id: str, status: str) -> Dict[str, Any]:
        data = self.list_uat_cases()
        cases = data["cases"]
        found = False
        for c in cases:
            if c["id"] == case_id:
                c["status"] = status.upper()
                found = True
                break
        if not found:
            raise ValueError(f"未找到 UAT 用例: {case_id}")
        self.store.set_kv("uat_cases_v43", cases)
        return self.list_uat_cases()

    def list_change_requests(self) -> Dict[str, Any]:
        """v44.0: 变更请求 (CR) 列表。"""
        crs = self.store.get_kv("change_requests_v44", None)
        if not isinstance(crs, list):
            crs = [
                {
                    "cr_id": "CR-2026-001",
                    "title": "1104 G4A 新增绿色建筑子口径映射",
                    "requester": "总行绿色金融部",
                    "impact_tables": 3,
                    "est_man_days": 2.5,
                    "risk": "LOW",
                    "status": "APPROVED",
                    "created_at": "2026-12-10",
                }
            ]
            self.store.set_kv("change_requests_v44", crs)
        return {"total": len(crs), "change_requests": crs}

    def create_change_request(self, title: str, requester: str, impact_tables: int = 2) -> Dict[str, Any]:
        crs = self.list_change_requests()["change_requests"]
        est_days = round(max(1.0, impact_tables * 0.8 + 0.5), 1)
        risk = "HIGH" if impact_tables >= 5 else ("MEDIUM" if impact_tables >= 3 else "LOW")
        item = {
            "cr_id": f"CR-2026-{len(crs) + 1:03d}",
            "title": title,
            "requester": requester,
            "impact_tables": impact_tables,
            "est_man_days": est_days,
            "risk": risk,
            "status": "PENDING_REVIEW",
            "created_at": datetime.now().strftime("%Y-%m-%d"),
        }
        crs.insert(0, item)
        self.store.set_kv("change_requests_v44", crs)
        return {"created": item, "total": len(crs)}

    def search_playbook(self, query: str = "") -> Dict[str, Any]:
        """v45.0: 一线实施避坑知识库检索。"""
        q = query.strip().lower()
        items = [
            e
            for e in PLAYBOOK_ENTRIES
            if not q or q in e["title"].lower() or q in e["solution"].lower() or q in e["tag"].lower()
        ]
        return {"query": query, "count": len(items), "entries": items}

    def diff_env_configs(self) -> Dict[str, Any]:
        """v46.0: DEV/SIT/UAT/PROD 多环境配置漂移检查。"""
        high_risks = [r for r in ENV_CONFIG_MATRIX if r["risk"] == "HIGH"]
        return {
            "environments": ["DEV", "SIT", "UAT", "PROD"],
            "total_keys": len(ENV_CONFIG_MATRIX),
            "high_risk_count": len(high_risks),
            "items": ENV_CONFIG_MATRIX,
        }

    def export_closure_docx(self, project_name: str = "2026年Q4 1104/EAST 5.0 监管报送项目") -> bytes:
        """v47.0: 导出《客户 UAT 验收签字单与项目结项报告.docx》。"""
        uat = self.list_uat_cases()
        crs = self.list_change_requests()
        tks_res = self.tickets.list_tickets()
        tks = tks_res.get("tickets", []) if isinstance(tks_res, dict) else tks_res
        open_tks = sum(1 for t in tks if t.get("status") != "CLOSED")

        doc = Document()
        doc.add_heading(f"{project_name} — UAT 验收签字单与结项报告", level=0)
        doc.add_paragraph(f"生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | 平台版本：RegPilot SDD v52.0")

        doc.add_heading("一、项目验收核心指标摘要", level=1)
        doc.add_paragraph(f"• UAT 用例总数：{uat['total']} 条，已通过：{uat['passed']} 条，通过率：{uat['pass_rate_pct']}%")
        doc.add_paragraph(f"• 实施缺陷工单：共 {len(tks)} 条，当前未闭环：{open_tks} 条")
        doc.add_paragraph(f"• 需求变更 (CR) 记录：共 {crs['total']} 项")

        doc.add_heading("二、UAT 核心用例验收清单", level=1)
        for c in uat["cases"]:
            doc.add_paragraph(f"[{c['status']}] {c['id']} ({c['category']}) — {c['title']} | 负责人：{c['owner']}")

        doc.add_heading("三、双方验收签字栏", level=1)
        doc.add_paragraph("甲方（商业银行金融科技部/风控部）代表签字：________________    日期：____年__月__日")
        doc.add_paragraph("乙方（RegPilot 监管项目实施团队）代表签字：________________    日期：____年__月__日")

        buf = io.BytesIO()
        doc.save(buf)
        return buf.getvalue()
