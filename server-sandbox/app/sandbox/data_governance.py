from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any, Dict, List

from app.core.state_store import StateStore
from app.sandbox.warehouse import SandboxWarehouse


REGULATORY_FORMULAS: List[Dict[str, Any]] = [
    {"id": "MET-01", "regime": "1104 G04", "name": "不良贷款率 (NPL Ratio)", "formula": "(次级类 + 可疑类 + 损失类贷款) / 各项贷款总额 × 100%", "threshold": "≤ 5.0%"},
    {"id": "MET-02", "regime": "1104 G11", "name": "拨备覆盖率", "formula": "贷款损失准备余额 / 不良贷款余额 × 100%", "threshold": "≥ 150.0%"},
    {"id": "MET-03", "regime": "1104 G11", "name": "贷款拨备率 (拨贷比)", "formula": "贷款损失准备余额 / 各项贷款总额 × 100%", "threshold": "≥ 2.5%"},
    {"id": "MET-04", "regime": "1104 G14", "name": "单一非同业客户大额风险暴露占比", "formula": "单一客户风险暴露 / 一级资本净额 × 100%", "threshold": "≤ 15.0%"},
    {"id": "MET-05", "regime": "1104 G22", "name": "流动性覆盖率 (LCR)", "formula": "合格优质流动性资产 / 未来30天现金净流出 × 100%", "threshold": "≥ 100.0%"},
    {"id": "MET-06", "regime": "1104 / 金数", "name": "普惠小微企业贷款两增口径", "formula": "单户授信总额1000万元以下小微企业贷款 (剔除城投平台关联)", "threshold": "环比波动 ≤ ±5%"},
    {"id": "MET-07", "regime": "EAST 5.0", "name": "EAST 5.0 贷款欠息总额 (QXJE)", "formula": "COALESCE(表内欠息, 0) + COALESCE(表外欠息, 0)", "threshold": "与总账 113201+701101 零差额"},
]


