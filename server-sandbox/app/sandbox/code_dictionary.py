from __future__ import annotations

from typing import Any, Dict, List

from app.sandbox.mapping_catalog import MappingCatalogEngine


BUILTIN_CODE_TABLES: List[Dict[str, Any]] = [
    {
        "code_table_id": "A0001",
        "name": "币种代码 (ISO 4217)",
        "regime": "1104 / EAST 5.0 / 人行金数",
        "values": [
            {"code": "CNY", "label": "人民币"},
            {"code": "USD", "label": "美元"},
            {"code": "EUR", "label": "欧元"},
            {"code": "HKD", "label": "港元"},
            {"code": "JPY", "label": "日元"},
        ],
    },
    {
        "code_table_id": "C0001",
        "name": "客户证件类型代码",
        "regime": "EAST 5.0 / 二代征信",
        "values": [
            {"code": "21", "label": "组织机构代码证"},
            {"code": "22", "label": "营业执照"},
            {"code": "236", "label": "统一社会信用代码"},
            {"code": "10", "label": "居民身份证"},
            {"code": "2XZ", "label": "其他对公证件"},
        ],
    },
    {
        "code_table_id": "G0012",
        "name": "国民经济行业分类 (GB/T 4754-2026 增补)",
        "regime": "1104 / EAST 5.0 / 绿色信贷",
        "values": [
            {"code": "A0110", "label": "谷物种植"},
            {"code": "C3910", "label": "计算机制造"},
            {"code": "C3985", "label": "新能源与储能电池制造 (2026新增)"},
            {"code": "E4810", "label": "铁路、道路、隧道和桥梁工程建筑"},
            {"code": "F5100", "label": "批发业"},
            {"code": "I6510", "label": "软件开发"},
            {"code": "K7010", "label": "房地产开发经营"},
        ],
    },
    {
        "code_table_id": "G0025",
        "name": "贷款五级分类标准代码",
        "regime": "1104 / EAST 5.0 / 风险分类办法",
        "values": [
            {"code": "1", "label": "正常类"},
            {"code": "2", "label": "关注类"},
            {"code": "3", "label": "次级类 (逾期>90天底线)"},
            {"code": "4", "label": "可疑类 (逾期>270天底线)"},
            {"code": "5", "label": "损失类 (逾期>360天底线)"},
        ],
    },
    {
        "code_table_id": "G0040",
        "name": "企业规模划分标准 (工信部联企业〔2011〕300号)",
        "regime": "1104 / 人行金数 / 普惠金融",
        "values": [
            {"code": "LARGE", "label": "大型企业"},
            {"code": "MID", "label": "中型企业"},
            {"code": "SMALL", "label": "小型企业"},
            {"code": "MICRO", "label": "微型企业"},
            {"code": "RETAIL", "label": "个人/个体工商户"},
        ],
    },
    {
        "code_table_id": "G0086",
        "name": "CVA 对冲工具与主衍生合约关系类型",
        "regime": "新CAR / 资本管理",
        "values": [
            {"code": "01", "label": "单一名称CDS对冲"},
            {"code": "02", "label": "指数CDS对冲"},
            {"code": "03", "label": "利率互换对冲"},
        ],
    },
]


class CodeDictionaryExplorer:
    """Unified searchable regulatory code dictionary combining built-in banking standards + mounted 421-table catalog."""

    def __init__(self, catalog: MappingCatalogEngine) -> None:
        self.catalog = catalog

    def search(self, query: str = "", limit: int = 30) -> Dict[str, Any]:
        q = query.strip().lower()
        merged: Dict[str, Dict[str, Any]] = {t["code_table_id"]: dict(t) for t in BUILTIN_CODE_TABLES}

        for tid, entry in self.catalog.code_catalog.items():
            if tid not in merged:
                merged[tid] = {
                    "code_table_id": tid,
                    "name": entry.get("name", tid),
                    "regime": "已挂载代码目录.csv",
                    "values": entry.get("values", []),
                }

        results: List[Dict[str, Any]] = []
        for tid, t in merged.items():
            ds = self.catalog.ds_dict_mappings.get(tid)
            vals = t.get("values", [])
            matched_vals = [
                v for v in vals
                if not q or q in v["code"].lower() or q in v["label"].lower()
            ]
            header_match = not q or q in tid.lower() or q in t["name"].lower()
            if header_match or matched_vals:
                show_vals = vals if header_match else matched_vals
                whens = " ".join(f"WHEN '{v['code']}' THEN '{v['code']}'" for v in show_vals[:12])
                case_snippet = (
                    ds["case_sql"].format(col="src_col")
                    if ds and ds.get("case_sql")
                    else f"CASE src_col {whens} ELSE NULL END"
                )
                results.append(
                    {
                        "code_table_id": tid,
                        "name": t["name"],
                        "regime": t.get("regime", "通用"),
                        "value_count": len(vals),
                        "values": show_vals[:15],
                        "has_ds_mapping": bool(ds),
                        "case_sql_snippet": case_snippet,
                    }
                )

        results.sort(key=lambda x: (0 if x["has_ds_mapping"] else 1, x["code_table_id"]))
        return {
            "query": query,
            "total_catalog_tables": len(merged),
            "matched_tables": len(results),
            "items": results[:limit],
        }
