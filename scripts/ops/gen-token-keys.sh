#!/usr/bin/env bash
# Make an Ed25519 key pair for signing access tokens (ADR-0029, TRD SEC-1).
#
#   scripts/ops/gen-token-keys.sh            print the two lines
#   scripts/ops/gen-token-keys.sh .env       write them into .env
#
# TOKEN_SIGNING_KEY is the private key: only auth-svc gets it (docker-compose.yml).
# TOKEN_PUBLIC_KEYS is the public key: every other service checks tokens with it
# and can't sign. Both are base64url of the 32 raw key bytes, one line each.
#
# Writing into a file replaces an existing TOKEN_SIGNING_KEY only with --force:
# a new key at once makes every access token in use invalid (pages get a new
# one through the refresh cookie, but a request in flight fails). To change
# keys smoothly, follow "Changing the token signing key" in ADR-0029: add the
# new public key everywhere first.
#
# Needs only openssl 1.1.1 or later. Prints no secrets unless asked to print.
set -euo pipefail

file="" force=0
for arg in "$@"; do
  case "$arg" in
    --force) force=1 ;;
    -h|--help) sed -n '2,17p' "$0"; exit 0 ;;
    *) file="$arg" ;;
  esac
done

b64url() { base64 | tr -d '\n=' | tr '+/' '-_'; }

tmp="$(mktemp)"
trap 'rm -f "$tmp"' EXIT
openssl genpkey -algorithm ed25519 -outform DER -out "$tmp" 2>/dev/null
# PKCS#8 DER of an Ed25519 key is 48 bytes; the last 32 are the private key.
# The SubjectPublicKeyInfo DER is 44 bytes; the last 32 are the public key.
private="$(tail -c 32 "$tmp" | b64url)"
public="$(openssl pkey -inform DER -in "$tmp" -pubout -outform DER | tail -c 32 | b64url)"
[[ ${#private} -eq 43 && ${#public} -eq 43 ]] || { echo "key generation failed" >&2; exit 1; }

if [[ -z "$file" ]]; then
  printf 'TOKEN_SIGNING_KEY=%s\nTOKEN_PUBLIC_KEYS=%s\n' "$private" "$public"
  exit 0
fi

touch "$file"
if grep -q '^TOKEN_SIGNING_KEY=.\+' "$file" && [[ $force -ne 1 ]]; then
  echo "$file already has TOKEN_SIGNING_KEY; nothing changed (use --force to replace it)" >&2
  exit 1
fi
set_line() {
  local key="$1" value="$2" out
  out="$(mktemp)"
  grep -v "^${key}=" "$file" > "$out" || true
  printf '%s=%s\n' "$key" "$value" >> "$out"
  cat "$out" > "$file"   # keeps the file's owner and permissions
  rm -f "$out"
}
set_line TOKEN_SIGNING_KEY "$private"
set_line TOKEN_PUBLIC_KEYS "$public"
echo "Wrote TOKEN_SIGNING_KEY and TOKEN_PUBLIC_KEYS to $file"
