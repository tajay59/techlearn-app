# TechLearn: Technical Requirements Document

| | |
|---|---|
| **Product** | TechLearn: interactive engineering tutorials ([PRD](PRD.md)) |
| **Owner** | tajay59 |
| **Document status** | Draft 3, 2026-12-15. Records the decisions of 2026-12-15; no open questions |
| **Describes** | `main` at `791b6b7` (2026-12-15) |
| **Related** | [PRD](PRD.md) · [CLAUDE.md](../CLAUDE.md) · Deployment · [EngSpec v2](../TechLearn_EngSpec_v2_final.md) §7.1, §15.3, §26 · Documentation index |

The PRD says *what* TechLearn does. This document says what it is built with, and the measurable targets each part must meet. How the parts fit together is in the TAD, and the reasons for them in its [ADRs](adr/README.md).

Every requirement has an ID (`PERF-3`, `AVL-2`, …), a target, the way it is measured, and a status. The values first proposed in this document were confirmed on 2026-12-15 (section 14).

| Status | Meaning |
|---|---|
| **Met** | Meets the target today, checked in the code or measured |
| **Partial** | Meets part of the target; the gap is stated |
| **Not met** | Known to miss the target |
| **Not measured** | Could meet it, but nothing measures it yet |
| **Planned** | The thing doesn't exist yet |

---

## 1. Decisions of 2026-12-15

| Topic | Decision | Requirements |
|---|---|---|
| Page speed | Core Web Vitals "good" for readers, on phones and computers | PERF-1, PERF-2 |
| API speed | p95 ≤ 300 ms for reads and ≤ 1 s for writes; search ≤ 500 ms; ≤ 1% server errors | PERF-3 to PERF-6 |
| Reliability | 99.5% a month; at most 24 hours of data lost (RPO); back within 4 hours (RTO) | AVL-1 to AVL-3 |
| Browsers | The build's default target (Chrome and Edge 111+, Firefox 114+, Safari 16.4+) | CMP-1 |
| Capacity | The EngSpec's design point: 500 readers at once and 10,000 tutorials | CAP-1, CAP-2 |
| Hosting | TechLearn moves to its own server, at the same provider and data centre, by 2027-03-31 and before server-built pages ship | ENV-1, CAP-4 |
| Server-built pages | A Vue render service (PRD READ-6) | Section 2.2, PERF-2 |
| Media storage | The server's disk for now; Cloudflare R2 with a CDN later | CAP-3 |
| Staging | None. The CI stack test and deploys with rollback are enough | Section 8 |
| Runtimes | Python 3.15 and Node 26, in the images and in CI | DEP-1 |
| Dependencies | A lock file for each Python service | DEP-2 |
| Monitoring | An external uptime check | OPS-1 |
| Backups | Encrypted nightly backups, pulled to the owner's NAS; 7 daily, 4 weekly, 6 monthly | AVL-2 |
| Database driver | PyMongo's async API in every service; Motor goes | DEP-7 |
| Database version | MongoDB 9, upgraded in place 7 → 8 → 9 on the current server, before the move | DEP-8 |
| Password hashing | Argon2id with 64 MiB of memory, 3 passes and 4 lanes, from the start | SEC-2, SEC-10 |
| Admin and editor sign-in | Password plus a code from an authenticator app, with recovery codes; required for every admin and editor | SEC-9 |
| UI library | PrimeVue and PrimeIcons removed; Vuetify only | DEP-4 |
| End-to-end tests | Playwright; the full suite on every pull request, and a failure blocks merging | TST-1 to TST-4 |

---

## 2. Technology stack

### 2.1 In production

**Frontend**

| Purpose | Technology | Version |
|---|---|---|
| Framework and language | Vue (`<script setup>`) with TypeScript, checked by vue-tsc in strict mode | Vue 3.5, TypeScript 5, vue-tsc 3 |
| Build | Vite, run on Node | Vite 8, Node 26 (`node:26-alpine`) |
| State and routing | Pinia; Vue Router with file-based routes (unplugin-vue-router) | Pinia 2, Vue Router 4, unplugin-vue-router 0.19 |
| UI | Vuetify (md3) and Tailwind CSS | Vuetify 4, Tailwind 4 |
| Icons | Material Symbols only, through Iconify's component; `vite-material-symbols.mts` serves them from the app's own files, never from the Iconify API | Iconify Vue 5 |
| Builder canvas | The browser's own drag and drop for the block list; vuedraggable for the rows of the table, comparison table and serial monitor panels | vuedraggable 4 |
| Content | Shiki and highlight.js (code), KaTeX (maths), Mermaid (diagrams), pdf.js through vue-pdf-embed (PDFs), GSAP (text effects) | Shiki 4, highlight.js 11, KaTeX 0.19, Mermaid 11, pdf.js 5, GSAP 3 |
| Forms | VeeValidate with Zod schemas | VeeValidate 4, Zod 4 |
| Other | axios (HTTP), VueUse | axios 1, VueUse 15 |

