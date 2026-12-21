#!/usr/bin/env bash
# Make the key that encrypts the secrets of people's authenticator apps
# (ADR-0031, TRD SEC-9).
#
#   scripts/ops/gen-mfa-key.sh            print the line
#   scripts/ops/gen-mfa-key.sh .env       write it into .env
#
# MFA_ENCRYPTION_KEY is a Fernet key, like FERNET_KEY but not the same one:
# only auth-svc gets it (docker-compose.yml).
#
# It never replaces a key that is there. Without the old key no authenticator
# app works any more, and everyone who has one must use a recovery code or be
# reset. To change the key, follow "Changing the key" in ADR-0031.
#
# Needs only openssl. Prints no secrets unless asked to print.
set -euo pipefail

file=""
for arg in "$@"; do
  case "$arg" in
    -h|--help) sed -n '2,16p' "$0"; exit 0 ;;
    *) file="$arg" ;;
  esac
done

key="$(openssl rand 32 | base64 | tr -d '\n' | tr '+/' '-_')"
[[ ${#key} -eq 44 ]] || { echo "key generation failed" >&2; exit 1; }

if [[ -z "$file" ]]; then
  printf 'MFA_ENCRYPTION_KEY=%s\n' "$key"
  exit 0
fi

touch "$file"
if grep -q '^MFA_ENCRYPTION_KEY=.\+' "$file"; then
  echo "$file already has MFA_ENCRYPTION_KEY; nothing changed" >&2
  exit 1
fi
out="$(mktemp)"
trap 'rm -f "$out"' EXIT
grep -v '^MFA_ENCRYPTION_KEY=' "$file" > "$out" || true
# A last line without a newline must not run into the new one.
[[ -s "$out" && -n "$(tail -c 1 "$out")" ]] && echo >> "$out"
printf 'MFA_ENCRYPTION_KEY=%s\n' "$key" >> "$out"
cat "$out" > "$file"   # keeps the file's owner and permissions
echo "Wrote MFA_ENCRYPTION_KEY to $file"
