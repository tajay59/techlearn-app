#!/usr/bin/env bash
# ---------------------------------------------------------------------------
# Copies TechLearn's encrypted backups off the server, on a NAS or any Linux
# machine, every night (cron or a systemd timer). See scripts/backup/README.md.
#
#   pull-backups.sh /etc/techlearn-pull.conf
#
# The settings file is sourced; every setting may also come from the
# environment:
#   PULL_FROM        techlearn-pull@<server>  (required)
#   DEST             folder for the copies    (required)
#   PULL_PORT        22
#   PULL_KEY         the SSH key for techlearn-pull (default: ssh's own)
#   PULL_KNOWN_HOSTS a known_hosts file holding the server's key (default: ssh's own)
#   KEEP_DAILY=7 KEEP_WEEKLY=4 KEEP_MONTHLY=6
#   MAX_AGE_HOURS=36 the newest copy may be this old before the run fails
#   HC_PING_URL      Healthchecks.io check for this copy (optional)
#
# Over SFTP, read-only. Of the server's runs and the copies here together it
# keeps the newest run of each of the last KEEP_DAILY days, KEEP_WEEKLY weeks
# and KEEP_MONTHLY months. It copies each of those it doesn't have into a
# .partial- folder, checks every file against the run's SHA256SUMS and only
# then gives it its name; a run it wouldn't keep, such as a second backup on
# a deploy day, isn't copied. It removes the copies it doesn't keep only when
# every copy this time checked out. The copies stay encrypted: this machine
# never holds the backup key.
# ---------------------------------------------------------------------------
set -uo pipefail
umask 077

