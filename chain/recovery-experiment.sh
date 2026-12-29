#!/usr/bin/env bash
# Halts the chain for different durations, restarts ONLY the two stopped nodes and times recovery.
# Tests the Besu docs' claim that the round timeout doubles while the chain is halted.
set -euo pipefail
cd "$(dirname "$0")"

height() {
  local hex
  hex=$(curl -sf -m 3 -H 'Content-Type: application/json' \
    -d '{"jsonrpc":"2.0","method":"eth_blockNumber","params":[],"id":1}' \
    http://127.0.0.1:8545 | sed -n 's/.*"result" *: *"\(0x[0-9a-f]*\)".*/\1/p')
  [ -n "$hex" ] && echo $((hex))
}
wait_above() { local end=$((SECONDS + $2)); until [ "$(height || echo 0)" -gt "$1" ]; do [ $SECONDS -lt $end ] || return 1; sleep 1; done; }

for halt in ${*:-15 120}; do
  docker compose restart >/dev/null 2>&1 # every trial starts from fresh timeouts
  sleep 5
  h=$(height || echo 0); wait_above "$h" 120 || { echo "network did not start"; exit 1; }
  docker compose stop pharmacies regulateur >/dev/null 2>&1
  sleep "$halt"
  h=$(height)
  docker compose start pharmacies regulateur >/dev/null 2>&1
  t=$SECONDS
  if wait_above "$h" 600; then echo "halted ${halt}s -> new block $((SECONDS - t)) s after starting the 2 nodes"
  else echo "halted ${halt}s -> still no block after 600 s"; fi
done
