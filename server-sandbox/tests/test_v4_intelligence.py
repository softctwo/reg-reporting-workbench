from __future__ import annotations

import io
import zipfile
from pathlib import Path
from fastapi.testclient import TestClient

from app.main import create_app


def _create_v4_fixture(tmp_path: Path) -> Path:
    (tmp_path / "DS字典映射.csv").write_text(
        "1001证件类型-C0001证件类型,Unnamed: 1,Unnamed: 2,Unnamed: 3\n"
        "源字典码值中文,源字典码值,目标字典码值,目标字典码值中文\n"
        "组织机构代码,X,21,组织机构代码证\n"
        "社会信用代码,Y,236,统一社会信用代码\n",
        encoding="utf-8-sig",
    )
    (tmp_path / "标杆客户表.csv").write_text(
        "编号,字段名称,类型,主键,是否可空,中文名称,值域,值域链接,使用位置,过滤条件,源系统,表中文名称,表英文名称,字段中文名称,字段英文名称,加工逻辑\n"
        "1,CUST_ID,VARCHAR(30),pk,f,客户号,,,CBRC:G01,,DWD,客户主表,D_CUST_BASE A,客户号,a.CUST_NO,直取\n"
        "2,CERT_TYPE,VARCHAR(10),,f,证件类型,参见码表 C0001_证件类型,,EAST5.0:客户表,,DWD,客户主表,D_CUST_BASE A,证件类型,a.CERT_CD,直取\n",
        encoding="utf-8-sig",
    )
    (tmp_path / "待补全业务表.csv").write_text(
        "编号,字段名称,类型,主键,是否可空,中文名称,值域,值域链接,使用位置,过滤条件,源系统,表中文名称,表英文名称,字段中文名称,字段英文名称,加工逻辑\n"
        "1,CUST_ID,VARCHAR(30),pk,f,客户号,,,EAST5.0:业务表,,,,,,,\n"
        "2,CERT_TYPE,VARCHAR(10),,f,证件类型,参见码表 C0001_证件类型,,CBRC:G15,,,,,,,\n",
        encoding="utf-8-sig",
    )
    return tmp_path


def test_v4_ds_dict_zip_bundle_ai_recommendations_impact_and_persistence(tmp_path: Path):
    m_dir = tmp_path / "mappings"
    m_dir.mkdir(exist_ok=True)
    fixture_dir = _create_v4_fixture(m_dir)
    db_file = tmp_path / "state.db"

    client = TestClient(create_app(db_path=db_file))
    summary = client.post("/api/mapping-catalog/mount", json={"dir_path": str(fixture_dir)}).json()
    assert summary["ds_dict_mappings_loaded"] == 1

    # 1. Batch ZIP bundle export contains SQLs and gap_report.xlsx
    zip_res = client.get("/api/mapping-catalog/export-bundle.zip?regime=EAST5.0")
    assert zip_res.status_code == 200
    zf = zipfile.ZipFile(io.BytesIO(zip_res.content))
    names = zf.namelist()
    assert "gap_report.xlsx" in names
    assert any(n.startswith("etl/") and n.endswith(".sql") for n in names)

    # 2. AI Auto-Mapping recommendations for unmapped table
    recs = client.get("/api/mapping-catalog/tables/待补全业务表/recommendations").json()
    assert recs["unmapped_total"] == 2
    assert recs["recommended_count"] == 2
    cert_rec = next(r for r in recs["recommendations"] if r["field_name"] == "CERT_TYPE")
    assert "WHEN 'X' THEN '21'" in cert_rec["transform_logic"]

    # 3. Adopt recommendations -> coverage jumps from 0% to 100%
    adopted = client.post(
        "/api/mapping-catalog/tables/待补全业务表/adopt",
        json={"items": recs["recommendations"]},
    ).json()
    assert adopted["adopted_count"] == 2
    assert adopted["coverage_pct"] == 100.0

    # 4. ODS source table impact analysis
    impact = client.get("/api/mapping-catalog/impact?query=D_CUST_BASE").json()
    assert impact["impacted_rdm_count"] == 2
    assert "EAST5.0" in impact["impacted_regimes"]

    # 5. Persistence across server restart (new app instance with same SQLite db_file)
    client2 = TestClient(create_app(db_path=db_file))
    sum2 = client2.get("/api/mapping-catalog/summary").json()
    assert sum2["mounted"] is True
    detail2 = client2.get("/api/mapping-catalog/tables/待补全业务表").json()
    assert detail2["coverage_pct"] == 100.0
