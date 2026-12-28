#!/usr/bin/env bash
# Deploy a TechLearn release on the production server, or go back to the
# previous one. Run it by hand, as root, from the server's checkout
# (/opt/techlearn). auto-deploy.sh, on the server, runs it for releases that may
# deploy by themselves (ADR-0032). Nothing else does: not CI, not Claude Code.
#
#   scripts/deploy/deploy.sh 0.3.0            deploy version 0.3.0 (git tag v0.3.0)
#   scripts/deploy/deploy.sh 0.3.0 --check    check and download only; nothing restarts
#   scripts/deploy/deploy.sh --rollback       go back to the version deployed before this one
#   scripts/deploy/deploy.sh sha-c6ca915      a release from before version tags
#
#   --yes          don't ask before changing anything
#   --no-backup    skip the backup (a rollback right after a failed deploy,
#                  whose backup is minutes old)
#   --keep N       TechLearn image versions to keep on the server (default 3, at least 2)
#
# What it does, in order: checks the server and the release (the tag exists,
# its Compose files accept this .env, enough disk), downloads the release's
# images while the running version keeps serving, takes a backup, checks out
# the tag, sets TECHLEARN_TAG, runs `docker compose up --wait`, restarts Kong or
# Mosquitto if its mounted settings file changed, checks /healthz, writes a line
# to the deploy log and removes old TechLearn images.
# It pulls only TechLearn's images and upstream images pinned by digest: a
# shared tag such as redis:7-alpine is never pulled, because other projects on the
# server use it.
#
# The run book is docs/deployment.md.

set -Eeuo pipefail

LOG=${DEPLOY_LOG:-/var/log/techlearn-deploy.log}
LOCK=${DEPLOY_LOCK:-/run/lock/techlearn-deploy.lock}
BACKUP_UNIT=${DEPLOY_BACKUP_UNIT:-techlearn-backup.service}
MIN_FREE_GB=${DEPLOY_MIN_FREE_GB:-10}
WAIT_TIMEOUT=${DEPLOY_WAIT_TIMEOUT:-600}
SLICE=/sys/fs/cgroup/techlearn.slice

say()  { printf '\n==> %s\n' "$*"; }
note() { printf '    %s\n' "$*"; }
warn() { printf 'warning: %s\n' "$*" >&2; }
die()  { printf '\ndeploy: %s\n' "$*" >&2; exit 1; }

usage() { sed -n '2,14p' "${BASH_SOURCE[0]}" 2>/dev/null | sed 's/^# \{0,1\}//'; exit "${1:-0}"; }

# Value of NAME in an env file, without surrounding quotes.
env_get() {
  sed -n "s/^$1=//p" "$2" | tail -n 1 | sed -e 's/^"\(.*\)"$/\1/' -e "s/^'\(.*\)'$/\1/"
}

# Replace NAME's line in an env file, or add it.
env_set() {
  if grep -q "^$1=" "$3"; then
    sed -i "s|^$1=.*|$1=$2|" "$3"
  else
    printf '%s=%s\n' "$1" "$2" >> "$3"
  fi
}

# True when version $1 >= $2.
ver_ge() { [ "$(printf '%s\n%s\n' "$2" "$1" | sort -V | head -n 1)" = "$2" ]; }

# 0.3.0 | v0.3.0 -> tag v0.3.0, TECHLEARN_TAG 0.3.0; sha-abc1234 -> commit abc1234.
resolve() {
  case "$1" in
    sha-[0-9a-f]*)          TAG=$1;      REF=${1#sha-} ;;
    v[0-9]*.[0-9]*.[0-9]*)  TAG=${1#v};  REF=$1 ;;
    [0-9]*.[0-9]*.[0-9]*)   TAG=$1;      REF=v$1 ;;
    *) die "not a version: '$1' (expected X.Y.Z, or sha-<commit> for a release from before version tags)" ;;
  esac
}

