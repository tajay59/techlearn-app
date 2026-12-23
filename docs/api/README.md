# TechLearn: API and Event Specification

| | |
|---|---|
| **Product** | TechLearn: interactive engineering tutorials ([PRD](../PRD.md)) |
| **Owner** | tajay59 |
| **Document status** | Draft 1, 2026-12-16. Records the product owner's decisions of 2026-12-16 (section 13). No questions remain open |
| **Contract version** | 0.8.0: the API and events as built for TechLearn 0.12.0. 1.0.0 is planned (section 11) |
| **Describes** | `main` at `07cb12e` (2026-12-16, PR #16). Written from the code, with every route checked against `kong/kong.yml`. PR #22 (open) changes no route or event |
| **Related** | Documentation index #5 · TAD · [Data Schema](../DATA_SCHEMA.md) · [TRD](../TRD.md) · [CLAUDE.md](../../CLAUDE.md) · [EngSpec v2](../../TechLearn_EngSpec_v2_final.md) §21 |

This folder is the contract for everything TechLearn's services accept and send: every HTTP endpoint, every Kafka event, the Redis channels that carry live messages, the two WebSockets, the video progress stream and MQTT. It is for developers of the services and the SPA, for QA, and for anyone who will integrate with TechLearn later.

Where this folder and the code disagree, the code is right and this folder is out of date. A pull request that changes a route, a request or response shape, an event or a channel updates this folder in the same pull request (section 3).

## Contents

1. [Files](#1-files)
2. [At a glance](#2-at-a-glance)
3. [How the files are made](#3-how-the-files-are-made)
4. [Conventions](#4-conventions)
5. [Errors](#5-errors)
6. [Authentication and roles](#6-authentication-and-roles)
7. [Rate limits](#7-rate-limits)
8. [Services](#8-services)
9. [Events and real time](#9-events-and-real-time)
10. [Change policy](#10-change-policy)
11. [Contract 1.0.0](#11-contract-100)
12. [Findings](#12-findings)
13. [Decisions and defaults](#13-decisions-and-defaults)
14. [Coverage of the index's requirements](#14-coverage-of-the-indexs-requirements)

## 1. Files

| File | What it is | Made by |
|---|---|---|
| [ENDPOINTS.md](ENDPOINTS.md) | Every HTTP operation on one page: method, path, summary, roles, rate limit | Generated |
| `<service>.openapi.yaml` (9 files) | OpenAPI 3.1 for one service: every route with its parameters, request body, responses, roles, rate limit and the code behind it | Generated from the code plus a supplement |
| [supplements/](supplements/) | What the code doesn't say: roles, access rules, error responses, and the response shape of routes without a response model | Written by hand |
| [events.asyncapi.yaml](events.asyncapi.yaml) | AsyncAPI 3.1: Kafka topics, Redis channels, WebSockets, the video progress stream, MQTT | Written by hand |
| [CHANGELOG.md](CHANGELOG.md) | Every change to the contract, by version | Written by hand |
| [REFERENCE.md](REFERENCE.md) | The generated reference: how to read it, keep it current and publish it (documentation index #14) | Written by hand |
| README.md (this file) | Conventions, authentication, change policy, findings, decisions | Written by hand |

The OpenAPI files: [auth-svc](auth-svc.openapi.yaml) · [user-svc](user-svc.openapi.yaml) · [tutorial-svc](tutorial-svc.openapi.yaml) · [asset-svc](asset-svc.openapi.yaml) · [settings-svc](settings-svc.openapi.yaml) · [search-svc](search-svc.openapi.yaml) · [mqtt-svc](mqtt-svc.openapi.yaml) · [notif-svc](notif-svc.openapi.yaml) · [shop-svc](shop-svc.openapi.yaml).

Open them with a viewer that runs on your own machine, not by pasting them into an online editor. [REFERENCE.md](REFERENCE.md) says how, how the files are kept in step with the code, and how they are published with contract 1.0.0.

## 2. At a glance

| | |
|---|---|
| Services with an HTTP API | 9 |
| HTTP operations | 127: 119 reached through Kong, 8 internal (the health checks of every service except tutorial-svc) |
| Operations that need no sign-in | 34, nine of them health checks |
| Kafka topics | 22: 13 with a consumer, 9 without (API-16); 3 of them never actually sent (API-1) |
| Kafka consumer groups | 3: `tutorial-svc`, `search-svc`, `notif-svc` |
| Redis pub/sub channel patterns | 4 |
| WebSockets | 2: `/ws/notifications` (ticket), `/ws/mqtt` (published topics; any topic with an author's ticket) |
| Server-sent event streams | 1: video transcoding progress |
| Findings | 29 (section 12): 1 high, 8 medium, 20 low |
| Decisions | 8, all of 2026-12-16 (section 13) |

## 3. How the files are made

Decision A-1 (2026-12-16): the OpenAPI files are generated from the code and a reviewed supplement per service, so that they can't drift from the routes; the event file is written by hand.

**OpenAPI.** For each service, `scripts/api/export_openapi.py` runs inside the service's own Docker image and prints FastAPI's `app.openapi()`. `scripts/api/build_openapi.py` then merges in [supplements/_common.yaml](supplements/_common.yaml) and the service's supplement, and adds the rate limit and route from `kong/kong.yml`. The build stops with an error when:

- a route has no supplement entry, or a supplement entry has no route;
- Kong doesn't route an operation to its service, unless the supplement marks it `internal`;
- a supplement gives a response or request shape that the code already declares (the code wins, so the entry must go);
- a reference points nowhere, or two schemas have the same name.

```sh
scripts/api/build-all.sh            # rebuild the nine files and ENDPOINTS.md (needs Docker)
CHECK=1 scripts/api/build-all.sh    # only check: fails and shows the difference if a file is out of date
```

The files describe the code at `07cb12e`. Run the build on a branch that contains that commit: the `docs/prd` branch, where this folder was written, has older services and an older `kong.yml`.

As routes gain Pydantic response models in the code, their response entries in the supplements are deleted (API-5). CI runs the check on every pull request, in each service's job and without Docker (since 2026-12-21); whoever changes a route runs the build and commits the result.

**AsyncAPI.** [events.asyncapi.yaml](events.asyncapi.yaml) is written from the producers and consumers in the code, which name their topics in one place each (`kafka/producer.py`, `kafka/consumer.py`). It was validated with the official parser, `@asyncapi/parser` 3.6.6, with no errors, warnings or hints.

**Extensions** used in the files: `x-roles` (the role check in the code; `anyone` needs no sign-in, `signed-in` is any role), `x-access` (further rules, such as "the author only"), `x-kong-route` and `x-rate-limit` (from `kong/kong.yml`), `x-internal` (Kong doesn't route it), `x-source` (the function behind it), `x-consumer-group` and `x-status` (events).

## 4. Conventions

These describe contract 0.8.0, the code as built. Section 11 lists what changes in 1.0.0.

### 4.1 Base URL and routing

| Environment | Base URL |
|---|---|
| Production | `https://tutorials.yanacreations.com` |
| Development | `http://localhost:5173` (Vite proxies `/api`, `/media` and `/ws/` to Kong on port 8000) |

- Every API path starts with `/api/v1`. Files are served at `/media/{asset_id}`.
- nginx passes `/api/` and `/media/` to Kong, which routes by path prefix to a service (section 8). Kong doesn't check tokens; each service does (section 6).
- A path that no Kong route matches gets Kong's own `404` (`{"message": "no Route matched with those values"}`), even if a service has the route. A method missing from the route's `methods` list gets the same 404.
- The WebSockets (`/ws/notifications`, `/ws/mqtt`) go from nginx straight to tutorial-svc, bypassing Kong and its rate limits.

### 4.2 Requests and responses

- Request and response bodies are JSON in UTF-8. Uploads are `multipart/form-data`. `/media/{asset_id}` returns the file, and the progress stream returns `text/event-stream`.
- Every response carries the security headers set by the shared `SecurityHeadersMiddleware` (`techlearn_common.web`).
- The API and the SPA share one origin, so there is no CORS.
- Clients must ignore response fields they don't know. Fields are added without notice (section 10).

### 4.3 Identifiers

| What | Format | Example |
|---|---|---|
| Most records (users, tutorials, versions, tracks, products, brokers, notifications) | MongoDB ObjectId: 24 lower-case hex digits | `675f9a1c2b3e4d5f6a7b8c9d` |
| Files (`assets`) | UUID | `3f2b8c1e-9d4a-4e6b-8f0c-2a7d5e1b9c34` |
| Published tutorials, for readers | Slug | `/api/v1/tutorials/by-slug/esp32-temperature-logger` |

An ID that isn't well formed should be a `404`. Today it is a `404` in tutorials, a `400` in the shop, a `422` for font pairings and a `500` in user-svc, progress, tracks, MQTT brokers and auth (API-6).

### 4.4 Timestamps

The convention (C-4): RFC 3339, in UTC, with the offset, for example `2026-12-16T14:02:11Z`. Responses don't follow it yet. Times read back from MongoDB have no offset (`2026-12-16T14:02:11.482000`), and the cached list of published tutorials writes them with a space (`2026-12-16 14:02:11`). A browser reads a time without an offset as local time, so the SPA shows them 5 hours off in Jamaica (API-2). Times that a service creates and sends straight away (notifications, MQTT values) do carry `+00:00`.

### 4.5 Pagination

Four styles are in use, and seven lists have no paging at all (API-8):

| Style | Used by | Request | Response |
|---|---|---|---|
| Page, with page count | Published tutorials | `page`, `per_page` (default 20, max 100) | `{data: [...], meta: {total, page, per_page, pages}}` |
| Page, no page count | Search | `page`, `per_page` (default 20, max 100) | `{data: [...], meta: {total, page, per_page}}` |
| Page, other names | Shop products | `page`, `page_size` (default 20, max 100) | `{items: [...], total, page, page_size, pages}` |
| Cursor | Asset library | `cursor`, `limit` (default 50, max 100) | `{items: [...], next_cursor, total}` |
| None: the list stops at a fixed size without saying so | Users (200), all tutorials (200), versions (50), progress (200), notifications (50), trash (200), MQTT brokers (100) | | A bare array |

Decision A-6 makes the first style the only one in 1.0.0 (section 11).

### 4.6 Health

Every service has `GET /api/v1/health`. It pings the service's dependencies and answers `200` with `{"service": "...", "status": "ok", "checks": {"mongodb": "ok", ...}}`, or `503` with `"status": "degraded"` when one fails. Through Kong, that path always reaches tutorial-svc; the other eight are internal and used by Docker's health checks.

### 4.7 Caching

- `/media/{asset_id}` answers with `Cache-Control: public, max-age=31536000, immutable`: a file's content never changes under its ID. Files used only by unpublished tutorials are reachable by anyone who has the link (decision D-13 of the Data Schema).
- Some read endpoints are served from Redis (the published list, the theme, banners, the shop list). Writes clear those caches, so reads are fresh, except after a shop write (API-1).

## 5. Errors

### 5.1 Status codes

| Status | Meaning in TechLearn |
|---|---|
| `400` | The request is malformed in a way the service checks itself: an invalid file, an unknown filter, a bad ID in the shop |
| `401` | No access token, or it is invalid or expired. The SPA then refreshes once and retries. Also: a wrong or used WebSocket ticket or stream token, and a two-step sign-in challenge that has ended (`login/code`, `login/setup`): the SPA asks for the password again |
| `403` | Signed in, but the role or ownership rule doesn't allow it |
| `404` | Not found, or not visible to you (an unpublished tutorial for a reader). Also Kong's "no route" (4.1) |
| `409` | The request conflicts with the current state: the tutorial changed meanwhile, the file is used by tutorials, the name is taken |
| `413` | The upload is too large |
| `415` | The file type isn't accepted |
| `422` | The request body or parameters don't match the schema (FastAPI's validation). Today also a workflow action in the wrong state (API-29) |
| `423` | The tutorial is locked by another editor |
| `429` | Rate limited, by Kong or by the service; or an account locked after failed sign-ins. With `Retry-After` |
| `500` | A bug. Today also a malformed ID in some services (API-6) |
| `502`, `503`, `504` | From nginx or Kong: the service is down, starting, or didn't answer within 60 seconds |
| `507` | Storage is full |

### 5.2 Body shapes as built

| Source | Shape |
|---|---|
| A service, most errors | `{"detail": "A sentence"}` |
| A service, validation (`422`) | `{"detail": [{"loc": ["body", "email"], "msg": "...", "type": "..."}]}` |
| A service, lock (`423`) and file in use (`409`) | `{"detail": {...}}`, an object (5.3) |
| Kong (`404` no route, `429` rate limit) | `{"message": "...", "request_id": "..."}` |

The SPA shows `detail` in a toast as if it were always text, so a `422` shows "[object Object]" (API-3).

### 5.3 Objects inside `detail`

| Where | Fields |
|---|---|
| `POST /api/v1/tutorials/{id}/lock/acquire`, `423` | `locked_by` (name), `locked_by_id`, `since` |
| `GET /api/v1/tutorials/{id}/page-tree`, `423` | `locked_by`, `since` (no `locked_by_id`: API-4) |
| `PUT .../page-tree` and version restore without the lock, `423` | Text, not an object |
| `DELETE /api/v1/assets/{asset_id}`, `409` | `message`, `tutorials: [{id, title}]` |

### 5.4 Contract 1.0.0: problem details (decision A-2)

From contract 1.0.0, every error from every service is an RFC 9457 problem details object with the media type `application/problem+json`. Services and the SPA switch in the same release, before the public-API policy starts (A-5).

```http
HTTP/1.1 423 Locked
Content-Type: application/problem+json

{
  "type": "https://tutorials.yanacreations.com/problems/tutorial-locked",
  "title": "Tutorial is being edited",
  "status": 423,
  "detail": "Grace Hopper is editing this tutorial.",
  "instance": "/api/v1/tutorials/675f9a1c2b3e4d5f6a7b8c9d/lock/acquire",
  "request_id": "8f6c2d0e4b7a1c3e5d9f0a2b",
  "locked_by": "Grace Hopper",
  "locked_by_id": "675f99e02b3e4d5f6a7b8c02",
  "since": "2026-12-16T14:02:11Z"
}
```

| Member | Rule |
|---|---|
| `type` | Required. A URI under `https://tutorials.yanacreations.com/problems/` (C-6) naming the kind of problem. Clients decide what to do from `type` (and `status`), never from the text |
| `title` | Required. A short, fixed summary of the type |
| `status` | Required. The HTTP status, repeated |
| `detail` | Required. One readable sentence about this occurrence, which the SPA shows as it is. Never an object or a list |
| `instance` | The request path |
| `request_id` | The `X-Kong-Request-Id` of the request, so that a report can be matched to the logs |
| Extensions | Data a client can act on, named per type below. Nothing secret, and no stack traces |

**Validation (`422`).** One problem for the whole request, listing every invalid field, as in RFC 9457's own example:

```json
{
  "type": "https://tutorials.yanacreations.com/problems/validation-failed",
  "title": "The request is not valid",
  "status": 422,
  "detail": "2 fields are not valid: email, password.",
  "errors": [
    {"pointer": "#/email", "detail": "Enter a valid e-mail address."},
    {"pointer": "#/password", "detail": "Use at least 12 characters."}
  ]
}
```

`pointer` is a JSON Pointer into the body; a query or path parameter uses `"parameter": "per_page"` instead.

**Problem types** in 1.0.0:

| `type` (after `/problems/`) | Status | When | Extensions |
|---|---|---|---|
| `validation-failed` | 422 | The body or parameters don't match the schema | `errors[]` |
| `bad-request` | 400 | A request the service rejects for another reason | |
| `unauthenticated` | 401 | No token, or an invalid or expired one | |
| `forbidden` | 403 | The role or ownership rule doesn't allow it | |
| `not-found` | 404 | No such record, or not visible to the caller; also a malformed ID | |
| `invalid-transition` | 409 | A workflow action in the wrong state (decision A-8) | `current_status`, `allowed_actions[]` |
| `edited-meanwhile` | 409 | Someone else changed the record since the caller read it | |
| `file-in-use` | 409 | Deleting a file that tutorials use | `tutorials[]: {id, title}` |
| `already-exists` | 409 | A unique value is taken (e-mail, username, SKU, slug) | `field` |
| `payload-too-large` | 413 | The upload is too large | `max_bytes` |
| `unsupported-media-type` | 415 | The file type isn't accepted | `accepted[]` |
| `tutorial-locked` | 423 | Another editor holds the lock | `locked_by`, `locked_by_id`, `since` |
| `rate-limited` | 429 | Too many requests | `retry_after` (seconds; also the `Retry-After` header) |
| `account-locked` | 429 | Too many failed sign-ins | `retry_after` |
| `insufficient-storage` | 507 | Storage is full | |
| `service-unavailable` | 503 | A dependency (MongoDB, Redis, Kafka) is down | |
| `internal-error` | 500 | A bug | |

Kong's own errors (no route, its rate limit) are formatted the same way through Kong's JSON error template, so a client never meets `{"message": ...}`; the implementation confirms the details. The `type` URIs are identifiers first; each will also lead to a short page describing the problem.

## 6. Authentication and roles

### 6.1 Tokens

| | Access token | Refresh token |
|---|---|---|
| Form | JWT, EdDSA (Ed25519), signed by auth-svc; the `kid` header names the key ([ADR-0029](../adr/0029-ed25519-token-signing.md)) | Opaque, `<session ID>.<secret>.<secret>`, in the `refresh_token` cookie |
| Lifetime | 15 minutes (`expires_in` in the answer) | 7 days from the last refresh, at most 30 days from the sign-in |
| Where | Response body of sign-in and refresh; the SPA keeps it in memory only | `HttpOnly; Secure; SameSite=Strict`, no `Path`, so the browser sends it only to `/api/v1/auth/...` |
| Sent as | `Authorization: Bearer <token>` | The cookie, automatically |
| Claims | `sub` (user ID), `role`, `sid` (session ID), `type: access`, `iss: techlearn-jwt`, `exp` | None |

- **Sign in:** `POST /api/v1/auth/login` returns `{"access_token": "...", "token_type": "bearer"}` and sets the cookie.
- **Two-step sign-in** ([ADR-0031](../adr/0031-second-factor-for-admins-and-editors.md)): for admins, editors and whoever has turned it on, sign-in returns `{"second_step": "code" | "setup", "challenge": "...", ...}` instead, with no cookie. `POST /api/v1/auth/login/code` (or `login/setup`, after setting up an app) with the challenge and a code signs in. The challenge works once and lasts 5 minutes (15 for a setup).
- **Refresh:** `POST /api/v1/auth/refresh` with the cookie returns a new access token and a new cookie, if the account is still active. The old refresh token gets the same new one for 30 seconds; sent later, it ends the session ([ADR-0030](../adr/0030-session-records-and-short-access-tokens.md)). A refused refresh deletes the cookies. The SPA refreshes shortly before the access token expires, once more on a `401`, and silently on the first page load.
- **Sign out:** `POST /api/v1/auth/logout` ends the session and clears the cookies. `POST /api/v1/auth/logout-all` ends all of the person's sessions.
- **Sign up:** `POST /api/v1/auth/register/pre` e-mails an 8-digit code; `POST /api/v1/auth/register/verify` checks it, creates a `student` account and signs in.
- Each service checks the access token itself, with auth-svc's public key (`utils/auth.py`); Kong doesn't.
- A password reset, a role change, a deactivation and a deletion end all of the person's sessions, which also closes their WebSockets. An access token already issued works until it expires, at most 15 minutes.

**Short-lived tickets** for connections that can't send a header:

| For | Get it from | Valid |
|---|---|---|
| `/ws/notifications` | `POST /api/v1/notifications/ws-ticket` | 30 seconds, once |
| The video progress stream | `POST /api/v1/assets/{asset_id}/events/token` | 30 seconds, once, that asset only |

### 6.2 Roles

| Role | Who | In short |
|---|---|---|
| `admin` | Runs the platform | Everything, including users, settings, brokers, publishing |
| `editor` | Reviews content | Reviews and approves tutorials, manages files and tracks |
| `author` | Writes tutorials | Creates and edits their own tutorials and submits them |
| `viewer` | Reads, signed in | Reads published tutorials and keeps progress |
| `student` | Learner (the sign-up role) | As `viewer` |

Each operation's role check is in its `x-roles`, and the per-route table is [ENDPOINTS.md](ENDPOINTS.md). Rules beyond the role (the author only, the uploader only, the tutorial's status) are in `x-access`. Where the two disagree with the PRD, the Data Schema's access rules (DATA-20) and this folder describe the code.

## 7. Rate limits

**Kong** counts per client IP, in Redis, so every Kong worker shares the counts. nginx passes the client's address in `X-Real-IP`, and Kong trusts it only from the private networks. A limited response is a `429` with `Retry-After` and the `RateLimit-Limit`, `RateLimit-Remaining` and `RateLimit-Reset` headers.

| Routes | Limit per client IP |
|---|---|
| `POST /api/v1/auth/login` | 10 a minute |
| `POST /api/v1/auth/forgot-password`, `POST /api/v1/auth/register/pre` | 5 a minute |
| `POST /api/v1/auth/verify-otp`, `POST /api/v1/auth/reset-password`, the invitation check and accept | 10 a minute |
| Reading tutorials (`GET` under `/api/v1/tutorials`) | 600 a minute |
| `PUT /api/v1/tutorials/{id}/page-tree` | 60 a minute |
| Reading the shop | 120 a minute |
| Changing the shop | 30 a minute |
| Everything else | No Kong limit |

**Services** add their own limits:

| Where | Limit |
|---|---|
| Sign-in | 5 attempts a minute per client IP; 10 failures in 15 minutes lock the account for 15 minutes |
| Codes (sign-up, password reset) | 10 tries per e-mail address while the code is valid: 5 minutes for sign-up, 15 for a password reset |
| Asset library | 120 requests a minute per user |
| Uploads | 20 a minute per user |

The exact limit of every route is in its `x-rate-limit` and in [ENDPOINTS.md](ENDPOINTS.md).

## 8. Services

| Service | Path prefixes (after `/api/v1`) | Operations | File |
|---|---|---|---|
| auth-svc | `/auth` | 12 | [auth-svc.openapi.yaml](auth-svc.openapi.yaml) |
| user-svc | `/users` | 10 | [user-svc.openapi.yaml](user-svc.openapi.yaml) |
| tutorial-svc | `/tutorials`, `/progress`, `/tracks`, `/notifications`, and `/health` through Kong | 50 | [tutorial-svc.openapi.yaml](tutorial-svc.openapi.yaml) |
| asset-svc | `/assets`, and `/media` outside `/api/v1` | 23 | [asset-svc.openapi.yaml](asset-svc.openapi.yaml) |
| settings-svc | `/settings`, `/font-pairings` | 10 | [settings-svc.openapi.yaml](settings-svc.openapi.yaml) |
| search-svc | `/search` | 2 | [search-svc.openapi.yaml](search-svc.openapi.yaml) |
| mqtt-svc | `/mqtt` | 11 | [mqtt-svc.openapi.yaml](mqtt-svc.openapi.yaml) |
| notif-svc | None: health only, internal | 1 | [notif-svc.openapi.yaml](notif-svc.openapi.yaml) |
| shop-svc | `/shop` | 8 | [shop-svc.openapi.yaml](shop-svc.openapi.yaml) |

Counts include each service's health check.

## 9. Events and real time

The full contract is [events.asyncapi.yaml](events.asyncapi.yaml). In short:

### 9.1 Kafka

Events tell other services what happened. The value is a flat JSON object without an envelope; every event carries `event_id`, `occurred_at` and `schema_version`, and the message key is the entity's ID (decision A-3). A service sends an event only after its database write succeeded; if Kafka doesn't acknowledge within 5 seconds, the event waits in `event_outbox` and is resent every 15 seconds. Consumers commit after handling, retry a failing message after 1, 5 and 15 seconds, then keep it in `event_dead_letters`. Delivery is **at least once**; consumers remember the events they have handled for 14 days and drop repeats.

| Topic | Sent by | Read by | Kept |
|---|---|---|---|
| `tutorial.saved` | tutorial-svc | search-svc | 7 days |
| `tutorial.submitted` | tutorial-svc | tutorial-svc (notifies editors and admins) | 7 days |
| `tutorial.approved` | tutorial-svc | tutorial-svc (notifies admins) | 7 days |
| `tutorial.published` | tutorial-svc | search-svc; tutorial-svc (notifies the author) | 7 days |
| `tutorial.unpublished` | tutorial-svc | tutorial-svc (notifies the author) | 7 days |
| `asset.uploaded` | asset-svc | Nobody | 7 days |
| `asset.ready` | Transcoding worker | tutorial-svc (notifies the uploader) | 7 days |
| `asset.failed` | Transcoding worker | tutorial-svc (notifies the uploader) | 7 days |
| `user.created` | auth-svc, user-svc | Nobody | 7 days |
| `user.invited` | user-svc | Nobody | 7 days |
| `user.updated` | user-svc | Nobody | 7 days |
| `user.deleted` | user-svc | tutorial-svc (deletes the person's progress and notifications), notif-svc (deletes the records of e-mails to their address) | 7 days |
| `session.ended` | auth-svc, user-svc | tutorial-svc (closes the session's WebSockets) | 7 days |
| `email.otp` | auth-svc | notif-svc | 1 hour |
| `email.account_notice` | auth-svc | notif-svc | 1 day |
| `email.user_created` | user-svc | notif-svc | 1 day |
| `email.user_invited` | user-svc | notif-svc | 1 day |
| `settings.theme_updated` | settings-svc | Nobody | 7 days |
| `settings.banners_updated` | settings-svc | Nobody | 7 days |
| `shop.product_created`, `shop.product_updated`, `shop.product_deleted` | shop-svc, but never actually sent (API-1) | Nobody | 7 days |

### 9.2 Redis channels

| Channel | Redis | From | To |
|---|---|---|---|
| `notifications:{user_id}` | cache | tutorial-svc's Kafka consumer | `/ws/notifications` |
| `notifications:role:{role}` | cache | tutorial-svc's Kafka consumer | `/ws/notifications` |
| `mqtt:{broker_id}:{topic}` | cache | mqtt-svc (the leader worker) | `/ws/mqtt` |
| `asset:{asset_id}:progress` | durable | Transcoding worker | The video progress stream |

### 9.3 WebSockets and the progress stream

| | `/ws/notifications` | `/ws/mqtt` | `GET /api/v1/assets/{asset_id}/events` |
|---|---|---|---|
| Who | Signed in, with a ticket | Anyone, for the topics published tutorials use; authors, editors and admins, with a ticket, for any topic | The uploader, an editor or an admin, with a token |
| Query | `ticket` | `broker_id`, `topic`, optional `ticket` | `token` |
| Sends | The person's and their role's notifications | The cached value, then each new value of one topic | Progress until `ready` or `failed` |
| Checks | `Origin` in `WS_ALLOWED_ORIGINS` (close `4000`); no ticket `4001`; bad ticket `4003`; the session ended `4401` | `Origin` (close `4000`); a topic this reader may not read, or a bad ticket, `4003`; the ticket's session ended `4401` | Token: `401`, `403`; asset: `404` |
| Notes | No replay of missed messages; no ID on messages (API-25) | No wildcards. The published pairs are cached for 10 minutes and rebuilt when a tutorial is published, unpublished or deleted | Not used by the SPA yet, which polls instead |

### 9.4 MQTT

- **External brokers** are registered by admins in mqtt-svc (`mqtt://` or `mqtts://`, credentials encrypted with `FERNET_KEY`). One mqtt-svc worker, the leader, subscribes on each active broker to the topics in use (those of live-data blocks in tutorials that aren't archived, and those an author, editor or admin opened in the last 6 hours), keeps each topic's latest value for an hour (`mqtt:latest:{broker_id}:{topic}`) and the last 200 messages (`mqtt:tail`), and publishes each value to `mqtt:{broker_id}:{topic}`. Values are passed on as text, without de-duplication. TechLearn imposes no topic convention: the topics are the devices' own, and authors type them into live-data blocks.
- **The internal Mosquitto** is closed: no client can connect (ADR-0013, step 1). ADR-0013's step 2 plans device credentials that may only publish to `devices/{username}/#`, over `wss://…/ws/mqtt-broker/`; the release that builds it adds it to the event file.

## 10. Change policy

Decision A-4 (2026-12-16) treats `/api/v1` as a public API. Decision A-5 starts the policy at contract **1.0.0**, which already uses problem details. Until then (0.x), the SPA and the services ship together and the contract may change in any release, recorded in the changelog.

**Versions.** One contract version covers every file in this folder (C-3), with semantic versioning: a major version for a breaking change, a minor version for an addition, a patch for corrections to the documents. Every change is recorded in [CHANGELOG.md](CHANGELOG.md).

**What clients may rely on, and must tolerate.**

| Breaking: needs `/api/v2`, or a deprecation first | Additive: allowed in any minor version |
|---|---|
| Removing or renaming an endpoint, field, parameter or problem type | A new endpoint, event or topic |
| Changing a field's type or format, or the meaning of a value | A new optional request field or parameter |
| Making an optional request field required, or narrowing what is accepted | A new response field, or a new event field |
| A different status code for the same outcome | A new value in a response enum (clients must tolerate unknown values) |
| A stricter role or access rule, except a security fix (below) | A new problem type for a new situation |

Clients must ignore fields they don't know, accept unknown enum values, and act on a problem's `type`, never on its text.

**Deprecation.** Something to be removed is first marked `deprecated: true` in the specification and announced in the changelog. From then on its responses carry `Deprecation: @<Unix time>` (RFC 9745), `Sunset: <HTTP date>` (RFC 8594) and `Link: <changelog entry>; rel="deprecation"`. It is removed no earlier than **6 months** later. A change that can't be made that way waits for `/api/v2`, which would then run beside `/api/v1` for at least 6 months.

**Security fixes** (C-12): a fix for a vulnerability may restrict access without the 6 months. The changelog says so, and the affected callers are told directly.

**Events.** The same rules apply to event payloads, and `schema_version` (from 1.0.0) counts their breaking changes. Because a topic keeps messages for 7 days, and a rollback or the outbox can deliver older ones, a consumer accepts the previous `schema_version` for at least 7 days after the new one starts.

## 11. Contract 1.0.0

The release in which the services and the SPA switch together, before the public-API policy starts (A-5). It contains:

1. **Problem details** for every error, from the services and from Kong (A-2, section 5.4). Fixes API-3 and API-4.
2. **`409` for a workflow action in the wrong state**, problem type `invalid-transition` (A-8). Fixes API-29.
3. **Timestamps in UTC with the offset** everywhere, including cached responses (C-4). Fixes API-2.
4. **One pagination style** (A-6): every list takes `page` and `per_page` (default 20, max 100) and answers `{data: [...], meta: {total, page, per_page, pages}}`. The asset library keeps its cursor inside the same shape (`meta: {total, next_cursor}`). The seven lists that stop silently get paging. Fixes API-8 and API-17.
5. **Unused routes and topics reviewed** (A-7), as proposed below.
6. **Event metadata** (A-3): every Kafka event gains `event_id`, `occurred_at` and `schema_version`, and a key; consumers drop repeats. Additive for consumers. Fixes API-19. Built, ahead of 1.0.0.
7. **Malformed IDs answer `404`** everywhere (API-6).

**Unused surface: the proposal for A-7.** Kept items stay because a planned feature or an integrator needs them; removed items are duplicates or leftovers.

| Item | Proposal | Why |
|---|---|---|
| `POST /api/v1/users` (admin creates an account with a password) | Remove, with `email.user_created` | Invitations cover it, and it skips the password rules (API-12) |
| `GET /api/v1/users/me` | Remove | Duplicates `GET /api/v1/auth/me`, which the SPA uses (API-11) |
| `GET /api/v1/users/{user_id}` | Keep | An admin user page and integrators need it |
| `GET /api/v1/tutorials/categories` | Remove | Tracks replaced categories in the SPA |
| `GET /api/v1/tutorials/{tutorial_id}/lock` | Keep | Lets the dashboard show who is editing before opening the builder |
| `GET /api/v1/assets/{asset_id}/serve` | Remove | Duplicates `/media/{asset_id}` |
| `POST .../events/token` and `GET /api/v1/assets/{asset_id}/events` | Keep | The SPA should use the stream instead of polling, once API-20 is fixed |
| `GET /api/v1/mqtt/latest` | Remove | `/ws/mqtt` sends the latest value first |
| `GET /api/v1/shop/products/{product_id}` | Keep | Product pages and parts lists (Data Schema D-9) need it |
| `user.created`, `user.invited`, `user.updated` | Keep, without e-mail addresses (API-22) | The audit log (Data Schema D-3) records these changes |
| `settings.theme_updated`, `settings.banners_updated` | Keep | The audit log records settings and theme changes |
| `asset.uploaded` | Remove | Nothing needs it |
| `shop.product_created`, `shop.product_updated`, `shop.product_deleted` | Remove | Nothing needs them, and they have never been sent (API-1) |

If the audit log is fed from these events, the kept events gain an `actor_id` field (additive). If it is written directly by the services instead, the kept topics are reviewed again.

## 12. Findings

Found while writing this specification, against `07cb12e`. Severity: **High** loses data or breaks a feature for everyone; **Medium** breaks a feature for some, or weakens security; **Low** is wrong or untidy with a small effect.

The findings are kept in the owner's internal documents, not in this repository.

## 13. Decisions and defaults

### 13.1 Decisions

Made by the product owner on 2026-12-16 while this specification was written.

| ID | Question | Decision |
|---|---|---|
| A-1 | How are the OpenAPI files made and kept in step with the code? | Generated from `app.openapi()` plus a reviewed supplement per service (roles, rate limits, errors, and the response shapes the code doesn't declare). A check fails when a file is out of date or a route has no supplement; it is to run in CI. Supplement entries go as routes gain response models |
| A-2 | What do error responses look like? | RFC 9457 problem details (`application/problem+json`) |
| A-3 | What must every Kafka event carry? | `event_id` (UUID), `occurred_at` (UTC) and `schema_version` beside the existing fields, which stay flat; the message key is the entity's ID |
| A-4 | What is the API change policy? | `/api/v1` is treated as public: deprecations are announced with `Deprecation` and `Sunset` headers and removed after 6 months; breaking changes need `/api/v2` |
| A-5 | How does the switch to problem details fit the policy? | The services and the SPA switch together in contract 1.0.0, before any outside integrator exists; the policy applies from 1.0.0 |
| A-6 | What happens to pagination in 1.0.0? | One style everywhere: `page` and `per_page` (default 20, max 100), answering `{data, meta: {total, page, per_page, pages}}`; the asset library may keep its cursor inside the same shape |
| A-7 | What happens to the unused routes and topics in 1.0.0? | Review each: keep what a planned feature or an integrator needs, remove duplicates and leftovers (the proposal is in section 11) |
| A-8 | Which status does a workflow action in the wrong state get? | `409 Conflict`, problem type `invalid-transition`; `422` is only for invalid input |

### 13.2 Defaults chosen while writing

Conventional choices made without asking; any of them can be changed.

| ID | Default |
|---|---|
| C-1 | The specification lives in `docs/api/`: one OpenAPI file per service, one event file, a generated endpoint list, the supplements, this README and a changelog |
| C-2 | OpenAPI 3.1.0, which FastAPI produces, and AsyncAPI 3.1.0, the current version |
| C-3 | One contract version for every file, with semantic versioning; 0.1.0 is the code as built at `07cb12e` |
| C-4 | Timestamps are RFC 3339, in UTC, with the offset |
| C-5 | The paging convention of A-6, taken from the published-tutorials list because the SPA already reads it |
| C-6 | Problem types are URIs under `https://tutorials.yanacreations.com/problems/` |
| C-7 | Rate limits in the files are read from `kong/kong.yml` by the build, never typed by hand |
| C-8 | A parameter gets an enum only where the server enforces one; otherwise its description lists the useful values |
| C-9 | The files describe what is built. Planned features (series, the audit log, poll votes, the store, device credentials) are specified in the pull requests that build them |
| C-10 | Unused routes and topics stay documented, marked, until they are removed |
| C-11 | The WebSockets and the progress stream are described in the event file, not in OpenAPI, which can't describe them |
| C-12 | A security fix may restrict access without the 6-month deprecation |

## 14. Coverage of the index's requirements

| The documentation index asks for | Where |
|---|---|
| Base path `/api/v1` | 4.1 |
| Error codes 401, 403, 404, 409, 422, 423, 429 | 5.1; each operation's responses |
| Pagination | 4.5, A-6 |
| Timestamps | 4.4 |
| `GET /api/v1/health` on every service | 4.6; each OpenAPI file |
| Bearer access token and the `refresh_token` cookie | 6.1; `securitySchemes` in each OpenAPI file |
| Which roles can call each endpoint | `x-roles` and `x-access` per operation; [ENDPOINTS.md](ENDPOINTS.md) |
| Rate limits per route, from `kong/kong.yml` | Section 7; `x-rate-limit` per operation |
| Every route with request and response models | The nine OpenAPI files |
| Kafka topics: producer, consumers, payload, delivery guarantees | 9.1; [events.asyncapi.yaml](events.asyncapi.yaml) |
| `/ws/notifications` and `/ws/mqtt`: query, authentication, origin check, messages | 9.3; the event file |
| MQTT: broker types, topic conventions, de-duplication, Redis channel names | 9.2, 9.4; the event file |
| Changelog and deprecation policy | [CHANGELOG.md](CHANGELOG.md); section 10 |
| Files `api/<service>.openapi.yaml` generated from `app.openapi()`, then reviewed, and `api/events.asyncapi.yaml` | Sections 1 and 3 |
