#!/bin/bash
# Starts Kafka with a user and a password for each service (docker-compose.yml).
#
# The services sign in with SCRAM on port 9092. Kafka keeps the users in its
# own data, and only a running Kafka can add them, so this adds them once it
# answers. It uses a second port, 9094, that has no passwords and is reachable
# from inside this container only; so do the health check and people:
#
#   docker compose exec kafka kafka-topics --bootstrap-server 127.0.0.1:9094 --list
#
# The container is healthy, and the services start, when the users are there.
#
# A user's password comes from USER_PASSWORD_<NAME>, for example
# USER_PASSWORD_AUTH_SVC for auth_svc. The names must not start with KAFKA_:
# the image writes every such variable into Kafka's settings file.
set -euo pipefail

ADMIN=127.0.0.1:9094
READY=/tmp/users-ready
# Which users and passwords Kafka has: a hash, beside Kafka's own files. With
# it, a restart doesn't make the same users again (a few seconds each).
KNOWN=/var/lib/kafka/data/services.sha256

users=()
while read -r variable; do
  password=${!variable}
  name=${variable#USER_PASSWORD_}
  if [[ ${#password} -lt 16 ]]; then
    echo "start.sh: the password of ${name,,} is missing or shorter than 16 characters" >&2
    exit 1
  fi
  users+=("${name,,}")
done < <(compgen -e USER_PASSWORD_ | sort)
[[ ${#users[@]} -gt 0 ]] || { echo "start.sh: no USER_PASSWORD_ variables" >&2; exit 1; }

wanted=$(env | grep '^USER_PASSWORD_' | sort | sha256sum | cut -d ' ' -f 1)

# Kafka's tools are Java programs, and take as much memory as Kafka if not told.
tool() { KAFKA_HEAP_OPTS="-Xmx64m" "$@"; }

make_users() {
  umask 077
  rm -f "$READY"
  until tool kafka-broker-api-versions --bootstrap-server "$ADMIN" >/dev/null 2>&1; do
    sleep 2
  done
  if [[ "$(cat "$KNOWN" 2>/dev/null || true)" != "$wanted" ]]; then
    for user in "${users[@]}"; do
      variable=USER_PASSWORD_${user^^}
      # In a file, because every process here can read a command line.
      printf 'SCRAM-SHA-512=password=%s\n' "${!variable}" > /tmp/user.properties
      # What the tool says can hold the password, so that is taken out.
      until said=$(tool kafka-configs --bootstrap-server "$ADMIN" --alter \
        --entity-type users --entity-name "$user" --add-config-file /tmp/user.properties 2>&1); do
        echo "start.sh: couldn't make the user $user, trying again: ${said//${!variable}/***}" >&2
        sleep 5
      done
    done
    rm -f /tmp/user.properties
    printf '%s\n' "$wanted" > "$KNOWN"
  fi
  touch "$READY"
  echo "start.sh: ${#users[@]} users can sign in"
}

make_users &
exec /etc/confluent/docker/run
