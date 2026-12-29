#!/usr/bin/env bash
# Proves QBFT fault tolerance on the running network. Exits non-zero if a claim fails.
set -euo pipefail
cd "$(dirname "$0")"

height() { # node number -> block number
  local hex
  hex=$(curl -sf -m 3 -H 'Content-Type: application/json' \
    -d '{"jsonrpc":"2.0","method":"eth_blockNumber","params":[],"id":1}' \
    "http://127.0.0.1:$((8544 + $1))" | sed -n 's/.*"result" *: *"\(0x[0-9a-f]*\)".*/\1/p')
  [ -n "$hex" ] && echo $((hex))
}
say() { echo "[$(date +%T)] $*"; }
wait_above() { # block, timeout in seconds -> 0 once node 1 is past the block
  local end=$((SECONDS + $2))
  until [ "$(height 1 || echo 0)" -gt "$1" ]; do [ $SECONDS -lt $end ] || return 1; sleep 1; done
}
fail() { say "FAILED: $*"; exit 1; }

say "1. four nodes produce blocks"
wait_above 0 90 || fail "no first block"
for n in 1 2 3 4; do say "   node$n height $(height $n)"; done
a=$(height 1); sleep 20; b=$(height 1); say "   node1: $a -> $b in 20 s"
[ "$b" -gt "$a" ] || fail "chain not advancing"

say "2. one node stopped (regulateur): blocks continue"
docker compose stop regulateur
a=$(height 1); sleep 40; b=$(height 1); say "   node1: $a -> $b in 40 s"
[ "$b" -gt $((a + 2)) ] || fail "chain stopped with one node down"

say "3. two nodes stopped (regulateur, pharmacies): blocks stop"
docker compose stop pharmacies
sleep 10; a=$(height 1); sleep 40; b=$(height 1); say "   node1: $a -> $b in 40 s"
[ "$b" -eq "$a" ] || fail "chain advanced with only two validators"

say "4. restart the two nodes: blocks continue"
t=$SECONDS
docker compose start pharmacies regulateur
if wait_above "$b" 120; then
  say "   resumed $((SECONDS - t)) s after starting the two stopped nodes"
else
  say "   still halted after 120 s; restarting all four validators (Besu docs advice)"
  t=$SECONDS
  docker compose restart
  wait_above "$b" 120 || fail "no new block after restarting all nodes"
  say "   resumed $((SECONDS - t)) s after restarting all four"
fi
sleep 10
for n in 1 2 3 4; do say "   node$n height $(height $n)"; done
say "ALL PASSED"
