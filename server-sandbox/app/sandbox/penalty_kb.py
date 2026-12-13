from __future__ import annotations

from typing import Any, Dict, List


PENALTY_CASES: List[Dict[str, Any]] = [
    {
        "case_id": "PEN-001",
        "regime": "EAST 5.0 / 1104",
        "violation": "贷款五级分类不准确，逾期超过90天未下迁至不良类",
        "fine_wan": 180,
        "authority": "国家金融监督管理总局地方局",
        "basis": "《商业银行金融资产风险分类办法》第二十三条",
        "lesson": "必须在 RDM 层建立逾期天数与五级分类强交叉拦截规则，禁止核心未下迁数据直接出报。",
    },
    {
        "case_id": "PEN-002",
        "regime": "1104 / 人行金数",
        "violation": "普惠型小微企业贷款统计数据失真（将城投平台或大中型企业拆分纳入）",
        "fine_wan": 120,
        "authority": "金融监管总局 / 人民银行",
        "basis": "《银行业非现场监管报表填报说明》及金规〔2026〕89号",
        "lesson": "普惠口径须强制叠加 `NOT is_lgfv_related` 及单户授信 <= 1000 万双校验。",
    },
    {
        "case_id": "PEN-003",
        "regime": "EAST 5.0",
        "violation": "EAST 标准化数据存在大量空值、码值错填及漏报表外欠息",
        "fine_wan": 90,
        "authority": "金融监管局检查处",
        "basis": "《银行业金融机构监管数据标准化规范(EAST 5.0)》",
        "lesson": "上线前须完成全量国标码值字典映射（含 C3985）与表内外欠息合并核对。",
    },
    {
        "case_id": "PEN-004",
        "regime": "1104 / 新CAR",
        "violation": "同业投资及非标资产未穿透至底层资产计提资本与报送 G14 大额风险暴露",
        "fine_wan": 260,
        "authority": "国家金融监督管理总局",
        "basis": "《商业银行资本管理办法》及 G14 填报规范",
        "lesson": "需建立理财/资管穿透台账与最终债务人映射关系表。",
    },
    {
        "case_id": "PEN-005",
        "regime": "EAST 5.0 / 1104",
        "violation": "重大关联交易及主要股东关联方授信漏报、瞒报",
        "fine_wan": 150,
        "authority": "金融监管局",
        "basis": "《银行保险机构关联交易管理办法》",
        "lesson": "打通《本机构股东及关联方信息表》与信贷合同表主键关联，定期全量核查。",
    },
    {
        "case_id": "PEN-006",
        "regime": "1104 / 人行金数",
        "violation": "绿色信贷分类不准确（高耗能项目误划为绿色贷款，存在“漂绿”风险）",
        "fine_wan": 80,
        "authority": "人民银行 / 金融监管局",
        "basis": "《绿色金融支持项目目录》",
        "lesson": "建立绿色信贷标识与国民经济行业分类码的反向黑名单交叉检核。",
    },
]


def search_penalties(query: str = "", regime: str = "") -> Dict[str, Any]:
    q = query.strip().lower()
    rg = regime.strip().lower()
    items = []
    for p in PENALTY_CASES:
        if rg and rg not in p["regime"].lower():
            continue
        if q and not any(q in str(p[k]).lower() for k in ("violation", "basis", "lesson", "regime")):
            continue
        items.append(p)
    return {
        "total": len(items),
        "total_reference_fine_wan": sum(i["fine_wan"] for i in items),
        "items": items,
    }
