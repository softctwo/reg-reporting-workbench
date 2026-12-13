from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional


class AuditLedger:
    """Append-only SQLite audit ledger for all sandbox & HITL operations."""

    def __init__(self, db_path: Optional[Path] = None) -> None:
        self.db_path = str(db_path) if db_path else ":memory:"
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                actor TEXT NOT NULL,
                action TEXT NOT NULL,
                target TEXT NOT NULL,
                status TEXT NOT NULL,
                detail_json TEXT NOT NULL
            )
            """
        )
        self.conn.commit()

    def record(
        self,
        actor: str,
        action: str,
        target: str,
        status: str,
        detail: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        detail_str = json.dumps(detail or {}, ensure_ascii=False)
        cur = self.conn.execute(
            "INSERT INTO audit_logs (timestamp, actor, action, target, status, detail_json) VALUES (?, ?, ?, ?, ?, ?)",
            (ts, actor, action, target, status, detail_str),
        )
        self.conn.commit()
        return {
            "id": cur.lastrowid,
            "timestamp": ts,
            "actor": actor,
            "action": action,
            "target": target,
            "status": status,
            "detail": detail or {},
        }

    def list_logs(self, limit: int = 50) -> List[Dict[str, Any]]:
        rows = self.conn.execute(
            "SELECT id, timestamp, actor, action, target, status, detail_json FROM audit_logs ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        result: List[Dict[str, Any]] = []
        for r in rows:
            result.append(
                {
                    "id": r["id"],
                    "timestamp": r["timestamp"],
                    "actor": r["actor"],
                    "action": r["action"],
                    "target": r["target"],
                    "status": r["status"],
                    "detail": json.loads(r["detail_json"]),
                }
            )
        return result

    def export_signed_chain(self, limit: int = 200) -> Dict[str, Any]:
        """Builds a tamper-evident SHA-256 hash chain over audit logs and renders Markdown report."""
        logs = list(reversed(self.list_logs(limit=limit)))
        prev_hash = "0" * 64
        chained: List[Dict[str, Any]] = []
        for entry in logs:
            payload = f"{prev_hash}|{entry['id']}|{entry['timestamp']}|{entry['actor']}|{entry['action']}|{entry['target']}|{entry['status']}"
            digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
            chained.append({**entry, "prev_hash": prev_hash[:12], "entry_hash": digest[:16]})
            prev_hash = digest

        md_lines = [
            "# RegPilot 金融监管报送实施工作台 — 操作合规审计证据报告",
            f"- **审计记录总数**：{len(chained)} 条",
            f"- **账本终态哈希指纹 (SHA-256)**：`{prev_hash}`",
            "",
            "| # | 时间 (UTC) | 执行主体 | 操作类型 | 目标对象 | 状态 | 哈希指纹 |",
            "| :-: | :--- | :--- | :--- | :--- | :-: | :--- |",
        ]
        for c in reversed(chained):
            md_lines.append(
                f"| {c['id']} | {c['timestamp']} | {c['actor']} | {c['action']} | {c['target'][:40]} | {c['status']} | `{c['entry_hash']}` |"
            )

        return {
            "total_entries": len(chained),
            "chain_head_sha256": prev_hash,
            "entries": list(reversed(chained)),
            "markdown_content": "\n".join(md_lines),
        }
