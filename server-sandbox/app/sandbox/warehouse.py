from __future__ import annotations

from typing import Any, Dict, List, Optional
import copy
import duckdb


DEFAULT_POLICIES: List[Dict[str, Any]] = [
    {
        "id": "POL-2026-NFRA-089",
        "regime": "1104 / EAST 5.0",
        "doc_no": "金规〔2026〕89号",
        "title": "关于进一步规范银行业金融机构普惠小微、绿色信贷及资产风险分类监管报送的通知",
        "effective_date": "2026-12-31",
        "authority": "国家金融监督管理总局",
        "status": "已解读",
        "raw_text": (
            "各银保监局、各商业银行：\n"
            "一、严格落实《商业银行金融资产风险分类办法》，对本金、利息或收益逾期超过90天的金融资产，"
            "应当至少归为次级类，严禁在 1104 报表及 EAST 5.0 借据明细中仍以正常类或关注类报送。\n"
            "二、普惠型小微企业贷款统计口径（1104 G01_205 及人行金数 DKMX）须严格剔除地方政府融资平台关联企业，"
            "单户授信总额1000万元以下口径须与信贷合同台账保持一致，月度环比波动超过5%须提交专项说明。\n"
            "三、EAST 5.0 贷款借据表（XDJJ）自2026年Q4起启用新版国民经济行业分类码（新增新能源与储能制造 C3985），"
            "各行须同步更新 RDM 集市码值映射，禁止行业分类字段空值报送。\n"
            "四、EAST 5.0 欠息金额（QXJE）须完整涵盖表内欠息与表外欠息合计数；委托贷款须纳入 EAST 5.0 明细台账，"
            "并在跨制度校验中清晰留痕与 1104 表内各项贷款的口径差额。"
        ),
        "clauses": [
            {
                "clause_id": "CL-001",
                "change_type": "口径收紧",
                "impact_level": "高",
                "target_tables": ["rpt_1104_g01", "rpt_east5_xdjj"],
                "summary": "逾期超过90天金融资产强制至少下迁至次级类，严禁关注/正常类报送。",
                "action_required": "在合规分析引擎配置逾期>90天五级分类强检核规则并定位违规借据。",
            },
            {
                "clause_id": "CL-002",
                "change_type": "口径修改",
                "impact_level": "高",
                "target_tables": ["rpt_1104_g01", "rpt_pboc_dkmx"],
                "summary": "普惠小微贷款统计剔除城投融资平台关联企业，环比超±5%须异动说明。",
                "action_required": "修正 RDM 普惠小微判定逻辑并在初始化与历史比对中监控波动率。",
            },
            {
                "clause_id": "CL-003",
                "change_type": "码值新增",
                "impact_level": "中",
                "target_tables": ["rdm_loan_detail", "rpt_east5_xdjj"],
                "summary": "启用新版国标行业码 C3985（新能源储能制造），禁止行业码空值。",
                "action_required": "更新 IT-MAP-002 行业码 CASE 映射并重跑 ETL 造数验证。",
            },
            {
                "clause_id": "CL-004",
                "change_type": "加工补齐",
                "impact_level": "高",
                "target_tables": ["rdm_loan_detail", "rpt_east5_xdjj"],
                "summary": "EAST 5.0 欠息金额需汇总表内欠息 + 表外欠息；明确委托贷款跨制度口径差额。",
                "action_required": "修复 IT-MAP-001 欠息表达式并在跨制度校验中核对委托贷款差额。",
            },
        ],
    },
    {
        "id": "POL-2026-PBOC-041",
        "regime": "PBOC_FIN",
        "doc_no": "银办发〔2026〕41号",
        "title": "中国人民银行关于加强金融基础数据与1104/EAST跨制度数据一致性核验的通知",
        "effective_date": "2026-12-31",
        "authority": "中国人民银行调查统计司",
        "status": "已解读",
        "raw_text": (
            "各银行业金融机构：\n"
            "一、金融机构报送的金融基础数据贷款明细（DKMX）贷款余额合计，须与 EAST 5.0 贷款借据表（XDJJ）保持一致；\n"
            "二、绿色信贷余额及普惠小微余额在人行金数与 1104 报表间须建立自动化跨制度校验，差异超容忍度须逐笔归因。"
        ),
        "clauses": [
            {
                "clause_id": "CL-005",
                "change_type": "跨制度强制校验",
                "impact_level": "高",
                "target_tables": ["rpt_pboc_dkmx", "rpt_east5_xdjj", "rpt_1104_g01"],
                "summary": "建立人行金数 DKMX、EAST 5.0 XDJJ 与 1104 G01 自动化跨制度余额勾稽。",
                "action_required": "启用 XREG-001 ~ XREG-004 跨制度校验规则并固化归因报告。",
            }
        ],
    },
]

