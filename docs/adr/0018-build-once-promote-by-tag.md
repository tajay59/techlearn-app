# ADR-0018: Build images once, smoke-test them, promote by tag

| | |
|---|---|
| **Status** | Accepted |
| **Implementation** | Built |
| **Date** | 2026-12-15 |
| **Deciders** | tajay59 |
| **Requirements** | TRD ENV-2, OPS-5, AVL-4 |
| **Related** | [ADR-0019](0019-manual-deploys.md), [ADR-0022](0022-python-lock-files-with-uv.md). `.github/workflows/release.yml`, `scripts/ci/stack-smoke-test.sh`, deployment.md |

## Context

What runs in production should be exactly what was tested, and going back should be quick and certain. Python dependencies are not pinned yet, so two builds of the same commit can differ.

## Options considered

1. **Build on the server** from the checked-out commit. Nothing to publish; what runs was never tested, and two builds can differ.
2. **Build in CI on every deploy.** Tested, but each deploy is a new build.
3. **Build once per commit, test that exact image, and promote it by re-tagging.**

## Decision

Option 3, as built in `release.yml`:

- On every merge to `main`: run the CI checks; build each of the 10 images once and push it to GHCR as `ghcr.io/<owner>/techlearn-<name>:sha-<commit>`; pull exactly those images and run the stack smoke test against them; then re-tag them `:main`.
- On a tag `vX.Y.Z`: re-tag the already-tested `sha-` images as `:X.Y.Z` and `:latest`, with no rebuild.
- Production pins `TECHLEARN_TAG` to a `sha-` tag. Rolling back means setting the previous tag and pulling again.

## Consequences

- Production runs only images that passed the stack smoke test (TRD ENV-2), and a rollback restores exactly what ran before (AVL-4), provided database changes stay additive.
- Images are immutable even though their Python dependencies aren't pinned; a rebuild of the same commit may still differ ([ADR-0022](0022-python-lock-files-with-uv.md) fixes that).
- The smoke test checks health and routing in general, not every Kong route; `/api/v1/tracks` passed it while broken (TAD RISK-1).
- Upstream images (`mongo:7`, `redis:7-alpine`, `kong:3.9`, Kafka, ZooKeeper, Mosquitto) are referenced by tag, not by digest, so they can change under a fixed TechLearn tag.
