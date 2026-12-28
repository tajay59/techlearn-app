#!/usr/bin/env bash
# The steps that turn a tested commit into a version, used by release.yml and
# deploy-watch.yml.
#
#   release_version.sh subject "<commit subject>"   print X.Y.Z if it is a release
#                                                   commit, "chore(release): vX.Y.Z (#N)"; else nothing
#   release_version.sh check X.Y.Z                  CHANGELOG.md has the version's entry
#   release_version.sh retag X.Y.Z sha-abc1234      tag the tested images :X.Y.Z and :latest
#                                                   (REGISTRY, IMAGES as a JSON list)
#   release_version.sh tag X.Y.Z <commit>           push the git tag vX.Y.Z; fine if it is there already
set -euo pipefail

summary() { cat >> "${GITHUB_STEP_SUMMARY:-/dev/null}"; }

case "${1:-}" in
  subject)
    printf '%s\n' "${2:-}" | head -n 1 \
      | sed -nE 's/^chore\(release\): v([0-9]+\.[0-9]+\.[0-9]+)( \(#[0-9]+\))?$/\1/p'
    ;;

  check)
    version=$2
    if ! grep -qE "^## \[${version//./\\.}\] - [0-9]{4}-[0-9]{2}-[0-9]{2}$" CHANGELOG.md; then
      echo "::error::CHANGELOG.md has no '## [$version] - YYYY-MM-DD' entry. Merge the release pull request (chore(release): v$version) first, then tag its merge commit."
      exit 1
    fi
    # A pull request merged after the release pull request was prepared: its
    # code is in this release, its entry still waits in changelog.d/.
    left="$(find changelog.d -maxdepth 1 -name '*.md' ! -name README.md -printf '%f ' 2>/dev/null || true)"
    if [ -n "$left" ]; then
      echo "::warning::This release's code includes changes whose entries are still in changelog.d/ ($left). Move them into the $version entry of CHANGELOG.md in a follow-up pull request (CONTRIBUTING 4.8)."
      echo "**Entries not collected into $version:** $left. Move them into its CHANGELOG.md entry (CONTRIBUTING 4.8)." | summary
    fi
    ;;

  retag)
    version=$2 sha_tag=$3
    mapfile -t images < <(jq -r '.[]' <<< "$IMAGES")
    [ "${#images[@]}" -gt 0 ] || { echo "::error::no images named"; exit 1; }
    # All of them must be there before the first one gets the version.
    for img in "${images[@]}"; do
      docker buildx imagetools inspect "$REGISTRY/techlearn-$img:$sha_tag" > /dev/null 2>&1 \
        || { echo "::error::$REGISTRY/techlearn-$img:$sha_tag not found. Tag a commit whose main release has finished."; exit 1; }
    done
    for img in "${images[@]}"; do
      docker buildx imagetools create -t "$REGISTRY/techlearn-$img:$version" -t "$REGISTRY/techlearn-$img:latest" \
        "$REGISTRY/techlearn-$img:$sha_tag"
    done
    ;;

  tag)
    version=$2 commit=$3
    there=$(git ls-remote origin "refs/tags/v$version" "refs/tags/v$version^{}" | tail -n 1 | cut -f 1)
    if [ "$there" = "$commit" ]; then echo "v$version is on $commit already"; exit 0; fi
    [ -z "$there" ] || { echo "::error::the tag v$version exists on another commit ($there)"; exit 1; }
    git -c user.name='github-actions[bot]' -c user.email='41898282+github-actions[bot]@users.noreply.github.com' \
      tag -a "v$version" "$commit" -m "TechLearn $version"
    git push origin "refs/tags/v$version"
    ;;

  *) sed -n '2,13p' "$0" | sed 's/^# \{0,1\}//'; exit 1 ;;
esac
