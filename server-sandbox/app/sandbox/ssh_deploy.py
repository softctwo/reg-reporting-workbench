from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Generator, List, Optional

from app.core.audit import AuditLedger


VIRTUAL_HOSTS: List[Dict[str, Any]] = [
    {
        "host_id": "UAT-REG-APP-01",
        "ip": "10.18.42.101",
        "port": 22,
        "env": "UAT",
        "role": "监管报送平台应用节点 (1104/EAST5/金数)",
        "os": "Kylin Linux Advanced Server V10 (SP3)",
        "current_version": "reg-platform-v5.4.1-2026Q3",
        "status": "ONLINE",
        "cpu_usage": "22%",
        "mem_free_gb": 18.4,
        "disk_free_gb": 142.0,
    },
    {
        "host_id": "UAT-RDM-DB-01",
        "ip": "10.18.42.102",
        "port": 22,
        "env": "UAT",
        "role": "统一监管集市数仓与调度节点 (RDM/ETL)",
        "os": "Kylin Linux Advanced Server V10 (SP3)",
        "current_version": "rdm-etl-pack-v5.4.1",
        "status": "ONLINE",
        "cpu_usage": "34%",
        "mem_free_gb": 41.2,
        "disk_free_gb": 580.0,
    },
    {
        "host_id": "PROD-REG-APP-02",
        "ip": "10.18.99.202",
        "port": 22,
        "env": "PROD (准生产/生产备机)",
        "role": "生产监管报送核心应用节点",
        "os": "EulerOS 2.0 (SP10)",
        "current_version": "reg-platform-v5.4.1-2026Q3",
        "status": "ONLINE",
        "cpu_usage": "16%",
        "mem_free_gb": 54.0,
        "disk_free_gb": 820.0,
    },
]


