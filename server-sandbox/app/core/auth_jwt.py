from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import time
from typing import Any, Dict, List, Optional

from app.core.state_store import StateStore

JWT_SECRET = os.getenv("REGPILOT_JWT_SECRET", "regpilot-banking-sdd-v101-hs256-secret-key")
JWT_TTL_SECONDS = int(os.getenv("REGPILOT_JWT_TTL", "43200"))  # 12 hours
MAX_FAILED_ATTEMPTS = 5
LOCKOUT_SECONDS = 900  # 15 minutes


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(segment: str) -> bytes:
    pad = "=" * ((4 - len(segment) % 4) % 4)
    return base64.urlsafe_b64decode(segment + pad)


def hash_password(password: str, salt: str) -> str:
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000)
    return dk.hex()


class BankingAuthManager:
    """SDD v121.0: SQLite 持久化银行用户库、5次输错防爆破锁定、HS256 JWT 与企业 SSO 适配层。"""

    def __init__(self, state_store: Optional[StateStore] = None) -> None:
        self.store = state_store
        self._users: Dict[str, Dict[str, Any]] = {}
        self._init_users()

    def _init_users(self) -> None:
        if self.store:
            persisted = self.store.get_kv("global_auth_users", None, scoped=False)
            if isinstance(persisted, dict) and persisted:
                self._users = persisted
                return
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
                "disabled": False,
                "failed_attempts": 0,
                "locked_until": 0,
            }
        self._save()

    def _save(self) -> None:
        if self.store:
            self.store.set_kv("global_auth_users", self._users, scoped=False)

    def list_accounts_public(self) -> List[Dict[str, Any]]:
        now = int(time.time())
        return [
            {
                "username": u["username"],
                "role": u["role"],
                "display_name": u["display_name"],
                "disabled": bool(u.get("disabled", False)),
                "locked": int(u.get("locked_until", 0)) > now,
            }
            for u in self._users.values()
        ]

    def create_user(self, username: str, password: str, role: str, display_name: str) -> Dict[str, Any]:
        uname = (username or "").strip().lower()
        if not uname or len(password or "") < 6:
            raise ValueError("用户名不能为空且密码长度不少于 6 位")
        if uname in self._users:
            raise ValueError(f"账号 {uname} 已存在")
        salt = f"regpilot_salt_{uname}"
        self._users[uname] = {
            "username": uname,
            "salt": salt,
            "password_hash": hash_password(password, salt),
            "role": role.strip().upper(),
            "display_name": display_name.strip() or uname,
            "disabled": False,
            "failed_attempts": 0,
            "locked_until": 0,
        }
        self._save()
        return {"username": uname, "role": role.strip().upper(), "display_name": display_name.strip() or uname}

    def toggle_user_status(self, username: str, disabled: bool) -> Dict[str, Any]:
        uname = (username or "").strip().lower()
        user = self._users.get(uname)
        if not user:
            raise ValueError(f"未找到账号: {uname}")
        user["disabled"] = bool(disabled)
        if not disabled:
            user["failed_attempts"] = 0
            user["locked_until"] = 0
        self._save()
        return {"username": uname, "disabled": user["disabled"]}

    def change_password(self, username: str, old_password: str, new_password: str) -> Dict[str, Any]:
        uname = (username or "").strip().lower()
        user = self._users.get(uname)
        if not user:
            raise ValueError(f"未找到账号: {uname}")
        if not hmac.compare_digest(hash_password(old_password or "", user["salt"]), user["password_hash"]):
            raise ValueError("原密码校验失败")
        if len(new_password or "") < 6:
            raise ValueError("新密码长度不少于 6 位")
        user["password_hash"] = hash_password(new_password, user["salt"])
        user["failed_attempts"] = 0
        user["locked_until"] = 0
        self._save()
        return {"status": "password_updated", "username": uname}

    def authenticate(self, username: str, password: str) -> Dict[str, Any]:
        uname = (username or "").strip().lower()
        user = self._users.get(uname)
        if not user:
            return {"ok": False, "code": 401, "error": "用户名或密码错误"}
        if user.get("disabled"):
            return {"ok": False, "code": 403, "error": f"账号 {uname} 已被管理员禁用"}
        now = int(time.time())
        if int(user.get("locked_until", 0)) > now:
            rem = int(user["locked_until"]) - now
            return {"ok": False, "code": 423, "error": f"账号因连续输错密码已锁定，请 {rem} 秒后重试或联系 PMO 解锁"}

        candidate = hash_password(password or "", user["salt"])
        if not hmac.compare_digest(candidate, user["password_hash"]):
            user["failed_attempts"] = int(user.get("failed_attempts", 0)) + 1
            if user["failed_attempts"] >= MAX_FAILED_ATTEMPTS:
                user["locked_until"] = now + LOCKOUT_SECONDS
                self._save()
                return {"ok": False, "code": 423, "error": f"连续 {MAX_FAILED_ATTEMPTS} 次密码错误，账号已自动锁定 15 分钟"}
            self._save()
            return {"ok": False, "code": 401, "error": f"用户名或密码错误（剩余重试次数：{MAX_FAILED_ATTEMPTS - user['failed_attempts']}）"}

        user["failed_attempts"] = 0
        user["locked_until"] = 0
        self._save()
        token = self.issue_jwt(user["username"], user["role"], user["display_name"])
        return {
            "ok": True,
            "access_token": token,
            "token_type": "bearer",
            "expires_in": JWT_TTL_SECONDS,
            "user": {
                "username": user["username"],
                "role": user["role"],
                "display_name": user["display_name"],
            },
        }

    def list_sso_providers(self) -> List[Dict[str, Any]]:
        """v122.0: 银行企业统一认证 SSO / LDAP / 企微 OAuth 适配清单。"""
        return [
            {"id": "bank_ldap", "name": "行内统一 AD / LDAP 域认证", "protocol": "LDAPS", "configured": bool(os.getenv("REGPILOT_LDAP_URL"))},
            {"id": "wecom_oauth", "name": "企业微信私有化 OAuth 2.0", "protocol": "OIDC", "configured": bool(os.getenv("REGPILOT_WECOM_CORPID"))},
            {"id": "bank_iam_oidc", "name": "商业银行 IAM 统一身份认证中心", "protocol": "OIDC/SAML2", "configured": bool(os.getenv("REGPILOT_OIDC_ISSUER"))},
        ]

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
