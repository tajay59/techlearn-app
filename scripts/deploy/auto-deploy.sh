#!/usr/bin/env bash
# Deploy a new release by itself, on the production server (ADR-0032).
# techlearn-autodeploy.timer runs it every five minutes, as root. It asks
# GitHub for new version tags; GitHub has no way into the server.
#
#   scripts/deploy/auto-deploy.sh                      look once, and deploy if there is something to deploy
#   scripts/deploy/auto-deploy.sh --status             say what it would do now; changes nothing
#   scripts/deploy/auto-deploy.sh --waits FILE LO HI   which versions after LO, up to HI, a person must
#                                                      deploy, by the changelog FILE (LO may be ""); CI uses it
#
# It deploys the newest vX.Y.Z tag on main when all of these hold:
#   - AUTO_DEPLOY=on in /etc/techlearn-deploy/auto.env, and no file "paused" beside it
#   - the version is newer than the one that runs, and was never deployed here before
#   - the changelog entry of every version after the running one has, under
#     "### Upgrade", a bullet that starts with "- **Deploys by itself.**"
# Without that bullet a release waits for a person: it may need a data script,
# a new line in .env or a decision.
#
# The deploy is deploy.sh's, backup included. Then the site is checked from
# outside (verify_prod_readonly.sh). If the deploy or a check fails, it goes
# back to the version that ran before. Every version is tried once; only a
# deploy that stopped before changing anything is tried again, at every look for
# about an hour: the backup fails while a video is uploaded or converted.

set -Eeuo pipefail

CONF_DIR=${AUTO_CONF_DIR:-/etc/techlearn-deploy}
STATE_DIR=${AUTO_STATE_DIR:-/var/lib/techlearn-deploy}
MAX_TRIES=${AUTO_TRIES:-12}
CHECK_TRIES=${AUTO_CHECK_TRIES:-3}
CHECK_PAUSE=${AUTO_CHECK_PAUSE:-20}
export DEPLOY_LOG=${DEPLOY_LOG:-/var/log/techlearn-deploy.log}
export DEPLOY_LOCK=${DEPLOY_LOCK:-/run/lock/techlearn-deploy.lock}
MARK='- **Deploys by itself.**'

say() { printf 'auto-deploy: %s\n' "$*"; }
die() { printf 'auto-deploy: %s\n' "$*" >&2; exit 1; }

env_get() { sed -n "s/^$1=//p" "$2" | tail -n 1 | sed -e 's/^"\(.*\)"$/\1/' -e "s/^'\(.*\)'$/\1/"; }
ver_ge()  { [ "$(printf '%s\n%s\n' "$2" "$1" | sort -V | head -n 1)" = "$2" ]; }

# The versions $2 < v <= $3 of changelog $1 whose entry lacks the mark, oldest
# first. With $2 empty, only $3 is looked at. $3 without an entry counts too.
waiting_versions() {
  local file=$1 lo=$2 hi=$3 v seen=0
  while read -r v; do
    ver_ge "$hi" "$v" || continue
    if [ -n "$lo" ]; then ! ver_ge "$lo" "$v" || continue; else [ "$v" = "$hi" ] || continue; fi
    [ "$v" != "$hi" ] || seen=1
    awk -v h="## [$v] " -v m="$MARK" '
      index($0, h) == 1 { f = 1; next }
      f && /^## \[/     { exit }
      f && /^### /      { u = ($0 ~ /^### Upgrade[[:space:]]*$/); next }
      f && u && index($0, m) == 1 { ok = 1; exit }
      END { exit !ok }' "$file" || printf '%s\n' "$v"
  done < <(grep -oE '^## \[[0-9]+\.[0-9]+\.[0-9]+\] ' "$file" | sed -E 's/^## \[([^]]+)\] $/\1/' | sort -V)
  [ "$seen" = 1 ] || printf '%s\n' "$hi"
}

