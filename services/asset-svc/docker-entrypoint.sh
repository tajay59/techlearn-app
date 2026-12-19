#!/bin/sh
# asset-svc, its Celery worker and beat start here (TAD RISK-21).
#
# Volumes written by the earlier images, which ran as root, are owned by root.
# Hand the upload folders to the app user (uid 10001) once, then drop root for
# good and run the command as that user.
set -e

if [ "$(id -u)" = "0" ]; then
  for dir in "${ASSETS_PATH:-/var/techlearn/assets}" "${VIDEOS_PATH:-/var/techlearn/videos}"; do
    mkdir -p "$dir"
    if [ "$(stat -c %u "$dir")" != "10001" ]; then
      chown -R 10001:10001 "$dir"
    fi
  done
  exec setpriv --reuid=10001 --regid=10001 --clear-groups -- "$@"
fi
exec "$@"
