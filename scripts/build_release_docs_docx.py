#!/usr/bin/env python3
"""
RegPilot 4.0 (SDD v150.0 LTS) — 标准产品发版交付文档 Word (.docx) 批量生成与打包脚本
将 docs/release-v150/*.md 与 docs/BANK_POC_PLAYBOOK.md 转换为标准 Word 文档并打包为 .zip。
"""
from __future__ import annotations

import io
import zipfile
from pathlib import Path

from docx import Document


def markdown_to_docx_bytes(md_text: str) -> bytes:
    doc = Document()
    in_code = False
    code_lines = []
    for raw in md_text.splitlines():
        line = raw.rstrip()
        if line.startswith("```"):
            if in_code:
                doc.add_paragraph("\n".join(code_lines))
                code_lines = []
                in_code = False
            else:
                in_code = True
            continue
        if in_code:
            code_lines.append(line)
            continue
        if not line.strip() or line.strip() == "---":
            continue
        if line.startswith("# "):
            doc.add_heading(line[2:].strip(), level=1)
        elif line.startswith("## "):
            doc.add_heading(line[3:].strip(), level=2)
        elif line.startswith("### "):
            doc.add_heading(line[4:].strip(), level=3)
        elif line.startswith("- ") or line.startswith("* "):
            doc.add_paragraph(line[2:].strip(), style="List Bullet")
        else:
            doc.add_paragraph(line.strip())

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    rel_dir = root / "docs" / "release-v150"
    md_files = sorted(rel_dir.glob("*.md"))
    poc = root / "docs" / "BANK_POC_PLAYBOOK.md"
    if poc.exists():
        md_files.append(poc)

    out_dir = root / "docs" / "release-v150" / "dist"
    out_dir.mkdir(parents=True, exist_ok=True)
    zip_path = out_dir / "RegPilot_v150_LTS_Release_Docs_Bundle.zip"

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for md in md_files:
            text = md.read_text(encoding="utf-8")
            docx_bytes = markdown_to_docx_bytes(text)
            docx_name = md.stem + ".docx"
            (out_dir / docx_name).write_bytes(docx_bytes)
            zf.writestr(f"docx/{docx_name}", docx_bytes)
            zf.writestr(f"markdown/{md.name}", text)

    print(f"[PASS] Generated {len(md_files)} Word (.docx) release documents -> {zip_path} ({zip_path.stat().st_size // 1024} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