# One file a version: "<status> <tries> <version that ran before>".
state_get() { cat "$STATE_DIR/$1" 2>/dev/null || true; }
state_set() { printf '%s %s %s\n' "$2" "$3" "$4" > "$STATE_DIR/$1.new" && mv "$STATE_DIR/$1.new" "$STATE_DIR/$1"; }

# Whether the deploy log says version $1 was deployed here before, by anyone.
# After a rollback, only a person may deploy it again.
deployed_before() { [ -r "$DEPLOY_LOG" ] && awk -v v="$1" '$5 == v { f = 1 } END { exit !f }' "$DEPLOY_LOG"; }

deploy() { DEPLOY_BY=auto bash "$WORK/deploy.sh" "$@" --yes < /dev/null; }

# The site answers as it should, and serves commit $1 when one is given.
site_ok() {
  local want=${1:-} url n
  url=$(env_get PUBLIC_BASE_URL .env)
  [ -n "$url" ] || { say "PUBLIC_BASE_URL isn't set in .env, so the site can't be checked"; return 1; }
  for n in $(seq 1 "$CHECK_TRIES"); do
    [ "$n" = 1 ] || sleep "$CHECK_PAUSE"
    if [ -n "$want" ] && [[ "$(curl -fsS --max-time 15 "$url/version.json" 2>/dev/null)" != *"\"$want\""* ]]; then
      say "check $n of $CHECK_TRIES: $url/version.json doesn't name commit ${want:0:7}"
      continue
    fi
    if bash "$WORK/verify.sh" "$url" > "$WORK/verify.txt" 2>&1; then return 0; fi
    say "check $n of $CHECK_TRIES failed:"
    grep -E '^FAIL' "$WORK/verify.txt" || tail -n 5 "$WORK/verify.txt"
  done
  return 1
}

# Deploy version $1 over $2; attempt number $3.
attempt() {
  local new=$1 old=$2 try=$3 commit now
  commit=$(git rev-parse "refs/tags/v$new^{commit}")
  # The new release's own scripts: they know what it needs, and a checkout
  # half way through can't change them under us.
  git show "$commit:scripts/deploy/deploy.sh" > "$WORK/deploy.sh"
  git show "$commit:scripts/verify_prod_readonly.sh" > "$WORK/verify.sh"

  say "deploying $new over $old (attempt $try)"
  state_set "$new" started "$try" "$old"
  if deploy "$new"; then
    if site_ok "$commit"; then
      state_set "$new" ok "$try" "$old"
      say "$new is live and passed its checks"
      return 0
    fi
    say "$new runs, but the site didn't pass its checks"
  else
    now=$(env_get TECHLEARN_TAG .env)
    if [ "$now" != "$new" ]; then
      if [ "$try" -ge "$MAX_TRIES" ]; then
        state_set "$new" refused "$try" "$old"
        die "$new didn't deploy after $try attempts; $old runs unchanged. A person must look: scripts/deploy/deploy.sh $new --check"
      fi
      state_set "$new" retry "$try" "$old"
      die "$new stopped before changing anything; $old runs unchanged. Trying again at the next run."
    fi
    say "$new failed to start"
  fi

  say "going back to $old"
  if deploy "$old" --no-backup && site_ok; then
    state_set "$new" went-back "$try" "$old"
    die "$new was taken back; $old runs again. $new won't be tried again by itself."
  fi
  state_set "$new" stuck "$try" "$old"
  die "$new failed AND going back to $old failed. The site needs a person now: docker compose ps; scripts/deploy/deploy.sh $old --no-backup"
}

