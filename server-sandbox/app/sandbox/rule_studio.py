from __future__ import annotations

import re
import uuid
from typing import Any, Dict, List

from app.core.state_store import StateStore
from app.sandbox.warehouse import SandboxWarehouse

FORBIDDEN_RULE_SQL = re.compile(
    r"\b(DROP|DELETE|UPDATE|INSERT|ALTER|TRUNCATE|CREATE|REPLACE|ATTACH|COPY)\b",
    re.IGNORECASE,
)

DEFAULT_CUSTOM_RULES: List[Dict[str, Any]] = [
    {
        "rule_id": "CUST-QA-001",
        "regime": "1104 / 人行金数",
        "table": "rdm_loan_detail",
        "rule_name": "普惠小微单户贷款余额不得超 1,000 万元拦截",
        "category": "自定义业务规则",
        "sql": "SELECT loan_id AS key_id, cust_name, principal_bal FROM rdm_loan_detail WHERE is_inclusive_micro AND principal_bal > 10000000",
        "enabled": True,
    },
    {
        "rule_id": "CUST-QA-002",
        "regime": "EAST 5.0",
        "table": "rpt_east5_xdjj",
        "rule_name": "委托贷款总额与总账表外科目 130201 核对",
        "category": "自定义总分规则",
        "sql": (
            "SELECT '130201' AS key_id FROM ("
            "SELECT ABS((SELECT COALESCE(SUM(dkye),0) FROM rpt_east5_xdjj WHERE dkxz='ENTRUST') "
            "- (SELECT balance_amt FROM ods_gl_balance WHERE subject_code='130201')) AS d"
            ") t WHERE d >= 0.01"
        ),
        "enabled": True,
    },
]


class DynamicRuleStudio:
    """SQLite-persisted custom SQL regulatory quality rules executed safely in DuckDB sandbox."""

    def __init__(self, warehouse: SandboxWarehouse, state_store: StateStore) -> None:
        self.wh = warehouse
        self.store = state_store
        self.rules: List[Dict[str, Any]] = self.store.get_kv("custom_qa_rules") or [dict(r) for r in DEFAULT_CUSTOM_RULES]

    def _save(self) -> None:
        self.store.set_kv("custom_qa_rules", self.rules)

    def list_rules(self) -> List[Dict[str, Any]]:
        return self.rules

    def create_rule(
        self,
        rule_name: str,
        regime: str,
        table: str,
        sql: str,
        category: str = "自定义SQL规则",
    ) -> Dict[str, Any]:
        cleaned = sql.strip().rstrip(";")
        if not cleaned or FORBIDDEN_RULE_SQL.search(cleaned):
            raise PermissionError("自定义检核规则仅允许只读 SELECT 查询（返回违规记录行）。")
        if not re.match(r"^(SELECT|WITH)\b", cleaned, re.IGNORECASE):
            raise PermissionError("规则 SQL 必须以 SELECT 或 WITH 开头。")
        # Dry-run validate SQL syntax in DuckDB immediately
        self.wh.query_dicts(cleaned)

        rule = {
            "rule_id": f"CUST-QA-{uuid.uuid4().hex[:4].upper()}",
            "regime": regime.strip() or "EAST 5.0",
            "table": table.strip() or "rdm_loan_detail",
            "rule_name": rule_name.strip(),
            "category": category.strip() or "自定义SQL规则",
            "sql": cleaned,
            "enabled": True,
        }
        self.rules.append(rule)
        self._save()
        return rule

    def toggle_rule(self, rule_id: str, enabled: bool) -> Dict[str, Any]:
        for r in self.rules:
            if r["rule_id"] == rule_id:
                r["enabled"] = enabled
                self._save()
                return r
        raise KeyError(f"规则不存在: {rule_id}")

    def delete_rule(self, rule_id: str) -> None:
        before = len(self.rules)
        self.rules = [r for r in self.rules if r["rule_id"] != rule_id]
        if len(self.rules) == before:
            raise KeyError(f"规则不存在: {rule_id}")
        self._save()

    def evaluate_enabled(self) -> List[Dict[str, Any]]:
        checks: List[Dict[str, Any]] = []
        for r in self.rules:
            if not r.get("enabled", True):
                continue
            try:
                rows = self.wh.query_dicts(r["sql"])
                keys = [str(next(iter(row.values()))) for row in rows[:5]] if rows else []
                checks.append(
                    {
                        "rule_id": r["rule_id"],
                        "regime": r["regime"],
                        "table": r["table"],
                        "rule_name": r["rule_name"],
                        "category": r["category"],
                        "status": "PASS" if len(rows) == 0 else "FAIL",
                        "failed_count": len(rows),
                        "sample_keys": keys,
                        "custom": True,
                        "detail": "自定义规则执行通过" if len(rows) == 0 else f"检出 {len(rows)} 笔违规记录",
                    }
                )
            except Exception as exc:
                checks.append(
                    {
                        "rule_id": r["rule_id"],
                        "regime": r["regime"],
                        "table": r["table"],
                        "rule_name": r["rule_name"],
                        "category": r["category"],
                        "status": "FAIL",
                        "failed_count": 1,
                        "sample_keys": [],
                        "custom": True,
                        "detail": f"规则执行异常: {exc}",
                    }
                )
        return checks
