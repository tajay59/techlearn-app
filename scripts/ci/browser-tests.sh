#!/usr/bin/env bash
# ---------------------------------------------------------------------------
# The browser tests (Test Strategy section 4.4), on the stack that
# stack-smoke-test.sh left running with KEEP_STACK=1.
#
#   scripts/ci/browser-tests.sh chromium             # and the phone (pull requests)
#   scripts/ci/browser-tests.sh all                  # and Firefox and WebKit (main),
#                                                    # with the slow tests (@main)
#   scripts/ci/browser-tests.sh chromium -g TC-PUB   # the rest goes to Playwright
#
# With `all`, it then runs the fault test, by itself: one part of the stack stops at a
# time, and readers must be able to go on reading (e2e/tests/faults.spec.ts).
# With arguments of your own, only what they choose runs.
#
# It adds the test layer (docker-compose.test.yml: mail catcher, test broker,
# HTTPS) to the running stack, loads the seed (tests/seed/) and runs e2e/. The
# stack stays up afterwards. Needs Node, `npm ci` in e2e/ and the browsers
# (`npx playwright install`).
#
# The variables of stack-smoke-test.sh (COMPOSE_PROJECT_NAME, EXTRA_LAYER,
# PYTHON) and the ports of docker-compose.test.yml (TEST_HTTPS_PORT, ...) work
# here too: e2e/README.md shows a run beside a development stack.
# ---------------------------------------------------------------------------
set -euo pipefail

cd "$(dirname "$0")/../.."

browsers=(--project=chromium --project=phone)
faults=
case "${1:-}" in
  chromium) browsers+=(--grep-invert=@main) ;;
  all) browsers+=(--project=firefox --project=webkit); faults=1 ;;
  *) echo "usage: $0 chromium|all [Playwright arguments]" >&2; exit 2 ;;
esac
shift

layers=(docker-compose.yml docker-compose.prod.yml)
[[ -n "${EXTRA_LAYER:-}" ]] && layers+=("$EXTRA_LAYER")
layers+=(docker-compose.test.yml)
# As one variable, so that the seed's own `docker compose` sees the same stack.
COMPOSE_PATH_SEPARATOR=:
COMPOSE_FILE="$(IFS=:; echo "${layers[*]}")"
export COMPOSE_PATH_SEPARATOR COMPOSE_FILE

https="https://localhost:${TEST_HTTPS_PORT:-8443}"
export MAIL_URL="http://127.0.0.1:${TEST_MAIL_PORT:-8025}"
export BROKER_URL="mqtt://127.0.0.1:${TEST_BROKER_PORT:-1884}"

log() { printf '\n\033[1m== %s\033[0m\n' "$*"; }

# The services' logs, for a failure that the browser's trace doesn't explain.
logs_on_failure() {
  local status=$?
  if [[ $status -ne 0 ]]; then
    mkdir -p e2e/test-results
    docker compose ps -a > e2e/test-results/containers.txt 2>&1 || true
    docker compose logs --no-color --tail=2000 > e2e/test-results/services.log 2>&1 || true
  fi
  exit "$status"
}
trap logs_on_failure EXIT

log "Adding the test layer"
docker compose up -d --no-build --wait --wait-timeout "${WAIT_TIMEOUT:-300}"

log "Loading the seed"
"${PYTHON:-python3}" tests/seed/seed.py "http://127.0.0.1:${TEST_HTTP_PORT:-80}"

log "Browser tests at $https"
cd e2e
export BASE_URL="$https"
npx playwright test "${browsers[@]}" "$@"

if [[ $faults && $# -eq 0 ]]; then
  log "Fault test: readers go on reading while a part is down"
  # Its report goes beside the others', which a second run would delete.
  PLAYWRIGHT_HTML_OUTPUT_DIR=playwright-report/faults npx playwright test \
    --project=faults --workers=1 --output=test-results/faults
fi
cd ..

# The seed's documents, and all that the tests made (DATA_SCHEMA D-8).
log "Checking the stored documents against their schemas"
docker compose exec -T tutorial-svc python - < scripts/data/check_documents.py
