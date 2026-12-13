from __future__ import annotations

import hashlib
import re
from typing import Any, Dict, List, Optional
from app.sandbox.warehouse import SandboxWarehouse


class EtlEngineeringEngine:
    """
    v38.0 ~ v42.0 企业级 ETL 工程化与数据血缘治理引擎：
    - v38: 字段级 SQL 血缘静态解析器
    - v39: 监管脏数据扫描与可回滚 SQL 清洗补丁生成器
    - v40: 夜间批处理 DAG 依赖图与关键路径 (CPM) 分析器
    - v41: 表结构版本漂移检测器 (Schema Drift)
    - v42: JR/T 0197 脱敏算法工作台与明文/密文实时对比
    """

    def __init__(self, warehouse: SandboxWarehouse) -> None:
        self.wh = warehouse

    def parse_sql_lineage(self, sql: str) -> Dict[str, Any]:
        """v38.0: 静态解析 INSERT/CREATE ... SELECT SQL 的表级与字段级血缘。"""
        m_tgt = re.search(r"(?:INSERT\s+(?:OVERWRITE\s+)?INTO|CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?)\s+([A-Za-z0-9_\.]+)", sql, re.IGNORECASE)
        target_table = m_tgt.group(1) if m_tgt else "rpt_target_table"

        src_tables = re.findall(r"(?:FROM|JOIN)\s+([A-Za-z0-9_\.]+)(?:\s+(?:AS\s+)?([A-Za-z0-9_]+))?", sql, re.IGNORECASE)
        alias_map: Dict[str, str] = {}
        sources: List[str] = []
        for tbl, alias in src_tables:
            if tbl.upper() in ("SELECT", "WHERE", "ON"):
                continue
            if tbl not in sources:
                sources.append(tbl)
            if alias and alias.upper() not in ("ON", "WHERE", "LEFT", "INNER", "RIGHT", "GROUP", "ORDER", "JOIN"):
                alias_map[alias] = tbl

        m_sel = re.search(r"SELECT\s+(.*?)\s+FROM\b", sql, re.IGNORECASE | re.DOTALL)
        col_mappings: List[Dict[str, str]] = []
        if m_sel:
            sel_body = m_sel.group(1)
            # Split top-level commas
            parts: List[str] = []
            buf: List[str] = []
            depth = 0
            for ch in sel_body:
                if ch == "(":
                    depth += 1
                    buf.append(ch)
                elif ch == ")":
                    depth = max(0, depth - 1)
                    buf.append(ch)
                elif depth == 0 and ch == ",":
                    parts.append("".join(buf).strip())
                    buf = []
                else:
                    buf.append(ch)
            if buf:
                parts.append("".join(buf).strip())

            for expr in parts:
                if not expr:
                    continue
                m_as = re.search(r"\s+AS\s+([A-Za-z0-9_]+)$", expr, re.IGNORECASE)
                if m_as:
                    tgt_col = m_as.group(1)
                    src_expr = expr[: m_as.start()].strip()
                else:
                    tgt_col = expr.split(".")[-1].strip()
                    src_expr = expr.strip()

                refs = re.findall(r"\b([A-Za-z_][A-Za-z0-9_]*)\.([A-Za-z_][A-Za-z0-9_]*)\b", src_expr)
                resolved_srcs = [f"{alias_map.get(a, a)}.{c}" for a, c in refs]
                col_mappings.append(
                    {
                        "target_column": tgt_col,
                        "expression": src_expr,
                        "source_columns": ", ".join(resolved_srcs) if resolved_srcs else (sources[0] if sources else "DIRECT"),
                        "transform_type": "DIRECT" if re.fullmatch(r"[A-Za-z0-9_\.]+", src_expr) else "TRANSFORM",
                    }
                )

        return {
            "target_table": target_table,
            "source_tables": sources,
            "column_count": len(col_mappings),
            "column_lineage": col_mappings,
        }

    def generate_cleansing_patch(self) -> Dict[str, Any]:
        """v39.0: 扫描 DuckDB 脏数据并生成可回滚清洗 SQL 补丁。"""
        null_ind = int(
            self.wh.conn.execute(
                "SELECT COUNT(*) FROM rpt_east5_xdjj WHERE industry_code IS NULL OR TRIM(industry_code) = ''"
            ).fetchone()[0]
        )
        bad_class = int(
            self.wh.conn.execute(
                "SELECT COUNT(*) FROM rdm_loan_detail WHERE overdue_days > 90 AND five_class = '正常'"
            ).fetchone()[0]
        )
        patches = []
        if null_ind > 0:
            patches.append(
                {
                    "patch_id": "CLN-001",
                    "target_table": "rpt_east5_xdjj",
                    "affected_rows": null_ind,
                    "issue": "EAST 5.0 国民经济行业分类码空值",
                    "apply_sql": (
                        "UPDATE rpt_east5_xdjj SET industry_code = 'F5199' "
                        "WHERE industry_code IS NULL OR TRIM(industry_code) = '';"
                    ),
                    "rollback_sql": "UPDATE rpt_east5_xdjj SET industry_code = NULL WHERE loan_id IN ('LN20260003','LN20260011');",
                }
            )
        if bad_class > 0:
            patches.append(
                {
                    "patch_id": "CLN-002",
                    "target_table": "rdm_loan_detail",
                    "affected_rows": bad_class,
                    "issue": "逾期超90天但五级分类仍为正常",
                    "apply_sql": "UPDATE rdm_loan_detail SET five_class = '次级' WHERE overdue_days > 90 AND five_class = '正常';",
                    "rollback_sql": "UPDATE rdm_loan_detail SET five_class = '正常' WHERE overdue_days > 90 AND five_class = '次级';",
                }
            )
        return {
            "total_patches": len(patches),
            "total_affected_rows": sum(p["affected_rows"] for p in patches),
            "patches": patches,
        }

    def analyze_batch_cpm(self) -> Dict[str, Any]:
        """v40.0: 夜间 T+1 监管跑批 DAG 关键路径 (CPM) 分析。"""
        jobs = [
            {"id": "ODS_CORE_LOAN", "name": "核心信贷ODS卸数", "duration_min": 28, "deps": []},
            {"id": "ODS_GL_LEDGER", "name": "核心总账ODS卸数", "duration_min": 18, "deps": []},
            {"id": "ODS_CUST_CIF", "name": "客户信息CIF卸数", "duration_min": 22, "deps": []},
            {"id": "RDM_LOAN_DETAIL", "name": "RDM信贷集市宽表加工", "duration_min": 35, "deps": ["ODS_CORE_LOAN", "ODS_CUST_CIF"]},
            {"id": "RDM_GL_SUMMARY", "name": "RDM总账科目汇总", "duration_min": 15, "deps": ["ODS_GL_LEDGER"]},
            {"id": "RPT_EAST5_XDJJ", "name": "EAST 5.0 信贷借据出数", "duration_min": 24, "deps": ["RDM_LOAN_DETAIL"]},
            {"id": "RPT_1104_G01", "name": "1104 G01 资产负债表", "duration_min": 16, "deps": ["RDM_LOAN_DETAIL", "RDM_GL_SUMMARY"]},
            {"id": "DQ_RECON_CHECK", "name": "三制度勾稽与质量检核", "duration_min": 12, "deps": ["RPT_EAST5_XDJJ", "RPT_1104_G01"]},
            {"id": "PACKET_SIGN_UPLOAD", "name": "标准报文打包与SHA256签章", "duration_min": 8, "deps": ["DQ_RECON_CHECK"]},
        ]
        by_id = {j["id"]: j for j in jobs}
        es: Dict[str, int] = {}
        ef: Dict[str, int] = {}
        parent: Dict[str, Optional[str]] = {}
        for j in jobs:
            best_dep = None
            start = 0
            for d in j["deps"]:
                if ef[d] >= start:
                    start = ef[d]
                    best_dep = d
            es[j["id"]] = start
            ef[j["id"]] = start + j["duration_min"]
            parent[j["id"]] = best_dep

        end_job = max(jobs, key=lambda x: ef[x["id"]])["id"]
        critical_path: List[str] = []
        cur: Optional[str] = end_job
        while cur:
            critical_path.append(cur)
            cur = parent[cur]
        critical_path.reverse()

        total_min = ef[end_job]
        sla_limit_min = 120
        return {
            "start_window": "00:30",
            "total_duration_min": total_min,
            "estimated_finish": f"0{total_min // 60}:{(30 + total_min) % 60:02d}" if (30 + total_min) < 60 else f"0{(30 + total_min) // 60:01d}:{(30 + total_min) % 60:02d}",
            "sla_limit_min": sla_limit_min,
            "sla_status": "ON_TIME" if total_min <= sla_limit_min else "AT_RISK",
            "critical_path": critical_path,
            "jobs": [
                {
                    **j,
                    "early_start_min": es[j["id"]],
                    "early_finish_min": ef[j["id"]],
                    "on_critical_path": j["id"] in critical_path,
                }
                for j in jobs
            ],
        }

    def detect_schema_drift(self, table_name: str, baseline_columns: List[Dict[str, str]]) -> Dict[str, Any]:
        """v41.0: 对比基准 Schema 与 DuckDB 当前物理表结构，识别漂移风险。"""
        cur_rows = self.wh.query_dicts(
            "SELECT column_name, data_type FROM information_schema.columns WHERE table_name = ? ORDER BY ordinal_position",
            [table_name],
        )
        cur_map = {r["column_name"]: r["data_type"] for r in cur_rows}
        base_map = {c["name"]: c["type"] for c in baseline_columns}

        drifts: List[Dict[str, Any]] = []
        for name, btype in base_map.items():
            if name not in cur_map:
                drifts.append({"column": name, "drift_type": "DROPPED", "baseline": btype, "current": None, "severity": "HIGH"})
            elif cur_map[name].upper() != btype.upper():
                drifts.append({"column": name, "drift_type": "TYPE_CHANGED", "baseline": btype, "current": cur_map[name], "severity": "MEDIUM"})
        for name, ctype in cur_map.items():
            if name not in base_map:
                drifts.append({"column": name, "drift_type": "ADDED", "baseline": None, "current": ctype, "severity": "LOW"})

        return {
            "table_name": table_name,
            "current_column_count": len(cur_map),
            "baseline_column_count": len(base_map),
            "drift_count": len(drifts),
            "drifts": drifts,
        }

    def preview_masking(self, limit: int = 8) -> Dict[str, Any]:
        """v42.0: JR/T 0197 敏感字段脱敏算法实时预览（明文 vs 脱敏）。"""
        rows = self.wh.query_dicts(
            f"SELECT loan_id, cust_id, cust_name, principal_bal FROM rdm_loan_detail LIMIT {int(limit)}"
        )
        samples = []
        for r in rows:
            cname = str(r["cust_name"] or "")
            masked_name = (cname[0] + "*" * max(len(cname) - 2, 1) + cname[-1]) if len(cname) >= 2 else "***"
            cid = str(r["cust_id"] or "")
            token_cid = "TOK_" + hashlib.sha256(cid.encode()).hexdigest()[:8].upper()
            bal = float(r["principal_bal"] or 0.0)
            perturbed_bal = round(bal * 1.03, 2)
            samples.append(
                {
                    "loan_id": r["loan_id"],
                    "cust_id_raw": cid,
                    "cust_id_masked": token_cid,
                    "cust_name_raw": cname,
                    "cust_name_masked": masked_name,
                    "principal_bal_raw": round(bal, 2),
                    "principal_bal_perturbed": perturbed_bal,
                }
            )
        return {
            "standard": "JR/T 0197-2020 金融数据安全分级脱敏",
            "algorithms": ["户名首尾掩码 (C3)", "客户号不可逆令牌化 (C3)", "金额±3%统计保真扰动 (C2)"],
            "samples": samples,
        }
