#!/usr/bin/env bash
# Downloads and builds everything. Needs internet once; nothing else does.
set -euo pipefail
cd "$(dirname "$0")/.."
. scripts/versions.sh

docker pull -q "$BESU_IMAGE"
docker pull -q "$FOUNDRY_IMAGE"

fetch() { # repo, commit, directory
  [ -d "$3/.git" ] || git init -q "$3"
  git -C "$3" fetch -q --depth 1 "https://github.com/$1" "$2"
  git -C "$3" -c advice.detachedHead=false checkout -q "$2"
}
fetch OpenZeppelin/openzeppelin-contracts 5fd1781b1454fd1ef8e722282f86f9293cacf256 contracts/lib/openzeppelin-contracts # v5.6.1
fetch foundry-rs/forge-std 429be6ed31a005436cf769b5919680a53d3cefac contracts/lib/forge-std # v1.18.0
NET=bridge ./scripts/test-contracts.sh >/dev/null # caches the compiler and builds the contract

[ -d .venv ] || python3 -m venv .venv
.venv/bin/pip install -q -r requirements.txt

(cd frontend && npm ci --silent && npm run build --silent)