# The version that was running before the last deploy to version $1. A failed
# deploy counts: it still left production on $1 (or partly on it). A deploy of
# $1 onto itself, such as a retry after a failure, doesn't.
previous_version() {
  [ -r "$LOG" ] || return 1
  awk -v cur="$1" '$3 == "deploy" && ($6 == "ok" || $6 == "failed") && $5 == cur && $4 != cur { prev = $4 }
                   END { if (prev == "") exit 1; print prev }' "$LOG"
}

# The X.Y.Z of a TECHLEARN_TAG: itself, or for sha-<commit> the version tag on
# that commit. Empty if there is none.
version_of() {
  case "$1" in
    [0-9]*.[0-9]*.[0-9]*) printf '%s\n' "$1" ;;
    sha-[0-9a-f]*) git tag --points-at "${1#sha-}" --list 'v[0-9]*.[0-9]*.[0-9]*' 2>/dev/null \
                     | sed 's/^v//' | sort -V | tail -n 1 ;;
  esac
}

# The Upgrade sections of the CHANGELOG.md entries $1 < version <= $2, oldest
# first, each under its version. With $1 empty, only $2's.
upgrade_steps() {
  local changelog=$1 lo=$2 hi=$3 v section
  [ -r "$changelog" ] || return 0
  grep -oE '^## \[[0-9]+\.[0-9]+\.[0-9]+\] ' "$changelog" | sed -E 's/^## \[([^]]+)\] $/\1/' | sort -V \
    | while read -r v; do
        ver_ge "$hi" "$v" || continue
        if [ -n "$lo" ]; then ver_ge "$lo" "$v" && continue; else [ "$v" = "$hi" ] || continue; fi
        section=$(awk -v h="## [$v] " 'index($0, h) == 1 { f = 1; next } f && /^## \[/ { exit } f' "$changelog" \
          | awk '/^### Upgrade/ { u = 1; next } u && /^#/ { exit } u' | sed '/^[[:space:]]*$/d')
        [ -z "$section" ] || printf '%s:\n%s\n' "$v" "$(printf '%s\n' "$section" | sed 's/^/  /')"
      done
}

# How to run this script on the checkout as it is now: a release from before
# the script doesn't have it.
self_cmd() {
  if [ -f "$ROOT/scripts/deploy/deploy.sh" ]; then echo "scripts/deploy/deploy.sh"
  else echo "bash <(git show origin/main:scripts/deploy/deploy.sh)"; fi
}

