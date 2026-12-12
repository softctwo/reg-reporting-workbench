from __future__ import annotations

import csv
from typing import Any, Dict, List


TRACKED_ATTRS = [
    ("类型", "数据类型"),
    ("主键", "主键标识"),
    ("是否可空", "可空约束"),
    ("值域", "值域码表"),
    ("表英文名称", "源表英文名"),
    ("字段英文名称", "源字段英文名"),
    ("加工逻辑", "加工逻辑"),
    ("使用位置", "监管使用位置"),
]


def _decode_csv_rows(content: bytes) -> Dict[str, Dict[str, str]]:
    text = ""
    for enc in ("utf-8-sig", "utf-8", "gb18030", "gbk"):
        try:
            text = content.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    if not text:
        text = content.decode("utf-8", errors="replace")

    reader = csv.DictReader(text.splitlines())
    out: Dict[str, Dict[str, str]] = {}
    for r in reader:
        cleaned = {(k.strip() if k else ""): (v.strip() if isinstance(v, str) else "") for k, v in r.items()}
        fname = cleaned.get("字段名称", "").strip()
        if fname:
            out[fname] = cleaned
    return out


def diff_mapping_csv_bytes(
    old_name: str,
    old_bytes: bytes,
    new_name: str,
    new_bytes: bytes,
) -> Dict[str, Any]:
    old_map = _decode_csv_rows(old_bytes)
    new_map = _decode_csv_rows(new_bytes)

    if not old_map or not new_map:
        raise ValueError("上传的 Mapping CSV 缺少标准「字段名称」列或内容为空。")

    old_keys = set(old_map.keys())
    new_keys = set(new_map.keys())

    added = [
        {
            "field_name": k,
            "cn_name": new_map[k].get("中文名称", ""),
            "data_type": new_map[k].get("类型", ""),
            "transform_logic": new_map[k].get("加工逻辑", ""),
        }
        for k in sorted(new_keys - old_keys)
    ]
    removed = [
        {
            "field_name": k,
            "cn_name": old_map[k].get("中文名称", ""),
            "data_type": old_map[k].get("类型", ""),
        }
        for k in sorted(old_keys - new_keys)
    ]

    modified: List[Dict[str, Any]] = []
    for k in sorted(old_keys & new_keys):
        o = old_map[k]
        n = new_map[k]
        changes = []
        for col_key, label in TRACKED_ATTRS:
            ov = o.get(col_key, "")
            nv = n.get(col_key, "")
            if ov != nv:
                changes.append({"attr": label, "before": ov or "(空)", "after": nv or "(空)"})
        if changes:
            modified.append(
                {
                    "field_name": k,
                    "cn_name": n.get("中文名称", "") or o.get("中文名称", ""),
                    "changes": changes,
                }
            )

    md_lines = [
        f"# IT-Mapping 跨版本变更对比报告",
        f"- **旧版本**：`{old_name}`（{len(old_keys)} 字段）",
        f"- **新版本**：`{new_name}`（{len(new_keys)} 字段）",
        f"- **变更概览**：新增 `{len(added)}` 个字段 ｜ 删除 `{len(removed)}` 个字段 ｜ 修改 `{len(modified)}` 个字段",
        "",
    ]
    if added:
        md_lines.append("## 新增字段")
        for a in added:
            md_lines.append(f"- `{a['field_name']}` ({a['cn_name']}): `{a['data_type']}` — 逻辑: {a['transform_logic'] or '待补充'}")
    if removed:
        md_lines.append("\n## 删除字段")
        for r in removed:
            md_lines.append(f"- `{r['field_name']}` ({r['cn_name']})")
    if modified:
        md_lines.append("\n## 属性与加工逻辑变更")
        for m in modified:
            desc = "；".join(f"{c['attr']}: `{c['before']}` → `{c['after']}`" for c in m["changes"])
            md_lines.append(f"- `{m['field_name']}` ({m['cn_name']}): {desc}")

    return {
        "old_file": old_name,
        "new_file": new_name,
        "old_field_count": len(old_keys),
        "new_field_count": len(new_keys),
        "added_count": len(added),
        "removed_count": len(removed),
        "modified_count": len(modified),
        "added_fields": added,
        "removed_fields": removed,
        "modified_fields": modified,
        "markdown_summary": "\n".join(md_lines),
    }
