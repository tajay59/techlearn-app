# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

TechLearn is a self-hosted platform for writing, reviewing and publishing interactive engineering tutorials (drag-and-drop page builder, live MQTT telemetry blocks, editorial workflow). Vue 3 SPA + nine FastAPI microservices behind Kong, on MongoDB, Redis, Kafka and Mosquitto, all in Docker Compose. Production: https://tutorials.yanacreations.com (since 2026-12-15).

Docs: docs/DOCUMENTATION_INDEX.md lists every document and its status. Where docs and code disagree, the code is right (see "Stale material" below). Setup for people is in [README.md](README.md); the rules for writing, reviewing and merging code are in [docs/CONTRIBUTING.md](docs/CONTRIBUTING.md).

## Commands

### Run locally

```sh
cp .env.example .env        # scripts/ops/gen-token-keys.sh .env makes the token key pair, scripts/ops/gen-mfa-key.sh .env the MFA key, scripts/ops/gen-service-passwords.sh .env the Redis and Kafka passwords; set FERNET_KEY, MONGO_ROOT_PASSWORD (same value inside MONGO_URI), MONGO_PASSWORD_*_SVC
docker compose up -d --build                 # whole stack, built from source
docker compose up -d --build tutorial-svc    # rebuild one service after editing it
cd frontend && npm ci && npm run dev         # http://localhost:5173
```

- Vite proxies `/api`, `/media` and `/ws/` to Kong on `127.0.0.1:8000`, so the backend must run in Docker. Services can't be run on the host behind Kong, because Kong routes to container names (`http://auth-svc:8001`, …).
- No service runs with `--reload`. After a backend change, rebuild that container (tutorial-svc bind-mounts its source, but still needs a restart).
- nginx on `:80` serves `frontend/dist`, which is empty until you build it. Use Vite on 5173 for development.
- First admin account: `python scripts/seed-admin.py`. It is interactive and reads `MONGO_URI` from `.env`. From the host, point it at `localhost:27017`, not `mongodb:27017`.
- Each service signs in to MongoDB as its own user, created by `mongo/init/10-service-users.js`. MongoDB runs it only on an empty volume; on an older dev volume run it by hand (command in docs/deployment.md), or services fail with "Authentication failed".

### Checks (the same ones CI runs, see `.github/workflows/ci.yml`)

```sh
pipx run ruff==0.17.7 check .                                   # Python lint
pipx run ruff==0.17.7 format .                                  # Python format (CI runs format --check)
pre-commit run --all-files                                      # the commit hooks (.pre-commit-config.yaml); CI runs them too

cd services/auth-svc                                            # per service, from its own folder:
uv sync --frozen                                                # installs uv.lock, plus the test tools
uv run --frozen python -m pytest ../../tests/service_smoke -q   # all smoke tests
uv run --frozen python -m pytest ../../tests/service_smoke/test_app_smoke.py::test_no_duplicate_routes   # one test
npx pyright@1.1.414 --outputjson --pythonpath .venv/bin/python . > pyright.json \
  ; python ../../scripts/ci/pyright_gate.py auth-svc pyright.json                 # types, against tests/pyright-baseline.json (add --update after fixing some)

docker compose -f tests/compose.test.yml up -d --wait           # MongoDB and Redis for the API tests (from the root)
export TEST_MONGO_URI=mongodb://127.0.0.1:27018 TEST_REDIS_URL=redis://127.0.0.1:6380/0
cd services/tutorial-svc && uv run --frozen python -m pytest tests/api -q

cd libs/techlearn-common && uv run --all-extras pytest -q       # the shared package (ADR-0028)

cd frontend && npm run format                                   # Frontend format: Prettier (CI runs format:check)
cd frontend && npm run type-check && npm run lint && npm run format:check && npm run test:coverage && npx vite build   # all five block

scripts/ci/stack-smoke-test.sh build   # build every image, boot the prod stack, run HTTP and workflow checks
scripts/ci/browser-tests.sh chromium   # Playwright (e2e/), on the stack the line above leaves with KEEP_STACK=1
cd e2e && npm run type-check && npm run format:check   # the browser tests' types and layout

python3 -m unittest discover -s scripts/ci -p 'test_*.py'   # the PR title and changelog rules, the pyright gate
python3 scripts/ci/changelog_fragments.py check             # the entries in changelog.d/ (`show` prints them joined)
PR_TITLE='fix(data): keep shared upload files' python3 scripts/ci/pr_checks.py title
```

