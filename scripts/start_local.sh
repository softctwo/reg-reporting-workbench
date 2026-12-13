#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
echo "=== Starting RegPilot 4.0 (SDD v150.0 LTS) Dual-Plane Workbench ==="

(
  cd "$ROOT_DIR/server-sandbox"
  PYTHONPATH=. .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
) &
BACKEND_PID=$!

trap 'kill "$BACKEND_PID" 2>/dev/null || true' EXIT

echo "Waiting for Server Sandbox on http://127.0.0.1:8000/api/health ..."
for _ in $(seq 1 30); do
  if curl -fsS http://127.0.0.1:8000/api/health >/dev/null 2>&1; then
    echo "✓ Server Sandbox is online (230 OpenAPI endpoints)"
    break
  fi
  sleep 0.5
done

cd "$ROOT_DIR/desktop-client"
npm run dev
