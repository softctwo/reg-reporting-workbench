from __future__ import annotations

import secrets
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.core.audit import AuditLedger


class HitlGateManager:
    """Manages mandatory Human-in-the-Loop approvals and one-time execution tokens."""

    def __init__(self, audit: AuditLedger) -> None:
        self.audit = audit
        self._requests: Dict[str, Dict[str, Any]] = {}
        self._tokens: Dict[str, str] = {}  # token -> req_id

    def create_request(
        self,
        agent_id: str,
        action_type: str,
        risk_level: str,
        title: str,
        preview_payload: Dict[str, Any],
        impact_scope: str,
    ) -> Dict[str, Any]:
        req_id = f"HITL-{uuid.uuid4().hex[:8].upper()}"
        req = {
            "id": req_id,
            "agent_id": agent_id,
            "action_type": action_type,
            "risk_level": risk_level,
            "title": title,
            "preview_payload": preview_payload,
            "impact_scope": impact_scope,
            "status": "PENDING",
            "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
            "reviewer": None,
            "comment": None,
            "token": None,
        }
        self._requests[req_id] = req
        self.audit.record(
            actor=agent_id,
            action=f"HITL_REQUEST:{action_type}",
            target=title,
            status="PENDING",
            detail={"req_id": req_id, "risk_level": risk_level},
        )
        return req

    def decide(
        self,
        req_id: str,
        approved: bool,
        reviewer: str = "实施顾问(桌面端)",
        comment: str = "",
    ) -> Dict[str, Any]:
        if req_id not in self._requests:
            raise KeyError(f"HITL request not found: {req_id}")
        req = self._requests[req_id]
        if req["status"] != "PENDING":
            raise ValueError(f"HITL request {req_id} already finalized: {req['status']}")

        req["reviewer"] = reviewer
        req["comment"] = comment
        req["decided_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

        if approved:
            token = f"tok_{secrets.token_hex(12)}"
            req["status"] = "APPROVED"
            req["token"] = token
            self._tokens[token] = req_id
        else:
            req["status"] = "REJECTED"

        self.audit.record(
            actor=reviewer,
            action=f"HITL_DECISION:{req['action_type']}",
            target=req["title"],
            status=req["status"],
            detail={"req_id": req_id, "comment": comment},
        )
        return req

    def consume_token(self, token: Optional[str]) -> Dict[str, Any]:
        if not token or token not in self._tokens:
            raise PermissionError("无效或已消费的 HITL 审批令牌，高危操作被沙箱门禁拦截。")
        req_id = self._tokens.pop(token)
        req = self._requests[req_id]
        req["status"] = "EXECUTED"
        self.audit.record(
            actor=req["agent_id"],
            action=f"HITL_CONSUMED:{req['action_type']}",
            target=req["title"],
            status="EXECUTED",
            detail={"req_id": req_id},
        )
        return req

    def list_requests(self) -> List[Dict[str, Any]]:
        return list(reversed(list(self._requests.values())))

    def get_request(self, req_id: str) -> Dict[str, Any]:
        if req_id not in self._requests:
            raise KeyError(f"HITL request not found: {req_id}")
        return self._requests[req_id]