- The service smoke test (`tests/service_smoke/`) imports `main.app` and checks that the OpenAPI schema builds, that `GET /api/v1/health` exists and that no route is duplicated. It needs no MongoDB, Redis or Kafka; `conftest.py` sets throwaway env vars. It must be run from inside `services/<name>/` so that `import main` resolves to that service. asset-svc also needs the system library `libmagic`.
- A service's own tests live in `services/<name>/tests/`; CI runs that folder automatically where it exists: `uv run --frozen python -m pytest ../../tests/service_smoke tests -q`. API tests go in `tests/api/` and use the shared fixtures of `techlearn_common.testing` (`api`, `db`, `kafka_events`, `tokens`, `overtake`): a real MongoDB and Redis, a fake Kafka (Test Strategy 4.1). They skip unless `TEST_MONGO_URI` and `TEST_REDIS_URL` are set; never set those to a database worth keeping.
- CI fails when the coverage of a service's critical files falls below its floor in `tests/coverage-critical.toml` (`scripts/ci/coverage_gate.py`; the frontend's are in `vitest.config.mts`). Raise floors, never lower them.
- pyright checks in standard mode, and in strict mode the files listed in `tests/coverage-critical.toml`, whose first line must be `# pyright: strict`; CI fails without it. They have no errors in the baseline: write the types (`Database` and `Document` from `techlearn_common.mongo`, `is_dict` and `is_list` from `techlearn_common.narrow`), and don't silence with `cast` or a bare ignore (CONTRIBUTING 5.1).
- CI checks that `docs/api/` matches the code. After changing a route, run `scripts/api/build-all.sh` and commit the result.
- Frontend unit tests are `*.spec.ts` beside the code (Vitest). ESLint (`npm run lint`, `frontend/eslint.config.mjs`) and `vue-tsc` (strict, `noUnusedLocals`, `noUnusedParameters`) cover spec files too; `any` is a warning, to replace when you touch the code. Prettier (`frontend/.prettierrc`) lays out everything but `public/` and Markdown. An event handler with more than one statement is an arrow function, `@click="() => { a = 1; b = 2 }"`: Prettier drops the semicolons of `@click="a = 1; b = 2"`, after which Vue can't compile it, and only `vite build` notices. After changing the builder's palette, run `npm run test -- -u BuilderPalette` and commit `tests/contracts/palette-page-tree.json`, which tutorial-svc's tests validate.
- `stack-smoke-test.sh` also runs `scripts/ci/workflow_check.py`: access rules and the review workflow, end to end, with test users from `seed_smoke_users.py`. It refuses to run where a `.env` exists. Run it from a clean worktree (`git worktree add ../techlearn-smoke`). `KEEP_STACK=1` leaves the stack up for debugging and for the browser tests.
- The browser tests (`e2e/`, Playwright) run on that stack with a test layer (`docker-compose.test.yml`: a mail catcher, a test broker, HTTPS) and one seed (`tests/seed/seed.py`). `e2e/README.md` says how to run them beside a development stack and how to write one: a title starts with its case's ID (`docs/testing/cases/`), each test makes its own people and tutorials, every page is checked with axe against `e2e/a11y-known.json`, and a known product fault is marked with `test.fail` and its finding.
- `pr-checks.yml` checks the pull request itself: the title follows the commit convention (CONTRIBUTING 4.3), and a change to more than documentation lists itself in `CHANGELOG.md` unless labelled `no-changelog`. Dependabot passes both.
- Ruff enables `E9`, `F`, `ASYNC`, `I`, `UP`, `B` (bugbear) and a chosen set of `S` (security) rules, and `ruff format` lays out every Python file. Any rule added to `ruff.toml` must be at zero findings. `B` asks that a `raise` inside an `except` names its cause (`raise ... from exc`) and that `zip()` says `strict=`. Ignore a false alarm on its own line, with the reason: `# noqa: S603 - why this call is safe`. Test files are exempt from `S105`, `S106` (a password in the code) and `S603` (the per-file ignores in `ruff.toml`).

## Architecture

### Request path

```
browser ─► nginx :80 ─┬─ /            SPA (history-mode fallback to index.html)
                      ├─ /api/, /media/ ─► Kong :8000 ─► service (by path prefix)
                      ├─ /ws/mqtt, /ws/notifications ─► tutorial-svc directly
                      └─ /ws/mqtt-broker/ ─► Mosquitto :9001
```

