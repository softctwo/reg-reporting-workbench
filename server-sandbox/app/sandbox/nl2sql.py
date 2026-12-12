from __future__ import annotations

import re
from typing import Any, Dict, Optional

from app.core.llm_engine import DualModeLlmEngine
from app.sandbox.sql_console import SqlSandboxConsole


SCHEMA_CONTEXT = """
可用 DuckDB 三层数仓表：
1. ods_core_loan_acct(loan_id, contract_id, cust_id, principal_bal, on_bs_int_due, off_bs_int_due, overdue_days, five_class_code, loan_type, acct_status)
2. ods_cms_contract(contract_id, cust_id, cust_name, cust_scale, src_industry_code, is_inclusive_micro, is_green_credit, is_lgfv_related)
3. ods_gl_balance(subject_code, subject_name, balance_amt)
4. rdm_loan_detail(loan_id, cust_id, cust_name, cust_scale, principal_bal, total_int_due, overdue_days, five_class, industry_code, loan_type, is_inclusive_micro, is_green_credit, is_lgfv_related)
5. rpt_1104_g01(item_code, item_name, amount) & rpt_1104_g01_hist(item_code, item_name, amount)
6. rpt_east5_xdjj(xdjjh, khmc, dkye, qxje, yqts, wjfl, industry_code, dkxz) & rpt_east5_xdjj_legacy(...)
7. rpt_pboc_dkmx(jjbh, khmc, dkye, is_inclusive_micro, is_green_credit, is_lgfv_related)
"""


def _rule_based_nl2sql(question: str) -> Dict[str, str]:
    q = question.strip()
    if any(k in q for k in ("逾期", "90", "不良", "五级分类")):
        return {
            "sql": (
                "SELECT loan_id, cust_name, principal_bal, overdue_days, five_class\n"
                "FROM rdm_loan_detail\n"
                "WHERE overdue_days > 90 AND five_class IN ('正常', '关注')\n"
                "ORDER BY overdue_days DESC;"
            ),
            "explanation": "筛选逾期超过 90 天但五级分类仍停留在“正常/关注”类的高危合规违规贷款明细。",
            "suggested_rule_name": "逾期超90天贷款未下迁不良类检核",
        }
    if any(k in q for k in ("城投", "融资平台", "普惠")) and any(k in q for k in ("城投", "平台", "误", "异常", "剔除")):
        return {
            "sql": (
                "SELECT loan_id, cust_name, cust_scale, principal_bal, is_inclusive_micro, is_lgfv_related\n"
                "FROM rdm_loan_detail\n"
                "WHERE is_inclusive_micro = TRUE AND is_lgfv_related = TRUE;"
            ),
            "explanation": "定位同时被打标为“普惠小微”和“地方融资平台关联”的口径冲突借据。",
            "suggested_rule_name": "普惠小微口径误纳城投关联企业检核",
        }
    if any(k in q for k in ("表外欠息", "欠息")):
        return {
            "sql": (
                "SELECT a.loan_id, c.cust_name, a.on_bs_int_due, a.off_bs_int_due,\n"
                "       a.on_bs_int_due + a.off_bs_int_due AS expected_total_int,\n"
                "       r.total_int_due AS rdm_int_due\n"
                "FROM ods_core_loan_acct a\n"
                "JOIN ods_cms_contract c ON a.contract_id = c.contract_id\n"
                "JOIN rdm_loan_detail r ON a.loan_id = r.loan_id\n"
                "WHERE a.off_bs_int_due > 0;"
            ),
            "explanation": "联查核心账务 ODS 表与 RDM 集市表，核对存在表外欠息的借据在集市层是否漏加。",
            "suggested_rule_name": "核心表外欠息与RDM欠息总额一致性检核",
        }
    if any(k in q for k in ("行业", "空值", "C3985", "NULL")):
        return {
            "sql": (
                "SELECT a.loan_id, c.cust_name, c.src_industry_code AS ods_industry, r.industry_code AS rdm_industry, a.principal_bal\n"
                "FROM ods_core_loan_acct a\n"
                "JOIN ods_cms_contract c ON a.contract_id = c.contract_id\n"
                "JOIN rdm_loan_detail r ON a.loan_id = r.loan_id\n"
                "WHERE r.industry_code IS NULL;"
            ),
            "explanation": "定位 RDM/EAST 5.0 行业分类码落空值的贷款，并对照 ODS 信贷合同源行业码（如 C3985）。",
            "suggested_rule_name": "国民经济行业分类码空值与源码对照检核",
        }
    if any(k in q for k in ("委托", "跨制度", "差额")):
        return {
            "sql": (
                "SELECT loan_type, COUNT(*) AS loan_cnt, ROUND(SUM(principal_bal), 2) AS total_bal\n"
                "FROM rdm_loan_detail\n"
                "GROUP BY loan_type\n"
                "ORDER BY total_bal DESC;"
            ),
            "explanation": "按贷款性质（NORMAL/ENTRUST/WRITEOFF）汇总笔数与余额，用于核对 1104 与 EAST 5.0 委托贷款跨制度差额。",
            "suggested_rule_name": "各业务品种贷款余额分布统计",
        }
    if any(k in q for k in ("规模", "小微", "大中型", "汇总")):
        return {
            "sql": (
                "SELECT cust_scale, COUNT(*) AS loan_cnt, ROUND(SUM(principal_bal), 2) AS total_bal,\n"
                "       SUM(CASE WHEN is_green_credit THEN 1 ELSE 0 END) AS green_cnt\n"
                "FROM rdm_loan_detail\n"
                "WHERE loan_type = 'NORMAL'\n"
                "GROUP BY cust_scale\n"
                "ORDER BY total_bal DESC;"
            ),
            "explanation": "按企业规模（LARGE/MID/SMALL/MICRO）聚合统计表内正常贷款笔数、余额及绿色信贷笔数。",
            "suggested_rule_name": "按企业规模汇总表内贷款余额分布",
        }
    if any(k in q for k in ("绿色", "环保", "新能源")):
        return {
            "sql": (
                "SELECT loan_id, cust_name, cust_scale, industry_code, principal_bal\n"
                "FROM rdm_loan_detail\n"
                "WHERE is_green_credit = TRUE\n"
                "ORDER BY principal_bal DESC;"
            ),
            "explanation": "查询全部绿色信贷借据明细及其企业规模、标准行业分类码与贷款余额。",
            "suggested_rule_name": "绿色信贷明细台账核查",
        }
    return {
        "sql": (
            "SELECT loan_id, cust_name, cust_scale, principal_bal, total_int_due, overdue_days, five_class, industry_code\n"
            "FROM rdm_loan_detail\n"
            "ORDER BY principal_bal DESC\n"
            "LIMIT 10;"
        ),
        "explanation": "按贷款余额降序展示统一监管集市（RDM）前 10 笔重点贷款明细。",
        "suggested_rule_name": "大额贷款重点明细抽样核查",
    }


