# TechLearn

TechLearn is a self-hosted platform for writing, reviewing and publishing interactive engineering tutorials. Authors build pages in a drag-and-drop builder, with live MQTT telemetry blocks, quizzes, simulations and media. Editors review them through a publishing workflow, and readers learn from them, with or without an account.

- **Production:** <https://tutorials.yanacreations.com> (since 2026-12-15)
- **Stack:** a Vue 3 single-page app and nine FastAPI services behind Kong, on MongoDB, Redis, Kafka and Mosquitto, all in Docker Compose
- **Licence:** proprietary, all rights reserved

This README gets you from a fresh checkout to a running stack. The rules for changing the code are in [docs/CONTRIBUTING.md](docs/CONTRIBUTING.md), and everything else is listed in docs/DOCUMENTATION_INDEX.md.

## Contents

- [How it fits together](#how-it-fits-together)
- [Prerequisites](#prerequisites)
- [Quick start](#quick-start)
- [Environment variables](#environment-variables)
- [E-mail on a local stack](#e-mail-on-a-local-stack)
- [Ports](#ports)
- [Everyday commands](#everyday-commands)
- [Checks](#checks)
- [Building and deploying](#building-and-deploying)
- [Troubleshooting](#troubleshooting)
- [Documentation](#documentation)
- [Licence](#licence)

## How it fits together

```
browser ─► nginx :80 ─┬─ /            the web app (frontend/dist)
                      ├─ /api/, /media/ ─► Kong :8000 ─► a service, by path prefix
                      ├─ /ws/mqtt, /ws/notifications ─► tutorial-svc
                      └─ /ws/mqtt-broker/ ─► Mosquitto :9001
```

In development you open the Vite dev server on port 5173 instead. It sends `/api`, `/media` and `/ws/` to Kong on port 8000.

| Folder | What it is | README |
|---|---|---|
| `frontend/` | The Vue 3 web app: reader, builder, admin | [frontend/README.md](frontend/README.md) |
| `services/auth-svc/` | Sign-in, tokens, sign-up and password reset | [README](services/auth-svc/README.md) |
| `services/user-svc/` | Users, roles, invitations, editor preferences | [README](services/user-svc/README.md) |
| `services/tutorial-svc/` | Tutorials, page trees, versions, locks, publishing, progress, notifications, WebSockets | [README](services/tutorial-svc/README.md) |
| `services/asset-svc/` | Uploads, images, video transcoding (Celery), `/media/` | [README](services/asset-svc/README.md) |
| `services/settings-svc/` | Platform settings, theme, banners, font pairings | [README](services/settings-svc/README.md) |
| `services/search-svc/` | Full-text search over published tutorials | [README](services/search-svc/README.md) |
| `services/mqtt-svc/` | External MQTT brokers and the live-data subscriber | [README](services/mqtt-svc/README.md) |
| `services/notif-svc/` | Account e-mails over SMTP | [README](services/notif-svc/README.md) |
| `services/shop-svc/` | The hardware catalogue | [README](services/shop-svc/README.md) |
| `kong/`, `nginx/`, `mongo/`, `mosquitto/` | Gateway, front door, database init, development broker | |
| `scripts/`, `tests/`, `docs/` | Tools and CI scripts, shared tests, documentation | |

The full layout is in [docs/CONTRIBUTING.md](docs/CONTRIBUTING.md#3-repository-layout), and the architecture in the TAD.

## Prerequisites

| Tool | Version | Needed for |
|---|---|---|
| Docker Desktop (or Docker Engine with the Compose plugin) | Compose v2 | Running the stack. Give Docker at least 4 GB of memory; the stack runs 19 containers |
| Git | Any recent | The repository. On Windows, use Git Bash for the shell commands below |
| Node.js and npm | Node 26 (as in `frontend/Dockerfile`) | The Vite dev server and the frontend checks |
| uv | Any recent | The Python checks. `uv` installs Python 3.15, the version the services run, by itself |
| OpenSSL | Any (Git Bash includes it) | Making the secrets in `.env` |

The services can't run on your machine outside Docker. Kong routes to container names (`http://auth-svc:8001`), so the backend always runs in Compose.

## Quick start

1. **Clone the repository and make your `.env`.**

   ```sh
   git clone <repository URL> techlearn && cd techlearn
   cp .env.example .env
   ```

2. **Fill in the secrets in `.env`.** Generate each value and paste it in:

   ```sh
   scripts/ops/gen-token-keys.sh .env       # TOKEN_SIGNING_KEY and TOKEN_PUBLIC_KEYS, written into .env
   scripts/ops/gen-mfa-key.sh .env          # MFA_ENCRYPTION_KEY, for two-step sign-in
   scripts/ops/gen-service-passwords.sh .env   # REDIS_PASSWORD_* and KAFKA_PASSWORD_*, one for each service
   openssl rand -base64 32 | tr '+/' '-_'   # FERNET_KEY (mqtt-svc won't start with the placeholder)
   openssl rand -hex 24                     # MONGO_ROOT_PASSWORD, also inside MONGO_URI
   openssl rand -hex 24                     # each of the nine MONGO_PASSWORD_*_SVC, one value each
   ```

   For e-mail, see [E-mail on a local stack](#e-mail-on-a-local-stack). Everything else in `.env.example` works as it is for development.

3. **Start the stack.** The first build takes several minutes.

   ```sh
   docker compose up -d --build
   docker compose ps          # the services show "(healthy)" once they are up; Kafka takes the longest
   ```

4. **Start the web app.**

   ```sh
   cd frontend
   npm ci
   npm run dev                # http://localhost:5173
   ```

5. **Create the first admin.** The script runs in the auth-svc container, which already has its dependencies and can reach MongoDB. It asks for a username, full name, e-mail address and password.

   ```sh
   # from the repository root; in Git Bash, keep MSYS_NO_PATHCONV=1 so the paths aren't rewritten
   MSYS_NO_PATHCONV=1 docker compose run --rm --no-deps \
     -v ./scripts/seed-admin.py:/seed-admin.py:ro auth-svc python /seed-admin.py
   ```

   In PowerShell, run the same command without `MSYS_NO_PATHCONV=1` and with a backtick (`` ` ``) instead of `\` at the line end.

6. **Sign in** at <http://localhost:5173/login> with that e-mail address and password. As an admin you can invite authors and editors from the Users page; invitations need e-mail (next section).

## Environment variables

`.env.example` lists every variable, with comments. Compose hands each container only the variables it needs. These are the names, by group:

| Group | Variables | Change for development? |
|---|---|---|
| Images (production layer only) | `IMAGE_REGISTRY`, `TECHLEARN_TAG` | No |
| MongoDB | `MONGO_ROOT_USERNAME`, `MONGO_ROOT_PASSWORD`, `MONGO_URI`, `MONGO_DB_NAME`, `MONGO_PASSWORD_AUTH_SVC`, `MONGO_PASSWORD_USER_SVC`, `MONGO_PASSWORD_TUTORIAL_SVC`, `MONGO_PASSWORD_ASSET_SVC`, `MONGO_PASSWORD_SETTINGS_SVC`, `MONGO_PASSWORD_SEARCH_SVC`, `MONGO_PASSWORD_MQTT_SVC`, `MONGO_PASSWORD_NOTIF_SVC`, `MONGO_PASSWORD_SHOP_SVC` | Yes: the passwords |
| Redis | `REDIS_PASSWORD_ADMIN` and one for each user: `REDIS_PASSWORD_AUTH_SVC`, `…_TUTORIAL_SVC`, `…_ASSET_SVC`, `…_ASSET_CELERY`, `…_SETTINGS_SVC`, `…_MQTT_SVC`, `…_SHOP_SVC`, `…_KONG` ([ADR-0033](docs/adr/0033-a-user-for-each-service-on-redis-and-kafka.md)) | Yes, all: `scripts/ops/gen-service-passwords.sh .env` |
| Kafka | `KAFKA_PASSWORD_AUTH_SVC`, `…_USER_SVC`, `…_TUTORIAL_SVC`, `…_ASSET_SVC`, `…_SETTINGS_SVC`, `…_SEARCH_SVC`, `…_NOTIF_SVC` ([ADR-0033](docs/adr/0033-a-user-for-each-service-on-redis-and-kafka.md)) | Yes, all: the same script |
| Tokens and encryption | `TOKEN_SIGNING_KEY` and `TOKEN_PUBLIC_KEYS` (a key pair, [ADR-0029](docs/adr/0029-ed25519-token-signing.md)), `REFRESH_TOKEN_EXPIRE_DAYS`, `FERNET_KEY`, `MFA_ENCRYPTION_KEY` (authenticator-app secrets, auth-svc only, [ADR-0031](docs/adr/0031-second-factor-for-admins-and-editors.md)) | Yes: the key pair, `FERNET_KEY`, `MFA_ENCRYPTION_KEY` |
| E-mail | `MAIL_SERVER`, `MAIL_PORT`, `MAIL_USERNAME`, `MAIL_PASSWORD`, `MAIL_FROM`, `MAIL_FROM_NAME`, `PUBLIC_BASE_URL` | Yes, to receive e-mails |
| WebSockets | `WS_ALLOWED_ORIGINS` | No |
| Uploads and invitations | `STORAGE_QUOTA_GB`, `STORAGE_QUOTA_PER_USER_GB`, `INVITE_VALID_DAYS` | No |
| Platform defaults (seeded on first start) | `SITE_NAME`, `SITE_DESCRIPTION`, `VIDEO_MAX_UPLOAD_MB`, `OPEN_REGISTRATION` | No |

`.env` never goes into git, and real secrets never go into `.env.example` ([CONTRIBUTING, section 10](docs/CONTRIBUTING.md#10-secrets)).

## E-mail on a local stack

Sign-up, invitations and password reset all depend on an e-mailed code or link. notif-svc sends mail through a real SMTP server and always uses STARTTLS, a username and password, and a checked certificate. **So to try those flows locally, put a real SMTP account in `.env`:**

```sh
MAIL_SERVER=smtp.example.com     # your provider's SMTP host
MAIL_PORT=587                    # STARTTLS
MAIL_USERNAME=you@example.com
MAIL_PASSWORD=<an app password>  # most providers need an app password, not your normal one
MAIL_FROM=you@example.com        # many providers only allow your own address here
PUBLIC_BASE_URL=http://localhost:5173
```

These e-mails really go out, so use only addresses you control. Without an SMTP account, the stack still runs, and the admin you create with `seed-admin.py` can sign in. E-mails then fail; notif-svc records each failure in `email_logs` and its log.

## Ports

| Port on your machine | What | Notes |
|---|---|---|
| 5173 | Vite dev server | Use this one while developing |
| 80 | nginx | Serves `frontend/dist`, which is empty until you run `npm run build` |
| 8000 | Kong (the API) | What Vite talks to |
| 27017 | MongoDB | For tools such as MongoDB Compass; sign in with the root user from `.env` |
| 6379 | Redis (the durable instance) | |

These ports listen on `127.0.0.1`, so only your own computer reaches them. To open the site to a phone on the same network, set `DEV_BIND=0.0.0.0` in `.env` and run `docker compose up -d` again; MongoDB and Redis are then open to the network too, so do it only on a network you trust.

The services themselves (8001 to 8010), the cache Redis, Kafka and Mosquitto have no ports on your machine; they are reached inside the Docker network.

## Everyday commands

```sh
docker compose up -d --build tutorial-svc      # rebuild and restart one service after changing it
docker compose logs -f tutorial-svc            # follow one service's log
docker compose logs --no-log-prefix auth-svc | jq -R 'fromjson? | select(.level != "info")'   # only warnings and errors
docker compose ps                              # what is running
docker compose down                            # stop everything; data is kept in volumes
docker compose down -v                         # stop and DELETE all local data (database, uploads)
```

The services log one JSON object per line: `timestamp`, `level`, `logger`, `event`, then the event's own fields, with a traceback in `exception` ([CONTRIBUTING, section 5.9](docs/CONTRIBUTING.md#59-logging)). MongoDB, Redis, Kafka, Kong and nginx keep their own formats.

No service reloads on its own when you edit it: rebuild its container. tutorial-svc mounts its source, but still needs a restart (`docker compose restart tutorial-svc`).

## Checks

The same checks CI runs (`.github/workflows/ci.yml`):

```sh
pipx run ruff==0.17.7 check .                  # Python lint, from the repository root

cd services/auth-svc                           # per service, from its own folder
uv sync --frozen                               # installs exactly what uv.lock pins
uv run --frozen python -m pytest ../../tests/service_smoke -q

cd frontend
npm run type-check                             # vue-tsc in strict mode: a blocking gate
npm run test                                   # unit tests (Vitest)
npx vite build

scripts/ci/stack-smoke-test.sh build           # builds every image, boots the production stack, runs the checks
```

- Run the smoke tests from inside `services/<name>/`, so that `import main` finds that service. asset-svc also needs the system library `libmagic`.
- A service's own tests are in `services/<name>/tests/`. The API tests among them need a MongoDB and Redis of their own: [CONTRIBUTING, section 4.5](docs/CONTRIBUTING.md#45-checks).
- `stack-smoke-test.sh` refuses to run where a `.env` exists. Run it from a clean worktree: `git worktree add ../techlearn-smoke`.
- A pull request's title must follow the commit convention, and a change to more than documentation needs a `CHANGELOG.md` line (or the `no-changelog` label). CI also checks the layout, types and lint rules of the code: [CONTRIBUTING, section 4.5](docs/CONTRIBUTING.md#45-checks).

## Building and deploying

- **Images.** A merge to `main` makes GitHub Actions build every image once, push it to GHCR as `techlearn-<name>:sha-<commit>`, smoke-test those images and tag them `:main`. A `vX.Y.Z` tag re-tags images that have already been tested.
- **Releases.** Production runs only version tags. Each version has its entry, with release notes, in [CHANGELOG.md](CHANGELOG.md), and every pull request adds its changes in a file of its own under [changelog.d/](changelog.d/), which the release joins into CHANGELOG.md (deployment.md, "Release").
- **The web app.** `npm run build` in `frontend/` type-checks and writes `frontend/dist`; the nginx image is built from it.
- **Only releases are deployed.** Merging a pull request titled `chore(release): vX.Y.Z` tags the version. The server then deploys it by itself if its changelog entry says it may; otherwise the owner runs `scripts/deploy/deploy.sh X.Y.Z` there ([ADR-0032](docs/adr/0032-deploy-on-merge-pulled-by-the-server.md)). Automatic deploys are off until the owner turns them on. The run book is docs/deployment.md; `--rollback` goes back. On the production server, never run `docker compose` with `-f` flags or a plain `docker compose pull`; the run book explains why.

## Troubleshooting

| Problem | Likely cause and fix |
|---|---|
| A service keeps restarting: `set MONGO_PASSWORD_..._SVC in .env` | A `MONGO_PASSWORD_*_SVC` variable is missing from `.env`. Add all nine |
| Services can't sign in to MongoDB after you update an old checkout | The per-service database users are created only when the MongoDB volume is empty. Run `mongo/init/10-service-users.js` by hand (the command is at the top of that file), or start fresh with `docker compose down -v` (deletes local data) |
| Compose says `run scripts/ops/gen-service-passwords.sh .env` | The `.env` is older than the passwords for Redis and Kafka. Run the script: it adds what is missing |
| `redis-cli` answers `NOAUTH` | It needs the password: `docker compose exec redis sh -c 'REDISCLI_AUTH=$REDIS_PASSWORD_ADMIN redis-cli'` |
| mqtt-svc won't start | `FERNET_KEY` is still the placeholder. Generate one (Quick start, step 2) |
| The page at `localhost:5173` loads, but every API call fails | The stack isn't up, or Kong isn't ready yet. Check `docker compose ps` and `docker compose logs kong` |
| A new API route works inside the service but Kong answers 404 | Every path prefix needs a route in `kong/kong.yml`, with its HTTP methods ([CONTRIBUTING, section 5.3](docs/CONTRIBUTING.md#53-routes-and-the-api)) |
| `http://localhost` shows an empty page | nginx serves `frontend/dist`, which is empty until `npm run build`. Use port 5173 for development |
| A script fails in a container with `/bin/sh^M: bad interpreter` | The file has Windows line endings. `.gitattributes` keeps LF; re-check out the file (`git checkout -- <file>`) and set your editor to LF |
| Port 80 or 27017 is already in use | Another program has it. Stop that program, or change the host port in a `docker-compose.override.yml` that you don't commit |
| Sign-up or a password reset never sends the e-mail | No SMTP account in `.env` ([E-mail on a local stack](#e-mail-on-a-local-stack)). `docker compose logs notif-svc` shows why |

## Documentation

| Document | For |
|---|---|
| [CLAUDE.md](CLAUDE.md) | A short reference of commands and architecture, also read by Claude Code |
| [docs/CONTRIBUTING.md](docs/CONTRIBUTING.md) | Coding standards, branches, reviews, merging, secrets, dependencies |
| docs/DOCUMENTATION_INDEX.md | Every document and its status |
| docs/TAD.md and [docs/adr/](docs/adr/) | The architecture and the decisions behind it |
| [docs/api/README.md](docs/api/README.md) | The API and event specification |
| [docs/DATA_SCHEMA.md](docs/DATA_SCHEMA.md) | Collections, the page tree, Redis keys, data rules |
| docs/deployment.md | The deployment run book |
| [docs/PRD.md](docs/PRD.md) and docs/ROADMAP.md | What the product should do, and what's next |

## Licence

Copyright © 2026 Yana Creations. All rights reserved. The code may not be used, copied, changed or shared without written permission. Third-party components keep their own licences.
