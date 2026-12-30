# TechLearn: Test Strategy

| | |
|---|---|
| **Product** | TechLearn: interactive engineering tutorials ([PRD](PRD.md)) |
| **Owner** | tajay59 |
| **Document status** | Draft 1, 2026-12-16. Records the product owner's decisions of 2026-12-16 (section 2) and the defaults chosen while writing (section 15). No questions remain open |
| **Describes** | `main` at `c6ca915` (2026-12-16, PR #22): `tests/`, `scripts/ci/`, `scripts/*.py`, `scripts/baseline_load_test.js`, `.github/workflows/`, each service's `pyproject.toml` and `frontend/package.json` |
| **Related** | [TRD](TRD.md) section 12 (TST-1 to TST-4), sections 3 to 6 (PERF, AVL, CAP, CMP) · [PRD](PRD.md) · [App Flow Document](APD.md) · [Design Brief](DESIGN_BRIEF.md) · Security and Threat Model · Infrastructure Plan section 14 · deployment.md · [CLAUDE.md](../CLAUDE.md) "Checks" · Documentation index #10 |

This strategy says how TechLearn proves that a change works and that a release is safe to deploy: which kinds of test exist, what each one covers, which tools run them, what test data they use, how bugs are graded, and what must pass before a merge, a release and a deploy. It is for QA, developers and the product owner.

The TRD sets the requirements for the end-to-end suite (TST-1 to TST-4) and the speed, availability and capacity targets the tests measure. This document says how to meet them, and covers everything below and around end-to-end testing.

A pull request that adds a service, a block type, a PRD journey or a critical module (section 5) updates this document in the same pull request.

## Contents

1. [Summary](#1-summary)
2. [Decisions of 2026-12-16](#2-decisions-of-2026-12-16)
3. [What exists today](#3-what-exists-today)
4. [Test levels and tools](#4-test-levels-and-tools)
5. [Critical modules and coverage](#5-critical-modules-and-coverage)
6. [End-to-end journeys](#6-end-to-end-journeys)
7. [Test data and environments](#7-test-data-and-environments)
8. [Bugs and their severity](#8-bugs-and-their-severity)
9. [When a change may merge, release and deploy](#9-when-a-change-may-merge-release-and-deploy)
10. [Run times and CI minutes](#10-run-times-and-ci-minutes)
11. [Order of work](#11-order-of-work)
12. [The existing scripts](#12-the-existing-scripts)
13. [Findings](#13-findings)
14. [Follow-ups for other documents](#14-follow-ups-for-other-documents)
15. [Defaults chosen while writing](#15-defaults-chosen-while-writing)
16. [Coverage of the index's requirements](#16-coverage-of-the-indexs-requirements)

---

## 1. Summary

- **Today** TechLearn has checks, but almost no tests. Every pull request gets lint, type checks, a secret scan, an import smoke test of each service, and a stack smoke test. That stack test boots the production images and runs the review workflow end to end through the API. Since 2026-12-21 the tools for unit and API tests are in place (section 11, step 1), with a first set of tests. Since 2026-12-22 browser tests cover the first seven journeys, J-1 to J-7 (QA-1).
- **Unit and API tests** come next, starting with the code where a bug costs most (section 5). API tests call each service with a real MongoDB and Redis and a fake Kafka (TD-1). The critical modules must keep 90% branch coverage (TD-2).
- **Browser tests** (Playwright) cover every live PRD journey (section 6). Pull requests run them in Chromium, on a desktop and a phone-sized screen. Firefox and WebKit run on every merge to `main`, and a failure there stops the release (TD-7). Every page they visit is also checked for accessibility (TD-3).
- **Load tests** use k6 for HTTP and WebSockets, against the TRD's targets (TD-4).
- **Every change brings its tests** (TD-6). **A deploy** needs green CI, no open S1 or S2 bug, and a 30-minute manual pass. After the deploy, a short read-only check runs against production (TD-5).

---

## 2. Decisions of 2026-12-16

The product owner decided these while this strategy was written.

| ID | Topic | Decision |
|---|---|---|
| TD-1 | What API tests run against | pytest and httpx call each service's app directly. **Real MongoDB and Redis**, the same versions as production, run as CI service containers. **Kafka is faked**: a fixture records each event the code publishes. Each test starts from an empty database |
| TD-2 | Coverage | **At least 90% branch coverage, enforced in CI, on the critical modules** listed in section 5. Overall coverage is reported on every pull request but doesn't block |
| TD-3 | Accessibility | axe-core runs on every page the Playwright suite visits. **A serious or critical violation fails the pull request**, except those in a committed list of known problems, each linked to its Design Brief finding. The list may only shrink. A manual keyboard and screen-reader pass (NVDA) before each major release |
| TD-4 | Load tests | **k6** for HTTP and WebSockets, with thresholds taken from PERF-3 to PERF-7 and CAP-1. It replaces the autocannon script |
| TD-5 | Before a deploy | The release's images passed CI; **no open S1 or S2 bug** affects it, including those already in production (confirmed 2026-12-18; a bug whose fix is in the release, merged and re-tested on its images, no longer counts); and a **30-minute manual pass** through the checklist in section 9.4, on a local stack running the release images. After the deploy, a **read-only Playwright run against production** replaces today's `curl` checks. Bugs live in GitHub Issues with severity labels |
| TD-6 | Tests with each change | **A bug fix includes a test that fails without the fix. A new or changed feature includes unit or API tests for its rules, and a Playwright journey once its PRD requirement is live.** A reviewer may waive this with a written reason, such as a change to wording only. Existing code gets tests when it is touched, plus the backlog in section 11 |
| TD-7 | Browser engines and CI minutes | **Pull requests run the Playwright suite in Chromium**, on a desktop and a phone-sized screen, and a failure blocks the merge. **Firefox and WebKit run on every merge to `main`**, and a failure stops the release from being promoted. The Actions budget stays at $10 a month (Infrastructure ID-3). This changes TRD TST-3 |

---

## 3. What exists today

| Check | Where | Proves | Runs | Blocks |
|---|---|---|---|---|
| ruff (the rules of `ruff.toml`, and `ruff format`) | `ruff.toml`, `ci.yml` | No syntax errors, undefined names or blocking calls in async code. Since 2026-12-22 also: sorted imports, the current Python's syntax, bugbear's likely bugs, a chosen set of security rules ([Contribution Guide](CONTRIBUTING.md) CC-2), and one layout for every file | Every pull request | Yes |
| Service smoke test | `tests/service_smoke/` (3 tests), run from each service's folder | The app imports; its OpenAPI schema builds; `GET /api/v1/health` exists; no route is declared twice | Every pull request, once per service | Yes |
| vue-tsc and the Vite build | `frontend`, `ci.yml` | The frontend type-checks in strict mode and builds | Every pull request | Yes |
| gitleaks | `ci.yml` | No secrets in any commit of the history | Every pull request | Yes |
| Stack smoke test | `scripts/ci/stack-smoke-test.sh` | Every image builds (or pulls) and becomes healthy in the production layers. Then HTTP checks: the SPA and its fallback, routing through Kong, `/media`, security headers, per-client rate limits, Mosquitto refusing anonymous clients, non-root services with their own MongoDB users, Redis and Kafka refusing whoever doesn't sign in as a user of theirs, containers with a read-only file system and no spare rights, and only nginx publishing a port | Every pull request (`build`); every release on the pushed images (`pull`) | Yes |
| Workflow checks | `scripts/ci/workflow_check.py`, with users from `seed_smoke_users.py`, inside the stack smoke test | Kong routes every prefix the SPA uses; a refresh token is refused as a Bearer token; a student can't lock, read a draft, save or upload; the reviewed version is what gets published, and search indexes only that; push-live publishes the named version; deleting one of two identical uploads keeps the other's files | Inside the stack smoke test | Yes |
| API tests, coverage and contracts (since 2026-12-21) | `services/<name>/tests/api/` of tutorial-svc, user-svc, settings-svc and shop-svc, `frontend/src/**/*.spec.ts`, `tests/contracts/`, `tests/coverage-critical.toml` | The review workflow: every action for every role in every status, and its events; who sees drafts and versions, compare and restore; the editing lock; invitations, the block migrations, the contrast checks, the token refresh, undo and crash recovery; the palette's blocks are accepted on save; the OpenAPI files match the code; the critical files' coverage doesn't fall | Every pull request | Yes |
| Browser tests (since 2026-12-22) | `e2e/` (Playwright), run by `scripts/ci/browser-tests.sh` on the stack that the smoke test leaves running, with `docker-compose.test.yml` and `tests/seed/seed.py` | Journeys J-1 to J-14 as a person goes through them (J-8 to J-14 since 2026-12-24), with axe on the pages they visit | Every pull request in Chromium (computer and phone), except the slow tests tagged `@main`; every release all of them, in Firefox and WebKit too, on the pushed images | Yes; on `main` they stop promotion |
| Fault test (since 2026-12-25) | `e2e/tests/faults.spec.ts`, run by `scripts/ci/browser-tests.sh` after the browser tests, one part at a time | A published tutorial can be read, with its quiz, while a part of the stack is stopped; the part works again afterwards, and what people did meanwhile is made up for (TRD AVL-5) | Every merge to `main`, not pull requests (CI minutes, section 10) | It stops promotion |
| Load test | k6 in `load/` (since 2026-12-17; the autocannon script is deleted) | PERF-3 to PERF-7, CAP-1, CAP-2 on a local stack | By hand; first run 2026-12-17 (Performance and Security Test Reports) | No |
| Verification scripts | `scripts/_verify_all.py`, `verify_pydantic_bodies.py`, `verify_r2.py`, `verify_ws_fanout.py` | Mixed: see section 12 | By hand | No |

**Unit tests** exist since 2026-12-18 (PR #60) in `services/<name>/tests/` of tutorial-svc, search-svc and shop-svc: page-tree validation, a tutorial's details, the home page's counts, search's limits and text, the shop's caches, and the block contract (section 4.3). CI runs them.

**What isn't tested at all:** most other rules inside each service (the critical ones are roadmap P1-21), the journeys of wave 3 in a browser, and speed under load. Several bugs found while writing the App Flow Document would have been caught by a browser test. For example, a tutorial created from Home wasn't loaded into the builder, so Save saved nothing (APD FLOW-3, fixed in PR #60).

---

## 4. Test levels and tools

Every tool here is free. "Blocks" means a failure stops the merge.

| Level | Tool (licence) | What it covers | Files | Runs | Blocks |
|---|---|---|---|---|---|
| Static | ruff (MIT), vue-tsc (MIT), gitleaks (MIT); osv-scanner and Trivy (Apache 2.0, Security SC-9) | Code errors, types, secrets, vulnerable dependencies and images | Config files | Every pull request; Trivy also on release images | Yes (scanners: Critical or High with a fix) |
| Backend unit | pytest (MIT), pytest-asyncio (Apache 2.0), coverage.py (Apache 2.0) | Pure rules: transitions, validators, extraction, slug and token helpers | `services/<name>/tests/unit/` | Every pull request | Yes |
| API | pytest, httpx (BSD-3), real MongoDB and Redis, fake Kafka (TD-1) | Each route: status codes, roles, database effects, events published | `services/<name>/tests/api/` | Every pull request | Yes |
| Shared package tests | pytest | Everything in the shared package, and every service's `utils/auth.py`, `db/mongodb.py`, `kafka/producer.py`, `kafka/consumer.py` and `main.py` that configure it ([ADR-0028](adr/0028-shared-python-package.md)) | `libs/techlearn-common/tests/`, run in the package and from each service's folder (`TL_IMPL=service`) | Every pull request | Yes |
| Frontend unit | Vitest (MIT), @vue/test-utils (MIT), happy-dom (MIT), fake-indexeddb (Apache 2.0) | Stores, utilities, composables | `frontend/src/**/*.spec.ts` | Every pull request | Yes |
| Contract | pytest and Vitest | The frontend and backend agree: block types, routes in Kong, the committed OpenAPI files (section 4.3) | `tests/contracts/` | Every pull request | Yes |
| Stack | `stack-smoke-test.sh`, `workflow_check.py`; Playwright for the fault test | As today, plus the fault test: published tutorials still load with Kafka, mqtt-svc, notif-svc, search-svc and the Celery worker stopped (TRD AVL-5) | `scripts/ci/`, `e2e/tests/faults.spec.ts` | Every pull request and release; the fault test on `main` only | Yes |
| End-to-end | Playwright (Apache 2.0), Mailpit (MIT) for e-mail, MQTT.js (MIT) for the test broker; Node's own crypto for authenticator codes | Every live PRD journey (section 6) | `e2e/` | Chromium on pull requests; Firefox and WebKit on `main` (TD-7) | Yes; on `main` it stops promotion |
| Accessibility | @axe-core/playwright (MPL-2.0); NVDA (GPL-2) by hand | WCAG 2.1 AA (PRD PLT-3) on every page the suite visits | `e2e/` | With the end-to-end suite; manual pass before major releases | Serious and critical violations not on the known list (TD-3) |
| Page speed | Lighthouse CI (Apache 2.0), mobile profile | PERF-1 and PERF-2 in the lab | `e2e/lighthouse/` | On each release, against the release stack | Reported; blocks only when a score drops by more than 10 points |
| Load | k6 (AGPL-3.0; run locally, never shipped) | PERF-3 to PERF-7, CAP-1, CAP-2 | `load/` | Before the move to the own server, before each major release, and after changes to hot paths | No; a missed target is an S2 or S3 bug |
| Security | OWASP ZAP baseline scan (Apache 2.0); tests for each fixed threat | Headers, cookies, common web flaws; regressions of fixed threats | `security/`; the threat's tests sit with the code | ZAP before each major release, against a local stack | Findings become bugs with a severity |
| Manual | A checklist (section 9.4) | What automation misses: look and feel, real devices, wording | `docs/` checklist | Before each deploy (TD-5) | Deploy |

### 4.1 Unit and API tests in the services

- **Layout.** `services/<name>/tests/unit/` for code that needs no database, `tests/api/` for route tests, and `tests/conftest.py` for fixtures. CI runs `tests/` where it exists. Every service's dev group has `pytest-asyncio`, `httpx` and `pytest-cov`. Unit tests written before 2026-12-21 are directly in `tests/`; move them when they are next changed.
- **The fixtures** are in one place, `techlearn_common.testing` (`libs/techlearn-common`), a pytest plugin: `api` (the client), `db` (the test's database), `kafka_events` (the fake Kafka), `tokens`, and `overtake` (runs one piece of work just before a chosen database call of another, to test a race at each step). A service loads them with `pytest_plugins = ["techlearn_common.testing"]` in its `tests/conftest.py`, and an API test module sets `pytestmark = pytest.mark.asyncio`. The module ships with the package, but no service imports it.
- **The app under test.** Each API test takes the service's FastAPI app, points its settings at the test databases, and calls it through `httpx.AsyncClient` with an ASGI transport, so no server is started. The lifespan connects to the test MongoDB and Redis.
- **MongoDB and Redis (TD-1).** `docker compose -f tests/compose.test.yml up -d --wait` starts both, on spare ports, with the images of `docker-compose.yml`. CI runs the same file in the job of each service that has API tests, instead of declaring GitHub service containers a second time in `ci.yml`, so there is one definition; it fails if the images differ from production's. The fixtures find them through `TEST_MONGO_URI` and `TEST_REDIS_URL`, which have no default, so a test can't drop a database of a running stack. Unset, API tests are skipped; in CI they fail. Each test gets its own database name and drops it afterwards; Redis is flushed between tests. The service's index creation runs in the fixture, so unique and TTL indexes behave as they do live.
- **Kafka (TD-1).** The shared producer each service configures sends to Kafka and falls back to the `event_outbox` collection. The `kafka_events` fixture replaces its send step with a recorder, never connects, and turns the outbox drain off; with `kafka_events.down = True`, events go to the outbox instead. A test then asserts on the recorded events, for example: publishing emits `tutorial.published` with the version it pinned. Consumers are tested by calling their handler functions with a recorded event.
- **Tokens.** `tokens.user("editor").headers` holds an access token for that role, signed with the service's test key the way auth-svc signs it. `mint_access_token` in the same module is the only place that knows how a token is made.
- **The shared and the copied code.** The token check, the MongoDB connection, the Kafka producer and consumer, logging, the security headers and the health endpoint are in the shared package `libs/techlearn-common` (ADR-0028); its tests run in the package and, through each service's modules that configure it, from every service's folder. A helper that a second service needs goes there with its tests, instead of being copied (CONTRIBUTING, section 5.8).

### 4.2 Unit tests in the frontend

- Vitest, with happy-dom as the browser environment and `@vue/test-utils` for the few components that need it. Scripts: `npm run test`, `npm run test:watch` and `npm run test:coverage`. Built 2026-12-21: `vitest.config.mts`, and tests of the four targets below. A test marked `it.fails` describes a known bug and fails once the bug is fixed, as a reminder to make it an ordinary test.
- First targets: `stores/builder.ts` (undo and redo, local persistence, crash recovery with fake-indexeddb, saving, the editing lock and its heartbeat), `utils/blockMigrations.ts` (every schema version upgrades to the current one), `utils/wcagContrast.ts` (known colour pairs against WCAG's own examples) with `utils/accessibilityChecks.ts` (which background a hero's text is measured against), and `composables/useApi.ts` (one refresh and one retry on a 401, never a loop).
- Components are tested through Playwright, not one by one, unless a component holds logic worth testing alone.

### 4.3 Contract tests

| Contract | How it is checked |
|---|---|
| Every block type the builder can create is accepted by the backend (index requirement) | A Vitest test builds a page tree from `BuilderPalette.vue`'s default props, one block of every type, and writes it to `tests/contracts/palette-page-tree.json`. A pytest test in tutorial-svc validates that file with `models/page_tree.py`. The Vitest test fails if the committed file is out of date, so a new block type can't merge until the backend accepts it. **Built 2026-12-21:** `BuilderPalette.spec.ts` and `test_block_contract.py`; update the file with `npm run test -- -u BuilderPalette` |
| Every API path the SPA calls is routed by Kong, with its methods | Today's checks in `workflow_check.py`, extended to read the paths from the committed OpenAPI files and `kong/kong.yml` |
| The OpenAPI files match the code | The API specification's generator (`scripts/api/`) runs in CI and fails if the committed files would change (API decision A-1). **Built 2026-12-21:** in each service's job, without Docker |
| Search indexes the text-bearing props | A tutorial-svc and search-svc pair of tests: every prop listed in `TEXT_BEARING_PROPS` exists in the palette page tree |

### 4.4 End-to-end tests

- **Where they run.** Inside the stack test's job, after the stack is healthy and the workflow checks have passed, so the stack boots once (TC-3). `scripts/ci/browser-tests.sh` adds the test layer, loads the seed and starts Playwright. [e2e/README.md](../e2e/README.md) says how to run them on a PC and how to write one.
- **HTTPS.** The session cookie is sent over HTTPS only, and WebKit doesn't keep it from a plain `http://localhost`. So the test layer puts HTTPS in front of the stack, as production has it, with a certificate of its own.
- **Engines (TD-7).** Pull requests: Chromium, at 1280 × 800 and on a phone-sized screen (Pixel 7 profile) for reader journeys. A few slow tests, tagged `@main`, wait for the merge. Merge to `main`: all of them, in Firefox and WebKit too, on the release images, before they are promoted to `:main`.
- **Data (TRD TST-4).** Each run starts from an empty database loaded with the seed data in section 7.2, and no test depends on another having run first. Tests that change something create their own tutorial and people for it.
- **Limits.** The limits per address stay on. Each visitor in a test comes from an address of its own, sent as the edge in production sends it.
- **E-mail.** In the test stack, notif-svc sends to Mailpit over STARTTLS with a password, as it must in production; tests read the sign-up and reset codes through Mailpit's API.
- **Live data.** A second Mosquitto container acts as the test broker, with a password; tests publish to it and expect the value in the browser within 2 seconds (LIVE-3).
- **Authenticator codes.** Admins and editors sign in with a second factor (TRD SEC-9, ADR-0031). The smoke admin and editor have a known secret (`scripts/ci/seed_smoke_users.py`, RFC 6238's test secret), and scripts work the codes out with the standard library, as `scripts/ci/workflow_check.py` does. A code works once per account, so a script that signs in as the same person twice within 30 seconds waits for the next code. Nothing turns the requirement off for tests.
- **Failures (TRD TST-4).** Traces, screenshots and video are kept as CI artifacts for 14 days. A failed test is retried at most twice in CI; a test that passes only on a retry is reported as flaky (section 8.3).
- **Known faults.** A test of a case that fails today carries out its steps up to the fault and expects the failure from there (`test.fail`, with the finding's ID). Once the fault is fixed the test fails, until the mark is taken out.
- **Production check (TD-5).** Tests tagged `@prod` are read-only and need no account: the home page, a published tutorial, search, the sign-in page, the live-data WebSocket, the API's public answers and the security headers. They run from the owner's PC against production after each deploy (`npm run test:prod` in `e2e/`).

### 4.5 Accessibility

- Every page and dialog the suite opens is checked with axe-core for WCAG 2.1 A and AA rules (TD-3).
- `e2e/a11y-known.json` lists the violations allowed for now: rule, page and the Design Brief finding it belongs to (for example DES-1 for contrast, DES-7 for hidden focus). A violation not on the list fails; an entry that no longer occurs must be deleted, so the list only shrinks.
- Before each major release, someone checks the main journeys with the keyboard alone and with NVDA on Windows, and records the result in the release's issue.

### 4.6 Load tests

| Scenario | Target | From |
|---|---|---|
| Reading: home, track pages, tutorials, `/media` | API reads p95 ≤ 300 ms and p99 ≤ 500 ms; ≤ 1% 5xx | PERF-3, PERF-6 |
| Writing: page-tree saves, progress updates | p95 ≤ 1 s | PERF-4 |
| Search with 10,000 tutorials seeded | p95 ≤ 500 ms | PERF-5, CAP-2 |
| 500 readers, each with an open WebSocket, while a test broker publishes | Messages reach readers within 2 s at p95; PERF-3 still met | PERF-7, CAP-1 |
| Video processing | ≤ 2 minutes per minute of 1080p video | PERF-8 (timed from asset timestamps, not k6) |

k6 scripts live in `load/`. They run against a local stack for regressions, and against the own server before the move (Infrastructure section 9.1), never against production while readers are on it. A target missed is filed as a bug: S2 if a main journey slows beyond the target, S3 otherwise.

---

## 5. Critical modules and coverage

These modules hold the rules where a bug loses data, exposes data or publishes the wrong content. CI enforces at least 90% branch coverage over each service's critical files, and Vitest per-file thresholds for the frontend ones (TD-2). Overall coverage is reported in the job's summary but doesn't block.

**Until the tests exist (P1-21), CI enforces a floor**: the coverage measured on 2026-12-21, rounded down, in `tests/coverage-critical.toml` (`scripts/ci/coverage_gate.py` checks it). A pull request may raise a floor, never lower it. The figure is coverage.py's, statements and branches together; Vitest's is branches alone.

| Critical files of | Floor | Target |
|---|---|---|
| auth-svc, tutorial-svc, asset-svc, settings-svc, search-svc, shop-svc, user-svc, mqtt-svc, the shared package (`techlearn_common.audit`, `.events`, `.consumer`, `.auth`, `.logs`, `.emails`, `.indexes`, `.schemas`) | 90% | Met |
| `stores/builder.ts`, `utils/blockMigrations.ts`, `utils/wcagContrast.ts`, `utils/accessibilityChecks.ts`, `composables/useApi.ts` | 90% | Met |

| Module | Why it is critical | Tests must cover |
|---|---|---|
| `tutorial-svc/routers/publishing.py` | Who may move a tutorial between states, and which version readers get (ADR-0009) | Every allowed and refused transition for every role; the pinned version; push-live |
| `tutorial-svc/models/page_tree.py` | What content is accepted | Every block type; unknown types refused (422); size and nesting limits (16 MB, 150 levels) |
| `tutorial-svc/routers/locks.py` | One editor at a time | Take, heartbeat, expiry, release, force-release; two editors racing |
| `tutorial-svc/utils/access.py` and `routers/versions.py` | Who can see drafts; restore without losing history | Every role against every status; restore creates a new version |
| `auth-svc/utils/sessions.py`, `utils/jwt.py` and the sign-in, refresh and lockout code in `routers/auth.py` | Accounts and sessions | Rotation, refreshes at the same moment, replay answered with the replacement for 30 seconds and ending the session after, the 7- and 30-day limits, everything that ends sessions, lockout after 10 failures in 15 minutes, codes and their attempt limits |
| `tutorial-svc/utils/retention.py` | Versions deleted for good, every night | A named, reviewed, approved or published version is never deleted, also when it is pinned during the run; versions from before the pins are left alone; one worker a night |
| `user-svc/utils/erasure.py` | Personal data erased, once and for good | What is left of an account and of everything linked to it; each step interrupted, then finished; twice at once |
| `utils/auth.py` in every service | Every request's identity | Expired, wrong type, wrong key, missing `sub`: one shared test set (section 4.1) |
| `search-svc/kafka/extract.py` | What readers can find | Every text-bearing prop; unpublished text never indexed |
| `asset-svc/utils/storage_refs.py`, `services/usage.py` and the upload checks in `routers/assets.py` | Files kept or deleted; what may be uploaded | Shared files survive one owner's delete (DATA-1); a file is in use wherever its ID is saved; types decided by content, not name; size limits |
| `techlearn_common.audit`, which every service with admin actions records them with | No action without a trace; no values or personal data in an entry | MongoDB down or slow → tried again, then the whole entry in the log; stored once; the task cancelled; only changed fields, by name |
| `techlearn_common.events`, the producer every publishing service configures in `kafka/producer.py` | Events not lost; secrets not kept (DATA-22) | Kafka down → outbox; drain with lease; expiry of secrets in queued events |
| `techlearn_common.consumer`, which runs the handlers of notif-svc, search-svc and tutorial-svc | Events not lost; secrets not kept (DATA-22) | Commit after handling; retries, then a dead letter without secrets; Kafka down or lost |
| `techlearn_common.logs`, the log format of every service | No secrets or personal data in a log line | Secret fields, addresses with passwords, e-mail addresses and query strings, in messages, fields and tracebacks; uvicorn's and Celery's own lines |
| Stored documents (`techlearn_common.schemas`) | A service stores a document that doesn't fit its collection's schema | Checked at the end of every API test, for each document the service made. After the stack smoke test and the browser tests, `scripts/data/check_documents.py` checks the whole database, seeds included |
| Seeders in shop-svc and settings-svc | Startup in two workers at once | Two seeders racing leave one copy and no error; a later start changes nothing an admin has changed or removed; a start that stopped half-way; indexes made over existing data |
| `frontend/src/stores/builder.ts` | Authors' unsaved work | Undo, redo, persistence, crash recovery, lock heartbeat |
| `frontend/src/utils/blockMigrations.ts` | Old tutorials still open | Each schema version to the current one; idempotent |
| `frontend/src/utils/wcagContrast.ts`, `accessibilityChecks.ts` | The contrast checks authors and the Theme page rely on | WCAG's example pairs; edge colours; the background each kind of hero gives its text |
| `frontend/src/composables/useApi.ts` | Every request and token refresh | One refresh then retry on 401; no loop; failure signs out |

A pull request that adds a module of this kind adds it to the list, and a Python one to `tests/coverage-critical.toml` with `# pyright: strict` as its first line: pyright checks these modules in strict mode ([Contributing](CONTRIBUTING.md) section 5.1), and CI fails if the line is missing. A module leaves the list only by a reviewed change to this document.

---

## 6. End-to-end journeys

The Playwright suite covers every live or partial PRD journey (TRD TST-1). The journeys are written in three waves (section 11). "Phone" means the journey also runs on a phone-sized screen.

| ID | Journey | PRD | Roles | Phone | Wave |
|---|---|---|---|---|---|
| J-1 | Read without an account: home, banners, tracks, a tutorial, place remembered on the device; page titles; no requests to other sites | READ-1, 2, 3, 5, 6; LRN-1; PLT-1, 4 | Anonymous | Yes | 1 |
| J-2 | Sign up with an e-mail code, sign in, stay signed in after a reload, sign out | ACC-1, 3; NTF-7 | Anonymous → student | Yes | 1 |
| J-3 | Reset a password with a code; lockout after repeated failures | ACC-4, 5 | Student | | 1 |
| J-4 | Create a tutorial from each entry point and build it with one block of every type; save, reload, preview; the limits of embed and simulation frames | BLD-1, 2, 3, 7, 10; BLK-1; PLT-2 | Author | | 1 |
| J-5 | Review: submit, request changes, resubmit, approve, publish; readers see only the reviewed version; unpublish; archive | PUB-1, 2, 3, 4, 6; NTF-1 to 4 | Author, editor, admin, anonymous | | 1 |
| J-6 | Push a fix live without review | PUB-5 | Editor | | 1 |
| J-7 | Editing locks: a second editor sees who holds it; an admin force-releases it | BLD-9; ADM-5; NTF-5 | Author, editor, admin | | 1 |
| J-8 | Versions: history, compare, restore | BLD-8 | Author | | 2 |
| J-9 | Undo and redo; unsaved work comes back after the tab crashes | BLD-6, 7 | Author | | 2 |
| J-10 | Block styles and a tutorial theme; the contrast warning | BLD-4, 5, 11 | Author | | 2 |
| J-11 | Uploads: an image is optimised; a short video is processed and its notification arrives; the admin's size limit; a PDF; a YouTube embed; the library's tags, usage, trash and restore | MED-1 to 6; NTF-6 | Author, admin | | 2 |
| J-12 | Learning: progress on two devices, the profile list, quizzes, polls, flashcards and procedures; what a signed-out reader can do | LRN-2 to 7 | Student, anonymous | Yes | 2 |
| J-13 | Search with filters | READ-4 | Anonymous | Yes | 2 |
| J-14 | Live data: an admin adds the test broker; an author places a chart and a value; a reader sees the latest value, then an update within 2 s | LIVE-1 to 5 | Admin, author, anonymous | Yes | 2 |
| J-15 | Administration: people and roles, invitations, self sign-up on and off, theme, site name and banners, tracks, the workflow record, usage figures | ADM-1 to 4, 6; ACC-2, 8; PUB-7 | Admin | | 3 |
| J-16 | The shop: browse and filter, from a part to its tutorials; products and stock | SHOP-1, 2, 4 | Anonymous, admin | Yes | 3 |
| J-17 | Profile editing | ACC-6 | Student | | 3 |
| J-18 | Series: create one with a draft and a published tutorial, order them, submit, approve, publish; readers see the parts that aren't published as coming soon, the series bar and previous/next on each tutorial, and the series on the home page and in search | SER-1 to SER-10 | Author, editor, admin, anonymous | Yes | 2 |
| Later | Notifications bell (APD F-1), shared poll results, page previews for search engines (READ-6) | | | | When each is built |

Every journey asserts the result a person would see, not only the absence of errors. Each page visited is also checked by axe (section 4.5). The step-by-step cases each journey automates are in the [test cases](testing/README.md#6-coverage-of-the-prd); a test's title starts with its case ID.

---

## 7. Test data and environments

### 7.1 Environments

| Level | Environment | Data |
|---|---|---|
| Unit | The CI runner or a developer's machine | Built in each test |
| API | The service in-process; MongoDB and Redis as containers | An empty database per test, plus fixtures |
| Contract | The CI runner | Committed files in `tests/contracts/` |
| Stack and end-to-end | The production layers on the CI runner, with Mailpit and a test broker added by a test layer, `docker-compose.test.yml` | The seed in section 7.2, loaded into an empty database |
| Load | A local stack, or the own server before the move | A larger seed: 10,000 tutorials for CAP-2 |
| Manual pass | A local stack running the release images (`stack-smoke-test.sh pull` with `KEEP_STACK=1`), with the test layer and the seed added ([e2e/README.md](../e2e/README.md)) | The seed in section 7.2 |
| Production check | Production, read-only | Live published content |

There is no staging environment (TRD section 8). Nothing writes test data to production.

### 7.2 The seed

One script, `tests/seed/seed.py`, loads the same data for the stack test, the end-to-end suite and the manual pass. It extends today's `seed_smoke_users.py`.

| Data | Contents |
|---|---|
| Users | One active user per role (admin, editor, author, viewer, student), plus an inactive one and an invited one, with known passwords. The admin and editor have a known authenticator secret (SEC-9); one editor has none, to test setting it up |
| Tutorials | One in each status (draft, in review, approved, published, archived), with a short page tree; one published tutorial with every block type |
| Tracks and settings | Two tracks; a theme; the five home-page banner slides (the settings service accepts exactly five) |
| Media | A small PNG, a 5-second MP4 and a one-page PDF, committed under `tests/seed/files/` |
| Live data | The test broker registered as an active broker, with a test topic |
| Shop | Three products, one out of stock, one linked to a published tutorial |
| For the test cases | A second student; more published tutorials than fit on one Learn page; page trees saved at each older schema version; a damaged video and a large photo ([test cases](testing/README.md#43-the-seed)) |

Passwords and keys in the seed are for the throwaway stack only and are marked as test values, so the secret scanner can be told to ignore them.

---

## 8. Bugs and their severity

### 8.1 Severity

| Severity | Meaning | Examples | Response |
|---|---|---|---|
| **S1** Critical | Data lost or corrupted; a security hole (accounts taken over, personal data exposed); the site or sign-in down for everyone | Restoring a version deletes others; a student can publish; uploads overwrite each other | Roll back or fix at once; blocks every deploy |
| **S2** High | A main journey broken with no workaround (reading, signing up or in, building and saving, review and publishing, uploads, live data); readers shown unreviewed content; a TRD target missed on a main journey | Save reports success but saves nothing (APD FLOW-3); a WebSocket never reconnects | Blocks deploy; fixed before the next release |
| **S3** Medium | A feature broken with a workaround; a minor journey broken; one WCAG AA failure on one page | A filter ignores one tag; a dialog loses focus on close | May ship with an issue; scheduled within the next few releases |
| **S4** Low | Cosmetic or wording; small layout faults | Truncated label on one screen size | Backlog |

The Security and Threat Model's High threats, once realised, are S1. A confirmed security bug is not filed as an issue. It is recorded in the Security and Threat Model (the threat's row says it is confirmed and links the report that showed it) and in that test report, and its fix is a roadmap item. GitHub offers no security advisories in private repositories (removed 2024-02-15), so this replaced them on 2026-12-17 (TC-9).

### 8.2 Recording

Bugs are GitHub Issues with the labels `bug` and one of `S1` to `S4`, plus `a11y`, `flaky` or `load` where they apply. The issue names the release (`vX.Y.Z`, or the `sha-…` images for a change not yet released) and the journey or requirement affected. A bug fix's pull request links its issue and includes the test that fails without the fix (TD-6).

### 8.3 Flaky tests

A test that passes only on a retry is reported in the run's summary and gets a `flaky` issue. If it flakes twice in a week it is quarantined: tagged `@quarantine`, still run and reported, but no longer blocking. A quarantined test is fixed or deleted within two weeks; quarantine is never a place to keep tests.

---

## 9. When a change may merge, release and deploy

### 9.1 Before a merge (pull request)

- ruff (lint and format), pyright, ESLint and Prettier, vue-tsc, the Vite build, gitleaks, and the dependency scan pass ([Contributing](CONTRIBUTING.md) section 4.5).
- Unit, API, shared auth and contract tests pass, and the critical modules keep 90% branch coverage (TD-2).
- The stack test, the workflow checks and the Chromium end-to-end suite pass, including axe on every visited page (TD-3, TD-7); on `main` the fault test too.
- The pull request includes tests for what it changes, or a reviewer's written waiver (TD-6).
- Documentation-only pull requests skip the service, frontend, stack and end-to-end jobs (Infrastructure ID-3); ruff and gitleaks still run.

### 9.2 Before a release is promoted (merge to `main`)

- Everything above, on the images built for the release.
- The end-to-end suite in Firefox and WebKit passes (TD-7). A failure stops the images from being tagged `:main`; the fix goes in by pull request.
- Trivy finds no Critical or High vulnerability with a fix in the release images (Security SC-9).
- Lighthouse runs and its scores are recorded with the release.

### 9.3 Before a deploy (TD-5)

- The release's images passed 9.2.
- No open S1 or S2 bug affects the release, whether or not the release introduced it. A bug whose fix is in the release stops counting once the fix is merged and re-tested on the release's images; it is marked Fixed only after the deploy.
- The manual pass (9.4) is done on a local stack running the release images, pulled from GHCR with the PC's read-only token (deployment.md RB-4, section 5.1), and recorded in the release's issue.
- For a major release: the manual keyboard and NVDA pass (TD-3), a k6 run (TD-4) and a ZAP baseline scan, with no new S1 or S2 findings.

### 9.4 The manual pass

About 30 minutes, with the seed data, in Chrome on a computer and on a real phone:

1. Read a published tutorial without an account, on the phone.
2. Sign up with an e-mail code (read it in Mailpit), sign out, sign in.
3. As an author, create a tutorial, add a few blocks of different kinds, style one, save, preview.
4. Upload an image and a short video; wait for the video to be ready.
5. Submit; as an editor, request changes, then approve; as an admin, publish; read it as a reader.
6. Place a live-data block on the test broker and watch a value arrive.
7. As an admin, change a setting or banner and see it on the home page.
8. Look at anything this release changed, and at its pull requests' notes.

The pass, the other cases a release must run, and their results are recorded in the release's `release-test` issue ([test plan](testing/README.md#5-the-release-test)). Anything found is filed with a severity; an S1 or S2 stops the deploy.

### 9.5 After a deploy

- The `@prod` Playwright tests run from the owner's PC against production (section 4.4). A failure means rolling back to the previous tag (TRD AVL-4: within 15 minutes).
- The uptime and Healthchecks.io checks stay green (Infrastructure section 12).

---

## 10. Run times and CI minutes

Estimates, to check against real runs once the suites exist:

| Run | Today | With this strategy |
|---|---|---|
| A pull request that changes code | About 21 billable minutes | About 35 to 40: API tests add about a minute per service for the database containers; Chromium end-to-end and axe about 8 to 13 minutes inside the stack job |
| A merge to `main` (release) | About 30 | About 65 to 80: Firefox and WebKit add about 25 to 35 minutes |
| A documentation-only pull request | About 21 | About 2 (Infrastructure ID-3) |

Measured on a PC, one test at a time (2026-12-23): Chromium with the phone 13 minutes, Firefox 16, WebKit 30. CI runs two at a time; its first runs show what that takes there, and correct the table.

The journeys of wave 2 (2026-12-24, on a PC, two tests at a time) add about 7 minutes to a pull request's run: 64 tests with 14 minutes of work. The six tagged `@main` would add another minute.

The fault test (2026-12-25, one part at a time) adds 7 minutes for its fourteen parts, on `main` only, and up to 40 on a busy PC.

The whole suite on the same PC, less busy (2026-12-25): Chromium with the phone 19 minutes and Firefox 18, two tests at a time; WebKit 52, one at a time.

A month like the one in Infrastructure section 14 (15 code pull requests, 15 merges, about 12 Dependabot pull requests, 10 documentation pull requests) comes to about 2,100 minutes for TechLearn. The free 2,000 minutes and the $10 budget (about 1,650 more) are shared with the account's other private repositories, one of which used about 2,700 minutes in December. CI can therefore still stop near the end of a busy month. The first month's real figures decide whether the budget or the suite changes (section 14).

---

## 11. Order of work

| Step | Work | Why first |
|---|---|---|
| 1 | **Done 2026-12-21 (P1-20).** Test tooling: pytest-asyncio, httpx, coverage in each service; Vitest in the frontend; the API test fixtures (section 4.1); MongoDB and Redis in CI | Everything else needs it |
| 2 | Unit and API tests for the publishing workflow, page-tree validation, locks and access | They decide what readers see |
| 3 | Sign-in, refresh, lockout and the shared token tests | Accounts and sessions; Security SD-1 will change this code |
| 4 | **Done 2026-12-21 (P1-20).** The block-type contract test and the OpenAPI drift check | Cheap, and catches a 422 on save before authors do |
| 5 | **Done 2026-12-22 (P1-22).** Playwright, Mailpit, the test broker, the seed script; wave 1 journeys (J-1 to J-7) in Chromium, with axe and the known-problems list | The journeys that lose work or publish the wrong thing |
| 6 | **Done 2026-12-22 (P1-22).** Firefox and WebKit on `main`; the `@prod` tests; the manual checklist in the release template | The release and deploy gates (TD-5, TD-7) |
| 7 | **Done 2026-12-24 (P1-21, P2-21).** Frontend unit tests: builder store, migrations, contrast, `useApi` | Authors' unsaved work |
| 8 | **Done 2026-12-25 (P2-21).** The fault test (AVL-5) | Readers keep reading when a part is down |
| 9 | **Wave 2 (J-8 to J-14) done 2026-12-24 (P2-21).** Then wave 3 | The rest of TST-1 |
| 10 | k6 scenarios, before the move to the own server | CAP-1 sizes the own server (Infrastructure section 9.1) |

---

## 12. The existing scripts

| Script | What it does | Plan |
|---|---|---|
| `scripts/ci/stack-smoke-test.sh`, `workflow_check.py`, `seed_smoke_users.py` | The stack test and workflow checks | Keep. **Done 2026-12-22:** the seed is `tests/seed/seed.py`, which makes its users with `seed_smoke_users.py`, and Playwright runs after the workflow checks. The fault test (`e2e/tests/faults.spec.ts`) runs after the browser tests |
| `scripts/baseline_load_test.js` (autocannon) | HTTP-only load test against a "staging" address that doesn't exist | **Done 2026-12-17:** replaced by k6 in `load/` (TD-4) and deleted, with `scripts/package.json` |
| `scripts/verify_ws_fanout.py` | Checks that a Redis message reaches WebSocket clients, on two workers, and nowhere else. Uses the ticket since PR #16; run it inside the stack's network (Verification Reports section 4) | Fold into the k6 WebSocket scenario and journey J-14, then delete |
| `scripts/verify_r2.py` | Checks the R2 storage backend and CDN URLs | Keep until media moves to R2 (TRD CAP-3); then an API test with a test bucket replaces it |
| `scripts/verify_pydantic_bodies.py` | Checks request bodies against the Pydantic models. Overwrites the theme and banners, so since 2026-12-17 it refuses production and, without `--allow-remote`, any address but localhost | Superseded by the API tests; delete when they cover the same routes |
| `scripts/verify_prod_readonly.sh` (added 2026-12-17) | Read-only checks of a deployed copy: health, headers, the public API, a published tutorial, `/media/`, WebSocket handshakes, the certificate | The `@prod` tests cover the same checks since 2026-12-22 (TD-5, P1-22), except the certificate's end date. Delete it once they have run against production after a deploy |
| `scripts/_verify_all.py` | Looks for strings in source files to confirm old "Fix N" changes are present | Delete: it checks text, not behaviour (QA-2) |

---

## 13. Findings

| ID | Severity | Finding |
|---|---|---|
| QA-1 | High | No unit, API or browser tests exist. **2026-12-21:** the tools and the first unit and API tests exist; the critical modules (P1-21) are still open. **2026-12-22:** the browser tests cover journeys J-1 to J-7 (P1-22). **2026-12-24:** and J-8 to J-14 (P2-21); wave 3 is still open. Only imports, routes and a few end-to-end API paths are checked, so most rules in the services and everything in the browser can break unnoticed |
| QA-2 | Low | `scripts/_verify_all.py` reports "verified" by finding strings in source files. A passing run doesn't mean the behaviour works |
| QA-3 | Medium | No speed or capacity target in the TRD has been measured. The load test script points at a staging server that doesn't exist and can't open WebSockets. **2026-12-17:** the k6 scenarios exist in `load/` and ran once on a local copy of the shared server (Performance and Security Test Reports); the own server is still to be measured (P1-18) |
| QA-4 | Medium | The frontend has no test runner, and the services' only dev dependency is pytest, so nobody can add a test without first setting up tooling. **Fixed 2026-12-21 (P1-20)** |
| QA-5 | Low | No severity scale, labels or release checklist exist, so "safe to deploy" depends on memory. **Fixed 2026-12-22 (P1-22):** the scale is in section 8, and `.github/ISSUE_TEMPLATE/release-test.md` holds the checklist |
| QA-6 | Medium | Bugs a browser test would catch are already in the product (APD FLOW-3: Save saves nothing after creating a tutorial from Home). **2026-12-22:** the first run found more: TPF-6 to TPF-12 of the [test plan](testing/README.md#10-findings) and DES-17 to DES-19 of the Design Brief |

---

## 14. Follow-ups for other documents

| Document | Change | Owner |
|---|---|---|
| [TRD](TRD.md) TST-3 | Pull requests run the suite in Chromium; Firefox and WebKit run on every merge to `main` and stop the release when they fail (TD-7). TST-2 still holds: every test runs in all three engines before a release | The TAD session (owner of the TRD) |
| [TRD](TRD.md) section 12 | The Test Strategy now exists; TST-4's admin authenticator secret exists since SEC-9 was built | Same |
| Infrastructure Plan section 14 | The minutes estimate grows to about 2,100 a month for TechLearn (section 10); review the budget after the first full month | This strategy's author |
| deployment.md | The deploy check becomes the `@prod` Playwright run; the manual pass is a pre-deploy step | Whoever builds the `@prod` tests |
| [CLAUDE.md](../CLAUDE.md) "Checks" | New commands (`npm run test`, the API test containers, Playwright) once they exist | Done 2026-12-22 |
| [Design Brief](DESIGN_BRIEF.md) | Its accessibility findings become entries in `e2e/a11y-known.json` until fixed | Done 2026-12-22, with three new findings (DES-17 to DES-19) |

---

## 15. Defaults chosen while writing

Each can be changed; none was asked about.

| ID | Default |
|---|---|
| TC-1 | Test files: `services/<name>/tests/{unit,api}/`, `libs/techlearn-common/tests/`, `tests/contracts/`, `tests/seed/`, `frontend/src/**/*.spec.ts`, `e2e/`, `load/`, `security/` |
| TC-2 | Frontend unit tests use happy-dom (MIT) rather than jsdom, and fake-indexeddb for the builder's local storage |
| TC-3 | The end-to-end suite runs inside the stack test's job, after the workflow checks, so the stack boots once per run |
| TC-4 | Mailpit catches e-mail in the test stack; a second Mosquitto with a password is the test broker; both come from a test-only Compose layer |
| TC-5 | The phone-sized screen is Playwright's Pixel 7 profile; the desktop is 1280 × 800 |
| TC-6 | Lighthouse runs on each release and blocks only when a score drops by more than 10 points from the previous release |
| TC-7 | OWASP ZAP's baseline scan runs before each major release against a local stack |
| TC-8 | Flaky tests are quarantined after two flakes in a week, and fixed or deleted within two weeks |
| TC-9 | Security bugs are reported through GitHub's private security advisories, not ordinary issues. **Changed 2026-12-17 by the owner:** GitHub has no advisories for private repositories, so a confirmed security bug is recorded only in the Security and Threat Model and the test report, with its fix on the roadmap; never in an issue (section 8.1) |
| TC-10 | A "major release" is a `vX.0.0` tag, or any release the product owner calls one |

---

## 16. Coverage of the index's requirements

| The index asks for | Where |
|---|---|
| What exists | Sections 3, 12 |
| Unit tests per service: publishing transitions, lock logic, page-tree validation, search text extraction, seeders | Sections 4.1, 5 |
| API tests with a test MongoDB and Redis | Section 4.1 (TD-1) |
| Frontend unit tests (Vitest) for the builder store, block migrations and the contrast checker | Sections 4.2, 5 |
| End-to-end tests for every live PRD journey in three engines, against the whole stack (TST-1 to TST-4) | Sections 4.4, 6 (TD-7) |
| A check that every block type the frontend creates is accepted by the backend | Section 4.3 |
| Coverage targets | Section 5 (TD-2) |
| Test data | Section 7 |
| Defect severity definitions | Section 8 |
| Pass/fail criteria before merge and before deploy | Section 9 |
