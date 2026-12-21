#!/usr/bin/env bash
# ---------------------------------------------------------------------------
# Hourly disk check on the production server (TRD OPS-4), run by
# techlearn-diskcheck.timer. See scripts/backup/README.md.
#
# Measures the file systems that hold Docker's data, the backups and /. While
# every one is under DISK_MAX_PCT (default 80) it pings HC_DISK_URL; above it,
# it pings HC_DISK_URL/fail with what is full, so Healthchecks.io alerts at
# once. Without a ping URL it only logs.
# ---------------------------------------------------------------------------
set -uo pipefail

DISK_MAX_PCT="${DISK_MAX_PCT:-80}"
BACKUP_DIR="${BACKUP_DIR:-/var/backups/techlearn}"
HC_DISK_URL="${HC_DISK_URL:-}"

paths=(/ "$BACKUP_DIR")
docker_root="$(docker info --format '{{.DockerRootDir}}' 2>/dev/null || true)"
[[ -z "$docker_root" ]] || paths+=("$docker_root")

full=()
report=()
seen=" "
for p in "${paths[@]}"; do
  [[ -e "$p" ]] || continue
  read -r fs pct < <(df -P "$p" | awk 'NR == 2 { sub("%", "", $5); print $1, $5 }') || continue
  [[ "$seen" == *" $fs "* ]] && continue
  seen+="$fs "
  report+=("$p $pct%")
  (( pct < DISK_MAX_PCT )) || full+=("$p is $pct% full")
done

if (( ${#full[@]} )); then
  msg="over ${DISK_MAX_PCT}%: ${full[*]}"
  echo "$msg" >&2
  ping_path="/fail"
else
  msg="under ${DISK_MAX_PCT}%: ${report[*]}"
  echo "$msg"
  ping_path=""
fi

if [[ -n "$HC_DISK_URL" ]]; then
  curl -fsS -m 10 --retry 3 -o /dev/null --data-raw "$msg" "${HC_DISK_URL%/}$ping_path" 2>/dev/null \
    || echo "warning: couldn't reach Healthchecks.io" >&2
fi
(( ${#full[@]} == 0 ))