Live data reaches the browser over a WebSocket to tutorial-svc (`/ws/mqtt`), so the browser needs no MQTT library. Live charts are drawn by TechLearn's own components; there is no chart library.

**Backend**

| Purpose | Technology | Version |
|---|---|---|
| Runtime | Python (`python:3.15-slim` images) | 3.15 |
| Web framework | FastAPI on uvicorn; pydantic and pydantic-settings | Unpinned (DEP-2); pydantic 2 |
| Database driver | PyMongo's async client (`AsyncMongoClient`) in every service (DEP-7) | Unpinned |
| Messaging | redis-py (asyncio), aiokafka, aiomqtt, wsproto | Unpinned |
| Media | Celery (worker and beat) with FFmpeg (H.264, CRF 23, preset medium); Pillow (images resized to fit 1920 × 1920, served as WebP); python-magic (type checks by content, needs libmagic); boto3 for S3 or R2 | Unpinned |
| Security | PyJWT with cryptography (EdDSA, Ed25519; ADR-0029); argon2-cffi (Argon2id, SEC-2), with bcrypt only to check hashes stored before it; cryptography (Fernet) | Unpinned |
| E-mail | fastapi-mail over SMTP | Unpinned |
| Logging and errors | structlog: one JSON object per line on stdout, set up by the shared package (`techlearn_common.logs`) | Unpinned |

**Data, messaging and edge**

| Purpose | Technology | Image |
|---|---|---|
| Database | MongoDB, one node, database `techlearn` (DEP-8) | `mongo:9.0` |
| Cache, pub/sub, locks, rate-limit counters | Redis | `redis:7-alpine` |
| Events between services | Kafka in KRaft mode: one node, broker and controller, no ZooKeeper (ADR-0023); topics created automatically; data on the `kafka_data` volume | `confluentinc/cp-kafka:7.9.11` |
| Internal MQTT broker | Eclipse Mosquitto | `eclipse-mosquitto:2` |
| Web server | nginx: serves the app and media, proxies `/api`, `/media` and the WebSockets, gzip, hashed files cached for a year, uploads up to 600 MB | `nginx:1.27-alpine` |
| API gateway | Kong, DB-less (`kong/kong.yml`): routes by path and applies Redis-backed rate limits. It does not check tokens | `kong:3.9` |
| TLS | Terminated by the shared server's edge nginx, with Let's Encrypt certificates renewed by webroot | (host) |

**Delivery:** GitHub Actions (`ci.yml`, `release.yml`), images on GHCR tagged `sha-<commit>`, `:main` and `vX.Y.Z`, Dependabot (npm, Actions and Docker; not pip), gitleaks, ruff 0.17.7, Docker Compose 2.24 or later (for `!reset`).

The EngSpec's stack (§7.1) also named Highcharts, Paho MQTT.js, Prism.js and Tailwind 3. None of them is used.

### 2.2 Planned additions

| Addition | For | Technology | Notes |
|---|---|---|---|
| Render service | PRD READ-6, PERF-2 | Node 26 with Vue's server renderer, reusing the viewer components | Renders the home, track, series, tutorial and shop pages. HTML is cached for each published version and dropped when a tutorial is published, pushed live or unpublished; the browser then takes over the page. Blocks that need a browser (Mermaid, pdf.js, live data, simulations) render a placeholder on the server. About 200 MB of memory |
| Analytics service | PRD ADM-6, M-4; PERF-1 field data | `analytics-svc`; port 8009 is already reserved in Compose | Browsers send events in batches every 30 seconds and when the reader leaves (EngSpec §23). Events are kept for 2 years; the TTL index already exists (`user-svc/db/indexes.py`) |
| 3D viewer and map blocks | PRD BLK-2 | `@google/model-viewer` (Apache 2.0) for glTF and GLB models; Leaflet (BSD-2) for maps ([ADR-0026](adr/0026-3d-viewer-and-map-blocks.md)) | The map tile source is still open (TAD TQ-1) |
| Lock files | DEP-2 | uv: a `pyproject.toml` and `uv.lock` in each service ([ADR-0022](adr/0022-python-lock-files-with-uv.md)) | |
| Argon2id password hashing | SEC-2, SEC-10 | argon2-cffi | Replaces bcrypt in auth-svc and user-svc |
| Admin and editor MFA | SEC-9 | TOTP (RFC 6238) from `cryptography`, already a dependency; the QR code drawn in the browser by the npm package `qr` ([ADR-0031](adr/0031-second-factor-for-admins-and-editors.md)) | |
| End-to-end tests | TST-1 to TST-4 | `@playwright/test`, with Chromium, Firefox and WebKit | |