# Whether the running MongoDB may be replaced by image $1 (TRD DEP-8). MongoDB
# moves up one major version at a time, and only once its feature
# compatibility version (FCV) equals the running version: otherwise the new
# mongod refuses the data files ("UPGRADE PROBLEM", exit 62). Going back one
# major works only while the FCV hasn't been raised yet (tried with 8.0 -> 7.0
# and 9.0 -> 8.0; MongoDB doesn't support it for Community, so it warns);
# after that it takes a restore from backup. Prints why not, or nothing when
# the change may go ahead or there's no MongoDB container. The major comes
# from the container's image, the FCV from mongod itself.
mongo_major() { case "$1" in mongo:[0-9]*) local v=${1#mongo:}; echo "${v%%[@.]*}" ;; esac; }
mongo_step_problem() {
  local image=${1%%@*} to id from running fcv steps
  to=$(mongo_major "$image")
  id=$(docker compose ps -aq mongodb 2>/dev/null || true)
  [ -n "$to" ] && [ -n "$id" ] || return 0
  from=$(mongo_major "$(docker inspect "$id" --format '{{.Config.Image}}' 2>/dev/null)")
  [ -n "$from" ] && [ "$to" != "$from" ] || return 0
  running="$from.0"
  steps="CHANGELOG.md, the Upgrade steps of the version that moved MongoDB to $(( to > from ? to - 1 : from ))"
  if [ "$to" -gt $(( from + 1 )) ] || [ "$to" -lt $(( from - 1 )) ]; then
    echo "MongoDB $running runs now and this version uses $image. MongoDB changes one major version at a time: deploy a version with MongoDB $(( to > from ? from + 1 : from - 1 )) first."
    return 0
  fi
  fcv=$(docker exec "$id" sh -c 'exec mongosh --quiet -u "$MONGO_INITDB_ROOT_USERNAME" -p "$MONGO_INITDB_ROOT_PASSWORD" --authenticationDatabase admin --eval "print(db.adminCommand({ getParameter: 1, featureCompatibilityVersion: 1 }).featureCompatibilityVersion.version)"' 2>/dev/null) || true
  if [ -z "$fcv" ]; then
    echo "couldn't read the feature compatibility version of the running MongoDB $running, so can't tell whether $image may start on its data. Is it running and healthy (docker compose ps mongodb)?"
  elif [ "$to" -gt "$from" ] && [ "$fcv" != "$running" ]; then
    echo "MongoDB $running runs with feature compatibility version $fcv, and $image needs $running. Check the app on $running, then raise it ($steps)."
  elif [ "$to" -lt "$from" ] && [ "$fcv" != "$to.0" ]; then
    echo "MongoDB $running runs with feature compatibility version $fcv, so $image can't start on its data any more. Restore the backup taken before the upgrade into a new volume instead ($steps)."
  elif [ "$to" -lt "$from" ]; then
    warn "MongoDB goes back from $running to $to.0 on the same data. Its feature compatibility version is still $fcv, so this works, but MongoDB doesn't support it for Community: check the app afterwards, and keep the backup from before the upgrade."
  fi
}

main() {
  local version="" check=0 yes=0 backup=1 keep=3 rollback=0
  while [ $# -gt 0 ]; do
    case "$1" in
      --check)     check=1 ;;
      --yes|-y)    yes=1 ;;
      --no-backup) backup=0 ;;
      --rollback)  rollback=1 ;;
      --keep)      shift; keep=${1:-}; [[ "$keep" =~ ^[0-9]+$ && "$keep" -ge 2 ]] || die "--keep needs a number, 2 or more" ;;
      -h|--help)   usage 0 ;;
      -*)          die "unknown option $1 (see --help)" ;;
      *)           [ -z "$version" ] || die "one version at a time"; version=$1 ;;
    esac
    shift
  done
  [ -n "$version" ] || [ "$rollback" = 1 ] || usage 1
  [ -z "$version" ] || [ "$rollback" = 0 ] || die "give a version or --rollback, not both"

  # --- the checkout ---------------------------------------------------------
  ROOT=$(git rev-parse --show-toplevel 2>/dev/null) || die "run this from the TechLearn checkout (cd /opt/techlearn)"
  cd "$ROOT"
  [ -f docker-compose.prod.yml ] || die "$ROOT isn't a TechLearn checkout"
  [ -f .env ] || die "no .env in $ROOT"
  [ -w .env ] || die "can't write .env: run as root"

  if command -v flock >/dev/null 2>&1; then
    exec 9>"$LOCK" || die "can't open $LOCK: run as root"
    flock -n 9 || die "another deploy is running"
  fi
  touch "$LOG" 2>/dev/null || die "can't write the deploy log $LOG: run as root"

  # The server's .env chooses the Compose files. A COMPOSE_FILE in the shell
  # would override it and could drop the shared-host layer.
  unset COMPOSE_FILE COMPOSE_PROJECT_NAME COMPOSE_PROFILES
  local files; files=$(env_get COMPOSE_FILE .env)
  case ":$files:" in
    *:docker-compose.prod.yml:*) ;;
    *) die "COMPOSE_FILE in .env must list docker-compose.prod.yml (it is '${files:-unset}'). See docs/deployment.md." ;;
  esac
  if [ -e /etc/systemd/system/techlearn.slice ] && [[ ":$files:" != *:docker-compose.shared-host.yml:* ]]; then
    die "this is the shared server, but COMPOSE_FILE in .env doesn't list docker-compose.shared-host.yml"
  fi

  local compose_version; compose_version=$(docker compose version --short 2>/dev/null) || die "docker compose isn't available"
  ver_ge "${compose_version#v}" 2.24.0 || die "Docker Compose $compose_version is too old: 2.24 or later is needed"

  if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
    git status --short --untracked-files=no >&2
    die "the checkout has local changes (above). Change files in the repository, not on the server."
  fi

  # --- what runs now, and what to deploy ------------------------------------
  CUR_TAG=$(env_get TECHLEARN_TAG .env)
  local cur_commit; cur_commit=$(git rev-parse --short HEAD)
  ACTION=deploy
  if [ "$rollback" = 1 ]; then
    version=$(previous_version "$CUR_TAG") \
      || die "the deploy log ($LOG) doesn't say what ran before $CUR_TAG. Name the version: scripts/deploy/deploy.sh <version>"
    ACTION=rollback
  fi
  resolve "$version"

  say "Fetching tags"
  git fetch -q --tags origin || die "git fetch failed"
  if [[ "$REF" == v* ]]; then
    git rev-parse -q --verify "refs/tags/$REF^{commit}" >/dev/null || die "there is no tag $REF. Tag the release first (docs/deployment.md, \"Release\")."
  else
    git rev-parse -q --verify "$REF^{commit}" >/dev/null || die "there is no commit $REF"
  fi
  local target_commit; target_commit=$(git rev-parse --short "$REF^{commit}")

  # Older means a rollback, whether named by version or by sha-<commit>: the
  # target is behind the running commit, or has a lower version number.
  if [ "$(git rev-parse "$REF^{commit}")" != "$(git rev-parse HEAD)" ] \
     && git merge-base --is-ancestor "$REF^{commit}" HEAD 2>/dev/null; then
    ACTION=rollback
  fi
  [[ "$CUR_TAG" =~ ^[0-9] && "$TAG" =~ ^[0-9] ]] && ! ver_ge "$TAG" "$CUR_TAG" && ACTION=rollback

  # --- the release's configuration, with this .env --------------------------
  WORK=$(mktemp -d)
  trap 'rm -rf "$WORK"' EXIT
  git archive "$REF" | tar -x -C "$WORK"
  cp .env "$WORK/.env"
  chmod 600 "$WORK/.env"
  env_set TECHLEARN_TAG "$TAG" "$WORK/.env"

  local config
  config=$(cd "$WORK" && docker compose config 2>&1) \
    || { printf '%s\n' "$config" >&2; die "$TAG's Compose files don't accept this .env (above). Add what they ask for, as its Upgrade steps say."; }

  # Service and image pairs, from Compose's normalised output.
  local registry pull=() skip=() svc img
  registry=$(env_get IMAGE_REGISTRY .env)
  while read -r svc img; do
    case "$img" in
      "$registry"/techlearn-*|*@sha256:*) pull+=("$svc") ;;
      *) skip+=("$svc ($img)") ;;
    esac
  done < <(printf '%s\n' "$config" | awk '
    /^services:/ { s = 1; next }
    s && /^[^ ]/ { s = 0 }
    s && /^  [^ ]/ { name = $1; sub(/:$/, "", name) }
    s && /^    image: / { print name, $2 }')
  [ "${#pull[@]}" -gt 0 ] || die "found no TechLearn images in $TAG's Compose files"

  # --- MongoDB's version step (TRD DEP-8) -------------------------------------
  local mongo_problem
  mongo_problem=$(mongo_step_problem "$(printf '%s\n' "$config" | awk '
    /^services:/ { s = 1; next }
    s && /^[^ ]/ { s = 0 }
    s && /^  [^ ]/ { name = $1; sub(/:$/, "", name) }
    s && name == "mongodb" && /^    image: / { print $2; exit }')")
  [ -z "$mongo_problem" ] || die "$mongo_problem Nothing changed."

  # --- room on the server ---------------------------------------------------
  local docker_root free_gb used
  docker_root=$(docker info --format '{{.DockerRootDir}}' 2>/dev/null || true)
  if [ -n "$docker_root" ] && read -r free_gb used < <(df -P -BG "$docker_root" 2>/dev/null | awk 'NR == 2 { gsub("G", "", $4); print $4, $5 }'); then
    [ "$free_gb" -ge "$MIN_FREE_GB" ] || die "only ${free_gb} GB free under $docker_root (need $MIN_FREE_GB). Remove old images first."
    disk_line="${free_gb} GB free under $docker_root ($used used)"
  else
    disk_line="not measured here"
  fi
  if [ -r "$SLICE/memory.current" ]; then
    local mem swap max ooms
    mem=$(( $(cat "$SLICE/memory.current") / 1048576 ))
    swap=$(( $(cat "$SLICE/memory.swap.current" 2>/dev/null || echo 0) / 1048576 ))
    max=$(cat "$SLICE/memory.max"); [ "$max" = max ] || max="$(( max / 1048576 )) MiB"
    ooms=$(awk '$1 == "oom_kill" { print $2 }' "$SLICE/memory.events" 2>/dev/null || echo "?")
    memory_line="${mem} MiB in RAM of $max, ${swap} MiB in swap, ${ooms} out-of-memory kills since boot"
  else
    memory_line="no techlearn.slice here"
  fi
  local unhealthy
  unhealthy=$(docker compose ps -a --format '{{.Service}} {{.State}} {{.Health}}' 2>/dev/null \
    | awk '$2 != "running" || ($3 != "" && $3 != "healthy") { printf "%s%s (%s %s)", sep, $1, $2, $3; sep = ", " }') \
    || unhealthy="couldn't ask Docker Compose (docker compose ps failed)"

  # --- download while the running version keeps serving ---------------------
  say "Downloading $TAG's images (nothing restarts yet)"
  (cd "$WORK" && docker compose pull --quiet "${pull[@]}") \
    || die "couldn't download $TAG's images. Has its tag run finished, and is this server logged in to ghcr.io? Nothing changed."

  # --- what is about to happen ----------------------------------------------
  say "$ACTION: $CUR_TAG ($cur_commit) -> $TAG ($REF, $target_commit)"
  note "Images:  ${#pull[@]} services downloaded"
  [ "${#skip[@]}" -eq 0 ] || note "Not pulled (shared tag, no digest): ${skip[*]}"
  note "Disk:    $disk_line"
  note "Memory:  $memory_line"
  [ -z "$unhealthy" ] || note "Not healthy now: $unhealthy"
  if [ "$backup" = 1 ]; then note "Backup:  $BACKUP_UNIT first"; else note "Backup:  skipped (--no-backup)"; fi

  # Upgrade steps: going forward, those of every version after the running
  # one, so a skipped release's steps aren't missed. Going back, none are
  # done; list the ones of the versions being left, from this checkout's
  # (newer) changelog.
  local upgrade cur_ver tag_ver
  cur_ver=$(version_of "$CUR_TAG"); tag_ver=$(version_of "$TAG")
  if [ "$ACTION" = deploy ] && [ -n "$tag_ver" ]; then
    upgrade=$(upgrade_steps "$WORK/CHANGELOG.md" "$cur_ver" "$tag_ver" || true)
    if [ -n "$upgrade" ]; then
      say "Upgrade steps (CHANGELOG.md) from ${cur_ver:-?} to $tag_ver. Do the ones due before the deploy now:"
      printf '%s\n' "$upgrade" | sed 's/^/    /'
    fi
    [ -n "$cur_ver" ] || note "Couldn't tell which version runs now ($CUR_TAG), so only $tag_ver's steps are shown. Read the Upgrade steps of every version since then in CHANGELOG.md."
  elif [ "$ACTION" = rollback ] && [ -n "$cur_ver" ] && [ -n "$tag_ver" ]; then
    upgrade=$(upgrade_steps "$ROOT/CHANGELOG.md" "$tag_ver" "$cur_ver" || true)
    if [ -n "$upgrade" ]; then
      say "The versions being left had Upgrade steps (below). Don't do them again. They keep $tag_ver working (additive changes), so nothing needs undoing unless a step says so:"
      printf '%s\n' "$upgrade" | sed 's/^/    /'
    fi
  fi

  if [ "$check" = 1 ]; then
    say "Check passed. Nothing changed; the images are downloaded, so the deploy will be quicker."
    exit 0
  fi
  if [ "$yes" != 1 ]; then
    [ -t 0 ] || die "not a terminal: pass --yes to deploy without asking"
    local answer
    read -r -p "$(printf '\n%s %s now? [y/N] ' "${ACTION^}" "$TAG")" answer
    case "$answer" in y|Y|yes) ;; *) die "stopped. Nothing changed." ;; esac
  fi

  # --- backup ----------------------------------------------------------------
  START=$(date +%s)
  if [ "$backup" = 1 ]; then
    if ! command -v systemctl >/dev/null 2>&1 || ! systemctl cat "$BACKUP_UNIT" >/dev/null 2>&1; then
      die "there is no $BACKUP_UNIT here. Install it (scripts/backup/README.md) or pass --no-backup. Nothing changed."
    fi
    say "Backing up"
    systemctl start "$BACKUP_UNIT" \
      || die "the backup failed (journalctl -u $BACKUP_UNIT -n 30). Nothing changed."
  fi

  # --- switch -----------------------------------------------------------------
  # From here a failure leaves production partly switched: say how to go back.
  # .env and the checkout stay on $TAG after a failure: they say what was
  # started. The log's failed line lets --rollback find $back.
  local back=$CUR_TAG
  fail() {
    log_line failed
    printf '\ndeploy: %s\n' "$1" >&2
    printf 'Production may be partly on %s. To go back: %s %s --no-backup\n' "$TAG" "$(self_cmd)" "$back" >&2
    exit 1
  }
  say "Checking out $REF and setting TECHLEARN_TAG=$TAG"
  git -c advice.detachedHead=false checkout -q --detach "$REF" || fail "git checkout failed"
  env_set TECHLEARN_TAG "$TAG" .env

  # Going back to a version whose Kafka runs with ZooKeeper (before ADR-0023):
  # Compose would hand the recreated container the KRaft data on kafka_data,
  # which that Kafka refuses ("unexpected version in meta.properties"), and it
  # would restart for ever. Remove the container first; the volume stays. The
  # older Kafka starts empty, as after any switch between the two.
  local kafka_id
  kafka_id=$(docker compose ps -aq kafka 2>/dev/null || true)
  if [ -n "$kafka_id" ] && docker compose config --services 2>/dev/null | grep -qx zookeeper \
     && docker inspect "$kafka_id" --format '{{range .Mounts}}{{.Name}} {{end}}' 2>/dev/null | grep -q 'kafka_data'; then
    say "Kafka goes back to ZooKeeper: removing its KRaft container first (the kafka_data volume stays)"
    docker compose rm -sf kafka >/dev/null || fail "couldn't remove the Kafka container: docker compose rm -sf kafka"
  fi

  say "Starting $TAG (docker compose up --wait)"
  if ! docker compose up -d --no-build --remove-orphans --wait --wait-timeout "$WAIT_TIMEOUT"; then
    # When ZooKeeper and Kafka are both recreated, the new Kafka's first start
    # exits with NodeExists: the old broker's ZooKeeper session lives on for
    # about 20 s. Its restart policy brings it back, but --wait has already
    # counted the exit as a failure. One more try settles it; a real fault
    # fails again.
    say "Not healthy yet. Waiting 30 s, then trying once more"
    sleep 30
    docker compose up -d --no-build --remove-orphans --wait --wait-timeout "$WAIT_TIMEOUT" \
      || fail "not every container became healthy: docker compose ps; docker compose logs --tail 50 <service>"
  fi

  # Compose recreates a container when its definition changes, not when a file
  # mounted into it does, and Kong and Mosquitto read theirs only at start. The
  # checkout rewrites just the files that changed, so a file newer than the
  # container's start hasn't been read yet.
  local pair name file id started
  for pair in kong:kong/kong.yml mosquitto:mosquitto/mosquitto.conf; do
    name=${pair%%:*}; file=${pair#*:}
    id=$(docker compose ps -q "$name" 2>/dev/null || true)
    [ -n "$id" ] && [ -f "$file" ] || continue
    started=$(date -d "$(docker inspect "$id" --format '{{.State.StartedAt}}')" +%s) || fail "couldn't read when $name started"
    [ "$(stat -c %Y "$file")" -ge "$started" ] || continue
    say "Restarting $name: $file changed"
    { docker compose restart "$name" && docker compose up -d --no-build --no-deps --no-recreate --wait --wait-timeout "$WAIT_TIMEOUT" "$name"; } \
      || fail "$name didn't come back after its restart: docker compose logs --tail 50 $name"
  done

  local url ok=0
  url=$(env_get PUBLIC_BASE_URL .env)
  if [ -n "$url" ]; then
    for _ in 1 2 3 4 5 6; do
      if curl -fsS --max-time 10 "$url/healthz" >/dev/null 2>&1; then ok=1; break; fi
      sleep 5
    done
    [ "$ok" = 1 ] || fail "$url/healthz doesn't answer"
  fi

  log_line ok
  prune_images "$keep" "$registry"

  say "$TAG is running ($(( $(date +%s) - START )) s)."
  cat <<EOF

Next (docs/deployment.md, "After a deploy"):
  1. From your PC: scripts/verify_prod_readonly.sh
  2. In the release's GitHub issue, record the $ACTION to TECHLEARN_TAG=$TAG and the checks' result.
EOF
  if [ "$ACTION" = deploy ]; then
    printf '%s\n  %s\n' "If something is wrong and the cause isn't clear within 15 minutes of the deploy:" \
      "$(self_cmd) --rollback --no-backup"
  else
    printf '%s\n' "This was a rollback: treat $back's fault as an incident before deploying again."
  fi
  if [ ! -f "$ROOT/scripts/deploy/deploy.sh" ]; then
    printf '%s\n  %s\n' "$TAG is from before the deploy script, so run the next deploy as:" \
      "git fetch -q --tags && bash <(git show origin/main:scripts/deploy/deploy.sh) <version>"
  fi
}