DEFAULT_MAPPINGS: List[Dict[str, Any]] = [
    {
        "id": "IT-MAP-001",
        "name": "核心贷款账务 -> RDM贷款明细宽表 (欠息与余额加工)",
        "source_table": "ods_core_loan_acct",
        "target_table": "rdm_loan_detail",
        "target_column": "total_int_due",
        "source_column": "on_bs_int_due, off_bs_int_due",
        "transform_expr": "COALESCE(a.on_bs_int_due, 0)",
        "recommended_expr": "COALESCE(a.on_bs_int_due, 0) + COALESCE(a.off_bs_int_due, 0)",
        "join_condition": "ods_core_loan_acct a LEFT JOIN ods_cms_contract c ON a.contract_id = c.contract_id",
        "status": "存在缺陷(遗漏表外欠息)",
        "owner": "张伟(ETL实施顾问)",
        "policy_ref": "CL-004",
    },
    {
        "id": "IT-MAP-002",
        "name": "信贷合同行业码 -> RDM标准行业分类码 (国标码值映射)",
        "source_table": "ods_cms_contract",
        "target_table": "rdm_loan_detail",
        "target_column": "industry_code",
        "source_column": "src_industry_code",
        "transform_expr": (
            "CASE c.src_industry_code "
            "WHEN 'C3910' THEN 'C3910' WHEN 'F5100' THEN 'F5100' "
            "WHEN 'E4810' THEN 'E4810' WHEN 'I6510' THEN 'I6510' "
            "WHEN 'A0110' THEN 'A0110' WHEN 'K7010' THEN 'K7010' "
            "ELSE NULL END"
        ),
        "recommended_expr": (
            "CASE c.src_industry_code "
            "WHEN 'C3910' THEN 'C3910' WHEN 'C3985' THEN 'C3985' WHEN 'F5100' THEN 'F5100' "
            "WHEN 'E4810' THEN 'E4810' WHEN 'I6510' THEN 'I6510' "
            "WHEN 'A0110' THEN 'A0110' WHEN 'K7010' THEN 'K7010' "
            "ELSE 'Z9999' END"
        ),
        "join_condition": "ods_core_loan_acct a LEFT JOIN ods_cms_contract c ON a.contract_id = c.contract_id",
        "status": "存在缺陷(缺失C3985码值)",
        "owner": "李敏(数据实施顾问)",
        "policy_ref": "CL-003",
    },
    {
        "id": "IT-MAP-003",
        "name": "RDM贷款宽表 -> 1104 G01 资产负债表汇总 (表内口径)",
        "source_table": "rdm_loan_detail",
        "target_table": "rpt_1104_g01",
        "target_column": "amount",
        "source_column": "principal_bal",
        "transform_expr": "SUM(CASE WHEN loan_type = 'NORMAL' THEN principal_bal ELSE 0 END)",
        "recommended_expr": "SUM(CASE WHEN loan_type = 'NORMAL' AND NOT is_lgfv_related THEN principal_bal ELSE 0 END)",
        "join_condition": "GROUP BY regulatory_item",
        "status": "待复核(普惠口径含城投关联)",
        "owner": "张伟(ETL实施顾问)",
        "policy_ref": "CL-002",
    },
    {
        "id": "IT-MAP-004",
        "name": "RDM贷款宽表 -> EAST 5.0 贷款借据明细(XDJJ)",
        "source_table": "rdm_loan_detail",
        "target_table": "rpt_east5_xdjj",
        "target_column": "xdjjh, dkye, qxje, yqts, wjfl, industry_code, dkxz",
        "source_column": "loan_id, principal_bal, total_int_due, overdue_days, five_class, industry_code, loan_type",
        "transform_expr": "SELECT loan_id AS xdjjh, cust_name AS khmc, principal_bal AS dkye, total_int_due AS qxje, overdue_days AS yqts, five_class AS wjfl, industry_code, loan_type AS dkxz FROM rdm_loan_detail",
        "recommended_expr": "同现行映射(依赖上游 IT-MAP-001 与 IT-MAP-002 修复)",
        "join_condition": "DIRECT_MAP",
        "status": "已就绪",
        "owner": "李敏(数据实施顾问)",
        "policy_ref": "CL-003 / CL-004",
    },
    {
        "id": "IT-MAP-005",
        "name": "RDM贷款宽表 -> 人行金融基础数据贷款明细(DKMX)",
        "source_table": "rdm_loan_detail",
        "target_table": "rpt_pboc_dkmx",
        "target_column": "jjbh, dkye, is_inclusive_micro, is_green_credit",
        "source_column": "loan_id, principal_bal, is_inclusive_micro, is_green_credit",
        "transform_expr": "SELECT loan_id AS jjbh, principal_bal AS dkye, is_inclusive_micro, is_green_credit FROM rdm_loan_detail WHERE loan_type <> 'WRITEOFF'",
        "recommended_expr": "SELECT loan_id AS jjbh, principal_bal AS dkye, is_inclusive_micro, is_green_credit FROM rdm_loan_detail WHERE loan_type <> 'WRITEOFF'",
        "join_condition": "DIRECT_MAP",
        "status": "已就绪",
        "owner": "王强(测试工程师)",
        "policy_ref": "CL-005",
    },
]


