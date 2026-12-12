#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
export PATH="/Users/srr/.nvm/versions/node/v26.7.0/bin:$PATH"

echo ">>> Starting RegPilot Server Sandbox (http://127.0.0.1:8000)..."
(cd "$ROOT_DIR/server-sandbox" && PYTHONPATH=. .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000) &
SERVER_PID=$!

echo ">>> Starting RegPilot Desktop Client (http://127.0.0.1:5173)..."
(cd "$ROOT_DIR/desktop-client" && npm run dev -- --host 127.0.0.1 --port 5173) &
CLIENT_PID=$!

trap "kill $SERVER_PID $CLIENT_PID 2>/dev/null || true" EXIT
wait
