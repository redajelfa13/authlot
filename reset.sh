#!/usr/bin/env bash
# Puts the demo back to its starting state (the app must be running).
set -euo pipefail
curl -sS --fail-with-body -X POST -H 'Content-Type: application/json' -d '{}' http://127.0.0.1:8000/api/demo/reset
echo
