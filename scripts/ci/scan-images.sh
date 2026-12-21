#!/usr/bin/env bash
# Scans TechLearn's images with Trivy and fails on a High or Critical
# vulnerability that has a fix (Security SC-9). Run after the images exist:
# CI builds them (stack-smoke-test.sh build), the release pulls them.
#
#   IMAGE_REGISTRY=local TECHLEARN_TAG=smoke scripts/ci/scan-images.sh
#
# .trivyignore lists the findings that don't apply, each with its reason.
set -euo pipefail
cd "$(dirname "$0")/../.."

IMAGE_REGISTRY="${IMAGE_REGISTRY:-local}"
TECHLEARN_TAG="${TECHLEARN_TAG:-smoke}"
TRIVY_IMAGE="${TRIVY_IMAGE:-aquasec/trivy:0.77.0@sha256:6c905f47039ccead7e05e9c452b9a880e02d5a410d7eb6b70fa71fd9f7f54a36}"

mapfile -t images < <(docker image ls --format '{{.Repository}}:{{.Tag}}' \
  | grep -E "^${IMAGE_REGISTRY}/techlearn-[a-z-]+:${TECHLEARN_TAG}\$" | sort -u)
(( ${#images[@]} )) || { echo "no ${IMAGE_REGISTRY}/techlearn-*:${TECHLEARN_TAG} images here" >&2; exit 1; }

failed=()
for image in "${images[@]}"; do
  echo "::group::Trivy: $image"
  if ! docker run --rm -v /var/run/docker.sock:/var/run/docker.sock -v trivy-cache:/root/.cache \
      -v "$PWD/.trivyignore:/.trivyignore:ro" "$TRIVY_IMAGE" image --quiet --scanners vuln \
      --severity HIGH,CRITICAL --ignore-unfixed --ignorefile /.trivyignore --exit-code 1 "$image"; then
    failed+=("$image")
  fi
  echo "::endgroup::"
done

if (( ${#failed[@]} )); then
  echo "High or Critical vulnerabilities with a fix in: ${failed[*]}" >&2
  echo "Rebuild on a newer base image, or update the package (the tables above)." >&2
  exit 1
fi
echo "No High or Critical vulnerability with a fix in ${#images[@]} images."