class DataGovernanceEngine:
    """Implements v18-v22 Data Governance & ETL Engineering capabilities:
    - v18: SQL DDL-to-Metadata Importer
    - v19: DuckDB Table Data Profiler
    - v20: Regulatory Metric Formula Catalog
    - v21: JR/T 0197 Financial Data Security PII Classifier
    - v22: Data Quality Score History Tracker
    """

    def __init__(self, warehouse: SandboxWarehouse, state_store: StateStore) -> None:
        self.wh = warehouse
        self.store = state_store

    def parse_ddl(self, ddl_sql: str) -> Dict[str, Any]:
        """v18.0: Reverse-parses CREATE TABLE DDL into structured metadata & Mapping skeleton."""
        m_tbl = re.search(r"CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?([A-Za-z0-9_\.\"`]+)", ddl_sql, re.IGNORECASE)
        table_name = m_tbl.group(1).strip('"`') if m_tbl else "ods_imported_table"
        body_match = re.search(r"\((.*)\)", ddl_sql, re.DOTALL)
        body = body_match.group(1) if body_match else ddl_sql

        # Split column definitions by top-level commas (works for both single-line and multi-line DDL)
        raw_defs: List[str] = []
        buf: List[str] = []
        depth = 0
        in_str = False
        for ch in body:
            if ch == "'":
                in_str = not in_str
                buf.append(ch)
            elif not in_str and ch == "(":
                depth += 1
                buf.append(ch)
            elif not in_str and ch == ")":
                depth = max(0, depth - 1)
                buf.append(ch)
            elif not in_str and depth == 0 and ch == ",":
                raw_defs.append("".join(buf))
                buf = []
            else:
                buf.append(ch)
        if buf:
            raw_defs.append("".join(buf))

        cols: List[Dict[str, Any]] = []
        for raw_item in raw_defs:
            # Strip leading SQL comment lines inside a chunk
            lines = [ln.strip() for ln in raw_item.splitlines() if ln.strip() and not ln.strip().startswith("--")]
            line = " ".join(lines).strip()
            if not line or re.match(r"^(PRIMARY|FOREIGN|KEY|CONSTRAINT|UNIQUE|INDEX)\b", line, re.IGNORECASE):
                continue
            m_col = re.match(r'^["`]?([A-Za-z_][A-Za-z0-9_]*)["`]?\s+([A-Za-z0-9_\(\),\s]+?)(?=\s+(?:NOT\s+NULL|NULL|PRIMARY|DEFAULT|COMMENT|UNIQUE|$))', line, re.IGNORECASE)
            if not m_col:
                m_col = re.match(r'^["`]?([A-Za-z_][A-Za-z0-9_]*)["`]?\s+([A-Za-z0-9_\(\),]+)', line)
            if m_col:
                cname, ctype = m_col.group(1), m_col.group(2).strip()
                m_cmt = re.search(r"COMMENT\s+'([^']*)'|--\s*(.+)$", line, re.IGNORECASE)
                comment = (m_cmt.group(1) or m_cmt.group(2) or "").strip() if m_cmt else ""
                is_pk = bool(re.search(r"\bPRIMARY\s+KEY\b", line, re.IGNORECASE))
                nullable = not bool(re.search(r"\bNOT\s+NULL\b", line, re.IGNORECASE))
                cols.append(
                    {
                        "name": cname,
                        "type": ctype,
                        "pk": is_pk,
                        "nullable": nullable,
                        "comment": comment,
                        "suggested_mapping": f"a.{cname} AS {cname}  -- {comment or '直取'}",
                    }
                )
        return {"table_name": table_name, "column_count": len(cols), "columns": cols}

    def profile_table(self, table_name: str) -> Dict[str, Any]:
        """v19.0: Computes real column-level data profile (null%, distinct count, min/max) on any DuckDB sandbox table."""
        allowed = set(self.wh.get_table_counts().keys()) | {"rpt_1104_g01_hist", "rpt_east5_xdjj_legacy"}
        if table_name not in allowed:
            raise ValueError(f"表 {table_name} 不在沙箱允许剖析清单中: {sorted(allowed)}")

        total = int(self.wh.conn.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0])
        col_meta = self.wh.query_dicts(
            "SELECT column_name, data_type FROM information_schema.columns WHERE table_name = ? ORDER BY ordinal_position",
            [table_name],
        )
        profiles: List[Dict[str, Any]] = []
        for cm in col_meta:
            cn = cm["column_name"]
            stat = self.wh.conn.execute(
                f'SELECT COUNT("{cn}"), COUNT(DISTINCT "{cn}"), MIN(CAST("{cn}" AS VARCHAR)), MAX(CAST("{cn}" AS VARCHAR)) FROM {table_name}'
            ).fetchone()
            non_null = int(stat[0])
            null_cnt = total - non_null
            profiles.append(
                {
                    "column": cn,
                    "type": cm["data_type"],
                    "non_null_count": non_null,
                    "null_count": null_cnt,
                    "null_rate_pct": round(null_cnt / max(total, 1) * 100.0, 1),
                    "distinct_count": int(stat[1]),
                    "min_val": stat[2],
                    "max_val": stat[3],
                }
            )
        return {"table_name": table_name, "total_rows": total, "columns": profiles}

    def list_formulas(self) -> List[Dict[str, Any]]:
        """v20.0: Regulatory Formula & Metric Catalog."""
        return REGULATORY_FORMULAS

    def classify_sensitive_fields(self) -> Dict[str, Any]:
        """v21.0: JR/T 0197 Financial Data Security 5-Level PII Classification Scanner."""
        rows = self.wh.query_dicts(
            "SELECT table_name, column_name, data_type FROM information_schema.columns WHERE table_schema='main' ORDER BY table_name, ordinal_position"
        )
        classified: List[Dict[str, Any]] = []
        level_counts = {1: 0, 2: 0, 3: 0, 4: 0}

        for r in rows:
            col = r["column_name"].lower()
            if any(k in col for k in ("cust_name", "khmc", "cert", "id_no")):
                lvl, mask = 4, "高敏脱敏 (保留首尾各2位，中间****)"
            elif any(k in col for k in ("cust_id", "loan_id", "xdjjh", "jjbh", "contract_id")):
                lvl, mask = 3, "中敏假名化 / 哈希替换"
            elif any(k in col for k in ("bal", "amt", "dkye", "qxje", "int_due", "overdue")):
                lvl, mask = 2, "业务敏感数值 (仅沙箱内聚合不出域)"
            else:
                lvl, mask = 1, "一般业务/码值字段"
            level_counts[lvl] += 1
            if lvl >= 2:
                classified.append(
                    {
                        "table_name": r["table_name"],
                        "column_name": r["column_name"],
                        "data_type": r["data_type"],
                        "jr0197_level": f"C{lvl} 级",
                        "masking_policy": mask,
                    }
                )
        return {
            "standard": "JR/T 0197 金融数据安全分级指南",
            "level_counts": {f"C{k}": v for k, v in level_counts.items()},
            "sensitive_fields_count": len(classified),
            "fields": classified[:60],
        }

    def record_and_list_dq_trend(self, current_pass_rate: float) -> Dict[str, Any]:
        """v22.0: Tracks historical Data Quality pass rate progression."""
        history: List[Dict[str, Any]] = self.store.get_kv("dq_trend_history") or [
            {"label": "第1轮初测", "pass_rate": 42.8},
            {"label": "第2轮映射修复", "pass_rate": 57.1},
            {"label": "第3轮沙箱基线", "pass_rate": 71.4},
        ]
        if not history or abs(history[-1]["pass_rate"] - current_pass_rate) > 0.01:
            ts = datetime.now(timezone.utc).strftime("%H:%M")
            history.append({"label": f"实时 ({ts})", "pass_rate": current_pass_rate})
            history = history[-12:]
            self.store.set_kv("dq_trend_history", history)
        return {"points": history}
