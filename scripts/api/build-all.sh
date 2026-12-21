#!/usr/bin/env bash
# Rebuild docs/api/*.openapi.yaml and docs/api/ENDPOINTS.md from the code.
#
#   scripts/api/build-all.sh            # write the files
#   CHECK=1 scripts/api/build-all.sh    # write nothing; fail if a file is out of date
#
# Each service's schema is exported inside its own Docker image, built from
# services/<name>, so nothing has to be installed on the host but Docker and a
# Python with PyYAML (or uv). CI does the same per service without Docker; see
# .github/workflows/ci.yml. Details: docs/api/README.md, section 3.
set -euo pipefail
cd "$(dirname "$0")/../.."
export MSYS_NO_PATHCONV=1   # Git Bash on Windows: keep /app as it is

SERVICES=(auth-svc user-svc tutorial-svc asset-svc settings-svc search-svc mqtt-svc notif-svc shop-svc)
check=${CHECK:+--check}

if command -v uv >/dev/null 2>&1; then
  py=(uv run --no-project --with 'pyyaml>=6,<7' python)
else
  py=("$(command -v python3 || command -v python)")
  "${py[@]}" -c 'import yaml' 2>/dev/null || { echo "Needs PyYAML (pip install pyyaml) or uv." >&2; exit 1; }
fi

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
status=0
for s in "${SERVICES[@]}"; do
  echo "── $s"
  docker build -q --build-context common=./libs/techlearn-common -t "techlearn-openapi-$s" "services/$s" >/dev/null
  docker run -i --rm -w /app "techlearn-openapi-$s" python - < scripts/api/export_openapi.py > "$tmp/$s.json"
  "${py[@]}" scripts/api/build_openapi.py "$s" "$tmp/$s.json" $check || status=1
done
"${py[@]}" scripts/api/build_openapi.py --index $check || status=1
exit $status
