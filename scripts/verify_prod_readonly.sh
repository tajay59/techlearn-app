#!/usr/bin/env bash
# ---------------------------------------------------------------------------
# Read-only checks against a deployed TechLearn: production, or the own server
# before it goes live (reached through a hosts entry).
#
#   scripts/verify_prod_readonly.sh                         # production
#   scripts/verify_prod_readonly.sh https://tutorials.yanacreations.com
#
# Sends only GET requests and WebSocket handshakes; writes nothing, needs no
# account. About 25 requests, well inside Kong's per-address limits.
# Prints one line per check (PASS, FAIL, SKIP or INFO) and exits 1 if any
# check failed. Used for the verification reports (reports/verification/).
# The @prod Playwright tests (Test Strategy TD-5, roadmap P1-22) replace it.
# ---------------------------------------------------------------------------
set -uo pipefail

BASE="${1:-https://tutorials.yanacreations.com}"
BASE="${BASE%/}"
HOST="${BASE#*://}"; HOST="${HOST%%/*}"
UA="techlearn-verification"
FAILED=0
TMP="$(mktemp)"
trap 'rm -f "$TMP"' EXIT

line() { printf '%-4s  %-62s %s\n' "$1" "$2" "${3:-}"; }
pass() { line PASS "$1" "${2:-}"; }
fail() { line FAIL "$1" "${2:-}"; FAILED=1; }
check() { if [[ "$1" == "$2" ]]; then pass "$3" "$1"; else fail "$3" "got $1, wanted $2"; fi; }
code() { curl -s -A "$UA" -o /dev/null -w '%{http_code}' --max-time 15 "$@"; }
ws() {
  # A fresh random handshake nonce each time (RFC 6455 section 4.1); a fixed one
  # looks like a key to gitleaks.
  local nonce; nonce="$(openssl rand -base64 16)"
  curl -s -A "$UA" --http1.1 -o /dev/null -w '%{http_code}' --max-time 4 \
    -H "Connection: Upgrade" -H "Upgrade: websocket" -H "Sec-WebSocket-Version: 13" \
    -H "Sec-WebSocket-Key: $nonce" "$@"
}
# The server has python3 only; Windows has python.
PY="$(command -v python3 || command -v python || echo python3)"
"$PY" -c '' 2>/dev/null || PY=python
json_field() { "$PY" -c 'import json,sys; d=json.load(sys.stdin); print(eval(sys.argv[1], {"d": d}))' "$1" 2>/dev/null; }

line INFO "target" "$BASE"
line INFO "run at" "$(date -u +%FT%TZ)"

# --- front door and SPA ----------------------------------------------------
check "$(curl -s -A "$UA" --max-time 15 "$BASE/healthz")" "ok" "/healthz answers ok"

headers="$(curl -s -A "$UA" --max-time 15 -D - -o "$TMP" "$BASE/" | tr -d '\r')"
if grep -q '<div id="app"' "$TMP"; then pass "SPA served at /"; else fail "SPA served at /"; fi
for h in "content-security-policy: frame-ancestors 'self'" "x-frame-options: SAMEORIGIN" \
         "x-content-type-options: nosniff" "referrer-policy:" "permissions-policy:" \
         "content-security-policy-report-only:" "strict-transport-security:"; do
  if grep -qi "^$h" <<<"$headers"; then pass "header on /: ${h%%:*}"; else fail "header on /: ${h%%:*}" "missing"; fi
done
check "$(code "$BASE/tutorial/does-not-exist")" 200 "SPA history-mode fallback"

# --- public API through Kong ----------------------------------------------
for path in /health /settings/theme /settings/banners /tracks /tutorials/public/stats \
            /tutorials/published "/search?q=sensor"; do
  check "$(code "$BASE/api/v1$path")" 200 "GET /api/v1$path"
done
check "$(code "$BASE/api/v1/tutorials")" 401 "GET /api/v1/tutorials needs a token"

published="$(curl -s -A "$UA" --max-time 15 "$BASE/api/v1/tutorials/published?per_page=1")"
total="$(json_field 'd.get("total", d.get("meta", {}).get("total", "?"))' <<<"$published")"
slug="$(json_field '(d.get("data") or d.get("items") or [{}])[0].get("slug", "")' <<<"$published")"
line INFO "published tutorials" "${total:-?}"
if [[ -n "$slug" ]]; then
  check "$(code "$BASE/api/v1/tutorials/by-slug/$slug")" 200 "a published tutorial loads ($slug)"
  check "$(code "$BASE/api/v1/tutorials/by-slug/$slug/page-tree")" 200 "its published page tree loads"
else
  line SKIP "a published tutorial loads" "none is published"
fi

media="$(curl -s -A "$UA" -o /dev/null -w '%{content_type}' --max-time 15 "$BASE/media/does-not-exist")"
if [[ "$media" != text/html* ]]; then pass "/media/ reaches asset-svc" "$media"; else fail "/media/ reaches asset-svc" "$media"; fi

# --- WebSockets (handshakes only) -----------------------------------------
check "$(ws -H "Origin: $BASE" "$BASE/ws/mqtt?broker_id=verification&topic=verification/none")" 101 \
  "/ws/mqtt upgrades from the site's own origin"
check "$(ws -H "Origin: https://example.org" "$BASE/ws/mqtt?broker_id=verification&topic=verification/none")" 403 \
  "/ws/mqtt refuses a foreign origin"
check "$(ws -H "Origin: $BASE" "$BASE/ws/notifications")" 403 "/ws/notifications refuses a socket without a ticket"

# --- TLS --------------------------------------------------------------------
if [[ "$BASE" == https://* ]]; then
  end="$(echo | openssl s_client -connect "$HOST:443" -servername "$HOST" 2>/dev/null \
         | openssl x509 -noout -enddate 2>/dev/null | cut -d= -f2)"
  line INFO "TLS certificate valid until" "${end:-unknown}"
fi

exit "$FAILED"
