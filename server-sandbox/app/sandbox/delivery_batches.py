from __future__ import annotations

import io
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

from app.core.state_store import StateStore
from app.sandbox.reconcile import ReconciliationEngine


DEFAULT_G01_ITEMS: List[Dict[str, Any]] = [
    {
        "item_id": "IT-01",
        "seq": 1,
        "code": "B01-0100",
        "name": "资产总计",
        "reported_val": 52381764300.00,
        "workpaper_val": 52331764300.00,
        "diff_type": "金额不一致",
        "status": "待处理",
        "source_regime": "1104",
        "is_new_diff": True,
        "report_source": "监管报送取数表 · B01_资产负债表_202612.xlsx",
        "workpaper_source": "总账试算平衡表 · 2026-12-31 (正式)",
        "possible_cause": "资产总计差异 5,000.00 万元，系表内拆出资金、买入返售金融资产及应付款项多笔轧差汇总所致。",
        "suggestion": "逐项闭环下级明细科目差异（重点核查 B01-0130 与 B01-0220），汇总项将自动拉平。",
        "linked_ticket": {"id": "ISS-3840", "title": "B01-0100 资产总计勾稽轧差核查", "status": "处理中", "owner": "张楠", "updated_at": "2026-12-13 09:10"},
    },
    {
        "item_id": "IT-02",
        "seq": 2,
        "code": "B01-0110",
        "name": "货币资金",
        "reported_val": 12358600.00,
        "workpaper_val": 12408600.00,
        "diff_type": "金额不一致",
        "status": "待处理",
        "source_regime": "1104",
        "is_new_diff": True,
        "report_source": "监管报送取数表 · B01_资产负债表_202612.xlsx",
        "workpaper_source": "总账试算平衡表 · 2026-12-31 (正式)",
        "possible_cause": "底稿中货币资金包含了 50,000.00 元的在途资金，1104 报送口径不应包含该项。",
        "suggestion": "核对在途资金明细及报送取数规则，确认是否需要从底稿或报送口径中剔除。",
        "linked_ticket": {"id": "ISS-3842", "title": "货币资金取数口径不一致", "status": "处理中", "owner": "张楠", "updated_at": "2026-12-13 09:15"},
    },
    {
        "item_id": "IT-03",
        "seq": 3,
        "code": "B01-0120",
        "name": "结算备付金",
        "reported_val": 680000.00,
        "workpaper_val": 680000.00,
        "diff_type": "匹配",
        "status": "已解决",
        "source_regime": "1104",
        "is_new_diff": False,
        "report_source": "监管报送取数表 · B01_资产负债表_202612.xlsx",
        "workpaper_source": "总账试算平衡表 · 2026-12-31 (正式)",
        "possible_cause": "报送值与核算底稿完全一致，无差异。",
        "suggestion": "保持当前映射逻辑。",
        "linked_ticket": None,
    },
    {
        "item_id": "IT-04",
        "seq": 4,
        "code": "B01-0130",
        "name": "拆出资金",
        "reported_val": 3500000000.00,
        "workpaper_val": 3520000000.00,
        "diff_type": "金额不一致",
        "status": "待处理",
        "source_regime": "1104",
        "is_new_diff": True,
        "report_source": "监管报送取数表 · B01_资产负债表_202612.xlsx",
        "workpaper_source": "总账试算平衡表 · 2026-12-31 (正式)",
        "possible_cause": "拆放非银金融机构 2,000 万元在 RDM 映射中被错误归入同业存放科目。",
        "suggestion": "核查金融市场部同业拆借对手方类型映射，将非银机构拆出归回 B01-0130。",
        "linked_ticket": {"id": "ISS-3845", "title": "拆出资金非银对手方归类偏差", "status": "待处理", "owner": "李媛", "updated_at": "2026-12-13 09:20"},
    },
    {
        "item_id": "IT-05",
        "seq": 5,
        "code": "B01-0200",
        "name": "交易性金融资产",
        "reported_val": 6982150000.00,
        "workpaper_val": 6982150000.00,
        "diff_type": "匹配",
        "status": "已解决",
        "source_regime": "1104",
        "is_new_diff": False,
        "report_source": "监管报送取数表 · B01_资产负债表_202612.xlsx",
        "workpaper_source": "总账试算平衡表 · 2026-12-31 (正式)",
        "possible_cause": "完全匹配。",
        "suggestion": "无需调整。",
        "linked_ticket": None,
    },
    {
        "item_id": "IT-06",
        "seq": 6,
        "code": "B01-0210",
        "name": "衍生金融资产",
        "reported_val": 124300000.00,
        "workpaper_val": 124800000.00,
        "diff_type": "金额不一致",
        "status": "待处理",
        "source_regime": "1104",
        "is_new_diff": False,
        "report_source": "监管报送取数表 · B01_资产负债表_202612.xlsx",
        "workpaper_source": "总账试算平衡表 · 2026-12-31 (正式)",
        "possible_cause": "年末公允价值估值重估分录 50 万元晚于 T+1 贴源批次入账。",
        "suggestion": "触发资金估值补数重跑并重新导入复测。",
        "linked_ticket": {"id": "ISS-3847", "title": "衍生金融资产估值补数滞后", "status": "处理中", "owner": "张伟", "updated_at": "2026-12-13 09:22"},
    },
    {
        "item_id": "IT-07",
        "seq": 7,
        "code": "B01-0220",
        "name": "买入返售金融资产",
        "reported_val": 980000000.00,
        "workpaper_val": 960000000.00,
        "diff_type": "金额不一致",
        "status": "待处理",
        "source_regime": "1104",
        "is_new_diff": True,
        "report_source": "监管报送取数表 · B01_资产负债表_202612.xlsx",
        "workpaper_source": "总账试算平衡表 · 2026-12-31 (正式)",
        "possible_cause": "买断式回购 2,000 万元未按质押式/买断式分账口径剔除已售部分。",
        "suggestion": "更新回购业务过滤条件，按期末持有余额取数。",
        "linked_ticket": {"id": "ISS-3849", "title": "买入返售买断式回购过滤逻辑偏差", "status": "待处理", "owner": "李敏", "updated_at": "2026-12-13 09:25"},
    },
    {
        "item_id": "IT-08",
        "seq": 8,
        "code": "B01-0300",
        "name": "应收利息",
        "reported_val": 26585400.00,
        "workpaper_val": 26585400.00,
        "diff_type": "匹配",
        "status": "已解决",
        "source_regime": "1104",
        "is_new_diff": False,
        "report_source": "监管报送取数表 · B01_资产负债表_202612.xlsx",
        "workpaper_source": "总账试算平衡表 · 2026-12-31 (正式)",
        "possible_cause": "V2 复测已关闭差异（补齐表外欠息映射后拉平）。",
        "suggestion": "已闭环。",
        "linked_ticket": None,
    },
    {
        "item_id": "IT-09",
        "seq": 9,
        "code": "B01-0310",
        "name": "应收股利",
        "reported_val": 5000000.00,
        "workpaper_val": 5000000.00,
        "diff_type": "匹配",
        "status": "已解决",
        "source_regime": "1104",
        "is_new_diff": False,
        "report_source": "监管报送取数表 · B01_资产负债表_202612.xlsx",
        "workpaper_source": "总账试算平衡表 · 2026-12-31 (正式)",
        "possible_cause": "完全匹配。",
        "suggestion": "无需调整。",
        "linked_ticket": None,
    },
    {
        "item_id": "IT-10",
        "seq": 10,
        "code": "B01-0400",
        "name": "应收款项",
        "reported_val": 1238430000.00,
        "workpaper_val": 1240930000.00,
        "diff_type": "金额不一致",
        "status": "待处理",
        "source_regime": "1104",
        "is_new_diff": False,
        "report_source": "监管报送取数表 · B01_资产负债表_202612.xlsx",
        "workpaper_source": "总账试算平衡表 · 2026-12-31 (正式)",
        "possible_cause": "250 万元保理业务应收账款在 RDM 层未做减值准备净额抵扣。",
        "suggestion": "按 1104 净额口径扣除对应减值准备后重新复测。",
        "linked_ticket": {"id": "ISS-3851", "title": "应收款项保理减值准备抵扣口径确认", "status": "处理中", "owner": "王强", "updated_at": "2026-12-13 09:28"},
    },
    {
        "item_id": "IT-11",
        "seq": 11,
        "code": "B01-0500",
        "name": "存出保证金",
        "reported_val": 320000000.00,
        "workpaper_val": 320000000.00,
        "diff_type": "匹配",
        "status": "已解决",
        "source_regime": "1104",
        "is_new_diff": False,
        "report_source": "监管报送取数表 · B01_资产负债表_202612.xlsx",
        "workpaper_source": "总账试算平衡表 · 2026-12-31 (正式)",
        "possible_cause": "完全匹配。",
        "suggestion": "无需调整。",
        "linked_ticket": None,
    },
    {
        "item_id": "IT-12",
        "seq": 12,
        "code": "G01-205",
        "name": "普惠小微企业贷款余额",
        "reported_val": 38100000.00,
        "workpaper_val": 33300000.00,
        "diff_type": "口径不一致",
        "status": "待处理",
        "source_regime": "1104 / 金数",
        "is_new_diff": True,
        "report_source": "DuckDB 沙箱 · rpt_1104_g01 (本期初始化)",
        "workpaper_source": "业务底稿 · 普惠金融部剔除城投口径台账",
        "possible_cause": "借据 LN20260018（新区城投子公司，480 万元）误标普惠小微标识导致多报。",
        "suggestion": "在 IT-MAP-003 增加 AND NOT is_lgfv_related 过滤条件并重跑沙箱 ETL。",
        "linked_ticket": {"id": "TKT-004", "title": "城投关联企业误标普惠小微致 G01_205 异动", "status": "待行方确认", "owner": "行方普惠金融部", "updated_at": "2026-12-13 09:30"},
    },
]


