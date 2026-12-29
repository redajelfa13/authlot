#!/usr/bin/env bash
# Starts the 4 nodes, then the app on http://127.0.0.1:8000. Ctrl+C stops the app only.
set -euo pipefail
cd "$(dirname "$0")"
[ -d chain/network ] || ./chain/init.sh
[ -f contracts/out/AuthLot.sol/AuthLot.json ] || { echo "Run ./scripts/setup.sh first."; exit 1; }
[ -f frontend/dist/index.html ] || { echo "Run ./scripts/setup.sh first."; exit 1; }
docker compose -f chain/docker-compose.yml up -d
PYTHONPATH=backend exec .venv/bin/python -m authlot
