from __future__ import annotations

import re
import time
from typing import Any, Dict, List

from app.core.audit import AuditLedger
from app.sandbox.warehouse import SandboxWarehouse

FORBIDDEN_SQL_PATTERN = re.compile(
    r"\b(DROP|DELETE|UPDATE|INSERT|ALTER|TRUNCATE|CREATE|REPLACE|ATTACH|COPY|EXPORT|PRAGMA)\b",
    re.IGNORECASE,
)


def _mask_name(val: Any) -> Any:
    if not isinstance(val, str) or len(val) < 2:
        return val
    if len(val) <= 3:
        return val[0] + "*" * (len(val) - 1)
    return val[:2] + "****" + val[-2:]


class SqlSandboxConsole:
    """Controlled read-only SQL sandbox console with DDL/DML blocking, optional PII masking, and audit logging."""

    def __init__(self, warehouse: SandboxWarehouse, audit: AuditLedger) -> None:
        self.wh = warehouse
        self.audit = audit

    def execute_readonly(
        self,
        sql: str,
        mask_pii: bool = True,
        limit: int = 50,
    ) -> Dict[str, Any]:
        cleaned = sql.strip().rstrip(";")
        if not cleaned:
            raise ValueError("SQL 语句不能为空。")

        if FORBIDDEN_SQL_PATTERN.search(cleaned):
            self.audit.record(
                actor="desktop-sql-console",
                action="SQL_SANDBOX_BLOCKED",
                target=cleaned[:120],
                status="BLOCKED",
                detail={"reason": "Forbidden write/DDL keyword detected"},
            )
            raise PermissionError("沙箱安全拦截：SQL 探查台仅允许执行只读 SELECT / WITH 查询，禁止任何写操作或 DDL。")

        if not re.match(r"^(SELECT|WITH|SHOW|DESCRIBE|SUMMARIZE)\b", cleaned, re.IGNORECASE):
            raise PermissionError("仅允许以 SELECT / WITH / DESCRIBE / SHOW 开头的只读探查查询。")

        t0 = time.perf_counter()
        rows = self.wh.query_dicts(cleaned)
        elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
        truncated = len(rows) > limit
        sliced = rows[:limit]

        if mask_pii:
            masked_rows: List[Dict[str, Any]] = []
            for r in sliced:
                nr = dict(r)
                for col in ("cust_name", "khmc"):
                    if col in nr:
                        nr[col] = _mask_name(nr[col])
                masked_rows.append(nr)
            sliced = masked_rows

        columns = list(sliced[0].keys()) if sliced else []
        self.audit.record(
            actor="desktop-sql-console",
            action="SQL_SANDBOX_QUERY",
            target=cleaned[:120],
            status="SUCCESS",
            detail={"rows": len(rows), "mask_pii": mask_pii, "elapsed_ms": elapsed_ms},
        )
        return {
            "columns": columns,
            "rows": sliced,
            "total_rows": len(rows),
            "truncated": truncated,
            "mask_pii": mask_pii,
            "elapsed_ms": elapsed_ms,
        }