- Kong is DB-less: everything is in `kong/kong.yml`. It routes by regex path prefix (`~/api/v1/...`; the `~` avoids Kong 3's 307 redirects) and applies Redis-backed rate limits. **It does not check JWTs.**
- **A new API path prefix needs a route in `kong/kong.yml`** as well as the `include_router` in the service's `main.py`, and its HTTP methods must be in that route's `methods` list. Otherwise Kong returns 404 while the service itself works.

### Services (`services/<name>/`)

| Service | Port | Responsibility |
|---|---|---|
| auth-svc | 8001 | login, refresh, logout, `/me`, registration with e-mail OTP, password reset, account lockout |
| user-svc | 8002 | user CRUD and roles, editor preferences |
| tutorial-svc | 8003 | tutorials, page tree, versions, editing locks, publishing workflow, tracks, progress, notifications, both WebSockets |
| asset-svc | 8004 | uploads, Pillow, FFmpeg transcoding through Celery (worker and beat run from the same image), local or S3/R2 storage (`STORAGE_BACKEND`), `/media/` |
| settings-svc | 8005 | platform settings and global theme, banners, font pairings |
| search-svc | 8006 | full-text search; rebuilds `search_text` from Kafka events (`kafka/extract.py`) |
| mqtt-svc | 8007 | external broker management (credentials Fernet-encrypted with `FERNET_KEY`) and the aiomqtt subscriber |
| notif-svc | 8008 | Kafka consumer that sends SMTP e-mail (fastapi-mail) and logs each send to `email_logs` |
| shop-svc | 8010 | hardware product catalogue |

Every service has the same layout: `main.py` (app, lifespan connecting Mongo, Redis and Kafka, the shared `SecurityHeadersMiddleware` and health endpoint), `config.py` (pydantic-settings), `db/`, `kafka/`, `routers/`, `models/`, `utils/auth.py`. Each one is its own Docker build context, plus `libs/techlearn-common` as the second context `common`, with its own `pyproject.toml` and `uv.lock` (ADR-0022): change dependencies with `uv add` / `uv lock` in that folder, never by hand, and commit the lock file. Images install with `uv sync --frozen` and run as the non-root user `app` (uid 10001); asset images start as root only to fix volume ownership, then drop to it. Each container gets only the variables `docker-compose.yml` lists for it, not the whole `.env`. **The shared package** `libs/techlearn-common` (ADR-0028, roadmap P1-4) holds the token check, the MongoDB connection, the Kafka producer and consumer, logging, the security headers and the health endpoint; services list it as an editable path dependency and configure each part in a short module of their own (`utils/auth.py`, `db/mongodb.py`, `kafka/producer.py`, `kafka/consumer.py`, `main.py`). Every service logs one JSON object per line: `log = structlog.get_logger()`, a `snake_case` event name, then key-value fields; never secrets, e-mail addresses or `print()` (CONTRIBUTING 5.9). To build one image by hand: `docker build --build-context common=./libs/techlearn-common services/<name>`.

### Auth

- auth-svc signs access tokens with Ed25519 (EdDSA, ADR-0029) and is the only service with the private key (`TOKEN_SIGNING_KEY`); the others check them with `TOKEN_PUBLIC_KEYS`, by the `kid` header, and accept no other algorithm. The access token is returned in the response body. The access token lasts 15 minutes. Each sign-in is a record in the `sessions` collection (`utils/sessions.py`, ADR-0030); the refresh token is an opaque value in an httponly, `SameSite=strict` cookie, replaced on use, and an old one used again ends the session. Whatever must sign a person out everywhere (a password change, a role change, a deactivation) calls `techlearn_common.sessions.end_sessions`, which also closes their WebSockets through the `session.ended` event.
- Admins and editors sign in in two steps (ADR-0031): a right password gives a challenge (`second_step: code|setup`), not a session; `POST /auth/login/code` or `/auth/login/setup` finishes it. Only auth-svc has `MFA_ENCRYPTION_KEY`. The smoke admin and editor have a fixed test secret (`scripts/ci/seed_smoke_users.py`); scripts that sign in as them compute the code.
- Each service's `db/mongodb.py` configures the shared `MongoConnection` (`libs/techlearn-common`) and exposes `connect`, `disconnect`, `get_db` and `ping`.
- Each service checks the Bearer token with the shared `AccessTokenVerifier` (`libs/techlearn-common`), configured in its `utils/auth.py` → `get_current_user` returns `(user_id, role)`, and accepts only tokens with `type: "access"`. Admin-only routes call `require_admin(role)` from the same module; other role checks are written inline in routers. In tutorial-svc, `utils/access.py` (`can_edit`, `get_editable_tutorial`) decides who may lock, read the draft of, save or restore a tutorial: its author (role `author`), or an editor or admin.
- WebSocket URLs never carry the access token: `/ws/notifications` takes a single-use ticket from `POST /api/v1/notifications/ws-ticket` (30 s, in Redis); `/ws/mqtt` is public.
- Roles: `admin`, `author`, `editor`, `viewer`, `student` (`frontend/src/types/user.ts`).
- Frontend: the access token lives only in memory (Pinia `stores/auth.ts`). `composables/useApi.ts` is the axios instance (base `/api/v1`); on a 401 it refreshes once and retries. The router guard calls `auth.init()` (a silent refresh) on the first navigation.

### Events and real time

- **Kafka** (aiokafka). Each service signs in as its own user, which `kafka/start.sh` makes (ADR-0033). Topics are created automatically; producers also create theirs at startup with retention settings (`ENSURE_TOPICS` in `kafka/producer.py`, which configures the shared `EventProducer` from `libs/techlearn-common`). Publish only after the database write has succeeded. `publish()` never raises: if Kafka doesn't take the event within 5 s it goes to the `event_outbox` collection, and a background task in that service sends it later. Consumers run through the shared `EventConsumer` (`kafka/consumer.py` configures it): commit after handling, three retries, then `event_dead_letters`. Handlers must be safe to run twice. Flows:
  - `tutorial.saved` / `tutorial.published` → search-svc
  - `tutorial.submitted|approved|published|unpublished` and `asset.ready|failed` → tutorial-svc consumer (in-app notifications)
  - `email.otp|user_created|user_invited` → notif-svc
- **Two Redis instances** (ADR-0027). `redis` is durable (`noeviction`, append-only file): locks, codes, socket tickets, the Celery queue. `redis-cache` may lose anything (`allkeys-lru`): caches, Kong rate limits, pub/sub, MQTT values. tutorial-svc has both (`get_redis()`, `get_cache()`); settings-svc, shop-svc and mqtt-svc use only the cache; user-svc uses none.
- **Each service has its own Redis user** (ADR-0033). A new key, channel or command needs a line in `redis/redis.users` or `redis/redis-cache.users`; the API tests run with those rules.
- **Redis pub/sub** (on `redis-cache`) carries everything that reaches browsers live:
  - Notifications: tutorial-svc `websockets/hub.py` holds one subscription per worker and routes in memory; channels `notifications:{user_id}` and `notifications:role:{role}`.
  - MQTT: mqtt-svc subscribes, on every active external broker (TLS for `mqtts://`), only to the topics in use, never to `#` (SD-2; `techlearn_common.live_topics`, shared with tutorial-svc, which raises `mqtt:topics:rev` when they may have changed), from one worker only (leader key `mqtt:subscriber:leader`). It caches the latest value (`mqtt:latest:{broker}:{topic}`) and publishes to `mqtt:{broker_id}:{topic}`. tutorial-svc `/ws/mqtt` fans that out to browsers.
  - Mosquitto refuses all clients (`allow_anonymous false`) until device credentials are built (ADR-0013).
  - WebSockets check `Origin` against `WS_ALLOWED_ORIGINS`.

### Data

- One MongoDB database (`techlearn`) shared by all services, each signed in as its own user with `readWrite` on it. Connections use PyMongo's `AsyncMongoClient` with explicit timeouts.
- **Startup code runs in every uvicorn worker** (`UVICORN_WORKERS`, default 2), so seeding and index creation must be safe when two workers race. Follow the seeders in shop-svc and settings-svc: `insert_many(ordered=False)` and ignore only duplicate-key errors (11000); give singletons a fixed `_id`. Each service lists the indexes of its own collections in `db/indexes.py`. The shape of every collection is in `techlearn_common/schemas.py`: change it together with what a service stores, or the API tests fail.
- A reference to a user or tutorial is an ObjectId: store it with `reference()`, look it up with `either_form()` (`techlearn_common.mongo`). Some are still text, because the previous release reads only that (Data Schema 3.2). E-mail addresses are stored in small letters, and accounts are found with `find_by_email()` (`techlearn_common.emails`).

### Frontend (`frontend/`)

- Stack: Vue 3 `<script setup lang="ts">`, Vite 8, Pinia, Vuetify 4 (md3 blueprint, auto-import) and Tailwind 4 used together; no other component library. CSS layer order is set in `src/styles/layers.css`. Vuetify loads only for the pages that use it (`plugins/extras.ts`). Short messages go through `useToast`, and questions before something that can't be undone through `useConfirm` (`composables/`); the app shell shows both. Import with the `@/` alias.
- File-based routing (unplugin-vue-router): pages live in `src/pages/`. Route guards come from a `<route lang="json">` block at the top of a page, e.g. `{ "meta": { "requiresAuth": true, "roles": ["admin"] } }`. `src/typed-router.d.ts` is generated.
- Theme: admins set it in settings-svc, and `stores/theme.ts` loads it at boot into four source tokens (`--brand-light`, `--brand-dark`, `--brand-radius`, `--brand-font`); `assets/main.css` makes the rest from them. Its rules are in `utils/brandTheme.ts` and settings-svc's `models/theme.py`, held together by `tests/contracts/theme.json`.
- `frontend/.npmrc` has `legacy-peer-deps=true` because `@vee-validate/zod` still declares a peer of zod 3. A clean `npm ci` fails without it.

### Page builder and blocks

- A tutorial's content is a page tree in JSON: `{schema_version, layout: Block[]}`, where each block is `{id, type, grid{x,y,w,h} on 12 columns, display_order, visible, style, props, children}`.
- It is saved with `PUT /api/v1/tutorials/{id}/page-tree` and validated by `services/tutorial-svc/models/page_tree.py`.
- `stores/builder.ts` owns undo/redo, local persistence and crash recovery in IndexedDB (`useBuilderIDB.ts`), and the editing-lock heartbeat (hard lock, one editor at a time).
- Old page trees are upgraded on load by `utils/blockMigrations.ts`, keyed by `schema_version`.
- Publishing is a state machine in `tutorial-svc/routers/publishing.py`: `draft → in_review → approved → published`. `request-changes` and `unpublish` go back to `draft`, and `archive` works from any state. `VALID_TRANSITIONS` and `ROLE_PERMISSIONS` in that file say who may do what.
- Approval and publishing act on pinned versions, never on "the latest save" (ADR-0009): `submit` stores `workflow.review_version_id`, `approve` copies it to `approved_version_id`, `publish` sets `published_version_id`, which is all readers and search ever see. Authors may keep saving during review; those saves need a new review. `push-live` (editors, admins) publishes the `version_id` named in its body. Editors review at `/review/{id}`.
- Addresses authors type into blocks (links, video, simulation) are checked twice, by the same rules: on save in `tutorial-svc/models/addresses.py`, and in the viewer by `frontend/src/utils/safeUrl.ts` for pages stored earlier. Links must be `https:` or on this site (`/path`, `#anchor`); videos are framed only from YouTube's no-cookie player and Vimeo's player (Security model TH-61). Keep the two files in step.
- A block component gets only the props it declares: bind block props with `declaredProps(Component, props)` from `@/utils/blockProps`, never `v-bind` the raw props object, or an undeclared prop such as `onmouseover` or `innerHTML` lands on the page as an attribute and runs (Security model TH-63). The server also refuses prop names that aren't identifiers (letters, digits, `_`), that start with `on`, or that name DOM properties such as `innerHTML` (`tutorial-svc/models/block_props.py`), so no block prop may be named `on…`. An element name taken from author data (a heading's `level`, any `semanticTag`) goes through `textTag` from `@/utils/safeTag` before `<component :is>`, and the server accepts only `h1`–`h6`, `p` and `span` there: Vue creates whatever element it is given, and a `<script>` made that way runs (TH-64).
- Anything from a page tree that goes into a request address is author data too. A block's ID reaches the API only through `blockProgressUrl` from `@/utils/blockId`, which sends nothing for an ID that isn't 1 to 64 letters, digits, `-` and `_`; the server refuses other IDs on save and on restore (`tutorial-svc/models/block_props.py`). An ID with `../` in it sent an editor's click to another tutorial's `approve` (Security model TH-65). Keep the two patterns the same; a test checks it.
- The same goes for IDs and addresses taken from the page's URL or from a server reply. The series pages build their request addresses only through `@/utils/seriesUrl` (`seriesUrl`, `objectId`, `seriesUrl`'s fixed action names), from the ID in the page's own URL, never from a reply: a crafted `/series/edit/..%2Ftutorials%2F…` link could otherwise turn an editor's "Push live" into another tutorial's push-live (TH-65 again). New pages that put a route parameter into an API address do the same.
- The same goes for IDs taken from the page's address: a tutorial ID goes into a request address only after `objectId` from `@/utils/objectId` lets it through (24 hex digits), as the builder page and store do. The server keeps only a page tree's own top-level keys (`PageTreeIn` ignores the rest); add a field there before the builder stores anything new at the top level.
- Markdown that authors write reaches `v-html` only through `frontend/src/utils/markdown.ts`: `marked` and DOMPurify bundled with the app, failing closed to escaped text (Security model TH-13). Never `v-html` author text any other way. Mermaid's SVG goes through `frontend/src/utils/diagramSvg.ts` (DOMPurify's SVG profile, no `foreignObject` or images, every link through `safeLink`, failing closed to the source): Mermaid 13 doesn't clean it and turns links in labels into real links. Keep `securityLevel: 'strict'`, and `imageLabels` off and in the `secure` list (TH-14). Heavy libraries (Mermaid, ECharts, pdf.js) load with `import()` inside the block that needs them, never from a CDN; charts go through `composables/useChart.ts`.
- nginx enforces `script-src 'self' 'wasm-unsafe-eval'` (TH-16): no inline scripts, event-handler attributes, `eval` or scripts from other sites, in the app or in `index.html`. `html_embed` code runs in `frontend/public/embed-code.html`, whose own policy allows the author's code but no requests to other sites, framed by `embed-frame.html`, whose policy keeps that frame from opening another site (SD-3). Vite's dev server sends neither policy, so check such changes against the built site behind nginx.
- A tutorial's details (title, address, track, difficulty, tags, description) and its fonts aren't versioned: a change is live at once. So authors change them only while the tutorial is a draft, editors and admins at any time, and the address (`slug`) is fixed from the first publication on. The rules are in `tutorial-svc/utils/details.py`, the accepted values in `models/details.py`; the builder's Details panel (`TutorialDetailsPanel.vue`) explains them. `category` holds a track's name.
- `html_embed` blocks always run in `sandbox="allow-scripts"` and simulations in `sandbox="allow-scripts allow-forms"` from an https URL on another origin. Never add `allow-same-origin` to a frame that runs author code (ADR-0010).

