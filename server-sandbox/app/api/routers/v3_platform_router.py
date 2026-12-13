from __future__ import annotations

from typing import Any, Dict
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.core.workspace_context import ACTIVE_ROLE


class CreateUserBody(BaseModel):
    username: str
    password: str
    role: str = "ETL_DEV"
    display_name: str = ""


class ToggleUserBody(BaseModel):
    disabled: bool


class ChangePasswordBody(BaseModel):
    username: str
    old_password: str
    new_password: str


class PrecheckRunBody(BaseModel):
    table_name: str = "rpt_east5_xdjj"
    regime: str = "EAST 5.0"


def build_v3_platform_router(ctx: Dict[str, Any]) -> APIRouter:
    """SDD RegPilot 3.0 (v121-v140): 持久化用户管理、SSO适配、五维预检绿码、同业基准与窗口期大屏路由。"""
    r = APIRouter()
    auth_mgr = ctx["auth_mgr"]
    precheck = ctx["precheck_v3"]
    audit = ctx["audit"]

    @r.post("/auth/users")
    def v3_create_user(body: CreateUserBody) -> Dict[str, Any]:
        if ACTIVE_ROLE.get() != "PMO":
            raise HTTPException(status_code=403, detail="RBAC 拦截：仅 PMO 允许创建新用户")
        try:
            res = auth_mgr.create_user(body.username, body.password, body.role, body.display_name)
            audit.record(ACTIVE_ROLE.get(), "CREATE_USER", body.username, "SUCCESS", {"role": body.role})
            return res
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    @r.post("/auth/users/{username}/status")
    def v3_toggle_user(username: str, body: ToggleUserBody) -> Dict[str, Any]:
        if ACTIVE_ROLE.get() != "PMO":
            raise HTTPException(status_code=403, detail="RBAC 拦截：仅 PMO 允许启用/禁用账号")
        try:
            res = auth_mgr.toggle_user_status(username, body.disabled)
            audit.record(ACTIVE_ROLE.get(), "TOGGLE_USER_STATUS", username, "DISABLED" if body.disabled else "ENABLED", {})
            return res
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc))

    @r.post("/auth/change-password")
    def v3_change_password(body: ChangePasswordBody) -> Dict[str, Any]:
        try:
            res = auth_mgr.change_password(body.username, body.old_password, body.new_password)
            audit.record(body.username, "CHANGE_PASSWORD", body.username, "SUCCESS", {})
            return res
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    @r.get("/auth/sso/providers")
    def v3_sso_providers() -> Dict[str, Any]:
        return {"providers": auth_mgr.list_sso_providers()}

    @r.post("/v3/precheck/run")
    def v3_precheck_run(body: PrecheckRunBody) -> Dict[str, Any]:
        res = precheck.run_pre_submission_gate(body.table_name, body.regime)
        audit.record("08_compliance_analyst", "PRE_SUBMISSION_GATE", body.table_name, res["gate_code"], {"cert": res["certificate_id"]})
        return res

    @r.get("/v3/precheck/certificate")
    def v3_precheck_cert() -> Dict[str, Any]:
        return precheck.get_latest_certificate()

    @r.get("/v3/benchmark")
    def v3_benchmark() -> Dict[str, Any]:
        return precheck.get_peer_benchmark()

    @r.get("/v3/window-board")
    def v3_window_board() -> Dict[str, Any]:
        return precheck.get_window_command_board()

    @r.get("/v3/release-info")
    def v3_release_info() -> Dict[str, Any]:
        return {
            "product": "RegPilot 3.0 — 商业银行监管报送项目实施工作台",
            "version": "SDD v140.0 GA",
            "edition": "Enterprise Banking Delivery Edition",
            "capabilities": [
                "200+ OpenAPI 生产级接口契约",
                "SQLite 持久化用户与5次输错防爆破锁定 + HS256 JWT",
                "五维报送前预检绿码引擎与 SHA-256 合格证",
                "银行监管领域三层 ASR 增强 + 离线 Whisper LoRA 微调包",
                "离线 Docker Compose + 信创 ARM64 K8s Helm + Electron 桌面打包",
            ],
        }

    return r
