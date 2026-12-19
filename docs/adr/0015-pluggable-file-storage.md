# ADR-0015: Pluggable file storage: local volumes now, Cloudflare R2 later

| | |
|---|---|
| **Status** | Accepted |
| **Implementation** | Built. The S3-compatible backend exists and is switched off |
| **Date** | Storage interface: before 2026-12-15. "Local disk now, R2 with a CDN later": 2026-12-15 (TRD CAP-3). Recorded 2026-12-15 |
| **Deciders** | tajay59 |
| **Requirements** | PRD MED-1 to MED-6, PLT-4; TRD CAP-3, AVL-2 |
| **Related** | EngSpec §15. [ADR-0014](0014-video-transcoding-in-celery.md). `services/asset-svc/storage/`, `scripts/verify_r2.py` |

## Context

Uploads are images, videos and PDFs. Year one needs about 10 GB, almost all video; 10,000 tutorials would need about 2 TB (TRD CAP-3). TechLearn is self-hosted, with cloud storage and a CDN as optional extras (PRD PLT-4).

## Options considered

1. **The server's disk only.** Simple and free; limited by disk size, and every byte is served through the server.
2. **Object storage only** (S3 or R2). Scales and can sit behind a CDN; a running cost and an outside dependency from day one.
3. **An interface with both behind it**, chosen by configuration.

## Decision

Option 3, as built:

- `asset-svc` writes and reads files through a `StorageBackend` interface. `STORAGE_BACKEND=local` (the default) uses the Docker volumes `techlearn_assets` and `techlearn_videos`; `STORAGE_BACKEND=s3` uses an S3-compatible bucket such as Cloudflare R2.
- Every asset has a UUID. Readers fetch it from `/media/{id}`, served by `asset-svc` through nginx and Kong without authentication, with long-lived immutable cache headers. When `CDN_BASE_URL` is set, asset URLs point at the CDN instead.
- An upload identical to a stored file (same SHA-256) becomes a new asset record that shares the stored file; a reference count decides when the file can be deleted.
- One quota covers all uploads (`STORAGE_QUOTA_GB`, default 100).
- Decision of 2026-12-15: the server's disk for now; move to R2 with a CDN before media fills half of the server's free disk (TRD CAP-3).

## Consequences

- Moving to R2 is configuration plus copying the files; `scripts/verify_r2.py` checks the result.
- **Media is public to anyone with the URL**, including media used only in unpublished tutorials. UUIDs can't be guessed, but a leaked URL stays valid.
- With local storage, every image and video passes through nginx, Kong and a Python process. If that becomes a bottleneck, nginx can serve files from the volume directly (`X-Accel-Redirect`) or the CDN can take over.
- Backups must include both volumes (TRD AVL-2). With R2, the bucket must keep old versions of files for the restore plan to work.
- The quota is global: one account can use all of it (TAD RISK-27).
