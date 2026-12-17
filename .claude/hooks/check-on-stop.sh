#!/bin/sh
# Stop hook: when the working tree has changes, run the repo checks and send
# failures back to the agent (exit 2) so it fixes them before finishing.
input=$(cat)
case "$input" in *'"stop_hook_active":true'*|*'"stop_hook_active": true'*) exit 0 ;; esac
cd "$(git rev-parse --show-toplevel)" || exit 0
[ -z "$(git status --porcelain)" ] && exit 0
sh tooling/build-bundle.sh >/dev/null 2>&1
out=$(sh tooling/check.sh 2>&1)
if ! printf '%s\n' "$out" | tail -1 | grep -q "check: all passed"; then
  printf 'tooling/check.sh failed; fix before finishing:\n%s\n' "$(printf '%s\n' "$out" | grep -v '^ok')" >&2
  exit 2
fi
exit 0