log_line() {
  printf '%s %s %s %s %s %s %ss\n' "$(date -u +%FT%TZ)" "${DEPLOY_BY:-${SUDO_USER:-$(id -un 2>/dev/null || echo unknown)}}" "$ACTION" \
    "${CUR_TAG:-none}" "$TAG" "$1" "$(( $(date +%s) - START ))" >> "$LOG" || warn "couldn't write $LOG"
}

# Keep the images of the running version and of the versions before it in
# the deploy log, $1 versions in all; untag every other TechLearn image.
prune_images() {
  local keep_n=$1 registry=$2 keep=() ref tag removed=0
  mapfile -t keep < <({ echo "$TAG"; awk '$6 == "ok" || $6 == "failed" { print $4; print $5 }' "$LOG" | tac; } \
    | awk 'NF && $0 != "none" && !seen[$0]++' | head -n "$keep_n")
  while read -r ref; do
    tag=${ref##*:}
    [ "$tag" = "<none>" ] && continue
    case " ${keep[*]} " in *" $tag "*) continue ;; esac
    if docker image rm "$ref" >/dev/null 2>&1; then removed=$((removed + 1)); fi
  done < <(docker image ls --format '{{.Repository}}:{{.Tag}}' --filter "reference=$registry/techlearn-*")
  note "Images kept: ${keep[*]}; $removed old TechLearn image tags removed"
}

main "$@"
