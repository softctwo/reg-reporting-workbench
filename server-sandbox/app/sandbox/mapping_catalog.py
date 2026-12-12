from __future__ import annotations

import csv
import io
import re
import time
import zipfile
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import duckdb
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

from app.core.state_store import StateStore


REGIME_PATTERNS: List[Tuple[str, str]] = [
    ("CBRC/1104", r"CBRC"),
    ("EAST5.0", r"EAST\s*5\.0|EAST5"),
    ("新CAR/资本", r"新CAR|CAR:"),
    ("利率报备IMAS", r"IMAS|利率报备"),
    ("二代征信", r"二代企业征信|二代个人征信|征信"),
    ("人行金数", r"金数|金融基础"),
    ("自贸区", r"自贸区"),
    ("个人银行账户", r"个人银行账户"),
]


def _read_csv_flexible(path: Path) -> Tuple[List[str], List[Dict[str, str]]]:
    raw = path.read_bytes()
    text = ""
    for enc in ("utf-8-sig", "utf-8", "gb18030", "gbk"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    if not text:
        text = raw.decode("utf-8", errors="replace")

    reader = csv.DictReader(text.splitlines())
    headers = [h.strip() for h in (reader.fieldnames or []) if h]
    rows: List[Dict[str, str]] = []
    for r in reader:
        cleaned = {(k.strip() if k else ""): (v.strip() if isinstance(v, str) else "") for k, v in r.items()}
        if any(cleaned.values()):
            rows.append(cleaned)
    return headers, rows


def _extract_regimes(usage_text: str) -> List[str]:
    if not usage_text:
        return []
    found: List[str] = []
    for label, pat in REGIME_PATTERNS:
        if re.search(pat, usage_text, re.IGNORECASE):
            found.append(label)
    return found


def _extract_code_table_id(domain_text: str) -> Optional[str]:
    if not domain_text:
        return None
    m = re.search(r"([A-Z]\d{4})", domain_text)
    return m.group(1) if m else None


def _sql_type_to_duckdb(col_type: str) -> str:
    t = (col_type or "VARCHAR").upper()
    if "INT" in t:
        return "BIGINT"
    if any(k in t for k in ("DECIMAL", "NUMBER", "NUMERIC", "FLOAT", "DOUBLE")):
        return "DOUBLE"
    return "VARCHAR"


def _sanitize_ident(name: str) -> str:
    s = re.sub(r"[^A-Za-z0-9_]", "_", name.strip())
    if not s or set(s) == {"_"}:
        import hashlib
        return f"tbl_{hashlib.md5(name.encode('utf-8')).hexdigest()[:6]}"
    if s[0].isdigit():
        s = f"c_{s}"
    return s


class MappingCatalogEngine:
    """Mounts and parses enterprise-scale banking RDM IT-Mapping CSV directories (150+ tables, code catalog, DS dicts, interviews)."""

    def __init__(self, state_store: Optional[StateStore] = None) -> None:
        self.state_store = state_store
        self.mounted_dir: Optional[str] = None
        self.tables: Dict[str, Dict[str, Any]] = {}
        self.code_catalog: Dict[str, Dict[str, Any]] = {}  # code_table_id -> {name, values: [{code, label}]}
        self.ds_dict_mappings: Dict[str, Dict[str, Any]] = {}  # target_code_table_id -> {title, pairs, case_sql}
        self.interviews: List[Dict[str, Any]] = []
        self.regime_matrix: Dict[str, int] = {}
        self.load_elapsed_ms: float = 0.0

        # Auto-restore previously mounted directory if persisted in StateStore
        if self.state_store:
            saved_dir = self.state_store.get_kv("mounted_mapping_dir")
            if saved_dir and Path(saved_dir).is_dir():
                try:
                    self.mount_directory(saved_dir, persist=False)
                except Exception:
                    pass

    def mount_directory(self, dir_path: str, persist: bool = True) -> Dict[str, Any]:
        p = Path(dir_path).expanduser().resolve()
        if not p.exists() or not p.is_dir():
            raise FileNotFoundError(f"目录不存在或不可访问: {dir_path}")

        t0 = time.perf_counter()
        self.tables = {}
        self.code_catalog = {}
        self.ds_dict_mappings = {}
        self.interviews = []
        regime_counter: Counter[str] = Counter()

        csv_files = sorted(p.glob("*.csv"))
        if not csv_files:
            raise ValueError(f"目录中未找到任何 .csv 文件: {dir_path}")

        # 1. Load code catalog & DS dictionary mappings first if present
        code_file = p / "代码目录.csv"
        if code_file.exists():
            self._load_code_catalog(code_file)
        ds_file = p / "DS字典映射.csv"
        if ds_file.exists():
            self._load_ds_dict_mappings(ds_file)

        # 2. Load interview schedules and RDM mapping tables
        for f in csv_files:
            name = f.name
            if name in ("代码目录.csv", "DS字典映射.csv", "修改记录.csv"):
                continue
            if "预约访谈" in name:
                self._load_interview_file(f)
                continue

            headers, rows = _read_csv_flexible(f)
            if "字段名称" not in headers:
                continue

            table_cn = f.stem
            fields: List[Dict[str, Any]] = []
            table_regimes: set[str] = set()
            source_systems: Counter[str] = Counter()
            source_tables: List[str] = []
            filter_notes: List[str] = []
            mapped_count = 0

            for r in rows:
                col_name = r.get("字段名称", "").strip()
                if not col_name:
                    continue
                usage = r.get("使用位置", "")
                regimes = _extract_regimes(usage)
                table_regimes.update(regimes)

                src_sys = r.get("源系统", "")
                if src_sys:
                    source_systems[src_sys] += 1

                src_tbl = r.get("表英文名称", "") or r.get("ODS表", "")
                if src_tbl and src_tbl not in source_tables:
                    source_tables.append(src_tbl)

                flt = r.get("过滤条件", "")
                if flt and flt not in filter_notes:
                    filter_notes.append(flt)

                logic = r.get("加工逻辑", "")
                src_col = r.get("字段英文名称", "") or r.get("ODS字段", "")
                is_mapped = bool(logic or src_tbl or src_col)
                if is_mapped:
                    mapped_count += 1

                code_tbl_id = _extract_code_table_id(r.get("值域", ""))
                fields.append(
                    {
                        "seq": r.get("编号", ""),
                        "field_name": col_name,
                        "data_type": r.get("类型", "VARCHAR"),
                        "is_pk": r.get("主键", "").lower() == "pk",
                        "nullable": r.get("是否可空", "t").lower() != "f",
                        "cn_name": r.get("中文名称", ""),
                        "domain": r.get("值域", ""),
                        "code_table_id": code_tbl_id,
                        "usage": usage,
                        "regimes": regimes,
                        "source_system": src_sys,
                        "source_table_cn": r.get("表中文名称", ""),
                        "source_table_en": src_tbl,
                        "source_field_cn": r.get("字段中文名称", ""),
                        "source_field_en": src_col,
                        "transform_logic": logic,
                        "remark": r.get("备注", ""),
                        "interview_note": r.get("访谈纪要", ""),
                        "is_mapped": is_mapped,
                    }
                )

            if not fields:
                continue

            for rg in table_regimes:
                regime_counter[rg] += 1

            total_f = len(fields)
            coverage_pct = round(mapped_count / max(total_f, 1) * 100.0, 1)
            self.tables[table_cn] = {
                "table_name": table_cn,
                "filename": name,
                "field_count": total_f,
                "mapped_count": mapped_count,
                "unmapped_count": total_f - mapped_count,
                "coverage_pct": coverage_pct,
                "regimes": sorted(table_regimes),
                "source_systems": [k for k, _ in source_systems.most_common(5)],
                "source_tables": source_tables[:10],
                "filter_conditions": filter_notes[:3],
                "fields": fields,
            }

        self.mounted_dir = str(p)
        self.regime_matrix = dict(regime_counter.most_common())

        # Re-apply any persisted adopted mappings
        if self.state_store:
            if persist:
                self.state_store.set_kv("mounted_mapping_dir", self.mounted_dir)
            adopted_all = self.state_store.load_all_adopted_mappings()
            for tname, fmap in adopted_all.items():
                if tname in self.tables:
                    for fname, payload in fmap.items():
                        self._apply_adopted_in_memory(tname, fname, payload)

        self.load_elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)
        return self.get_summary()

    def _load_ds_dict_mappings(self, path: Path) -> None:
        raw = path.read_bytes()
        text = raw.decode("utf-8-sig", errors="replace")
        reader = csv.reader(text.splitlines())
        current_tid: Optional[str] = None
        current_title = ""
        for row in reader:
            if not any(c.strip() for c in row):
                continue
            c0 = row[0].strip() if len(row) > 0 else ""
            c1 = row[1].strip() if len(row) > 1 else ""
            c2 = row[2].strip() if len(row) > 2 else ""
            c3 = row[3].strip() if len(row) > 3 else ""
            # Section header row e.g. "1001证件类型-C0001证件类型"
            m_tid = re.search(r"([A-Z]\d{4})", c0)
            if m_tid and (not c1 or c1.startswith("Unnamed")):
                current_tid = m_tid.group(1)
                current_title = c0
                self.ds_dict_mappings.setdefault(
                    current_tid,
                    {"code_table_id": current_tid, "title": current_title, "pairs": [], "case_sql": ""},
                )
                continue
            if c0 == "源字典码值中文" or not current_tid:
                continue
            if c1 and c2:
                self.ds_dict_mappings[current_tid]["pairs"].append(
                    {"src_label": c0, "src_code": c1, "tgt_code": c2, "tgt_label": c3}
                )
        for tid, entry in self.ds_dict_mappings.items():
            pairs = entry["pairs"]
            if pairs:
                whens = " ".join(
                    f"WHEN '{p['src_code']}' THEN '{p['tgt_code']}'" for p in pairs[:25]
                )
                entry["case_sql"] = f"CASE {{col}} {whens} ELSE NULL END"

    def _load_code_catalog(self, path: Path) -> None:
        _, rows = _read_csv_flexible(path)
        for r in rows:
            tid = r.get("码表编号", "").strip()
            code = r.get("代码", "").strip()
            if not tid or not code:
                continue
            if r.get("是否存值", "是").strip() == "否":
                continue
            entry = self.code_catalog.setdefault(
                tid,
                {"code_table_id": tid, "name": r.get("码表名称", ""), "values": []},
            )
            if len(entry["values"]) < 30:  # keep top 30 representative codes per catalog for fast UI & synth
                entry["values"].append({"code": code, "label": r.get("名称", "")})

    def _load_interview_file(self, path: Path) -> None:
        _, rows = _read_csv_flexible(path)
        items = []
        for r in rows:
            topic = r.get("访谈内容", "").strip()
            if topic:
                items.append(
                    {
                        "topic": topic,
                        "owner": r.get("中软负责人", ""),
                        "date": r.get("任务计划开始时间", "") or r.get("预约日期", ""),
                        "department": r.get("预约部门", ""),
                    }
                )
        self.interviews.append({"week_file": path.stem, "count": len(items), "items": items})

    def get_summary(self) -> Dict[str, Any]:
        total_tables = len(self.tables)
        total_fields = sum(t["field_count"] for t in self.tables.values())
        total_mapped = sum(t["mapped_count"] for t in self.tables.values())
        return {
            "mounted": self.mounted_dir is not None,
            "mounted_dir": self.mounted_dir,
            "total_tables": total_tables,
            "total_fields": total_fields,
            "total_mapped_fields": total_mapped,
            "overall_coverage_pct": round(total_mapped / max(total_fields, 1) * 100.0, 1),
            "code_tables_loaded": len(self.code_catalog),
            "ds_dict_mappings_loaded": len(self.ds_dict_mappings),
            "interview_weeks": len(self.interviews),
            "total_interviews": sum(w["count"] for w in self.interviews),
            "regime_matrix": self.regime_matrix,
            "load_elapsed_ms": self.load_elapsed_ms,
        }

    def list_tables(self, search: str = "", regime: str = "", limit: int = 200) -> List[Dict[str, Any]]:
        q = search.strip().lower()
        rg = regime.strip()
        items = []
        for t in self.tables.values():
            if q and q not in t["table_name"].lower():
                continue
            if rg and rg not in t["regimes"]:
                continue
            items.append({k: v for k, v in t.items() if k != "fields"})
        items.sort(key=lambda x: (-x["mapped_count"], -x["field_count"], x["table_name"]))
        return items[:limit]

    def get_table_detail(self, table_name: str) -> Dict[str, Any]:
        if table_name not in self.tables:
            raise KeyError(f"未找到 Mapping 表: {table_name}")
        t = dict(self.tables[table_name])
        enriched_fields = []
        for f in t["fields"]:
            ef = dict(f)
            cid = f.get("code_table_id")
            if cid and cid in self.code_catalog:
                ef["code_values_preview"] = self.code_catalog[cid]["values"][:8]
            else:
                ef["code_values_preview"] = []
            enriched_fields.append(ef)
        t["fields"] = enriched_fields
        return t

    def generate_production_etl(self, table_name: str) -> Dict[str, Any]:
        t = self.get_table_detail(table_name)
        target_ident = f"rdm_{_sanitize_ident(table_name)}"
        select_exprs: List[str] = []
        todos: List[str] = []

        for f in t["fields"]:
            fname = _sanitize_ident(f["field_name"])
            logic = f["transform_logic"]
            src_col = f["source_field_en"]
            cn = f["cn_name"]

            if not f["is_mapped"]:
                expr = "NULL"
                todos.append(f"{fname} ({cn}): 待业务访谈确认源字段与加工口径")
            elif logic == "直取" and src_col:
                first_col = re.split(r"[、,，\s]+", src_col.strip())[0]
                expr = first_col
            elif logic.startswith("默认"):
                val = logic.replace("默认", "").strip()
                m_q = re.search(r"'([^']+)'", val)
                if m_q:
                    expr = f"'{m_q.group(1)}'"
                else:
                    expr = f"'{val}'"
            elif "case" in logic.lower() and "when" in logic.lower():
                expr = logic.replace("\n", " ")
            elif f.get("code_table_id") in self.ds_dict_mappings and self.ds_dict_mappings[f["code_table_id"]]["case_sql"] and src_col:
                first_col = re.split(r"[、,，\s]+", src_col.strip())[0]
                expr = self.ds_dict_mappings[f["code_table_id"]]["case_sql"].format(col=first_col)
            elif src_col:
                first_col = re.split(r"[、,，\s]+", src_col.strip())[0]
                expr = f"{first_col} /* 加工说明: {logic[:60]} */" if logic else first_col
            else:
                expr = f"'/* {logic[:50]} */'"

            select_exprs.append(f"    {expr} AS {fname}  -- {cn}")

        main_source = t["source_tables"][0] if t["source_tables"] else "ods_source_table A"
        join_lines = [f"LEFT JOIN {st} ON /* 关联主键条件 */ 1=1" for st in t["source_tables"][1:5]]
        filter_comment = "\n".join(f"-- 过滤与关联说明: {ln[:120]}" for ln in t["filter_conditions"])

        sql = (
            f"-- ============================================================\n"
            f"-- RegPilot 自动生成生产级 ETL 程序 | 目标表: {table_name}\n"
            f"-- 覆盖字段: {t['mapped_count']}/{t['field_count']} ({t['coverage_pct']}%) | 涉及制度: {', '.join(t['regimes']) or '通用RDM'}\n"
            f"-- ============================================================\n"
            f"{filter_comment}\n"
            f"INSERT OVERWRITE TABLE {target_ident}\n"
            f"SELECT\n"
            + ",\n".join(select_exprs)
            + f"\nFROM {main_source}\n"
            + ("\n".join(join_lines) + "\n" if join_lines else "")
            + "WHERE DATA_DATE = ${DATA_DATE};\n"
        )
        return {
            "table_name": table_name,
            "target_table": target_ident,
            "mapped_count": t["mapped_count"],
            "field_count": t["field_count"],
            "coverage_pct": t["coverage_pct"],
            "todo_count": len(todos),
            "todos": todos[:15],
            "sql_code": sql,
        }

    def synth_and_validate_table(self, table_name: str, sample_size: int = 8) -> Dict[str, Any]:
        """Builds a real DuckDB DDL table from the real Mapping schema, synthesizes dictionary-valid
        rows + intentional boundary violation rows, and executes PK / NOT NULL / Code-Domain tests."""
        t = self.get_table_detail(table_name)
        fields = t["fields"][:25]  # cap at 25 cols for crisp UI & fast execution
        tbl_ident = f"synth_{_sanitize_ident(table_name)}"

        col_defs = [f'"{_sanitize_ident(f["field_name"])}" {_sql_type_to_duckdb(f["data_type"])}' for f in fields]
        ddl = f"CREATE TABLE {tbl_ident} (\n  " + ",\n  ".join(col_defs) + "\n);"

        conn = duckdb.connect(":memory:")
        conn.execute(ddl)

        synth_rows: List[List[Any]] = []
        col_names = [_sanitize_ident(f["field_name"]) for f in fields]

        for i in range(1, sample_size + 1):
            row_vals: List[Any] = []
            for f in fields:
                dtype = _sql_type_to_duckdb(f["data_type"])
                fname = f["field_name"].upper()
                valid_codes = [v["code"] for v in f.get("code_values_preview", [])]

                # Intentionally inject 1 domain violation on last row and 1 NULL on second-to-last row for testing
                if i == sample_size and valid_codes:
                    row_vals.append("INVALID_CODE_999")
                elif i == sample_size - 1 and not f["nullable"] and not f["is_pk"]:
                    row_vals.append(None)
                elif fname == "DATA_DATE":
                    row_vals.append(20261213)
                elif valid_codes:
                    row_vals.append(valid_codes[(i - 1) % len(valid_codes)])
                elif dtype == "BIGINT":
                    row_vals.append(1000 + i)
                elif dtype == "DOUBLE":
                    row_vals.append(round(125000.5 * i, 2))
                else:
                    row_vals.append(f"{_sanitize_ident(f['field_name'])[:6]}_{i:04d}")
            synth_rows.append(row_vals)

        placeholders = ", ".join(["?"] * len(fields))
        conn.executemany(f"INSERT INTO {tbl_ident} VALUES ({placeholders})", synth_rows)

        # Execute real validation checks inside DuckDB
        checks: List[Dict[str, Any]] = []
        pk_cols = [_sanitize_ident(f["field_name"]) for f in fields if f["is_pk"]]
        if pk_cols:
            pk_expr = ", ".join(f'"{c}"' for c in pk_cols)
            dup = conn.execute(f"SELECT {pk_expr}, COUNT(*) FROM {tbl_ident} GROUP BY {pk_expr} HAVING COUNT(*) > 1").fetchall()
            checks.append(
                {
                    "rule": f"主键唯一性校验 ({', '.join(pk_cols)})",
                    "status": "PASS" if len(dup) == 0 else "FAIL",
                    "failed_rows": len(dup),
                }
            )

        not_null_failures = 0
        for f in fields:
            if not f["nullable"]:
                cn = _sanitize_ident(f["field_name"])
                cnt = conn.execute(f'SELECT COUNT(*) FROM {tbl_ident} WHERE "{cn}" IS NULL').fetchone()[0]
                if cnt > 0:
                    not_null_failures += cnt
        checks.append(
            {
                "rule": "非空约束校验 (是否可空 = f)",
                "status": "PASS" if not_null_failures == 0 else "FAIL",
                "failed_rows": int(not_null_failures),
            }
        )

        domain_failures = 0
        domain_checked = 0
        for f in fields:
            valid_codes = [v["code"] for v in f.get("code_values_preview", [])]
            if valid_codes:
                domain_checked += 1
                cn = _sanitize_ident(f["field_name"])
                in_list = ", ".join(f"'{c.replace(chr(39), '')}'" for c in valid_codes)
                cnt = conn.execute(
                    f'SELECT COUNT(*) FROM {tbl_ident} WHERE "{cn}" IS NOT NULL AND CAST("{cn}" AS VARCHAR) NOT IN ({in_list})'
                ).fetchone()[0]
                domain_failures += int(cnt)
        checks.append(
            {
                "rule": f"代码目录值域校验 (已联动 {domain_checked} 个码表字段)",
                "status": "PASS" if domain_failures == 0 else "FAIL",
                "failed_rows": domain_failures,
            }
        )

        preview_rows = [dict(zip(col_names, r)) for r in synth_rows]
        conn.close()
        return {
            "table_name": table_name,
            "ddl": ddl,
            "columns": col_names,
            "rows_generated": len(preview_rows),
            "sample_rows": preview_rows,
            "checks": checks,
        }

    # --- v4.0 Direction 1: Batch Regime ETL Bundle (.zip with SQLs + Gap Excel) ---

    def export_regime_etl_bundle_zip(self, regime: str = "") -> bytes:
        tables = self.list_tables(regime=regime, limit=500)
        buf = io.BytesIO()
        wb = Workbook()
        ws = wb.active
        ws.title = "未映射缺口字段清单"
        headers = ["RDM表名", "字段英文名", "字段中文名", "数据类型", "是否主键", "关联码表", "涉及监管制度"]
        ws.append(headers)
        hfill = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid")
        hfont = Font(color="FFFFFF", bold=True)
        for idx in range(1, len(headers) + 1):
            ws.cell(row=1, column=idx).fill = hfill
            ws.cell(row=1, column=idx).font = hfont

        with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for tmeta in tables:
                tname = tmeta["table_name"]
                etl = self.generate_production_etl(tname)
                zf.writestr(f"etl/{tname}.sql", etl["sql_code"])
                detail = self.tables[tname]
                for f in detail["fields"]:
                    if not f["is_mapped"]:
                        ws.append([
                            tname,
                            f["field_name"],
                            f["cn_name"],
                            f["data_type"],
                            "PK" if f["is_pk"] else "",
                            f.get("code_table_id") or "",
                            ", ".join(f["regimes"]),
                        ])

            ws.freeze_panes = "A2"
            xl_buf = io.BytesIO()
            wb.save(xl_buf)
            zf.writestr("gap_report.xlsx", xl_buf.getvalue())

        return buf.getvalue()

    # --- v4.0 Direction 2: AI Auto-Mapping Recommendations & One-Click Adoption ---

    def _build_knowledge_index(self) -> Tuple[Dict[str, Dict[str, Any]], Dict[str, Dict[str, Any]]]:
        by_field: Dict[str, Dict[str, Any]] = {}
        by_cn: Dict[str, Dict[str, Any]] = {}
        for tname, t in self.tables.items():
            for f in t["fields"]:
                if not f["is_mapped"]:
                    continue
                rec = {
                    "ref_table": tname,
                    "source_system": f["source_system"],
                    "source_table_en": f["source_table_en"],
                    "source_field_en": f["source_field_en"],
                    "transform_logic": f["transform_logic"],
                }
                fk = f["field_name"].upper()
                if fk not in by_field:
                    by_field[fk] = rec
                ck = f["cn_name"].strip()
                if ck and ck not in by_cn:
                    by_cn[ck] = rec
        return by_field, by_cn

    def recommend_missing_mappings(self, table_name: str) -> Dict[str, Any]:
        if table_name not in self.tables:
            raise KeyError(f"未找到 Mapping 表: {table_name}")
        by_field, by_cn = self._build_knowledge_index()
        t = self.tables[table_name]
        recs: List[Dict[str, Any]] = []

        for f in t["fields"]:
            if f["is_mapped"]:
                continue
            fk = f["field_name"].upper()
            ck = f["cn_name"].strip()
            cid = f.get("code_table_id")
            ds_entry = self.ds_dict_mappings.get(cid) if cid else None

            if fk in by_field:
                ref = by_field[fk]
                logic = ds_entry["case_sql"].format(col=ref["source_field_en"] or fk) if (ds_entry and ds_entry["case_sql"]) else (ref["transform_logic"] or "直取")
                recs.append({
                    "field_name": f["field_name"],
                    "cn_name": f["cn_name"],
                    "confidence": 0.94,
                    "reason": f"同字段名精确匹配已映射标杆表《{ref['ref_table']}》" + (f" + 注入 DS 码表 {cid}" if ds_entry else ""),
                    "source_system": ref["source_system"] or "DWD",
                    "source_table_en": ref["source_table_en"],
                    "source_field_en": ref["source_field_en"],
                    "transform_logic": logic,
                })
            elif ck and ck in by_cn:
                ref = by_cn[ck]
                logic = ds_entry["case_sql"].format(col=ref["source_field_en"] or fk) if (ds_entry and ds_entry["case_sql"]) else (ref["transform_logic"] or "直取")
                recs.append({
                    "field_name": f["field_name"],
                    "cn_name": f["cn_name"],
                    "confidence": 0.86,
                    "reason": f"业务中文口径匹配已映射表《{ref['ref_table']}》" + (f" + 注入 DS 码表 {cid}" if ds_entry else ""),
                    "source_system": ref["source_system"] or "DWD",
                    "source_table_en": ref["source_table_en"],
                    "source_field_en": ref["source_field_en"],
                    "transform_logic": logic,
                })
            elif ds_entry and ds_entry["case_sql"]:
                recs.append({
                    "field_name": f["field_name"],
                    "cn_name": f["cn_name"],
                    "confidence": 0.78,
                    "reason": f"命中 DS 字典映射规则 [{ds_entry['title']}]，自动编译 CASE WHEN 转换表达式",
                    "source_system": "DWD",
                    "source_table_en": t["source_tables"][0] if t["source_tables"] else "ODS_SRC_TABLE A",
                    "source_field_en": f"a.{f['field_name']}",
                    "transform_logic": ds_entry["case_sql"].format(col=f"a.{f['field_name']}"),
                })

        return {
            "table_name": table_name,
            "unmapped_total": t["unmapped_count"],
            "recommended_count": len(recs),
            "recommendations": recs,
        }

    def _apply_adopted_in_memory(self, table_name: str, field_name: str, payload: Dict[str, Any]) -> bool:
        t = self.tables[table_name]
        updated = False
        for f in t["fields"]:
            if f["field_name"] == field_name:
                f["source_system"] = payload.get("source_system", f["source_system"])
                f["source_table_en"] = payload.get("source_table_en", f["source_table_en"])
                f["source_field_en"] = payload.get("source_field_en", f["source_field_en"])
                f["transform_logic"] = payload.get("transform_logic", f["transform_logic"])
                f["is_mapped"] = True
                updated = True
                break
        if updated:
            mapped_cnt = sum(1 for f in t["fields"] if f["is_mapped"])
            t["mapped_count"] = mapped_cnt
            t["unmapped_count"] = t["field_count"] - mapped_cnt
            t["coverage_pct"] = round(mapped_cnt / max(t["field_count"], 1) * 100.0, 1)
        return updated

    def adopt_mapping_recommendations(self, table_name: str, items: List[Dict[str, Any]]) -> Dict[str, Any]:
        if table_name not in self.tables:
            raise KeyError(f"未找到 Mapping 表: {table_name}")
        adopted = 0
        for item in items:
            fname = item.get("field_name")
            if not fname:
                continue
            if self._apply_adopted_in_memory(table_name, fname, item):
                adopted += 1
                if self.state_store:
                    self.state_store.save_adopted_mapping(table_name, fname, item)
        t = self.tables[table_name]
        return {
            "table_name": table_name,
            "adopted_count": adopted,
            "mapped_count": t["mapped_count"],
            "field_count": t["field_count"],
            "coverage_pct": t["coverage_pct"],
        }

    # --- v4.0 Direction 3: Upstream ODS/DWD Source Table Change Impact Analysis ---

    def list_source_tables(self, limit: int = 80) -> List[Dict[str, Any]]:
        src_map: Dict[str, Dict[str, Any]] = {}
        for tname, t in self.tables.items():
            for f in t["fields"]:
                st = f.get("source_table_en", "").strip()
                if not st:
                    continue
                # Normalize table token (first ASCII identifier)
                m = re.search(r"([A-Za-z][A-Za-z0-9_]{2,})", st)
                token = m.group(1) if m else st[:40]
                entry = src_map.setdefault(
                    token,
                    {"source_table": token, "rdm_tables": set(), "regimes": set(), "field_refs": 0},
                )
                entry["rdm_tables"].add(tname)
                entry["regimes"].update(f["regimes"])
                entry["field_refs"] += 1

        out = [
            {
                "source_table": v["source_table"],
                "rdm_table_count": len(v["rdm_tables"]),
                "rdm_tables": sorted(v["rdm_tables"])[:8],
                "regimes": sorted(v["regimes"]),
                "field_refs": v["field_refs"],
            }
            for v in src_map.values()
        ]
        out.sort(key=lambda x: (-x["rdm_table_count"], -x["field_refs"], x["source_table"]))
        return out[:limit]

    def analyze_source_impact(self, query: str) -> Dict[str, Any]:
        q = query.strip().lower()
        if not q:
            return {"query": query, "impacted_rdm_tables": [], "impacted_regimes": [], "matches": []}

        matches: List[Dict[str, Any]] = []
        rdm_tables: set[str] = set()
        regimes: set[str] = set()

        for tname, t in self.tables.items():
            for f in t["fields"]:
                haystack = " ".join([
                    f.get("source_table_en", ""),
                    f.get("source_table_cn", ""),
                    f.get("source_field_en", ""),
                    f.get("transform_logic", ""),
                ]).lower()
                if q in haystack:
                    rdm_tables.add(tname)
                    regimes.update(f["regimes"])
                    matches.append({
                        "rdm_table": tname,
                        "rdm_field": f["field_name"],
                        "rdm_field_cn": f["cn_name"],
                        "source_table_en": f["source_table_en"],
                        "source_field_en": f["source_field_en"],
                        "transform_logic": f["transform_logic"],
                        "regimes": f["regimes"],
                    })

        return {
            "query": query,
            "impacted_rdm_count": len(rdm_tables),
            "impacted_rdm_tables": sorted(rdm_tables),
            "impacted_regimes": sorted(regimes),
            "total_field_matches": len(matches),
            "matches": matches[:100],
        }

