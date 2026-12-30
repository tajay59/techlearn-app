#!/usr/bin/env bash
# ---------------------------------------------------------------------------
# Boot the full production stack (docker-compose.yml + docker-compose.prod.yml)
# and check it end to end.
#
#   scripts/ci/stack-smoke-test.sh build   # build images from this checkout (PRs, local)
#   scripts/ci/stack-smoke-test.sh pull    # pull $IMAGE_REGISTRY/techlearn-*:$TECHLEARN_TAG (release)
#
# Writes a throwaway .env with random secrets and removes the stack, its
# volumes and that .env on exit. Refuses to run where a .env already exists
# (outside CI), so it can never clobber real configuration: run it from a
# clean checkout, e.g. `git worktree add ../techlearn-smoke && cd ../techlearn-smoke`.
#
# KEEP_STACK=1 leaves the stack and its .env in place: for debugging, or for the
# browser tests, which run on it next (scripts/ci/browser-tests.sh).
#
# To run it beside a development stack, give it a project name, the layer that
# moves it off port 80, and its address (e2e/README.md):
#   COMPOSE_PROJECT_NAME=techlearn-e2e EXTRA_LAYER=e2e/compose.local.yml \
#     BASE_URL=http://localhost:8180 KEEP_STACK=1 scripts/ci/stack-smoke-test.sh build
# ---------------------------------------------------------------------------
set -euo pipefail

MODE="${1:-}"
if [[ "$MODE" != "build" && "$MODE" != "pull" ]]; then
  echo "usage: $0 build|pull" >&2
  exit 2
fi

cd "$(dirname "$0")/../.."

export IMAGE_REGISTRY="${IMAGE_REGISTRY:-local}"
export TECHLEARN_TAG="${TECHLEARN_TAG:-smoke}"
COMPOSE=(docker compose -f docker-compose.yml -f docker-compose.prod.yml)
[[ -n "${EXTRA_LAYER:-}" ]] && COMPOSE+=(-f "$EXTRA_LAYER")
BASE_URL="${BASE_URL:-http://localhost}"
PYTHON="${PYTHON:-python3}"
CREATED_ENV=0

log()  { printf '\n\033[1m== %s\033[0m\n' "$*"; }
fail() { printf '\033[31mFAIL:\033[0m %s\n' "$*" >&2; exit 1; }
pass() { printf '\033[32mok\033[0m   %s\n' "$*"; }

cleanup() {
  local status=$?
  if [[ $status -ne 0 ]]; then
    echo "::group::docker compose ps"
    "${COMPOSE[@]}" ps -a || true
    echo "::endgroup::"
    echo "::group::docker compose logs (last 150 lines per service)"
    "${COMPOSE[@]}" logs --no-color --tail=150 || true
    echo "::endgroup::"
  fi
  if [[ "${KEEP_STACK:-0}" != "1" ]]; then
    "${COMPOSE[@]}" down -v --remove-orphans >/dev/null 2>&1 || true
    [[ $CREATED_ENV == 1 ]] && rm -f .env
  fi
  exit $status
}
trap cleanup EXIT

# --- throwaway .env --------------------------------------------------------
if [[ -f .env && "${CI:-}" != "true" ]]; then
  echo "Refusing to overwrite the existing .env; run from a clean checkout." >&2
  trap - EXIT
  exit 2
fi

log "Writing throwaway .env"
cp .env.example .env
CREATED_ENV=1
set_env() {
  local key="$1" value="$2"
  if grep -q "^${key}=" .env; then
    sed -i "s|^${key}=.*|${key}=${value}|" .env
  else
    printf '%s=%s\n' "$key" "$value" >> .env
  fi
}
MONGO_PW="$(openssl rand -hex 24)"
set_env IMAGE_REGISTRY      "$IMAGE_REGISTRY"
set_env TECHLEARN_TAG       "$TECHLEARN_TAG"
bash scripts/ops/gen-token-keys.sh .env   # a throwaway Ed25519 pair (ADR-0029)
bash scripts/ops/gen-mfa-key.sh .env      # and a throwaway second-factor key (ADR-0031)
bash scripts/ops/gen-service-passwords.sh .env   # and a password for each service in Redis and Kafka (ADR-0033)
set_env FERNET_KEY          "$(openssl rand -base64 32 | tr '+/' '-_')"
set_env MONGO_ROOT_USERNAME "smoke_admin"
set_env MONGO_ROOT_PASSWORD "$MONGO_PW"
set_env MONGO_URI           "mongodb://smoke_admin:${MONGO_PW}@mongodb:27017"
for svc in AUTH USER TUTORIAL ASSET SETTINGS SEARCH MQTT NOTIF SHOP; do
  set_env "MONGO_PASSWORD_${svc}_SVC" "$(openssl rand -hex 24)"
