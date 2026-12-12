from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.core.state_store import StateStore

DEFAULT_PROJECTS: List[Dict[str, Any]] = [
    {
        "id": "PRJ-2026-Q4",
        "name": "某城商行 2026年Q4 统一监管报送升级项目",
        "bank_type": "城市商业银行",
        "regimes": ["1104", "EAST 5.0", "人行金融基础数据"],
        "stage": "UAT 数据测试与比对",
    },
    {
        "id": "PRJ-2026-RCB",
        "name": "某农商行 EAST 5.0 明细治理与涉农专项项目",
        "bank_type": "农村商业银行",
        "regimes": ["EAST 5.0", "1104"],
        "stage": "IT-Mapping 映射与造数",
    },
    {
        "id": "PRJ-2026-FC",
        "name": "某集团财务公司 1104 / G51 特色报表升级",
        "bank_type": "企业集团财务公司",
        "regimes": ["1104", "G51", "新CAR"],
        "stage": "需求分析与发文解读",
    },
]

DEFAULT_TICKETS: List[Dict[str, Any]] = [
    {
        "id": "TKT-001",
        "project_id": "PRJ-2026-Q4",
        "title": "IT-MAP-002 缺失新版国标行业码 C3985 导致 EAST 5.0 两笔借据空值",
        "category": "质量测试缺陷",
        "severity": "MEDIUM",
        "status": "OPEN",
        "owner": "李敏(数据实施顾问)",
        "ref_key": "LN20260005",
        "created_at": "2026-12-13",
    },
    {
        "id": "TKT-002",
        "project_id": "PRJ-2026-Q4",
        "title": "IT-MAP-001 遗漏表外欠息导致 LN20260009 少报 ¥42,500.00",
        "category": "明细比对差异",
        "severity": "HIGH",
        "status": "IN_PROGRESS",
        "owner": "张伟(ETL实施顾问)",
        "ref_key": "LN20260009",
        "created_at": "2026-12-13",
    },
    {
        "id": "TKT-003",
        "project_id": "PRJ-2026-Q4",
        "title": "LN20260014 逾期 112 天仍上报关注类，违反金融资产风险分类办法",
        "category": "监管合规高危",
        "severity": "HIGH",
        "status": "BANK_REVIEW",
        "owner": "行方风险管理部",
        "ref_key": "LN20260014",
        "created_at": "2026-12-13",
    },
    {
        "id": "TKT-004",
        "project_id": "PRJ-2026-Q4",
        "title": "LN20260018 城投关联企业误标普惠小微致 1104 G01_205 环比 +14.76%",
        "category": "历史比对异动",
        "severity": "HIGH",
        "status": "BANK_REVIEW",
        "owner": "行方普惠金融部",
        "ref_key": "LN20260018",
        "created_at": "2026-12-13",
    },
]


class ProjectTicketManager:
    """Manages multi-project workspaces and defect remediation tickets persisted in SQLite."""

    def __init__(self, state_store: StateStore) -> None:
        self.store = state_store
        self.projects: List[Dict[str, Any]] = self.store.get_kv("projects") or [dict(p) for p in DEFAULT_PROJECTS]
        self.active_project_id: str = self.store.get_kv("active_project_id") or self.projects[0]["id"]
        self.tickets: List[Dict[str, Any]] = self.store.get_kv("tickets") or [dict(t) for t in DEFAULT_TICKETS]

    def _save(self) -> None:
        self.store.set_kv("projects", self.projects)
        self.store.set_kv("active_project_id", self.active_project_id)
        self.store.set_kv("tickets", self.tickets)

    def list_projects(self) -> Dict[str, Any]:
        return {
            "active_project_id": self.active_project_id,
            "active_project": next((p for p in self.projects if p["id"] == self.active_project_id), self.projects[0]),
            "projects": self.projects,
        }

    def switch_project(self, project_id: str) -> Dict[str, Any]:
        if not any(p["id"] == project_id for p in self.projects):
            raise KeyError(f"项目不存在: {project_id}")
        self.active_project_id = project_id
        self._save()
        return self.list_projects()

    def create_project(self, name: str, bank_type: str, regimes: List[str]) -> Dict[str, Any]:
        pid = f"PRJ-{uuid.uuid4().hex[:6].upper()}"
        proj = {
            "id": pid,
            "name": name.strip(),
            "bank_type": bank_type.strip() or "商业银行",
            "regimes": regimes or ["1104", "EAST 5.0"],
            "stage": "需求分析与发文解读",
        }
        self.projects.append(proj)
        self.active_project_id = pid
        self._save()
        return proj

    def list_tickets(self, project_id: Optional[str] = None) -> Dict[str, Any]:
        pid = project_id or self.active_project_id
        items = [t for t in self.tickets if t["project_id"] == pid]
        closed = sum(1 for t in items if t["status"] == "CLOSED")
        return {
            "project_id": pid,
            "total": len(items),
            "closed": closed,
            "closure_rate_pct": round(closed / max(len(items), 1) * 100.0, 1) if items else 100.0,
            "tickets": items,
        }

    def create_ticket(
        self,
        title: str,
        category: str,
        severity: str = "MEDIUM",
        owner: str = "实施顾问",
        ref_key: str = "",
        dedup: bool = True,
    ) -> Dict[str, Any]:
        if dedup and ref_key:
            for existing in self.tickets:
                if (
                    existing["project_id"] == self.active_project_id
                    and existing.get("ref_key") == ref_key
                    and existing["status"] != "CLOSED"
                ):
                    return {**existing, "already_exists": True}
        t = {
            "id": f"TKT-{uuid.uuid4().hex[:5].upper()}",
            "project_id": self.active_project_id,
            "title": title.strip(),
            "category": category,
            "severity": severity,
            "status": "OPEN",
            "owner": owner,
            "ref_key": ref_key,
            "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        }
        self.tickets.insert(0, t)
        self._save()
        return {**t, "already_exists": False}

    def auto_close_by_mapping(self, mapping_id: str) -> List[str]:
        """Auto-closes open defect tickets tied to a fixed IT-Mapping."""
        mapping_refs = {
            "IT-MAP-001": {"LN20260009"},
            "IT-MAP-002": {"LN20260005", "LN20260012"},
            "IT-MAP-003": {"LN20260018", "G01_205"},
        }
        keys = mapping_refs.get(mapping_id, set())
        closed_ids: List[str] = []
        for t in self.tickets:
            if t["status"] != "CLOSED" and (t.get("ref_key") in keys or mapping_id in t.get("title", "")):
                t["status"] = "CLOSED"
                closed_ids.append(t["id"])
        if closed_ids:
            self._save()
        return closed_ids

    def update_ticket_status(self, ticket_id: str, status: str) -> Dict[str, Any]:
        valid = {"OPEN", "IN_PROGRESS", "BANK_REVIEW", "CLOSED"}
        if status not in valid:
            raise ValueError(f"非法工单状态: {status}")
        for t in self.tickets:
            if t["id"] == ticket_id:
                t["status"] = status
                self._save()
                return t
        raise KeyError(f"工单不存在: {ticket_id}")
