#!/usr/bin/env bash
# Films the demo story into video/authlot-demo.mp4. Takes about 5 minutes.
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
.venv/bin/python e2e/record.py
