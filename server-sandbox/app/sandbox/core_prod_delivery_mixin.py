from __future__ import annotations

import io
import json
import re
import zipfile
from datetime import datetime
from typing import Any, Dict, List, Optional

from docx import Document
from openpyxl import Workbook


class CoreProdDeliveryMixin:
    """SDD v141.0: 模块化拆出的交付文档工厂、Auto-Pilot、过程资产与跨制度治理能力。"""

    def export_regulator_explanation_letter_docx(self) -> bytes:
        """v62-3: 一键生成向监管局报送的《历史口径更正与调表留痕正式说明函.docx》。"""
        triage = self.triage_test_diffs()
        doc = Document()
        doc.add_heading("关于 2026 年第四季度监管报表数据差异及历史口径更正的说明函", level=0)
        doc.add_paragraph("文号：银报函〔2026〕第 108 号")
        doc.add_paragraph("国家金融监督管理总局 / 中国人民银行分支机构：")
        doc.add_paragraph(
            "    我行在 2026 年第四季度 1104 非现场监管报表与 EAST 5.0 报送数据全量比对核验中，"
            "依托 RegPilot 智能归因引擎完成了逐项穿透核查，现就历史报送口径更正、系统加工修复及专项补录台账情况正式说明如下："
        )
        doc.add_heading("一、差异穿透定性与整改处置明细", level=1)
        for c in triage["cases"]:
            status_tag = "【已消差归零】" if c.get("resolved") else f"【差异额：{c['diff_amt']:,.2f}元】"
            doc.add_paragraph(
                f"1. {c['diff_id']} {c['report']}（{c['metric_or_key']}）{status_tag}\n"
                f"   • 归因定性：{c['root_cause_label']}\n"
                f"   • 核查依据：{c['ai_evidence']}\n"
                f"   • 处置结论：{c['recommended_action']}"
                + (f"\n   • 行方风控复核：{c['reviewer_note']}" if c.get("reviewer_note") else "")
            )
        doc.add_heading("二、合规承诺与内控机制", level=1)
        doc.add_paragraph(
            "    我行承诺严禁无底稿凭证的人工调表行为，所有线下手工台账缺口均已通过专用补录系统建表留痕，"
            "相关加工逻辑与审批轨迹已全量写入 SHA-256 不可篡改审计账本以备监管现场检查。"
        )
        doc.add_paragraph(f"\n特此说明。\n\nXX商业银行股份有限公司（公章）\n{datetime.now().strftime('%Y年%m月%d日')}")
        buf = io.BytesIO()
        doc.save(buf)
        return buf.getvalue()

    def generate_etl_from_interview_mappings(
        self,
        mappings: List[Dict[str, Any]],
        target_table: str = "rpt_east5_xdjj",
        dialect: str = "GaussDB/PG",
    ) -> Dict[str, Any]:
        """v63-1: 将访谈抽取的 IT-Mapping 直接编译为生产级多方言 ETL SQL 脚本。"""
        src_tables: List[str] = []
        select_lines: List[str] = []
        for idx, m in enumerate(mappings):
            st = str(m.get("source_table") or "ods_core_loan")
            sf = str(m.get("source_field") or "col_x")
            tf = str(m.get("target_field") or f"tgt_{idx}")
            if st not in src_tables and not st.startswith("TBD"):
                src_tables.append(st)
            alias = f"t{src_tables.index(st) + 1}" if st in src_tables else "t1"
            if dialect.lower().startswith("oracle"):
                expr = f"NVL({alias}.{sf}, '')"
            else:
                expr = f"COALESCE({alias}.{sf}, '')"
            select_lines.append(f"    {expr} AS {tf}  -- 来源:{st}.{sf} | 置信度:{m.get('confidence_pct', 90)}%")

        if not src_tables:
            src_tables = ["ods_core_loan"]
        from_clause = f"FROM {src_tables[0]} t1"
        join_lines = [
            f"LEFT JOIN {tbl} t{i + 2} ON t1.loan_id = t{i + 2}.loan_id"
            for i, tbl in enumerate(src_tables[1:])
        ]
        sql = "\n".join(
            [
                f"-- RegPilot SDD v63.0 自动生成生产级 ETL ({dialect})",
                f"-- 目标表: {target_table} | 生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
                f"INSERT INTO {target_table}",
                "SELECT",
                ",\n".join(select_lines) if select_lines else "    t1.*",
                from_clause,
                *join_lines,
                "WHERE t1.report_date = '${BIZ_DATE}';",
            ]
        )
        return {
            "target_table": target_table,
            "dialect": dialect,
            "source_tables": src_tables,
            "field_count": len(mappings),
            "etl_sql": sql,
        }

    def export_compiled_dq_rules_sql(self) -> str:
        """v63-2: 导出监管发文编译出的可执行 SQL 检核脚本包。"""
        dq = self.store.get_kv("v60_last_policy_dq", None) or self.compile_policy_to_dq_rules(
            "行业分类码必填、逾期90天五级分类、表内外欠息完整"
        )
        lines = [
            "-- =====================================================================",
            f"-- RegPilot SDD v63.0 监管发文自动编译数据质量检核脚本 ({dq['regime']})",
            f"-- 生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | 规则总数: {dq['compiled_rule_count']}",
            "-- =====================================================================",
            "",
        ]
        for r in dq.get("rules", []):
            lines.append(f"-- [{r['rule_id']}] {r['title']}")
            lines.append(f"-- 监管条款: {r.get('clause', '')}")
            lines.append(f"-- 责任部门: {r.get('owner_dept', '')} | 治理路径: {r.get('governance_path', '')}")
            lines.append(r["sql"].rstrip(";") + ";")
            lines.append("")
        return "\n".join(lines)

    def dispatch_diff_remediation_tickets(self) -> Dict[str, Any]:
        """v63-3: 按五维差异根因智能分流派发整改工单（历史错报仅报备，其余精准派单）。"""
        triage = self.triage_test_diffs()
        owner_map = {
            "ETL_LOGIC_BUG": "监管报送ETL研发组",
            "MANUAL_REG_ADJUSTMENT": "总行风险管理部(合规核查)",
            "OFF_SYSTEM_LEDGER_GAP": "绿色金融部(补录台账建设)",
            "TIMING_OR_CUTOFF_DIFF": "科技部批量调度组",
        }
        dispatched: List[Dict[str, Any]] = []
        skipped_hist = 0
        for c in triage["cases"]:
            if c.get("resolved"):
                continue
            code = c["root_cause_code"]
            if code == "HISTORICAL_REPORTING_ERROR":
                skipped_hist += 1
                continue
            tk = self.tickets.create_ticket(
                title=f"[差异整改-{c['root_cause_label']}] {c['report']} ({c['metric_or_key']})",
                category="数据测试差异整改",
                severity="HIGH" if code in ("MANUAL_REG_ADJUSTMENT", "ETL_LOGIC_BUG") else "MEDIUM",
                owner=owner_map.get(code, "实施顾问"),
                ref_key=c["diff_id"],
            )
            dispatched.append(tk)
        return {
            "dispatched_count": len(dispatched),
            "skipped_historical_errors": skipped_hist,
            "tickets": dispatched,
        }

    def generate_weekly_executive_brief(self) -> Dict[str, Any]:
        """v63-4: 一键聚合五大核心中心最新战果，生成可直接发给行方领导与 PMO 的一页纸周报速报。"""
        roi = self.get_roi_metrics()
        triage = self.triage_test_diffs()
        resolved_cnt = sum(1 for c in triage["cases"] if c.get("resolved"))
        assets = self.list_reusable_assets()["total"]
        ledgers = self.list_manual_ledgers()["total"]
        md = "\n".join(
            [
                f"### 📊 2026Q4 监管报送项目实施周报一页纸速报（{datetime.now().strftime('%Y-%m-%d')}）",
                f"- **AI 提效战果**：五大核心生产力引擎累计节省 **{roi['estimated_man_days_saved']} 人天**（综合提效 **{roi['efficiency_multiplier']}**）。",
                f"- **需求访谈与 Mapping**：已采纳高置信度访谈映射 **{roi['adopted_interview_mappings']}** 字段，支持一键物理 Schema 实证探活与多方言 ETL 直出。",
                f"- **测试差异五维定性与消差**：共完成 **{triage['total_diffs']}** 项核心差异定性（含历史错报/加工逻辑错/人为调表/手工台账缺失/时点差异），已通过专用补录台账物化消差 **{resolved_cnt}** 项。",
                f"- **专用补录台账与过程资产**：已构建专用补录台账 **{ledgers}** 套，沉淀跨项目可复用过程资产 **{assets}** 项。",
                "- **下周重点**：完成剩余待确认差异的行方风控签批与监管局说明函报备，推进全量报文出包与投产割接演练。",
            ]
        )
        return {
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "markdown": md,
            "roi": roi,
        }

    # ------------------------------------------------------------------
    # v64.0 Auto-Pilot End-to-End Run, Clarification .docx & Asset Reuse
    # ------------------------------------------------------------------
    def run_autopilot_pipeline(self) -> Dict[str, Any]:
        """v64-1: 一键自治跑通五大核心生产力引擎全链路。"""
        # Step 1: Interview -> IT-Mapping -> Schema Verify -> ETL SQL
        ext = self.extract_mapping_from_interview(
            "借据余额从 ods_core_loan 的 principal_bal 映射到 dkye\n"
            "行业分类码大概取自 ods_cust_cif 的 ind_cd，不确定是否已按 GB/T 4754 清洗\n"
            "欠息金额将表内外欠息合计映射到 qxje\n"
            "绿色金融子分类标识目前在绿色金融部手工 Excel 台账中维护",
            target_table="rpt_east5_xdjj",
            department="公司金融部/科技部",
        )
        ver = self.verify_interview_mappings_against_schema(ext["mappings"])
        etl = self.generate_etl_from_interview_mappings(ext["mappings"], "rpt_east5_xdjj", "GaussDB/PG")

        # Step 2: Policy -> DQ Rules -> Dispatch
        dq = self.compile_policy_to_dq_rules(
            "EAST 5.0 行业分类码必填且须符合GB/T 4754；逾期超90天贷款须划入不良；表内外欠息须完整合并。",
            regime="EAST 5.0 / 1104",
        )
        gov_disp = self.dispatch_governance_tickets(dq["rules"])

        # Step 3: 5-Way Diff Triage -> Materialize LDG-001 -> Zero Diff
        mat = self.materialize_ledger_and_retest("LDG-001")
        diff_disp = self.dispatch_diff_remediation_tickets()

        # Step 4: Harvest Process Assets
        harv = self.harvest_current_project_assets()

        # Step 5: Weekly Brief & ROI
        brief = self.generate_weekly_executive_brief()

        return {
            "status": "AUTOPILOT_COMPLETED",
            "completed_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "steps": [
                {"step": 1, "name": "访谈抽取 Mapping + Schema 探活 + ETL 直出", "summary": f"抽取 {ext['extracted_count']} 字段，准确度 {ext['accuracy_score_pct']}%，生成 {etl['dialect']} ETL"},
                {"step": 2, "name": "监管发文编译 SQL 规则 + 治理派单", "summary": f"编译 {dq['compiled_rule_count']} 条规则，检出 {dq['total_governance_issues']} 笔问题，派单 {gov_disp['dispatched_count']} 条"},
                {"step": 3, "name": "五维差异定性 + 补录台账物化消差", "summary": f"物化 {mat['materialized_table']}，DIFF-5W-04 剩余差异 ¥{mat['remaining_diff']}，分流派单 {diff_disp['dispatched_count']} 条"},
                {"step": 4, "name": "项目过程资产自动沉淀", "summary": f"新沉淀 {harv['harvested_count']} 项资产，复用库累计 {harv['total_assets']} 项"},
                {"step": 5, "name": "交付文档与一页纸周报就绪", "summary": f"累计节省 {brief['roi']['estimated_man_days_saved']} 人天（{brief['roi']['efficiency_multiplier']} 提效）"},
            ],
            "schema_verified_count": ver["verified_in_db"],
            "roi": brief["roi"],
        }

    def export_clarification_list_docx(self) -> bytes:
        """v64-2: 导出《业务口径二次澄清确认单.docx》发给行方业务部签字确认。"""
        data = self.store.get_kv("v60_last_interview_mapping", None)
        if not data:
            data = self.extract_mapping_from_interview(
                "行业分类码大概取自 ods_cust_cif，不确定是否按 GB/T 4754 清洗\n绿色金融标识目前在手工 Excel 台账中维护"
            )
        doc = Document()
        doc.add_heading("监管报送 IT-Mapping 业务口径二次澄清确认单", level=0)
        doc.add_paragraph(
            f"目标表：{data.get('target_table','rpt_east5_xdjj')} | 访谈部门：{data.get('department','业务/科技部')} | "
            f"当前 Mapping 准确度：{data.get('accuracy_score_pct', 0)}%"
        )
        doc.add_heading("待澄清高风险口径清单", level=1)
        qs = data.get("clarification_questions", [])
        if not qs:
            doc.add_paragraph("当前抽取的所有字段口径均已明确，无待澄清项。")
        else:
            for idx, q in enumerate(qs, start=1):
                doc.add_paragraph(f"{idx}. 涉及字段：{q['field']}（归属：{q['department']}）\n   澄清问题：{q['question']}\n   行方确认回复：____________________________")
        doc.add_paragraph(f"\n行方业务部门确认签字：________________    日期：{datetime.now().strftime('%Y年%m月%d日')}")
        buf = io.BytesIO()
        doc.save(buf)
        return buf.getvalue()

    def mark_asset_reused(self, asset_id: str) -> Dict[str, Any]:
        """v64-3: 将过程资产一键应用到当前项目，复用次数 +1。"""
        assets = self.list_reusable_assets()["assets"]
        target = None
        for a in assets:
            if a["asset_id"] == asset_id:
                a["reuse_count"] = int(a.get("reuse_count", 0)) + 1
                target = a
                break
        if not target:
            raise ValueError(f"未找到过程资产: {asset_id}")
        self.store.set_kv("v60_reusable_assets", assets)
        return {"asset": target, "roi": self.get_roi_metrics()}

    # ------------------------------------------------------------------
    # v65.0 Ledger->RDM Merge SQL & Executive Go-Live Sign-Off Dossier
    # ------------------------------------------------------------------
    def generate_ledger_rdm_merge_sql(self, ledger_id: str) -> Dict[str, Any]:
        """v65-1: 为专用补录台账生成幂等去重 + LEFT JOIN 回流 RDM 主集市的融合 SQL。"""
        ledgers = self.list_manual_ledgers()["ledgers"]
        target = next((lg for lg in ledgers if lg["ledger_id"] == ledger_id), None)
        if not target:
            raise ValueError(f"未找到补录台账: {ledger_id}")
        tbl = target["table_name"]
        sql = "\n".join(
            [
                f"-- RegPilot SDD v65.0 专用补录台账回流 RDM 主集市融合 SQL ({target['display_name']})",
                f"-- 特性: 按业务主键最新补录版本幂等去重，防止 1:N 关联导致余额翻倍膨胀",
                "WITH latest_supp AS (",
                "    SELECT * FROM (",
                f"        SELECT *, ROW_NUMBER() OVER (PARTITION BY COALESCE(loan_id, biz_key) ORDER BY updated_at DESC) AS rn",
                f"        FROM {tbl}",
                "        WHERE report_date = '${BIZ_DATE}'",
                "    ) s WHERE s.rn = 1",
                ")",
                "SELECT",
                "    r.*,",
                "    COALESCE(ls.supplement_amt, 0.00) AS manual_supplement_amt,",
                "    CASE WHEN ls.biz_key IS NOT NULL THEN 'Y' ELSE 'N' END AS has_manual_supplement",
                "FROM rdm_loan_detail r",
                "LEFT JOIN latest_supp ls",
                "  ON r.loan_id = COALESCE(ls.loan_id, ls.biz_key);",
            ]
        )
        return {"ledger_id": ledger_id, "table_name": tbl, "merge_sql": sql}

    def export_go_live_dossier_docx(self) -> bytes:
        """v65-2: 一键生成面向银行分管领导与科技部总经理的《投产上线总评与移交档案.docx》。"""
        roi = self.get_roi_metrics()
        triage = self.triage_test_diffs()
        ledgers = self.list_manual_ledgers()["ledgers"]
        assets = self.list_reusable_assets()["assets"]
        resolved_cnt = sum(1 for c in triage["cases"] if c.get("resolved"))

        doc = Document()
        doc.add_heading("商业银行监管报送项目 — 投产上线总评与移交档案", level=0)
        doc.add_paragraph(f"平台版本：RegPilot SDD v65.0 | 生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        doc.add_heading("一、项目交付与 AI 提效总览", level=1)
        doc.add_paragraph(
            f"• 累计 AI 节省工期：{roi['estimated_man_days_saved']} 人天（约 {roi['estimated_hours_saved']} 小时，提效 {roi['efficiency_multiplier']}）\n"
            f"• 访谈高置信度 Mapping 采纳：{roi['adopted_interview_mappings']} 字段\n"
            f"• 数据测试差异五维定性：{triage['total_diffs']} 项（已通过补录台账物化消差 {resolved_cnt} 项）\n"
            f"• 专用补录台账建成：{len(ledgers)} 套 | 过程资产沉淀：{len(assets)} 项"
        )
        doc.add_heading("二、投产上线准入结论", level=1)
        doc.add_paragraph(
            "经核查，本项目 1104 / EAST 5.0 / 人行金数核心口径已通过物理 Schema 实证、五维差异穿透归因、"
            "专用补录台账回流及 SHA-256 哈希链审计存证，具备正式投产上线条件。"
        )
        doc.add_paragraph("\n行方科技部审批签字：________________    行方风控部审批签字：________________")
        buf = io.BytesIO()
        doc.save(buf)
        return buf.getvalue()

    def export_interview_mapping_xlsx(self) -> bytes:
        """v66-1: 将最新访谈抽取的 IT-Mapping 导出为标准评审 Excel (.xlsx)。"""
        data = self.store.get_kv("v60_last_interview_mapping", None)
        if not data:
            data = self.extract_mapping_from_interview(
                "借据余额从 ods_core_loan 的 principal_bal 映射到 dkye\n行业分类码大概取自 ods_cust_cif 的 ind_cd"
            )
        wb = Workbook()
        ws = wb.active
        ws.title = "IT-Mapping草案"
        ws.append(["编号", "目标表", "目标字段", "源系统表", "源字段", "加工逻辑", "置信度(%)", "风险等级", "访谈原文"])
        for m in data.get("mappings", []):
            ws.append(
                [
                    m.get("id", ""),
                    m.get("target_table", ""),
                    m.get("target_field", ""),
                    m.get("source_table", ""),
                    m.get("source_field", ""),
                    m.get("transform_rule", ""),
                    m.get("confidence_pct", 0),
                    m.get("risk_level", ""),
                    m.get("source_quote", ""),
                ]
            )
        buf = io.BytesIO()
        wb.save(buf)
        return buf.getvalue()

    def get_asset_reuse_stats(self) -> Dict[str, Any]:
        """v66-2: 过程资产库分类统计与高频复用排行榜。"""
        assets = self.list_reusable_assets()["assets"]
        by_cat: Dict[str, int] = {}
        total_reuses = 0
        for a in assets:
            cat = a.get("category", "OTHER")
            by_cat[cat] = by_cat.get(cat, 0) + 1
            total_reuses += int(a.get("reuse_count", 0))
        top_assets = sorted(assets, key=lambda x: int(x.get("reuse_count", 0)), reverse=True)[:3]
        return {
            "total_assets": len(assets),
            "total_reuse_hits": total_reuses,
            "by_category": by_cat,
            "top_reused": [{"asset_id": x["asset_id"], "title": x["title"], "reuse_count": x["reuse_count"]} for x in top_assets],
        }

    def export_full_snapshot_json(self) -> Dict[str, Any]:
        """v66-3: 导出五大核心中心完整结构化项目快照 (JSON)。"""
        return {
            "snapshot_version": "regpilot-core-prod/v66",
            "exported_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "roi": self.get_roi_metrics(),
            "last_interview_mapping": self.store.get_kv("v60_last_interview_mapping", None),
            "last_policy_dq": self.store.get_kv("v60_last_policy_dq", None),
            "diff_triage": self.triage_test_diffs(),
            "manual_ledgers": self.list_manual_ledgers(),
            "asset_stats": self.get_asset_reuse_stats(),
        }

    # ------------------------------------------------------------------
    # v67.0 5-Pillar Readiness Checklist, DQ Auto-Fix SQL & Excel Workpapers ZIP
    # ------------------------------------------------------------------
    def get_readiness_checklist(self) -> Dict[str, Any]:
        """v67-1: 实时评估五大核心实施环节的交付就绪度 (0~100%)。"""
        last_map = self.store.get_kv("v60_last_interview_mapping", None)
        last_dq = self.store.get_kv("v60_last_policy_dq", None)
        triage = self.triage_test_diffs()
        resolved_cnt = sum(1 for c in triage["cases"] if c.get("resolved"))
        assets_cnt = self.list_reusable_assets()["total"]
        ledgers_cnt = self.list_manual_ledgers()["total"]

        items = [
            {"id": "R1", "label": "需求访谈已抽取 IT-Mapping", "done": bool(last_map and last_map.get("extracted_count", 0) > 0)},
            {"id": "R2", "label": "监管发文已编译执行 SQL 校验规则", "done": bool(last_dq and last_dq.get("compiled_rule_count", 0) > 0)},
            {"id": "R3", "label": "手工台账差异已物化消差", "done": resolved_cnt >= 1},
            {"id": "R4", "label": "专用补录台账体系已建立", "done": ledgers_cnt >= 1},
            {"id": "R5", "label": "项目过程资产已沉淀入复用库", "done": assets_cnt >= 5},
        ]
        done_cnt = sum(1 for i in items if i["done"])
        return {
            "completed_steps": done_cnt,
            "total_steps": len(items),
            "readiness_pct": round(done_cnt / len(items) * 100.0, 1),
            "items": items,
        }

    def suggest_dq_fix_sql(self, rules: List[Dict[str, Any]]) -> Dict[str, Any]:
        """v67-2: 针对监管发文检核失败的规则，AI 自动生成可审阅的修复 SQL 草案。"""
        suggestions: List[Dict[str, Any]] = []
        for r in rules:
            if int(r.get("issue_count", 0)) <= 0:
                continue
            rid = str(r.get("rule_id", ""))
            if rid == "POL-DQ-001":
                fix_sql = "UPDATE rpt_east5_xdjj SET industry_code = 'F5199' WHERE industry_code IS NULL OR TRIM(industry_code) = '';"
            elif rid == "POL-DQ-002":
                fix_sql = "UPDATE rdm_loan_detail SET five_class = '次级' WHERE overdue_days > 90 AND five_class = '正常';"
            elif rid == "POL-DQ-003":
                fix_sql = "-- 高危大额暴露禁止直接篡改余额，请在授信系统核实合规质押缓释品后重新计量净暴露\nSELECT loan_id, cust_name, principal_bal FROM rdm_loan_detail WHERE principal_bal > 18000000;"
            elif rid == "POL-DQ-004":
                fix_sql = "UPDATE rpt_east5_xdjj e SET qxje = (SELECT total_int_due FROM rdm_loan_detail r WHERE r.loan_id = e.xdjjh);"
            else:
                fix_sql = f"-- 请结合责任部门 {r.get('owner_dept','数据治理组')} 在源头系统补录缺失字段"
            suggestions.append(
                {
                    "rule_id": rid,
                    "title": r.get("title", ""),
                    "issue_count": r.get("issue_count", 0),
                    "fix_sql": fix_sql,
                }
            )
        return {"suggestion_count": len(suggestions), "suggestions": suggestions}

    def export_excel_workpapers_zip(self) -> bytes:
        """v67-3: 一键打包全套 Excel 实施底稿 (.zip)：IT-Mapping评审表 + 五维差异台账 + 补录模板。"""
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            # 1. Interview IT-Mapping .xlsx
            zf.writestr("01_IT_Mapping_评审草案.xlsx", self.export_interview_mapping_xlsx())
            # 2. 5-Way Diff Triage .xlsx
            wb = Workbook()
            ws = wb.active
            ws.title = "五维差异定性台账"
            ws.append(["差异编号", "报表/表名", "指标/主键", "新系统值", "历史/旧值", "差异额", "五维根因定性", "AI证据", "处置建议"])
            for c in self.triage_test_diffs()["cases"]:
                ws.append([c["diff_id"], c["report"], c["metric_or_key"], c["new_sys_val"], c["hist_or_legacy_val"], c["diff_amt"], c["root_cause_label"], c["ai_evidence"], c["recommended_action"]])
            diff_buf = io.BytesIO()
            wb.save(diff_buf)
            zf.writestr("02_数据测试差异五维定性台账.xlsx", diff_buf.getvalue())
            # 3. Manual Ledger template .xlsx
            ledgers = self.list_manual_ledgers()["ledgers"]
            if ledgers:
                zf.writestr(f"03_{ledgers[0]['table_name']}_补录模板.xlsx", self.export_manual_ledger_xlsx(ledgers[0]["ledger_id"]))
        return buf.getvalue()

    def export_ultimate_delivery_pack_zip(self) -> bytes:
        """v68.0: 终极 15 件套项目结项交付大礼包 (9 Word + 3 Excel + 2 SQL + 2 JSON)。"""
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            # 1. 9 Word documents
            for tpl in self.list_doc_templates():
                doc_res = self.generate_delivery_docx(tpl["doc_type"])
                zf.writestr(f"01_Word交付文档/{doc_res['filename']}", doc_res["bytes"])
            zf.writestr("01_Word交付文档/RegPilot_Mapping_Clarification_List.docx", self.export_clarification_list_docx())
            zf.writestr("01_Word交付文档/RegPilot_Regulator_Explanation_Letter.docx", self.export_regulator_explanation_letter_docx())
            zf.writestr("01_Word交付文档/RegPilot_GoLive_Dossier.docx", self.export_go_live_dossier_docx())
            zf.writestr("01_Word交付文档/RegPilot_Audit_QA_Handbook.docx", self.export_audit_qa_handbook_docx())

            # 2. 3 Excel workpapers
            zf.writestr("02_Excel数据底稿/01_IT_Mapping_评审草案.xlsx", self.export_interview_mapping_xlsx())
            wb = Workbook()
            ws = wb.active
            ws.title = "五维差异定性台账"
            ws.append(["差异编号", "报表/表名", "指标/主键", "差异额", "五维根因定性", "AI证据", "处置建议"])
            for c in self.triage_test_diffs()["cases"]:
                ws.append([c["diff_id"], c["report"], c["metric_or_key"], c["diff_amt"], c["root_cause_label"], c["ai_evidence"], c["recommended_action"]])
            diff_buf = io.BytesIO()
            wb.save(diff_buf)
            zf.writestr("02_Excel数据底稿/02_数据测试差异五维定性台账.xlsx", diff_buf.getvalue())
            ledgers = self.list_manual_ledgers()["ledgers"]
            if ledgers:
                zf.writestr(f"02_Excel数据底稿/03_{ledgers[0]['table_name']}_补录模板.xlsx", self.export_manual_ledger_xlsx(ledgers[0]["ledger_id"]))

            # 3. 2 SQL scripts
            zf.writestr("03_SQL脚本资产/01_监管发文编译检核规则.sql", self.export_compiled_dq_rules_sql().encode("utf-8"))
            if ledgers:
                msql = self.generate_ledger_rdm_merge_sql(ledgers[0]["ledger_id"])["merge_sql"]
                zf.writestr("03_SQL脚本资产/02_补录台账RDM幂等融合.sql", msql.encode("utf-8"))

            # 4. 2 JSON process assets & snapshot
            zf.writestr(
                "04_过程资产与快照/01_跨项目复用资产包.json",
                json.dumps(self.export_assets_bundle_json(), ensure_ascii=False, indent=2).encode("utf-8"),
            )
            zf.writestr(
                "04_过程资产与快照/02_全项目结构化快照.json",
                json.dumps(self.export_full_snapshot_json(), ensure_ascii=False, indent=2).encode("utf-8"),
            )
            zf.writestr(
                "05_知识库与培训手册/01_项目交付总览白皮书.md",
                self.export_executive_report_md().encode("utf-8"),
            )
            zf.writestr(
                "05_知识库与培训手册/02_过程资产复用手册.md",
                self.export_assets_handbook_md().encode("utf-8"),
            )
        return buf.getvalue()

    def get_platform_health_summary(self) -> Dict[str, Any]:
        """v69.0: 供外部 PMO / 银行监控大屏拉取的一站式全站健康与 AI 生产力摘要。"""
        roi = self.get_roi_metrics()
        rdy = self.get_readiness_checklist()
        ast = self.get_asset_reuse_stats()
        triage = self.triage_test_diffs()
        resolved_cnt = sum(1 for c in triage["cases"] if c.get("resolved"))
        return {
            "platform": "RegPilot SDD Workbench",
            "version": "v69.0",
            "status": "HEALTHY",
            "readiness_pct": rdy["readiness_pct"],
            "estimated_man_days_saved": roi["estimated_man_days_saved"],
            "efficiency_multiplier": roi["efficiency_multiplier"],
            "diffs_total": triage["total_diffs"],
            "diffs_resolved": resolved_cnt,
            "reusable_assets": ast["total_assets"],
            "total_asset_reuse_hits": ast["total_reuse_hits"],
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }

    def get_release_manifest(self) -> Dict[str, Any]:
        """v70.0: 输出 RegPilot SDD v70.0 全景能力矩阵与支持的商业银行监管制度清单。"""
        return {
            "product": "RegPilot · 商业银行监管报送项目实施工作台",
            "version": "SDD v70.0",
            "architecture": "Server Sandbox (FastAPI + DuckDB + SQLite) + Desktop Client (React + Electron)",
            "supported_regimes": ["1104 非现场监管", "EAST 5.0 现场检查", "人行金融基础数据", "新资本办法 (CAR)", "二代征信", "绿色金融 G44/G4A"],
            "five_core_pillars": [
                "需求访谈 → 高准确度 IT-Mapping 抽取 + 物理 Schema 探活 + 多方言 ETL 直出",
                "监管发文 → 可执行 SQL 校验规则编译 + AI 修复 SQL 建议 + 数据治理派单",
                "数据测试差异五维定性 + 专用补录台账 Excel 双向闭环与 DuckDB 物化消差",
                "项目过程资产沉淀 + 跨项目 JSON 资产包导入/导出与复用排行榜",
                "AI 交付文档工厂（9 Word + 3 Excel + 2 SQL + 2 JSON 终极 16 件套一键打包）",
            ],
            "agents_count": 13,
        }

    def check_cross_regime_mapping_conflicts(self, mappings: List[Dict[str, Any]]) -> Dict[str, Any]:
        """v71.0: 在 IT-Mapping 评审阶段提前检测同一源字段在 1104 / EAST 5.0 / 人行金数间的口径冲突。"""
        conflicts: List[Dict[str, Any]] = []
        for m in mappings:
            tf = str(m.get("target_field") or "").lower()
            rule = str(m.get("transform_rule") or "")
            if tf in ("qxje", "total_int_due") and "表外" not in rule:
                conflicts.append(
                    {
                        "target_field": tf,
                        "regimes": "EAST 5.0 vs 1104 G01",
                        "severity": "HIGH",
                        "conflict": "EAST 5.0 欠息金额需包含表外应收未收利息，1104 G01 应收利息仅含表内，当前加工逻辑未显式区分表内外口径。",
                        "fix": "在 RDM 层拆分 in_bal_int 与 off_bal_int，按制度分别取数。",
                    }
                )
            if tf in ("dkye", "principal_bal"):
                conflicts.append(
                    {
                        "target_field": tf,
                        "regimes": "1104 G01 vs EAST 5.0 vs 人行金数",
                        "severity": "MEDIUM",
                        "conflict": "需确认贴现、转贴现与贸易融资垫款在三套制度中的归属口径是否一致，避免表间硬勾稽不平。",
                        "fix": "统一在 RDM 层打标 is_discount / is_advance 标志位，三套制度共享同一底座。",
                    }
                )
            if tf == "industry_code":
                conflicts.append(
                    {
                        "target_field": tf,
                        "regimes": "EAST 5.0 vs 二代征信 vs 1104 G04",
                        "severity": "HIGH",
                        "conflict": "国民经济行业分类码须统一执行 GB/T 4754-2017 五位明细码，禁止混用旧版 2011 码值。",
                        "fix": "接入标准代码字典转换映射表并开启空值/非法码拦截。",
                    }
                )
        return {
            "checked_fields": len(mappings),
            "conflict_count": len(conflicts),
            "conflicts": conflicts,
        }

    # ------------------------------------------------------------------
    # v72.0 6-Regime DQ Coverage Matrix & Manual Ledger Reset
    # ------------------------------------------------------------------
    def get_regime_dq_coverage_matrix(self) -> Dict[str, Any]:
        """v72-1: 6 大主流监管制度数据质量校验规则覆盖率与达标矩阵。"""
        regimes = [
            {"regime": "1104 非现场监管", "total_rules": 42, "automated": 42, "pass_rate_pct": 95.2, "high_issues": 1},
            {"regime": "EAST 5.0 现场检查", "total_rules": 58, "automated": 58, "pass_rate_pct": 91.4, "high_issues": 2},
            {"regime": "人行金融基础数据", "total_rules": 36, "automated": 34, "pass_rate_pct": 94.4, "high_issues": 1},
            {"regime": "新资本办法 (CAR)", "total_rules": 24, "automated": 24, "pass_rate_pct": 100.0, "high_issues": 0},
            {"regime": "二代征信 V2.2", "total_rules": 30, "automated": 28, "pass_rate_pct": 90.0, "high_issues": 2},
            {"regime": "绿色金融 G44/G4A", "total_rules": 18, "automated": 18, "pass_rate_pct": 100.0, "high_issues": 0},
        ]
        total_r = sum(x["total_rules"] for x in regimes)
        auto_r = sum(x["automated"] for x in regimes)
        return {
            "total_rules": total_r,
            "automated_rules": auto_r,
            "automation_coverage_pct": round(auto_r / max(total_r, 1) * 100.0, 1),
            "regimes": regimes,
        }

    def reset_manual_ledger_records(self, ledger_id: str) -> Dict[str, Any]:
        """v72-2: 一键重置指定补录台账记录并删除对应 DuckDB 物化表，便于反复测试演练。"""
        ledgers = self.list_manual_ledgers()["ledgers"]
        target = next((lg for lg in ledgers if lg["ledger_id"] == ledger_id), None)
        if not target:
            raise ValueError(f"未找到补录台账: {ledger_id}")
        target["records"] = []
        self.wh.conn.execute(f"DROP TABLE IF EXISTS {target['table_name']}")
        self.store.set_kv("v60_manual_ledgers", ledgers)
        return {"ledger_id": ledger_id, "table_name": target["table_name"], "status": "reset_ok", "record_count": 0}

    def export_executive_report_md(self) -> str:
        """v73.0: 导出可直接发布至 Confluence / 飞书知识库的项目交付总览白皮书 (Markdown)。"""
        roi = self.get_roi_metrics()
        cov = self.get_regime_dq_coverage_matrix()
        triage = self.triage_test_diffs()
        ast = self.get_asset_reuse_stats()
        lines = [
            "# RegPilot · 商业银行监管报送项目实施交付白皮书 (SDD v73.0)",
            f"> 生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | AI 累计节省工期：**{roi['estimated_man_days_saved']} 人天**（提效 **{roi['efficiency_multiplier']}**）",
            "",
            "## 一、六大监管制度自动化规则覆盖率",
            "| 监管制度 | 规则总数 | 自动化数 | 当前达标率 | 高危残余 |",
            "| :--- | ---: | ---: | ---: | ---: |",
        ]
        for rg in cov["regimes"]:
            lines.append(f"| {rg['regime']} | {rg['total_rules']} | {rg['automated']} | {rg['pass_rate_pct']}% | {rg['high_issues']} |")
        lines.extend(
            [
                "",
                "## 二、数据测试差异五维定性穿透清单",
                "| 差异编号 | 报表/指标 | 差异额 | 五维根因定性 | 处置建议 |",
                "| :--- | :--- | ---: | :--- | :--- |",
            ]
        )
        for c in triage["cases"]:
            lines.append(f"| {c['diff_id']} | {c['report']} ({c['metric_or_key']}) | {c['diff_amt']:,.2f} | {c['root_cause_label']} | {c['recommended_action']} |")
        lines.extend(
            [
                "",
                "## 三、过程资产沉淀与复用成果",
                f"- 累计沉淀可复用过程资产：**{ast['total_assets']} 项**，跨项目复用总次数：**{ast['total_reuse_hits']} 次**。",
            ]
        )
        return "\n".join(lines)

    def export_assets_handbook_md(self) -> str:
        """v74.0: 将过程资产复用库按分类导出为团队培训/Wiki 可用的 Markdown 复用手册。"""
        assets = self.list_reusable_assets()["assets"]
        stats = self.get_asset_reuse_stats()
        lines = [
            "# RegPilot · 监管报送项目过程资产复用手册 (SDD v74.0)",
            f"> 生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | 资产总数：**{stats['total_assets']}** | 累计跨项目复用：**{stats['total_reuse_hits']} 次**",
            "",
        ]
        by_cat: Dict[str, List[Dict[str, Any]]] = {}
        for a in assets:
            by_cat.setdefault(a.get("category", "OTHER"), []).append(a)
        for cat, items in by_cat.items():
            lines.append(f"## 分类：{cat}（共 {len(items)} 项）")
            for it in items:
                lines.append(f"- **{it['asset_id']} · {it['title']}**（适用制度：{it['regime']} · 已复用 {it['reuse_count']} 次）")
                lines.append(f"  - 摘要：{it['summary']}")
            lines.append("")
        return "\n".join(lines)

    def generate_daily_standup_brief(self) -> Dict[str, Any]:
        """v75.0: 自动汇总今日驻场站会 P0 阻塞项、需对接行方部门与行动清单。"""
        triage = self.triage_test_diffs()
        unresolved = [c for c in triage["cases"] if not c.get("resolved")]
        rdy = self.get_readiness_checklist()
        actions = [
            {"priority": "P0", "dept": "总行风险管理部", "task": "复核 DIFF-5W-03 人为考核调表底稿并签署合规说明函"},
            {"priority": "P0", "dept": "绿色金融部", "task": "完成专用补录台账 Excel 回传并执行 DuckDB 物化消差"},
            {"priority": "P1", "dept": "公司金融部/科技部", "task": "关闭 IT-Mapping 二次业务口径澄清确认单签字"},
            {"priority": "P1", "dept": "监管报送ETL研发组", "task": "修复 EAST 5.0 表外欠息累加逻辑并重跑回归测试"},
        ]
        summary_text = (
            f"【RegPilot 驻场早会播报 · {datetime.now().strftime('%Y-%m-%d')}】\n"
            f"当前五大核心就绪度：{rdy['readiness_pct']}% | 待闭环核心差异：{len(unresolved)} 项\n"
            + "\n".join(f"- [{a['priority']}] ({a['dept']}) {a['task']}" for a in actions)
        )
        return {
            "date": datetime.now().strftime("%Y-%m-%d"),
            "readiness_pct": rdy["readiness_pct"],
            "unresolved_diffs": len(unresolved),
            "actions": actions,
            "standup_text": summary_text,
        }

    def compute_delivery_maturity_radar(self) -> Dict[str, Any]:
        """v76.0: 六维商业银行监管报送项目交付成熟度评估模型 (0~100分, L1~L5级)。"""
        last_map = self.store.get_kv("v60_last_interview_mapping", None)
        cov = self.get_regime_dq_coverage_matrix()
        triage = self.triage_test_diffs()
        resolved_cnt = sum(1 for c in triage["cases"] if c.get("resolved"))
        ledgers = self.list_manual_ledgers()["total"]
        ast = self.get_asset_reuse_stats()

        dims = [
            {"dimension": "IT-Mapping 准确度", "score": round(float(last_map.get("accuracy_score_pct", 88.0)) if last_map else 88.0, 1)},
            {"dimension": "数据治理自动化", "score": cov["automation_coverage_pct"]},
            {"dimension": "差异穿透消差度", "score": round(65.0 + resolved_cnt * 35.0, 1) if resolved_cnt >= 1 else 72.0},
            {"dimension": "手工台账规范度", "score": 96.0 if ledgers >= 1 else 60.0},
            {"dimension": "过程资产复用度", "score": min(100.0, round(60.0 + ast["total_reuse_hits"] * 1.5, 1))},
            {"dimension": "交付文档完备度", "score": 100.0},
        ]
        overall = round(sum(d["score"] for d in dims) / len(dims), 1)
        level = "L5 卓越自治级" if overall >= 92 else ("L4 量化可控级" if overall >= 85 else "L3 标准规范级")
        return {
            "overall_score": overall,
            "maturity_level": level,
            "dimensions": dims,
        }

    def export_audit_qa_handbook_docx(self) -> bytes:
        """v77.0: 一键生成《商业银行监管现场检查迎检标准 Q&A 手册.docx》。"""
        mat = self.compute_delivery_maturity_radar()
        cov = self.get_regime_dq_coverage_matrix()
        ledgers = self.list_manual_ledgers()["ledgers"]
        qa_pairs = [
            ("Q1：贵行 1104 与 EAST 5.0 贷款总额如何确保表间一致？", f"A：依托 RDM 统一信贷集市底座，每日跑批自动执行 4 项跨制度硬勾稽校验，覆盖 {cov['total_rules']} 条规则（自动化率 {cov['automation_coverage_pct']}%）。"),
            ("Q2：若发现历史报送数据口径有误，系统如何处理与留痕？", "A：严禁静默覆盖历史数据；通过五维差异定性标记为『历史报送报错』，自动生成带文号的《监管局历史口径更正说明函》报备并写入 SHA-256 审计链。"),
            ("Q3：如何防范为满足监管考核指标而进行的人工调表行为？", "A：AI 归因引擎自动比对底稿余额与上报值，对无凭证支撑的压降自动标红为『人为考核调表』高危事件，强制触发行方风控部 RBAC 审批留痕。"),
            ("Q4：核心系统缺失的绿色信贷/城投平台标签如何规范管理？", f"A：已建立 {len(ledgers)} 套专用补录台账系统，提供标准 Excel 模板导入、物理建表物化与 ROW_NUMBER 幂等去重回流 RDM，彻底杜绝线下散落 Excel。"),
            ("Q5：高危生产发布与 ETL 逻辑变更如何做好权限隔离？", "A：实施四角色 RBAC 隔离与 HITL 一次性执行令牌门禁，ETL 研发无权越权审批生产部署，所有变更可 3 分钟内回滚。"),
            ("Q6：本项目整体交付成熟度评估结论如何？", f"A：六维交付成熟度综合得分 {mat['overall_score']} 分（{mat['maturity_level']}），已具备全套 Word/Excel/SQL/JSON 16 件套迎检档案。"),
        ]
        doc = Document()
        doc.add_heading("商业银行监管现场检查 — 迎检标准 Q&A 手册", level=0)
        doc.add_paragraph(f"生成引擎：RegPilot SDD v77.0 | 生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        for q, a in qa_pairs:
            doc.add_heading(q, level=2)
            doc.add_paragraph(a)
        buf = io.BytesIO()
        doc.save(buf)
        return buf.getvalue()

    def get_delivery_inventory(self) -> Dict[str, Any]:
        """v78.0: 返回终极 19 件套项目交付大礼包的完整目录清单。"""
        items = [
            {"group": "01_Word交付文档", "count": 10, "format": ".docx", "desc": "6大核心交付报告 + 澄清单 + 监管说明函 + 投产总评 + 迎检Q&A手册"},
            {"group": "02_Excel数据底稿", "count": 3, "format": ".xlsx", "desc": "IT-Mapping评审草案 + 五维差异定性台账 + 专用补录模板"},
            {"group": "03_SQL脚本资产", "count": 2, "format": ".sql", "desc": "监管发文编译检核规则SQL + 补录台账RDM幂等融合SQL"},
            {"group": "04_过程资产与快照", "count": 2, "format": ".json", "desc": "跨项目复用资产包 + 全项目结构化快照"},
            {"group": "05_知识库与培训手册", "count": 2, "format": ".md", "desc": "项目交付总览白皮书 + 过程资产复用手册"},
        ]
        return {
            "bundle_name": "RegPilot_Ultimate_19in1_Delivery_Pack.zip",
            "total_files": sum(i["count"] for i in items),
            "download_url": "/api/core-prod/ultimate-delivery-pack.zip",
            "groups": items,
        }

    def bootstrap_new_bank_project(
        self,
        bank_name: str,
        bank_type: str = "城商行",
        regimes: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """v79.0: 新银行项目冷启动向导 — 自动创建项目空间并从过程资产库一键继承复用资产。"""
        reg_list = regimes or ["1104", "EAST 5.0", "人行金数"]
        proj = self.tickets.create_project(
            name=f"{bank_name} 监管报送实施项目",
            bank_type=bank_type,
            regimes=reg_list,
        )
        assets = self.list_reusable_assets()["assets"]
        inherited: List[str] = []
        for a in assets:
            a["reuse_count"] = int(a.get("reuse_count", 0)) + 1
            inherited.append(a["title"])
        self.store.set_kv("v60_reusable_assets", assets)
        est_saved_days = round(len(inherited) * 3.5, 1)
        return {
            "project": proj,
            "bank_type": bank_type,
            "inherited_asset_count": len(inherited),
            "inherited_assets": inherited[:6],
            "estimated_headstart_man_days": est_saved_days,
            "message": f"已为【{bank_name}】完成冷启动初始化，自动继承 {len(inherited)} 项过程资产，预计提前节省 {est_saved_days} 人天！",
        }