class SshDeployEngine:
    """Supports both built-in virtual banking intranet cluster sandbox and real Paramiko SSH deployment."""

    def __init__(self, audit: AuditLedger) -> None:
        self.audit = audit
        self.hosts: List[Dict[str, Any]] = [dict(h) for h in VIRTUAL_HOSTS]
        self.history: List[Dict[str, Any]] = []

    def list_hosts(self) -> List[Dict[str, Any]]:
        return self.hosts

    def get_host(self, host_id: str) -> Dict[str, Any]:
        for h in self.hosts:
            if h["host_id"] == host_id:
                return h
        raise KeyError(f"Unknown host_id: {host_id}")

    def list_history(self) -> List[Dict[str, Any]]:
        return list(reversed(self.history))

    def stream_deploy(
        self,
        mode: str,
        host_id: str,
        package_version: str = "reg-platform-v5.4.2-2026Q4",
        ssh_override: Optional[Dict[str, Any]] = None,
        fault_inject: str = "none",
    ) -> Generator[Dict[str, Any], None, None]:
        deploy_id = f"DEP-{uuid.uuid4().hex[:8].upper()}"
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

        if ssh_override and ssh_override.get("host"):
            yield from self._stream_real_ssh(deploy_id, ssh_override, package_version)
            return

        host = self.get_host(host_id)
        prev_version = host["current_version"]
        mode_label = "智能一键部署" if mode == "ONECLICK" else "AI SSH 远程服务器部署"

        if fault_inject in ("port_conflict", "disk_full", "flyway_checksum"):
            yield from self._stream_fault_and_diagnosis(deploy_id, mode, host, package_version, fault_inject, ts)
            return

        steps = [
            (
                "preflight",
                "1/6 SSH 握手与环境资源预检",
                [
                    f"[SSH] Connecting to regops@{host['ip']}:{host['port']} ({host['host_id']}) ...",
                    f"[SSH] Authenticated via bastion key fingerprint SHA256:9fA2..cE81 ({host['os']})",
                    f"[PREFLIGHT] CPU={host['cpu_usage']} | FreeMem={host['mem_free_gb']}GB | FreeDisk={host['disk_free_gb']}GB -> OK",
                    "[PREFLIGHT] Port 8080/8443/5432 check passed; Java 17 & Python 3.11 runtime verified.",
                ],
            ),
            (
                "backup",
                "2/6 自动快照备份现网制品与 RDM 元数据",
                [
                    f"[BACKUP] Archiving /opt/reg-platform/{prev_version} -> /data/backup/{prev_version}_{deploy_id}.tar.gz",
                    "[BACKUP] Dumping RDM metadata & rule config snapshot (sha256 verified) -> DONE",
                ],
            ),
            (
                "upload",
                "3/6 SCP 分发增量包与校验摘要",
                [
                    f"[SCP] Uploading {package_version}.tar.gz (148.6 MB) to {host['ip']}:/opt/reg-platform/releases/",
                    "[SCP] 100% |████████████████████████████| 148.6MB 82.4MB/s ETA 00:00",
                    "[VERIFY] SHA-256 checksum matched release manifest.",
                ],
            ),
            (
                "migrate",
                "4/6 执行 RDM 集市增量 DDL & IT-Mapping 规则迁移",
                [
                    "[MIGRATE] Running Flyway V2026.12.13__patch_it_map_001_002.sql on RDM schema ...",
                    "[MIGRATE] Updated C3985 industry code lookup & off_bs_int_due aggregation rule.",
                    "[MIGRATE] Loaded 1104 G01 / EAST 5.0 / PBOC_FIN cross-regime rule pack v5.4.2 -> OK",
                ],
            ),
            (
                "restart",
                "5/6 优雅停机与滚动重启报送服务",
                [
                    "[SYSTEMD] systemctl stop reg-reporting-engine.service (graceful drain 2.1s)",
                    f"[SYSTEMD] Linking /opt/reg-platform/current -> /opt/reg-platform/releases/{package_version}",
                    "[SYSTEMD] systemctl start reg-reporting-engine.service -> active (running)",
                ],
            ),
            (
                "healthcheck",
                "6/6 AI 日志诊断与冒烟健康检查",
                [
                    f"[HEALTH] GET http://{host['ip']}:8080/actuator/health -> 200 OK (UP)",
                    "[AI-LOG-DIAG] Scanned last 200 startup lines: 0 ERROR, 0 WARN, RDM pool initialized (16/16).",
                    f"[DONE] {mode_label} 成功！主机 {host['host_id']} 已升级至 {package_version}。",
                ],
            ),
        ]

        for step_key, step_title, lines in steps:
            yield {
                "event": "step",
                "deploy_id": deploy_id,
                "step_key": step_key,
                "step_title": step_title,
                "status": "RUNNING",
                "lines": lines,
            }

        host["current_version"] = package_version
        record = {
            "deploy_id": deploy_id,
            "mode": mode,
            "host_id": host_id,
            "ip": host["ip"],
            "previous_version": prev_version,
            "package_version": package_version,
            "status": "SUCCESS",
            "timestamp": ts,
        }
        self.history.append(record)
        self.audit.record(
            actor="12_oneclick_deployer" if mode == "ONECLICK" else "13_ssh_remote_deployer",
            action=f"DEPLOY:{mode}",
            target=f"{host_id} ({package_version})",
            status="SUCCESS",
            detail=record,
        )
        yield {"event": "done", "deploy_id": deploy_id, "record": record}

    def _stream_real_ssh(
        self, deploy_id: str, ssh_override: Dict[str, Any], package_version: str
    ) -> Generator[Dict[str, Any], None, None]:
        """Real Paramiko SSH probe/command adapter when user supplies real host credentials."""
        import paramiko

        host_ip = ssh_override["host"]
        port = int(ssh_override.get("port", 22))
        username = ssh_override.get("username", "root")
        password = ssh_override.get("password")
        command = ssh_override.get(
            "command",
            "uname -a && uptime && df -h / | tail -n 1 && echo 'RegPilot SSH Preflight OK'",
        )

        yield {
            "event": "step",
            "deploy_id": deploy_id,
            "step_key": "ssh_connect",
            "step_title": "1/2 建立真实 SSH 连接并执行远程探测/部署指令",
            "status": "RUNNING",
            "lines": [f"[REAL-SSH] Connecting to {username}@{host_ip}:{port} ..."],
        }

        client = paramiko.SSHClient()
        client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        try:
            client.connect(
                hostname=host_ip,
                port=port,
                username=username,
                password=password,
                timeout=8,
            )
            _, stdout, stderr = client.exec_command(command, timeout=15)
            out_lines = [l.rstrip() for l in stdout.readlines()]
            err_lines = [f"[STDERR] {l.rstrip()}" for l in stderr.readlines()]
            exit_code = stdout.channel.recv_exit_status()
            status = "SUCCESS" if exit_code == 0 else "FAILED"
            yield {
                "event": "step",
                "deploy_id": deploy_id,
                "step_key": "ssh_exec",
                "step_title": "2/2 远程命令执行输出",
                "status": status,
                "lines": out_lines + err_lines + [f"[EXIT_CODE] {exit_code}"],
            }
            record = {
                "deploy_id": deploy_id,
                "mode": "SSH_REMOTE_REAL",
                "host_id": host_ip,
                "ip": host_ip,
                "package_version": package_version,
                "status": status,
                "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
            }
            self.history.append(record)
            self.audit.record(
                actor="13_ssh_remote_deployer",
                action="DEPLOY:SSH_REMOTE_REAL",
                target=f"{username}@{host_ip}:{port}",
                status=status,
                detail={"exit_code": exit_code},
            )
            yield {"event": "done", "deploy_id": deploy_id, "record": record}
        except Exception as exc:
            err_msg = f"[REAL-SSH ERROR] {exc}"
            yield {
                "event": "step",
                "deploy_id": deploy_id,
                "step_key": "ssh_error",
                "step_title": "SSH 连接或执行失败",
                "status": "FAILED",
                "lines": [err_msg],
            }
            self.audit.record(
                actor="13_ssh_remote_deployer",
                action="DEPLOY:SSH_REMOTE_REAL",
                target=f"{username}@{host_ip}:{port}",
                status="FAILED",
                detail={"error": str(exc)},
            )
            yield {"event": "done", "deploy_id": deploy_id, "record": {"deploy_id": deploy_id, "status": "FAILED", "error": str(exc)}}
        finally:
            client.close()

    def stream_rollback(
        self, host_id: str, target_version: str = "reg-platform-v5.4.1-2026Q3"
    ) -> Generator[Dict[str, Any], None, None]:
        host = self.get_host(host_id)
        deploy_id = f"RBK-{uuid.uuid4().hex[:8].upper()}"
        yield {
            "event": "step",
            "deploy_id": deploy_id,
            "step_key": "rollback",
            "step_title": "1/2 恢复备份快照并切换软链",
            "status": "RUNNING",
            "lines": [
                f"[ROLLBACK] Stopping reg-reporting-engine on {host['host_id']} ({host['ip']}) ...",
                f"[ROLLBACK] Restoring backup archive for {target_version} ...",
                f"[ROLLBACK] Switching /opt/reg-platform/current -> {target_version}",
            ],
        }
        yield {
            "event": "step",
            "deploy_id": deploy_id,
            "step_key": "verify",
            "step_title": "2/2 服务拉起与回滚健康核验",
            "status": "RUNNING",
            "lines": [
                "[SYSTEMD] systemctl start reg-reporting-engine.service -> active (running)",
                f"[HEALTH] GET http://{host['ip']}:8080/actuator/health -> 200 OK (UP)",
                f"[DONE] 主机 {host['host_id']} 已安全回滚至 {target_version}。",
            ],
        }
        host["current_version"] = target_version
        rec = {
            "deploy_id": deploy_id,
            "mode": "ROLLBACK",
            "host_id": host_id,
            "ip": host["ip"],
            "package_version": target_version,
            "status": "ROLLED_BACK",
            "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        }
        self.history.append(rec)
        self.audit.record(
            actor="13_ssh_remote_deployer",
            action="DEPLOY:ROLLBACK",
            target=f"{host_id} ({target_version})",
            status="ROLLED_BACK",
            detail=rec,
        )
        yield {"event": "done", "deploy_id": deploy_id, "record": rec}

    def _stream_fault_and_diagnosis(
        self,
        deploy_id: str,
        mode: str,
        host: Dict[str, Any],
        package_version: str,
        fault_inject: str,
        ts: str,
    ) -> Generator[Dict[str, Any], None, None]:
        fault_map = {
            "port_conflict": (
                "5/6 滚动重启失败：8080 端口被僵尸进程占用",
                [
                    f"[SSH] Connected to {host['host_id']} ({host['ip']}), backup & upload completed.",
                    "[SYSTEMD] Starting reg-reporting-engine.service ...",
                    "[ERROR] java.net.BindException: Address already in use (port 8080, PID 41892 old-reg-agent)",
                    "[HEALTH] GET /actuator/health -> Connection Refused (FAILED)",
                ],
                "AI 根因诊断：检测到旧版残留进程 PID 41892 未释放 8080 端口。建议执行 `kill -15 41892 && systemctl restart reg-reporting-engine` 或点击一键自愈回滚。",
            ),
            "disk_full": (
                "2/6 备份预检阻断：/data/backup 分区剩余空间不足",
                [
                    f"[SSH] Connected to {host['host_id']} ({host['ip']})",
                    "[PREFLIGHT] df -h /data/backup -> 99% Used (Free: 0.4GB < Required 5.0GB)",
                    "[ERROR] Pre-deployment safety gate aborted to prevent corrupted archive.",
                ],
                "AI 根因诊断：备份目录历史日志与旧快照占满磁盘。建议清理 30 天前 `/data/backup/*.tar.gz`（预计释放 42GB）后重试发布。",
            ),
            "flyway_checksum": (
                "4/6 RDM 库表迁移失败：Flyway 脚本校验和冲突",
                [
                    f"[SSH] Connected to {host['host_id']} ({host['ip']}), backup completed.",
                    "[MIGRATE] Running Flyway V2026.12.13__patch_it_map_001_002.sql ...",
                    "[ERROR] Validate failed: Migration checksum mismatch for migration version 2026.12.13",
                    "[ROLLBACK-GUARD] Database transaction automatically rolled back; application untouched.",
                ],
                "AI 根因诊断：UAT 环境曾手工执行过热修脚本导致 Flyway checksum 不一致。建议先执行 `flyway repair` 同步元数据表后重新发布。",
            ),
        }
        title, lines, ai_diag = fault_map[fault_inject]
        yield {
            "event": "step",
            "deploy_id": deploy_id,
            "step_key": f"fault_{fault_inject}",
            "step_title": title,
            "status": "FAILED",
            "lines": lines + [f"[AI-SELF-HEAL] {ai_diag}"],
        }
        rec = {
            "deploy_id": deploy_id,
            "mode": f"{mode}_FAULT_DRILL",
            "host_id": host["host_id"],
            "ip": host["ip"],
            "package_version": package_version,
            "status": "FAILED",
            "fault_inject": fault_inject,
            "ai_diagnosis": ai_diag,
            "timestamp": ts,
        }
        self.history.append(rec)
        self.audit.record(
            actor="13_ssh_remote_deployer",
            action=f"DEPLOY_FAULT_DRILL:{fault_inject}",
            target=host["host_id"],
            status="FAILED",
            detail=rec,
        )
        yield {"event": "done", "deploy_id": deploy_id, "record": rec}

    def generate_deploy_bundle(self, host_id: str, package_version: str = "reg-platform-v5.4.2-2026Q4") -> Dict[str, Any]:
        host = self.get_host(host_id)
        deploy_sh = f"""#!/usr/bin/env bash
# Auto-generated by RegPilot AI SSH Remote Deployer
# Target Host: {host['host_id']} ({host['ip']}) | Package: {package_version}
set -euo pipefail

APP_DIR="/opt/reg-platform"
BACKUP_DIR="/data/backup"
PKG="{package_version}"

echo "[1/5] Preflight disk & port check..."
df -h /opt /data/backup
ss -tlnp | grep 8080 || true

echo "[2/5] Backup current release ({host['current_version']})..."
tar -czf "${{BACKUP_DIR}}/{host['current_version']}_$(date +%Y%m%d%H%M%S).tar.gz" -C "${{APP_DIR}}" current

echo "[3/5] Apply RDM incremental SQL migration..."
flyway -locations=filesystem:${{APP_DIR}}/releases/${{PKG}}/sql migrate

echo "[4/5] Graceful switch & restart systemd service..."
systemctl stop reg-reporting-engine.service
ln -sfn "${{APP_DIR}}/releases/${{PKG}}" "${{APP_DIR}}/current"
systemctl start reg-reporting-engine.service

echo "[5/5] Smoke health check..."
curl -fsS http://127.0.0.1:8080/actuator/health
echo "Deploy ${{PKG}} completed successfully!"
"""
        ansible_yml = f"""---
- name: RegPilot Regulatory Reporting Platform Rollout ({package_version})
  hosts: {host['host_id']}
  become: true
  vars:
    package_version: "{package_version}"
    backup_version: "{host['current_version']}"
  tasks:
    - name: Preflight memory & disk validation
      command: df -h /opt /data/backup
      changed_when: false
    - name: Archive current release before upgrade
      archive:
        path: /opt/reg-platform/current
        dest: "/data/backup/{{{{ backup_version }}}}.tar.gz"
    - name: Distribute release artifact via SCP
      copy:
        src: "artifacts/{{{{ package_version }}}}.tar.gz"
        dest: "/opt/reg-platform/releases/{{{{ package_version }}}}.tar.gz"
    - name: Execute RDM Flyway DDL/Mapping migration
      command: "/opt/reg-platform/bin/flyway migrate -target={{{{ package_version }}}}"
    - name: Restart regulatory reporting engine
      systemd:
        name: reg-reporting-engine
        state: restarted
    - name: Verify actuator health endpoint
      uri:
        url: "http://127.0.0.1:8080/actuator/health"
        status_code: 200
"""
        return {
            "host_id": host_id,
            "package_version": package_version,
            "deploy_sh": deploy_sh,
            "ansible_playbook": ansible_yml,
        }

