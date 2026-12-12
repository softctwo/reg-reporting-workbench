from __future__ import annotations

import csv
import io
import re
import uuid
from typing import Any, Dict, List, Tuple

import duckdb
from docx import Document
from docx.shared import Pt, RGBColor
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill


def extract_text_from_upload(filename: str, content: bytes) -> str:
    lower = filename.lower()
    if lower.endswith(".docx"):
        doc = Document(io.BytesIO(content))
        parts = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                cells = [c.text.strip() for c in row.cells if c.text.strip()]
                if cells:
                    parts.append(" | ".join(cells))
        return "\n".join(parts)
    return content.decode("utf-8", errors="replace")


def parse_policy_document(title: str, raw_text: str, regime: str = "1104 / EAST 5.0") -> Dict[str, Any]:
    doc_no_match = re.search(r"[\u4e00-\u9fa5]{1,6}[〔\[\(]20\d{2}[〕\]\)]\d+号", raw_text)
    doc_no = doc_no_match.group(0) if doc_no_match else f"金规〔2026〕{uuid.uuid4().hex[:3].upper()}号"

    # Auto-detect regime keywords
    detected_regimes: List[str] = []
    if "1104" in raw_text or "G01" in raw_text:
        detected_regimes.append("1104")
    if "EAST" in raw_text.upper() or "借据" in raw_text:
        detected_regimes.append("EAST 5.0")
    if "金数" in raw_text or "金融基础" in raw_text or "人行" in raw_text:
        detected_regimes.append("人行金数")
    final_regime = " / ".join(detected_regimes) if detected_regimes else regime

    # Split meaningful clauses by numbered paragraphs or lines
    raw_lines = [ln.strip() for ln in raw_text.splitlines() if len(ln.strip()) >= 12]
    clause_lines = [
        ln for ln in raw_lines if re.match(r"^([一二三四五六七八九十]+[、.]|\d+[、.\)]|第[一二三四五六七八九十\d]+条)", ln)
    ]
    if not clause_lines:
        clause_lines = raw_lines[:5]

    clauses: List[Dict[str, Any]] = []
    for idx, line in enumerate(clause_lines[:8], start=1):
        change_type = "口径修改"
        impact = "中"
        tables: List[str] = []
        if any(k in line for k in ("新增", "启用", "补充")):
            change_type = "新增要求"
        elif any(k in line for k in ("严禁", "必须", "不得", "强制", "逾期")):
            change_type = "口径收紧"
            impact = "高"
        elif any(k in line for k in ("跨制度", "一致", "勾稽", "核对")):
            change_type = "跨制度校验"
            impact = "高"

        if "1104" in line or "G01" in line or "普惠" in line:
            tables.append("rpt_1104_g01")
        if "EAST" in line.upper() or "行业" in line or "欠息" in line or "分类" in line:
            tables.append("rpt_east5_xdjj")
        if "金数" in line or "人行" in line or "金融基础" in line:
            tables.append("rpt_pboc_dkmx")
        if not tables:
            tables = ["rdm_loan_detail"]

        clauses.append(
            {
                "clause_id": f"CL-IMP-{idx:03d}",
                "change_type": change_type,
                "impact_level": impact,
                "target_tables": tables,
                "summary": line[:160],
                "action_required": f"核查 {', '.join(tables)} 元数据及 IT-Mapping 口径，补充沙箱检核规则。",
            }
        )

    return {
        "id": f"POL-IMP-{uuid.uuid4().hex[:6].upper()}",
        "regime": final_regime,
        "doc_no": doc_no,
        "title": title.strip() or f"导入监管发文 ({doc_no})",
        "effective_date": "2026-12-31",
        "authority": "金融监管机构（桌面端导入）",
        "status": "已动态解读",
        "raw_text": raw_text,
        "clauses": clauses,
    }


