#!/usr/bin/env bash
# Make the passwords with which the services sign in to Redis (one user each,
# with only the rights in redis/*.users) and to Kafka (kafka/start.sh).
#
#   scripts/ops/gen-service-passwords.sh .env     add the ones that are missing
#
# It never changes a password that is there, so it can be run again after an
# upgrade that needs new ones. It names what it added and prints no password.
# To change a password, empty its line, run this, and start the stack again
# (docker compose up -d --wait): Redis, Kafka and the services take the new one
# together.
#
# Needs only openssl.
set -euo pipefail

names=(
  REDIS_PASSWORD_ADMIN          # for people: redis-cli on the server
  REDIS_PASSWORD_AUTH_SVC
  REDIS_PASSWORD_TUTORIAL_SVC
  REDIS_PASSWORD_ASSET_SVC
  REDIS_PASSWORD_ASSET_CELERY   # the video worker and its clock
  REDIS_PASSWORD_SETTINGS_SVC
  REDIS_PASSWORD_MQTT_SVC
  REDIS_PASSWORD_SHOP_SVC
  REDIS_PASSWORD_KONG
  KAFKA_PASSWORD_AUTH_SVC
  KAFKA_PASSWORD_USER_SVC
  KAFKA_PASSWORD_TUTORIAL_SVC
  KAFKA_PASSWORD_ASSET_SVC
  KAFKA_PASSWORD_SETTINGS_SVC
  KAFKA_PASSWORD_SEARCH_SVC
  KAFKA_PASSWORD_NOTIF_SVC
)

file="${1:-}"
case "$file" in
  ''|-*) echo "usage: gen-service-passwords.sh <file>, for example .env" >&2; exit 2 ;;
esac
[[ -f "$file" ]] || { echo "$file doesn't exist; copy .env.example first" >&2; exit 1; }

out="$(mktemp)"
trap 'rm -f "$out"' EXIT
cat "$file" > "$out"
# A last line without a newline must not run into the next one.
[[ -s "$out" && -n "$(tail -c 1 "$out")" ]] && echo >> "$out"

added=()
for name in "${names[@]}"; do
  grep -q "^${name}=..*" "$out" && continue
  password="$(openssl rand -hex 24)"   # hex: safe inside a URL
  [[ ${#password} -eq 48 ]] || { echo "openssl made no password; nothing changed" >&2; exit 1; }
  if grep -q "^${name}=" "$out"; then
    sed -i "s|^${name}=.*|${name}=${password}|" "$out"
  else
    printf '%s=%s\n' "$name" "$password" >> "$out"
  fi
  added+=("$name")
done

if [[ ${#added[@]} -eq 0 ]]; then
  echo "$file has every password already; nothing changed"
  exit 0
fi
cat "$out" > "$file"   # keeps the file's owner and permissions
echo "Added to $file: ${added[*]}"
