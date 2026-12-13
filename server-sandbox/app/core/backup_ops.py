from __future__ import annotations

import csv
import hashlib
import io
import sqlite3
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

from app.core.audit import AuditLedger
from app.core.state_store import StateStore


class BackupAndAuditOps:
    """SDD v103.0 ~ v104.0: SQLite 状态库一键热备快照/灾备恢复与等保审计底稿防篡改导出。"""

    def __init__(self, state_store: StateStore, audit: AuditLedger) -> None:
        self.store = state_store
        self.audit = audit
        if state_store.db_path == ":memory:":
            self.backup_dir = Path(tempfile.mkdtemp(prefix="regpilot_backups_"))
        else:
            self.backup_dir = Path(state_store.db_path).resolve().parent / "backups"
            self.backup_dir.mkdir(parents=True, exist_ok=True)

    def create_backup(self, label: str = "手动备份") -> Dict[str, Any]:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:18]
        backup_id = f"BKP-{ts}"
        dest_path = self.backup_dir / f"{backup_id}.db"
        dest_conn = sqlite3.connect(str(dest_path))
        try:
            self.store.conn.backup(dest_conn)
        finally:
            dest_conn.close()
        size_bytes = dest_path.stat().st_size
        return {
            "backup_id": backup_id,
            "label": label,
            "file_path": str(dest_path),
            "size_bytes": size_bytes,
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }

    def list_backups(self) -> Dict[str, Any]:
        items: List[Dict[str, Any]] = []
        for p in sorted(self.backup_dir.glob("BKP-*.db"), reverse=True):
            stat = p.stat()
            items.append(
                {
                    "backup_id": p.stem,
                    "size_bytes": stat.st_size,
                    "modified_at": datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
                }
            )
        return {"total_backups": len(items), "backups": items}

    def restore_backup(self, backup_id: str) -> Dict[str, Any]:
        src_path = self.backup_dir / f"{backup_id}.db"
        if not src_path.exists():
            raise ValueError(f"未找到备份快照: {backup_id}")
        src_conn = sqlite3.connect(str(src_path))
        try:
            src_conn.backup(self.store.conn)
        finally:
            src_conn.close()
        return {
            "status": "restored",
            "backup_id": backup_id,
            "restored_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }

    def export_audit_csv(self, actor: str = "", action: str = "", limit: int = 500) -> bytes:
        """导出带 SHA-256 完整性防篡改尾行签名的等保合规审计 CSV 底稿。"""
        entries = self.audit.list_logs(limit=limit)
        if actor:
            entries = [e for e in entries if actor.lower() in str(e.get("actor", "")).lower()]
        if action:
            entries = [e for e in entries if action.lower() in str(e.get("action", "")).lower()]

        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["timestamp", "actor", "action", "target", "status", "detail_json"])
        for e in entries:
            writer.writerow(
                [
                    e.get("timestamp", ""),
                    e.get("actor", ""),
                    e.get("action", ""),
                    e.get("target", ""),
                    e.get("status", ""),
                    str(e.get("detail", {})),
                ]
            )
        body_text = buf.getvalue()
        digest = hashlib.sha256(body_text.encode("utf-8")).hexdigest()
        writer.writerow(["#SHA256_SIGNATURE", digest, f"ROWS={len(entries)}", "REGPILOT_AUDIT_V104", "VERIFIED", ""])
        return ("\ufeff" + buf.getvalue()).encode("utf-8")
