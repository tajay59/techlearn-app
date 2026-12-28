#!/usr/bin/env bash
# ---------------------------------------------------------------------------
# Nightly TechLearn backup, run on the production server by
# techlearn-backup.timer (TAD RISK-23). See scripts/backup/README.md.
#
# Writes one folder per run to $BACKUP_DIR (default /var/backups/techlearn):
#   mongo.archive.gz.age   mongodump of the TechLearn database
#   media.tar.gz.age       uploaded files and videos (asset volumes)
#   env.age                the server's .env (FERNET_KEY is needed to read
#                          stored broker passwords after a restore)
#   SHA256SUMS, COMMIT
# Every file is encrypted with age to the public keys in $AGE_RECIPIENTS.
# The private key is not on the server, so a copy of these files alone
# reveals nothing. Keeps the newest $KEEP runs.
#
# Copies leave the server by being pulled: pull-backups.sh (a NAS or any
# Linux machine) and pull-backups.ps1 (Windows) copy the runs over SFTP as
# the read-only $PULL_GROUP account. A complete run is made readable to that
# group just before it appears; the server holds no credentials for them.
#
# With HC_BACKUP_URL set (in /etc/techlearn-backup/healthchecks.env), each run
# tells Healthchecks.io when it starts and whether it worked.
# ---------------------------------------------------------------------------
set -euo pipefail
umask 077

TECHLEARN_DIR="${TECHLEARN_DIR:-/opt/techlearn}"
BACKUP_DIR="${BACKUP_DIR:-/var/backups/techlearn}"
AGE_RECIPIENTS="${AGE_RECIPIENTS:-/etc/techlearn-backup/recipients.txt}"
KEEP="${KEEP:-7}"
MIN_FREE_GB="${MIN_FREE_GB:-10}"      # keep at least this much free after the backup
MONGO_CONTAINER="${MONGO_CONTAINER:-techlearn-mongodb}"
ASSET_CONTAINER="${ASSET_CONTAINER:-techlearn-asset-svc}"
PULL_GROUP="${PULL_GROUP:-techlearn-pull}"
HC_BACKUP_URL="${HC_BACKUP_URL:-}"

log() { printf '%s %s\n' "$(date -u +%FT%TZ)" "$*"; }
fail_msg=""
die() { fail_msg="$*"; log "ERROR: $*" >&2; exit 1; }

# Healthchecks.io: "" = success, start, fail; $2 is shown there. A failed
# ping never fails the backup, and the URL (a secret: anyone with it can
# report "all good") is never printed.
hc() {
  [[ -n "$HC_BACKUP_URL" ]] || return 0
  curl -fsS -m 10 --retry 3 -o /dev/null --data-raw "${2:-}" "${HC_BACKUP_URL%/}${1:+/$1}" 2>/dev/null \
    || log "warning: couldn't reach Healthchecks.io (${1:-success} ping)"
}
work=""
finish() {
  local rc=$?
  [[ -z "$work" ]] || rm -rf "$work"
  if (( rc == 0 )); then hc; else hc fail "${fail_msg:-the backup stopped with exit code $rc}"; fi
}
trap finish EXIT
hc start

command -v age >/dev/null || die "age is not installed"
[[ -s "$AGE_RECIPIENTS" ]] || die "no age recipients in $AGE_RECIPIENTS"
docker inspect "$MONGO_CONTAINER" >/dev/null 2>&1 || die "container $MONGO_CONTAINER not found"
docker inspect "$ASSET_CONTAINER" >/dev/null 2>&1 || die "container $ASSET_CONTAINER not found"

mkdir -p "$BACKUP_DIR"
stamp="$(date -u +%Y%m%dT%H%M%SZ)"
work="$BACKUP_DIR/.partial-$stamp"
mkdir "$work"

# The folder is the pull account's SFTP root (sshd's ChrootDirectory): it
# must stay owned by root and writable by root only.
pull_gid=""
if getent group "$PULL_GROUP" >/dev/null; then
  pull_gid=$PULL_GROUP
  chown root:"$pull_gid" "$BACKUP_DIR" && chmod 750 "$BACKUP_DIR"
fi

encrypt() { age --encrypt -R "$AGE_RECIPIENTS" -o "$1"; }

# Media: refuse to start if the copy would leave less than MIN_FREE_GB free.
asset_image="$(docker inspect -f '{{.Config.Image}}' "$ASSET_CONTAINER")"
media_tar() {
  docker run --rm --network none --memory 256m --volumes-from "$ASSET_CONTAINER:ro" \
    --entrypoint "$1" "$asset_image" "${@:2}"
}
media_bytes="$(media_tar du -sb /var/techlearn/assets /var/techlearn/videos | awk '{s+=$1} END {print s+0}')"
free_bytes="$(df --output=avail -B1 "$BACKUP_DIR" | tail -1)"
need_bytes=$(( media_bytes + MIN_FREE_GB * 1024 * 1024 * 1024 ))
(( free_bytes > need_bytes )) || die "not enough disk: media is $media_bytes bytes, $free_bytes free, want $MIN_FREE_GB GB left over"

log "dumping MongoDB"
# The root credentials stay inside the container's own environment.
docker exec "$MONGO_CONTAINER" sh -c \
  'exec mongodump --quiet --archive --gzip --db "${MONGO_DB_NAME:-techlearn}" \
     -u "$MONGO_INITDB_ROOT_USERNAME" -p "$MONGO_INITDB_ROOT_PASSWORD" --authenticationDatabase admin' \
  | encrypt "$work/mongo.archive.gz.age"

log "archiving media ($media_bytes bytes)"
# tar ends with 1 when a file changed or went while it was read: a video that is
# being converted, an upload. The archive is whole, and the next run has the file.
archive_media() {
  local rc=0
  media_tar tar -C /var/techlearn -czf - assets videos || rc=$?
  (( rc != 1 )) || log "warning: a media file changed while it was archived" >&2
  return $(( rc == 1 ? 0 : rc ))
}
archive_media | encrypt "$work/media.tar.gz.age"

log "saving .env"
encrypt "$work/env.age" < "$TECHLEARN_DIR/.env"

git -C "$TECHLEARN_DIR" rev-parse HEAD > "$work/COMMIT" 2>/dev/null || true
(cd "$work" && sha256sum ./*.age > SHA256SUMS)

# The pull account may read a run once it is complete. The run's folder
# appears under its final name with these rights already set; a .partial-*
# folder is never pulled.
if [[ -n "$pull_gid" ]]; then
  chgrp -R "$pull_gid" "$work" && chmod -R g+rX "$work"
fi

# A run counts only once it is complete.
mv "$work" "$BACKUP_DIR/$stamp"
work=""
log "backup written to $BACKUP_DIR/$stamp ($(du -sh "$BACKUP_DIR/$stamp" | cut -f1))"

# Keep the newest $KEEP complete runs; remove leftovers of failed runs.
find "$BACKUP_DIR" -maxdepth 1 -name '.partial-*' -mmin +60 -exec rm -rf {} +
mapfile -t runs < <(find "$BACKUP_DIR" -maxdepth 1 -mindepth 1 -type d -name '20*' -printf '%f\n' | sort)
if (( ${#runs[@]} > KEEP )); then
  for old in "${runs[@]:0:${#runs[@]}-KEEP}"; do
    rm -rf "${BACKUP_DIR:?}/$old"
    log "removed old backup $old"
  done
fi