main() {
  local status_only=0
  case "${1:-}" in
    "") ;;
    --status) status_only=1 ;;
    --waits) [ $# -eq 4 ] || die "--waits needs FILE LO HI"; waiting_versions "$2" "$3" "$4"; exit 0 ;;
    *) sed -n '2,11p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit 1 ;;
  esac

  local why_off=""
  if [ "$( [ -r "$CONF_DIR/auto.env" ] && env_get AUTO_DEPLOY "$CONF_DIR/auto.env" )" != on ]; then
    why_off="switched off (AUTO_DEPLOY isn't \"on\" in $CONF_DIR/auto.env)"
  elif [ -e "$CONF_DIR/paused" ]; then
    why_off="paused ($CONF_DIR/paused exists)"
  fi
  if [ -n "$why_off" ] && [ "$status_only" = 0 ]; then exit 0; fi

  ROOT=${AUTO_ROOT:-/opt/techlearn}
  cd "$ROOT" || die "no $ROOT"
  [ -f .env ] || die "no .env in $ROOT"
  mkdir -p "$STATE_DIR"

  # One at a time, and never beside a deploy someone runs by hand.
  exec 8> "$STATE_DIR/lock"
  flock -n 8 || exit 0
  if ! flock -n "$DEPLOY_LOCK" true; then say "a deploy is running; looking again later"; exit 0; fi

  WORK=$(mktemp -d)
  trap 'rm -rf "$WORK"' EXIT

  # Without --force a tag that was moved is refused, and the fetch fails:
  # what a version name means must never change.
  git fetch -q origin --tags '+refs/heads/main:refs/remotes/origin/main' \
    || die "git fetch failed (no network, or a version tag was moved on GitHub). Nothing changed."

  local cur new st tries old waits
  cur=$(env_get TECHLEARN_TAG .env)
  [[ "$cur" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || die "'$cur' runs, which isn't a version. A person must deploy."

  # A run that was cut off (a reboot, say) after it changed the version:
  # finish it, or go back.
  read -r st tries old <<< "$(state_get "$cur")" || true
  if [ "${st:-}" = started ] && [ -n "${old:-}" ] && [ "$old" != "$cur" ]; then
    [ "$status_only" = 0 ] || { say "the deploy of $cur was cut off; the next run finishes it"; exit 0; }
    say "the deploy of $cur was cut off; finishing it"
    attempt "$cur" "$old" $(( tries + 1 ))
    exit 0
  fi

  # Only tags whose commit is on main.
  new=$(git tag --merged refs/remotes/origin/main --list 'v*' | sed -nE 's/^v([0-9]+\.[0-9]+\.[0-9]+)$/\1/p' | sort -V | tail -n 1)
  if [ -z "$new" ] || ver_ge "$cur" "$new"; then
    [ "$status_only" = 0 ] || say "$cur runs, and there is nothing newer${why_off:+; $why_off}"
    exit 0
  fi

  read -r st tries old <<< "$(state_get "$new")" || true
  tries=${tries:-0}
  case "${st:-}" in
    ok|refused|went-back|stuck)
      [ "$status_only" = 0 ] || say "$cur runs; $new was tried ($st) and waits for a person"
      exit 0 ;;
  esac
  if deployed_before "$new"; then
    [ "$status_only" = 0 ] || say "$cur runs; $new was deployed here before, so only a person deploys it again"
    exit 0
  fi

  git show "refs/tags/v$new:CHANGELOG.md" > "$WORK/CHANGELOG.md"
  waits=$(waiting_versions "$WORK/CHANGELOG.md" "$cur" "$new" | paste -sd ' ')
  if [ -n "$waits" ]; then
    # Said once a version, not every five minutes.
    if [ "$status_only" = 1 ] || [ "${st:-}" != waits ]; then
      say "$new is out, and waits for a person: no \"Deploys by itself\" for $waits. On the server: scripts/deploy/deploy.sh $new"
    fi
    [ "$status_only" = 1 ] || state_set "$new" waits 0 "$cur"
    exit 0
  fi

  if [ "$status_only" = 1 ]; then say "$cur runs; $new would be deployed${why_off:+, but this is $why_off}"; exit 0; fi
  if [ "$tries" -ge "$MAX_TRIES" ]; then
    state_set "$new" refused "$tries" "$cur"
    die "$new was cut off $tries times before it changed anything. A person must look."
  fi
  attempt "$new" "$cur" $(( tries + 1 ))
}

main "$@"
