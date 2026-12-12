from __future__ import annotations

import io
import zipfile
from pathlib import Path
from fastapi.testclient import TestClient

from app.main import create_app


def test_v7_nl2sql_interview_kit_readiness_and_full_delivery_kit(tmp_path: Path):
    client = TestClient(create_app(db_path=tmp_path / "v7.db"))

    # 1. NL2SQL natural language banking question -> DuckDB masked execution
    nl = client.post(
        "/api/sandbox/sql/nl2sql",
        json={"question": "查一下逾期超过90天但五级分类不是不良的贷款客户", "execute": True, "mask_pii": True},
    )
    assert nl.status_code == 200
    nl_data = nl.json()
    assert "overdue_days > 90" in nl_data["sql"]
    assert nl_data["execution"]["total_rows"] == 1
    assert "****" in nl_data["execution"]["rows"][0]["cust_name"]

    # 2. Bank Department Interview Kit (JSON + Word .docx)
    kit = client.get("/api/docs/interview-kit").json()
    assert kit["department_count"] >= 3
    assert "风险管理部" in kit["markdown_content"]
    kit_docx = client.get("/api/docs/interview-kit/export?format=docx")
    assert kit_docx.status_code == 200
    assert kit_docx.content[:4] == b"PK\x03\x04"

    # 3. Project Delivery Readiness Score
    rd = client.get("/api/project/readiness").json()
    assert 0 <= rd["score"] <= 100
    assert len(rd["dimensions"]) == 5

    # 4. One-Click Full Project Delivery Kit (.zip with 11 artifacts)
    full_zip = client.get("/api/delivery/full-kit.zip")
    assert full_zip.status_code == 200
    zf = zipfile.ZipFile(io.BytesIO(full_zip.content))
    names = zf.namelist()
    assert len(names) == 11
    assert "01_业务需求分析说明书_BRD.docx" in names
    assert "05_分部门业务调研访谈提纲.docx" in names
    assert "06_标准监管报送报文包_EAST5_1104_金数.zip" in names
    assert "07_生产部署脚本_deploy.sh" in names
    assert "08_沙箱操作合规审计账本.json" in names
