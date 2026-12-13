from __future__ import annotations

from typing import Any, Dict
from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel

from app.core.workspace_context import ACTIVE_PROJECT_ID, ACTIVE_ROLE, RBAC_POLICY


class LoginBody(BaseModel):
    username: str
    password: str


class SubmitAsyncJobBody(BaseModel):
    job_type: str = "autopilot_5_pillars"
    title: str = "后台异步全链路自治跑批"
    payload: Dict[str, Any] = {}


class CreateBackupBody(BaseModel):
    label: str = "上线前热备快照"


def build_v2_security_ops_router(ctx: Dict[str, Any]) -> APIRouter:
    """SDD 战役一 (v101-v105): 金融级 JWT 认证、异步任务队列、SQLite 热备恢复与等保审计导出路由。"""
    r = APIRouter()
    auth_mgr = ctx["auth_mgr"]
    job_queue = ctx["job_queue"]
    backup_ops = ctx["backup_ops"]
    core_prod = ctx["core_prod"]
    prod_bridge = ctx["prod_bridge"]
    audit = ctx["audit"]

    # --- v101.0: Banking JWT Authentication ---

    @r.get("/auth/demo-accounts")
    def auth_demo_accounts() -> Dict[str, Any]:
        return {"accounts": auth_mgr.list_accounts_public()}

    @r.post("/auth/login")
    def auth_login(body: LoginBody) -> Dict[str, Any]:
        res = auth_mgr.authenticate(body.username, body.password)
        if not res.get("ok"):
            code = int(res.get("code", 401))
            act = "AUTH_ACCOUNT_LOCKED" if code == 423 else "AUTH_LOGIN_FAILED"
            audit.record(body.username, act, "/api/auth/login", str(code), {"error": res.get("error", "")})
            raise HTTPException(status_code=code, detail=res.get("error", "用户名或密码错误"))
        audit.record(body.username, "AUTH_LOGIN_SUCCESS", "/api/auth/login", res["user"]["role"], {})
        return res

    @r.get("/auth/me")
    def auth_me() -> Dict[str, Any]:
        role = ACTIVE_ROLE.get()
        return {
            "active_role": role,
            "active_project_id": ACTIVE_PROJECT_ID.get(),
            "permissions": RBAC_POLICY.get(role, RBAC_POLICY["PMO"]),
        }

    # --- v102.0: Lightweight Async Job Queue ---

    @r.post("/jobs/submit")
    def jobs_submit(body: SubmitAsyncJobBody) -> Dict[str, Any]:
        actor = ACTIVE_ROLE.get()

        def _task_fn(report):
            if body.job_type == "policy_impact_scan":
                report(40, "正在执行六层血缘穿透扫描...")
                txt = str(body.payload.get("policy_change_text", "新版EAST 5.0要求增补绿色金融G44子分类并合并表外欠息"))
                res = prod_bridge.analyze_policy_lineage_impact(txt)
                report(95, "血缘穿透扫描完成")
                return res
            if body.job_type == "external_dq_sample":
                report(35, "正在执行只读限流采样...")
                tbl = str(body.payload.get("table_name", "rpt_east5_xdjj"))
                res = prod_bridge.run_external_dq_sample(table_name=tbl)
                report(95, "字段质量剖析完成")
                return res
            # default: autopilot_5_pillars
            report(30, "正在自治跑通五大核心生产力引擎...")
            res = core_prod.run_autopilot_end_to_end()
            report(95, "五大引擎自治演练收官")
            return res

        job = job_queue.submit(body.job_type, body.title, _task_fn, actor=actor)
        audit.record(actor, "SUBMIT_ASYNC_JOB", job["job_id"], "QUEUED", {"job_type": body.job_type})
        return job

    @r.get("/jobs")
    def jobs_list(limit: int = 30) -> Dict[str, Any]:
        jobs = job_queue.list_jobs(limit=limit)
        return {"total": len(jobs), "jobs": jobs}

    @r.get("/jobs/{job_id}")
    def jobs_detail(job_id: str) -> Dict[str, Any]:
        j = job_queue.get_job(job_id)
        if not j:
            raise HTTPException(status_code=404, detail=f"未找到后台任务: {job_id}")
        return j

    # --- v103.0 & v104.0: SQLite Snapshot Backup/Restore & Compliance Audit Export ---

    @r.post("/ops/backup")
    def ops_create_backup(body: CreateBackupBody) -> Dict[str, Any]:
        res = backup_ops.create_backup(label=body.label)
        audit.record(ACTIVE_ROLE.get(), "SQLITE_BACKUP_CREATE", res["backup_id"], "SUCCESS", {"bytes": res["size_bytes"]})
        return res

    @r.get("/ops/backups")
    def ops_list_backups() -> Dict[str, Any]:
        return backup_ops.list_backups()

    @r.post("/ops/restore/{backup_id}")
    def ops_restore_backup(backup_id: str) -> Dict[str, Any]:
        try:
            res = backup_ops.restore_backup(backup_id)
            audit.record(ACTIVE_ROLE.get(), "SQLITE_BACKUP_RESTORE", backup_id, "SUCCESS", {})
            return res
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc))

    @r.get("/ops/audit/export.csv")
    def ops_export_audit_csv(actor: str = "", action: str = "", limit: int = 500) -> Response:
        payload = backup_ops.export_audit_csv(actor=actor, action=action, limit=limit)
        return Response(
            content=payload,
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": 'attachment; filename="RegPilot_Compliance_Audit_Signed.csv"'},
        )

    return r