**Adding a block type touches all of these. A block missing from the backend list is rejected on save with 422:**
1. `src/types/blocks/index.ts`: the props interface. All props are optional, and viewers must handle `undefined`.
2. `src/types/tutorial.ts`: `Block<'my_block', MyBlockProps>`, added to the `AnyBlock` union.
3. `components/viewer/blocks/ViewerMyBlock.vue`, plus a branch in `components/viewer/ViewerBlock.vue` that binds `declaredProps(ViewerMyBlock, p)`.
4. `components/builder/blocks/BuilderMyBlock.vue`, plus a branch and an icon in `components/builder/BuilderBlock.vue`.
5. `components/builder/panels/DrawerPanelMyBlock.vue`, plus a branch and `TYPE_LABEL` in `components/builder/BlockDrawer.vue`. Panels have two tabs (Component and Container); copy the Container helpers from an existing panel, and use `shared/ColorAlphaPicker.vue` for colours.
6. `components/builder/BuilderPalette.vue`: default props and default grid size.
7. `KNOWN_BLOCK_TYPES` in `services/tutorial-svc/models/page_tree.py`.
8. If the block holds searchable text: `TEXT_BEARING_PROPS` in `services/search-svc/kafka/extract.py`.
9. If the block holds a link or an address to frame: `LINK_PROPS`, `FILE_PROPS`, `VIDEO_PROPS` or `FRAME_PROPS` in `services/tutorial-svc/models/addresses.py`, `safeLink`, `safeFile` or `videoEmbed` from `@/utils/safeUrl` in its viewer, and `AddressWarning` in its panel.

