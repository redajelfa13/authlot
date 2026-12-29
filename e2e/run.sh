#!/usr/bin/env bash
# The whole demo story in a real browser. Works with the Wi-Fi off. Takes a few minutes.
set -euo pipefail
cd "$(dirname "$0")/.."
(cd frontend && npm run build >/dev/null)
docker compose -f chain/docker-compose.yml up -d
pkill -f "python -m authlot" 2>/dev/null && sleep 2 || true
mkdir -p data
PYTHONPATH=backend .venv/bin/python -m authlot > data/app.log 2>&1 &
app=$!
trap 'kill $app' EXIT
for _ in $(seq 180); do
  curl -sf -m 2 http://127.0.0.1:8000/api/accounts >/dev/null && break
  kill -0 $app 2>/dev/null || { echo "The app stopped. See data/app.log."; exit 1; }
  sleep 1
done
.venv/bin/pytest e2e -p no:warnings -s -q "$@"
