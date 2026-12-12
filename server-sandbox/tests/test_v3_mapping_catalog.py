from __future__ import annotations

from pathlib import Path
from fastapi.testclient import TestClient

from app.main import create_app


def _create_sanitized_mapping_fixture(tmp_path: Path) -> Path:
    (tmp_path / "代码目录.csv").write_text(
        "码表编号,码表名称,排序号,代码,名称,上级代码,代码级别,特别说明,是否存值,启用日期\n"
        "A0001,币种,1,CNY,人民币,A0001,1,,是,42005\n"
        "A0001,币种,2,USD,美元,A0001,1,,是,42005\n"
        "G0086,关系类型,1,01,主对冲,G0086,1,,是,42005\n",
        encoding="utf-8-sig",
    )
    (tmp_path / "预约访谈（第一周）.csv").write_text(
        "序号,访谈内容,中软负责人,任务计划开始时间,任务计划结束时间,预约日期,预约时间,预约地点,预约部门,预约人\n"
        "1,存款账户信息表,顾问A,2026-04-13,2026-04-13,2026-04-10,14:00,2105,计划财务部,测试人员\n",
        encoding="utf-8-sig",
    )
    (tmp_path / "演示存款账户信息表.csv").write_text(
        "编号,字段名称,类型,主键,是否可空,中文名称,值域,值域链接,使用位置,过滤条件,源系统,表中文名称,表英文名称,字段中文名称,字段英文名称,加工逻辑,备注,访谈纪要\n"
        "1,DATA_DATE,INT,pk,f,数据日期,,,EAST5.0:对公存款分户账,来源表: D_DEP_ACCT A,,,,,a.DATA_DATE,当期数据日期,,\n"
        "2,ACCT_NUM,VARCHAR2(40),pk,f,账号,,,CBRC:G15,EAST5.0:对公存款分户账,,DWD,存款表,D_DEP_ACCT A,账号,a.ACCT_NO,直取,,\n"
        "3,CURR_CD,VARCHAR2(10),,f,币种,参见码表 A0001_币种,查看代码,CBRC:G15,,DWD,存款表,D_DEP_ACCT A,币种,a.CCY,直取,,\n"
        "4,ORG_NUM,VARCHAR2(12),,f,机构号,,,CBRC:G01,,,,,,,默认'C0001',,\n"
        "5,EXT_FLAG,CHAR(1),,t,待确认扩展字段,,,新CAR:L1_G4B-3(C),,,,,,,,,\n",
        encoding="utf-8-sig",
    )
    return tmp_path


def test_v3_mount_catalog_etl_and_synth_validation(tmp_path: Path):
    fixture_dir = _create_sanitized_mapping_fixture(tmp_path)
    client = TestClient(create_app())

    # 1. Mount local mapping directory
    res = client.post("/api/mapping-catalog/mount", json={"dir_path": str(fixture_dir)})
    assert res.status_code == 200
    summary = res.json()
    assert summary["mounted"] is True
    assert summary["total_tables"] == 1
    assert summary["total_fields"] == 5
    assert summary["total_mapped_fields"] == 4
    assert summary["code_tables_loaded"] == 2
    assert summary["total_interviews"] == 1
    assert "EAST5.0" in summary["regime_matrix"]

    # 2. List & inspect table detail with code catalog enrichment
    tbls = client.get("/api/mapping-catalog/tables?regime=EAST5.0").json()
    assert len(tbls["tables"]) == 1
    detail = client.get("/api/mapping-catalog/tables/演示存款账户信息表").json()
    curr_field = next(f for f in detail["fields"] if f["field_name"] == "CURR_CD")
    assert len(curr_field["code_values_preview"]) == 2

    # 3. Generate production ETL SQL
    etl = client.post("/api/mapping-catalog/tables/演示存款账户信息表/generate-etl").json()
    assert "INSERT OVERWRITE TABLE" in etl["sql_code"]
    assert etl["todo_count"] == 1

    # 4. Dictionary-backed DuckDB synthetic data validation
    synth = client.post("/api/mapping-catalog/tables/演示存款账户信息表/synth-validate").json()
    assert synth["rows_generated"] == 8
    assert "CREATE TABLE" in synth["ddl"]
    # Intentional domain violation row caught by DuckDB check
    domain_chk = next(c for c in synth["checks"] if "代码目录值域校验" in c["rule"])
    assert domain_chk["status"] == "FAIL"
    assert domain_chk["failed_rows"] >= 1

    # 5. Weekly report incorporates mounted catalog stats
    wk = client.get("/api/docs/weekly").json()
    assert "企业级 IT-Mapping 资产库进度" in wk["markdown_content"]
