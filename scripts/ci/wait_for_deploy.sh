#!/usr/bin/env bash
# Wait until a site's /version.json names a commit:
#   wait_for_deploy.sh https://example.org <40-digit commit> <minutes>
set -euo pipefail
url=${1%/} commit=$2 minutes=$3 pause=${WAIT_PAUSE:-30}
[[ "$url" == http*://* ]] || { echo "::error::no site address: set the repository variable PRODUCTION_URL"; exit 1; }
end=$(( $(date +%s) + minutes * 60 )) last=""
while :; do
  now=$(curl -fsS --max-time 15 "$url/version.json" 2>/dev/null | sed -nE 's/.*"commit": *"([0-9a-f]{7,40})".*/\1/p' | head -n 1 || true)
  if [ "$now" = "$commit" ]; then echo "the site runs ${commit:0:7}"; exit 0; fi
  now=${now:-unknown}
  # Said when it changes, not at every look.
  if [ "$now" != "$last" ]; then echo "$(date -u +%T) commit on the live site: $now"; fi
  last=$now
  [ "$(date +%s)" -lt "$end" ] || break
  sleep "$pause"
done
echo "::error::${commit:0:7} didn't reach the live site within $minutes minutes. The server either still runs the version before, or went back to it. On the server: journalctl -u techlearn-autodeploy -n 60, and scripts/deploy/auto-deploy.sh --status"
exit 1
