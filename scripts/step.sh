#!/usr/bin/env bash
# step.sh "message" file... : one commit, checked for keys, pushed.
set -euo pipefail
msg=$1; shift
git add -- "$@"
echo "staged: $(git diff --cached --name-only | tr '\n' ' ')"
if git diff --cached -U0 | grep -qiE 'private[_ ]?key["'"'"']? *[:=] *["'"'"']?(0x)?[0-9a-f]{64}|ghp_[A-Za-z0-9]|gho_[A-Za-z0-9]'; then
  echo "looks like a key is staged, not committing"; exit 1
fi
git commit -qm "$msg"
git push -q
echo "pushed: $msg"
