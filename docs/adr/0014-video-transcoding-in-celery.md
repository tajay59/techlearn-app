# ADR-0014: Transcode video in a Celery worker

| | |
|---|---|
| **Status** | Accepted |
| **Implementation** | Built |
| **Date** | Decided during the build, before 2026-12-15; recorded 2026-12-15 |
| **Deciders** | tajay59 |
| **Requirements** | PRD MED-1, MED-2, NTF-6; TRD PERF-8, PERF-9 |
| **Related** | Replaces EngSpec §8.3 (thread pool in the API process). [ADR-0015](0015-pluggable-file-storage.md), [ADR-0027](0027-separate-durable-and-cache-redis.md). `services/asset-svc/celery_app.py`, `workers/`. TAD section 10.5 |

## Context

Uploaded videos are converted for web playback with FFmpeg. A conversion can take minutes and use a lot of CPU and memory. The EngSpec ran FFmpeg in a thread pool inside the API process, where it competes with requests, and where a restart loses every job in progress.

## Options considered

1. **A thread pool in the API process** (EngSpec). No extra parts; jobs are lost on restart, and transcoding slows the API.
2. **A Celery worker** with Redis as the queue. Jobs survive restarts and run in their own container with their own memory limit.
3. **A worker fed by Kafka.** Reuses the event bus; retries and scheduling would have to be written by hand.

## Decision

Option 2, as built:

- `asset-svc` checks the upload's type by its content, saves the original and puts a `transcode_video` job on the Celery queue. Redis is the queue and the result store.
- The worker runs from the same image (`celery -A celery_app worker`), 4 jobs at a time by default and 1 on the shared server. It runs FFmpeg (H.264, CRF 23, preset `medium`, AAC audio, `faststart`), takes a thumbnail, registers the files with the storage backend ([ADR-0015](0015-pluggable-file-storage.md)), and updates the asset.
- Progress goes to the Redis channel `asset:{id}:progress`. The result goes to Kafka as `asset.ready` or `asset.failed`, which `tutorial-svc` turns into a notification (PRD NTF-6).
- Jobs are acknowledged only when finished (`acks_late`), returned to the queue if the worker dies, and retried 3 times with back-off.
- Celery beat runs two scheduled jobs: delete assets that have been in the trash for 7 days (daily at 03:00), and re-queue videos still waiting after 15 minutes (every 15 minutes).
- Images (resize to fit 1920 × 1920, WebP) and PDF thumbnails stay in the API process, in a pool of two threads.

## Consequences

- The API stays responsive during transcoding, and jobs survive restarts.
- On the shared server one video is transcoded at a time, inside 512 MB; others wait. TRD PERF-8 (2 minutes per minute of 1080p video) is not measured yet.
- **The queue lives in Redis with `allkeys-lru`**, so a queued job can be evicted under memory pressure. The 15-minute re-queue job recovers it ([ADR-0027](0027-separate-durable-and-cache-redis.md)).
- The SPA polls `GET /assets/{id}/status`. A server-sent events stream (`/assets/{id}/events`) exists but the SPA doesn't use it.
- The worker uses the synchronous PyMongo client, and opens a new Kafka producer for each result event. Fine at this volume.
