from __future__ import annotations

import pytest

from app.core.audit import AuditLedger
from app.core.hitl import HitlGateManager
from app.sandbox.ssh_deploy import SshDeployEngine


def test_hitl_gate_one_time_token_and_audit():
    audit = AuditLedger()
    hitl = HitlGateManager(audit)

    req = hitl.create_request(
        agent_id="13_ssh_remote_deployer",
        action_type="deploy_execute",
        risk_level="HIGH",
        title="部署 reg-platform-v5.4.2 至 PROD-REG-APP-02",
        preview_payload={"host_id": "PROD-REG-APP-02"},
        impact_scope="生产备机服务滚动重启(约3秒)",
    )
    assert req["status"] == "PENDING"

    with pytest.raises(PermissionError):
        hitl.consume_token("invalid_token")

    approved = hitl.decide(req["id"], approved=True, reviewer="资深实施经理", comment="已核对变更单")
    assert approved["status"] == "APPROVED"
    token = approved["token"]
    assert token is not None

    consumed = hitl.consume_token(token)
    assert consumed["status"] == "EXECUTED"

    # Second use of same one-time token must fail
    with pytest.raises(PermissionError):
        hitl.consume_token(token)

    logs = audit.list_logs()
    assert len(logs) == 3


def test_virtual_ssh_deploy_and_rollback():
    audit = AuditLedger()
    deployer = SshDeployEngine(audit)

    events = list(deployer.stream_deploy("SSH_REMOTE", "PROD-REG-APP-02", "reg-platform-v5.4.2-2026Q4"))
    assert any(e["event"] == "step" and e["step_key"] == "migrate" for e in events)
    assert events[-1]["event"] == "done"
    assert events[-1]["record"]["status"] == "SUCCESS"
    assert deployer.get_host("PROD-REG-APP-02")["current_version"] == "reg-platform-v5.4.2-2026Q4"

    rbk_events = list(deployer.stream_rollback("PROD-REG-APP-02", "reg-platform-v5.4.1-2026Q3"))
    assert rbk_events[-1]["record"]["status"] == "ROLLED_BACK"
    assert deployer.get_host("PROD-REG-APP-02")["current_version"] == "reg-platform-v5.4.1-2026Q3"
