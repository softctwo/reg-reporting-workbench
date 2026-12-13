from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import time
from typing import Any, Dict, List, Optional

JWT_SECRET = os.getenv("REGPILOT_JWT_SECRET", "regpilot-banking-sdd-v101-hs256-secret-key")
JWT_TTL_SECONDS = int(os.getenv("REGPILOT_JWT_TTL", "43200"))  # 12 hours


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(segment: str) -> bytes:
    pad = "=" * ((4 - len(segment) % 4) % 4)
    return base64.urlsafe_b64decode(segment + pad)


def hash_password(password: str, salt: str) -> str:
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000)
    return dk.hex()


class BankingAuthManager:
    """SDD v101.0: 金融级等保认证与 HS256 JWT 签发/验签引擎（标准库零外部依赖）。"""

    def __init__(self) -> None:
        self._users: Dict[str, Dict[str, str]] = {}
        seed = [
            ("pmo", "RegPilot@2026", "PMO", "张楠 · 监管报送项目经理"),
            ("approver", "Approve@2026", "BANK_APPROVER", "李媛 · 总行风控/科技审批人"),
            ("etldev", "EtlDev@2026", "ETL_DEV", "王工 · 科技部数仓 ETL 研发"),
            ("qatester", "QaTest@2026", "QA_TESTER", "陈测 · 监管数据测试 QA"),
        ]
        for username, pwd, role, display in seed:
            salt = f"regpilot_salt_{username}"
            self._users[username] = {
                "username": username,
                "salt": salt,
                "password_hash": hash_password(pwd, salt),
                "role": role,
                "display_name": display,
            }

    def list_accounts_public(self) -> List[Dict[str, str]]:
        return [
            {"username": u["username"], "role": u["role"], "display_name": u["display_name"]}
            for u in self._users.values()
        ]

    def authenticate(self, username: str, password: str) -> Optional[Dict[str, Any]]:
        user = self._users.get((username or "").strip().lower())
        if not user:
            return None
        candidate = hash_password(password or "", user["salt"])
        if not hmac.compare_digest(candidate, user["password_hash"]):
            return None
        token = self.issue_jwt(user["username"], user["role"], user["display_name"])
        return {
            "access_token": token,
            "token_type": "bearer",
            "expires_in": JWT_TTL_SECONDS,
            "user": {
                "username": user["username"],
                "role": user["role"],
                "display_name": user["display_name"],
            },
        }

    def issue_jwt(self, username: str, role: str, display_name: str) -> str:
        now = int(time.time())
        header = {"alg": "HS256", "typ": "JWT"}
        payload = {
            "sub": username,
            "role": role,
            "display_name": display_name,
            "iat": now,
            "exp": now + JWT_TTL_SECONDS,
        }
        h_b64 = _b64url_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
        p_b64 = _b64url_encode(json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))
        signing_input = f"{h_b64}.{p_b64}".encode("ascii")
        sig = hmac.new(JWT_SECRET.encode("utf-8"), signing_input, hashlib.sha256).digest()
        return f"{h_b64}.{p_b64}.{_b64url_encode(sig)}"

    def verify_jwt(self, token: str) -> Dict[str, Any]:
        parts = (token or "").split(".")
        if len(parts) != 3:
            raise ValueError("JWT 格式非法")
        h_b64, p_b64, s_b64 = parts
        signing_input = f"{h_b64}.{p_b64}".encode("ascii")
        expected_sig = _b64url_encode(hmac.new(JWT_SECRET.encode("utf-8"), signing_input, hashlib.sha256).digest())
        if not hmac.compare_digest(expected_sig, s_b64):
            raise ValueError("JWT 签名校验失败")
        payload = json.loads(_b64url_decode(p_b64).decode("utf-8"))
        if int(payload.get("exp", 0)) < int(time.time()):
            raise ValueError("JWT 已过期，请重新登录")
        return payload