def _enrich_item(it: Dict[str, Any]) -> Dict[str, Any]:
    rep = float(it["reported_val"])
    wp = float(it["workpaper_val"])
    diff = round(rep - wp, 2)
    rate = round((diff / wp) * 100.0, 2) if abs(wp) > 1e-9 else 0.0
    return {**it, "diff_amount": diff, "diff_rate_pct": rate}


class DeliveryBatchManager:
    """Manages first-class regulatory Delivery Batches with evidence drawer, retest history, and acceptance checklists."""

    def __init__(self, state_store: StateStore, recon: ReconciliationEngine) -> None:
        self.store = state_store
        self.recon = recon
        saved = self.store.get_kv("delivery_batches")
        if saved:
            self.batches: List[Dict[str, Any]] = saved
        else:
            self.batches = self._seed_default_batches()
            self._save()

    def _seed_default_batches(self) -> List[Dict[str, Any]]:
        return [
            {
                "batch_id": "BATCH-G01-V2",
                "name": "G01 资产负债核对 V2",
                "status": "待复核",
                "regime": "1104",
                "report_period": "2026-12-31",
                "version": "V2 (复测)",
                "imported_at": "2026-12-13 09:10",
                "owner": "张楠",
                "reviewer": "李媛",
                "base_matched_offset": 8447,  # realistic bank-scale background matched items
                "base_resolved_offset": 123,
                "items": [dict(i) for i in DEFAULT_G01_ITEMS],
                "retest_history": [
                    {"version": "V1 (初测)", "time": "2026-12-11 16:30", "mismatched": 198, "resolved": 74, "new_diffs": 198, "note": "首次初始化全量科目对账"},
                    {"version": "V2 (复测)", "time": "2026-12-13 09:10", "mismatched": 186, "resolved": 128, "new_diffs": 5, "note": "修复表外欠息与部分映射后差异率显著下降"},
                ],
                "acceptance_checklist": [
                    {"id": "ACC-1", "title": "总分核对：G01 各项贷款与总账 130101 零差额一致", "checked": True, "owner": "计划财务部"},
                    {"id": "ACC-2", "title": "跨制度核验：1104 与 EAST 5.0 委托贷款 1,200 万元差额已留痕说明", "checked": True, "owner": "风险管理部"},
                    {"id": "ACC-3", "title": "关键差异闭环：货币资金、拆出资金与普惠小微口径差异完成复核", "checked": False, "owner": "李媛(复核人)"},
                    {"id": "ACC-4", "title": "监管报文终极质检通过且无高危合规阻断项", "checked": False, "owner": "科技部审批人"},
                ],
            },
            {
                "batch_id": "BATCH-EAST5-V2",
                "name": "EAST 5.0 贷款借据明细核对 V2",
                "status": "复测中",
                "regime": "EAST 5.0",
                "report_period": "2026-12-31",
                "version": "V2 (复测)",
                "imported_at": "2026-12-13 09:20",
                "owner": "李敏",
                "reviewer": "张楠",
                "base_matched_offset": 1240,
                "base_resolved_offset": 38,
                "items": self._build_east5_items_from_duckdb(),
                "retest_history": [
                    {"version": "V1 (初测)", "time": "2026-12-12 14:00", "mismatched": 48, "resolved": 12, "new_diffs": 48, "note": "新旧 EAST 5.0 借据主键全量比对"},
                    {"version": "V2 (复测)", "time": "2026-12-13 09:20", "mismatched": 4, "resolved": 44, "new_diffs": 2, "note": "剩余 LN20260009 欠息差额与 C3985 行业码空值待闭环"},
                ],
                "acceptance_checklist": [
                    {"id": "ACC-E1", "title": "主键唯一性校验 100% 通过", "checked": True, "owner": "QA测试"},
                    {"id": "ACC-E2", "title": "国民经济行业分类码 C3985 映射补齐无空值", "checked": False, "owner": "ETL研发"},
                    {"id": "ACC-E3", "title": "LN20260009 表外欠息 ¥42,500.00 差额拉平", "checked": False, "owner": "ETL研发"},
                ],
            },
        ]

    def _build_east5_items_from_duckdb(self) -> List[Dict[str, Any]]:
        detail = self.recon.reconcile_detail_tables()
        items: List[Dict[str, Any]] = []
        for idx, r in enumerate(detail["diff_rows"], start=1):
            items.append(
                {
                    "item_id": f"EAST-{idx:02d}",
                    "seq": idx,
                    "code": r["xdjjh"],
                    "name": f"{r['khmc']} ({r['diff_summary']})",
                    "reported_val": float(r["new_qxje"] or r["new_dkye"] or 0.0),
                    "workpaper_val": float(r["legacy_qxje"] or r["legacy_dkye"] or 0.0),
                    "diff_type": "仅新表存在" if r["diff_type"] == "LEFT_ONLY" else "金额/码值不一致",
                    "status": "待处理",
                    "source_regime": "EAST 5.0",
                    "is_new_diff": True,
                    "report_source": "DuckDB 新集市 · rpt_east5_xdjj",
                    "workpaper_source": "旧报送系统对照底表 · rpt_east5_xdjj_legacy",
                    "possible_cause": f"沙箱明细对账检出：{r['diff_summary']}。",
                    "suggestion": "点击「07 数据问题归因穿透」查看四层血缘证据并执行对应 IT-Mapping 修复补丁。",
                    "linked_ticket": {"id": "TKT-002", "title": f"{r['xdjjh']} 明细对账差异修复", "status": "处理中", "owner": "张伟", "updated_at": "2026-12-13 09:20"},
                }
            )
        return items

    def _save(self) -> None:
        self.store.set_kv("delivery_batches", self.batches)

    def _compute_batch_view(self, b: Dict[str, Any]) -> Dict[str, Any]:
        enriched = [_enrich_item(i) for i in b["items"]]
        matched_in_items = sum(1 for i in enriched if i["diff_type"] == "匹配")
        mismatched_in_items = sum(1 for i in enriched if i["diff_type"] != "匹配")
        resolved_in_items = sum(1 for i in enriched if i["status"] == "已解决")
        new_diffs = sum(1 for i in enriched if i.get("is_new_diff") and i["status"] != "已解决")

        matched_total = b.get("base_matched_offset", 0) + matched_in_items
        resolved_total = b.get("base_resolved_offset", 0) + resolved_in_items
        unresolved_total = sum(1 for i in enriched if i["status"] != "已解决")
        mismatched_total = resolved_total + unresolved_total if b.get("base_resolved_offset", 0) > 0 else mismatched_in_items
        rate = round(resolved_total / max(mismatched_total, 1) * 100.0, 1)

        qa = self.recon.run_quality_tests()
        return {
            **b,
            "items": enriched,
            "metrics": {
                "matched_count": matched_total,
                "mismatched_count": mismatched_total,
                "resolved_count": resolved_total,
                "unresolved_count": unresolved_total,
                "new_diff_count": new_diffs,
                "resolution_rate_pct": min(100.0, rate),
            },
            "summary_totals": {
                "reported_sum": round(sum(i["reported_val"] for i in enriched), 2),
                "workpaper_sum": round(sum(i["workpaper_val"] for i in enriched), 2),
                "net_diff": round(sum(i["diff_amount"] for i in enriched), 2),
            },
            "rule_checks": qa["checks"],
        }

    def list_batches(self) -> List[Dict[str, Any]]:
        out = []
        for b in self.batches:
            v = self._compute_batch_view(b)
            out.append({k: v[k] for k in ("batch_id", "name", "status", "regime", "report_period", "version", "imported_at", "owner", "reviewer", "metrics")})
        return out

    def get_batch(self, batch_id: str) -> Dict[str, Any]:
        for b in self.batches:
            if b["batch_id"] == batch_id:
                return self._compute_batch_view(b)
        raise KeyError(f"交付批次不存在: {batch_id}")

    def create_batch(self, name: str, regime: str, report_period: str, owner: str = "张楠", reviewer: str = "李媛") -> Dict[str, Any]:
        bid = f"BATCH-{uuid.uuid4().hex[:6].upper()}"
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")
        batch = {
            "batch_id": bid,
            "name": name.strip(),
            "status": "待复核",
            "regime": regime,
            "report_period": report_period,
            "version": "V1 (初测)",
            "imported_at": now,
            "owner": owner,
            "reviewer": reviewer,
            "base_matched_offset": 0,
            "base_resolved_offset": 0,
            "items": self._build_east5_items_from_duckdb() if "EAST" in regime.upper() else [dict(i) for i in DEFAULT_G01_ITEMS[:6]],
            "retest_history": [{"version": "V1 (初测)", "time": now, "mismatched": 4, "resolved": 1, "new_diffs": 4, "note": "新建交付批次首次导入"}],
            "acceptance_checklist": [
                {"id": "ACC-N1", "title": "完成全部差异明细归因确认", "checked": False, "owner": owner},
                {"id": "ACC-N2", "title": "复核人终审并签发报送包", "checked": False, "owner": reviewer},
            ],
        }
        self.batches.insert(0, batch)
        self._save()
        return self._compute_batch_view(batch)

    def update_item_status(self, batch_id: str, item_id: str, status: str) -> Dict[str, Any]:
        for b in self.batches:
            if b["batch_id"] == batch_id:
                for it in b["items"]:
                    if it["item_id"] == item_id:
                        it["status"] = status
                        if status == "已解决":
                            it["is_new_diff"] = False
                        self._save()
                        return self._compute_batch_view(b)
                raise KeyError(f"差异项不存在: {item_id}")
        raise KeyError(f"交付批次不存在: {batch_id}")

    def trigger_retest(self, batch_id: str) -> Dict[str, Any]:
        for b in self.batches:
            if b["batch_id"] == batch_id:
                ver_num = len(b["retest_history"]) + 1
                b["version"] = f"V{ver_num} (复测)"
                now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")
                b["imported_at"] = now
                # Resolve first pending item automatically to demonstrate retest progression
                closed_one = None
                for it in b["items"]:
                    if it["status"] != "已解决":
                        it["status"] = "已解决"
                        it["is_new_diff"] = False
                        closed_one = it["code"]
                        break
                view = self._compute_batch_view(b)
                b["retest_history"].append(
                    {
                        "version": b["version"],
                        "time": now,
                        "mismatched": view["metrics"]["mismatched_count"],
                        "resolved": view["metrics"]["resolved_count"],
                        "new_diffs": view["metrics"]["new_diff_count"],
                        "note": f"导入复测数据完成，新闭环差异项 {closed_one or '全部已闭环'}",
                    }
                )
                self._save()
                return self._compute_batch_view(b)
        raise KeyError(f"交付批次不存在: {batch_id}")

    def toggle_acceptance(self, batch_id: str, check_id: str, checked: bool) -> Dict[str, Any]:
        for b in self.batches:
            if b["batch_id"] == batch_id:
                for ck in b["acceptance_checklist"]:
                    if ck["id"] == check_id:
                        ck["checked"] = checked
                        if all(x["checked"] for x in b["acceptance_checklist"]):
                            b["status"] = "已验收"
                        else:
                            b["status"] = "待复核"
                        self._save()
                        return self._compute_batch_view(b)
                raise KeyError(f"验收项不存在: {check_id}")
        raise KeyError(f"交付批次不存在: {batch_id}")

    def export_batch_xlsx(self, batch_id: str) -> bytes:
        v = self.get_batch(batch_id)
        wb = Workbook()
        ws = wb.active
        ws.title = "批次差异明细"
        headers = ["序号", "科目/指标编码", "科目/指标名称", "报送值", "底稿值", "差异额", "差异率(%)", "差异类型", "状态", "来源口径", "可能原因", "处理建议"]
        ws.append(headers)
        hfill = PatternFill(start_color="1D4ED8", end_color="1D4ED8", fill_type="solid")
        hfont = Font(color="FFFFFF", bold=True)
        for i in range(1, len(headers) + 1):
            ws.cell(row=1, column=i).fill = hfill
            ws.cell(row=1, column=i).font = hfont
        for it in v["items"]:
            ws.append([
                it["seq"], it["code"], it["name"], it["reported_val"], it["workpaper_val"],
                it["diff_amount"], it["diff_rate_pct"], it["diff_type"], it["status"],
                it["source_regime"], it["possible_cause"], it["suggestion"],
            ])
        ws.freeze_panes = "A2"
        buf = io.BytesIO()
        wb.save(buf)
        return buf.getvalue()
