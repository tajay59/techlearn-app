# ADR-0019: Deploy to production by hand

| | |
|---|---|
| **Status** | Superseded by [ADR-0032](0032-deploy-on-merge-pulled-by-the-server.md) |
| **Implementation** | Built |
| **Date** | 2026-12-15 |
| **Deciders** | tajay59 (product owner) |
| **Requirements** | TRD OPS-5, AVL-4 |
| **Related** | [ADR-0018](0018-build-once-promote-by-tag.md), [ADR-0020](0020-shared-host-slim-profile.md). deployment.md |

## Context

The production server is shared with four other projects. A deploy that goes wrong there can disturb them, so deploys should happen when someone is watching and ready to roll back. The team is small and releases are not frequent.

## Options considered

1. **Automatic deploy** from CI over SSH after each release. Fast; needs a deploy key in GitHub with root-level reach into a shared server, and deploys happen whether anyone is watching or not.
2. **Deploy by hand**, with the exact commands printed by each release run.

## Decision

Option 2, decided by the product owner on 2026-12-15. Nothing deploys automatically. On the server, the operator sets `TECHLEARN_TAG` in `.env` to a tested `sha-` tag and runs plain `docker compose` (never with `-f`), pulling only TechLearn's own services, then `up -d --no-build --wait`. Each release run's summary shows the tag and the commands; deployment.md explains why the commands look as they do.

## Consequences

- Deploys happen when someone chooses, and CI holds no credentials for the server.
- **Mistakes are possible**: adding `-f` drops the shared-host layer, and a plain `docker compose pull` would update image tags another project also uses. The documented commands avoid both.
- Only the server's `.env` records what is deployed. The changelog (documentation index #17) is planned.
- No automated check runs against production after a deploy, beyond `--wait` and the `/healthz` check in the run book.
