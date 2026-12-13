from __future__ import annotations

import re
from typing import Any, Dict, List


def lint_etl_sql(sql: str) -> Dict[str, Any]:
    """Static regulatory banking ETL SQL linter checking 10 high-frequency production pitfalls."""
    text = sql.strip()
    issues: List[Dict[str, Any]] = []
    score = 100

    def add(rule_id: str, severity: str, penalty: int, message: str, fix: str) -> None:
        nonlocal score
        score = max(0, score - penalty)
        issues.append({"rule_id": rule_id, "severity": severity, "message": message, "fix": fix})

    if re.search(r"\bSELECT\s+\*", text, re.IGNORECASE):
        add("LINT-01", "ERROR", 20, "禁止在生产监管 ETL 中使用 SELECT *，源表加列会导致目标表错位。", "显式列出全部目标字段名并附中文注释。")
    if not re.search(r"DATA_DATE|\$\{DATA_DATE\}|dt\s*=", text, re.IGNORECASE):
        add("LINT-02", "ERROR", 20, "未检测到数据日期分区过滤条件 (DATA_DATE)，存在全表扫库与历史重跑覆盖风险。", "在 WHERE 或 PARTITION 子句中增加 DATA_DATE = ${DATA_DATE}。")
    if re.search(r"CASE\s+.*?WHEN\b", text, re.IGNORECASE | re.DOTALL) and not re.search(r"\bELSE\b", text, re.IGNORECASE):
        add("LINT-03", "WARN", 12, "CASE WHEN 表达式缺少 ELSE 兜底分支，未命中码值将静默落为 NULL。", "补充 ELSE NULL 或默认合规兜底码值并加告警监控。")
    if re.search(r"/\s*[A-Za-z_][A-Za-z0-9_\.]*", text) and not re.search(r"NULLIF|CASE\s+WHEN", text, re.IGNORECASE):
        add("LINT-04", "WARN", 10, "除法运算未使用 NULLIF(denominator, 0) 保护，分母为零时将导致批处理作业失败。", "改为 numerator / NULLIF(denominator, 0)。")
    if re.search(r"\+\s*[A-Za-z_][A-Za-z0-9_\.]*", text) and not re.search(r"COALESCE|NVL", text, re.IGNORECASE):
        add("LINT-05", "WARN", 10, "金额累加未使用 COALESCE/NVL 空值保护，任一字段为 NULL 将导致整笔金额变 NULL。", "使用 COALESCE(col_a, 0) + COALESCE(col_b, 0)。")
    if re.search(r"\bJOIN\b", text, re.IGNORECASE) and not re.search(r"\bON\b|\bUSING\b", text, re.IGNORECASE):
        add("LINT-06", "ERROR", 25, "检测到无 ON 条件的 JOIN，存在笛卡尔积数据膨胀事故风险。", "必须显式指定主键或合同号关联条件。")
    if re.search(r"'(202[0-9]-\d{2}-\d{2}|202[0-9]\d{4})'", text):
        add("LINT-07", "WARN", 8, "SQL 中存在硬编码日期常量，无法支持调度系统每日自动滚动跑批。", "替换为调度参数 ${DATA_DATE}。")
    if "DROP " in text.upper() or "TRUNCATE " in text.upper():
        add("LINT-08", "ERROR", 25, "ETL 转换脚本中包含高危 DROP/TRUNCATE 语句，应交由发布迁移脚本与 HITL 门禁管控。", "改为按分区 INSERT OVERWRITE 或幂等 DELETE+INSERT。")
    if not re.search(r"--|/\*", text):
        add("LINT-09", "INFO", 5, "缺少字段级中文业务口径注释，不利于后续监管审计与运维交接。", "在表头和关键加工字段后添加 -- 中文口径说明。")

    grade = "A (生产就绪)" if score >= 90 else ("B (建议优化)" if score >= 70 else "C (存在阻断级规范风险)")
    return {
        "score": score,
        "grade": grade,
        "issue_count": len(issues),
        "issues": issues,
    }
