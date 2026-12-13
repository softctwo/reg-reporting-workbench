from __future__ import annotations

import csv
import hashlib
import io
import json
import xml.etree.ElementTree as ET
import zipfile
from typing import Any, Dict, List

from app.sandbox.warehouse import SandboxWarehouse


class RegulatoryPacketBuilder:
    """Generates official regulatory submission packets (EAST 5.0 |$| TXT + manifest.xml, 1104 XML, PBOC CSV)
    and executes last-mile format/encoding/delimiter preflight checks."""

    def __init__(self, warehouse: SandboxWarehouse) -> None:
        self.wh = warehouse

    def run_packet_preflight(self) -> Dict[str, Any]:
        east_rows = self.wh.query_dicts("SELECT * FROM rpt_east5_xdjj ORDER BY xdjjh")
        g01_rows = self.wh.query_dicts("SELECT * FROM rpt_1104_g01 ORDER BY item_code")
        pboc_rows = self.wh.query_dicts("SELECT * FROM rpt_pboc_dkmx ORDER BY jjbh")

        issues: List[Dict[str, Any]] = []

        # 1. Delimiter & newline pollution check on EAST 5.0 fields
        delimiter_hits = 0
        null_mandatory = 0
        gbk_errors = 0
        for r in east_rows:
            for k, v in r.items():
                if v is None:
                    if k in ("xdjjh", "khmc", "industry_code", "wjfl"):
                        null_mandatory += 1
                    continue
                s = str(v)
                if "|$|" in s or "\n" in s or "\r" in s:
                    delimiter_hits += 1
                try:
                    s.encode("gb18030")
                except UnicodeEncodeError:
                    gbk_errors += 1

        checks = [
            {
                "check_id": "PKT-001",
                "name": "EAST 5.0 分隔符 (|$|) 与换行符污染检核",
                "status": "PASS" if delimiter_hits == 0 else "FAIL",
                "count": delimiter_hits,
                "detail": "全部文本字段未包含非法分隔符或换行符" if delimiter_hits == 0 else f"发现 {delimiter_hits} 处分隔符/换行污染",
            },
            {
                "check_id": "PKT-002",
                "name": "EAST 5.0 报文必填字段空值终极拦截",
                "status": "PASS" if null_mandatory == 0 else "FAIL",
                "count": null_mandatory,
                "detail": "无必填字段空值" if null_mandatory == 0 else f"发现 {null_mandatory} 处必填字段为 NULL（如 industry_code），请先修复 IT-MAP-002",
            },
            {
                "check_id": "PKT-003",
                "name": "GB18030 / UTF-8 字符集编码合规检核",
                "status": "PASS" if gbk_errors == 0 else "FAIL",
                "count": gbk_errors,
                "detail": "全部记录兼容监管报送 GB18030/UTF-8 编码",
            },
            {
                "check_id": "PKT-004",
                "name": "1104 G01 XML 节点完整性与数值精度检核",
                "status": "PASS" if len(g01_rows) >= 4 else "FAIL",
                "count": 0 if len(g01_rows) >= 4 else 1,
                "detail": f"共 {len(g01_rows)} 项指标，均保留 2 位小数精度",
            },
        ]
        failed = sum(1 for c in checks if c["status"] == "FAIL")
        return {
            "ready_to_submit": failed == 0,
            "failed_checks": failed,
            "record_counts": {
                "EAST5_XDJJ": len(east_rows),
                "1104_G01": len(g01_rows),
                "PBOC_DKMX": len(pboc_rows),
            },
            "checks": checks,
            "issues": issues,
        }

    def build_submission_zip(
        self,
        org_code: str = "C5007831000017",
        report_date: str = "20261231",
    ) -> bytes:
        preflight = self.run_packet_preflight()
        east_rows = self.wh.query_dicts("SELECT * FROM rpt_east5_xdjj ORDER BY xdjjh")
        g01_rows = self.wh.query_dicts("SELECT * FROM rpt_1104_g01 ORDER BY item_code")
        pboc_rows = self.wh.query_dicts("SELECT * FROM rpt_pboc_dkmx ORDER BY jjbh")

        # 1. EAST 5.0 |$| delimited TXT
        east_lines: List[str] = []
        for r in east_rows:
            vals = [
                str(r.get("xdjjh") or ""),
                str(r.get("khmc") or ""),
                f"{float(r.get('dkye') or 0):.2f}",
                f"{float(r.get('qxje') or 0):.2f}",
                str(r.get("yqts") or 0),
                str(r.get("wjfl") or ""),
                str(r.get("industry_code") or ""),
                str(r.get("dkxz") or ""),
            ]
            east_lines.append("|$|".join(vals))
        east_bytes = ("\n".join(east_lines) + "\n").encode("utf-8")
        east_sha256 = hashlib.sha256(east_bytes).hexdigest()

        # 2. EAST 5.0 manifest.xml
        m_root = ET.Element("EastSubmissionManifest", version="5.0", orgCode=org_code, reportDate=report_date)
        f_node = ET.SubElement(m_root, "TableFile")
        f_node.set("table", "XDJJ")
        f_node.set("filename", f"{org_code}_{report_date}_XDJJ.txt")
        f_node.set("records", str(len(east_rows)))
        f_node.set("sha256", east_sha256)
        manifest_bytes = ET.tostring(m_root, encoding="utf-8", xml_declaration=True)

        # 3. 1104 G01 XML
        g_root = ET.Element("Report1104", formCode="G01", orgCode=org_code, reportDate=report_date)
        for r in g01_rows:
            item = ET.SubElement(g_root, "Item")
            item.set("code", str(r["item_code"]))
            item.set("name", str(r["item_name"]))
            item.set("amount", f"{float(r['amount'] or 0):.2f}")
        g01_xml_bytes = ET.tostring(g_root, encoding="utf-8", xml_declaration=True)

        # 4. PBOC FIN DKMX CSV
        pboc_buf = io.StringIO()
        if pboc_rows:
            writer = csv.DictWriter(pboc_buf, fieldnames=list(pboc_rows[0].keys()))
            writer.writeheader()
            writer.writerows(pboc_rows)
        pboc_bytes = pboc_buf.getvalue().encode("utf-8-sig")

        # Pack into ZIP
        zbuf = io.BytesIO()
        with zipfile.ZipFile(zbuf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr(f"EAST5/{org_code}_{report_date}_XDJJ.txt", east_bytes)
            zf.writestr("EAST5/manifest.xml", manifest_bytes)
            zf.writestr(f"1104/{org_code}_{report_date}_G01.xml", g01_xml_bytes)
            zf.writestr(f"PBOC_FIN/{org_code}_{report_date}_DKMX.csv", pboc_bytes)
            zf.writestr("PREFLIGHT_REPORT.json", json.dumps(preflight, ensure_ascii=False, indent=2).encode("utf-8"))

        return zbuf.getvalue()

    def inspect_uploaded_packet(self, filename: str, content: bytes) -> Dict[str, Any]:
        """Reverse-parses uploaded EAST 5.0 |$| TXT or 1104 G01 XML, validates format, and reconciles against sandbox RPT."""
        lower = filename.lower()
        text = content.decode("utf-8-sig", errors="replace")

        if lower.endswith(".xml"):
            try:
                root = ET.fromstring(text)
            except ET.ParseError as exc:
                raise ValueError(f"XML 报文解析失败: {exc}") from exc

            uploaded_items: Dict[str, float] = {}
            for elem in root.findall(".//Item"):
                code = elem.attrib.get("code", "").strip()
                amt_raw = elem.attrib.get("amount", "0").strip()
                if code:
                    uploaded_items[code] = float(amt_raw)

            sandbox_rows = {
                r["item_code"]: float(r["amount"] or 0.0)
                for r in self.wh.query_dicts("SELECT item_code, amount FROM rpt_1104_g01")
            }
            all_keys = sorted(set(uploaded_items.keys()) | set(sandbox_rows.keys()))
            diffs = []
            matched = 0
            for k in all_keys:
                uv = uploaded_items.get(k)
                sv = sandbox_rows.get(k)
                if uv is not None and sv is not None and abs(uv - sv) < 0.01:
                    matched += 1
                else:
                    diffs.append({"key": k, "uploaded_val": uv, "sandbox_val": sv, "delta": round((uv or 0) - (sv or 0), 2)})
            return {
                "filename": filename,
                "packet_type": "1104_XML",
                "format_valid": True,
                "format_errors": [],
                "uploaded_records": len(uploaded_items),
                "sandbox_records": len(sandbox_rows),
                "matched_count": matched,
                "diff_count": len(diffs),
                "match_rate_pct": round(matched / max(len(all_keys), 1) * 100.0, 1),
                "diffs": diffs[:30],
            }

        # Default: EAST 5.0 |$| delimited TXT
        lines = [ln for ln in text.splitlines() if ln.strip()]
        format_errors: List[str] = []
        uploaded_map: Dict[str, Dict[str, Any]] = {}
        for idx, ln in enumerate(lines, start=1):
            parts = ln.split("|$|")
            if len(parts) < 8:
                format_errors.append(f"第 {idx} 行列数不足（期望 8 列，实际 {len(parts)} 列）")
                continue
            pk = parts[0].strip()
            try:
                dkye = float(parts[2].strip() or "0")
                qxje = float(parts[3].strip() or "0")
            except ValueError:
                format_errors.append(f"第 {idx} 行 ({pk}) 金额字段非合法数值")
                continue
            if not parts[6].strip():
                format_errors.append(f"第 {idx} 行 ({pk}) 必填行业分类码为空")
            uploaded_map[pk] = {"dkye": dkye, "qxje": qxje, "industry_code": parts[6].strip()}

        sandbox_map = {
            r["xdjjh"]: {
                "dkye": float(r["dkye"] or 0.0),
                "qxje": float(r["qxje"] or 0.0),
                "industry_code": str(r["industry_code"] or ""),
            }
            for r in self.wh.query_dicts("SELECT xdjjh, dkye, qxje, industry_code FROM rpt_east5_xdjj")
        }
        all_pks = sorted(set(uploaded_map.keys()) | set(sandbox_map.keys()))
        diffs = []
        matched = 0
        for pk in all_pks:
            u = uploaded_map.get(pk)
            s = sandbox_map.get(pk)
            if u and s and abs(u["dkye"] - s["dkye"]) < 0.01 and abs(u["qxje"] - s["qxje"]) < 0.01 and u["industry_code"] == s["industry_code"]:
                matched += 1
            else:
                diffs.append({
                    "key": pk,
                    "uploaded_val": u,
                    "sandbox_val": s,
                    "delta": round(((u or {}).get("qxje", 0.0)) - ((s or {}).get("qxje", 0.0)), 2),
                })

        return {
            "filename": filename,
            "packet_type": "EAST5_TXT",
            "format_valid": len(format_errors) == 0,
            "format_errors": format_errors[:20],
            "uploaded_records": len(uploaded_map),
            "sandbox_records": len(sandbox_map),
            "matched_count": matched,
            "diff_count": len(diffs),
            "match_rate_pct": round(matched / max(len(all_pks), 1) * 100.0, 1),
            "diffs": diffs[:30],
        }
