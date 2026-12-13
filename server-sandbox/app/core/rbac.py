from __future__ import annotations

from typing import Any, Dict, List


ROLES: Dict[str, Dict[str, Any]] = {
    "PMO": {
        "id": "PMO",
        "label": "项目经理 (PMO)",
        "description": "统筹全生命周期实施进度、周报交付与高危门禁终审",
        "allowed_hitl_actions": ["etl_write_sandbox", "compliance_waiver", "deploy_execute"],
    },
    "BANK_APPROVER": {
        "id": "BANK_APPROVER",
        "label": "行方科技部审批人",
        "description": "负责生产/UAT SSH 远程部署与高危监管合规例外最终签批",
        "allowed_hitl_actions": ["compliance_waiver", "deploy_execute"],
    },
    "ETL_DEV": {
        "id": "ETL_DEV",
        "label": "ETL 研发顾问",
        "description": "负责 IT-Mapping 映射加工、SQL 沙箱造数与沙箱表写入（无生产部署签批权）",
        "allowed_hitl_actions": ["etl_write_sandbox"],
    },
    "QA_TESTER": {
        "id": "QA_TESTER",
        "label": "监管数据 QA 测试",
        "description": "负责质量检核、明细对账、跨制度校验与缺陷工单跟踪（只读无高危签批权）",
        "allowed_hitl_actions": [],
    },
}


def list_roles() -> List[Dict[str, Any]]:
    return list(ROLES.values())


def check_hitl_permission(role_id: str, action_type: str) -> None:
    role = ROLES.get(role_id)
    if not role:
        raise PermissionError(f"未识别的角色身份: {role_id}")
    if action_type not in role["allowed_hitl_actions"]:
        raise PermissionError(
            f"RBAC 权限拦截：当前角色「{role['label']}」无权签批高危动作 `{action_type}`，请切换为「项目经理 (PMO)」或「行方科技部审批人」。"
        )
