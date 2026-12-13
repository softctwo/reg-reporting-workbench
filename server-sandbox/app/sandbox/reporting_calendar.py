from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Any, Dict, List

from app.core.state_store import StateStore


DEFAULT_EVENTS: List[Dict[str, Any]] = [
    {
        "id": "CAL-001",
        "regime": "1104 非现场监管",
        "title": "2026年Q4 G01/G04/G14 季报法定报送窗口",
        "due_date": "2027-01-15",
        "frequency": "季报 (T+15)",
        "owner": "张楠 / 计划财务部",
        "linked_batch": "BATCH-G01-V2",
        "status": "核对中",
    },
    {
        "id": "CAL-002",
        "regime": "EAST 5.0 标准化",
        "title": "2026年12月 全量贷款借据与分户账月报",
        "due_date": "2027-01-12",
        "frequency": "月报 (T+10)",
        "owner": "李敏 / 信息科技部",
        "linked_batch": "BATCH-EAST5-V2",
        "status": "复测中",
    },
    {
        "id": "CAL-003",
        "regime": "人行金融基础数据",
        "title": "2026年12月 贷款明细 (DKMX) 及普惠/绿色专项上报",
        "due_date": "2027-01-14",
        "frequency": "月报 (T+12)",
        "owner": "王强 / 普惠金融部",
        "linked_batch": "BATCH-G01-V2",
        "status": "待跨制度核验",
    },
    {
        "id": "CAL-004",
        "regime": "新CAR 资本计量",
        "title": "2026年Q4 G4B-3 CVA 信用估值调整风险暴露季报",
        "due_date": "2027-01-20",
        "frequency": "季报 (T+20)",
        "owner": "李媛 / 风险管理部",
        "linked_batch": "BATCH-G01-V2",
        "status": "准备中",
    },
    {
        "id": "CAL-005",
        "regime": "利率报备 IMAS",
        "title": "2026年12月 存贷款利率报备全量增量报文",
        "due_date": "2027-01-08",
        "frequency": "月报 (T+8)",
        "owner": "张伟 / 资产负债部",
        "linked_batch": "BATCH-EAST5-V2",
        "status": "临近SLA",
    },
]


class ReportingCalendarManager:
    """Tracks statutory regulatory reporting deadlines, SLA countdowns, and custom bank milestones."""

    def __init__(self, state_store: StateStore) -> None:
        self.store = state_store
        self.events: List[Dict[str, Any]] = self.store.get_kv("reporting_calendar") or [dict(e) for e in DEFAULT_EVENTS]

    def _save(self) -> None:
        self.store.set_kv("reporting_calendar", self.events)

    def list_events(self, ref_date: date = date(2026, 12, 13)) -> Dict[str, Any]:
        enriched = []
        for e in self.events:
            try:
                due = datetime.strptime(e["due_date"], "%Y-%m-%d").date()
                days_left = (due - ref_date).days
            except ValueError:
                days_left = 30
            sla_level = "CRITICAL" if days_left <= 26 else ("WARNING" if days_left <= 32 else "NORMAL")
            enriched.append({**e, "days_left": days_left, "sla_level": sla_level})
        enriched.sort(key=lambda x: x["days_left"])
        return {"ref_date": ref_date.isoformat(), "total": len(enriched), "events": enriched}

    def add_event(self, regime: str, title: str, due_date: str, frequency: str, owner: str) -> Dict[str, Any]:
        ev = {
            "id": f"CAL-{uuid.uuid4().hex[:5].upper()}",
            "regime": regime,
            "title": title.strip(),
            "due_date": due_date,
            "frequency": frequency,
            "owner": owner,
            "linked_batch": "BATCH-G01-V2",
            "status": "计划中",
        }
        self.events.append(ev)
        self._save()
        return ev
