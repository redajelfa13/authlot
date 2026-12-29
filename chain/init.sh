#!/usr/bin/env bash
# Generates the 4 validator keys and the genesis file, on this PC only. Wipes the chain with --force.
set -euo pipefail
cd "$(dirname "$0")"
. ../scripts/versions.sh

if [ -d network ]; then
  [ "${1:-}" = --force ] || { echo "network/ exists. Use --force to wipe the chain."; exit 0; }
  docker compose down -v
  rm -rf network
fi

docker run --rm --network none --user "$(id -u):$(id -g)" -v "$PWD:/work" "$BESU_IMAGE" \
  operator generate-blockchain-config --config-file=/work/qbft-config.json \
  --to=/work/network --private-key-file-name=key

# one folder per node, and the list of peers every node connects to
i=0; peers=()
for dir in network/keys/*/; do
  i=$((i + 1))
  mv "$dir" "network/node$i"
  pub=$(sed 's/^0x//' "network/node$i/key.pub")
  peers+=("\"enode://$pub@172.30.0.1$i:30303\"")
done
rmdir network/keys
(IFS=,; echo "[${peers[*]}]") > network/static-nodes.json
