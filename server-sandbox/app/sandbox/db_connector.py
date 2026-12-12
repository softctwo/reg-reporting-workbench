from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.sandbox.warehouse import SandboxWarehouse


class ExternalDbConnector:
    """Introspects target DB schemas (Built-in DuckDB Sandbox / SQLite / optional PostgreSQL)
    and verifies IT-Mapping source tables & columns against actual database metadata."""

    def __init__(self, warehouse: SandboxWarehouse) -> None:
        self.wh = warehouse

    def introspect_schema(
        self,
        db_type: str = "sandbox_duckdb",
        dsn: str = "",
    ) -> Dict[str, Any]:
        tables: Dict[str, List[Dict[str, str]]] = {}

        if db_type == "sandbox_duckdb":
            rows = self.wh.query_dicts(
                """
                SELECT table_name, column_name, data_type
                FROM information_schema.columns
                WHERE table_schema = 'main'
                ORDER BY table_name, ordinal_position
                """
            )
            for r in rows:
                tables.setdefault(r["table_name"], []).append(
                    {"name": r["column_name"], "type": r["data_type"]}
                )
            return {
                "db_type": db_type,
                "target": "DuckDB 3-Layer Sandbox (main)",
                "table_count": len(tables),
                "tables": tables,
            }

        if db_type == "sqlite":
            path_str = dsn.replace("sqlite:///", "").strip()
            if not path_str or not Path(path_str).exists():
                raise FileNotFoundError(f"SQLite 数据库文件不存在: {path_str}")
            conn = sqlite3.connect(path_str)
            try:
                tbl_rows = conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
                ).fetchall()
                for (tname,) in tbl_rows:
                    col_rows = conn.execute(f'PRAGMA table_info("{tname}")').fetchall()
                    tables[tname] = [{"name": c[1], "type": c[2] or "TEXT"} for c in col_rows]
            finally:
                conn.close()
            return {
                "db_type": db_type,
                "target": path_str,
                "table_count": len(tables),
                "tables": tables,
            }

        if db_type == "postgresql":
            try:
                import psycopg2  # type: ignore
            except ImportError as exc:
                raise RuntimeError("连接 PostgreSQL 需安装 psycopg2-binary（当前沙箱默认内置 DuckDB 与 SQLite 驱动）。") from exc
            conn = psycopg2.connect(dsn, connect_timeout=5)
            try:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        SELECT table_name, column_name, data_type
                        FROM information_schema.columns
                        WHERE table_schema = 'public'
                        ORDER BY table_name, ordinal_position
                        """
                    )
                    for tname, cname, dtype in cur.fetchall():
                        tables.setdefault(tname, []).append({"name": cname, "type": dtype})
            finally:
                conn.close()
            return {"db_type": db_type, "target": dsn, "table_count": len(tables), "tables": tables}

        raise ValueError(f"不支持的数据库类型: {db_type}")

    def verify_mappings_against_db(
        self,
        db_type: str = "sandbox_duckdb",
        dsn: str = "",
        custom_mappings: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        schema = self.introspect_schema(db_type=db_type, dsn=dsn)
        db_tables = {
            t.lower(): {c["name"].lower(): c["type"] for c in cols}
            for t, cols in schema["tables"].items()
        }

        mappings = custom_mappings if custom_mappings is not None else self.wh.list_mappings()
        results: List[Dict[str, Any]] = []
        passed = 0

        for m in mappings:
            src_tbl = (m.get("source_table") or "").strip()
            src_cols = [c.strip() for c in (m.get("source_column") or "").split(",") if c.strip()]
            tbl_key = src_tbl.lower()

            if tbl_key not in db_tables:
                results.append(
                    {
                        "mapping_id": m.get("id", ""),
                        "source_table": src_tbl,
                        "status": "MISSING_TABLE",
                        "missing_columns": src_cols,
                        "detail": f"目标库中未找到源表 {src_tbl}",
                    }
                )
                continue

            col_map = db_tables[tbl_key]
            missing = [c for c in src_cols if c.lower() not in col_map]
            if missing:
                results.append(
                    {
                        "mapping_id": m.get("id", ""),
                        "source_table": src_tbl,
                        "status": "MISSING_COLUMN",
                        "missing_columns": missing,
                        "detail": f"表 {src_tbl} 缺失字段: {', '.join(missing)}",
                    }
                )
            else:
                passed += 1
                results.append(
                    {
                        "mapping_id": m.get("id", ""),
                        "source_table": src_tbl,
                        "status": "VERIFIED",
                        "missing_columns": [],
                        "detail": f"表与全部 {len(src_cols)} 个源字段在目标库中真实存在",
                    }
                )

        return {
            "db_type": db_type,
            "target": schema["target"],
            "db_table_count": schema["table_count"],
            "total_mappings": len(results),
            "verified_count": passed,
            "failed_count": len(results) - passed,
            "pass_rate_pct": round(passed / max(len(results), 1) * 100.0, 1),
            "results": results,
        }
