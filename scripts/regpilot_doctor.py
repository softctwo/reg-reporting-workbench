#!/usr/bin/env python3
"""RegPilot 3.0 (SDD v138.0) — 银行现场部署环境一键体检 CLI (regpilot-doctor)."""
from __future__ import annotations

import importlib.util
import platform
import shutil
import sys


def main() -> int:
    checks = [
        ("Python >= 3.9", sys.version_info >= (3, 9), sys.version.split()[0]),
        ("OS / Arch", True, f"{platform.system()} {platform.machine()}"),
        ("FastAPI", importlib.util.find_spec("fastapi") is not None, "installed" if importlib.util.find_spec("fastapi") else "missing"),
        ("DuckDB", importlib.util.find_spec("duckdb") is not None, "installed" if importlib.util.find_spec("duckdb") else "missing"),
        ("python-docx", importlib.util.find_spec("docx") is not None, "installed" if importlib.util.find_spec("docx") else "missing"),
        ("openpyxl", importlib.util.find_spec("openpyxl") is not None, "installed" if importlib.util.find_spec("openpyxl") else "missing"),
        ("Disk >= 1GB", shutil.disk_usage(".").free >= 1_000_000_000, f"{shutil.disk_usage('.').free // (1024**3)} GB free"),
        ("Local ASR (faster-whisper/funasr)", any(importlib.util.find_spec(m) for m in ("faster_whisper", "funasr")), "optional"),
    ]
    print("=== RegPilot 3.0 (SDD v140.0 GA) Environment Doctor ===")
    failed = 0
    for name, ok, detail in checks:
        tag = "PASS" if ok else ("INFO" if detail == "optional" else "FAIL")
        if tag == "FAIL":
            failed += 1
        print(f"[{tag}] {name:<35} -> {detail}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
