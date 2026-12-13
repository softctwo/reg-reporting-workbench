#!/usr/bin/env python3
"""RegPilot 3.0 (SDD v137.0) — 真进程端到端冒烟验收脚本 (smoke_e2e.py)."""
from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

import httpx


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    srv = root / "server-sandbox"
    py = srv / ".venv" / "bin" / "python3"
    python_bin = str(py) if py.exists() else sys.executable
    port = 18099

    proc = subprocess.Popen(
        [python_bin, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port)],
        cwd=str(srv),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        base = f"http://127.0.0.1:{port}"
        for _ in range(30):
            try:
                if httpx.get(f"{base}/api/health", timeout=1.0).status_code == 200:
                    break
            except Exception:
                time.sleep(0.25)

        h = httpx.get(f"{base}/api/health", timeout=5.0).json()
        assert h["status"] == "ok" and h["agents_loaded"] == 13

        login = httpx.post(f"{base}/api/auth/login", json={"username": "pmo", "password": "RegPilot@2026"}, timeout=5.0).json()
        headers = {"Authorization": f"Bearer {login['access_token']}"}

        gate = httpx.post(f"{base}/api/v3/precheck/run", json={"table_name": "rpt_east5_xdjj"}, headers=headers, timeout=5.0).json()
        assert gate["certificate_id"].startswith("CERT-")

        met = httpx.get(f"{base}/api/metrics", timeout=5.0)
        assert met.status_code == 200 and "regpilot_sandbox_tables_total" in met.text

        openapi = httpx.get(f"{base}/openapi.json", timeout=5.0).json()
        print(f"[PASS] Live uvicorn E2E smoke passed! OpenAPI endpoints: {len(openapi['paths'])}, Cert: {gate['certificate_id']}")
        return 0
    finally:
        proc.terminate()
        proc.wait(timeout=5)


if __name__ == "__main__":
    raise SystemExit(main())