def _read_tabular_bytes(filename: str, content: bytes) -> Tuple[List[str], List[Dict[str, Any]]]:
    lower = filename.lower()
    if lower.endswith(".xlsx"):
        wb = load_workbook(io.BytesIO(content), data_only=True)
        ws = wb.active
        rows = list(ws.iter_rows(values_only=True))
        if not rows:
            return [], []
        headers = [str(h).strip() if h is not None else f"col_{i}" for i, h in enumerate(rows[0])]
        data = []
        for r in rows[1:]:
            if any(v is not None and str(v).strip() != "" for v in r):
                data.append({headers[i]: r[i] for i in range(min(len(headers), len(r)))})
        return headers, data

    text = content.decode("utf-8-sig", errors="replace")
    reader = csv.DictReader(io.StringIO(text))
    headers = [h.strip() for h in (reader.fieldnames or [])]
    data = [{k.strip(): v for k, v in row.items() if k is not None} for row in reader]
    return headers, data


def _to_float_or_none(val: Any) -> Any:
    if val is None or val == "":
        return None
    try:
        return float(str(val).replace(",", "").strip())
    except ValueError:
        return None


def compare_uploaded_tables(
    left_name: str,
    left_bytes: bytes,
    right_name: str,
    right_bytes: bytes,
    key_col: str,
    value_col: str,
    threshold_pct: float = 5.0,
) -> Dict[str, Any]:
    l_headers, l_rows = _read_tabular_bytes(left_name, left_bytes)
    r_headers, r_rows = _read_tabular_bytes(right_name, right_bytes)

    if not l_headers or not r_headers:
        raise ValueError("上传的 CSV/Excel 文件为空或缺少表头。")

    pk = key_col if key_col in l_headers and key_col in r_headers else l_headers[0]
    vc = value_col if value_col in l_headers and value_col in r_headers else (l_headers[1] if len(l_headers) > 1 else l_headers[0])

    conn = duckdb.connect(":memory:")
    conn.execute("CREATE TABLE t_left (k VARCHAR, v_num DOUBLE, v_raw VARCHAR)")
    conn.execute("CREATE TABLE t_right (k VARCHAR, v_num DOUBLE, v_raw VARCHAR)")

    conn.executemany(
        "INSERT INTO t_left VALUES (?, ?, ?)",
        [(str(r.get(pk, "")).strip(), _to_float_or_none(r.get(vc)), str(r.get(vc, ""))) for r in l_rows],
    )
    conn.executemany(
        "INSERT INTO t_right VALUES (?, ?, ?)",
        [(str(r.get(pk, "")).strip(), _to_float_or_none(r.get(vc)), str(r.get(vc, ""))) for r in r_rows],
    )

    cur = conn.execute(
        """
        SELECT
            COALESCE(l.k, r.k) AS key_val,
            l.v_num AS left_num,
            r.v_num AS right_num,
            l.v_raw AS left_raw,
            r.v_raw AS right_raw,
            CASE
                WHEN r.k IS NULL THEN 'LEFT_ONLY'
                WHEN l.k IS NULL THEN 'RIGHT_ONLY'
                WHEN l.v_num IS NOT NULL AND r.v_num IS NOT NULL THEN
                    CASE WHEN ABS(l.v_num - r.v_num) > 0.0001 THEN 'VALUE_DIFF' ELSE 'MATCHED' END
                WHEN COALESCE(l.v_raw, '') <> COALESCE(r.v_raw, '') THEN 'VALUE_DIFF'
                ELSE 'MATCHED'
            END AS diff_type
        FROM t_left l
        FULL OUTER JOIN t_right r ON l.k = r.k
        ORDER BY key_val
        """
    )
    cols = [d[0] for d in cur.description]
    rows = [dict(zip(cols, row)) for row in cur.fetchall()]
    conn.close()

    matched = 0
    anomalies = 0
    for r in rows:
        if r["diff_type"] == "MATCHED":
            matched += 1
        if r["left_num"] is not None and r["right_num"] is not None:
            r["delta"] = round(r["left_num"] - r["right_num"], 2)
            r["variance_pct"] = (
                round((r["left_num"] - r["right_num"]) / r["right_num"] * 100.0, 2)
                if abs(r["right_num"]) > 1e-9
                else 0.0
            )
            if abs(r["variance_pct"]) > threshold_pct:
                anomalies += 1
        else:
            r["delta"] = None
            r["variance_pct"] = None
            if r["diff_type"] != "MATCHED":
                anomalies += 1

    return {
        "left_file": left_name,
        "right_file": right_name,
        "key_column": pk,
        "value_column": vc,
        "threshold_pct": threshold_pct,
        "total_rows": len(rows),
        "matched_count": matched,
        "diff_count": len(rows) - matched,
        "anomalies_count": anomalies,
        "match_rate_pct": round(matched / max(len(rows), 1) * 100.0, 1),
        "rows": rows,
    }