## Internal documents

The security model, the architecture document (TAD), the infrastructure description, the deployment run book, the roadmap and the test reports aren't in this repository. They are in the git-ignored `private/` folder of the owner's main checkout, under their old paths (`private/docs/SECURITY.md`). Record confirmed security problems there only. Never commit them, or put a server's address or an unfixed security problem in a file, pull request or issue here.

## Deployment

- Pipeline (details in docs/deployment.md):
  - Pull request: `ci.yml` runs the checks above.
  - Merge to `main`: `release.yml` builds each image once, pushes `ghcr.io/<owner>/techlearn-<name>:sha-<commit>`, smoke-tests those exact images, then re-tags them `:main`.
  - Tag `vX.Y.Z`: checks that `CHANGELOG.md` has the version's entry, then re-tags the already-tested images `:X.Y.Z`.
- **Never deploy, and never merge a release pull request: with automatic deploys on, that merge is the deploy** ([ADR-0032](docs/adr/0032-deploy-on-merge-pulled-by-the-server.md)). `release.yml` then tags it, and `scripts/deploy/auto-deploy.sh` on the server deploys it if its *Upgrade* section has a bullet starting `- **Deploys by itself.**`; add that bullet only under the conditions in CONTRIBUTING 4.8. Production runs only version tags (`TECHLEARN_TAG=X.Y.Z`). A release is a `chore(release): vX.Y.Z` pull request that first runs `python3 scripts/ci/changelog_fragments.py collect` (joins `changelog.d/` into *Unreleased* and deletes the files), then moves *Unreleased* under the version; its merge commit is tagged and deployed. Check `gh pr list` first and don't cut a release while other pull requests are being merged; if one lands in between, update the branch with `main` and collect again.
- **Every pull request adds its changes in `changelog.d/<branch name, / as ->.md`**, never by editing [CHANGELOG.md](CHANGELOG.md) (so pull requests don't conflict): the headings and bullets that would stand under *Unreleased*, written for the people they affect ([changelog.d/README.md](changelog.d/README.md)). Only changes no reader would notice are left out (label `no-changelog`), and Dependabot's are summarised in the release pull request.
- Compose layers:
  - `docker-compose.yml`: development. Builds from source and publishes nginx, Kong, Mongo and Redis ports on `127.0.0.1` only (`DEV_BIND` in `.env` changes it).
  - `docker-compose.prod.yml`: GHCR images, no host ports except nginx, on every address (`HTTP_BIND` narrows it). Its `!reset` needs Compose ≥ 2.24.
  - `docker-compose.shared-host.yml`: the production server, which TechLearn shares with other projects. 1 worker per service, memory caps, `techlearn.slice`, nginx bound to `172.19.0.1:8490` behind the server's edge nginx.
- **By hand, the owner deploys with `scripts/deploy/deploy.sh X.Y.Z` on the server** (run book: docs/deployment.md). It checks, backs up, checks out the tag, sets `TECHLEARN_TAG`, runs `up --wait`, restarts Kong or Mosquitto if its settings file changed, and logs the run. `--check` changes nothing; `--rollback` goes back to the previous version. Never run it, or any deploy step, yourself.
- **On the production server, run plain `docker compose` with no `-f` flags, and never a plain `docker compose pull`.**
  - The server's `.env` sets `COMPOSE_FILE` to all three layers. Adding `-f` drops the shared-host layer: nginx would try to bind `:80`, which another project owns, and the memory limits would be lost.
  - Another project on the server uses the same `redis:7-alpine` and `kong:3.9` tags, and `mongo:7`, which TechLearn left for `mongo:9.0`. `docker-compose.yml` pins every upstream image by digest, which doesn't move those tags; keep it that way (Dependabot proposes new digests). The script pulls only TechLearn's images and pinned digests.
  - The server's checkout stays on the release's tag (detached `HEAD`); don't `git pull` there.
- Keep schema changes additive so the previous release still runs after a rollback.
- `.gitattributes` forces LF: scripts and configs are mounted into Linux containers, and CRLF breaks them. This repository is edited on Windows.

## Stale material

- `run.py` and the root `requirements.txt` are left over from other projects or a local virtualenv. The app doesn't use them.
- `TechLearn_EngSpec_v2_final.md` is the original design. The code has since diverged: e-mail is sent over SMTP through notif-svc, blocks have per-block style overrides, and shop-svc and Vuetify were added. Use it for intent, not for current behaviour.
