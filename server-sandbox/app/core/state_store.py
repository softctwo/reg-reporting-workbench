from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any, Dict, Optional

from app.core.workspace_context import scope_kv_key


class StateStore:
    """Lightweight SQLite persistence store for workbench settings, mounted catalog path, and adopted mappings."""

    def __init__(self, db_path: Optional[Path] = None) -> None:
        self.db_path = str(db_path) if db_path else ":memory:"
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS kv_state (
                key TEXT PRIMARY KEY,
                value_json TEXT NOT NULL
            )
            """
        )
        self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS adopted_mappings (
                table_name TEXT NOT NULL,
                field_name TEXT NOT NULL,
                payload_json TEXT NOT NULL,
                PRIMARY KEY (table_name, field_name)
            )
            """
        )
        self.conn.commit()

    def set_kv(self, key: str, value: Any, *, scoped: bool = True) -> None:
        actual_key = scope_kv_key(key) if scoped else key
        self.conn.execute(
            "INSERT OR REPLACE INTO kv_state (key, value_json) VALUES (?, ?)",
            (actual_key, json.dumps(value, ensure_ascii=False)),
        )
        self.conn.commit()

    def get_kv(self, key: str, default: Any = None, *, scoped: bool = True) -> Any:
        actual_key = scope_kv_key(key) if scoped else key
        row = self.conn.execute("SELECT value_json FROM kv_state WHERE key = ?", (actual_key,)).fetchone()
        if not row:
            return default
        return json.loads(row[0])

    def save_adopted_mapping(self, table_name: str, field_name: str, payload: Dict[str, Any]) -> None:
        self.conn.execute(
            "INSERT OR REPLACE INTO adopted_mappings (table_name, field_name, payload_json) VALUES (?, ?, ?)",
            (table_name, field_name, json.dumps(payload, ensure_ascii=False)),
        )
        self.conn.commit()

    def load_all_adopted_mappings(self) -> Dict[str, Dict[str, Dict[str, Any]]]:
        rows = self.conn.execute("SELECT table_name, field_name, payload_json FROM adopted_mappings").fetchall()
        result: Dict[str, Dict[str, Dict[str, Any]]] = {}
        for t, f, p in rows:
            result.setdefault(t, {})[f] = json.loads(p)
        return result