---

## 3. Performance

| ID | Requirement | Target | How it is measured | Status | PRD |
|---|---|---|---|---|---|
| PERF-1 | Published tutorials feel fast | At the 75th percentile of real visits, phones and computers counted separately: largest content shown (LCP) ≤ 2.5 s, response to input (INP) ≤ 200 ms, layout shift (CLS) ≤ 0.1 | Field data reported to the analytics service; a Lighthouse run with the mobile profile on each release, against the CI stack | Not measured | READ-1, READ-5, READ-6 |
| PERF-2 | Public pages arrive fully built | The HTML of the home, track, series, tutorial and shop pages holds the visible text, the title, a description, the canonical address and a preview image. Time to first byte ≤ 800 ms at p75 | The stack smoke test fetches each page without running JavaScript; field data for time to first byte | Planned | READ-6 |
| PERF-3 | API reads are fast | p95 ≤ 300 ms and p99 ≤ 500 ms, under the CAP-1 load | Kong latency in production; k6 `load/read.js` and `load/cap1.js` | Met on a local copy of the shared server (re-tested 2026-12-18 with the fixes of P1-25, now on `main`, report): p95 8 ms up to 40 page views a second, 9 ms under CAP-1. v0.2.1, in production, fails from 20 (PSR-1, PSR-2) |  |
| PERF-4 | API writes are fast | p95 ≤ 1 s; file uploads excluded | As PERF-3 | Met on a local copy (re-tested 2026-12-18 with the fixes of P1-25, now on `main`, report): p95 16 ms for page-tree saves, 8 ms for progress |  |
| PERF-5 | Search is fast | p95 ≤ 500 ms with 10,000 tutorials indexed | Load test against a seeded database | Met on a local copy (re-tested 2026-12-18 with the fixes of P1-25, now on `main`, report): p95 80 ms at 2 searches a second and 71 ms at 10, with an empty cache. v0.2.1 fails from 5 (PSR-3) | READ-4 |
| PERF-6 | Few server errors | ≤ 1% of requests answered with a 5xx under the CAP-1 load. Deliberate refusals (401, 429) don't count | Load test; production logs | Met on a local copy (re-tested 2026-12-18 with the fixes of P1-25, now on `main`, report): no 5xx at 40 page views a second or under CAP-1. v0.2.1: 19% at 20 page views, 29% under CAP-1 |  |
| PERF-7 | Live data is live | The latest cached value shows when the page opens; a message published to a broker reaches the browser within 2 s at p95 | A timestamped test message on a test topic, read by a WebSocket client | Met on a local copy (re-tested 2026-12-18 with the fixes of P1-25, now on `main`, report): p95 29 ms to 500 open sockets | LIVE-3 |
| PERF-8 | Videos are ready soon after upload | ≤ 2 minutes of processing per minute of 1080p video on the production server, one video at a time | Asset timestamps, from upload to ready | Not measured | MED-2 |
| PERF-9 | Images are optimised on upload | Resized to fit 1920 × 1920 and served as WebP | Code | Met | MED-1 |

## 4. Availability and recovery