done

"${COMPOSE[@]}" config --quiet || fail "compose configuration is invalid"
pass "compose configuration is valid"

# --- images ---------------------------------------------------------------
if [[ "$MODE" == "build" ]]; then
  log "Building images (${IMAGE_REGISTRY}/techlearn-*:${TECHLEARN_TAG})"
  "${COMPOSE[@]}" build
else
  log "Pulling images (${IMAGE_REGISTRY}/techlearn-*:${TECHLEARN_TAG})"
  "${COMPOSE[@]}" pull --quiet
fi

# --- start and wait for every healthcheck ---------------------------------
log "Starting stack and waiting for all containers to be healthy"
"${COMPOSE[@]}" up -d --no-build --wait --wait-timeout "${WAIT_TIMEOUT:-420}"
pass "all containers healthy"

# --- end-to-end checks ----------------------------------------------------
log "End-to-end checks"

http_code()    { curl -s -o /dev/null -w '%{http_code}' "$@"; }
content_type() { curl -s -o /dev/null -w '%{content_type}' "$@"; }

[[ "$(curl -fsS "$BASE_URL/healthz")" == "ok" ]] || fail "nginx /healthz"
pass "nginx /healthz"

# Automatic deploys wait for this commit on the live site (ADR-0032). An image
# built here has no commit; a published one must name the commit of its tag.
site_commit="$(curl -fsS "$BASE_URL/version.json" | sed -nE 's/^\{"commit":"([0-9a-z]+)"\}$/\1/p')"
if [[ "$MODE" == "pull" && "$TECHLEARN_TAG" == sha-* ]]; then
  [[ "$site_commit" == "${TECHLEARN_TAG#sha-}"* ]] || fail "/version.json names '$site_commit', not $TECHLEARN_TAG"
else
  [[ -n "$site_commit" ]] || fail "/version.json names no commit"
fi
pass "/version.json names the commit"

curl -fsS "$BASE_URL/" | grep -q '<div id="app"' || fail "SPA index.html not served at /"
pass "SPA served at /"

curl -fsS "$BASE_URL/tutorial/some-slug" | grep -q '<div id="app"' || fail "SPA history fallback"
pass "SPA history-mode fallback"

theme_code="$(http_code "$BASE_URL/api/v1/settings/theme")"
[[ "$theme_code" == "200" ]] || fail "GET /api/v1/settings/theme returned $theme_code (nginx -> kong -> settings-svc -> mongo)"
pass "API reachable end to end (settings theme: 200)"

# Bodies are limited before a service reads them: 1 MB, a page 2 MB. None of
# these has a token, so a request that is let through ends in a 4xx from a service.
sent() {  # sent <bytes> <method> <path>: the answer's status and type
  head -c "$1" /dev/zero | tr '\0' ' ' \
    | curl -s -o /dev/null -w '%{http_code} %{content_type}' -X "$2" \
        -H 'Content-Type: application/json' --data-binary @- "$BASE_URL$3"
}
[[ "$(sent 1500000 POST /api/v1/tutorials)" == "413 application/problem+json" ]] || fail "a 1.5 MB request isn't refused as a problem"
[[ "$(sent 2500000 PUT /api/v1/tutorials/0/page-tree)" == "413 application/problem+json" ]] || fail "a 2.5 MB page isn't refused as a problem"
[[ "$(sent 1500000 PUT /api/v1/tutorials/0/page-tree)" =~ ^4(01|22)\  ]] || fail "a 1.5 MB page doesn't reach tutorial-svc"
[[ "$(sent 2500000 POST /api/v1/assets)" =~ ^4(01|22)\  ]] || fail "a 2.5 MB upload doesn't reach asset-svc"
pass "large requests are refused before a service reads them; pages and uploads have their own limits"