[[ $# -eq 0 || -r "$1" ]] || { echo "pull-backups: can't read $1" >&2; exit 2; }
# shellcheck disable=SC1090
[[ $# -eq 0 ]] || . "$1"

PULL_FROM="${PULL_FROM:-}"
DEST="${DEST:-}"
PULL_PORT="${PULL_PORT:-22}"
PULL_KEY="${PULL_KEY:-}"
PULL_KNOWN_HOSTS="${PULL_KNOWN_HOSTS:-}"
KEEP_DAILY="${KEEP_DAILY:-7}"
KEEP_WEEKLY="${KEEP_WEEKLY:-4}"
KEEP_MONTHLY="${KEEP_MONTHLY:-6}"
MAX_AGE_HOURS="${MAX_AGE_HOURS:-36}"
HC_PING_URL="${HC_PING_URL:-}"

RUN_RE='^20[0-9]{6}T[0-9]{6}Z$'

log() { printf '%s %s\n' "$(date -u +%FT%TZ)" "$*"; }

# Healthchecks.io: "" = success, start, fail; $2 is the message shown there.
# The URL is a secret and never printed.
hc() {
  [[ -n "$HC_PING_URL" ]] || return 0
  curl -fsS -m 10 --retry 3 -o /dev/null --data-raw "${2:-}" "${HC_PING_URL%/}${1:+/$1}" 2>/dev/null \
    || log "warning: couldn't reach Healthchecks.io"
}

die() { log "ERROR: $*" >&2; hc fail "$*"; exit 1; }

# Seconds since 1970 of a run name such as 20261221T031500Z, in UTC.
run_epoch() {
  awk -v s="$1" 'BEGIN {
    y = substr(s, 1, 4) + 0; m = substr(s, 5, 2) + 0; d = substr(s, 7, 2) + 0
    if (m <= 2) { y--; m += 12 }
    days = 365 * y + int(y / 4) - int(y / 100) + int(y / 400) + int((153 * (m - 3) + 2) / 5) + d - 719469
    print days * 86400 + substr(s, 10, 2) * 3600 + substr(s, 12, 2) * 60 + substr(s, 14, 2)
  }'
}

# Reads run names, one per line; prints those to keep: the newest run of each
# of the last $1 days, $2 weeks (Monday to Sunday) and $3 months that have
# one. Dates are the runs' UTC dates. Prints nothing it wasn't given.
keep_runs() {
  grep -E "$RUN_RE" | sort -r | awk -v nd="$1" -v nw="$2" -v nm="$3" '
    function days(y, m, d) {
      if (m <= 2) { y--; m += 12 }
      return 365 * y + int(y / 4) - int(y / 100) + int(y / 400) + int((153 * (m - 3) + 2) / 5) + d - 719469
    }
    {
      day = substr($0, 1, 8); month = substr($0, 1, 6)
      week = int((days(substr($0, 1, 4) + 0, substr($0, 5, 2) + 0, substr($0, 7, 2) + 0) + 3) / 7)
      keep = 0
      if (!(day in D) && cd < nd)     { D[day] = 1; cd++; keep = 1 }
      if (!(week in W) && cw < nw)    { W[week] = 1; cw++; keep = 1 }
      if (!(month in M) && cm < nm)   { M[month] = 1; cm++; keep = 1 }
      if (keep) print
    }'
}

local_runs() {
  local d
  for d in "$DEST"/20*; do [[ -d "$d" ]] && printf '%s\n' "${d##*/}"; done | grep -E "$RUN_RE" | sort
}

sftp_batch() {
  local cmd=(sftp -b - -q -o BatchMode=yes -o ConnectTimeout=20 -P "$PULL_PORT")
  [[ -z "$PULL_KEY" ]] || cmd+=(-i "$PULL_KEY" -o IdentitiesOnly=yes)
  [[ -z "$PULL_KNOWN_HOSTS" ]] || cmd+=(-o UserKnownHostsFile="$PULL_KNOWN_HOSTS")
  "${cmd[@]}" "$PULL_FROM"
}

# Checks a copied run against its SHA256SUMS: every file it lists is there
# and matches, and it lists at least one.
verify_run() {
  local dir=$1
  [[ -s "$dir/SHA256SUMS" ]] || { log "$(basename "$dir"): no SHA256SUMS"; return 1; }
  (cd "$dir" && sha256sum -c SHA256SUMS >/dev/null 2>&1) || { log "$(basename "$dir"): checksums don't match"; return 1; }
}

main() {
  [[ -n "$PULL_FROM" && -n "$DEST" ]] || die "set PULL_FROM and DEST (see the top of this script)"
  [[ "$KEEP_DAILY" =~ ^[1-9][0-9]*$ && "$KEEP_WEEKLY" =~ ^[0-9]+$ && "$KEEP_MONTHLY" =~ ^[0-9]+$ ]] \
    || die "KEEP_DAILY must be at least 1; KEEP_WEEKLY and KEEP_MONTHLY whole numbers"
  mkdir -p "$DEST" || die "can't create $DEST"
  hc start

  local listing remote
  listing=$(printf 'ls -1\n' | sftp_batch 2>&1) || die "couldn't list the server's backups: $(printf '%s' "$listing" | tail -n 1)"
  remote=$(printf '%s\n' "$listing" | sed 's#^\./##' | grep -E "$RUN_RE" | sort || true)
  [[ -n "$remote" ]] || die "the server lists no backups"

  # What to keep, of the server's runs and the copies here together.
  local keep
  keep=$({ printf '%s\n' "$remote"; local_runs; } | sort -u | keep_runs "$KEEP_DAILY" "$KEEP_WEEKLY" "$KEEP_MONTHLY")

  local run tmp pulled=0 failed=0
  find "$DEST" -mindepth 1 -maxdepth 1 -type d -name '.partial-*' -exec rm -rf {} +
  while read -r run; do
    [[ -d "$DEST/$run" ]] && continue
    grep -qx "$run" <<< "$keep" || continue
    tmp="$DEST/.partial-$run"
    mkdir -p "$tmp"
    if printf 'lcd "%s"\nget -R "%s"\n' "$tmp" "$run" | sftp_batch >/dev/null 2>&1 && verify_run "$tmp/$run"; then
      mv "$tmp/$run" "$DEST/$run" && rmdir "$tmp" && pulled=$((pulled + 1)) && log "copied $run"
    else
      failed=$((failed + 1)); log "couldn't copy $run"
      rm -rf "$tmp"
    fi
  done <<< "$remote"

  local newest age_h
  newest=$(local_runs | tail -n 1)
  [[ -n "$newest" ]] || die "no copy here after the run ($failed failed)"
  age_h=$(( ($(date -u +%s) - $(run_epoch "$newest")) / 3600 ))

  local removed=0 old
  if (( failed == 0 )); then
    while read -r old; do
      [[ -n "$old" ]] || continue
      grep -qx "$old" <<< "$keep" && continue
      rm -rf "${DEST:?}/$old" && removed=$((removed + 1)) && log "removed old copy $old"
    done < <(local_runs)
  fi

  local msg
  msg="copied $pulled, failed $failed, removed $removed; $(local_runs | wc -l) copies here, the newest $newest (${age_h} h old)"
  if (( failed > 0 )); then
    die "$msg. Old copies kept because a copy failed"
  elif (( age_h > MAX_AGE_HOURS )); then
    die "$msg. That is older than $MAX_AGE_HOURS h: is the server still making backups?"
  fi
  log "$msg"
  hc "" "$msg"
}

# PULL_BACKUPS_LIB=1 loads the functions only (the tests of keep_runs).
[[ "${PULL_BACKUPS_LIB:-}" == 1 ]] || main