| ID | Requirement | Target | How it is measured | Status |
|---|---|---|---|---|
| AVL-1 | Reading is available | ≥ 99.5% of every month (about 3.6 hours of downtime), counting planned maintenance | The uptime check (OPS-1) | Not measured: nothing monitors the site |
| AVL-2 | Little data is lost (RPO 24 hours) | Every night the server makes encrypted backups of MongoDB, uploads (`techlearn_assets`) and videos (`techlearn_videos`), and the owner's NAS, which is always on, pulls them over SSH; the server holds no credentials for the NAS. Kept: 7 daily, 4 weekly and 6 monthly. An alert fires when a night's backup hasn't arrived. The server's `.env` and secrets are backed up separately and securely | Backup job reports; restore drills (AVL-3) | Partial: nightly encrypted backups (`scripts/backup`); the read-only pull account, the PC and NAS pull scripts with their retention, and the Healthchecks.io pings are built (#49), and the owner sets them up |
| AVL-3 | Service comes back quickly (RTO 4 hours) | Back within 4 hours, on the same server or a new one, from the backups and the GHCR images. A full restore is rehearsed every 6 months | A timed restore drill | Not met |
| AVL-4 | A bad release is undone quickly | Back on the previous version tag within 15 minutes. Schema changes are additive, so the previous release still runs | Deploy records (`/var/log/techlearn-deploy.log`) | Not measured in production; rollbacks with the deploy script took 17 to 55 s on a local copy of the shared server on 2026-12-17 (deployment.md, RB-1, section 8) |
| AVL-5 | One failing part doesn't stop reading | Published tutorials still load while Kafka, mqtt-svc, notif-svc, search-svc or the Celery worker is down | The fault test (`e2e/tests/faults.spec.ts`), on the stack of the smoke test | Met on the test stack (2026-12-25) |

The Backup and Disaster Recovery Plan (documentation index #22) will say how AVL-2 and AVL-3 are met.

Risk for AVL-3: a restore uploads the backups from the owner's NAS, so its upload speed sets how fast data comes back. At 20 Mbit/s, the year-one 10 GB of video takes about 70 minutes; at 10,000 tutorials it would take far longer than 4 hours. Moving media to R2 (CAP-3) removes most of that, as long as the R2 bucket keeps old versions of files.

## 5. Capacity

| ID | Requirement | Target | How it is measured | Status |
|---|---|---|---|---|
| CAP-1 | Many readers at once | 500 readers at the same moment, each with an open WebSocket (notifications or live data), with PERF-1 to PERF-7 met | HTTP and WebSocket load test on the production server before it goes live | Partial: PERF-3 to PERF-7 met with 500 readers on a local copy of the shared server (re-tested 2026-12-18 with the fixes of P1-25, now on `main`, report). PERF-1 and PERF-2 aren't measured, and the own server is still to be tested |
| CAP-2 | A large library | 10,000 published tutorials, each with its page tree, every named, reviewed and published version and up to 50 others | Load test against a seeded database | Partial: with 10,000 tutorials on a local copy, reading, search and the home page's counts hold (re-tested 2026-12-18 with the fixes of P1-25, now on `main`, report). The 50 autosaves of each weren't seeded |
| CAP-3 | Room for media | Year one (50 tutorials, PRD M-1): about 10 GB of video and 100 MB of images. At 10,000 tutorials: about 2 TB, almost all video. Media moves to Cloudflare R2 with a CDN before it fills half of the server's free disk | Disk alert (OPS-4) | Not measured |
| CAP-4 | Stay inside the memory budget | Shared server: every container in `techlearn.slice` (`MemoryMax=1800M`), with the limits below. Own server: sized by the CAP-1 load test, starting from 4 vCPU and 8 GB with the default profile (2 uvicorn workers per service, the default in each service's Dockerfile) | `systemd-cgtop`, `docker stats` | Met on the shared server at idle (about 1.4 GB). On 2026-12-17 production used 878 MiB of RAM and all of its 1 GiB of swap (PSR-13); a local copy with 10,000 tutorials needed about 2.8 GB under load and lost MongoDB inside the 1,800 MiB ceiling (PSR-1, report). With the fixes of P1-25 the same copy stays inside the ceiling, with no kills (re-tested 2026-12-18); MongoDB touched its 512 MiB limit once after a cold restart |

Averages behind CAP-3 (EngSpec §15.3), per tutorial: images 2 MB, video 200 MB, PDFs 1 MB, database 100 KB.

Memory limits on the shared server (`docker-compose.shared-host.yml`). They add up to 3,936 MB on purpose: the 1,800 MB slice is the real cap, and the limits only stop one container taking all of it.

| Container | Limit | Container | Limit |
|---|---|---|---|
| nginx | 64 MB | settings-svc, search-svc, mqtt-svc, shop-svc | 160 MB each |
| kong | 256 MB | notif-svc | 128 MB |
| auth-svc, user-svc, tutorial-svc | 160 MB each | mongodb (cache 0.25 GB) | 512 MB |
| asset-svc | 320 MB | redis (max 64 MB, LRU) | 96 MB |
| asset-celery-worker (FFmpeg) | 512 MB | kafka | 512 MB |
| asset-celery-beat | 128 MB | | |
| mosquitto | 32 MB | | |

## 6. Compatibility and accessibility

| ID | Requirement | Target | How it is measured | Status | PRD |
|---|---|---|---|---|---|
| CMP-1 | Supported browsers | Chrome and Edge 111+, Firefox 114+, Safari and Safari on iOS 16.4+, and Samsung Internet of the same age: Vite 8's default `baseline-widely-available` target. No legacy build | `build.target` stays at the default; each browser family is checked by hand before a major release | Met (build target) | |
| CMP-2 | Phones to large screens | Reader pages work from 360 px wide upward | Lighthouse mobile run (PERF-1); manual check | Not measured | READ-5 |
| CMP-3 | Accessible | WCAG 2.1 AA on reader pages, sign-up and login, and the builder | Automated axe checks on key pages, run in the Playwright suite (TST-1), plus a manual audit | Not measured | PLT-3 |

## 7. Security

These are the settings in the code today, as requirements to keep. The Security and Threat Model (documentation index #8) will cover threats and controls in full.

| ID | Requirement | Status | PRD |
|---|---|---|---|
| SEC-1 | Access tokens are JWTs signed with Ed25519 (EdDSA) by auth-svc, the only service with the private key; the others check them with the public key named in `kid` and accept no other algorithm ([ADR-0029](adr/0029-ed25519-token-signing.md)). They are valid for 15 minutes. Each sign-in is a session record in MongoDB ([ADR-0030](adr/0030-session-records-and-short-access-tokens.md)), which ends 30 days after the sign-in or after 7 days without use. Refresh tokens travel only in an httponly, `SameSite=strict`, secure cookie and are replaced on use, atomically. For 30 seconds a replaced token is answered with its replacement (two tabs, a reload); used again later, it ends the session. Signing out ends the session; a password reset, a role change, a deactivation and "Sign out everywhere" end all of the person's sessions | Met | ACC-3 |
| SEC-2 | Passwords are hashed with Argon2id: 64 MiB of memory, 3 passes and 4 lanes (RFC 9106's second recommended profile), wherever a password is set: sign-up, password reset, and accounts an admin creates in user-svc. An existing bcrypt hash is checked once and replaced with an Argon2id hash at the user's next successful login. The dummy hash that evens out login timing for unknown e-mail addresses is Argon2id too. Ten failed logins lock the account; the count expires after 15 minutes. Sign-up and password-reset codes expire after 15 minutes | Met: Argon2id in auth-svc, user-svc and `scripts/seed-admin.py` (`utils/passwords.py`); a bcrypt hash is replaced at its owner's next sign-in, and accounts whose owners don't sign in keep theirs. `PASSWORD_HASH=bcrypt` keeps writing bcrypt, for a deploy that must be able to go back. The lockout and code expiry are met | ACC-1, ACC-4, ACC-5 |
| SEC-3 | Kong limits requests from each client per minute: login 10, start of sign-up 5, forgotten password 5, code check 10, password reset 10, tutorial reads 60, page-tree saves 30, shop reads 120, shop changes 30 | Met | ACC-5 |
| SEC-4 | Uploads are checked by their content, not their name: JPEG, PNG, GIF, WebP, MP4, QuickTime, AVI, Matroska, WebM and PDF only. Videos are at most the size the admin sets; pictures at most 20 MB, PDFs 50 MB; nginx refuses uploads over 600 MB | Met | MED-3 |
| SEC-5 | Broker passwords are encrypted with Fernet (`FERNET_KEY`) and never returned by the API | Met | LIVE-1 |
| SEC-6 | All public traffic uses HTTPS, and certificates renew without stopping any site | Met | |
| SEC-7 | Embedded content is isolated: simulation and HTML-embed frames never get both `allow-scripts` and `allow-same-origin`, and authors can't switch the sandbox off | Not met | PLT-2 |
| SEC-8 | Secrets live only in the server's `.env`, never in git; gitleaks scans every pull request | Partial: `seed_tutorials.py` has had no default database address since 0.4.0, but the old default password stays in the git history until it is changed | |
| SEC-9 | Admins and editors sign in with their password and a 6-digit code from an authenticator app (TOTP, RFC 6238, 30-second codes; a code can't be used twice). Others may turn it on. An admin or editor without a second factor sets it up at their next sign-in by scanning a QR code, and receives 10 one-time recovery codes, stored hashed. No token and no session is issued until the second step succeeds. TOTP secrets are encrypted at rest with Fernet, under a key only auth-svc holds. Wrong codes count toward the lockout in SEC-2. If someone loses both the app and the recovery codes, an admin resets the second factor; an admin can't reset their own, every reset is in the audit log, and the person sets it up again at the next sign-in. So keep at least two admin accounts; for the last admin there is a command on the server ([ADR-0031](adr/0031-second-factor-for-admins-and-editors.md)) | Partial: everything is built except the audit log (Data Schema D-3); until it exists, resets are in the service log with who did them | ACC-10 |
| SEC-10 | Password hashing stays inside the memory limits. At most 2 Argon2id hashes run at once in each auth-svc and user-svc process; further logins wait their turn rather than fail. On the shared server, the memory limits of auth-svc and user-svc go from 160 MB to 320 MB | Partial: both are built (a semaphore of 2 in `utils/passwords.py`, 320 MB in `docker-compose.shared-host.yml`); the load test of sign-in hasn't run | |
| SEC-11 | A container has only the rights it needs: a root file system it can't write to, no Linux capabilities except those `docker-compose.yml` names (nginx to open port 80 and start its workers, asset-svc to give the media volumes to its own user before it starts), and no way to gain new ones. Files that pass through, such as a large upload, go to a volume, not to memory | Met (`docker-compose.yml`; the stack smoke test checks every container) | |
| SEC-12 | Each service signs in to MongoDB, Redis and Kafka as its own user: in MongoDB with rights on the TechLearn database only, in Redis with the keys and commands it needs ([ADR-0033](adr/0033-a-user-for-each-service-on-redis-and-kafka.md)) | Met (`mongo/init/`, `redis/*.users`, `kafka/start.sh`) | |

## 8. Environments

| Environment | Where | What runs | Notes |
|---|---|---|---|
| Development | A Windows PC with Docker Desktop | The backend in Docker (`docker-compose.yml`), built from source; Vite on `:5173`, proxying to Kong on `:8000` | `.gitattributes` forces LF line endings |
| CI | GitHub-hosted Ubuntu runners | ruff, the smoke test of each service, vue-tsc and a Vite build, gitleaks, and (from TST-3) the Playwright suite against the whole stack; on `main`, the image build and the stack smoke test on the exact release images | CI reads the Python and Node versions from the Dockerfiles (since PR #14) |
| Production, now | A VPS shared with other projects | Three Compose layers chosen by `COMPOSE_FILE` in the server's `.env`; TechLearn's nginx behind the server's edge proxy | The server fetches a release that may deploy by itself; the others by hand (ADR-0032): deployment.md |
| Production, from 2027-03-31 at the latest | TechLearn's own VPS, at the same provider and data centre as the shared server | The production layer, without the shared-host layer; TechLearn terminates its own TLS | ENV-1 |
| Staging | None (decision of 2026-12-15) | | Releases are tried by the CI stack test. Load tests run against a local stack, or against the new server before it goes live |

| ID | Requirement | Status |
|---|---|---|
| ENV-1 | TechLearn runs on its own server, at the same provider and data centre, by 2027-03-31 and before the render service ships. The server is sized by the CAP-1 load test, and a restore drill (AVL-3) is done on it before it goes live | Planned |
| ENV-2 | Development, CI and production run the same images; production runs only images that passed the stack smoke test | Met |

## 9. Integrations

| Integration | Used for | Requirement | Status |
|---|---|---|---|
| SMTP server | Account e-mails, sent by notif-svc (PRD NTF-7); every send is logged in `email_logs` | Encrypted connection; credentials only in `.env` | Live |
| External MQTT brokers | Live-data blocks; mqtt-svc subscribes on every active broker to the topics tutorials use, and those authors have open (SD-2) | Passwords per SEC-5; the connection is tested before it is saved (PRD LIVE-1); only brokers at public internet addresses are accepted and connected to, from #50 (development can allow private ones with `MQTT_ALLOW_PRIVATE_BROKERS`) | Live |
| Cloudflare R2 (S3-compatible) | Uploads and videos, when `STORAGE_BACKEND=s3`; `scripts/verify_r2.py` checks the setup | Adopted when CAP-3's limit is reached, with a CDN in front | Supported, off |
| YouTube and Vimeo | Video embeds (PRD MED-4) | | Live |
| Simulation sites | Simulation blocks embed pages from other sites, only from the sites an admin allows (Security SD-7; built in #53, not merged) | SEC-7 | Live, not isolated |
| GHCR | Release images | The server pulls with a read-only token | Live |
| Let's Encrypt | Certificates | Webroot renewal. Never `--standalone`, which stops the web server | Live |
| Uptime monitor | OPS-1 | Checks from outside the server | Planned |
| The owner's NAS | Nightly backups (AVL-2) | Always on; pulls over SSH | Planned |

## 10. Operations

| ID | Requirement | Status |
|---|---|---|
| OPS-1 | An external service checks the home page, a published tutorial and `GET /api/v1/health` every minute, and alerts the owner after two failed checks in a row. Its record is the measure for AVL-1 | Planned |
| OPS-2 | Errors from the browser and from every service go to one error tracker | Dropped on 2026-12-22 (TQ-1). Errors are in the containers' logs |
| OPS-3 | Container logs rotate at 10 MB, keeping 5 files per container, so logs can't fill the disk | Met (`docker-compose.prod.yml`) |
| OPS-4 | An alert when the server's disk is 80% full | Partial: `techlearn-diskcheck.timer` pings Healthchecks.io hourly, and reports a failure above 80% (#49); the owner installs it |
| OPS-5 | Every merge to `main` builds the images once, smoke-tests those images and promotes them to `:main`. Merging a release pull request tags it, and the server deploys it by itself when its changelog entry says it may, else a person does ([ADR-0032](adr/0032-deploy-on-merge-pulled-by-the-server.md)) | Built; automatic deploys are switched off |

## 11. Build and dependencies

| ID | Requirement | Status |
|---|---|---|
| DEP-1 | Every image and CI use Python 3.15 and Node 26. CI reads the versions from the Dockerfiles, so they can't drift apart | Met (PR #14, 2026-12-15) |
| DEP-2 | Each Python service has a lock file with the exact version of every package, including the packages they depend on. Images install from it, and Dependabot proposes updates as pull requests (the pip ecosystem is added to its configuration) | Planned |
| DEP-3 | Frontend packages are locked in `package-lock.json` and installed with `npm ci`. `legacy-peer-deps` stays until `@vee-validate/zod` accepts Zod 4 | Met |
| DEP-4 | PrimeVue, its themes package and PrimeIcons are removed. Toasts, the confirm dialog and the admin form inputs move to Vuetify, and icons to Material Symbols. | Built (P2-2, P2-3) |
| DEP-5 | Pull requests must pass ruff (rules E9, F and ASYNC), the smoke test of each service and its own tests, vue-tsc in strict mode, the frontend's unit tests, the Vite build and gitleaks | Met |
| DEP-6 | Kafka runs without ZooKeeper (KRaft mode) before its next major upgrade: Apache Kafka 4.0 removed ZooKeeper support. This also frees ZooKeeper's memory | Met: KRaft, one node, in every environment (`docker-compose.yml`); ZooKeeper and its 256 MB on the shared server are gone |
| DEP-7 | Every service talks to MongoDB through PyMongo's async API (`AsyncMongoClient`) with explicit timeouts. Motor is removed from mqtt-svc; MongoDB has deprecated it in favour of PyMongo's async API | Met |
| DEP-8 | Production, CI and development run MongoDB 9.0 (the `mongo:9.0` image). The production database is upgraded in place, one major version at a time: 7.0 → 8.0 → 9.0. Before each step a full backup is taken and its restore checked; after each step the app is checked, and the feature compatibility version is raised before the next step. The PyMongo version in use must support MongoDB 9.0. Developers upgrade their local databases the same way, or start from an empty one | Partial: built (`mongo:9.0`, after the 8.0 step; `deploy.sh` refuses a skipped step, or a feature compatibility version not yet raised); production is upgraded by the owner, one step per release |

Risk for DEP-8: nothing is backed up today (AVL-2), so the first step of the upgrade needs a backup made by hand.

Risk for DEP-1: Python 3.15 came out in October 2026, and some libraries may publish 3.15 builds late. A library that doesn't support 3.15 holds back its own updates until it does.

## 12. Testing

Today the tests of the whole application are the smoke test of each service (the app loads, its routes are sound) and the stack smoke test (HTTP checks against the release images). The tools for unit and API tests, and the first of them, exist since 2026-12-21, and the first end-to-end tests, journeys J-1 to J-7 of the Test Strategy, since 2026-12-22. The [Test Strategy](TEST_STRATEGY.md) covers unit and API tests; this section sets the end-to-end requirements.

| ID | Requirement | Status |
|---|---|---|
| TST-1 | A Playwright suite covers every user journey in the PRD that is live: reading without an account; sign-up with the e-mail code, sign-in and password reset; admin sign-in with MFA; building and saving a tutorial with every block type; versions and restore; editing locks; review from draft to published, and push-live; notifications; search; progress and quizzes; live data; uploads; series; the shop; admin settings. Each new PRD requirement gets its journey when it goes live | Partial: journeys J-1 to J-14 (2026-12-24); the others are roadmap P3-7 |
| TST-2 | Every test runs in Chromium, Firefox and WebKit, the engines behind the browsers in CMP-1, and reader journeys also run on a phone-sized screen | Met: Chromium on pull requests, all three before a release is promoted (Test Strategy TD-7) |
| TST-3 | The full suite runs on every pull request, against the whole stack built from that pull request, and a failure blocks merging | Met: in Chromium (Test Strategy TD-7) |
| TST-4 | Tests are repeatable. Each run starts from an empty database loaded with known test data, including an admin with a known authenticator secret (SEC-9) and a test MQTT broker, and no test depends on another having run first. On a failure, the trace, screenshots and video are kept for 14 days. A failed test is retried at most twice in CI, and a test that passes only on a retry is reported as flaky | Met |

## 13. Constraints

- **The shared server, until ENV-1.** TechLearn must stay inside its memory slice and use no port but its own. Run plain `docker compose` with no `-f`, and never a plain `docker compose pull`, because some image tags are shared with other projects. Deploys use `scripts/deploy/deploy.sh`, which pulls only TechLearn's images and upstream images pinned by digest (deployment.md, RB-1, RB-3). After DEP-8, TechLearn uses `mongo:9.0` and only the Redis and Kong tags are shared.
- **One MongoDB node.** There is no automatic failover. This is one reason the availability target is 99.5%.
- **A shared Python package.** The token check, the MongoDB connection, the Kafka producer and consumer, logging, the security headers and the health endpoint are in `libs/techlearn-common` (ADR-0028).
- **Edited on Windows, run on Linux.** Line endings are forced to LF, because scripts and configs are mounted into Linux containers.

## 14. Questions

There are no open technical questions. The product owner answered these on 2026-12-15:

| Question | Answer | Requirements |
|---|---|---|
| TQ-1: Which error tracker? | None. Hosted Sentry was chosen on 2026-12-15 and built, but never switched on; the product owner dropped it on 2026-12-22 | OPS-2 |
| TQ-2: Where do backups go, and for how long? | Pulled every night to the owner's own NAS, which is always on; kept 7 daily, 4 weekly and 6 monthly | AVL-2 |
| TQ-3: Where and when does the own server come? | At the same provider and data centre as the shared server, by 2027-03-31 | ENV-1 |
| TQ-4: Are the proposed values right? | Yes, all of them: PERF-8, AVL-3, AVL-4, AVL-5, CAP-3, OPS-1, OPS-4, SEC-9 (another admin resets a lost second factor), SEC-10 and TST-4 | |

## 15. Traceability to the PRD

| PRD | TRD |
|---|---|
| READ-1, READ-5 | PERF-1, CMP-1, CMP-2 |
| READ-4 | PERF-5 |
| READ-6 | PERF-2, render service (section 2.2) |
| LIVE-1 | SEC-5 |
| LIVE-3 | PERF-7 |
| MED-1, MED-2, MED-3 | PERF-9, PERF-8, SEC-4 |
| ADM-6, M-4 | Analytics service (section 2.2), PERF-1 |
| ACC-1, ACC-3, ACC-4, ACC-5 | SEC-1 to SEC-3, SEC-10 |
| ACC-10 | SEC-9 |
| BLD-7, BLD-8 | CAP-2 |
| BLK-2 | 3D viewer and map blocks (section 2.2) |
| PLT-2 | SEC-7 |
| PLT-3 | CMP-3 |
| PLT-4 | Section 9 |
| Every live user journey | TST-1 |
