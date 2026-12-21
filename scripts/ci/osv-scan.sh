#!/usr/bin/env bash
# Scans the lock files the images are built from (each service's uv.lock and
# the frontend's package-lock.json) with osv-scanner, then fails on a High or
# Critical vulnerability that has a fix (Security SC-9; osv_gate.py).
#
#   scripts/ci/osv-scan.sh
#
# The root requirements.txt is left out: the app doesn't use it (CLAUDE.md,
# "Stale material").
set -euo pipefail
cd "$(dirname "$0")/../.."

OSV_IMAGE="${OSV_IMAGE:-ghcr.io/google/osv-scanner:v2.8.0@sha256:ac5adadd5ad1bedcb2b09b68f7955084237754dbcc2cb77220fdb05d3d71cb7e}"

args=()
for lock in services/*/uv.lock frontend/package-lock.json; do
  args+=(--lockfile "/src/$lock")
done

report=$(mktemp)
trap 'rm -f "$report"' EXIT
status=0
docker run --rm -v "$PWD:/src:ro" "$OSV_IMAGE" scan source --format json "${args[@]}" > "$report" || status=$?
# osv-scanner exits 1 when it finds anything at all, 128+ on its own errors.
if (( status > 1 )); then
  echo "osv-scanner failed (exit $status)" >&2
  exit "$status"
fi
python3 scripts/ci/osv_gate.py "$report"
