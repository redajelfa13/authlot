#!/usr/bin/env bash
# Stops the 4 nodes. The chain is kept.
set -euo pipefail
cd "$(dirname "$0")"
docker compose -f chain/docker-compose.yml stop
