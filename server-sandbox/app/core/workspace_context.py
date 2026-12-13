from __future__ import annotations

from contextvars import ContextVar
from typing import Dict, List, Optional

ACTIVE_PROJECT_ID: ContextVar[str] = ContextVar("regpilot_project_id", default="default")
ACTIVE_ROLE: ContextVar[str] = ContextVar("regpilot_role", default="PMO")

PROJECT_SCOPED_PREFIXES = ("v60_", "v80_", "v82_", "delivery_batches")

RBAC_POLICY: Dict[str, Dict[str, object]] = {
    "PMO": {
        "label": "项目经理 (PMO)",
        "can_approve_hitl": True,
        "can_approve_ledger": True,
        "can_reset_sandbox": True,
    },
    "BANK_APPROVER": {
        "label": "行方科技/风控审批人",
        "can_approve_hitl": True,
        "can_approve_ledger": True,
        "can_reset_sandbox": False,
    },
    "ETL_DEV": {
        "label": "ETL 实施研发",
        "can_approve_hitl": False,
        "can_approve_ledger": False,
        "can_reset_sandbox": False,
    },
    "QA_TESTER": {
        "label": "监管数据测试 QA",
        "can_approve_hitl": False,
        "can_approve_ledger": False,
        "can_reset_sandbox": False,
    },
}

DEFAULT_WORKSPACE_PROJECTS: List[Dict[str, str]] = [
    {"project_id": "default", "name": "2026年Q4 1104 / EAST 5.0 主项目（默认空间）", "bank_type": "城商行"},
    {"project_id": "jiangnan_rcb", "name": "江南农村商业银行 · 监管报送实施空间", "bank_type": "农商行"},
]


def scope_kv_key(key: str) -> str:
    """v87.0: 为项目级业务 Key 自动附加多银行隔离命名空间，默认空间保持原 Key 100% 向后兼容。"""
    proj = (ACTIVE_PROJECT_ID.get() or "default").strip()
    if proj in ("", "default"):
        return key
    if key.startswith(PROJECT_SCOPED_PREFIXES):
        return f"proj:{proj}:{key}"
    return key


def check_rbac_access(role: str, method: str, path: str) -> Optional[str]:
    """v88.0: 后端强制 RBAC 权限校验；返回 None 表示放行，返回错误文案表示 403 拦截。"""
    norm_role = (role or "PMO").strip().upper()
    policy = RBAC_POLICY.get(norm_role, RBAC_POLICY["PMO"])
    if method.upper() != "POST":
        return None
    if "/hitl/" in path and path.endswith("/approve") and not policy["can_approve_hitl"]:
        return f"RBAC 拦截：当前角色 {norm_role} 无权执行生产部署/高危 HITL 审批，需切换为 PMO 或 BANK_APPROVER。"
    if "/validate-and-approve" in path and not policy["can_approve_ledger"]:
        return f"RBAC 拦截：当前角色 {norm_role} 无权执行补录台账风控签批，需切换为 PMO 或 BANK_APPROVER。"
    if path.endswith("/sandbox/reset") and not policy["can_reset_sandbox"]:
        return f"RBAC 拦截：当前角色 {norm_role} 无权重置沙箱演示数据，仅 PMO 允许执行。"
    if "/ops/restore/" in path and not policy["can_reset_sandbox"]:
        return f"RBAC 拦截：当前角色 {norm_role} 无权执行数据库快照回滚，仅 PMO 允许执行。"
    return None
