#!/usr/bin/env bash
# Runs the contract tests, with no network. First ever run: NET=bridge, to download the compiler into cache/.
set -euo pipefail
cd "$(dirname "$0")/.."
. scripts/versions.sh
mkdir -p contracts/cache/home
exec docker run --rm --network "${NET:-none}" --user "$(id -u):$(id -g)" -e HOME=/work/cache/home \
  -v "$PWD/contracts:/work" -w /work --entrypoint forge "$FOUNDRY_IMAGE" test "$@"
