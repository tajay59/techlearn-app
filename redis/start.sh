#!/bin/sh
# Starts Redis with a user and a password for each service (docker-compose.yml).
#
#   start.sh <users file> redis-server <options>...
#
# The users file (redis.users, redis-cache.users) says what each user may do.
# The password of auth_svc is in REDIS_PASSWORD_AUTH_SVC, and so on; only its
# hash is written, to memory. A user without a password stops the start: Redis
# must never run with an open door.
#
# Besides the services there are two users. `default`, with the password in
# REDIS_PASSWORD_ADMIN, is for people and may do everything: Redis also replays
# its append-only file as this user, and skips what `default` may not do, so
# never take rights from it. `health`, without a password, may only ask whether
# Redis answers.
set -eu
umask 077

users=$1
shift
acl=/tmp/users.acl

password_hash() {
  password=$(printenv "REDIS_PASSWORD_$(printf %s "$1" | tr '[:lower:]' '[:upper:]')" || true)
  if [ "${#password}" -lt 16 ]; then
    echo "start.sh: no password, or one shorter than 16 characters, for the user $1" >&2
    return 1
  fi
  printf %s "$password" | sha256sum | cut -d ' ' -f 1
}

{
  hash=$(password_hash admin)
  echo "user default on #$hash ~* &* +@all"
  echo "user health on nopass resetchannels -@all +ping"
} > "$acl"
# A line is a name and its rules; # starts a comment.
while read -r name rules; do
  case "$name" in ''|'#'*) continue ;; esac
  hash=$(password_hash "$name")
  echo "user $name on #$hash resetchannels -@all +ping +client|setinfo $rules" >> "$acl"
done < "$users"

exec "$@" --aclfile "$acl"