class SandboxWarehouse:
    """In-memory DuckDB 3-layer regulatory reporting sandbox (ODS -> RDM -> RPT)."""

    def __init__(self) -> None:
        self.conn = duckdb.connect(database=":memory:")
        self.policies: List[Dict[str, Any]] = copy.deepcopy(DEFAULT_POLICIES)
        self.mappings: List[Dict[str, Any]] = copy.deepcopy(DEFAULT_MAPPINGS)
        self._init_schema_and_seed()

    def _init_schema_and_seed(self) -> None:
        c = self.conn
        c.execute(
            """
            CREATE TABLE ods_core_loan_acct (
                loan_id VARCHAR PRIMARY KEY,
                contract_id VARCHAR,
                cust_id VARCHAR,
                principal_bal DOUBLE,
                on_bs_int_due DOUBLE,
                off_bs_int_due DOUBLE,
                overdue_days INTEGER,
                five_class_code VARCHAR,
                loan_type VARCHAR,
                acct_status VARCHAR
            );
            CREATE TABLE ods_cms_contract (
                contract_id VARCHAR PRIMARY KEY,
                cust_id VARCHAR,
                cust_name VARCHAR,
                cust_scale VARCHAR,
                src_industry_code VARCHAR,
                is_inclusive_micro BOOLEAN,
                is_green_credit BOOLEAN,
                is_lgfv_related BOOLEAN
            );
            CREATE TABLE ods_gl_balance (
                subject_code VARCHAR PRIMARY KEY,
                subject_name VARCHAR,
                balance_amt DOUBLE
            );
            """
        )

        # 20 realistic banking loan records planting 5 real regulatory defects:
        # - LN20260005 & LN20260012: src_industry_code = 'C3985' -> NULL after unpatched IT-MAP-002 (Defect A)
        # - LN20260018: is_lgfv_related=True yet flagged is_inclusive_micro=True (+4.8M -> +14.8% spike in 1104 G01_205) (Defect B)
        # - LN20260009: off_bs_int_due = 42500.0 omitted by IT-MAP-001 vs legacy table (Defect C-1)
        # - LN20260020: loan_type='WRITEOFF', principal_bal=0.0 -> LEFT_ONLY in EAST5 vs legacy (Defect C-2)
        # - LN20260014: overdue_days=112 (>90) yet five_class_code='关注' -> High Compliance Risk (Defect D)
        # - LN20260015: loan_type='ENTRUST', principal_bal=12000000.0 -> Cross-regime 1104 vs EAST5 delta (Defect E)
        ods_loans = [
            ("LN20260001", "CT001", "CU001", 15000000.0, 0.0, 0.0, 0, "正常", "NORMAL", "ACTIVE"),
            ("LN20260002", "CT002", "CU002", 8500000.0, 0.0, 0.0, 0, "正常", "NORMAL", "ACTIVE"),
            ("LN20260003", "CT003", "CU003", 4200000.0, 0.0, 0.0, 0, "正常", "NORMAL", "ACTIVE"),
            ("LN20260004", "CT004", "CU004", 3800000.0, 0.0, 0.0, 0, "正常", "NORMAL", "ACTIVE"),
            ("LN20260005", "CT005", "CU005", 5200000.0, 0.0, 0.0, 0, "正常", "NORMAL", "ACTIVE"),
            ("LN20260006", "CT006", "CU006", 2600000.0, 0.0, 0.0, 0, "正常", "NORMAL", "ACTIVE"),
            ("LN20260007", "CT007", "CU007", 9400000.0, 12000.0, 0.0, 18, "正常", "NORMAL", "ACTIVE"),
            ("LN20260008", "CT008", "CU008", 6100000.0, 0.0, 0.0, 0, "正常", "NORMAL", "ACTIVE"),
            ("LN20260009", "CT009", "CU009", 7300000.0, 18000.0, 42500.0, 45, "关注", "NORMAL", "ACTIVE"),
            ("LN20260010", "CT010", "CU010", 3100000.0, 0.0, 0.0, 0, "正常", "NORMAL", "ACTIVE"),
            ("LN20260011", "CT011", "CU011", 4900000.0, 0.0, 0.0, 0, "正常", "NORMAL", "ACTIVE"),
            ("LN20260012", "CT012", "CU012", 4600000.0, 0.0, 0.0, 0, "正常", "NORMAL", "ACTIVE"),
            ("LN20260013", "CT013", "CU013", 11200000.0, 0.0, 0.0, 0, "正常", "NORMAL", "ACTIVE"),
            ("LN20260014", "CT014", "CU014", 18500000.0, 95000.0, 0.0, 112, "关注", "NORMAL", "OVERDUE"),
            ("LN20260015", "CT015", "CU015", 12000000.0, 0.0, 0.0, 0, "正常", "ENTRUST", "ACTIVE"),
            ("LN20260016", "CT016", "CU016", 6800000.0, 0.0, 0.0, 0, "正常", "NORMAL", "ACTIVE"),
            ("LN20260017", "CT017", "CU017", 2900000.0, 0.0, 0.0, 0, "正常", "NORMAL", "ACTIVE"),
            ("LN20260018", "CT018", "CU018", 4800000.0, 0.0, 0.0, 0, "正常", "NORMAL", "ACTIVE"),
            ("LN20260019", "CT019", "CU019", 13600000.0, 0.0, 0.0, 0, "正常", "NORMAL", "ACTIVE"),
            ("LN20260020", "CT020", "CU020", 0.0, 0.0, 0.0, 365, "损失", "WRITEOFF", "WRITEOFF"),
        ]
        c.executemany("INSERT INTO ods_core_loan_acct VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", ods_loans)

        ods_contracts = [
            ("CT001", "CU001", "华东精密制造有限公司", "LARGE", "C3910", False, True, False),
            ("CT002", "CU002", "江南现代物流股份公司", "MID", "F5100", False, False, False),
            ("CT003", "CU003", "星火机电小微科技公司", "SMALL", "C3910", True, False, False),
            ("CT004", "CU004", "绿源生态农业合作社", "MICRO", "A0110", True, True, False),
            ("CT005", "CU005", "蔚来储能电池小微公司", "SMALL", "C3985", True, True, False),
            ("CT006", "CU006", "云帆软件信息科技公司", "MICRO", "I6510", True, False, False),
            ("CT007", "CU007", "金桥建筑工程有限公司", "MID", "E4810", False, False, False),
            ("CT008", "CU008", "启明新材料小微企业", "SMALL", "C3910", True, True, False),
            ("CT009", "CU009", "宏达商贸批发有限公司", "MID", "F5100", False, False, False),
            ("CT010", "CU010", "晨光智能传感小微公司", "MICRO", "I6510", True, False, False),
            ("CT011", "CU011", "安泰冷链仓储有限公司", "SMALL", "F5100", True, False, False),
            ("CT012", "CU012", "清风光伏储能小微科技", "SMALL", "C3985", True, True, False),
            ("CT013", "CU013", "海川港口开发有限公司", "LARGE", "E4810", False, False, False),
            ("CT014", "CU014", "盛通实业集团有限公司", "LARGE", "K7010", False, False, False),
            ("CT015", "CU015", "市国资委委托产业基金", "LARGE", "E4810", False, False, False),
            ("CT016", "CU016", "恒信医药流通有限公司", "MID", "F5100", False, False, False),
            ("CT017", "CU017", "汇智精密仪器小微公司", "MICRO", "C3910", True, False, False),
            ("CT018", "CU018", "新区城投基础设施子公司", "SMALL", "E4810", True, False, True),
            ("CT019", "CU019", "东方风电装备制造公司", "LARGE", "C3910", False, True, False),
            ("CT020", "CU020", "已核销历史不良企业A", "SMALL", "F5100", False, False, False),
        ]
        c.executemany("INSERT INTO ods_cms_contract VALUES (?, ?, ?, ?, ?, ?, ?, ?)", ods_contracts)

        c.executemany(
            "INSERT INTO ods_gl_balance VALUES (?, ?, ?)",
            [
                ("130101", "单位及个人各项贷款本金", 132500000.0),
                ("130201", "受托管理委托贷款本金(表外)", 12000000.0),
            ],
        )

        # Build RDM and RPT layers from ODS using current (buggy) IT-Mappings
        self.rebuild_rdm_and_rpt()
        self._init_historical_and_legacy_snapshots()

    def rebuild_rdm_and_rpt(self) -> None:
        c = self.conn
        map1 = next(m for m in self.mappings if m["id"] == "IT-MAP-001")
        map2 = next(m for m in self.mappings if m["id"] == "IT-MAP-002")

        c.execute("DROP TABLE IF EXISTS rdm_loan_detail")
        c.execute(
            f"""
            CREATE TABLE rdm_loan_detail AS
            SELECT
                a.loan_id,
                a.cust_id,
                c.cust_name,
                c.cust_scale,
                a.principal_bal,
                ({map1['transform_expr']}) AS total_int_due,
                a.overdue_days,
                a.five_class_code AS five_class,
                ({map2['transform_expr']}) AS industry_code,
                a.loan_type,
                c.is_inclusive_micro,
                c.is_green_credit,
                c.is_lgfv_related
            FROM ods_core_loan_acct a
            LEFT JOIN ods_cms_contract c ON a.contract_id = c.contract_id
            """
        )

        c.execute("DROP TABLE IF EXISTS rpt_1104_g01")
        c.execute(
            """
            CREATE TABLE rpt_1104_g01 AS
            SELECT 'G01_101' AS item_code, '各项贷款总额(表内)' AS item_name,
                   SUM(CASE WHEN loan_type = 'NORMAL' THEN principal_bal ELSE 0 END) AS amount
            FROM rdm_loan_detail
            UNION ALL
            SELECT 'G01_205' AS item_code, '普惠小微企业贷款余额' AS item_name,
                   SUM(CASE WHEN loan_type = 'NORMAL' AND is_inclusive_micro THEN principal_bal ELSE 0 END) AS amount
            FROM rdm_loan_detail
            UNION ALL
            SELECT 'G01_301' AS item_code, '绿色信贷余额' AS item_name,
                   SUM(CASE WHEN loan_type = 'NORMAL' AND is_green_credit THEN principal_bal ELSE 0 END) AS amount
            FROM rdm_loan_detail
            UNION ALL
            SELECT 'G01_401' AS item_code, '逾期90天以上贷款余额' AS item_name,
                   SUM(CASE WHEN loan_type = 'NORMAL' AND overdue_days > 90 THEN principal_bal ELSE 0 END) AS amount
            FROM rdm_loan_detail
            """
        )

        c.execute("DROP TABLE IF EXISTS rpt_east5_xdjj")
        c.execute(
            """
            CREATE TABLE rpt_east5_xdjj AS
            SELECT
                loan_id AS xdjjh,
                cust_name AS khmc,
                principal_bal AS dkye,
                total_int_due AS qxje,
                overdue_days AS yqts,
                five_class AS wjfl,
                industry_code,
                loan_type AS dkxz
            FROM rdm_loan_detail
            """
        )

        c.execute("DROP TABLE IF EXISTS rpt_pboc_dkmx")
        c.execute(
            """
            CREATE TABLE rpt_pboc_dkmx AS
            SELECT
                loan_id AS jjbh,
                cust_name AS khmc,
                principal_bal AS dkye,
                is_inclusive_micro,
                is_green_credit,
                is_lgfv_related
            FROM rdm_loan_detail
            WHERE loan_type <> 'WRITEOFF'
            """
        )

    def _init_historical_and_legacy_snapshots(self) -> None:
        c = self.conn
        # Previous period reported 1104 G01 snapshot
        # Current G01_205 = 38,100,000 (includes 4.8M LGFV error), previous = 33,200,000 -> +14.76% spike!
        c.execute("DROP TABLE IF EXISTS rpt_1104_g01_hist")
        c.execute(
            """
            CREATE TABLE rpt_1104_g01_hist (
                item_code VARCHAR PRIMARY KEY,
                item_name VARCHAR,
                amount DOUBLE
            );
            INSERT INTO rpt_1104_g01_hist VALUES
                ('G01_101', '各项贷款总额(表内)', 129800000.0),
                ('G01_205', '普惠小微企业贷款余额', 33200000.0),
                ('G01_301', '绿色信贷余额', 47500000.0),
                ('G01_401', '逾期90天以上贷款余额', 18000000.0);
            """
        )

        # Legacy EAST 5.0 system snapshot (correctly summed on_bs + off_bs interest for LN20260009, excludes WRITEOFF LN20260020)
        c.execute("DROP TABLE IF EXISTS rpt_east5_xdjj_legacy")
        c.execute(
            """
            CREATE TABLE rpt_east5_xdjj_legacy AS
            SELECT
                a.loan_id AS xdjjh,
                c.cust_name AS khmc,
                a.principal_bal AS dkye,
                COALESCE(a.on_bs_int_due, 0) + COALESCE(a.off_bs_int_due, 0) AS qxje,
                a.overdue_days AS yqts,
                a.five_class_code AS wjfl,
                c.src_industry_code AS industry_code,
                a.loan_type AS dkxz
            FROM ods_core_loan_acct a
            LEFT JOIN ods_cms_contract c ON a.contract_id = c.contract_id
            WHERE a.loan_type <> 'WRITEOFF'
            """
        )

    def query_dicts(self, sql: str, params: Optional[List[Any]] = None) -> List[Dict[str, Any]]:
        cur = self.conn.execute(sql, params or [])
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, row)) for row in cur.fetchall()]

    def list_policies(self) -> List[Dict[str, Any]]:
        return self.policies

    def list_mappings(self) -> List[Dict[str, Any]]:
        return self.mappings

    def update_mapping(self, mapping_id: str, transform_expr: str, status: Optional[str] = None) -> Dict[str, Any]:
        for m in self.mappings:
            if m["id"] == mapping_id:
                m["transform_expr"] = transform_expr
                if status:
                    m["status"] = status
                return m
        raise KeyError(f"Mapping not found: {mapping_id}")

    def get_table_counts(self) -> Dict[str, int]:
        tables = [
            "ods_core_loan_acct",
            "ods_cms_contract",
            "ods_gl_balance",
            "rdm_loan_detail",
            "rpt_1104_g01",
            "rpt_east5_xdjj",
            "rpt_pboc_dkmx",
        ]
        result: Dict[str, int] = {}
        for t in tables:
            row = self.conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()
            result[t] = int(row[0]) if row else 0
        return result