# /media/ must reach asset-svc, not fall through to the SPA or the static rule.
media_ct="$(content_type "$BASE_URL/media/does-not-exist")"
[[ "$media_ct" != text/html* ]] || fail "/media/ is answered by nginx ($media_ct), not proxied to asset-svc"
pass "/media/ proxied to the API ($media_ct)"

# API paths ending in a static extension must still reach the API.
api_png_ct="$(content_type "$BASE_URL/api/v1/assets/does-not-exist.png")"
[[ "$api_png_ct" != text/html* ]] || fail "/api/...png is answered by nginx's static rule ($api_png_ct)"
pass "/api/ wins over the static-asset rule ($api_png_ct)"

# Security headers on the SPA (TAD RISK-30).
headers="$(curl -fsS -D - -o /dev/null "$BASE_URL/")"
for h in "content-security-policy: frame-ancestors 'self'" "x-frame-options: SAMEORIGIN" \
         "x-content-type-options: nosniff" "referrer-policy:" "permissions-policy:" \
         "content-security-policy-report-only:"; do
  grep -qi "^$h" <<<"$headers" || fail "header missing on /: $h"
done
pass "security headers on /"

# Only the site's own scripts run (TH-16), and HTML embeds get their own policy
# without network access (SD-3).
grep -i '^content-security-policy:' <<<"$headers" | grep -q "script-src 'self' 'wasm-unsafe-eval';" || fail "script policy not enforced on /"
embed="$(curl -fsS -D - "$BASE_URL/embed-frame.html")"
grep -i '^content-security-policy:' <<<"$embed" | grep -q "default-src 'none'.*sandbox allow-scripts" || fail "embed frame policy"
grep -q 'techlearn:embed-ready' <<<"$embed" || fail "embed frame page not served"
grep -i '^content-security-policy:' <<<"$embed" | grep -q "frame-src [^ ;]*/embed-code.html;" || fail "embed frame may show other pages"
embed="$(curl -fsS -D - "$BASE_URL/embed-code.html")"
grep -i '^content-security-policy:' <<<"$embed" | grep -q "default-src 'none'.*sandbox allow-scripts" || fail "embed code policy"
grep -q 'document.write' <<<"$embed" || fail "embed code page not served"
pass "script policy and embed frame"

# Kong counts each client separately, by the address the proxy chain reports
# (X-Forwarded-For from the edge), not nginx's own address (TAD RISK-17).
remaining() {
  curl -s -o /dev/null -D - -H "X-Forwarded-For: $1" "$BASE_URL/api/v1/tutorials/published" \
    | tr -d '\r' | awk -F': ' 'tolower($1) == "x-ratelimit-remaining-minute" {print $2}'
}
a1="$(remaining 203.0.113.7)"
# Kong counts a request in the background, so the next one may still see the old count.
for _ in 1 2 3 4 5; do
  a2="$(remaining 203.0.113.7)"
  [[ -n "$a1" && "$a2" -lt "$a1" ]] && break
  sleep 1
done
b1="$(remaining 198.51.100.9)"
[[ -n "$a1" && "$a2" -lt "$a1" && "$b1" -gt "$a2" ]] \
  || fail "rate limits don't count clients separately (A: $a1 then $a2, B: $b1)"
pass "rate limits count each client separately (A: $a1 then $a2, B: $b1)"

# Kong may use an idle connection to a service again without it closing meanwhile.
"${COMPOSE[@]}" exec -T auth-svc python - < scripts/ci/keepalive_check.py || fail "services close idle connections too soon"
pass "services keep idle connections open for Kong"

# Mosquitto refuses anonymous clients (ADR-0013 step 1, TAD RISK-9).
mqtt_out="$("${COMPOSE[@]}" exec -T mosquitto mosquitto_sub -h localhost -p 1883 -t '#' -C 1 -W 5 2>&1 || true)"
grep -qi "not authori" <<<"$mqtt_out" || fail "Mosquitto accepted an anonymous client or didn't answer: $mqtt_out"
pass "Mosquitto refuses anonymous clients"

