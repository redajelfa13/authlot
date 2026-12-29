#!/usr/bin/env bash
# Deploys the contract on the running 4-node network at zero gas price and records one lot.
# Uses throwaway keys that are never written to disk.
set -euo pipefail
cd "$(dirname "$0")/.."
. scripts/versions.sh

docker run --rm --network host --user "$(id -u):$(id -g)" -e HOME=/work/cache/home \
  -v "$PWD/contracts:/work" -w /work --entrypoint sh "$FOUNDRY_IMAGE" -ec '
  rpc=http://127.0.0.1:8545
  new() { cast wallet new 2>&1 | awk "/Address:/{a=\$2} /Private key:/{k=\$3} END{print a, k}"; }
  set -- $(new) $(new) $(new) $(new)
  me=$1 key=$2
  at=$(forge create src/AuthLot.sol:AuthLot --offline --rpc-url $rpc --private-key $key --legacy --gas-price 0 \
       --broadcast --constructor-args $1 $3 $5 $7 | awk "/Deployed to:/{print \$3}")
  echo "contract deployed at $at"
  cast send $at "registerLot(bytes32,bytes32,uint32,uint64,bytes32,bytes32)" \
    $(cast format-bytes32-string SMOKE) $(cast format-bytes32-string TEST) 10 4000000000 $(cast keccak root) $(cast keccak docs) \
    --rpc-url $rpc --private-key $key --legacy --gas-price 0 | grep -E "^(status|blockNumber|effectiveGasPrice)"
  echo "stock held by the sender: $(cast call $at "balanceOf(bytes32,address)(uint32)" $(cast format-bytes32-string SMOKE) $me --rpc-url $rpc)"
'