class Nl2SqlEngine:
    """Translates Chinese banking regulatory questions into safe read-only DuckDB SQL and optionally executes it."""

    def __init__(self, sql_console: SqlSandboxConsole, llm: DualModeLlmEngine) -> None:
        self.console = sql_console
        self.llm = llm

    def ask(self, question: str, execute: bool = True, mask_pii: bool = True) -> Dict[str, Any]:
        plan = _rule_based_nl2sql(question)
        sql = plan["sql"]
        explanation = plan["explanation"]
        engine_used = "builtin_banking_nl2sql"

        if self.llm.mode == "openai_compatible" and self.llm.api_key:
            llm_out = self.llm.synthesize_conclusion(
                system_prompt=(
                    "你是银行监管数仓 DuckDB SQL 专家。仅输出一条合法的只读 SELECT SQL（用 ```sql ... ``` 包裹），"
                    "禁止任何写操作。\n" + SCHEMA_CONTEXT
                ),
                user_goal=question,
                sandbox_observation={},
                fallback_summary="",
            )
            m = re.search(r"```sql\s*(.*?)```", llm_out, re.DOTALL | re.IGNORECASE)
            if m and m.group(1).strip().upper().startswith(("SELECT", "WITH")):
                sql = m.group(1).strip()
                explanation = f"由外部大模型 ({self.llm.model}) 根据三层元数据实时生成的只读探查 SQL。"
                engine_used = f"llm:{self.llm.model}"

        execution: Optional[Dict[str, Any]] = None
        if execute:
            execution = self.console.execute_readonly(sql, mask_pii=mask_pii, limit=50)

        return {
            "question": question,
            "sql": sql,
            "explanation": explanation,
            "suggested_rule_name": plan["suggested_rule_name"],
            "engine": engine_used,
            "execution": execution,
        }