def render_markdown_to_docx(title: str, markdown_content: str) -> bytes:
    """Renders structured Markdown (headings, bullet lists, tables, paragraphs) into a styled Word .docx."""
    doc = Document()
    normal_style = doc.styles["Normal"]
    normal_style.font.name = "PingFang SC"
    normal_style.font.size = Pt(10.5)

    lines = markdown_content.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if not line:
            i += 1
            continue
        if line.startswith("# "):
            h = doc.add_heading(line[2:].strip(), level=1)
            for run in h.runs:
                run.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)
        elif line.startswith("## "):
            doc.add_heading(line[3:].strip(), level=2)
        elif line.startswith("### "):
            doc.add_heading(line[4:].strip(), level=3)
        elif line.startswith("|") and line.endswith("|"):
            table_lines = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                raw = lines[i].strip()
                if not re.match(r"^\|[\s:\-|]+\|$", raw):
                    cells = [c.strip().replace("**", "").replace("`", "") for c in raw.strip("|").split("|")]
                    table_lines.append(cells)
                i += 1
            if table_lines:
                col_cnt = max(len(r) for r in table_lines)
                tbl = doc.add_table(rows=len(table_lines), cols=col_cnt)
                tbl.style = "Table Grid"
                for r_idx, row_vals in enumerate(table_lines):
                    for c_idx in range(min(col_cnt, len(row_vals))):
                        cell = tbl.cell(r_idx, c_idx)
                        cell.text = row_vals[c_idx]
                        if r_idx == 0:
                            for p in cell.paragraphs:
                                for run in p.runs:
                                    run.bold = True
            continue
        elif line.startswith("- ") or re.match(r"^\d+\.\s", line):
            clean = re.sub(r"^(\-\s|\d+\.\s)", "", line).replace("**", "").replace("`", "")
            doc.add_paragraph(clean, style="List Bullet")
        else:
            doc.add_paragraph(line.replace("**", "").replace("`", ""))
        i += 1

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def export_mappings_to_xlsx(mappings: List[Dict[str, Any]]) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "IT-Mapping规范"
    headers = ["映射编号", "映射名称", "源表", "源字段", "目标表", "目标字段", "现行加工表达式", "推荐修复表达式", "关联政策条款", "当前状态", "负责人"]
    ws.append(headers)

    header_fill = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)
    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")

    for m in mappings:
        ws.append([
            m.get("id", ""),
            m.get("name", ""),
            m.get("source_table", ""),
            m.get("source_column", ""),
            m.get("target_table", ""),
            m.get("target_column", ""),
            m.get("transform_expr", ""),
            m.get("recommended_expr", ""),
            m.get("policy_ref", ""),
            m.get("status", ""),
            m.get("owner", ""),
        ])

    ws.freeze_panes = "A2"
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def export_detail_diffs_to_xlsx(diff_report: Dict[str, Any]) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "明细对账差异清单"
    headers = ["借据号(PK)", "客户名称", "差异类型", "新集市余额", "旧系统余额", "新集市欠息", "旧系统欠息", "新集市行业码", "旧系统行业码", "差异摘要"]
    ws.append(headers)

    header_fill = PatternFill(start_color="312E81", end_color="312E81", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)
    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font

    warn_fill = PatternFill(start_color="FEF2F2", end_color="FEF2F2", fill_type="solid")
    for r in diff_report.get("diff_rows", []):
        ws.append([
            r.get("xdjjh"),
            r.get("khmc"),
            r.get("diff_type"),
            r.get("new_dkye"),
            r.get("legacy_dkye"),
            r.get("new_qxje"),
            r.get("legacy_qxje"),
            r.get("new_industry"),
            r.get("legacy_industry"),
            r.get("diff_summary"),
        ])
        for col_idx in range(1, len(headers) + 1):
            ws.cell(row=ws.max_row, column=col_idx).fill = warn_fill

    ws.freeze_panes = "A2"
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
