#!/usr/bin/env bash
# Run before the defence, after ./start.sh: Docker, the 4 nodes and their ports, blocks, one customer page.
cd "$(dirname "$0")"
failed=0
ok() { echo "  OK    $1"; }
ko() { echo "  FAIL  $1"; echo "        $2"; failed=1; }

docker info >/dev/null 2>&1 && ok "Docker answers" || ko "Docker does not answer" "Start Docker, then ./start.sh"

height() {
  curl -s -m 3 -H 'content-type: application/json' -d '{"jsonrpc":"2.0","method":"eth_blockNumber","params":[],"id":1}' \
    "http://127.0.0.1:$1" | grep -o '0x[0-9a-f]*'
}
port=8545
for node in fabricant distributeur pharmacies regulateur; do
  h=$(height $port)
  [ -n "$h" ] && ok "node $node on port $port, block $((h))" || ko "node $node does not answer on port $port" "./start.sh"
  port=$((port + 1))
done

first=$(height 8545); sleep 8; second=$(height 8545)
[ -n "$second" ] && [ $((second)) -gt $((first)) ] && ok "blocks are being produced" \
  || ko "no new block in 8 seconds" "docker compose -f chain/docker-compose.yml restart"

page=http://127.0.0.1:8000/b/L042-0017
curl -sf -m 5 "$page" | grep -q 'id="root"' && ok "customer page $page" || ko "customer page $page" "./start.sh"
curl -sf -m 10 http://127.0.0.1:8000/api/box/L042-0017 | grep -q '"status"' && ok "the box L042-0017 is answered" \
  || ko "the app cannot answer for a box" "./reset.sh"

df -BG --output=avail . | tail -1 | grep -qE ' *([2-9]|[1-9][0-9]+)G' && ok "disk space" || ko "less than 2 GB free" "Free some space"
[ $failed = 0 ] && echo "Ready." || echo "Not ready: see FAIL above."
exit $failed