# Services run as a non-root user (TAD RISK-21) and sign in to MongoDB as
# their own user, not root (RISK-29).
for svc in auth-svc user-svc tutorial-svc asset-svc asset-celery-worker settings-svc search-svc mqtt-svc shop-svc notif-svc; do
  # The main process (PID 1), not `exec`: asset images start as root only to
  # fix volume ownership, then drop to the app user.
  uid="$("${COMPOSE[@]}" exec -T "$svc" sh -c 'awk "/^Uid:/ {print \$2}" /proc/1/status')"
  [[ -n "$uid" && "$uid" != "0" ]] || fail "$svc runs as root (uid '$uid')"
  "${COMPOSE[@]}" exec -T "$svc" sh -c 'case "$MONGO_URI" in *smoke_admin*) exit 1;; *_svc:*) exit 0;; *) exit 1;; esac' \
    || fail "$svc does not use its own MongoDB user"
done
pass "services run as non-root and use their own MongoDB users"

# No container can write to its own file system, gain rights, or hold a
# capability while it runs. Only nginx's master process keeps the few named in
# docker-compose.yml.
for svc in $("${COMPOSE[@]}" config --services); do
  rights="$("${COMPOSE[@]}" exec -T "$svc" sh -c \
    'awk "/^(CapEff|NoNewPrivs):/ {printf \"%s \", \$2}" /proc/1/status; (: > /smoke-test) 2>/dev/null && echo writable || echo read-only')"
  want="0000000000000000 1 read-only"
  [[ "$svc" == nginx ]] && want="00000000000004c1 1 read-only"
  [[ "$rights" == "$want" ]] || fail "$svc has more rights than it needs ('$rights', expected '$want')"
done
pass "every container has a read-only file system and no spare rights"

# Access rules and the review workflow, end to end (ADR-0009).
log "Workflow checks"
"${COMPOSE[@]}" exec -T auth-svc python - < scripts/ci/seed_smoke_users.py
"$PYTHON" scripts/ci/workflow_check.py "$BASE_URL"

# What the services stored so far fits the collections' schemas (DATA_SCHEMA
# D-8). MongoDB's log also tells of documents that are gone by now; it holds
# them whole, so it isn't printed.
"${COMPOSE[@]}" exec -T tutorial-svc python - < scripts/data/check_documents.py \
  || fail "documents that don't fit their schema (listed above)"
warnings="$("${COMPOSE[@]}" logs --no-color mongodb | grep -c 'Document would fail validation' || true)"
[[ "$warnings" == 0 ]] || fail "MongoDB warned about $warnings writes that don't fit a schema"
unset_schemas="$("${COMPOSE[@]}" logs --no-color | grep -cE 'schemas_not_allowed|schemas_failed' || true)"
[[ "$unset_schemas" == 0 ]] || fail "a service could not set the schemas of its collections"
pass "stored documents fit their collections' schemas"

# asset-svc can ask the video worker what it is busy with (the media page does).
"${COMPOSE[@]}" exec -T asset-svc python -c '
from celery_app import celery_app
assert celery_app.control.inspect(timeout=5).active(), "no worker answered"
' || fail "the video worker didn't answer asset-svc"
pass "the video worker answers asset-svc"

# Redis answers nobody without a password, and refused no service anything while
# all of the above ran: each has the rights it needs (redis/*.users).
for redis in redis redis-cache; do
  grep -q NOAUTH <<<"$("${COMPOSE[@]}" exec -T "$redis" redis-cli dbsize 2>&1)" || fail "$redis answers without a password"
  refused="$("${COMPOSE[@]}" exec -T "$redis" sh -c 'REDISCLI_AUTH=$REDIS_PASSWORD_ADMIN redis-cli acl log 20')"
  [[ -z "${refused//[[:space:]]/}" ]] || fail "$redis refused a service something it asked for: $refused"
done
pass "each service has its own Redis user, with the rights it needs"

# Kafka too (kafka/start.sh).
"${COMPOSE[@]}" exec -T auth-svc python - < scripts/ci/kafka_login_check.py || fail "Kafka's sign-in"
pass "Kafka lets a service in with its own password only"

# Only nginx may publish ports to the host in production.
exposed="$("${COMPOSE[@]}" ps --format '{{.Service}} {{.Ports}}' | grep -- '->' | grep -v '^nginx ' || true)"
[[ -z "$exposed" ]] || fail "services publishing host ports in production: $exposed"
pass "only nginx publishes host ports"

log "Smoke test passed"
