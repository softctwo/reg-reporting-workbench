from __future__ import annotations

import io
import math
from typing import Any, Dict, List

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

from app.sandbox.mapping_catalog import MappingCatalogEngine


class WbsPlannerEngine:
    """Estimates regulatory reporting project effort (person-days) and generates WBS Gantt schedule."""

    def __init__(self, catalog: MappingCatalogEngine) -> None:
        self.catalog = catalog

    def build_plan(self, team_size: int = 4) -> Dict[str, Any]:
        team = max(1, min(team_size, 20))
        if self.catalog.mounted_dir:
            summary = self.catalog.get_summary()
            table_cnt = summary["total_tables"]
            unmapped_fields = summary["total_fields"] - summary["total_mapped_fields"]
            regime_cnt = max(1, len(summary["regime_matrix"]))
            source_mode = "enterprise_catalog"
        else:
            table_cnt = 25
            unmapped_fields = 180
            regime_cnt = 3
            source_mode = "sandbox_baseline"

        # Realistic banking implementation effort estimation model (person-days)
        p1_days = max(3, round(regime_cnt * 1.5))
        p2_days = max(5, round(unmapped_fields / 65.0 + table_cnt * 0.08))
        p3_days = max(6, round(table_cnt * 0.25))
        p4_days = max(4, round(table_cnt * 0.14))
        p5_days = max(4, round(regime_cnt * 1.8))
        p6_days = max(3, round(regime_cnt * 1.0))

        raw_phases = [
            ("WBS-01", "监管发文解读与元数据差距分析", "业务分析组 (A01/A02)", p1_days, "《业务需求分析说明书(BRD)》"),
            ("WBS-02", "分部门业务调研与缺口 IT-Mapping 定稿", "实施顾问组 (A02/A10)", p2_days, "《分部门访谈提纲》&《IT-Mapping定稿》"),
            ("WBS-03", "多方言生产级 ETL 开发与边界造数验证", "ETL研发组 (A03)", p3_days, "生产级 ETL SQL 包 & 调度 DAG"),
            ("WBS-04", "监管数据质量测试与动态规则回归", "QA测试组 (A04)", p4_days, "《数据质量检核测试报告》"),
            ("WBS-05", "历史/明细并行比对、血缘归因与跨制度核验", "合规比对组 (A05-A09)", p5_days, "《UAT比对归因与合规分析报告》"),
            ("WBS-06", "标准报文终极质检、UAT/生产 SSH 远程发布", "运维交付组 (A12/A13)", p6_days, "EAST/1104标准报送包 & 8合1交付大礼包"),
        ]

        tasks: List[Dict[str, Any]] = []
        cursor_week = 1.0
        total_days = 0
        for code, name, role, days, deliverable in raw_phases:
            total_days += days
            dur_weeks = max(0.5, round(days / (team * 5.0), 1))
            start_w = round(cursor_week, 1)
            end_w = round(cursor_week + dur_weeks, 1)
            tasks.append(
                {
                    "code": code,
                    "name": name,
                    "owner_role": role,
                    "person_days": days,
                    "start_week": start_w,
                    "end_week": end_w,
                    "duration_weeks": dur_weeks,
                    "deliverable": deliverable,
                }
            )
            cursor_week = end_w

        total_weeks = math.ceil(cursor_week - 0.1)
        return {
            "source_mode": source_mode,
            "team_size": team,
            "basis": {
                "table_count": table_cnt,
                "unmapped_fields": unmapped_fields,
                "regime_count": regime_cnt,
            },
            "total_person_days": total_days,
            "estimated_weeks": total_weeks,
            "tasks": tasks,
        }

    def export_wbs_to_xlsx(self, team_size: int = 4) -> bytes:
        plan = self.build_plan(team_size=team_size)
        wb = Workbook()
        ws = wb.active
        ws.title = "WBS项目实施排期计划"
        headers = ["WBS编号", "阶段任务名称", "负责角色/Agent", "预估人天", "开始周", "结束周", "工期(周)", "核心交付物"]
        ws.append(headers)
        hfill = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid")
        hfont = Font(color="FFFFFF", bold=True)
        for i in range(1, len(headers) + 1):
            ws.cell(row=1, column=i).fill = hfill
            ws.cell(row=1, column=i).font = hfont

        for t in plan["tasks"]:
            ws.append([
                t["code"],
                t["name"],
                t["owner_role"],
                t["person_days"],
                f"W{t['start_week']}",
                f"W{t['end_week']}",
                t["duration_weeks"],
                t["deliverable"],
            ])

        ws.append(["合计", f"团队规模 {plan['team_size']} 人", "", plan["total_person_days"], "W1", f"W{plan['estimated_weeks']}", plan["estimated_weeks"], "全套监管项目交付验收"])
        ws.freeze_panes = "A2"
        buf = io.BytesIO()
        wb.save(buf)
        return buf.getvalue()
