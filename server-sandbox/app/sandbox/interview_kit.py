from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.sandbox.mapping_catalog import MappingCatalogEngine
from app.sandbox.warehouse import SandboxWarehouse


DEPT_ROUTING = [
    ("公司金融部 / 普惠金融部", ("对公", "公司", "普惠", "小微", "涉农", "精准帮扶", "供应链", "项目贷款", "银团", "城投", "融资平台")),
    ("风险管理部 / 信贷管理部", ("贷款", "信贷", "担保", "抵质押", "不良", "逾期", "五级分类", "重组", "授信", "风控", "暴露")),
    ("计划财务部 / 总账会计部", ("总账", "科目", "余额", "FTP", "损益", "财务", "G51", "资本", "资产负债", "业务状况")),
    ("资金与金融市场部", ("债券", "回购", "衍生", "CVA", "同业", "理财", "基金", "交易对手", "外汇", "票据")),
    ("个人金融部 / 信用卡中心", ("个人", "信用卡", "借记卡", "存款", "零售", "互联网贷款", "互联网存款")),
    ("信息科技部 / 数据仓库团队", ("机构", "员工", "字典", "码表", "交易信息", "内部分户", "账户", "关系人", "股东")),
]


def _classify_department(table_name: str) -> str:
    for dept, keywords in DEPT_ROUTING:
        if any(k in table_name for k in keywords):
            return dept
    return "业务牵头部门 / 信息科技部"


class InterviewKitGenerator:
    """Generates department-grouped bank business interview checklists from real unmapped IT-Mapping gaps."""

    def __init__(self, warehouse: SandboxWarehouse, catalog: MappingCatalogEngine) -> None:
        self.wh = warehouse
        self.catalog = catalog

    def generate(self) -> Dict[str, Any]:
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        dept_groups: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        source_mode = "enterprise_catalog" if self.catalog.mounted_dir else "sandbox_builtin"

        if self.catalog.mounted_dir:
            for tname, t in self.catalog.tables.items():
                if t["unmapped_count"] <= 0:
                    continue
                dept = _classify_department(tname)
                missing_fields = [f for f in t["fields"] if not f["is_mapped"]]
                dept_groups[dept].append(
                    {
                        "table_name": tname,
                        "unmapped_count": t["unmapped_count"],
                        "total_fields": t["field_count"],
                        "coverage_pct": t["coverage_pct"],
                        "regimes": t["regimes"],
                        "sample_fields": [
                            f"{f['field_name']}({f['cn_name']})" for f in missing_fields[:6]
                        ],
                        "interview_questions": [
                            f"请确认《{tname}》中 {len(missing_fields)} 个待映射字段（如 {', '.join(f['cn_name'] or f['field_name'] for f in missing_fields[:3])}）对应的行内业务系统及取数口径；",
                            f"涉及监管制度（{', '.join(t['regimes'][:4]) or '通用RDM'}）的过滤条件与历史存量数据补录方案如何界定？",
                        ],
                    }
                )
        else:
            # Built-in sandbox high-priority business interview topics
            dept_groups["风险管理部 / 信贷管理部"].append(
                {
                    "table_name": "rdm_loan_detail / rpt_east5_xdjj",
                    "unmapped_count": 1,
                    "total_fields": 12,
                    "coverage_pct": 91.7,
                    "regimes": ["EAST 5.0", "1104"],
                    "sample_fields": ["five_class(五级分类下迁规则)", "overdue_days(逾期天数认定)"],
                    "interview_questions": [
                        "借据 LN20260014（盛通实业，1,850 万元）已逾期 112 天但核心系统仍为“关注”类，请确认核心下迁时点与手工调整审批流程。",
                        "已核销借据（如 LN20260020）在 EAST 5.0 与人行金融基础数据中的报送范围是否需要剔除？",
                    ],
                }
            )
            dept_groups["公司金融部 / 普惠金融部"].append(
                {
                    "table_name": "rpt_1104_g01 / rpt_pboc_dkmx",
                    "unmapped_count": 2,
                    "total_fields": 10,
                    "coverage_pct": 80.0,
                    "regimes": ["1104", "人行金数"],
                    "sample_fields": ["is_inclusive_micro(普惠小微标识)", "industry_code(C3985新国标行业码)"],
                    "interview_questions": [
                        "请确认新区城投基础设施子公司（LN20260018，480 万元）是否应从普惠型小微企业贷款统计口径中剔除（剔除后环比波动回落至 ±5% 内）。",
                        "新能源储能制造国标新码 C3985 是否已同步至信贷管理系统全量存量合同？",
                    ],
                }
            )
            dept_groups["计划财务部 / 总账会计部"].append(
                {
                    "table_name": "ods_core_loan_acct / ods_gl_balance",
                    "unmapped_count": 1,
                    "total_fields": 8,
                    "coverage_pct": 87.5,
                    "regimes": ["1104", "EAST 5.0"],
                    "sample_fields": ["off_bs_int_due(表外欠息)", "130201(委托贷款表外科目)"],
                    "interview_questions": [
                        "请确认 EAST 5.0 欠息金额（QXJE）按表内欠息 + 表外欠息合并报送的口径与财务总账勾稽规则。",
                        "1,200 万元委托贷款（LN20260015）在 1104 表内各项贷款与 EAST 5.0 借据台账间的跨制度差额说明模板是否定稿？",
                    ],
                }
            )

        sections = []
        md_lines = [
            "# 银行监管报送项目 — 分部门业务调研访谈提纲与缺口确认表",
            f"- **生成日期**：{ts}",
            f"- **数据来源**：{'企业级挂载 IT-Mapping 资产库（实测缺口自动聚类）' if source_mode == 'enterprise_catalog' else 'RegPilot 监管沙箱核心缺陷与口径缺口'}",
            f"- **涉及行方部门**：{len(dept_groups)} 个业务与科技部门",
            "",
        ]

        for dept, items in dept_groups.items():
            items.sort(key=lambda x: -x["unmapped_count"])
            top_items = items[:8]
            sections.append(
                {
                    "department": dept,
                    "table_count": len(items),
                    "total_unmapped_fields": sum(x["unmapped_count"] for x in items),
                    "tables": top_items,
                }
            )
            md_lines.append(f"## {dept}（涉及 {len(items)} 张表，共 {sum(x['unmapped_count'] for x in items)} 个待确认字段）")
            md_lines.append("| 涉及RDM表 | 待确认字段数 | 覆盖率 | 典型缺口字段样例 |")
            md_lines.append("| :--- | :-: | :-: | :--- |")
            for it in top_items:
                md_lines.append(
                    f"| {it['table_name']} | {it['unmapped_count']}/{it['total_fields']} | {it['coverage_pct']}% | {', '.join(it['sample_fields'][:4])} |"
                )
            md_lines.append("")
            for q in top_items[0]["interview_questions"]:
                md_lines.append(f"- **重点访谈问题**：{q}")
            md_lines.append("")

        return {
            "title": "银行分部门业务调研访谈提纲与缺口确认表",
            "source_mode": source_mode,
            "department_count": len(sections),
            "sections": sections,
            "markdown_content": "\n".join(md_lines),
        }
