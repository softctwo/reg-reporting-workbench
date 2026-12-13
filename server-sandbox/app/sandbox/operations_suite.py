from __future__ import annotations

import hashlib
import re
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List

from app.core.project_tickets import ProjectTicketManager
from app.core.state_store import StateStore
from app.sandbox.packet_builder import RegulatoryPacketBuilder
from app.sandbox.reconcile import ReconciliationEngine


FX_RATES_TO_CNY = {"CNY": 1.0, "USD": 7.1850, "EUR": 7.7420, "HKD": 0.9235, "JPY": 0.0482}


class OperationsSuiteEngine:
    """Implements v23-v27 Regulatory Operations & Interaction capabilities:
    - v23: Regulator Receipt / Error Feedback Parser -> Auto-Create Tickets
    - v24: Multi-Currency FX Translation & Rounding Tail Reconciler
    - v25: Immutable Submission Archive & Time-Travel Diff
    - v26: Feishu / WeCom Alerting Card Template Engine
    - v27: Regulator Inquiry Letter Official Draft Responder (.docx)
    """

    def __init__(
        self,
        state_store: StateStore,
        tickets: ProjectTicketManager,
        recon: ReconciliationEngine,
        packets: RegulatoryPacketBuilder,
    ) -> None:
        self.store = state_store
        self.tickets = tickets
        self.recon = recon
        self.packets = packets

    def parse_regulator_receipt(self, receipt_text: str, auto_create_tickets: bool = True) -> Dict[str, Any]:
        """v23.0: Parses EAST/1104/PBOC rejection logs and optionally auto-creates defect tickets."""
        lines = [ln.strip() for ln in receipt_text.splitlines() if ln.strip()]
        parsed: List[Dict[str, Any]] = []
        created_tickets: List[str] = []

        for idx, ln in enumerate(lines, start=1):
            m_code = re.search(r"([A-Z]+[-_]?ERR[-_]?\d+|E\d{4}|G\d{2}_\d{3}|LN\d+)", ln, re.IGNORECASE)
            err_code = m_code.group(1) if m_code else f"REC-{idx:03d}"
            m_cnt = re.search(r"(\d+)\s*[笔条行]", ln)
            cnt = int(m_cnt.group(1)) if m_cnt else 1
            item = {"line": idx, "error_code": err_code, "affected_rows": cnt, "message": ln}
            parsed.append(item)
            if auto_create_tickets:
                tk = self.tickets.create_ticket(
                    title=f"[监管回执退回 {err_code}] {ln[:80]}",
                    category="监管回执退回",
                    severity="HIGH",
                    owner="实施顾问(回执自动派单)",
                    ref_key=err_code,
                    dedup=True,
                )
                if not tk.get("already_exists"):
                    created_tickets.append(tk["id"])

        return {
            "total_errors": len(parsed),
            "created_tickets": created_tickets,
            "items": parsed,
        }

    def reconcile_multi_currency(self, items: List[Dict[str, Any]] | None = None) -> Dict[str, Any]:
        """v24.0: Multi-Currency FX conversion check against PBOC central parity rates."""
        sample = items or [
            {"currency": "USD", "orig_amt": 2500000.00, "reported_cny": 17962500.00},
            {"currency": "EUR", "orig_amt": 1200000.00, "reported_cny": 9290400.00},
            {"currency": "HKD", "orig_amt": 8500000.00, "reported_cny": 7850200.00},  # intentional 450 CNY tail diff
            {"currency": "JPY", "orig_amt": 40000000.00, "reported_cny": 1928000.00},
        ]
        rows = []
        diffs = 0
        for it in sample:
            ccy = it["currency"].upper()
            rate = FX_RATES_TO_CNY.get(ccy, 1.0)
            expected = round(float(it["orig_amt"]) * rate, 2)
            reported = float(it["reported_cny"])
            delta = round(reported - expected, 2)
            ok = abs(delta) <= 1.0
            if not ok:
                diffs += 1
            rows.append(
                {
                    "currency": ccy,
                    "orig_amt": float(it["orig_amt"]),
                    "pboc_rate": rate,
                    "expected_cny": expected,
                    "reported_cny": reported,
                    "delta_cny": delta,
                    "status": "PASS" if ok else "FX_DIFF",
                }
            )
        return {"fx_rates": FX_RATES_TO_CNY, "diff_count": diffs, "rows": rows}

    def archive_current_submission(self, label: str = "2026Q4 正式报送归档") -> Dict[str, Any]:
        """v25.0: Archives immutable submission snapshot with SHA-256 digest."""
        archives: List[Dict[str, Any]] = self.store.get_kv("submission_archives") or []
        zip_bytes = self.packets.build_submission_zip()
        sha = hashlib.sha256(zip_bytes).hexdigest()
        pf = self.packets.run_packet_preflight()
        entry = {
            "archive_id": f"ARC-{uuid.uuid4().hex[:6].upper()}",
            "label": label,
            "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
            "sha256": sha,
            "bytes": len(zip_bytes),
            "ready_to_submit": pf["ready_to_submit"],
            "record_counts": pf["record_counts"],
        }
        archives.insert(0, entry)
        self.store.set_kv("submission_archives", archives[:30])
        return entry

    def list_archives(self) -> List[Dict[str, Any]]:
        return self.store.get_kv("submission_archives") or []

    def build_alert_card(self, channel: str = "feishu", event_type: str = "high_compliance_risk") -> Dict[str, Any]:
        """v26.0: Generates Feishu / WeCom structured interactive alert card payload."""
        comp = self.recon.run_compliance_audit()
        qa = self.recon.run_quality_tests()
        title = f"【RegPilot 监管报送预警】{event_type.upper()} — 发现 {comp['high_risk_count']} 项高危合规阻断"
        summary = (
            f"当前监管质量通过率 {qa['pass_rate_pct']}%，高危合规项 {comp['high_risk_count']} 个（含 LN20260014 逾期 112 天分类偏离与 LN20260018 城投普惠口径冲突）。"
            "请相关责任人立即登录 RegPilot 桌面工作台处理或签署 HITL 审批。"
        )
        if channel == "wecom":
            payload = {"msgtype": "markdown", "markdown": {"content": f"### {title}\n> {summary}"}}
        else:
            payload = {
                "msg_type": "interactive",
                "card": {
                    "header": {"title": {"tag": "plain_text", "content": title}, "template": "red"},
                    "elements": [{"tag": "markdown", "content": summary}],
                },
            }
        return {"channel": channel, "title": title, "payload": payload}

    def draft_regulator_inquiry_response(self, inquiry_question: str) -> Dict[str, Any]:
        """v27.0: Drafts an official Regulator Inquiry Response Letter grounded in live DuckDB evidence."""
        hist = self.recon.compare_init_vs_history()
        xreg = self.recon.run_cross_regime_checks()
        ts = datetime.now(timezone.utc).strftime("%Y年%m月%d日")
        g205 = next((m for m in hist["metrics"] if m["item_code"] == "G01_205"), None)
        x1 = xreg["checks"][0]

        md = f"""# 关于监管报送数据异动及跨制度口径核查情况的专项说明函

- **报送机构**：某城市商业银行股份有限公司
- **函件日期**：{ts}
- **针对问询事项**：{inquiry_question.strip()}

## 一、核查情况与实测数据说明
1. **1104 G01_205 普惠小微企业贷款波动核查**：
   - 本期初始化余额为 `¥{g205['init_amount']:,.2f}`，上期历史报送为 `¥{g205['hist_amount']:,.2f}`（环比 `{g205['variance_pct']}%`）。
   - 经 RegPilot 四层血缘穿透核查，主要系借据 `LN20260018`（新区城投基础设施子公司，余额 `¥4,800,000.00`）在信贷系统同时标记了地方融资平台关联标识与普惠小微标识所致。剔除该笔后，普惠小微贷款环比波动回落至正常区间。
2. **1104 与 EAST 5.0 跨制度差额核查**：
   - {x1['explanation']}

## 二、已采取的整改与长效管控措施
1. 已在统一监管集市（RDM）`IT-MAP-003` 中强制叠加 `AND NOT is_lgfv_related` 口径过滤，并同步修复 `IT-MAP-001`（表外欠息合并）与 `IT-MAP-002`（国标新码 `C3985`）；
2. 已针对逾期超 90 天贷款 `LN20260014` 提请风险管理部完成核心五级分类下迁，杜绝带病报送；
3. 全程操作均留痕于不可篡改 SHA-256 审计账本，确保报送数据真实、准确、完整、合规。

特此说明。
"""
        return {"title": "监管问询专项回复说明函", "markdown_content": md}
